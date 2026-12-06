import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("r03", Path(__file__).parents[1] / "validaciones/formato/03r_referencias.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

NOTAS = [("ADMINISTRACION DE RIESGOS", "riesgo de mercado ...", 20, 6),
         ("EFECTIVO Y EFECTIVO EQUIVALENTE", "Banco 184.430 Total 184.430", 21, 7),
         ("OTROS GASTOS DE OPERACION", "Auditoria 3.000 Total gastos", 30, 20),
         ("CUSTODIA DE VALORES", "custodia 7.717", 31, 21)]


def test_referencia_errada_solo_si_la_nota_citada_es_de_otra_cuenta():
    # cita la 6 (riesgos) y la cifra esta en la 7 (efectivo): errada
    assert m.clasificar("EfectivoYEfectivoEquivalente", 184430, [6], NOTAS)[0] == "referencia_errada"
    # cita la nota de la cuenta y la cifra no esta en su texto (tabla en la nota siguiente): no se marca
    assert m.clasificar("OtrosGastosDeOperacion", -7717, [20], NOTAS)[0] == "sin_cifra"
    assert m.clasificar("EfectivoYEfectivoEquivalente", 184430, [7], NOTAS)[0] == "ok"
    assert m.clasificar("EfectivoYEfectivoEquivalente", 184430, [9], NOTAS)[0] == "sin_nota"


def test_omision_de_la_referencia():
    import pandas as pd
    fila = lambda anio, codigo, refs, fila=True, pagina=5: dict(rut="1", anio=anio, estado="ESF", codigo=codigo,
                                                                 valor=184430, pagina=pagina, refs=refs, fila=fila,
                                                                 ocr=False, nota_xml="")
    t = pd.DataFrame([fila(2020, "EfectivoYEfectivoEquivalente", "7"), fila(2020, "OtrosActivos", "9"),
                      fila(2021, "EfectivoYEfectivoEquivalente", ""), fila(2021, "OtrosActivos", "9"),
                      # la fila no se encontro: lectura, no omision
                      fila(2022, "EfectivoYEfectivoEquivalente", "", fila=False), fila(2022, "OtrosActivos", "9"),
                      # ninguna linea de la pagina cita: sin columna de notas, no omision
                      fila(2023, "EfectivoYEfectivoEquivalente", ""), fila(2023, "OtrosActivos", "")])
    notas = {("1", a): NOTAS for a in (2020, 2021, 2022, 2023)}
    o = m.omisiones(t, notas)
    assert list(zip(o["anio"], o["codigo"])) == [(2021, "EfectivoYEfectivoEquivalente")]
    assert o["nota_cuenta"].iloc[0] == "7"
    assert bool(o["cuenta"].iloc[0])
    # si el XML cita nota, o la linea es un total, no cuenta (5 de 8 eran lectura nuestra)
    t.loc[(t["anio"] == 2021) & (t["codigo"] == "EfectivoYEfectivoEquivalente"), "nota_xml"] = "7"
    assert not m.omisiones(t, notas)["cuenta"].any()


def test_numero_de_nota_con_letra():
    for tok, n in (("10a", [10]), ("11(a)", [11]), ("(12a)", [12])):
        assert m.j.RE_TOK_REF.match(tok) and m.j.numeros_ref(tok) == n
    assert not m.j.RE_TOK_REF.match("a)")



def test_nota_entre_dos_glosas_no_es_omision():
    # "19" entre "Otros gastos de operacion" (1.932) y "Costos de transaccion" (83): cita a ambas
    pal = [["Comision", 50, 100, 80, 88], ["20", 330, 340, 80, 88], ["(10.041)", 440, 480, 80, 88],
           ["Otros", 50, 80, 92, 100], ["(1.932)", 440, 480, 92, 100], ["19", 330, 340, 98, 106],
           ["Costos", 50, 80, 104, 112], ["(83)", 450, 480, 104, 112]]
    pg = {"ancho": 600, "palabras": pal}
    assert m.j.ref_de_linea(pg, -1932) == []
    assert m.ref_cercana(pg, -1932)
    # la nota 20 de "Comision" esta en un renglon con montos: no se la presta a otra linea
    sin19 = {"ancho": 600, "palabras": [x for x in pal if x[0] != "19"]}
    assert not m.ref_cercana(sin19, -1932)

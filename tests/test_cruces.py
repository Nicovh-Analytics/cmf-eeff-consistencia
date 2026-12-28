"""03j: de que lado esta el cruce de montos entre dos cuentas."""
import importlib

import pandas as pd

m = importlib.import_module("validaciones.testigos.03j_cruces")
TA, AN, EF, TP = "TotalActivo", "ActivoNetoAtribuibleALosParticipes", "EfectivoYEfectivoEquivalente", "TotalPasivo"
OT, RP = "OtrasCuentasPorCobrar", "RescatesPorPagar"
TOT = frozenset({TA, TP, AN})


def filas(anio, valores, ctx="PeriodoActual"):
    return [dict(archivo=f"X_{anio}", rut="X", anio=anio, contexto=ctx, estado="ESF", codigo=c, serie="", valor=v,
                 pagina=3, ocr=False, codigo_repetido=False) for c, v in valores.items()]


def correr(xml, pdf):
    x, vx = m.valores_xml(pd.DataFrame(xml), {})
    p = m.valores_pdf(pd.DataFrame(pdf))
    vp = p.set_index(["rut", "anio", "contexto", "estado", "codigo"])["valor"].to_dict()
    return m.votar(m.cruzados(p, x, vx, totales=TOT), x, vx, vp)


def test_xml_cruzado_por_identidad():
    # el XML trae el total activo y el activo neto cruzados solo en el actual: con la lectura del PDF cuadra
    c = correr(filas(2023, {EF: 100.0, TA: 90.0, TP: 10.0, AN: 100.0}),
               filas(2023, {EF: 100.0, TA: 100.0, TP: 10.0, AN: 90.0}))
    assert set(c["lado"]) == {"XML"} and set(c["tipo"]) == {"intercambio"} and set(c["columna"]) == {"actual"}


def test_xml_cruzado_por_vecino():
    # cruce dentro de la misma suma: la identidad no vota; el XML de t+1 trae lo que el PDF de t imprime
    xml = filas(2023, {EF: 30.0, OT: 70.0, TA: 100.0}) + filas(2024, {EF: 70.0, OT: 30.0}, "PeriodoAnterior")
    c = correr(xml, filas(2023, {EF: 70.0, OT: 30.0, TA: 100.0}))
    assert set(c["voto_identidad"]) == {""} and set(c["lado"]) == {"XML"}


def test_persistente_y_linea_contra_total():
    # cada documento igual a si mismo en t+1: la glosa del PDF y la cuenta del XML difieren de forma estable
    xml = filas(2023, {RP: 40.0, OT: 60.0, TP: 100.0}) + filas(2024, {RP: 40.0, OT: 60.0}, "PeriodoAnterior")
    pdf = filas(2023, {RP: 60.0, OT: 40.0, TP: 100.0}) + filas(2024, {RP: 60.0, OT: 40.0}, "PeriodoAnterior")
    assert set(correr(xml, pdf)["lado"]) == {"persistente"}
    # una linea con la cifra del total (linea sola = subtotal) no es cruce
    assert correr(filas(2023, {EF: 5.0, TA: 100.0}), filas(2023, {EF: 100.0, TA: 100.0})).empty


def test_04c_senales_cruces(tmp_path, monkeypatch):
    c04 = importlib.import_module("consolidacion.04c_casos_unicos")
    monkeypatch.setattr(c04, "P", tmp_path)
    base = dict(rut="X", anio=2019, estado="ESF", columna="actual", codigo=OT, monto_de=EF, pagina=3, xml_a=0.0,
                xml_vecino=None, pdf_vecino=None)
    pd.DataFrame([dict(base, pdf=5000.0, lado="XML"), dict(base, columna="anterior", pdf=5.0, lado="XML"),
                  dict(base, anio=2020, pdf=900.0, lado="persistente"),
                  dict(base, anio=2021, pdf=900.0, lado="sin_testigo")]).to_csv(tmp_path / "cruces.csv", index=False)
    pd.DataFrame([dict(rut="X", anio=a, moneda="$$", es_ultimo_envio=True) for a in (2019, 2020, 2021)]
                 ).to_csv(tmp_path / "encabezados.csv", index=False)
    s = c04.senales_cruces()
    # persistente: error en uno de los dos documentos sin determinar cual (revision de hallazgos 2026-11-30)
    assert s["clase"].tolist() == ["error", "inmaterial", "error", "revisar"]
    assert s["documento"].tolist() == ["XML", "XML", "cruce", "PDF/XML"]


def test_por_glosa(tmp_path):
    # la glosa contradictoria esta en el PDF del anio vecino (testigo de la columna actual)
    c = pd.DataFrame([dict(rut="X", anio=2017, estado="EFE", columna="actual", codigo="OtrosIngresosDeOperacion",
                           monto_de="MontosRecibidosDeSociedadAdministradoraEIntermediarios", lado="XML"),
                      dict(rut="X", anio=2015, estado="EFE", columna="actual", codigo="OtrosIngresosDeOperacion",
                           monto_de="MontosRecibidosDeSociedadAdministradoraEIntermediarios", lado="XML")])
    pd.DataFrame([dict(rut="X", anio=2018, estado="EFE", codigo="OtrosIngresosDeOperacion", tipo="glosa_contradictoria")]
                 ).to_csv(tmp_path / "formato.csv", index=False)
    assert m.por_glosa(c, tmp_path / "formato.csv")["lado"].tolist() == ["glosa_contradictoria", "XML"]


def test_patron_agf():
    base = dict(anio=2019, estado="ESF", columna="anterior", lado="XML")
    c = pd.DataFrame([dict(base, rut=r, codigo=a, monto_de=b) for r, a, b in
                      [("A", "CA", "VR"), ("B", "VR", "CA"), ("C", "CA", "VR"), ("D", "CA", "VR")]])
    enc = pd.DataFrame([dict(rut=r, anio=2019, rut_agf=g, es_ultimo_envio=True)
                        for r, g in [("A", "1"), ("B", "1"), ("C", "1"), ("D", "2"), ("E", "1")]])
    p = m.patron_agf(c, enc)
    assert p["agf_fondos_mismo_cruce"].tolist() == [3, 3, 3, 1]
    assert p["agf_fondos_anio"].tolist() == [4, 4, 4, 1]


def test_voto_nota():
    c = pd.DataFrame([dict(rut="X", anio=2019, estado="ESF", columna="actual", codigo="CuentasPorCobrarAIntermediarios",
                           monto_de="OtrasCuentasPorCobrar", pdf=289032.0, voto_identidad="", voto_xml_vecino=False,
                           voto_pdf_vecino=False, persistente=False)])
    notas = {("X", 2019): [("10. CUENTAS POR COBRAR Y POR PAGAR A INTERMEDIARIOS", "Por cobrar 289.032 al 31/12"),
                           ("11. OTRAS CUENTAS POR COBRAR Y OTROS DOCUMENTOS", "No hay saldos (1.289.032 no)")]}
    v = m.votar_notas(c, {k: [(m.norm_titulo(t), x) for t, x in vs] for k, vs in notas.items()})
    assert v["voto_nota"].tolist() == ["XML"] and v["lado"].tolist() == ["XML"]
    assert not m.esta_en(289032, ["11.289.032"]) and m.esta_en(289032, ["(289.032)"])


def test_testigos_por_celda():
    c = pd.DataFrame([dict(rut="X", anio=2019, estado="ESF", columna="actual", voto_identidad="XML",
                           voto_xml_vecino=False, voto_pdf_vecino=False, voto_nota="", persistente=False),
                      dict(rut="X", anio=2019, estado="ESF", columna="actual", voto_identidad="",
                           voto_xml_vecino=False, voto_pdf_vecino=False, voto_nota="PDF", persistente=False),
                      dict(rut="X", anio=2020, estado="ESF", columna="actual", voto_identidad="",
                           voto_xml_vecino=False, voto_pdf_vecino=False, voto_nota="XML", persistente=False)])
    v = m.lado_de(c)
    assert v["lado"].tolist() == ["contradictorio", "contradictorio", "XML"]
    assert v["testigos"].tolist() == ["XML:identidad PDF:nota", "XML:identidad PDF:nota", "XML:nota"]


def _fila(**kw):
    d = dict(rut="X", anio=2019, estado="ESF", columna="actual", voto_identidad="", voto_xml_vecino=False,
             voto_pdf_vecino=False, voto_nota="", persistente=False, xml_a=0.0)
    d.update(kw)
    return d


def test_pdf_vecino_cero_frente_a_la_nota():
    # el PDF vecino tiene la cuenta a vacia (como el XML de t) y la nota de t trae la cifra en a: XML
    c = pd.DataFrame([_fila(voto_pdf_vecino=True, voto_nota="XML"),
                      _fila(anio=2020, voto_pdf_vecino=True, voto_xml_vecino=True),      # sin nota: contradictorio
                      _fila(anio=2021, voto_pdf_vecino=True, voto_nota="XML", xml_a=5000.0)])  # vecino con cifra
    v = m.lado_de(c)
    assert v["lado"].tolist() == ["XML", "contradictorio", "contradictorio"]
    assert v["testigos"].iloc[0] == "XML:nota PDF:pdf_vecino_cero"


def test_nota_con_las_dos_cifras_no_vota():
    c = pd.DataFrame([_fila(codigo="OtrosDocumentosYCuentasPorPagar", monto_de="RemuneracionesSociedadAdministradora",
                            pdf=39305.0, xml_a=60468.0, tipo="intercambio")])
    notas = {("X", 2019): [(m.norm_titulo("12. OTROS DOCUMENTOS Y CUENTAS POR PAGAR"), "Remuneracion 60.468 otros 39.305"),
                           (m.norm_titulo("15. PARTES RELACIONADAS"), "Remuneracion devengada del anio")]}
    assert m.votar_notas(c, notas)["voto_nota"].tolist() == [""]


def test_lado_medicion(tmp_path):
    ruta = tmp_path / "medicion.csv"
    pd.DataFrame([dict(rut="X", anio=2019, columna="actual", documento="PDF")]).to_csv(ruta, index=False)
    c = pd.DataFrame([dict(rut="X", anio=2019, estado="ESF", columna="actual", lado="XML",
                           codigo="ActivosFinancierosACostoAmortizado",
                           monto_de="ActivosFinancierosAValorRazonableConEfectoEnResultados"),
                      dict(rut="X", anio=2019, estado="ESF", columna="anterior", lado="XML",
                           codigo="ActivosFinancierosACostoAmortizado",
                           monto_de="ActivosFinancierosAValorRazonableConEfectoEnResultados")])
    assert m.por_medicion(c, ruta)["lado"].tolist() == ["medicion", "XML"]


def test_referencia_de_nota():
    assert m.numeros_ref("6-8") == [6, 7, 8] and m.numeros_ref("8- 13") == [8, 13] and m.numeros_ref("10") == [10]
    assert m.numeros_ref("1,6") == [16] and m.numeros_ref("2,0") == [20] and m.numeros_ref("6, 11") == [6, 11]
    # fila: glosa | nota "6-8" | 100.773.794 | 105.380.935 (palabras: texto, x0, x1, y)
    pag = {"ancho": 600, "palabras": [("Activos", 40, 80, 100), ("financieros", 82, 140, 100), ("6-8", 330, 345, 100),
                                      ("100.773.794", 420, 480, 100), ("105.380.935", 500, 560, 100),
                                      ("11", 330, 340, 120), ("30.699", 440, 480, 120)]}
    assert m.ref_de_linea(pag, 100773794.0) == [6, 7, 8]
    assert m.ref_de_linea(pag, 30699.0) == [11]
    c = pd.DataFrame([dict(rut="X", anio=2023, estado="ESF", columna="actual", codigo="OtrasCuentasPorCobrar",
                           monto_de="CuentasPorCobrarAIntermediarios", pdf=4259.0, voto_identidad="",
                           voto_xml_vecino=True, voto_pdf_vecino=False, voto_nota="", persistente=False, xml_a=0.0)])
    notas = {("X", 2023): [(m.norm_titulo("CUENTAS POR COBRAR A INTERMEDIARIOS"), "saldo 4.259", 35, 11)]}
    v = m.votar_referencia(c, notas, {c.index[0]: [11]})
    assert v["voto_ref"].tolist() == ["PDF"] and v["ref_nota"].tolist() == ["cuenta_b+cifra"]
    assert v["lado"].tolist() == ["contradictorio"]


def test_criterio_tipo_1():
    c = pd.DataFrame([_fila(codigo="ActivosFinancierosACostoAmortizado",
                            monto_de="ActivosFinancierosAValorRazonableConEfectoEnResultados", persistente=True),
                      _fila(anio=2020, codigo="ActivosFinancierosACostoAmortizado",
                            monto_de="ActivosFinancierosAValorRazonableConEfectoEnResultados", persistente=True)])
    v = m.votar_criterio(c, {("X", 2019): 1, ("X", 2020): 5})
    assert v["voto_criterio"].tolist() == ["XML", ""] and v["lado"].tolist() == ["XML", "persistente"]
    assert v["testigos"].iloc[0] == "XML:criterio"


def test_medicion_no_toma_el_ajuste_cmf(tmp_path):
    ruta = tmp_path / "medicion.csv"
    pd.DataFrame([dict(rut="X", anio=2019, columna="actual", documento="PDF", tipo="ajuste_mercado_cmf")]).to_csv(
        ruta, index=False)
    c = pd.DataFrame([dict(rut="X", anio=2019, estado="ESF", columna="actual", lado="XML",
                           codigo="ActivosFinancierosACostoAmortizado",
                           monto_de="ActivosFinancierosAValorRazonableConEfectoEnResultados")])
    assert m.por_medicion(c, ruta)["lado"].tolist() == ["XML"]


def test_referencia_no_vota_con_las_dos_cifras():
    c = pd.DataFrame([_fila(codigo="RemuneracionesSociedadAdministradora", monto_de="OtrosDocumentosYCuentasPorPagar",
                            pdf=60468.0, xml_a=39305.0)])
    notas = {("X", 2019): [(m.norm_titulo("OTROS DOCUMENTOS Y CUENTAS POR PAGAR"), "rem 60.468 otros 39.305", 54, 12)]}
    v = m.votar_referencia(c, notas, {c.index[0]: [12]})
    assert v["voto_ref"].tolist() == [""] and v["ref_nota"].tolist() == ["dos_cifras"]


def test_testigo_efe():
    dif = "DiferenciasDeCambioNetasSobreEfectivoYEfectivoEquivalente"
    c = pd.DataFrame([_fila(estado="ERI", codigo=dif, monto_de="OtrosEri", pdf=167268.0, columna="anterior"),
                      _fila(anio=2020, estado="ERI", codigo=dif, monto_de="OtrosEri", pdf=354.0)])
    vx = {("X", 2019, "PeriodoAnterior", "EFE", dif): 167268.0}
    v = m.votar_efe(c, vx, {})
    assert v["voto_efe"].tolist() == ["XML", ""] and v["testigos"].iloc[0] == "XML:efe"


def test_testigo_signo():
    c = pd.DataFrame([_fila(estado="EFE", codigo="OtrosGastosDeOperacionPagados", monto_de="OtrosIngresosDeOperacion",
                            pdf=310820.0, persistente=True),
                      _fila(anio=2020, estado="EFE", codigo="OtrosGastosDeOperacionPagados",
                            monto_de="OtrosIngresosDeOperacion", pdf=-310820.0, persistente=True)])
    v = m.votar_signo(c)
    assert v["voto_signo"].tolist() == ["PDF", ""] and v["lado"].tolist() == ["PDF", "persistente"]
    assert v["testigos"].iloc[0] == "PDF:signo"


def test_signo_y_lado_en_pagina_ocr():
    # OCR: el signo no vota (pierde parentesis) y sin nota/referencia/EFE/criterio la celda es lectura nuestra
    c = pd.DataFrame([_fila(estado="EFE", codigo="OtrosGastosDeOperacionPagados", monto_de="OtrosIngresosDeOperacion",
                            pdf=310820.0, ocr=True),
                      _fila(anio=2020, voto_pdf_vecino=True, xml_a=0.0, ocr=True),
                      _fila(anio=2021, voto_pdf_vecino=True, voto_nota="PDF", ocr=True)])
    v = m.por_ocr(m.votar_signo(c))
    assert v["voto_signo"].tolist() == ["", "", ""]
    assert v["lado"].tolist() == ["lectura_ocr", "lectura_ocr", "PDF"]


def test_concepto_sin_cuenta_en_el_xml():
    # "Liquidacion de instrumentos financieros" (no derivados) no tiene cuenta en el XML: presentacion forzada
    c = pd.DataFrame([_fila(estado="EFE", codigo="LiquidacionDeInstrumentosFinancierosDerivados",
                            glosa_pdf="Liquidación de instrumentos financieros", lado="persistente"),
                      _fila(anio=2020, estado="EFE", codigo="LiquidacionDeInstrumentosFinancierosDerivados",
                            glosa_pdf="Liquidación de instrumentos derivados", lado="persistente")])
    assert m.por_sin_cuenta(c)["lado"].tolist() == ["sin_cuenta_xml", "persistente"]


def test_referencia_con_digitos_separados():
    # "1" y "0" pegados (gap < 1.5) son la nota 10; "6," y "8" con espacio son dos notas
    pag = {"ancho": 600, "palabras": [("Efectivo", 50, 120, 100), ("1", 300, 304, 100), ("0", 304.5, 309, 100),
                                       ("184.430", 400, 440, 100),
                                       ("Otros", 50, 80, 120), ("6,", 300, 306, 120), ("8", 310, 314, 120),
                                       ("2.000", 400, 430, 120)]}
    assert m.ref_de_linea(pag, 184430) == [10]
    assert m.ref_de_linea(pag, 2000) == [6, 8]


def test_pdf_vecino_cero_no_arrastra_otro_cruce_de_la_celda():
    # misma celda, dos cruces sin cuentas en comun: el voto debil de uno no mueve al otro (persistente)
    c = pd.DataFrame([_fila(codigo="ActivosVR", monto_de="ActivosGarantia", persistente=True),
                      _fila(codigo="PasivosVR", monto_de="OtrosDocumentos", voto_pdf_vecino=True)])
    v = m.lado_de(c)
    assert v["lado"].tolist() == ["persistente", "PDF"]
    assert v["testigos"].tolist() == ["", "PDF:pdf_vecino_cero"]


def test_pdf_vecino_cero_vale_en_su_par():
    # intercambio (a <-> b): las dos filas comparten cuentas y el voto debil vale para ambas
    c = pd.DataFrame([_fila(codigo="A", monto_de="B", persistente=True),
                      _fila(codigo="B", monto_de="A", voto_pdf_vecino=True)])
    assert m.lado_de(c)["lado"].tolist() == ["PDF", "PDF"]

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

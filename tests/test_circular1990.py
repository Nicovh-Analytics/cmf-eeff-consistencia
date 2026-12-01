import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("c90", Path(__file__).parents[1] / "validaciones/formato/03q_circular1990.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

TABLA = """Valorización fondos tipo 1, según circular N ° 1990 A TIR de
compra M$
A tasa de
mercado M$ Diferencia M$
Depósitos y/o pagares de bancos e instituciones financieras 783.960.764 783.959.521 (1.243)
Bonos de bancos e instituciones financieras - - -
Pagarés de empresas 1.477 1.477 -
Otros instrumentos e inversiones financieras 81.704.326 81.704.326 -
TOTALES 865.666.567 865.665.323 (1.243)
"""


def test_lee_la_fila_de_totales_y_las_filas():
    (glosa, tir, mer, dif, suma, _), = m.tablas(TABLA)
    assert (glosa, tir, mer, dif, suma) == ("TOTALES", 865666567, 865665323, -1243, 1243)
    assert m.clasificar(tir, mer, dif, suma)[0] == "ok"


def test_politica_sin_tabla_no_es_tabla():
    txt = ("Desviaciones superiores a un 0,1% del valor presente de la cartera valorizados sus instrumentos a TIR de "
           "compra o a la ultima tasa de valorizacion, respecto a su valorizacion a tasa de mercado. En este caso")
    assert m.tablas(txt) == []


def test_clases():
    assert m.clasificar(493719500, 537310456, 43590956, None)[0] == "incoherente"     # 8,1%
    assert m.clasificar(415532994, 414986953, -546041, None)[0] == "desviacion"       # 0,13%
    assert m.clasificar(376419293, 376207806, 148487, None)[0] == "aritmetica"
    assert m.clasificar(166899658, 166918865, -27839, 27839)[0] == "metodo"           # suma en valor absoluto
    assert m.clasificar(100, 100, None, None)[0] == "ok"

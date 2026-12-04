import importlib

m = importlib.import_module("validaciones.formato.03s_cuotas_estadistica")

CUOTAS = """Al 31 de diciembre de 2023 y 2022, las cuotas en circulacion se componen de la siguiente manera:
Al 31 de diciembre de 2023:
Serie Clasica 1.451,4023 9.876.965,4927 14.335.451
Serie Web 1.115,5046 2.443.994,7383 2.726.287
Serie SBK - - -
Totales 12.320.960,2310 17.061.738
Al 31 de diciembre de 2022:
Serie Clasica 1.400,7973 7.077.936,3365 9.914.754
"""


def test_cuotas_suma_las_series_del_anio_y_no_las_del_anterior():
    rs = m.renglones_cuotas(CUOTAS, 2023)
    assert len(rs) == 2 and rs[0][1] == 14335451
    an, ar = m.chequear_cuotas(CUOTAS, 2023, 14335451 + 2726287)
    assert an["clase"] == "ok" and ar["clase"] == "ok"


def test_cuotas_sin_monto_y_activo_neto_distinto():
    txt = "Nombre Serie Cuotas Circulacion Valor Cuota\nAPV 2.119.130,6716 1.725,8419\nINVERSIONISTA 6.045.215,9149 1.537,5917\n"
    an, ar = m.chequear_cuotas(txt, 2020, 12_952_358)     # 3.657.304 + 9.295.054
    assert an["clase"] == "ok" and ar["clase"] == "sin_lectura"
    an2, _ = m.chequear_cuotas(txt, 2020, 9_000_000)
    assert an2["clase"] == "no_cuadra"


def test_estadistica_diciembre_dos_series_en_una_linea():
    txt = ("Nov-20 1.390,0743 235.145.021 927.800 4.083 Nov-20 1.480,3903 235.145.021 596.315 494\n"
           "Dic-20 1.393,1168 234.214.440 1.022.874 4.130 Dic-20 1.484,2589 234.214.440 654.297 511\n")
    assert m.totales_diciembre(txt) == [234214440, 234214440]
    assert m.chequear_estadistica(txt, 234214440, None)["clase"] == "ok"
    assert m.chequear_estadistica("DICIEMBRE 1.279,5406 9.360.257 3.066 2.198", 9360257, None)["clase"] == "ok"
    assert m.chequear_estadistica("Diciembre 1.002,0723 1.217.354 303 44", 1300000, 1217354)["clase"] == "solo_anterior"

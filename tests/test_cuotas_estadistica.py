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
    assert len(rs) == 2 and rs[0][1] == 14335451 and rs[0][2] == "CLASICA"
    se, ar = m.chequear_cuotas(CUOTAS, 2023, [14335451, 2726287])
    assert se["clase"] == "ok" and ar["clase"] == "ok"
    se, _ = m.chequear_cuotas(CUOTAS, 2023, [("Clasica", 14335451), ("WEB", 2900000)])   # una serie no corresponde
    assert se["clase"] == "no_cuadra" and "WEB (2,726,287)" in se["detalle"] and "WEB (2,900,000)" in se["detalle"]
    assert se["misma_serie"] and "misma serie: WEB" in se["detalle"]
    se, _ = m.chequear_cuotas(CUOTAS, 2023, [14335451, 2726287, 50000])   # serie del XML sin renglon leido
    assert se["clase"] == "parcial"
    se, _ = m.chequear_cuotas(CUOTAS, 2023, [5000, 6000])                  # ninguna: no se leyo, no es error
    assert se["clase"] == "sin_lectura"


def test_cuotas_sin_monto_y_activo_neto_distinto():
    txt = "Nombre Serie Cuotas Circulacion Valor Cuota\nAPV 2.119.130,6716 1.725,8419\nINVERSIONISTA 6.045.215,9149 1.537,5917\n"
    se, ar = m.chequear_cuotas(txt, 2020, [3_657_304, 9_295_054])
    assert se["clase"] == "ok" and ar["clase"] == "sin_lectura"


def test_aritmetica_ignora_montos_que_no_son_de_la_serie():
    txt = ("Serie A 1.000,0000 400,0000 1.000\nSerie B 1.000,0000 1.000,0000 1.050\n"        # 400 vs 1.000
           "Serie C 1.000,0000 195.000,0000 200.000\nSerie D 1.000,0000 4.054,4000 4.053\n")  # redondo; redondeo
    _, ar = m.chequear_cuotas(txt, 2020, [])
    assert ar["clase"] == "no_cuadra" and ar["valor_nota"] == 2 and ar["detalle"] == "1,000 vs 1,050 (un digito)"


def test_aritmetica_desvio_y_digitacion():
    desvio = "Serie A 1.000,0000 2.186.512,0000 2.186.269\n"                  # 0,011%: valor cuota publicado
    _, ar = m.chequear_cuotas(desvio, 2020, [])
    assert ar["clase"] == "desvio"
    traspuesto = "Serie A 620,7199 49.436,8419 30.668\nSerie B 640,2405 26.993,4029 17.282\n"   # 30.686 vs 30.668
    _, ar = m.chequear_cuotas(traspuesto, 2020, [])
    assert ar["clase"] == "no_cuadra" and "digitos traspuestos" in ar["detalle"]
    assert m.digitacion(96971087, 97971087) == "un digito" and m.digitacion(1234, 1240) == ""


def test_estadistica_diciembre_dos_series_en_una_linea():
    txt = ("Nov-20 1.390,0743 235.145.021 927.800 4.083 Nov-20 1.480,3903 235.145.021 596.315 494\n"
           "Dic-20 1.393,1168 234.214.440 1.022.874 4.130 Dic-20 1.484,2589 234.214.440 654.297 511\n")
    assert m.totales_diciembre(txt) == [234214440, 234214440]
    assert m.chequear_estadistica(txt, 234214440, None)["clase"] == "ok"
    assert m.chequear_estadistica("DICIEMBRE 1.279,5406 9.360.257 3.066 2.198", 9360257, None)["clase"] == "ok"
    assert m.chequear_estadistica("Diciembre 1.002,0723 1.217.354 303 44", 1300000, 1217354)["clase"] == "solo_anterior"


def test_estadistica_patrimonio_por_serie_suma_el_total():
    txt = "Diciembre 1.000,0000 6.000.000 10.000 5\nDiciembre 2.000,0000 4.000.000 5.000 3\n"
    assert m.chequear_estadistica(txt, 10_050_000, None, 10_000_000)["clase"] == "ok_suma"


def test_estadistica_lejos_es_lectura():
    assert m.chequear_estadistica("Diciembre 1.000,0000 16.968 10 5", 1_743_505, None)["clase"] == "sin_lectura"
    assert m.chequear_estadistica("Diciembre 1.000,0000 10.543.642 10 5", 10_977_232, None)["clase"] == "no_cuadra"


def test_serie_chica_calza_por_redondeo():
    txt = "Serie A 1.000,0000 14.335.451,0000\nSerie Z 1.000,0000 114,6000\n"
    se, _ = m.chequear_cuotas(txt, 2024, [14_335_451, 115])
    assert se["clase"] == "ok"


LADO_A_LADO = """Al 31 de diciembre de 2022 y 2021 las cuotas en circulacion de la Serie y valor cuota se indican a continuacion:
2022 2021
Serie Cuotas en circulacion Valor Cuota $ Serie Cuotas en circulacion Valor Cuota $
F1 - - F1 16.060.580,4523 -
F4 14.472.411,0809 1.693,2471 F4 4.640.097,9780 -
F5 30.277.970,3404 1.788,2862 F5 15.154.372,6039 1.581,1511
IT 4.860.325 1.382,7016 IT - 1.261,9456
D1 0,0000 - D1 7.662.223,2222 1.098,9035
"""


def test_cuotas_con_los_dos_anios_lado_a_lado():
    rs = m.renglones_cuotas(LADO_A_LADO, 2022)
    assert [e for _, _, e in rs] == ["F4", "F5", "IT"]     # IT: cuotas enteras (4.860.325) con valor cuota
    assert abs(rs[0][0] / 1000 - 14472411.0809 * 1693.2471 / 1000) < 1
    f4, f5 = 14472411.0809 * 1693.2471 / 1000, 30277970.3404 * 1788.2862 / 1000
    se, _ = m.chequear_cuotas(LADO_A_LADO, 2022, [f4, f5])
    assert se["clase"] == "ok"
    al_reves = LADO_A_LADO.replace("2022 2021", "2021 2022")
    assert len(m.renglones_cuotas(al_reves, 2022)) == 2   # toma la mitad derecha: F5 y D1 de 2021


def test_estadistica_total_activo_o_activo_neto():
    # pasivos relevantes: TA 1.000.000, AN 900.000
    ta = m.chequear_estadistica("Diciembre 1.000,0000 1.000.000 10 5", 1_000_000, None, 900_000)
    an = m.chequear_estadistica("Diciembre 1.000,0000 900.000 10 5", 1_000_000, None, 900_000)
    assert (ta["clase"], ta["coincide_con"], an["clase"], an["coincide_con"]) == ("ok", "TA", "ok", "AN")
    assert ta["distinguible"]
    # suma acumulada de la tabla del anio t, seguida de la del anio anterior (552.671 vs 552.672)
    txt = "Diciembre 1,0000 300.000 1 1\nDiciembre 1,0000 252.671 1 1\nDiciembre 1,0000 700.000 1 1\nDiciembre 1,0000 776.737 1 1"
    r = m.chequear_estadistica(txt, 552_672, 1_476_737, 540_000)
    assert r["clase"] == "ok_suma" and r["coincide_con"] == "TA"


def test_cuotas_enteras_lado_a_lado_sin_repetir_etiqueta():
    txt = ("Los datos de cuotas y valor cuota al 31 de diciembre de 2022 y 2021, son los siguientes:\n"
           "31.12.2022 31.12.2021\nSerie N Cuotas Valor Cuota $ N Cuotas Valor Cuota $\n"
           "A 807.382 1.181,9991 1.034.361 956,6275\nH 3.082 1.259,0704 - -\n"
           "Saldo de Inicio al 01.01.2022 1.034.361 3.230.512 4.262.109\n")
    rs = m.renglones_cuotas(txt, 2022)
    assert [e for _, _, e in rs] == ["A", "H"]
    se, ar = m.chequear_cuotas(txt, 2022, [("A", 954_324), ("H", 3_880)])
    assert se["clase"] == "ok" and ar["clase"] == "sin_lectura"


def test_seccion_del_anio_anterior_primero():
    txt = ("Al 31 de diciembre de 2024:\nSerie A 1.000,0000 1.000,0000\n"
           "Al 31 de diciembre de 2025:\nSerie A 1.100,0000 1.000,0000\n")
    rs = m.renglones_cuotas(txt, 2025)
    assert len(rs) == 1 and abs(rs[0][0] - 1_100_000) < 1


def test_renglon_de_movimiento_no_es_serie():
    txt = "Cuotas suscritas 92.377,4024 20.876,0321\nSerie A 620,7199 49.436,8419 30.686\n"
    assert [e for _, _, e in m.renglones_cuotas(txt, 2020)] == ["A"]


def test_redondeo_en_el_ultimo_digito_no_es_digitacion():
    txt = "Serie A 1.000,0000 1.040.074,7610 1.040.074.765\n"          # producto 1.040.074.761 vs 765: redondeo
    _, ar = m.chequear_cuotas(txt, 2020, [])
    assert ar["clase"] == "desvio"


def test_partes_del_resultado():
    import pandas as pd
    from comun.partes import es_contenido_nota
    c = pd.DataFrame({"linea_raiz": ["nota_cuotas", "activo_neto", "x", "nota_circular1990", "Efectivo", "x"],
                      "tipo": ["error_PDF", "error_XML", "nota_cuotas_serie", "error_PDF", "referencia_nota",
                               "documento_borrador"]})
    assert es_contenido_nota(c).tolist() == [True, False, True, True, True, False]

"""Correcciones del diag_plantilla (2026-12-10): nota de conciliacion IFRS con OCR, encabezado 2011 en dos
alturas, borde de tabla pegado al monto en OCR."""
from comun.lector import es_transicion
from comun.lector_espacial import filas_espaciales, normalizar_ocr


def test_conciliacion_ifrs_con_columnas_partidas_por_ocr():
    filas = [("Conciliación de estado de situación financiera al de diciembre de", None, None, ""),
             ("Principios Efecto de la", None, None, ""), ("contables transición a", None, None, ""),
             ("ACTIVO chilenos IFRS IFRS", None, None, ""), ("Efectivo y efectivo equivalente", 39110, 39110, "")]
    assert es_transicion(filas)


def test_estado_normal_no_es_transicion():
    filas = [("Estado de Situación Financiera", None, None, ""), ("Al 31 de diciembre de 2011", None, None, ""),
             ("Efectivo y efectivo equivalente", 10, 20, "")]
    assert not es_transicion(filas)


def _w(t, x1, top):
    return [t, x1 - 8 * len(t) / 2, float(x1), float(top), float(top) + 8]


def test_2011_tres_columnas_con_anios_en_alturas_distintas():
    pal = [_w("2011", 445, 118), _w("2010", 495, 118), _w("2010", 561, 114),
           ["Total", 50.0, 80.0, 324.0, 332.0], ["Activo", 85.0, 120.0, 324.0, 332.0],
           _w("49.368.342", 453, 324), _w("108.900.350", 513, 324), _w("102.696.775", 576, 324),
           ["Rescates", 50.0, 90.0, 402.0, 410.0], ["por", 92.0, 105.0, 402.0, 410.0], ["pagar", 107.0, 130.0, 402.0, 410.0],
           _w("258.401", 453, 402), _w("710.874", 513, 402), _w("462.094", 576, 402)]
    filas, _ = filas_espaciales({"ancho": 612, "palabras": pal})
    tot = next(f for f in filas if "Total" in f[0])
    assert (tot[1], tot[2]) == (49368342, 108900350)


def test_borde_de_tabla_pegado_al_monto_ocr():
    pg = {"palabras": [["(424.656.326)|", 0, 1, 0, 1, 90], ["|(2.535,203)|", 0, 1, 0, 1, 56], ["|", 0, 1, 0, 1, 50]]}
    normalizar_ocr(pg)
    assert [w[0] for w in pg["palabras"]] == ["(424.656.326)", "(2.535.203)", "|"]

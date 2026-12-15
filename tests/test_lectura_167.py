"""Muestra OCR v2.7 (2026-12-11): grupo de miles partido en dos palabras, anio del encabezado 2011 centrado
sobre una columna ancha, montos del ECP 3-5 pt fuera de la linea de su glosa."""
from comun.lector_espacial import filas_espaciales, normalizar_ocr
from comun.lector_multicolumna import filas_multicolumna


def _w(t, x1, top, conf=95):
    return [t, x1 - 5.5 * len(t), float(x1), float(top), float(top) + 8, conf]


def test_grupo_de_miles_partido_se_une():
    pg = {"palabras": [_w("50.032", 300, 100), ["665", 303.0, 320.0, 100.5, 108.5, 90],
                       _w("45", 400, 120), ["123.456", 404.0, 440.0, 120.0, 128.0, 80]]}
    normalizar_ocr(pg)
    assert sorted(w[0] for w in pg["palabras"]) == ["45.123.456", "50.032.665"]


def test_montos_de_columnas_distintas_no_se_unen():
    pg = {"palabras": [_w("1.234", 300, 100), _w("567", 360, 100), _w("2011", 200, 50), _w("010", 206, 50)]}
    normalizar_ocr(pg)
    assert sorted(w[0] for w in pg["palabras"]) == ["010", "1.234", "2011", "567"]


def test_2011_anio_centrado_a_24_pt_de_la_franja():
    pal = [_w("2011", 376, 126), _w("2010", 458, 126), _w("2010", 535, 126),
           ["TOTAL", 50.0, 80.0, 227.0, 235.0, 95], ["ACTIVO", 85.0, 120.0, 227.0, 235.0, 95],
           _w("34.492", 400, 227), _w("38.888", 482, 227), _w("30.483", 552, 227),
           ["Rescate", 50.0, 90.0, 281.0, 289.0, 95], _w("138", 400, 281), _w("23", 481, 281), _w("29", 552, 281),
           ["Efectivo", 50.0, 90.0, 151.0, 159.0, 95], _w("311", 399, 151), _w("124", 482, 151), _w("331", 552, 151)]
    filas, _ = filas_espaciales({"ancho": 612, "palabras": pal})
    tot = next(f for f in filas if "TOTAL" in f[0])
    assert (tot[1], tot[2]) == (34492, 38888)


def test_ecp_ocr_montos_fuera_de_la_linea_de_su_glosa():
    """Montos 3-4 pt arriba de la glosa (ECP OCR de 2012): el inicio no toma los aportes."""
    def fila(glosa, y_glosa, montos, y_montos):
        ws = [[p, 40.0 + 30 * i, 65.0 + 30 * i, float(y_glosa), float(y_glosa) + 8, 95] for i, p in enumerate(glosa.split())]
        return ws + [_w(m, x, y_montos) for m, x in zip(montos, (369, 428, 492, 722))]
    pal = (fila("Activo neto al 1 de enero", 158.6, ["2.056.823", "602.468", "461.141", "3.120.432"], 154.6)
           + [_w("-", 612, 158.6)]
           + fila("Aportes de cuotas", 175.4, ["1.177.830", "598.907", "221.757", "1.998.504"], 171.2)
           + [_w("-", 612, 175.4)]
           + fila("Rescates de cuotas", 183.5, ["(1.096.733)", "(405.986)", "(371.900)", "(1.874.619)"], 180.1))
    renglones, franjas = filas_multicolumna({"ancho": 792, "palabras": pal, "origen": "ocr"})
    por_glosa = {r["glosa"].split()[0]: r["vals"] for r in renglones if r["glosa"]}
    assert por_glosa["Activo"][len(franjas) - 1] == 3120432
    assert por_glosa["Aportes"][len(franjas) - 1] == 1998504

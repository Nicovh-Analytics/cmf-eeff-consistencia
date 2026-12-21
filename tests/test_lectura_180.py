"""Cifra desplazada en vertical (tandas 1 y 2, 2026-12): coordenadas reales de tres ERI, recortadas.
Dos son lectura (la cifra es de su glosa y el lector no la ubicaba); dos son error del PDF y no se tocan."""
from comun.lector_espacial import filas_espaciales


def _w(t, x1, top):
    return [t, x1 - 5.5 * len(t), float(x1), float(top), float(top) + 8]


def _glosa(texto, top, x0=80.0):
    out, x = [], x0
    for p in texto.split():
        out.append([p, x, x + 5.5 * len(p), float(top), float(top) + 8])
        x += 5.5 * len(p) + 3
    return out


def _leer(pal):
    filas, _ = filas_espaciales({"ancho": 612, "palabras": pal})
    return {g: (a, b) for g, a, b, _ in filas if g}


def _encabezado():
    return (_glosa("Intereses y reajustes", 196) + [_w("76.880", 451, 196), _w("76.070", 539, 196)]
            + _glosa("Total ingresos de la operacion", 332) + [_w("252.639", 451, 332), _w("(298.870)", 539, 332)])


def test_anterior_14_pt_sobre_su_glosa_baja_a_ella():
    """(436.007) a 14 pt sobre "Utilidad ... ante impuesto", cuyo actual esta 7 pt arriba: antes quedaba en una
    fila sin glosa y la utilidad del anterior en 0."""
    pal = (_encabezado()
           + _glosa("Comision de administracion", 373) + [_w("(124.945)", 451, 373), _w("(137.137)", 539, 373)]
           + _glosa("Total gastos de operacion", 426) + [_w("(124.945)", 451, 426), _w("(137.137)", 539, 426)]
           + [_w("(436.007)", 539, 440), _w("127.694", 451, 447)]
           + _glosa("Utilidad (perdida) de la operacion ante impuesto", 454)
           + _glosa("Impuesto a las ganancias por inversion en el exterior", 480) + [_w("-", 451, 480), _w("-", 539, 480)])
    f = _leer(pal)
    assert f["Utilidad (perdida) de la operacion ante impuesto"] == (127694, -436007)
    assert f["Total gastos de operacion"] == (-124945, -137137)


def test_glosa_de_tres_lineas_con_cada_columna_en_una_linea():
    """"...antes de distribucion de 5.264.365" / "beneficios (6.629.247)": antes el anterior quedaba en una fila
    "beneficios" aparte y la identidad del anterior en 0."""
    pal = (_encabezado()
           + _glosa("Utilidad de la operacion despues de impuestos", 401) + [_w("5.264.365", 471, 401), _w("(6.629.247)", 556, 401)]
           + _glosa("Aumento de activo neto atribuible a participes originado por", 420)
           + _glosa("actividades de la operacion antes de distribucion de", 433) + [_w("5.264.365", 471, 433)]
           + _glosa("beneficios", 446) + [_w("(6.629.247)", 556, 446)]
           + _glosa("Distribucion de beneficios", 458) + [_w("-", 471, 458), _w("-", 556, 458)])
    f = _leer(pal)
    glosa = next(g for g in f if "antes de distribucion" in g)
    assert glosa.endswith("beneficios")
    assert f[glosa] == (5264365, -6629247)
    assert f["Distribucion de beneficios"] == (0, 0)


def test_continuacion_con_las_dos_columnas_es_otra_linea():
    """Si la fila de abajo trae una columna que la de arriba ya tiene, no se une."""
    pal = (_encabezado()
           + _glosa("Cambios netos en valor razonable", 236) + [_w("7.166.643", 471, 236)]
           + _glosa("resultados", 248) + [_w("100", 471, 248), _w("431.592", 556, 248)])
    f = _leer(pal)
    assert f["Cambios netos en valor razonable"] == (7166643, 0)
    assert f["resultados"] == (100, 431592)


def test_monto_en_la_linea_de_distribucion_sin_guion_no_se_mueve():
    """Veredicto error_pdf (tanda 2): la cifra esta en la linea de "Distribucion de beneficios" y el bloque de
    dos lineas de arriba queda sin cifra ni guion. Una persona la lee en la distribucion: no se reasigna."""
    pal = (_encabezado()
           + _glosa("Utilidad de la operacion despues de impuesto", 460) + [_w("9.035.480", 487, 460), _w("3.580.366", 545, 460)]
           + _glosa("Aumento de activo neto atribuible a participes originado por", 495)
           + _glosa("Actividades de la operacion antes de distribucion de beneficios", 506)
           + _glosa("Distribucion de beneficios", 518) + [_w("9.035.480", 487, 518), _w("3.580.366", 545, 518)])
    f = _leer(pal)
    assert f["Distribucion de beneficios"] == (9035480, 3580366)


def test_glosa_con_guion_propio_no_recibe_el_monto_de_abajo():
    """Veredicto error_pdf (tanda 2): "Utilidad ... antes de impuesto" con "-" y el resultado en la linea del impuesto."""
    pal = (_encabezado()
           + _glosa("Total gastos de operacion", 400) + [_w("(150.042)", 451, 400), _w("(550.871)", 539, 400)]
           + _glosa("Utilidad (perdida) de la operacion antes de impuesto", 420) + [_w("-", 451, 420), _w("-", 539, 420)]
           + _glosa("Impuestos a las ganancias por inversion en el exterior", 432)
           + [_w("499.004", 451, 432), _w("(3.893.481)", 539, 432)])
    f = _leer(pal)
    assert f["Utilidad (perdida) de la operacion antes de impuesto"] == (0, 0)
    assert f["Impuestos a las ganancias por inversion en el exterior"] == (499004, -3893481)


def test_guion_suelto_no_baja_al_rotulo_de_dos_lineas():
    """Un "-" suelto entre los rescates y "FLUJO NETO USADO EN ACTIVIDADES DE" / "FINANCIAMIENTO": no baja a la
    primera linea del rotulo (dejaba el subtotal de financiamiento en 0)."""
    pal = (_encabezado()
           + _glosa("Rescates de cuotas en circulacion", 453) + [_w("(800.964.956)", 455, 453), _w("(412.694.039)", 552, 453)]
           + [_w("-", 455, 466)]
           + _glosa("FLUJO NETO USADO EN ACTIVIDADES DE", 479)
           + _glosa("FINANCIAMIENTO", 492) + [_w("(21.057.655)", 455, 492), _w("45.300.963", 552, 492)])
    filas, _ = filas_espaciales({"ancho": 612, "palabras": pal})
    rot = next(f for f in filas if f[0] == "FLUJO NETO USADO EN ACTIVIDADES DE")
    assert (rot[1], rot[2]) == (None, None)


def test_monto_entre_dos_lineas_baja_si_la_de_arriba_tiene_guion():
    """"Rescates por pagar -" / "2.203" a 13 pt de las dos / "Remuneraciones ..." sin monto: es de la de abajo."""
    pal = (_encabezado()
           + _glosa("Rescates por pagar", 509) + [_w("-", 476, 509)]
           + [_w("2.203", 476, 522)]
           + _glosa("Remuneraciones Sociedad Administradora", 535)
           + _glosa("Total pasivos", 561) + [_w("2.203", 476, 561)])
    f = _leer(pal)
    assert f["Rescates por pagar"] == (0, 0)
    assert f["Remuneraciones Sociedad Administradora"] == (2203, 0)

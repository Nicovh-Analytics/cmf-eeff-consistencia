"""03n: partir las notas por su encabezado."""
import importlib

m = importlib.import_module("extraccion.03n_notas")


def test_partir_salta_el_indice():
    pags = ["INDICE\nNotas a los estados financieros\nNota 1 Informacion general ........ 12\n"
            "Nota 2 Criterios contables ......... 13\n",
            "NOTAS A LOS ESTADOS FINANCIEROS\nNOTA 1 - INFORMACION GENERAL\nEl Fondo es un fondo mutuo...\n"
            "NOTA 2 - RESUMEN DE CRITERIOS CONTABLES SIGNIFICATIVOS\nLos estados se preparan al 3 de enero...\n",
            "NOTA 3 - CAMBIOS CONTABLES\nNo hay.\n5. Activos financieros a valor razonable\nCartera: 1.234\n"]
    n = m.partir(pags)
    assert [x[0] for x in n] == [1, 2, 3, 5]
    assert n[0][1].startswith("INFORMACION GENERAL") and n[0][2] == 2
    assert "Cartera: 1.234" in n[3][3]


def test_indice_sin_puntos_continuacion_y_listas():
    indice = "NOTAS A LOS ESTADOS FINANCIEROS\n" + "".join(f"{i}. TITULO {i}\n" for i in range(1, 8))
    cuerpo = ("1. INFORMACION GENERAL\nEl fondo es un fondo mutuo de deuda con texto suficiente para no ser indice.\n"
              "2. CRITERIOS CONTABLES\nTexto largo de criterios contables significativos del fondo mutuo.\n"
              "3. POLITICA DE INVERSION\nTexto de la politica de inversion del fondo con sus limites.\n"
              "4 No se contemplan para este fondo limites adicionales a los del reglamento\n"
              "26 NOTA 3 POLITICA DE INVERSION (CONTINUACION)\nmas texto de la politica de inversion del fondo.\n"
              "4. ADMINISTRACION DE RIESGOS\nTexto de riesgos del fondo mutuo con detalle suficiente.\n")
    n = m.partir([indice, cuerpo])
    assert [x[0] for x in n] == [1, 2, 3, 4]
    assert n[3][1] == "ADMINISTRACION DE RIESGOS" and "continuacion" in n[2][3].lower()


def test_regla_oracion_anota_rechazos():
    cuerpo = ("NOTAS A LOS ESTADOS FINANCIEROS\n1. INFORMACION GENERAL\nEl fondo es un fondo mutuo con texto suficiente.\n"
              "2. CRITERIOS CONTABLES\nTexto largo de criterios contables significativos del fondo mutuo.\n"
              "3. Politica de inversion, limites y excesos\nTexto de la politica de inversion del fondo.\n"
              "4. RIESGOS\nTexto de riesgos del fondo mutuo con detalle suficiente.\n")
    rech = []
    con, sin = m.partir([cuerpo], True, rech), m.partir([cuerpo], False)
    assert [x[0] for x in con] == [1, 2, 4] and [x[0] for x in sin] == [1, 2, 3, 4]
    assert [n for n, _, mot in rech if mot == "oracion"] == [3]


def test_nota_sola_con_titulo_en_la_linea_siguiente():
    cuerpo = ("NOTAS A LOS ESTADOS FINANCIEROS\nNOTA 1\nINFORMACION GENERAL\nEl fondo es un fondo mutuo con texto.\n"
              "NOTA 2\nCRITERIOS CONTABLES\nTexto largo de criterios contables significativos del fondo.\n"
              "NOTA 3\nPOLITICA DE INVERSION\nTexto de la politica de inversion del fondo con sus limites.\n")
    traza = []
    n = m.partir([cuerpo], True, traza)
    assert [x[0] for x in n] == [1, 2, 3] and n[1][1] == "CRITERIOS CONTABLES"
    assert any(mot == "ok" for _, _, mot in traza)


def test_titulo_entre_parentesis_y_encabezado_de_pagina():
    cab = "FONDO MUTUO EJEMPLO DE PRUEBA\n"
    cuerpo = ("NOTAS A LOS ESTADOS FINANCIEROS\n(1) Informacion general\nEl fondo es un fondo mutuo con texto.\n"
              f"2 {cab}(2) Resumen de criterios contables\nTexto largo de criterios contables del fondo mutuo.\n"
              f"3 {cab}4 (3) Cambios contables\nNo hubo cambios contables en el ejercicio informado.\n"
              f"4 {cab}(4) Politica de inversion\nTexto de la politica de inversion del fondo.\n")
    traza = []
    n = m.partir([cuerpo], True, traza)
    assert [x[0] for x in n] == [1, 2, 3, 4] and n[2][1] == "Cambios contables"
    assert any(mot == "encabezado de pagina" for _, _, mot in traza)


def test_titulo_de_nota_repetido_no_es_encabezado_de_pagina():
    t7 = "NOTA 3 - ACTIVOS FINANCIEROS A VALOR RAZONABLE\n"
    cuerpo = ("NOTAS A LOS ESTADOS FINANCIEROS\nNOTA 1 - POLITICA DE INVERSION\nTexto de la politica de inversion.\n"
              "NOTA 2 - RIESGOS\nTexto de la administracion de riesgos del fondo mutuo.\n" + t7 +
              "Cartera de instrumentos 1.234.567 al cierre.\n" + t7 + "mas cartera.\n" + t7 + "aun mas cartera.\n"
              "NOTA 4 - CUENTAS POR COBRAR\nNo hay saldos que informar en el ejercicio.\n")
    traza = []
    m.cabezas(cuerpo, 0, True, traza)
    assert not any(mot == "encabezado de pagina" for _, _, mot in traza)
    assert [n for n, _, mot in traza if mot == "ok"] == [1, 2, 3, 4]


def test_nota_1_antes_del_rotulo_en_la_misma_pagina():
    pag1 = "Estados financieros\n"
    pag2 = ("Nota 1 Informacion General\nEl fondo es un fondo mutuo con texto suficiente.\n"
            "NOTAS A LOS ESTADOS FINANCIEROS\n"
            "Nota 2 Bases de Preparacion\nTexto de las bases de preparacion del fondo.\n"
            "Nota 3 Criterios Contables\nTexto de los criterios contables del fondo mutuo.\n")
    n = m.partir([pag1, pag2])
    assert [x[0] for x in n] == [1, 2, 3]


def test_cadena_que_parte_en_la_nota_2():
    cuerpo = ("NOTAS A LOS ESTADOS FINANCIEROS\nNota 2 Bases de Preparacion\nTexto de las bases de preparacion.\n"
              "Nota 3 Criterios Contables\nTexto de los criterios contables del fondo mutuo.\n"
              "Nota4 Cambios Contables\nNo hubo cambios contables en el ejercicio.\n")
    assert [x[0] for x in m.partir([cuerpo])] == [2, 3, 4]
    # sin "Nota" delante, un 2 suelto no abre la cadena
    assert m.partir(["NOTAS A LOS ESTADOS FINANCIEROS\n2. Algo\ntexto\n3. Otro\ntexto\n4. Mas\ntexto\n"]) == []


def test_numero_de_pagina_delante_del_numero_de_nota():
    # una administradora: "35 (8) Activos..." y sus continuaciones en paginas 36 y 37; el (9) largo sin coma es titulo
    cuerpo = ("NOTAS A LOS ESTADOS FINANCIEROS\n" + "".join(f"({i}) {t}\nTexto largo de la nota del fondo mutuo con varias palabras.\n" for i, t in
                      enumerate(["Informacion general", "Bases de preparacion", "Criterios contables",
                                 "Cambios contables", "Gestion de riesgo"], 1)) +
              "(6) Politica de inversion\nTexto de la politica de inversion.\n"
              "(7) Riesgos\nTexto de la administracion de riesgos del fondo mutuo.\n"
              "35 (8) Activos financieros a valor razonable con efecto en resultados\nCartera 1.234.\n"
              "36 (8) Activos financieros a valor razonable con efecto en resultados, continuacion\nmas.\n"
              "37 (8) Activos financieros a valor razonable con efecto en resultados, continuacion\nmas.\n"
              "(9) Activos financieros a valor razonable con efecto en resultados entregados en garantia\nNo hay.\n"
              "(10) Cuentas por cobrar\nNo hay saldos que informar.\n"
              "49 (11) Garantia constituida por la Sociedad Administradora en beneficio del Fondo (Articulo 12°\n"
              "Texto de la garantia del fondo.\n")
    traza = []
    m.cabezas(cuerpo, 0, True, traza)
    assert [n for n, _, mot in traza if mot == "ok"] == list(range(1, 12))
    assert [n for n, _, mot in traza if mot == "continuacion"] == [8, 8]


def test_ocr_coma_por_punto_en_el_encabezado():
    pags = ["NOTAS A LOS ESTADOS FINANCIEROS\n1. INFORMACION GENERAL\nEl fondo es un fondo mutuo con texto.\n"
            "2. CRITERIOS CONTABLES\nTexto de los criterios contables del fondo mutuo.\n"
            "3, CAMBIOS CONTABLES\nNo hubo cambios contables en el ejercicio.\n"
            "Se invierte en 4, 5 y 6 instrumentos.\n"]
    pags = [m.RE_COMA_OCR.sub(r"\1. ", x) for x in pags]
    assert [x[0] for x in m.partir(pags)] == [1, 2, 3]
    assert "en 4, 5 y 6" in pags[0]

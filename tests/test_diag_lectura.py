import importlib

h = importlib.import_module("herramientas.diag_lectura").huella


def test_un_digito_registra_esperado_a_leido():
    assert h(1834567, 1334567) == ("un_digito", "3->8")


def test_escala_y_cero():
    assert h(12345670, 1234567)[0] == "escala"
    assert h(0, 45)[0] == "cero"


def test_transposicion_y_digito_de_mas():
    assert h(12430, 12340) == ("transposicion", "34->43")
    assert h(123456, 12356)[0] == "digito_extra"
    assert h(12356, 123456)[0] == "digito_faltante"


def test_montos_cortos_no_son_un_digito():
    assert h(70, 50)[0] == "sin_huella"


def test_pegado():
    assert h(4575379564, 379564)[0] == "pegado"


def test_escala_con_redondeo():
    assert h(1235, 1234567) == ("escala", "/1000")

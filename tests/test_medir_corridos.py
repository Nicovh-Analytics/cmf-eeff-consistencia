"""herramientas/medir_corridos.py: clase de cada renglon corregido segun lo impreso antes de corregir."""
import copy

import pandas as pd

from comun.emparejar import _corregir_corridos
from herramientas.medir_corridos import clasificar, medir


def R(g, a, b):
    return dict(glosa=g, actual=a, anterior=b, metodo="espacial")


def _fila(actual, anterior, a_leido, b_leido):
    return pd.Series(dict(actual=actual, anterior=anterior, actual_leido=a_leido, anterior_leido=b_leido))


def test_clases():
    nan = float("nan")
    assert clasificar(_fila(900, 800, nan, nan)) == "sin_monto"
    assert clasificar(_fila(900, 800, 0, 0)) == "guion"
    assert clasificar(_fila(900, 800, 0, nan)) == "guion"
    assert clasificar(_fila(900, 800, 500, 400)) == "cifra_propia"
    assert clasificar(_fila(900, 800, 0, 400)) == "cifra_propia"      # el peor caso de las columnas
    assert clasificar(_fila(900, 800, 900, 800)) == "igual"


def test_medir_renglon_corregido():
    nan = float("nan")
    df = pd.DataFrame([dict(rut="X", anio=2020, estado="EFE", glosa="Venta", metodo="corrido",
                            actual=900, anterior=800, actual_leido=500, anterior_leido=400),
                       dict(rut="X", anio=2020, estado="EFE", glosa="Remuneraciones", metodo="glosa_partida",
                            actual=300, anterior=200, actual_leido=nan, anterior_leido=nan),
                       dict(rut="X", anio=2020, estado="EFE", glosa="", metodo="glosa_partida_origen",
                            actual=nan, anterior=nan, actual_leido=300, anterior_leido=200)])
    c = medir(df)
    assert list(c["clase"]) == ["cifra_propia", "sin_monto"]
    assert c["dif"].iloc[0] == 400


def test_xml_no_reemplaza_cifra_impresa():
    # (185) "Venta" trae su propia cifra (500) y la linea sin glosa de abajo la del XML (900): antes la
    # correccion reemplazaba lo impreso; ahora queda la cifra impresa (diferencia con el XML).
    rs = [R("Compra", 100, 90), R("Venta", 500, 400), R("", 900, 800), R("Intereses", 300, 200)]
    _corregir_corridos(rs, ["C", "V", None, "I"], {"C": (100, 90), "V": (900, 800), "I": (300, 200)})
    assert (rs[1]["actual"], rs[1]["metodo"]) == (500, "espacial")
    # tambien con un "-" impreso junto a la glosa
    rs = [R("Compra", 100, 90), R("Venta", 0, 0), R("", 900, 800)]
    _corregir_corridos(rs, ["C", "V", None], {"C": (100, 90), "V": (900, 800)})
    assert (rs[1]["actual"], rs[1]["metodo"]) == (0, "espacial")


def test_glosa_partida_se_sigue_llenando():
    # glosa sin montos y sus montos en la linea sin glosa de abajo: lectura, se corrige
    rs = [R("Compra", 100, 90), R("Remuneraciones Sociedad", None, None), R("Administradora", 900, 800)]
    _corregir_corridos(rs, ["C", "V", None], {"C": (100, 90), "V": (900, 800)})
    assert (rs[1]["actual"], rs[1]["metodo"]) == (900, "glosa_partida")


def test_sin_correccion_no_mide():
    rs = [R("Compra", 100, 90), R("Venta", 500, 400), R("", 900, 800)]
    _corregir_corridos(rs, ["C", "V", None], {"C": (100, 90), "V": (500, 400)})
    df = pd.DataFrame([dict(r, rut="X", anio=2020, estado="EFE") for r in rs])
    assert medir(df).empty

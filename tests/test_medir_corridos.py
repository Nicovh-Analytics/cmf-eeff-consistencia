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


def test_correccion_que_reemplaza_cifra_impresa():
    # "Venta" trae su propia cifra (500) y la linea sin glosa de abajo la del XML (900): la correccion
    # reemplaza lo impreso junto a la glosa. Es el caso que la medicion debe contar como cifra_propia.
    base = [R("Compra", 100, 90), R("Venta", 500, 400), R("", 900, 800), R("Intereses", 300, 200)]
    rs = copy.deepcopy(base)
    _corregir_corridos(rs, ["C", "V", None, "I"], {"C": (100, 90), "V": (900, 800), "I": (300, 200)})
    df = pd.DataFrame([dict(r, rut="X", anio=2020, estado="EFE") for r in rs])
    c = medir(df)
    assert list(c["glosa"]) == ["Venta"] and list(c["clase"]) == ["cifra_propia"]
    assert c["dif"].iloc[0] == 400


def test_sin_correccion_no_mide():
    rs = [R("Compra", 100, 90), R("Venta", 500, 400), R("", 900, 800)]
    _corregir_corridos(rs, ["C", "V", None], {"C": (100, 90), "V": (500, 400)})
    df = pd.DataFrame([dict(r, rut="X", anio=2020, estado="EFE") for r in rs])
    assert medir(df).empty

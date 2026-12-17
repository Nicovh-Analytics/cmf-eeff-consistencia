"""D-CU42: materialidad para todas las fuentes con diferencia numerica; fusion contada en las notas."""
import importlib

import pandas as pd

c = importlib.import_module("consolidacion.04c_casos_unicos")


def senales(filas):
    return pd.DataFrame(filas, columns=["fuente", "rut", "anio_doc", "nivel", "clase", "adif"])


def test_materialidad_por_moneda_y_fuente():
    t = senales([
        ("07", "A", 2018, "identidad", "error", 14.0),         # continuidad de 14 M$: inmaterial
        ("03d", "A", 2018, "linea", "error", 100.0),           # justo en el umbral: inmaterial
        ("03d", "A", 2018, "linea", "error", 101.0),           # sobre el umbral: sigue
        ("07", "B", 2018, "identidad", "error", 14.0),         # fondo en dolares (umbral 1): sigue
        ("03h", "A", 2018, "linea", "error", 14.0),            # fuente sin diferencia de monto: no se toca
        ("03f", "A", 2018, "documento", "error", 0.0),         # documento: no se toca
        ("03b", "A", 2018, "subtotal", "lectura", 5.0),        # no era error: no se toca
    ])
    out, bajo = c.aplicar_materialidad(t, {("A", 2018): "$$", ("B", 2018): "PROM"})
    assert list(out["clase"]) == ["inmaterial", "inmaterial", "error", "error", "error", "error", "lectura"]
    assert int(bajo.sum()) == 2


def test_fusion_en_nota_del_anio():
    nota = ("El Fondo inicio operaciones en 2000. Con fecha 22 de Marzo de 2014 el Fondo absorbio al Fondo "
            "X, pasando la totalidad de los activos y pasivos de este ultimo al primero.")
    assert c.fusion_en_nota(nota, 2014) is not None
    # la nota del anio siguiente repite la fusion del anterior: no explica un quiebre de ese anio
    otra = ("Con fecha 23 de marzo de 2017 se deposito el reglamento con motivo de la fusion del Fondo con "
            "otro fondo, que se materializo el 22 de abril de 2017." + " " * 300 + "Autorizados en 2019.")
    assert c.fusion_en_nota(otra, 2018) is None
    assert c.fusion_en_nota("Sin cambios relevantes durante 2018.", 2018) is None
    # texto del reglamento con una fecha cerca: no cuenta una fusion ocurrida
    regl = ("Con fecha 10 de enero de 2014 se deposito el reglamento: el Participe no debera pagar remuneracion "
            "para el caso que se rescaten cuotas del Fondo frente a una fusion o division del Fondo.")
    assert c.fusion_en_nota(regl, 2014) is None
    assert c.fusion_en_nota("Con fecha 22 de Marzo de 2014 el Fondo absorvio al Fondo X.", 2014)   # con v

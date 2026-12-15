import importlib

import pandas as pd

s = importlib.import_module("consolidacion.05s_segmentos")


def test_segmento():
    assert s.segmento(0, 0) == "limpio"
    assert s.segmento(0, 3) == "solo_hallazgo"
    assert s.segmento(1, 5) == "un_error"
    assert s.segmento(2, 0) == "varios_errores"


def casos():
    return pd.DataFrame([
        # fondo A 2020: dos errores en el EFE, un hallazgo en el ESF, uno de todo el documento
        ("A", 2020, "error_PDF", "EFE", "aumento_neto"),
        ("A", 2020, "error_XML", "EFE", "operacion"),
        ("A", 2020, "reclasificacion", "ESF", "otros_activos"),
        ("A", 2020, "documento_borrador", "todos", "documento"),
        # parte 2 y presentacion menor: no cuentan
        ("A", 2020, "error_PDF", "nota", "nota_cuotas"),
        ("A", 2020, "referencia_omitida", "ERI", "total_ingresos"),
        # fondo B 2021: un error en el ECP
        ("B", 2021, "error_PDF", "ECP", "total"),
    ], columns=["rut", "anio_doc", "tipo", "estado_raiz", "linea_raiz"])


def test_conteos_y_fondo_anio():
    n = s.conteos(casos())
    assert n.set_index(["rut", "anio", "estado"]).loc[("A", 2020, "EFE"), "n_err"] == 2
    assert ("A", 2020, "nota") not in set(map(tuple, n[["rut", "anio", "estado"]].values))
    assert n["n_err"].sum() == 3                        # el de la nota no cuenta
    inv = pd.DataFrame({"rut": ["A", "B", "C"], "anio": [2020, 2021, 2021], "lectura": ["texto", "ocr", "texto"],
                        "vig": ["VI", "NV", "VI"], "motivo": ["evaluable", "evaluable", "pdf_sin_estados"]})
    ecp = pd.Series({("B", 2021): "confiable"}, name="ecp")
    ecp.index.names = ["rut", "anio"]
    c = s.celdas(inv, n, ecp)
    assert len(c) == 8                                  # C no es legible: 2 fondo-anio x 4 estados
    seg = c.set_index(["rut", "estado"])["segmento"]
    assert seg[("A", "EFE")] == "varios_errores" and seg[("A", "ESF")] == "solo_hallazgo"
    assert seg[("A", "ERI")] == "limpio"                # la omision de nota es presentacion menor
    assert seg[("B", "ECP")] == "un_error"
    assert set(c[c["rut"] == "A"]["ecp"]) == {"sin_bloque"}
    f = s.fondo_anio(c, n).set_index("rut")
    assert f.loc["A", "n_hall"] == 2                    # reclasificacion + borrador de todo el documento
    assert f.loc["A", "segmento"] == "varios_errores" and f.loc["B", "segmento"] == "un_error"

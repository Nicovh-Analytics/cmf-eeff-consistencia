import importlib.util
from pathlib import Path

import pandas as pd

spec = importlib.util.spec_from_file_location("dg", Path(__file__).resolve().parents[1] / "herramientas/datos_graficos.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def test_tablas_tasas_sobre_legibles():
    inv = pd.DataFrame({"rut": ["A", "B", "C", "A", "B"], "anio": [2011, 2011, 2011, 2012, 2012],
                        "lectura": ["texto", "ocr", "-", "texto", "texto"]})
    cu = pd.DataFrame({"rut": ["A", "A", "B", "A"], "anio": [2011, 2011, 2011, 2012],
                       "tipo": ["error_PDF", "error_XML", "reexpresion", "error_cruce"],
                       "estado_raiz": ["ESF", "EFE", "ESF", "documento"], "linea_raiz": ["x"] * 4,
                       "mecanismo": ["interno", "entre_documentos", "-", "entre_documentos"]})
    t = m.tablas(cu, inv)
    a = t["anio"]
    assert a.loc[2011, "legibles"] == 2 and a.loc[2011, "pct_con_error"] == 50.0
    assert a.loc[2011, "errores_por_100"] == 100.0 and a.loc[2011, "pct_escaneado"] == 50.0
    assert a.loc[2011, "pct_con_error_texto"] == 100.0
    assert t["estado_documento"].loc["todos", "sin determinar"] == 1
    assert t["estado_documento"]["total"].sum() == 3
    assert t["mecanismo_documento"].loc["entre_documentos", "total"] == 2

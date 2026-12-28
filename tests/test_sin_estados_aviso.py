import importlib.util
from pathlib import Path

import pandas as pd

spec = importlib.util.spec_from_file_location(
    "f03f", Path(__file__).resolve().parents[1] / "validaciones/fidelidad/03f_documento.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def test_nuevos_sin_estados():
    previo = pd.DataFrame({"rut": ["A", "B"], "anio": [2011, 2012]})
    nuevo = pd.DataFrame({"rut": ["A", "C"], "anio": [2011, 2013]})
    assert m.nuevos_sin_estados(previo, nuevo) == {("C", 2013)}
    assert m.nuevos_sin_estados(previo, previo) == set()
    assert m.nuevos_sin_estados(None, nuevo) == {("A", 2011), ("C", 2013)}

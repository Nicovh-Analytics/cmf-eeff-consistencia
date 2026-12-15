"""diag_sin_estados (2026-12-11): pagina de estado con montos chicos (fondo de 11 dias en MUS$) y hallazgo
de documento para el PDF publicado sin estados."""
import importlib

ocr = importlib.import_module("validaciones.fidelidad.03a_ocr")


def _d(texto):
    return {"palabras": [[t, 0, 1, 0, 1, 95] for t in texto.split()]}


def test_estado_con_montos_chicos_se_guarda():
    esf = ("ESTADOS DE SITUACION FINANCIERA AL 31 DE DICIEMBRE DE 2012 ACTIVOS Efectivo 15 9 Activos 120 "
           "Total 129 PASIVOS Rescates 3 Remuneraciones 1 Total 4 Activo neto 125 (21) 7")
    assert ocr.es_pagina_de_estado(_d(esf))


def test_nota_sin_titulo_de_estado_no_se_guarda():
    nota = "NOTA 5 GESTION DE RIESGO 1.234.567 2.345.678 3.456.789 4.567.890 5.678.901 6.789.012"
    assert not ocr.es_pagina_de_estado(_d(nota))


def test_hallazgo_pdf_sin_estados(tmp_path, monkeypatch):
    import gzip
    import json
    import pandas as pd
    c = importlib.import_module("consolidacion.04c_casos_unicos")
    pd.DataFrame([dict(rut="A", anio=2011, pdf_paginas=32, pct_encontrado=39.1),
                  dict(rut="B", anio=2018, pdf_paginas=0, pct_encontrado=None),
                  dict(rut="C", anio=2011, pdf_paginas=None, pct_encontrado=None),
                  dict(rut="D", anio=2014, pdf_paginas=39, pct_encontrado=100.0),       # estados presentes
                  dict(rut="E", anio=2017, pdf_paginas=93, pct_encontrado=None)]         # OCR guardo estados
                 ).to_csv(tmp_path / "pdf_sin_estados.csv", index=False)
    d = tmp_path / "coords_pdf" / "E" / "2017"
    d.mkdir(parents=True)
    with gzip.open(d / "F.ocr.json.gz", "wt", encoding="utf-8") as f:
        json.dump({"paginas": {"4": {"palabras": []}}}, f)
    monkeypatch.setattr(c, "P", tmp_path)
    monkeypatch.setattr(c, "CMF_HOME", tmp_path)
    s = c.senales_sin_estados()
    assert list(s["rut"]) == ["A"] and s.iloc[0]["forma"] == "pdf_sin_estados/PDF"

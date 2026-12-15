"""
diag_sin_estados: por que un PDF queda sin ningun estado ubicado
================================================================

Para cada fondo-anio de procesado/pdf_sin_estados.csv (03f) dice en que paso se pierde:

  pdf        existe, bytes, paginas que abre pypdfium2 (0 o error: PDF danado, volver a bajarlo)
  texto      caracteres de texto en las primeras MAX_PAG paginas y cuantas no tienen ninguno
             (pagina imagen): un PDF con notas en texto y estados escaneados no entra al rescate OCR,
             porque el 03 lo ve "ok" y ubica como estados paginas de notas
  estado_03  estado del 03 en cruce_resumen (ok / sin_texto / sin_paginas_de_estados)
  coords     cache del 03a: paginas guardadas
  ocr        cache del 03a_ocr: error, paginas intentadas y guardadas (intentadas sin guardar: el filtro
             de titulo o montos las descarto)
  ocr_txt    texto OCR del 03n_ocr (lo usa el rescate para elegir paginas)

Uso:  PYTHONPATH=. python -u herramientas/diag_sin_estados.py
"""
import gzip
import json
from pathlib import Path

import pandas as pd

from config import CMF_HOME

P = CMF_HOME / "procesado"
ARCH = CMF_HOME / "archivos"
COORDS = CMF_HOME / "coords_pdf"
TXT_OCR = CMF_HOME / "texto_notas_ocr"
MAX_PAG = 15


def gz(ruta):
    try:
        with gzip.open(ruta, "rt", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError) as e:
        return {"error_lectura": type(e).__name__}


def pdf_info(ruta):
    import pypdfium2 as pdfium
    try:
        doc = pdfium.PdfDocument(str(ruta))
    except Exception as e:                         # noqa: BLE001  PDF danado
        return f"no abre ({type(e).__name__})", None
    n = len(doc)
    chars, vacias = 0, []
    for i in range(min(n, MAX_PAG)):
        t = doc[i].get_textpage().get_text_range() or ""
        k = len(t.strip())
        chars += k
        if k < 20:
            vacias.append(i + 1)
    doc.close()
    return n, (chars, vacias)


def main():
    s = pd.read_csv(P / "pdf_sin_estados.csv", dtype={"rut": str})
    res = pd.read_csv(P / "cruce_resumen.csv", dtype={"rut": str})
    res = res.drop_duplicates(["rut", "anio"], keep="last").set_index(["rut", "anio"])
    for r in s.itertuples():
        k = (r.rut, int(r.anio))
        e = res.loc[k] if k in res.index else None
        pdf = e["pdf"] if e is not None and isinstance(e.get("pdf"), str) else None
        print(f"\n{r.rut} {r.anio}  estado_03={e['estado'] if e is not None else '-'}  pdf={pdf}")
        if not pdf:
            continue
        ruta = ARCH / r.rut / str(int(r.anio)) / pdf
        if not ruta.exists():
            print("  pdf: no existe")
            continue
        n, tx = pdf_info(ruta)
        print(f"  pdf: {ruta.stat().st_size:,} bytes, {n} paginas")
        if tx:
            print(f"  texto (primeras {MAX_PAG}): {tx[0]:,} caracteres; paginas sin texto: {tx[1] or '-'}")
        stem = Path(pdf).stem
        c = COORDS / r.rut / str(int(r.anio))
        co = gz(c / f"{stem}.json.gz") if (c / f"{stem}.json.gz").exists() else None
        print(f"  coords: {'no hay' if co is None else (co.get('error') or co.get('error_lectura') or sorted(map(int, co.get('paginas', {}))))}")
        oc = gz(c / f"{stem}.ocr.json.gz") if (c / f"{stem}.ocr.json.gz").exists() else None
        if oc is None:
            print("  ocr: no hay")
        else:
            print(f"  ocr: error={oc.get('error') or oc.get('error_lectura')} intentadas={oc.get('intentadas')} "
                  f"guardadas={sorted(map(int, oc.get('paginas', {})))}")
        t = TXT_OCR / r.rut / str(int(r.anio)) / f"{stem}.json"
        print(f"  ocr_txt (03n_ocr): {'si' if t.exists() else 'no'}")


if __name__ == "__main__":
    main()

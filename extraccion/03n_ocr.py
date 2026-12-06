"""
03n_ocr - Texto por OCR de los PDF escaneados, para las notas
==============================================================

El 03n parte las notas desde el texto del PDF. En 255 fondo-anio el PDF es una imagen escaneada sin capa
de texto (revision 2026-12-04: dos PDF de 42 y 57 paginas con 0 caracteres; las notas
estan completas en la imagen). El 03a_ocr solo pasa por OCR las paginas de los estados, con
coordenadas; aca se lee el texto corrido de todas las paginas (hasta MAX_PAGINAS) con Tesseract
(psm 4: una columna de texto de tamano variable), que es lo que el 03n necesita para encontrar los
encabezados de nota.

Se procesan los PDF cuyo texto (cache del 03 + cache del 03n) tiene menos de MIN_CARACTERES. El 03n usa
este cache en lugar del texto vacio y marca las notas con ocr=True.

Uso:
    python extraccion/03n_ocr.py                 todos los PDF sin texto que no tienen cache
    python extraccion/03n_ocr.py RUT ANIO ...    solo esos (piloto: mide el tiempo por pagina)

Lee:      data/archivos/{rut}/{anio}/FMNO*.pdf, texto_pdf/, texto_notas/, encabezados.csv
Escribe:  texto_notas_ocr/{rut}/{anio}/{pdf}.json ({"paginas": [texto por pagina], "segundos": ...})
Requiere Tesseract (comun/ocr.py).
"""
import importlib
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import pandas as pd

from config import CMF_HOME

n03 = importlib.import_module("extraccion.03n_notas")
DIR_OCR = CMF_HOME / "texto_notas_ocr"
MIN_CARACTERES = 500
PSM = 4
_LANG = None


def ruta(pdf: Path) -> Path:
    return DIR_OCR / pdf.relative_to(n03.DIR_ARCHIVOS).with_suffix(".json")


def _init():
    global _LANG
    from comun.ocr import configurar
    _LANG = configurar()


def tarea(pdf_str):
    import pypdfium2 as pdfium
    import pytesseract
    from comun.ocr import rasterizar
    pdf, t0 = Path(pdf_str), time.time()
    out = {"pdf": pdf.name, "lang": _LANG, "psm": PSM, "paginas": [], "error": None}
    try:
        doc = pdfium.PdfDocument(str(pdf))
        try:
            for p in range(1, min(len(doc), n03.MAX_PAGINAS) + 1):
                img, _ = rasterizar(doc, p)
                out["paginas"].append(pytesseract.image_to_string(img, lang=_LANG, config=f"--psm {PSM}"))
        finally:
            doc.close()
    except Exception as e:  # noqa: BLE001
        out["error"] = f"{type(e).__name__}: {e}"[:300]
    out["segundos"] = round(time.time() - t0, 1)
    dst = ruta(pdf)
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_suffix(".json.part")
    tmp.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    tmp.replace(dst)
    return pdf.name, len(out["paginas"]), out["segundos"], out["error"]


def sin_texto(pdf):
    return sum(len(p.strip()) for p in n03.paginas(pdf, ocr=False)) < MIN_CARACTERES


def main():
    enc = pd.read_csv(n03.P / "encabezados.csv", dtype={"rut": str, "rut_agf": str})
    enc = enc[enc["es_ultimo_envio"]].drop_duplicates(["rut", "anio"])
    pedidos = set(zip(sys.argv[1::2], map(int, sys.argv[2::2])))
    pdfs = []
    for r in enc.itertuples():
        if pedidos and (r.rut, r.anio) not in pedidos:
            continue
        pdf = n03.pdf_de(r.rut, r.anio, r.archivo)
        if pdf is not None and (pedidos or not ruta(pdf).exists()) and sin_texto(pdf):
            pdfs.append(pdf)
    print(f"PDF sin texto por OCR: {len(pdfs)}")
    if not pdfs:
        return 0
    t0, pags, n = time.time(), 0, 0
    with ProcessPoolExecutor(max_workers=max(1, (os.cpu_count() or 2) - 1), initializer=_init) as ex:
        for f in as_completed([ex.submit(tarea, str(p)) for p in pdfs]):
            nombre, k, s, err = f.result()
            n, pags = n + 1, pags + k
            if pedidos or err or n % 20 == 0 or n == len(pdfs):
                print(f"  {n}/{len(pdfs)} {nombre}: {k} paginas, {s}s" + (f" ERROR {err}" if err else ""), flush=True)
    seg = time.time() - t0
    print(f"listo: {pags} paginas en {seg:.0f}s ({seg / max(pags, 1):.2f}s por pagina con los procesos) -> {DIR_OCR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

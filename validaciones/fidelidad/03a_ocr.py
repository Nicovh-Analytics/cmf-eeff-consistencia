"""
03a_ocr: OCR de las paginas de estados publicadas como imagen
==============================================================

Complemento del 03a para lo que pdfplumber no puede leer:
  - paginas_sin_tabla (fondos con estado "ok" del 03): paginas con el titulo de un
    estado y casi sin texto -> el estado es una imagen.
  - paginas con texto ilegible: el PDF trae palabras pero cada una es "(cid:12)(cid:3)..."
    (fuente sin tabla de caracteres; una plantilla de 2018). Se buscan en el cache del 03a
    (paginas de comun.lector.paginas_lector) y se hace OCR de las que tienen mayoria "(cid:",
    y de las que traen el titulo de un estado con la tabla como imagen.
  - con --sin-texto: PDF escaneados completos (estado "sin_texto" del 03) y PDF con texto donde el 03 no
    ubico los estados ("sin_paginas_de_estados"). Si el 03n_ocr ya leyo el PDF completo (texto_notas_ocr),
    se eligen las paginas con el titulo de un estado y montos, mas las de entremedio (el ECP sin titulo), y
    solo esas pasan por el OCR con coordenadas; si no, las primeras MAX_PAG (revision 2026-12-08: los 306
    fondo-anio sin estados del inventario, 289 de fondos no vigentes y casi todos de 2011-2015).
  - con --ecp: PDF escaneados que ya tienen cache: OCR de las paginas ENTRE los estados ya
    guardados que no estan en el cache (el ECP suele ir entre el ERI y el EFE y se perdia: su
    titulo no calzaba con RE_TITULO, o la pagina del comparativo no trae titulo; o venia apaisada).
    Se guardan las que tienen montos. Diag de cobertura 03d: 363 fondo-anio-columna escaneados sin pagina ECP.

Salida: {CMF_HOME}/coords_pdf/{rut}/{anio}/{pdf}.ocr.json.gz, con el mismo formato
del 03a y origen="ocr" por pagina. No toca el cache del 03a; lector_espacial.
cargar_coords une ambos (las paginas con texto tienen prioridad).

Uso:  python run.py --solo 03o                 (paginas imagen de fondos "ok")
      PYTHONPATH=. python validaciones/fidelidad/03a_ocr.py --sin-texto
      PYTHONPATH=. python validaciones/fidelidad/03a_ocr.py --ecp
Si Tesseract no esta instalado, avisa y termina sin error (el pipeline sigue).
Un cache OCR existente se completa: solo se procesan las paginas que faltan ("intentadas").
"""
import gzip
import json
import os
import re
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import pandas as pd

from config import CMF_HOME, PROCESOS

DIR_PROC = CMF_HOME / "procesado"
DIR_ARCHIVOS = CMF_HOME / "archivos"
DIR_COORDS = CMF_HOME / "coords_pdf"
N_PROCESOS = PROCESOS          # config.py (CMF_PROCESOS)
MAX_PAG = 15
VERSION = 1
ECP_VERSION = 2      # 2: con paginas apaisadas giradas (comun.ocr.ocr_orientada); se rehace el pase --ecp
# ECP: tambien sin articulo ("cambios en activo neto") y "cambios en el patrimonio" (como el 03d)
RE_TITULO = re.compile(r"estados?\s+de\s+(situaci[oó]n\s+financiera|resultados?\s+integral"
                       r"|cambios?\s+en\s+((el|los)\s+)?(activos?\s+netos?|patrimonio)|flujos?\s+de\s+efectivo)", re.I)
RE_MONTO = re.compile(r"\(?\d{1,3}(?:\.\d{3})+\)?")
DIR_TEXTO_OCR = CMF_HOME / "texto_notas_ocr"      # 03n_ocr: texto por pagina, sin coordenadas


def paginas_por_texto(rut, anio, pdf):
    """Paginas (desde 1) de los estados segun el texto OCR del 03n_ocr: las que traen el titulo de un estado y
    5+ montos, y las de entremedio (el ECP o el comparativo pueden venir sin titulo). [] si no hay texto."""
    ruta = DIR_TEXTO_OCR / str(rut) / str(anio) / (Path(pdf).stem + ".json")
    try:
        pags = json.loads(ruta.read_text(encoding="utf-8")).get("paginas") or []
    except (OSError, ValueError):
        return []
    est = [i + 1 for i, tx in enumerate(pags) if RE_TITULO.search(tx or "") and len(RE_MONTO.findall(tx)) >= 5]
    return list(range(est[0], est[-1] + 1)) if est else []


def ruta_ocr(rut, anio, pdf):
    return DIR_COORDS / str(rut) / str(anio) / (Path(pdf).stem + ".ocr.json.gz")


def leer_gz(ruta):
    try:
        with gzip.open(ruta, "rt", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


MIN_CID = 0.5     # fraccion de palabras "(cid:" para considerar ilegible una pagina


MAX_PALABRAS_IMAGEN = 80   # titulo y pie con texto, la tabla como imagen: pocas palabras y sin montos


def paginas_cid(rut, anio, pdf):
    """Paginas del cache del 03a que no se pueden leer como texto:
      - texto ilegible ("(cid:N)" en vez de letras);
      - el titulo de un estado con la tabla como imagen (pocas palabras, sin montos): lo mismo
        que paginas_sin_tabla del 03, pero tambien en las paginas que agrega el lector y en los
        PDF que el 03 no ubico ("sin_paginas_de_estados")."""
    d = leer_gz(DIR_COORDS / str(rut) / str(anio) / (Path(pdf).stem + ".json.gz"))
    if not d or d.get("error"):
        return []
    out = []
    for p, v in d["paginas"].items():
        ws = v["palabras"]
        if not ws:
            continue
        texto = " ".join(w[0] for w in ws)
        cid = sum("(cid:" in w[0] for w in ws) >= MIN_CID * len(ws)
        imagen = len(ws) <= MAX_PALABRAS_IMAGEN and RE_TITULO.search(texto) and len(RE_MONTO.findall(texto)) < 3
        if cid or imagen:
            out.append(int(p))
    return sorted(out)


def es_pagina_de_estado(datos):
    texto = " ".join(w[0] for w in datos["palabras"])
    return bool(RE_TITULO.search(texto)) and len(RE_MONTO.findall(texto)) >= 5


_LANG = None


def _init():
    global _LANG
    from comun.ocr import configurar
    _LANG = configurar()


def tarea(args):
    from comun.ocr import ocr_pdf
    rut, anio, pdf, paginas, filtrar, previo = args
    salida = previo or {"pdf": pdf, "version": VERSION, "error": None, "lang": _LANG, "paginas": {}}
    salida["intentadas"] = sorted(set(salida.get("intentadas") or map(int, salida["paginas"])) | set(paginas))
    try:
        res = ocr_pdf(DIR_ARCHIVOS / str(rut) / str(anio) / pdf, paginas, lang=_LANG)
        con_montos = lambda d: len(RE_MONTO.findall(" ".join(w[0] for w in d["palabras"]))) >= 5  # noqa: E731
        ok = (con_montos if filtrar in ("montos", "estado_o_montos")
              else es_pagina_de_estado if filtrar else (lambda d: True))
        salida["paginas"].update({str(p): d for p, d in res.items() if ok(d)})
        if filtrar == "montos":
            salida["ecp_version"] = ECP_VERSION
    except Exception as e:                                   # PDF danado, etc.: queda registrado
        # al completar un cache bueno, el error no borra lo que ya estaba
        salida["error_agregar" if previo else "error"] = f"{type(e).__name__}: {e}"
    destino = ruta_ocr(rut, anio, pdf)
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = destino.with_suffix(".part")
    with gzip.open(tmp, "wt", encoding="utf-8") as f:
        json.dump(salida, f)
    tmp.replace(destino)
    return rut, anio, len(salida["paginas"]), salida["error"]


def main():
    try:
        _init()
    except Exception as e:
        print(f"03a_ocr omitido: {e}")
        return 0
    sin_texto = "--sin-texto" in sys.argv
    ecp = "--ecp" in sys.argv
    # str: una sola pagina ("7") se leeria como numero y se perderia
    res = pd.read_csv(DIR_PROC / "cruce_resumen.csv", dtype={"rut": str, "paginas_sin_tabla": str})

    tareas, n_cid = [], 0
    for r in res.itertuples(index=False):
        if not isinstance(r.pdf, str):
            continue
        pdf = DIR_ARCHIVOS / r.rut / str(r.anio) / r.pdf
        cache = ruta_ocr(r.rut, r.anio, r.pdf)
        if not pdf.exists():
            continue
        rescate = False
        if r.estado in ("ok", "sin_paginas_de_estados"):
            sin_tabla = ([int(p) for p in r.paginas_sin_tabla.split(",") if p.strip().isdigit()]
                         if r.estado == "ok" and isinstance(r.paginas_sin_tabla, str) else [])
            cid = paginas_cid(r.rut, r.anio, r.pdf)
            n_cid += bool(cid)
            paginas, filtrar = sorted(set(sin_tabla) | set(cid)), False
            rescate = not paginas and sin_texto and r.estado == "sin_paginas_de_estados"
            if not paginas and not rescate:
                continue
        if rescate or (sin_texto and r.estado == "sin_texto"):
            por_texto = paginas_por_texto(r.rut, r.anio, r.pdf)
            paginas = por_texto or list(range(1, MAX_PAG + 1))
            filtrar = "estado_o_montos" if por_texto else True
            previo = leer_gz(cache) if cache.exists() else None
            if previo is not None:
                if previo.get("error"):
                    continue
                hechas = set(previo.get("intentadas") or map(int, previo["paginas"]))
                paginas = [p for p in paginas if p not in hechas]
            if not paginas:
                continue
            tareas.append((r.rut, int(r.anio), r.pdf, paginas, filtrar, previo))
            continue
        if r.estado in ("ok", "sin_paginas_de_estados"):
            previo = None
            if cache.exists() and cache.stat().st_mtime >= pdf.stat().st_mtime:
                previo = leer_gz(cache)
                if previo is not None and previo.get("error"):
                    continue                    # ya fallo con este PDF: no se reintenta cada vez
                if previo is not None:
                    hechas = set(previo.get("intentadas") or map(int, previo["paginas"]))
                    paginas = [p for p in paginas if p not in hechas]
                    if not paginas:
                        continue
        elif ecp and r.estado == "sin_texto":
            previo = leer_gz(cache) if cache.exists() else None
            if previo is None or previo.get("error") or previo.get("ecp_version", 0) >= ECP_VERSION:
                continue
            est = sorted(int(p) for p in previo["paginas"])
            paginas = [p for p in range(est[0], est[-1] + 1) if str(p) not in previo["paginas"]] if est else []
            if not paginas:
                continue
            filtrar = "montos"
        else:
            continue
        tareas.append((r.rut, int(r.anio), r.pdf, paginas, filtrar, previo))

    print(f"OCR ({_LANG}): {len(tareas)} fondo-anio por procesar "
          f"({sum(len(t[3]) for t in tareas)} paginas; fondo-anio con paginas ilegibles o imagen: {n_cid}), "
          f"{N_PROCESOS} procesos")
    t0, hechas, con_error, paginas_ok = time.time(), 0, 0, 0
    with ProcessPoolExecutor(N_PROCESOS, initializer=_init) as ex:
        for fut in as_completed([ex.submit(tarea, t) for t in tareas]):
            rut, anio, n, err = fut.result()
            hechas += 1
            paginas_ok += n
            con_error += bool(err)
            if hechas % 20 == 0 or hechas == len(tareas):
                print(f"  {hechas}/{len(tareas)}  ({time.time() - t0:.0f}s)", flush=True)
    print(f"listo: {paginas_ok} paginas de estados con OCR; {con_error} con error -> {DIR_COORDS}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
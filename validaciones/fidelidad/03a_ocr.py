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
    Ademas, los fondo-anio de pdf_sin_estados.csv (03f: ningun estado ubicado) aunque el 03 los vea "ok": las
    primeras MAX_PAG paginas mas las guiadas por el texto (diag_sin_estados 2026-12-11: notas con texto y
    estados escaneados; escaneados donde el texto OCR eligio solo paginas de notas).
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
      PYTHONPATH=. python validaciones/fidelidad/03a_ocr.py --repasar
          paginas OCR con diferencias en verificacion/diag_lectura.csv: se vuelven a leer con las cuatro
          variantes (300/400 dpi, psm 6/4) y se queda la de mayor confianza de Tesseract, solo si supera a la
          lectura guardada. Se elige por confianza, no por "la que cuadra" (ver comun.ocr.VARIANTES). Las
          paginas giradas no se repasan (ocr_mejor no gira). Cada pagina se repasa una vez ("repasada").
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
# Rescate de los PDF que el 03f deja sin ningun estado ubicado (pdf_sin_estados.csv), aunque el 03 los vea "ok":
# notas con texto y estados escaneados (el 03 ubica tablas de notas como estados), o escaneados completos donde
# el texto del 03n_ocr eligio solo paginas de notas. Se pasan las primeras MAX_PAG paginas ademas de las
# guiadas. RESCATE_VERSION: los ya intentados con la version anterior se reintentan (filtro de montos chicos).
RESCATE_VERSION = 1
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


RE_NUM_CHICO = re.compile(r"^\(?-?\d{1,3}\)?$")
MIN_CHICOS = 8     # fondo de pocos dias en MUS$: montos de 1-3 digitos, sin separador de miles


def es_pagina_de_estado(datos):
    """Titulo de un estado y 5+ montos con miles, u 8+ numeros chicos (diag 2026-12-11: un fondo de 11 dias,
    ESF y ERI en MUS$ con montos < 1.000, quedaba fuera del rescate aunque el OCR los leia con 93-96)."""
    texto = " ".join(w[0] for w in datos["palabras"])
    if not RE_TITULO.search(texto):
        return False
    return (len(RE_MONTO.findall(texto)) >= 5
            or sum(bool(RE_NUM_CHICO.match(w[0])) for w in datos["palabras"]) >= MIN_CHICOS)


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
        if isinstance(filtrar, tuple):            # ("rescate", paginas elegidas por el texto del 03n_ocr)
            guiadas = set(filtrar[1])
            ok = lambda p, d: con_montos(d) if int(p) in guiadas else es_pagina_de_estado(d)  # noqa: E731
            salida["rescate_version"] = RESCATE_VERSION
        else:
            f = (con_montos if filtrar in ("montos", "estado_o_montos")
                 else es_pagina_de_estado if filtrar else (lambda d: True))
            ok = lambda p, d: f(d)  # noqa: E731
        salida["paginas"].update({str(p): d for p, d in res.items() if ok(p, d)})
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


def tarea_repasar(args):
    from comun.ocr import conf_numerica, ocr_pdf
    rut, anio, pdf, paginas, previo = args
    mejoradas = 0
    try:
        res = ocr_pdf(DIR_ARCHIVOS / str(rut) / str(anio) / pdf, paginas, lang=_LANG, multipasada=True, todas=True)
        for p, d in res.items():
            viejo = previo["paginas"].get(p)
            if viejo is None:
                continue
            cv = viejo.get("conf_num")
            cv = conf_numerica(viejo) if cv is None else cv
            if d["conf_num"] > cv:
                previo["paginas"][p] = {**d, "repasada": True, "conf_num_antes": round(cv, 1)}
                mejoradas += 1
            else:
                viejo.update(conf_num=round(cv, 1), repasada=True)
    except Exception as e:
        return rut, anio, 0, f"{type(e).__name__}: {e}"
    destino = ruta_ocr(rut, anio, pdf)
    tmp = destino.with_suffix(".part")
    with gzip.open(tmp, "wt", encoding="utf-8") as f:
        json.dump(previo, f)
    tmp.replace(destino)
    return rut, anio, mejoradas, None


def tareas_repasar(res):
    """Paginas OCR con cifras distintas del XML segun el diag_lectura (sin giradas ni ya repasadas)."""
    from config import RAIZ
    d = pd.read_csv(RAIZ / "verificacion" / "diag_lectura.csv", dtype={"rut": str},
                    usecols=["rut", "anio", "pagina", "motivo"])
    d = d[(d["motivo"] == "ocr") & d["pagina"].notna()]
    pdfs = {(r, int(a)): f for r, a, f in zip(res["rut"], res["anio"], res["pdf"]) if isinstance(f, str)}
    tareas = []
    for (rut, anio), g in d.groupby(["rut", "anio"]):
        pdf = pdfs.get((rut, int(anio)))
        cache = ruta_ocr(rut, anio, pdf) if pdf else None
        previo = leer_gz(cache) if cache and cache.exists() else None
        if not previo or previo.get("error"):
            continue
        pags = sorted({int(p) for p in g["pagina"]})
        pags = [p for p in pags if str(p) in previo["paginas"] and not previo["paginas"][str(p)].get("giro")
                and not previo["paginas"][str(p)].get("repasada")]
        if pags:
            tareas.append((rut, int(anio), pdf, pags, previo))
    return tareas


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
    if "--repasar" in sys.argv:
        tareas = tareas_repasar(res)
        print(f"OCR repaso ({_LANG}): {len(tareas)} fondo-anio, {sum(len(t[3]) for t in tareas)} paginas, "
              f"4 variantes por pagina, {N_PROCESOS} procesos")
        t0, hechas, mejoradas, con_error = time.time(), 0, 0, 0
        with ProcessPoolExecutor(N_PROCESOS, initializer=_init) as ex:
            for fut in as_completed([ex.submit(tarea_repasar, t) for t in tareas]):
                rut, anio, n, err = fut.result()
                hechas, mejoradas, con_error = hechas + 1, mejoradas + n, con_error + bool(err)
                if err:
                    print(f"  ! {rut} {anio}: {err}")
                if hechas % 10 == 0 or hechas == len(tareas):
                    print(f"  {hechas}/{len(tareas)}  ({time.time() - t0:.0f}s)", flush=True)
        print(f"listo: {mejoradas} paginas con mayor confianza reemplazadas; {con_error} con error")
        return 0

    tareas, n_cid = [], 0
    sin_est = set()
    if sin_texto and (DIR_PROC / "pdf_sin_estados.csv").exists():
        se = pd.read_csv(DIR_PROC / "pdf_sin_estados.csv", dtype={"rut": str}, usecols=["rut", "anio"])
        sin_est = set(zip(se["rut"], se["anio"].astype(int)))
    for r in res.itertuples(index=False):
        if not isinstance(r.pdf, str):
            continue
        pdf = DIR_ARCHIVOS / r.rut / str(r.anio) / r.pdf
        cache = ruta_ocr(r.rut, r.anio, r.pdf)
        if not pdf.exists():
            continue
        if (r.rut, int(r.anio)) in sin_est and r.estado in ("ok", "sin_paginas_de_estados", "sin_texto"):
            guiadas = paginas_por_texto(r.rut, r.anio, r.pdf)
            paginas = sorted(set(guiadas) | set(range(1, MAX_PAG + 1)))
            previo = leer_gz(cache) if cache.exists() else None
            if previo is not None and previo.get("error"):
                continue
            if previo is not None and previo.get("rescate_version", 0) >= RESCATE_VERSION:
                hechas = set(previo.get("intentadas") or map(int, previo["paginas"]))
                paginas = [p for p in paginas if p not in hechas]
            if paginas:
                tareas.append((r.rut, int(r.anio), r.pdf, paginas, ("rescate", tuple(guiadas)), previo))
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
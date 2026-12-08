"""
Extraccion con coordenadas de las paginas de estados (etapa cara, una vez)
=========================================================================

El cache del 03 (data/texto_pdf) guarda solo TEXTO: al leer un EFE hay que
adivinar a que columna pertenece cada monto, si un "2" es nota o digito, etc.
Este script guarda las PALABRAS con su posicion en la pagina, para que el
lector espacial del 03b asigne columnas por geometria y sin usar el XML.

Por cada fondo-anio con paginas de estados detectadas por el 03:
  - abre el PDF, toma esas paginas mas los huecos entre ellas y una antes y una
    despues (comun.lector.paginas_lector: el 03 ubica por cifras del XML y pierde
    paginas que calzan poco; el lector decide por titulo cuales usar)
  - dedupe_chars(): elimina la negrita simulada por sobreimpresion
  - extract_words(): palabras con x0, x1 (bordes), top, bottom
  - paginas "espaciadas" (>= 50% de las palabras con letras son de 1 caracter: el PDF posiciona
    cada caracter por separado y extract_words corta entre letras y entre digitos de un mismo
    monto): las palabras se rearman desde los caracteres (palabras_de_chars) y la pagina queda
    marcada "rearmada". --espaciadas rehace solo esas paginas en los caches existentes.
  - guarda data/coords_pdf/{rut}/{anio}/{pdf}.json.gz

Se salta lo ya extraido (salvo que el PDF sea mas nuevo que el cache). Si el cache
existe pero le faltan paginas, extrae solo esas y las agrega ("intentadas" guarda
las ya pedidas, para no repetir las que no existen en el PDF).
Paralelo como la etapa 1 del 03.

Lee:      data/procesado/cruce_resumen.csv, data/archivos/{rut}/{anio}/FMNO*.pdf
Escribe:  data/coords_pdf/...
"""

import gzip
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from config import CMF_HOME, PROCESOS
from comun.lector import paginas_lector

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
DIR_ARCHIVOS = CMF_HOME / "archivos"
DIR_PROC = CMF_HOME / "procesado"
DIR_COORDS = CMF_HOME / "coords_pdf"
N_PROCESOS = PROCESOS          # config.py (CMF_PROCESOS)
VERSION = 1
UMBRAL_ESPACIADA = 0.5   # fraccion de palabras con letras que son de 1 caracter
HUECO_LETRA = 1.5        # pt: entre letras de una palabra -1..+0,7; entre palabras 1,6+ (con blanco explicito)
MAX_PAG = 15            # fondos sin paginas del 03: se extraen las primeras (los estados van al inicio)


def ruta_cache(rut, anio, pdf):
    return DIR_COORDS / str(rut) / str(anio) / (Path(pdf).stem + ".json.gz")


def leer_cache(ruta):
    """Cache existente sin error, o None (con error o ilegible se extrae de nuevo)."""
    try:
        with gzip.open(ruta, "rt", encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        return None
    return None if d.get("error") else d


def espaciada(palabras):
    """True si la mayoria de las palabras con letras son de 1 caracter (texto letra por letra)."""
    alfa = [w for w in palabras if any(c.isalpha() for c in w["text"])]
    return bool(alfa) and sum(len(w["text"]) == 1 for w in alfa) / len(alfa) >= UMBRAL_ESPACIADA


def palabras_de_chars(chars, hueco=HUECO_LETRA, y_tol=3.0):
    """Palabras desde los caracteres: por linea (top), en orden de x0; corta en un blanco o en un
    hueco > hueco pt. En las paginas espaciadas los caracteres vienen bien posicionados y con los
    blancos explicitos (diag_chars: "70.698", "Remuneraciones sociedad administradora"), pero
    extract_words cortaba entre caracteres que se tocan o se solapan unas decimas."""
    lineas = []
    for c in sorted(chars, key=lambda c: (c["top"], c["x0"])):
        if lineas and c["top"] - lineas[-1][0] <= y_tol:
            lineas[-1][1].append(c)
        else:
            lineas.append([c["top"], [c]])
    out = []
    for _, cs in lineas:
        cur = None
        for c in sorted(cs, key=lambda c: c["x0"]):
            if not c["text"].strip():
                cur = None
                continue
            if cur is not None and c["x0"] - cur["x1"] <= hueco:
                cur["text"] += c["text"]
                cur["x1"] = max(cur["x1"], c["x1"])
                cur["bottom"] = max(cur["bottom"], c["bottom"])
            else:
                cur = {"text": c["text"], "x0": c["x0"], "x1": c["x1"], "top": c["top"], "bottom": c["bottom"]}
                out.append(cur)
    return out


def extraer(args):
    """Corre en un proceso aparte (funcion de nivel superior por Windows)."""
    import pdfplumber

    rut, anio, pdf, paginas, previo = args
    ruta_pdf = DIR_ARCHIVOS / str(rut) / str(anio) / pdf
    destino = ruta_cache(rut, anio, pdf)
    salida = previo or {"pdf": pdf, "version": VERSION, "error": None, "paginas": {}}
    salida["intentadas"] = sorted(set(salida.get("intentadas") or map(int, salida["paginas"])) | set(paginas))
    try:
        with pdfplumber.open(ruta_pdf) as doc:
            for p in paginas:
                if not 1 <= p <= len(doc.pages):
                    continue
                page = doc.pages[p - 1].dedupe_chars()
                palabras = page.extract_words(x_tolerance=3, y_tolerance=3, keep_blank_chars=False)
                rearmada = espaciada(palabras)
                if rearmada:
                    palabras = palabras_de_chars(page.chars)
                salida["paginas"][str(p)] = {
                    "ancho": round(page.width, 1),
                    **({"rearmada": True} if rearmada else {}),
                    # [texto, x0, x1, top, bottom]: listas en vez de dicts -> ~3x menos espacio
                    "palabras": [[w["text"], round(w["x0"], 1), round(w["x1"], 1),
                                  round(w["top"], 1), round(w["bottom"], 1)] for w in palabras],
                }
    except Exception as e:  # noqa: BLE001 - se registra y se sigue
        # al agregar paginas a un cache bueno, un error no borra lo que ya estaba
        salida["error_agregar" if previo else "error"] = f"{type(e).__name__}: {e}"[:300]

    destino.parent.mkdir(parents=True, exist_ok=True)
    temporal = destino.with_suffix(".part")
    with gzip.open(temporal, "wt", encoding="utf-8") as f:
        json.dump(salida, f, ensure_ascii=False)
    temporal.replace(destino)       # escritura atomica
    return "error" if salida["error"] else "ok"


def espaciadas_pendientes(previo):
    """Paginas de un cache que son espaciadas y todavia no se rearmaron."""
    out = []
    for p, pg in previo["paginas"].items():
        if pg.get("rearmada"):
            continue
        alfa = [w for w in pg["palabras"] if any(c.isalpha() for c in w[0])]
        if alfa and sum(len(w[0]) == 1 for w in alfa) / len(alfa) >= UMBRAL_ESPACIADA:
            out.append(int(p))
    return out


def main():
    rehacer = "--espaciadas" in sys.argv
    res = pd.read_csv(DIR_PROC / "cruce_resumen.csv", dtype={"rut": str, "paginas_estados": str})
    # tambien los que el 03 no ubico por cifras ("sin_paginas_de_estados"): las primeras
    # MAX_PAG paginas; el lector usa solo las que traen titulo o lineas tipicas de un estado
    res = res[res["pdf"].notna() & (res["paginas_estados"].notna() | (res["estado"] == "sin_paginas_de_estados"))]
    tareas, agregar = [], 0
    for r in res.itertuples(index=False):
        paginas = ([int(p) for p in str(r.paginas_estados).split(",") if p.strip().isdigit()]
                   if pd.notna(r.paginas_estados) else list(range(1, MAX_PAG + 1)))
        ruta_pdf = DIR_ARCHIVOS / str(r.rut) / str(r.anio) / r.pdf
        destino = ruta_cache(r.rut, r.anio, r.pdf)
        if not paginas or not ruta_pdf.exists():
            continue
        if pd.notna(r.paginas_estados):
            paginas = paginas_lector(paginas)
        previo = None
        if rehacer:             # solo las paginas espaciadas de caches ya extraidos
            previo = leer_cache(destino) if destino.exists() else None
            pend = espaciadas_pendientes(previo) if previo else []
            if pend:
                tareas.append((r.rut, r.anio, r.pdf, pend, previo))
            continue
        if destino.exists() and destino.stat().st_mtime >= ruta_pdf.stat().st_mtime:
            previo = leer_cache(destino)    # ya extraido y el PDF no cambio: solo lo que falta
            if previo is not None:
                hechas = set(previo.get("intentadas") or map(int, previo["paginas"]))
                paginas = [p for p in paginas if p not in hechas]
                if not paginas:
                    continue
                agregar += 1
        tareas.append((r.rut, r.anio, r.pdf, paginas, previo))

    print(f"fondo-anio con paginas de estados: {len(res)} | por extraer: {len(tareas)} "
          f"(de ellos, agregar paginas a un cache existente: {agregar}) | procesos: {N_PROCESOS}")
    if not tareas:
        return 0
    inicio, hechos, errores = time.time(), 0, 0
    with ProcessPoolExecutor(max_workers=N_PROCESOS) as ex:
        for fut in as_completed([ex.submit(extraer, t) for t in tareas]):
            hechos += 1
            errores += fut.result() == "error"
            if hechos % 200 == 0 or hechos == len(tareas):
                seg = time.time() - inicio
                resta = seg / hechos * (len(tareas) - hechos)
                print(f"  {hechos}/{len(tareas)}  errores={errores}  "
                      f"{seg/60:.1f} min, faltan ~{resta/60:.1f} min", flush=True)
    print(f"listo: {DIR_COORDS}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
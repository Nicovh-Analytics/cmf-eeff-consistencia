"""
03t - PDF publicados con marca de agua (borrador)
=================================================

Revision 2026-12-06: un EEFF publicado en la CMF trae la marca "BORRADOR" en todas sus paginas. No esta en la capa
de texto (ni en el OCR del texto): son 8 trazados vectoriales, uno por letra, gris (192, 192, 192) semitransparente
(alfa 128), de unos 100 pt cada uno, con 80 a 167 segmentos de curva, en diagonal. Buscar la palabra en el texto
no la encuentra (las 89 coincidencias de "borrador"/"draft" eran el parrafo de nuevas normas: "borrador de
exposicion", "Exposure Draft").

Firma de la marca, por pagina: al menos MIN_LETRAS trazados con relleno semitransparente (alfa < 255), mas de
MIN_SEGMENTOS segmentos y entre MIN_LADO y MAX_LADO pt de lado, del mismo color. Se marca el PDF si la firma esta
en todas las paginas revisadas (las primeras PAGINAS): una marca de agua se repite; un grafico no.

No lee la palabra (BORRADOR, DRAFT, COPIA, PRELIMINAR): el detalle lleva cuantas letras y la pagina para abrirla.

Resultado (2026-12-06): 1 de 4.510 PDF del ultimo envio. El 04c lo lleva como hallazgo documento_borrador.

Lee:     data/archivos/{rut}/{anio}/FMNO*.pdf, procesado/encabezados.csv (ultimo envio)
Escribe: procesado/marca_agua.csv (rut, anio, pdf, marca, letras, color, error)
"""
import ctypes
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

from config import CMF_HOME

DIR_ARCHIVOS = CMF_HOME / "archivos"
SALIDA = CMF_HOME / "procesado" / "marca_agua.csv"
PAGINAS, MIN_LETRAS, MIN_SEGMENTOS, MIN_LADO, MAX_LADO = 3, 4, 40, 40, 250


def firma(pg):
    """(letras, color) del grupo mas grande de trazados con la firma de marca de agua en la pagina."""
    import pypdfium2.raw as raw
    grupos = {}
    for o in pg.get_objects(max_depth=4):
        if o.type != 2:                                   # trazado
            continue
        c = [ctypes.c_uint() for _ in range(4)]
        if not raw.FPDFPageObj_GetFillColor(o.raw, *c):
            continue
        color = tuple(x.value for x in c)
        if color[3] >= 255:                               # opaco: no es marca de agua
            continue
        if raw.FPDFPath_CountSegments(o.raw) <= MIN_SEGMENTOS:
            continue
        l, b, r, t = (ctypes.c_float() for _ in range(4))
        raw.FPDFPageObj_GetBounds(o.raw, l, b, r, t)
        lado = max(r.value - l.value, t.value - b.value)
        if MIN_LADO <= lado <= MAX_LADO:
            grupos[color] = grupos.get(color, 0) + 1
    if not grupos:
        return 0, None
    color, n = max(grupos.items(), key=lambda x: x[1])
    return n, color


def revisar(ruta):
    import pypdfium2 as pdfium
    try:
        d = pdfium.PdfDocument(ruta)
        n = len(d)
        res = [firma(d[i]) for i in range(min(PAGINAS, n))]
        d.close()
    except Exception as e:  # noqa: BLE001
        return ruta, None, None, None, f"{type(e).__name__}"
    letras = [x for x, _ in res]
    marca = bool(res) and all(x >= MIN_LETRAS for x in letras) and len({c for _, c in res}) == 1
    return ruta, marca, min(letras) if letras else 0, res[0][1] if res else None, ""


def main():
    enc = pd.read_csv(CMF_HOME / "procesado" / "encabezados.csv", dtype={"rut": str})
    enc = enc[enc["es_ultimo_envio"]].drop_duplicates(["rut", "anio"])
    ts = enc["archivo"].astype(str).str.extract(r"_(\d{8}_\d{6})_")[0]
    usados = set(zip(enc["rut"], enc["anio"].astype(int), ts))
    pdfs = [p for p in sorted(DIR_ARCHIVOS.glob("*/*/FMNO*.pdf"))
            if (p.parent.parent.name, int(p.parent.name), (p.stem.split("_")[1] + "_" + p.stem.split("_")[2])
                if p.stem.count("_") >= 3 else "") in usados]
    print(f"PDF del ultimo envio: {len(pdfs)}; se revisan las primeras {PAGINAS} paginas de cada uno")
    with ProcessPoolExecutor(max_workers=max(1, (os.cpu_count() or 2) - 1)) as ex:
        res = list(ex.map(revisar, map(str, pdfs), chunksize=20))
    d = pd.DataFrame(res, columns=["pdf", "marca", "letras", "color", "error"])
    d["rut"] = d["pdf"].map(lambda p: Path(p).parent.parent.name)
    d["anio"] = d["pdf"].map(lambda p: int(Path(p).parent.name))
    d["pdf"] = d["pdf"].map(lambda p: Path(p).name)
    d = d[["rut", "anio", "pdf", "marca", "letras", "color", "error"]]
    m = d[d["marca"] == True]                                     # noqa: E712
    print(f"con marca de agua en todas las paginas revisadas: {len(m)}; errores al abrir: {(d['error'] != '').sum()}")
    if len(m):
        pd.set_option("display.width", 200)
        print(m[["rut", "anio", "pdf", "letras", "color"]].sort_values(["anio", "rut"]).to_string(index=False))
        print("\npor anio:", m.groupby("anio").size().to_dict())
    d.to_csv(SALIDA, index=False, encoding="utf-8-sig")
    print(f"\nsalida: {SALIDA}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

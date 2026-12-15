"""
diag_plantilla: como se ve una pagina de cada grupo sistematico del diag_lectura
================================================================================

Antes de agrupar paginas por plantilla (huella espacial -> esquema aprendido de las que cuadran),
mira paginas reales de los grupos que el diag_lectura dejo como sistematicos:

  g2011        primer anio NIIF: el PDF trae el monto de la otra columna del XML (ESF de 3 columnas,
               el lector toma 2010 como actual)
  ecp_mal      paginas ECP con >= 50% de cifras distintas (bloque equivocado)
  ocr2017      OCR 2017: monto no leido (huella cero)
  pagina_mal   EFE/ESF/ERI con >= 50% de cifras distintas y el PDF siguiente igual al XML

Por pagina imprime: origen (texto / ocr, confianza y variante), franjas de montos que ve el lector
(bordes derechos, de izquierda a derecha, y cuales toma como actual / anterior), las filas de la
pagina (texto + montos con su borde derecho x1) y las cifras del diag_lectura de esa pagina
(PDF leido, XML, PDF del anio siguiente, huella).

Lee:      verificacion/diag_lectura.csv, procesado/cruce_resumen.csv, coords_pdf/
Escribe:  verificacion/diag_plantilla.txt (tambien lo imprime)

Uso:  PYTHONPATH=. python -u herramientas/diag_plantilla.py              (3 paginas por grupo)
      PYTHONPATH=. python -u herramientas/diag_plantilla.py --n 5
      PYTHONPATH=. python -u herramientas/diag_plantilla.py --pagina RUT ANIO PAGINA
"""
import argparse
import re

import pandas as pd

from comun import lector_espacial as le
from config import CMF_HOME, RAIZ

P = CMF_HOME / "procesado"
V = RAIZ / "verificacion"
RE_ANIO = re.compile(r"(?:\d{1,2}[./-]\d{1,2}[./-])?((?:19|20)\d\d)")
MAX_FILAS = 60
salida = []


def out(s=""):
    print(s)
    salida.append(s)


def grupos(d, n):
    g = {
        "g2011": d[(d["huella"] == "otra_columna") & (d["anio"] == 2011)],
        "ecp_mal": d[d["pagina_mal"] & (d["estado"] == "ECP")],
        "ocr2017": d[(d["motivo"] == "ocr") & (d["anio"] == 2017) & (d["huella"] == "cero")],
        "pagina_mal": d[d["pagina_mal"] & (d["estado"] != "ECP") & (d["ancla"] == "otro_pdf=xml")],
    }
    sel = {}
    for k, x in g.items():
        # paginas con mas cifras distintas, una por AGF para ver plantillas distintas
        p = (x.groupby(["rut", "anio", "pagina", "nombre_agf"]).size().rename("n").reset_index()
             .sort_values("n", ascending=False).drop_duplicates("nombre_agf").head(n))
        sel[k] = list(zip(p["rut"], p["anio"], p["pagina"]))
    return sel


def filas(pg):
    """Palabras agrupadas por altura: (y, texto, [(monto, x1)])."""
    es_num = lambda t: bool(le.RE_NUMTOK.match(t)) and not le.RE_FECHA_NUM.match(t)
    ws = sorted(pg["palabras"], key=lambda w: (round(w[3]), w[1]))
    rows = []
    for w in ws:
        if rows and abs(w[3] - rows[-1][0]) <= 3:
            rows[-1][1].append(w)
        else:
            rows.append([w[3], [w]])
    res = []
    for y, r in rows:
        txt = " ".join(w[0] for w in r if not es_num(w[0]))
        nums = [(w[0], w[2], w[5] if len(w) > 5 else None) for w in r if es_num(w[0])]
        res.append((y, txt, nums))
    return res


def ver_pagina(rut, anio, pagina, pdfs, d):
    out(f"\n{'=' * 100}\n{rut} {anio} pag {pagina}")
    nombre = pdfs.get((rut, int(anio)))
    co = le.cargar_coords(rut, int(anio), nombre) if nombre else None
    pg = (co or {}).get("paginas", {}).get(str(int(pagina)))
    if not pg:
        out(f"  sin coords (pdf={nombre})")
        return
    out(f"  origen={pg.get('origen', 'texto')} conf_num={pg.get('conf_num')} variante={pg.get('variante')} "
        f"ancho={pg.get('ancho')} rearmada={pg.get('rearmada', False)}")
    es_num = lambda t: bool(le.RE_NUMTOK.match(t)) and not le.RE_FECHA_NUM.match(t)
    nums = le._unir_tocandose([w for w in pg["palabras"] if es_num(w[0])])
    notas_x = [w[2] for w in pg["palabras"] if w[0].strip(".:").lower() in ("nota", "notas", "n°", "nº")]
    fr = le._franjas(nums, pg["ancho"], notas_x)
    act_ant = (fr[-2], fr[-1]) if len(fr) >= 2 else (fr[-1], None) if fr else (None, None)
    out(f"  franjas x1={[round(x) for x in fr]}  -> actual={act_ant[0] and round(act_ant[0])} "
        f"anterior={act_ant[1] and round(act_ant[1])} (sin la regla 2011)")
    anios = sorted({(round(w[3]), RE_ANIO.fullmatch(w[0]).group(1), round(w[2])) for w in pg["palabras"]
                    if RE_ANIO.fullmatch(w[0])})
    out(f"  anios/fechas en la pagina (y, anio, x1): {anios[:20]}")
    out("  filas (y | texto | monto@x1[conf]):")
    for i, (y, txt, ns) in enumerate(filas(pg)):
        if i >= MAX_FILAS:
            out("  ...")
            break
        conf = lambda c: f"[{c:.0f}]" if c is not None and pg.get("origen") == "ocr" else ""
        out(f"  {y:6.0f} | {txt[:70]:70} | " + "  ".join(f"{t}@{x1:.0f}{conf(c)}" for t, x1, c in ns))
    x = d[(d["rut"] == rut) & (d["anio"] == anio) & (d["pagina"] == pagina)]
    out("  cifras del diag_lectura:")
    for r in x.itertuples():
        out(f"    {r.estado} {r.linea:28} {r.columna:8} pdf={r.pdf} xml={r.xml} otro_pdf={r.otro_pdf} "
            f"{r.huella} {r.detalle if isinstance(r.detalle, str) else ''}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=3)
    ap.add_argument("--pagina", nargs=3, metavar=("RUT", "ANIO", "PAGINA"))
    a = ap.parse_args()
    d = pd.read_csv(V / "diag_lectura.csv", dtype={"rut": str})
    res = pd.read_csv(P / "cruce_resumen.csv", dtype={"rut": str}, usecols=["rut", "anio", "pdf"])
    pdfs = {(r, int(y)): f for r, y, f in zip(res["rut"], res["anio"], res["pdf"]) if isinstance(f, str)}
    if a.pagina:
        sel = {"pedida": [(a.pagina[0], int(a.pagina[1]), float(a.pagina[2]))]}
    else:
        sel = grupos(d, a.n)
    for k, paginas in sel.items():
        out(f"\n\n######## {k} ({len(paginas)} paginas)")
        for rut, anio, pagina in paginas:
            ver_pagina(rut, anio, pagina, pdfs, d)
    (V / "diag_plantilla.txt").write_text("\n".join(salida), encoding="utf-8")
    print(f"\n-> {V / 'diag_plantilla.txt'}")


if __name__ == "__main__":
    main()

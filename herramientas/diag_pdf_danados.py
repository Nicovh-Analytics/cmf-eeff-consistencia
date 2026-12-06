"""
Diagnostico: PDF descargados mal (truncados, HTML de error, otro formato)
=========================================================================

Un PDF de la CMF que PDFium no abria ("Data format error") resulto mal descargado; el correcto se bajo a
mano (revision 2026-12-04). Este chequeo recorre todos los PDF de archivos/ y marca:

  - cabecera: no empieza con %PDF (los primeros bytes dicen que es: <html, PK = zip, vacio)
  - sin_eof: no hay %%EOF en el ultimo KB (descarga cortada)
  - no_abre: PDFium no lo abre (con el error)
  - bajo_minimo: pesa menos de MIN_KB (un EEFF completo, con estados y notas, pesa cientos de KB; un
    archivo de pocos KB es un error de descarga aunque abra)
  - liviano: pesa menos de LIVIANO de la mediana del mismo fondo en otros anios (solo dato: un PDF chico
    puede ser legitimo, p. ej. solo la opinion del auditor)

Solo los PDF del ultimo envio (los que usa el pipeline) cuentan para el resumen; el detalle lista todos.

Uso:     python herramientas/diag_pdf_danados.py > verificacion/ver_pdf_danados.txt
Lee:     data/archivos/{rut}/{anio}/FMNO*.pdf, procesado/encabezados.csv
Escribe: verificacion/pdf_danados.csv (trae RUT: no se versiona)
"""
import sys
from pathlib import Path

import pandas as pd
import pypdfium2 as pdfium

from config import CMF_HOME

DIR_ARCHIVOS = CMF_HOME / "archivos"
LIVIANO = 0.25
MIN_KB = 20
SALIDA = Path(__file__).resolve().parents[1] / "verificacion" / "pdf_danados.csv"


def revisar(pdf: Path):
    tam = pdf.stat().st_size
    with open(pdf, "rb") as f:
        cab = f.read(8)
        f.seek(max(0, tam - 1024))
        cola = f.read()
    r = {"cabecera": not cab.startswith(b"%PDF"), "inicio": cab[:8].decode("latin-1", "replace"),
         "sin_eof": b"%%EOF" not in cola, "no_abre": False, "error": "", "paginas": None}
    try:
        d = pdfium.PdfDocument(str(pdf))
        r["paginas"] = len(d)
        d.close()
    except Exception as e:  # noqa: BLE001
        r["no_abre"], r["error"] = True, f"{type(e).__name__}: {e}"[:120]
    return r


def main():
    filas = []
    for pdf in sorted(DIR_ARCHIVOS.glob("*/*/FMNO*.pdf")):
        rut, anio = pdf.parent.parent.name, int(pdf.parent.name)
        filas.append(dict(rut=rut, anio=anio, pdf=pdf.name, kb=round(pdf.stat().st_size / 1024, 1), **revisar(pdf)))
    d = pd.DataFrame(filas)
    med = d.groupby("rut")["kb"].transform("median")
    d["rel_mediana"] = (d["kb"] / med).round(2)
    d["liviano"] = d["rel_mediana"] < LIVIANO
    d["bajo_minimo"] = d["kb"] < MIN_KB

    enc = pd.read_csv(CMF_HOME / "procesado" / "encabezados.csv", dtype={"rut": str})
    enc = enc[enc["es_ultimo_envio"]].drop_duplicates(["rut", "anio"])
    ts = enc["archivo"].astype(str).str.extract(r"_(\d{8}_\d{6})_")[0]
    usados = set(zip(enc["rut"], enc["anio"], ts))
    d["ts"] = d["pdf"].str.extract(r"_(\d{8}_\d{6})_")[0]
    d["usado"] = [(r, a, t) in usados for r, a, t in zip(d["rut"], d["anio"], d["ts"])]

    malos = d[d["cabecera"] | d["sin_eof"] | d["no_abre"] | d["bajo_minimo"]]
    print(f"PDF: {len(d)} ({d['usado'].sum()} del ultimo envio, los que usa el pipeline)")
    for c in ("cabecera", "sin_eof", "no_abre", "bajo_minimo", "liviano"):
        print(f"  {c:<9} {int(d[c].sum()):>5}  (del ultimo envio: {int((d[c] & d['usado']).sum())})")
    print(f"dañados (cabecera, sin_eof, no_abre o bajo_minimo): {len(malos)}; del ultimo envio: {int(malos['usado'].sum())}")
    pd.set_option("display.width", 220)
    cols = ["rut", "anio", "pdf", "kb", "rel_mediana", "inicio", "cabecera", "sin_eof", "no_abre", "bajo_minimo", "paginas", "usado", "error"]
    if len(malos):
        print("\ndañados:")
        print(malos[cols].to_string(index=False))
    liv = d[d["liviano"] & ~d.index.isin(malos.index) & d["usado"]].sort_values("rel_mediana")
    print(f"\nlivianos que abren (< {LIVIANO:.0%} de la mediana del fondo, del ultimo envio): {len(liv)}; los 30 mas livianos:")
    print(liv[cols[:6] + ["paginas"]].head(30).to_string(index=False))
    SALIDA.parent.mkdir(exist_ok=True)
    d.to_csv(SALIDA, index=False, encoding="utf-8-sig")
    print(f"\nsalida: {SALIDA}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""
Inventario de la base: que fondo-anio entra al analisis y por que queda fuera (revision 2026-12-08)
=====================================================================================================

Antes de muestrear, saber con que se cuenta. Cada fondo-anio con algun archivo descargado recibe UN motivo:
el primer filtro que no pasa, en el orden del pipeline. Asi la caida de la muestra se explica por la base y
no se descubre revisando casos.

  sin_xml              hay PDF pero no XML de EEFF
  xml_no_parsea        el XML esta pero el 02 no lo leyo (mal formado)
  sin_pdf              hay XML pero no PDF
  pdf_chico            el PDF pesa menos de MIN_KB (descarga de error, solo la opinion del auditor)
  pdf_no_abre          PDFium no lo abre (03: pdf_no_disponible_cmf o error_pdf)
  pdf_sin_estados      abre, pero ni el texto ni el OCR ubican las paginas de los estados (03 / 03f)
  estados_no_ubicados  hay paginas de estados, pero el 03b no ubica ningun subtotal
  evaluable            entra a todas las etapas de los estados

Ademas, por fondo, los HUECOS: anios entre su primer y su ultimo EEFF sin ningun archivo en la CMF (un
fondo que deja de informar un anio y vuelve). No son fondo-anio del universo, se cuentan aparte.

Lee:     archivos/{rut}/{anio}/ (FMEF*.xml, FMNO*.pdf), manifiesto.csv, procesado/encabezados.csv,
         cruce_resumen.csv (03), estructura_efe.csv (03b)
Escribe: procesado/inventario.csv (una fila por fondo-anio, con RUT: no se versiona)
Uso:     PYTHONPATH=. python herramientas/inventario.py > verificacion/ver_inventario.txt
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import CMF_HOME  # noqa: E402

P = CMF_HOME / "procesado"
MIN_KB = 20                          # el mismo umbral de diag_pdf_danados.py
ORDEN = ["sin_xml", "xml_no_parsea", "sin_pdf", "pdf_chico", "pdf_no_abre", "pdf_sin_estados",
         "estados_no_ubicados", "evaluable"]


def archivos():
    """Una fila por fondo-anio con algun EEFF en disco: cuantos XML y PDF, y el peso del PDF mas grande."""
    filas = []
    for d in (CMF_HOME / "archivos").glob("*/*"):
        if not d.is_dir() or not d.name.isdigit():
            continue
        xml = list(d.glob("FMEF*.xml"))
        pdf = list(d.glob("FMNO*.pdf"))
        if xml or pdf:
            filas.append(dict(rut=d.parent.name, anio=int(d.name), n_xml=len(xml), n_pdf=len(pdf),
                              kb_pdf=max((p.stat().st_size for p in pdf), default=0) / 1024))
    return pd.DataFrame(filas)


def verdad(s):
    return s.astype(str).str.lower().isin(["true", "1"])


def motivo(r):
    if r.n_xml == 0:
        return "sin_xml"
    if not r.parsea:
        return "xml_no_parsea"
    if r.n_pdf == 0:
        return "sin_pdf"
    if r.kb_pdf < MIN_KB:
        return "pdf_chico"
    if r.estado_03 in ("pdf_no_disponible_cmf", "error_pdf"):
        return "pdf_no_abre"
    if not r.ubicado:
        return "pdf_sin_estados" if r.estado_03 in ("sin_texto", "sin_paginas_de_estados") else "estados_no_ubicados"
    return "evaluable"


def main():
    a = archivos()
    man = pd.read_csv(CMF_HOME / "manifiesto.csv", dtype={"rut": str}, usecols=["rut", "vig", "administradora"])
    man = man.drop_duplicates("rut", keep="last")
    # AGF del XML de cada anio (la del listado es la actual o la ultima del fondo); sin XML legible, la del listado
    enc = (pd.read_csv(P / "encabezados.csv", dtype={"rut": str}, usecols=["rut", "anio", "nombre_agf"])
           .drop_duplicates(["rut", "anio"], keep="last"))
    cr = pd.read_csv(P / "cruce_resumen.csv", dtype={"rut": str}, usecols=["rut", "anio", "estado"])
    est = pd.read_csv(P / "estructura_efe.csv", dtype={"rut": str}, usecols=["rut", "anio", "ubicado"])
    ub = est[verdad(est["ubicado"])][["rut", "anio"]].drop_duplicates().assign(ubicado=True)

    d = (a.merge(man, on="rut", how="left")
          .merge(enc.assign(parsea=True), on=["rut", "anio"], how="left")
          .merge(cr.rename(columns={"estado": "estado_03"}).drop_duplicates(["rut", "anio"]),
                 on=["rut", "anio"], how="left")
          .merge(ub, on=["rut", "anio"], how="left"))
    d["administradora"] = d["nombre_agf"].fillna(d["administradora"])
    d["parsea"] = d["parsea"].fillna(False).astype(bool)
    d["ubicado"] = d["ubicado"].fillna(False).astype(bool)
    d["vig"] = d["vig"].fillna("?")
    d["motivo"] = [motivo(r) for r in d.itertuples()]
    d["reenvios"] = (d["n_xml"] - 1).clip(lower=0)
    d.sort_values(["rut", "anio"]).to_csv(P / "inventario.csv", index=False, encoding="utf-8-sig")

    n = len(d)
    print(f"fondo-anio con algun EEFF en disco: {n} | fondos {d['rut'].nunique()} "
          f"(vigentes {d.loc[d['vig'] == 'VI', 'rut'].nunique()}, no vigentes {d.loc[d['vig'] == 'NV', 'rut'].nunique()})")
    print("\nembudo (motivo de exclusion: el primer filtro que no pasa):")
    m = d["motivo"].value_counts().reindex(ORDEN, fill_value=0)
    quedan = n
    for k, v in m.items():
        if k == "evaluable":
            print(f"  {'evaluable':22s} {v:6d}  ({v / n:.1%} del total)")
        else:
            quedan -= v
            print(f"  - {k:20s} {v:6d}  -> quedan {quedan}")

    print("\nmotivo x anio (fondo-anio):")
    t = pd.crosstab(d["motivo"], d["anio"]).reindex(ORDEN, fill_value=0)
    pct = (t.loc["evaluable"] / t.sum() * 100).round(1)
    print(t.to_string())
    print("% evaluable  " + "  ".join(f"{a}:{v}" for a, v in pct.items()))

    print("\nmotivo x vigencia (fondo-anio):")
    print(pd.crosstab(d["motivo"], d["vig"], margins=True).reindex(ORDEN + ["All"], fill_value=0).to_string())

    ag = d.groupby("administradora").agg(fondo_anio=("motivo", "size"),
                                         excluidos=("motivo", lambda s: int((s != "evaluable").sum())))
    ag["pct_excluido"] = (ag["excluidos"] / ag["fondo_anio"] * 100).round(1)
    print("\nAGF con mas exclusion (20+ fondo-anio):")
    print(ag[ag["fondo_anio"] >= 20].sort_values("pct_excluido", ascending=False).head(10).to_string())

    print(f"\nreenvios (mas de un XML el mismo fondo-anio): {int((d['reenvios'] > 0).sum())} fondo-anio; "
          f"el pipeline usa el ultimo envio")
    r = d.groupby("rut")["anio"].agg(["min", "max", "nunique"])
    r["huecos"] = r["max"] - r["min"] + 1 - r["nunique"]
    h = r[r["huecos"] > 0]
    print(f"huecos (anios sin EEFF entre el primero y el ultimo del fondo): {int(h['huecos'].sum())} anios "
          f"en {len(h)} fondos")
    print(f"\nsalida: {P / 'inventario.csv'}")


if __name__ == "__main__":
    main()

"""
Inventario y universo: que fondo-anio entra al analisis, por que queda fuera, y errores y hallazgos sobre la base
==================================================================================================================

Cada fondo-anio con algun archivo descargado recibe UN motivo: el primer filtro que no pasa, en el orden del
pipeline. Asi la caida de la muestra se explica por la base y no se descubre revisando casos.

  no legible (no hay un PDF y un XML que comparar)
    sin_xml              hay PDF pero no XML de EEFF
    xml_no_parsea        el XML esta pero el 02 no lo leyo (mal formado)
    sin_pdf              hay XML pero no PDF
    pdf_chico            el PDF pesa menos de MIN_KB (descarga de error, solo la opinion del auditor)
    pdf_no_abre          PDFium no lo abre (03: pdf_no_disponible_cmf o error_pdf)
  no legible por el documento
    pdf_sin_estados      el PDF publicado abre pero no trae los estados (solo notas, 1-2 paginas): hallazgo 04c
  no legible por nosotros
    estados_no_leidos    los estados estan (el 03 o el OCR los encuentran) y el lector no arma ninguno
  legible
    parcial              algun estado ubicado (03c / 03d), pero ningun subtotal del 03b
    evaluable            entra a todas las etapas de los estados

Los legibles se separan por como se leyeron: texto (PDF nativo), ocr (escaneado completo: 03 "sin_texto") o
mixto (algun subtotal del 03b en una pagina OCR). Sobre esa base (legibles = evaluable + parcial) se cuentan
los fondo-anio con error y con hallazgo de la parte 1 y de la parte 2, por lectura, anio y vigencia: las tasas
de OCR son un piso (lo que queda como lectura en OCR esconde ~13% de error real; precision_v27).

Ademas, por fondo, los HUECOS: anios entre su primer y su ultimo EEFF sin ningun archivo en la CMF (un
fondo que deja de informar un anio y vuelve). No son fondo-anio del universo, se cuentan aparte.

Lee:     archivos/{rut}/{anio}/ (FMEF*.xml, FMNO*.pdf), manifiesto.csv, procesado/encabezados.csv,
         cruce_resumen.csv (03), estructura_efe.csv (03b), pdf_sin_estados.csv (03f), casos_unicos.csv (04c)
Escribe: procesado/inventario.csv (una fila por fondo-anio, con RUT: no se versiona) y, sin RUT ni nombres,
         procesado/universo_embudo.csv, universo_lectura.csv, universo_anio.csv, universo_vigencia.csv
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
         "estados_no_leidos", "parcial", "evaluable"]
GRUPO = {"sin_xml": "no legible: sin par PDF-XML", "xml_no_parsea": "no legible: sin par PDF-XML",
         "sin_pdf": "no legible: sin par PDF-XML", "pdf_chico": "no legible: sin par PDF-XML",
         "pdf_no_abre": "no legible: sin par PDF-XML", "pdf_sin_estados": "no legible: el PDF no trae estados",
         "estados_no_leidos": "no legible: lectura nuestra", "parcial": "legible", "evaluable": "legible"}
LEGIBLE = ("parcial", "evaluable")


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
    if r.sin_estados:                      # 03f: ningun estado ubicado por el 03b, 03c ni 03d
        return "pdf_sin_estados" if r.hallazgo_sin_estados else "estados_no_leidos"
    return "evaluable" if r.ubicado else "parcial"


def marcas_casos():
    """Por fondo-anio: error / hallazgo de la parte 1 y de la parte 2 (04c). La presentacion menor (linea que
    omite su nota) no cuenta, como en el 05."""
    from comun.partes import es_contenido_nota
    from comun.presentacion import ERRORES, HALLAZGOS, NOTAS
    cu = pd.read_csv(P / "casos_unicos.csv", dtype={"rut": str}, usecols=["rut", "anio_doc", "tipo", "linea_raiz"])
    cu = cu.rename(columns={"anio_doc": "anio"})
    tipo = cu["tipo"].astype(str)
    p2 = es_contenido_nota(cu)
    es_err = tipo.str.startswith("error")
    m = pd.DataFrame({"rut": cu["rut"], "anio": cu["anio"],
                      "err1": es_err & ~p2, "hall1": tipo.isin(HALLAZGOS) & ~p2 & (tipo != "pdf_sin_estados"),
                      "err2": es_err & p2, "hall2": p2 & ~es_err & tipo.isin(NOTAS) & (tipo != "referencia_omitida")})
    n_err1 = m.assign(n=m["err1"].astype(int)).groupby(["rut", "anio"])["n"].sum().rename("n_err1")
    f = m.groupby(["rut", "anio"])[["err1", "hall1", "err2", "hall2"]].any()
    sin = cu[tipo == "pdf_sin_estados"][["rut", "anio"]].drop_duplicates().assign(hallazgo_sin_estados=True)
    assert set(ERRORES) >= set(tipo[es_err & ~p2].unique()), "tipo de error sin grupo"
    return f.join(n_err1).reset_index(), sin


def tasas(d, por):
    """Legibles por grupo: n, % con error (parte 1), errores por 100, % con hallazgo, % con error o hallazgo,
    % con error o hallazgo de la parte 2."""
    d = d.assign(eoh1=d["err1"] | d["hall1"], eoh2=d["err2"] | d["hall2"])
    g = d[d["motivo"].isin(LEGIBLE)].groupby(por)
    t = pd.DataFrame({"legibles": g.size(),
                      "pct_con_error": (g["err1"].mean() * 100).round(1),
                      "errores_por_100": (g["n_err1"].sum() / g.size() * 100).round(1),
                      "pct_con_hallazgo": (g["hall1"].mean() * 100).round(1),
                      "pct_error_o_hallazgo": (g["eoh1"].mean() * 100).round(1),
                      "pct_notas_error_o_hallazgo": (g["eoh2"].mean() * 100).round(1)})
    return t


def main():
    a = archivos()
    man = pd.read_csv(CMF_HOME / "manifiesto.csv", dtype={"rut": str}, usecols=["rut", "vig", "administradora"])
    man = man.drop_duplicates("rut", keep="last")
    # AGF del XML de cada anio (la del listado es la actual o la ultima del fondo); sin XML legible, la del listado
    enc = (pd.read_csv(P / "encabezados.csv", dtype={"rut": str}, usecols=["rut", "anio", "nombre_agf"])
           .drop_duplicates(["rut", "anio"], keep="last"))
    cr = pd.read_csv(P / "cruce_resumen.csv", dtype={"rut": str}, usecols=["rut", "anio", "estado"])
    est = pd.read_csv(P / "estructura_efe.csv", dtype={"rut": str}, usecols=["rut", "anio", "ubicado", "pagina_ocr"])
    est = est[verdad(est["ubicado"])]
    ub = est.groupby(["rut", "anio"])["pagina_ocr"].agg(lambda s: verdad(s).any()).rename("con_ocr").reset_index()
    ub["ubicado"] = True
    se = pd.read_csv(P / "pdf_sin_estados.csv", dtype={"rut": str}, usecols=["rut", "anio"]).assign(sin_estados=True)
    marcas, hall_se = marcas_casos()

    d = (a.merge(man, on="rut", how="left")
          .merge(enc.assign(parsea=True), on=["rut", "anio"], how="left")
          .merge(cr.rename(columns={"estado": "estado_03"}).drop_duplicates(["rut", "anio"]),
                 on=["rut", "anio"], how="left")
          .merge(ub, on=["rut", "anio"], how="left")
          .merge(se.drop_duplicates(["rut", "anio"]), on=["rut", "anio"], how="left")
          .merge(hall_se, on=["rut", "anio"], how="left")
          .merge(marcas, on=["rut", "anio"], how="left"))
    d["administradora"] = d["nombre_agf"].fillna(d["administradora"])
    for c in ("parsea", "ubicado", "con_ocr", "sin_estados", "hallazgo_sin_estados", "err1", "hall1", "err2", "hall2"):
        d[c] = d[c].fillna(False).astype(bool)
    d["n_err1"] = d["n_err1"].fillna(0).astype(int)
    d["vig"] = d["vig"].fillna("?")
    d["motivo"] = [motivo(r) for r in d.itertuples()]
    d["grupo"] = d["motivo"].map(GRUPO)
    d["lectura"] = "-"
    leg = d["motivo"].isin(LEGIBLE)
    d.loc[leg, "lectura"] = "texto"
    d.loc[leg & d["con_ocr"], "lectura"] = "mixto"
    d.loc[leg & (d["estado_03"] == "sin_texto"), "lectura"] = "ocr"
    d["reenvios"] = (d["n_xml"] - 1).clip(lower=0)
    d.sort_values(["rut", "anio"]).to_csv(P / "inventario.csv", index=False, encoding="utf-8-sig")

    n = len(d)
    print(f"fondo-anio con algun EEFF en disco: {n} | fondos {d['rut'].nunique()} "
          f"(vigentes {d.loc[d['vig'] == 'VI', 'rut'].nunique()}, no vigentes {d.loc[d['vig'] == 'NV', 'rut'].nunique()})")
    print("\nembudo (motivo: el primer filtro que no pasa):")
    m = d["motivo"].value_counts().reindex(ORDEN, fill_value=0)
    emb = pd.DataFrame({"grupo": [GRUPO[k] for k in m.index], "motivo": m.index, "fondo_anio": m.values,
                        "pct": (m.values / n * 100).round(2)})
    print(emb.to_string(index=False))
    print(f"  legibles {int(d['motivo'].isin(LEGIBLE).sum())} ({d['motivo'].isin(LEGIBLE).mean():.1%}); "
          f"por lectura: {d.loc[d['motivo'].isin(LEGIBLE), 'lectura'].value_counts().to_dict()}")
    emb.to_csv(P / "universo_embudo.csv", index=False, encoding="utf-8-sig")

    print("\nsobre los legibles (parte 1: error / hallazgo; parte 2: notas):")
    tot = tasas(d.assign(todo="total"), "todo")
    lec = tasas(d, "lectura")
    print(pd.concat([lec, tot]).to_string())
    pd.concat([lec, tot]).to_csv(P / "universo_lectura.csv", encoding="utf-8-sig")
    ta = tasas(d, "anio")
    ta.insert(1, "pct_ocr_o_mixto", (d[d["motivo"].isin(LEGIBLE)].groupby("anio")["lectura"]
                                    .apply(lambda s: (s != "texto").mean()) * 100).round(1))
    print("\npor anio:")
    print(ta.to_string())
    ta.to_csv(P / "universo_anio.csv", encoding="utf-8-sig")
    tv = tasas(d, "vig")
    print("\npor vigencia del fondo:")
    print(tv.to_string())
    tv.to_csv(P / "universo_vigencia.csv", encoding="utf-8-sig")

    print("\nmotivo x anio (fondo-anio):")
    t = pd.crosstab(d["motivo"], d["anio"]).reindex(ORDEN, fill_value=0)
    pct = (t.loc[list(LEGIBLE)].sum() / t.sum() * 100).round(1)
    print(t.to_string())
    print("% legible  " + "  ".join(f"{a}:{v}" for a, v in pct.items()))

    print("\nmotivo x vigencia (fondo-anio):")
    print(pd.crosstab(d["motivo"], d["vig"], margins=True).reindex(ORDEN + ["All"], fill_value=0).to_string())

    ag = d.groupby("administradora").agg(fondo_anio=("motivo", "size"),
                                         excluidos=("motivo", lambda s: int((~s.isin(LEGIBLE)).sum())))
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

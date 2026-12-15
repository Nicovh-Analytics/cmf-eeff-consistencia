"""
05 - Cifras de portada (fondos mutuos): universo, cobertura, errores, precision y AGF.

No identifica fondos ni AGF: las AGF se agrupan por su tasa de error contra la tasa global
(intervalo de Wilson): bajo / indistinguible / alto, y aparte las que tienen pocas celdas evaluables.

Lee:      encabezados.csv, cruce_resumen.csv, pdf_sin_estados.csv (03f), casos_unicos.csv (04c),
          perfil_estado.csv y perfil_agf.csv (04d); origen.csv (04e); precision_v27.csv y precision.csv (v2.6) si existen (muestras de precision)
Escribe:  data/procesado/resumen_v1.csv (indicador, valor, detalle), por_tipo.csv (por tipo de caso: casos,
          fondo-anio con al menos uno y su % sobre los fondo-anio con XML y PDF) y por_grupo.csv (lo mismo por
          grupo de presentacion, comun/presentacion.py)
"""
import math
import sys

import numpy as np
import pandas as pd

from config import CMF_HOME
from comun.partes import es_contenido_nota
from comun.presentacion import ETIQUETA, ETIQUETA_MECANISMO, grupo, mecanismo_senal

P = CMF_HOME / "procesado"
MENOR = {"referencia_omitida"}      # presentacion menor: fuera del titular
MIN_EVALUABLES_AGF = 200        # bajo esto la tasa de una AGF no se distingue de la global


def wilson(k, n, z=1.96):
    if not n:
        return float("nan"), float("nan")
    p, d = k / n, 1 + z * z / n
    c, r = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - r), min(1.0, c + r)


def verdad(s):
    return s.astype(str).str.strip().str.lower().isin(["true", "si", "1", "1.0"])


def cuadre_por_documento(err, con_pdf, out):
    """Fondo-anio cuyo PDF / XML no cuadra por dentro (03b, 03c, 03d, 07 C), solo con errores de la parte 1.
    La senal dice el documento (PDF, XML; PDF+XML = el error viene del origen y esta en los dos). Denominador
    del PDF: fondo-anio con algun subtotal ubicado por el 03b (si no se leyo, no se pudo evaluar); del XML:
    fondo-anio con XML y PDF (el 07 evalua todo XML). Escribe cuadre_por_documento.csv (sin RUT: por anio)."""
    sen = pd.read_csv(P / "casos_unicos_senales.csv", dtype={"rut": str}, low_memory=False)
    sen = sen[sen["caso_id"].isin(err["caso_id"]) & (sen["clase"] == "error")]
    sen = sen[mecanismo_senal(sen) == "interno"]
    doc = sen["documento"].astype(str)
    fa = lambda m: set(zip(sen.loc[m, "rut"], sen.loc[m, "anio_doc"].astype(int)))
    mal = {"PDF": fa(doc.str.contains("PDF")), "XML": fa(doc.str.contains("XML"))}
    ambos = fa(doc == "PDF+XML")
    est = pd.read_csv(P / "estructura_efe.csv", dtype={"rut": str}, usecols=["rut", "anio", "ubicado"])
    ev_pdf = set(zip(est.loc[verdad(est["ubicado"]), "rut"], est.loc[verdad(est["ubicado"]), "anio"].astype(int)))
    base = set(zip(con_pdf["rut"], con_pdf["anio"].astype(int)))
    ev = {"PDF": ev_pdf & base, "XML": base}
    filas = []
    for d in ("PDF", "XML"):
        m = mal[d] & ev[d]
        out(f"{d} que no cuadra por dentro (parte 1)", len(m),
            f"{len(m) / max(len(ev[d]), 1):.1%} de {len(ev[d])} fondo-anio evaluados"
            + (f"; en el PDF y el XML a la vez (error de origen) {len(ambos & base)}" if d == "XML" else ""))
        for a in sorted({a for _, a in ev[d]}):
            n_ev = sum(1 for _, x in ev[d] if x == a)
            n_m = sum(1 for _, x in m if x == a)
            filas.append(dict(documento=d, anio=a, evaluados=n_ev, no_cuadra=n_m,
                              pct=round(n_m / n_ev * 100, 2) if n_ev else float("nan")))
    pd.DataFrame(filas).to_csv(P / "cuadre_por_documento.csv", index=False, encoding="utf-8-sig")


def main():
    filas = []
    out = lambda ind, val, det="": filas.append(dict(indicador=ind, valor=val, detalle=det))

    # universo
    enc = pd.read_csv(P / "encabezados.csv", dtype={"rut": str, "rut_agf": str})
    enc = enc[enc["es_ultimo_envio"]]
    fa = enc[["rut", "anio"]].drop_duplicates()
    out("fondo-anio con XML", len(fa), f"{enc['rut'].nunique()} fondos, {enc['rut_agf'].nunique()} AGF, "
                                       f"{int(enc['anio'].min())}-{int(enc['anio'].max())}")
    res = pd.read_csv(P / "cruce_resumen.csv", dtype={"rut": str}, usecols=["rut", "anio", "pdf"])
    con_pdf = res[res["pdf"].notna()][["rut", "anio"]].drop_duplicates()
    out("fondo-anio con XML y PDF", len(con_pdf), f"{len(con_pdf) / len(fa):.1%} del universo")
    sp = P / "pdf_sin_estados.csv"
    if sp.exists():
        se = pd.read_csv(sp)
        sin_pdf = int((pd.to_numeric(se["pdf_paginas"], errors="coerce").fillna(0) < 1).sum())
        cu_t = pd.read_csv(P / "casos_unicos.csv", usecols=["tipo"])["tipo"].astype(str)
        sin_est = int((cu_t == "pdf_sin_estados").sum())
        out("PDF sin estados ubicados", len(se),
            f"{sin_est} el PDF publicado no trae los estados (solo notas o 1-2 paginas; hallazgo); {sin_pdf} sin PDF "
            f"(no disponible o no abre); {len(se) - sin_est - sin_pdf} con los estados presentes que el lector no lee")

    # cobertura (escalera del 04d)
    pe = pd.read_csv(P / "perfil_estado.csv", dtype={"rut": str})
    ev = verdad(pe["evaluable"]) if "evaluable" in pe else pd.Series(True, index=pe.index)
    ap = (f"; de los peldanos que aplican {pe['cobertura_aplicable'].mean():.1%} (sin anio siguiente no hay "
          f"comparativo ni continuidad)") if "cobertura_aplicable" in pe else ""
    out("celdas fondo-anio x estado", len(pe), f"evaluables {ev.mean():.1%}; cobertura media {pe['cobertura'].mean():.1%}"
        + ap)
    if "limpia" in pe:
        out("celdas evaluables limpias", f"{verdad(pe.loc[ev, 'limpia']).mean():.1%}", "sin error en ningun peldano")

    # errores
    todos = pd.read_csv(P / "casos_unicos.csv", dtype={"rut": str})
    # D-CU35: el titular es la parte 1 (estados financieros); lo que evalua las notas (referencias y contenido) va
    # en un bloque aparte
    en_nota = es_contenido_nota(todos)
    cu, cn = todos[~en_nota].copy(), todos[en_nota].copy()
    err = cu[cu["tipo"].astype(str).str.startswith("error")]
    fa_err = err[["rut", "anio_doc"]].drop_duplicates()
    out("errores (casos unicos)", len(err), " | ".join(f"{t} {n}" for t, n in err["tipo"].value_counts().items()))
    # gravedad: primero lo que mueve el activo neto (lo que el participe lee como su cuota); el resto es
    # clasificacion entre cuentas o subtotales que no lo mueven, y su "alto" mide tamano, no consecuencia
    if (P / "casos_impacto.csv").exists():
        ie = pd.read_csv(P / "casos_impacto.csv", dtype={"rut": str})
        ie = ie[ie["tipo"].astype(str).str.startswith("error")]
        ie = ie[~es_contenido_nota(ie)]                       # parte 1 (D-CU35)
        es_vc = ie["afecta_vc"].astype(str).isin(["True", "true", "1"])
        vc, ot = ie[es_vc], ie[~es_vc]
        nv, no = vc["impacto"].value_counts(), ot["impacto"].value_counts()
        out("errores que mueven el activo neto", len(vc),
            f"sobre el umbral del tipo de fondo {int(nv.get('alto', 0))} | desde 0,01% {int(nv.get('medio', 0))} | "
            f"menos {int(nv.get('bajo', 0))}; en {vc[['rut', 'anio_doc']].drop_duplicates().shape[0]} fondo-anio. "
            f"Umbral: 0,10% money market, 0,25% deuda, 0,50% resto (activo neto del ESF, ECP o resultado del ERI)")
        out("errores de clasificacion y otras lineas", len(ot),
            f"no mueven el activo neto (cuenta equivocada, subtotal del EFE, cuenta cruzada); tamano sobre el activo "
            f"neto: >= 0,6% {int(no.get('alto', 0))} | >= umbral del tipo {int(no.get('medio', 0))} | menos "
            f"{int(no.get('bajo', 0))}" + (f" | sin base {int(no.get('sin_base', 0))}" if no.get("sin_base") else ""))
    if "subtipo" in err:
        ub = err[err["subtipo"].astype(str) == "ubicacion"]
        out("de ellos, monto en otra linea", len(ub),
            "error de ubicacion: la cifra esta bien y los totales cuadran, pero la linea informa un monto que no es "
            "el suyo (" + " | ".join(f"{t} {n}" for t, n in ub["tipo"].value_counts().items()) + ")")
    if (P / "origen.csv").exists():
        o = pd.read_csv(P / "origen.csv", dtype={"rut": str})
        out("errores de origen", len(o), f"afectan {int(o['casos'].sum())} casos; {int((o['casos'] > 1).sum())} "
            f"se propagan (a otro estado, al XML o al anio siguiente)")
    out("fondo-anio con al menos un error", len(fa_err), f"{len(fa_err) / len(con_pdf):.1%} de los que tienen XML y PDF")
    cr = P / "cruces.csv"
    if cr.exists():
        c = pd.read_csv(cr, dtype={"rut": str}, low_memory=False)
        if "agf_fondos_mismo_cruce" in c:
            celda = ["rut", "anio", "estado", "columna"]
            # la celda cuenta si alguna de sus cuentas cruzadas se repite en la AGF (no solo la primera fila)
            x = c[c["lado"] == "XML"]
            pat = x[x["agf_fondos_mismo_cruce"] >= 3].drop_duplicates(celda)
            x = x.drop_duplicates(celda)
            grupos = pat.groupby(["rut_agf", "anio", "estado", "columna"]).ngroups
            out("cuentas cruzadas del XML que se repiten en la AGF", len(pat),
                f"de {len(x)} celdas del lado XML, en {grupos} grupos administradora-anio (el mismo par de cuentas "
                f"en 3 o mas fondos el mismo anio): error sistematico del XML de la administradora")
        if "testigos" in c:
            cel = c.drop_duplicates(["rut", "anio", "estado", "columna"])
            xn = cel[cel["lado"] == "XML"]
            out("cuentas cruzadas del XML solo por la nota",
                int(xn["testigos"].fillna("").str.match(r"XML:nota(?:\s|$)").sum()),
                f"de {len(xn)} celdas del lado XML: la cifra esta en la nota de la cuenta del PDF y no en la del XML, "
                f"sin otro testigo; la nota contradice a otro testigo en "
                f"{int(((cel['lado'] == 'contradictorio') & cel['testigos'].str.contains('nota', na=False)).sum())}")
    ci = P / "casos_impacto.csv"
    if ci.exists():
        im = pd.read_csv(ci, dtype={"rut": str})
        ie = im[im["tipo"].astype(str).str.startswith("error")]
        ev = im[im["tipo"] == "difiere_envio_diario"]
        if len(ev):
            out("EEFF distintos del envio diario (base del valor cuota)", len(ev),
                f"desde 0,01% del activo neto: {int(ev['impacto'].isin(['alto', 'medio']).sum())}; "
                f"sobre el umbral del tipo: {int((ev['impacto'] == 'alto').sum())}")
    out("errores por estado", "", " | ".join(f"{e} {n}" for e, n in err["estado_raiz"].value_counts().items()))
    # presentacion menor (revision 2026-12-04): la linea que omite su nota (NIC 1.113) es un defecto de forma sin
    # cifra en juego; con 481 fondo-anio moveria el titular de 29,6% a 36%. Va en su propia linea y fuera del
    # "con error o hallazgo"
    menor = cu["tipo"].isin(MENOR) & ~cu.index.isin(err.index)
    hall = cu.loc[~cu.index.isin(err.index) & ~menor]
    fa_hall = hall[["rut", "anio_doc"]].drop_duplicates()
    fa_alguno = cu.loc[~menor, ["rut", "anio_doc"]].drop_duplicates()
    out("otros hallazgos (no error)", len(hall),
        " | ".join(f"{t} {n}" for t, n in hall["tipo"].value_counts().head(6).items()))
    out("fondo-anio con al menos un hallazgo (no error)", len(fa_hall),
        f"{len(fa_hall) / len(con_pdf):.1%} de los que tienen XML y PDF; con error o hallazgo: {len(fa_alguno)} "
        f"({len(fa_alguno) / len(con_pdf):.1%})")
    me = cu.loc[menor]
    if len(me):
        out("presentacion menor: linea que omite su nota", len(me),
            f"NIC 1.113: la cuenta cita su nota otro anio y este no (el XML tampoco), con la nota en el PDF; "
            f"{me[['rut', 'anio_doc']].drop_duplicates().shape[0]} fondo-anio; fuera del 'con error o hallazgo'")
    # por tipo: casos (totales) y fondo-anio con al menos uno (unicos), sobre los fondo-anio con XML y PDF
    # parte 2: notas (en desarrollo): referencias (03r) y contenido (03q, 03s)
    err_n = cn[cn["tipo"].astype(str).str.startswith("error")]
    menor_n = cn["tipo"].isin(MENOR) & ~cn.index.isin(err_n.index)
    if len(cn):
        fa_n = cn.loc[~menor_n, ["rut", "anio_doc"]].drop_duplicates()
        nuevos = fa_n.merge(fa_alguno, how="left", indicator=True)["_merge"].eq("left_only").sum()
        hall_n = cn[~cn.index.isin(err_n.index) & ~menor_n]
        out("parte 2, notas (en desarrollo): errores", len(err_n),
            f"{err_n[['rut', 'anio_doc']].drop_duplicates().shape[0]} fondo-anio | "
            + " | ".join(f"{t} {n}" for t, n in err_n["linea_raiz"].value_counts().items()))
        out("parte 2, notas: hallazgos", len(hall_n),
            " | ".join(f"{t} {n}" for t, n in hall_n["tipo"].value_counts().items())
            + f"; con error o hallazgo {len(fa_n)} fondo-anio ({len(fa_n) / len(con_pdf):.1%}), {nuevos} sin caso "
              f"en la parte 1")
        me_n = cn.loc[menor_n]
        if len(me_n):
            out("parte 2, notas: presentacion menor (linea que omite su nota)", len(me_n),
                f"NIC 1.113: la cuenta cita su nota otro anio y este no (el XML tampoco), con la nota en el PDF; "
                f"{me_n[['rut', 'anio_doc']].drop_duplicates().shape[0]} fondo-anio; fuera del 'con error o hallazgo'")
    clase_de = lambda d, e, men: np.where(d.index.isin(e.index), "error", np.where(men, "menor", "hallazgo"))
    todos = (pd.concat([cu.assign(parte=1, clase=clase_de(cu, err, menor)),
                        cn.assign(parte=2, clase=clase_de(cn, err_n, menor_n))])
               .assign(fa=lambda d: d["rut"] + "_" + d["anio_doc"].astype(str)))
    todos["grupo"] = grupo(todos, todos["parte"])

    def por(claves, orden):
        t = (todos.groupby(claves).agg(casos=("fa", "size"), fondo_anio=("fa", "nunique")).reset_index()
             .sort_values(orden, ascending=[True, True, False]))
        t["pct_fondo_anio"] = (t["fondo_anio"] / len(con_pdf) * 100).round(2)
        t["casos_por_fondo_anio"] = (t["casos"] / t["fondo_anio"]).round(2)
        return t
    pt = por(["parte", "clase", "grupo", "tipo"], ["parte", "clase", "casos"])
    pt.to_csv(P / "por_tipo.csv", index=False, encoding="utf-8-sig")
    pg = por(["parte", "clase", "grupo"], ["parte", "clase", "casos"])
    pg.insert(3, "etiqueta", pg["grupo"].map(ETIQUETA).fillna(pg["grupo"]))
    pg.to_csv(P / "por_grupo.csv", index=False, encoding="utf-8-sig")
    sg = todos[todos["grupo"] == "sin_grupo"]
    if len(sg):
        out("tipos sin grupo de presentacion", len(sg), " | ".join(sg["tipo"].astype(str).unique()))
    if "mecanismo" in todos:
        p1 = todos[(todos["parte"] == 1) & todos["clase"].isin(["error", "hallazgo"])]
        pm = por(["parte", "clase", "mecanismo"], ["parte", "clase", "casos"])
        pm.insert(3, "etiqueta", pm["mecanismo"].map(ETIQUETA_MECANISMO).fillna(pm["mecanismo"]))
        pm.to_csv(P / "por_mecanismo.csv", index=False, encoding="utf-8-sig")
        e1 = p1[p1["clase"] == "error"]
        out("parte 1, errores por mecanismo", len(e1),
            " | ".join(f"{ETIQUETA_MECANISMO.get(m, m)} {n}" for m, n in e1["mecanismo"].value_counts().items())
            + f"; con algun descuadre interno {int(verdad(e1['cuadre_interno']).sum())}")
        cuadre_por_documento(e1, con_pdf, out)
    # hallazgo del modelo CMF: una glosa oficial que dice cobro y pago a la vez, y cuantos la copian
    fm = P / "formato_modelo.csv"
    if fm.exists():
        for r in pd.read_csv(fm).itertuples():
            out("glosa contradictoria del modelo CMF", r.copian,
                f"'{r.glosa_modelo}': la copian {r.copian} de {r.fondo_anio_cuenta} fondo-anio que imprimen la "
                f"cuenta ({r.pct}%), {r.agf_copian} de {r.agf_cuenta} AGF")
    if "localizacion" in err:
        out("errores con la cifra localizada (03g)", int(err["localizacion"].notna().sum()),
            f"misma cifra en t y t+1: {int(verdad(err['repite_t1'].fillna(False)).sum())}")

    # precision (de las muestras revisadas a mano; el detalle de los veredictos es privado)
    # v2.7 (2026-12): muestra nueva de 60 errores de la parte 1 estratificada por mecanismo, y muestra de lo que el
    # pipeline deja como lectura en paginas OCR (verificacion/precision_v27.py)
    p7 = P / "precision_v27.csv"
    if p7.exists():
        for r in pd.read_csv(p7).itertuples():
            pob = f"; {int(r.poblacion)} errores en el estrato" if pd.notna(r.poblacion) else ""
            out(f"precision v2.7 {r.medida}" + ("" if r.estrato == "total" else f" {r.estrato}"), r.precision,
                f"IC 95% {r.ic95}; {int(r.aciertos)} de {int(r.revisados)}{pob}")
    pr = P / "precision.csv"
    if pr.exists():
        for r in pd.read_csv(pr).itertuples():
            out(f"precision v2.6 {r.tipo}", r.precision, f"IC 95% {r.ic95}; {r.revisados} revisados")
    else:
        out("precision", "-", "sin precision.csv (verificacion/precision_combinada.py)")
    # la muestra de precision es anterior al 03j: los errores que solo ve el 03j (cuenta cruzada en el XML)
    # no estan en ella; se informan aparte hasta la muestra v2
    solo03j = err[err["fuentes"].astype(str) == "03j"]
    con_03j = pr.exists() and (pd.read_csv(pr)["tipo"] == "error_XML/03j").any()
    if len(solo03j) and not con_03j:
        out("errores fuera de la muestra de precision", len(solo03j),
            "error_XML que solo ve el 03j (cuenta cruzada en el XML); muestra v2 pendiente")

    # AGF por grupos (sin nombres)
    pa = pd.read_csv(P / "perfil_agf.csv", dtype={"rut_agf": str})
    k_tot, n_tot = pa["con_error"].sum(), pa["evaluables"].sum()
    g = k_tot / n_tot
    def grupo_agf(k, n):
        if n < MIN_EVALUABLES_AGF:
            return "pocas celdas"
        lo, hi = wilson(k, n)
        return "bajo" if hi < g else "alto" if lo > g else "indistinguible"
    pa["grupo"] = [grupo_agf(k, n) for k, n in zip(pa["con_error"], pa["evaluables"])]
    out("tasa global de celdas con error", f"{g:.2%}", f"{int(k_tot)} de {int(n_tot)} celdas evaluables")
    for gr, h in pa.groupby("grupo"):
        tasas = h["con_error"] / h["evaluables"].where(h["evaluables"] > 0)
        out(f"AGF grupo {gr}", len(h), f"tasa {tasas.min():.2%}-{tasas.max():.2%}; celdas {int(h['evaluables'].sum())}")

    r = pd.DataFrame(filas)
    r.to_csv(P / "resumen_v1.csv", index=False, encoding="utf-8-sig")
    pd.set_option("display.width", 220)
    pd.set_option("display.max_colwidth", 120)
    print(r.to_string(index=False))
    print(f"\npor tipo (casos = totales; fondo_anio = con al menos uno; % sobre {len(con_pdf)} fondo-anio con XML y PDF):")
    print(pt.to_string(index=False))
    print(f"\n-> {P / 'resumen_v1.csv'}, por_tipo.csv")
    return 0


if __name__ == "__main__":
    sys.exit(main())

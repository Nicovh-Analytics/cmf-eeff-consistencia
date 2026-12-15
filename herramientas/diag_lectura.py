"""
diag_lectura: huella de las diferencias PDF vs XML, antes de muestrear
=====================================================================

La muestra OCR mide cuantas senales "probable_lectura_ocr" son error real. Antes de revisarla a
mano, este diagnostico mira TODAS las cifras comparadas (no solo las senales) y clasifica cada
diferencia por su huella, para corregir lo sistematico primero y muestrear solo lo que queda:

  cero             el PDF trae 0 / nada donde el XML tiene monto (columna o fila no leida)
  escala           mismo numero por 10^k (miles leidos como decimales, un grupo de 3 perdido)
  un_digito        mismo largo, un digito distinto (se registra esperado->leido: 3->8, 1->7...)
  transposicion    dos digitos vecinos intercambiados
  digito_extra / digito_faltante   un digito de mas o de menos
  pegado           el monto del XML esta al inicio o al final del leido (dos montos pegados)
  otra_columna     el PDF trae el monto del XML de la otra columna (actual <-> anterior)
  otra_linea       el PDF trae el monto de otra linea del mismo estado y columna (fila corrida)
  otro_monto       el PDF trae algun otro monto del XML del fondo-anio (mal emparejado)
  sin_huella       nada de lo anterior: candidato a diferencia real

Tres evidencias independientes de la huella:
  ancla     (03b/03c) la otra version PDF de la misma cifra (comparativo del anio siguiente, o el
            actual del anio anterior): si es igual al XML, el PDF de la senal es el unico distinto;
            si es igual a este PDF, el PDF lo dice dos veces y no es lectura.
  conf      (solo OCR) confianza de Tesseract de la palabra leida (minima si hay varias) y la
            confianza numerica de la pagina.
  pagina    fraccion de cifras distintas en la misma pagina: si casi todas difieren, el problema
            es de la pagina (otra tabla, otro periodo, columnas cruzadas), no de un digito.

Y dos barridos del ECP por lo que encontro la revision de precision v2.7 (2 de 3 lecturas):
  neto = rescates     el neto del bloque es el monto de la fila de rescates (fila corrida)
  inicio de otro bloque  pagina con dos bloques: el inicio del bloque "anterior" es el cierre del
                      bloque "actual" de la misma pagina (se tomo el saldo del bloque de arriba)

Lee:      procesado/estructura_efe.csv, lineas_03c.csv (via 03e.leer_lineas), ecp_chequeos.csv,
          ecp_celdas.csv, ecp_bloques.csv, comparativos_pdf.csv, cuentas.csv, encabezados.csv,
          coords_pdf/{rut}/{anio}/*.ocr.json.gz
Clase de cada cifra distinta: documento (el PDF del otro anio repite la cifra de este PDF), lectura (huella
de lectura confirmada por el otro PDF, o confusion tipica del OCR) o revisar (base de la muestra OCR).

Escribe:  verificacion/diag_lectura.csv        una fila por cifra distinta, con huella, evidencias y clase
          verificacion/diag_lectura_ecp.csv    bloques ECP de los dos barridos

Uso:  PYTHONPATH=. python -u herramientas/diag_lectura.py
"""
import gzip
import importlib
import json
import re
from collections import Counter
from pathlib import Path

import pandas as pd

from config import CMF_HOME, RAIZ

P = CMF_HOME / "procesado"
COORDS = CMF_HOME / "coords_pdf"
V = RAIZ / "verificacion"
TOL = 1
RE_DIG = re.compile(r"\D")
HUELLAS_LECTURA = {"cero", "escala", "un_digito", "transposicion", "digito_extra", "digito_faltante", "pegado",
                   "otra_columna", "otra_linea", "otro_monto"}
# confusiones de Tesseract mas frecuentes (diag 2026-12-10: 8->3 55, 5->3 17, 7->1 10, 9->0 8, 5->8 6)
CONFUSION_OCR = {"8->3", "5->3", "7->1", "9->0", "5->8", "6->0", "3->8"}


def clase(r):
    """documento: la otra version PDF repite la cifra de este PDF (el PDF la dice dos veces: no es lectura).
    lectura: huella de lectura y la otra version PDF igual al XML, o confusion tipica del OCR.
    revisar: el resto (base de la muestra)."""
    if r.ancla == "otro_pdf=este_pdf":
        return "documento"
    if r.huella in HUELLAS_LECTURA and r.ancla == "otro_pdf=xml":
        return "lectura"
    if r.motivo == "ocr" and r.huella == "un_digito" and r.detalle in CONFUSION_OCR:
        return "lectura"
    return "revisar"


def digitos(x):
    return str(abs(int(round(x))))


def huella(pdf, xml):
    """(huella, detalle) de un par PDF vs XML que difiere en valor absoluto. Solo mira los dos
    numeros; otra_columna / otra_linea / otro_monto se deciden afuera con el resto del fondo."""
    if pd.isna(pdf) or abs(pdf) <= TOL:
        return "cero", ""
    a, b = digitos(pdf), digitos(xml)
    if abs(xml) > TOL:
        x, p = abs(xml), abs(pdf)
        for k in range(1, 7):                  # con redondeo: 1.234.567 vs 1.235 (miles) es escala
            f = 10 ** k
            if abs(p - x * f) <= f / 2:
                return "escala", f"x{f}"
            if abs(x - p * f) <= f / 2:
                return "escala", f"/{f}"
    if len(a) == len(b) and len(a) >= 3:
        pos = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
        if len(pos) == 1:
            i = pos[0]
            return "un_digito", f"{b[i]}->{a[i]}"
        if len(pos) == 2 and pos[1] == pos[0] + 1 and a[pos[0]] == b[pos[1]] and a[pos[1]] == b[pos[0]]:
            return "transposicion", f"{b[pos[0]]}{b[pos[1]]}->{a[pos[0]]}{a[pos[1]]}"
    if abs(len(a) - len(b)) == 1:
        largo, corto = (a, b) if len(a) > len(b) else (b, a)
        for i in range(len(largo)):
            if largo[:i] + largo[i + 1:] == corto:
                return ("digito_extra" if largo is a else "digito_faltante"), largo[i]
    if len(a) >= len(b) + 2 and len(b) >= 3 and (a.startswith(b) or a.endswith(b)):
        return "pegado", ""
    return "sin_huella", ""


def cerca(v, valores):
    return any(abs(abs(v) - abs(x)) <= TOL for x in valores)


# --------------------------------------------------------------------------- pares
def pares_lineas():
    """03b subtotales + 03c lineas (tabla larga del 03e), con motivo ocr / solo_glosa / ''."""
    e = importlib.import_module("validaciones.estructura.03e_comparativos")
    t = e.leer_lineas()
    t["fuente"] = "03b/03c"
    t["estado"] = t["linea"].map(e.ESTADO).fillna("")
    return t[["rut", "anio", "fuente", "estado", "linea", "columna", "pagina", "motivo", "pdf", "xml"]]


RE_TERM = re.compile(r"(\w+)=(-?[\d.]+|nan|None)")


def pares_ecp():
    """Terminos de los chequeos del Total del ECP (inicio, aportes, rescates, neto, resultado,
    cierre) contra su XML."""
    c = pd.read_csv(P / "ecp_chequeos.csv", dtype={"rut": str}, low_memory=False,
                    usecols=lambda k: k in {"rut", "anio", "columna", "pagina", "chequeo", "es_total", "ocr",
                                            "pdf", "xml"})
    c = c[c["es_total"].astype(str) == "True"]
    filas = []
    for r in c.itertuples():
        xv = {k: float(v) for k, v in RE_TERM.findall(str(r.xml)) if v not in ("nan", "None")}
        for k, v in RE_TERM.findall(str(r.pdf)):
            if k in xv and v not in ("nan", "None"):
                filas.append((r.rut, r.anio, "03d", "ECP", k, r.columna, r.pagina,
                              "ocr" if str(r.ocr) == "True" else "", float(v), xv[k]))
    d = pd.DataFrame(filas, columns=["rut", "anio", "fuente", "estado", "linea", "columna", "pagina", "motivo",
                                     "pdf", "xml"])
    return d.drop_duplicates(["rut", "anio", "linea", "columna", "pagina"])


# --------------------------------------------------------------------------- evidencias
def ancla(dif):
    """Otra version PDF de la misma cifra (03e): para actual t, el comparativo del PDF t+1;
    para anterior t, el actual del PDF t-1."""
    c = pd.read_csv(P / "comparativos_pdf.csv", dtype={"rut": str}, low_memory=False,
                    usecols=["rut", "anio_t", "linea", "pdf_t", "pdf_t1"])
    act = c.rename(columns={"anio_t": "anio", "pdf_t1": "otro_pdf"}).assign(columna="actual")
    ant = c.assign(anio=c["anio_t"] + 1).rename(columns={"pdf_t": "otro_pdf"}).assign(columna="anterior")
    o = pd.concat([act[["rut", "anio", "linea", "columna", "otro_pdf"]],
                   ant[["rut", "anio", "linea", "columna", "otro_pdf"]]]).drop_duplicates(
        ["rut", "anio", "linea", "columna"])
    m = dif.merge(o, on=["rut", "anio", "linea", "columna"], how="left")

    def k(r):
        if pd.isna(r.otro_pdf):
            return "sin_ancla"
        if abs(abs(r.otro_pdf) - abs(r.xml)) <= TOL:
            return "otro_pdf=xml"
        if abs(abs(r.otro_pdf) - abs(r.pdf)) <= TOL:
            return "otro_pdf=este_pdf"
        return "otro_pdf_distinto"
    m["ancla"] = [k(r) for r in m.itertuples()]
    m.loc[m["fuente"] == "03d", "ancla"] = "no_aplica"
    return m


def confianza(dif):
    """Confianza OCR de la palabra leida y de la pagina (solo filas OCR)."""
    conf, conf_pag = [], []
    cache = {}
    for r in dif.itertuples():
        if r.motivo != "ocr" or pd.isna(r.pagina):
            conf.append(None)
            conf_pag.append(None)
            continue
        key = (r.rut, int(r.anio))
        if key not in cache:
            pags = {}
            for f in (COORDS / str(r.rut) / str(int(r.anio))).glob("*.ocr.json.gz"):
                try:
                    with gzip.open(f, "rt", encoding="utf-8") as h:
                        pags.update(json.load(h).get("paginas") or {})
                except (OSError, ValueError):
                    pass
            cache = {key: pags}               # un fondo-anio a la vez: dif viene ordenado
        pg = cache[key].get(str(int(r.pagina)))
        if not pg:
            conf.append(None)
            conf_pag.append(None)
            continue
        objetivo = digitos(r.pdf) if pd.notna(r.pdf) and abs(r.pdf) > TOL else None
        cs = [w[5] for w in pg.get("palabras", []) if objetivo and len(w) > 5 and RE_DIG.sub("", w[0]) == objetivo]
        conf.append(min(cs) if cs else None)
        conf_pag.append(pg.get("conf_num"))
    dif["conf"] = conf
    dif["conf_pagina"] = conf_pag
    return dif


def otros_montos(dif, todos):
    """otra_columna / otra_linea / otro_monto para las sin_huella."""
    xml_fa = {}
    cta = pd.read_csv(P / "cuentas.csv", dtype={"rut": str}, usecols=["rut", "anio", "valor"], low_memory=False)
    cta = cta.merge(dif[["rut", "anio"]].drop_duplicates(), on=["rut", "anio"])
    cta["valor"] = pd.to_numeric(cta["valor"], errors="coerce")
    for k, g in cta.dropna().groupby(["rut", "anio"]):
        xml_fa[k] = set(g["valor"].abs().round(0))
    por_linea = {(r.rut, r.anio, r.linea, r.columna): r.xml for r in todos.itertuples()}
    por_col = {k: set(g.dropna().abs()) for k, g in todos.groupby(["rut", "anio", "estado", "columna"])["xml"]}
    out = []
    for r in dif.itertuples():
        h, det = r.huella, r.detalle
        # el monto exacto de otra cifra esperada pesa mas que una huella de digito (700 vs -500 con
        # operacion = -700 es fila corrida, no un 5 leido como 7)
        if h != "cero" and pd.notna(r.pdf):
            otra = "anterior" if r.columna == "actual" else "actual"
            x_otra = por_linea.get((r.rut, r.anio, r.linea, otra))
            if x_otra is not None and pd.notna(x_otra) and abs(abs(x_otra) - abs(r.pdf)) <= TOL:
                h, det = "otra_columna", ""
            elif cerca(r.pdf, por_col.get((r.rut, r.anio, r.estado, r.columna), set()) - {abs(r.xml)}):
                h, det = "otra_linea", ""
            elif h == "sin_huella" and round(abs(r.pdf)) in xml_fa.get((r.rut, r.anio), set()) and abs(r.pdf) >= 1000:
                h = "otro_monto"
        out.append((h, det))
    dif["huella"], dif["detalle"] = zip(*out) if out else ([], [])
    return dif


# --------------------------------------------------------------------------- ECP
def barridos_ecp():
    cel = pd.read_csv(P / "ecp_celdas.csv", dtype={"rut": str}, low_memory=False,
                      usecols=["rut", "anio", "columna", "pagina", "ocr", "fila", "es_total", "valor"])
    tot = cel[cel["es_total"].astype(str) == "True"].pivot_table(
        index=["rut", "anio", "columna", "pagina", "ocr"], columns="fila", values="valor", aggfunc="first").reset_index()
    for f in ("inicio", "aportes", "rescates", "neto", "cierre"):
        if f not in tot:
            tot[f] = float("nan")
    a = tot[tot["neto"].notna() & tot["rescates"].notna() & (tot["rescates"].abs() > TOL)
            & ((tot["neto"].abs() - tot["rescates"].abs()).abs() <= TOL)
            & tot["aportes"].fillna(0).abs().gt(TOL)].assign(barrido="neto=rescates")
    dos = tot.groupby(["rut", "anio", "pagina"])["columna"].transform("nunique") >= 2
    p = tot[dos]
    act = p[p["columna"] == "actual"][["rut", "anio", "pagina", "cierre"]].rename(columns={"cierre": "cierre_actual"})
    b = p[p["columna"] == "anterior"].merge(act, on=["rut", "anio", "pagina"])
    b = b[b["inicio"].notna() & ((b["inicio"].abs() - b["cierre_actual"].abs()).abs() <= TOL)
          & (b["cierre_actual"].abs() > TOL)].assign(barrido="inicio_anterior=cierre_actual")
    out = pd.concat([a, b.drop(columns="cierre_actual")], ignore_index=True)
    print(f"\n== ECP: bloques Total leidos {len(tot)} | paginas con dos columnas {int(dos.sum())} bloques")
    print(out.groupby(["barrido", "ocr"]).size().to_string())
    return out


# --------------------------------------------------------------------------- main
def tabla(t, titulo):
    print(f"\n== {titulo}")
    print(t.to_string())


def main():
    V.mkdir(exist_ok=True)
    t = pd.concat([pares_lineas(), pares_ecp()], ignore_index=True)
    t = t[t["pdf"].notna() | t["xml"].notna()]
    t["motivo"] = t["motivo"].replace("", "texto")
    comp = t[t["xml"].notna()].copy()
    comp["difiere"] = [pd.isna(p) or abs(abs(p) - abs(x)) > TOL for p, x in zip(comp["pdf"], comp["xml"])]
    pag = comp.groupby(["rut", "anio", "pagina"])["difiere"].agg(["mean", "size"]).rename(
        columns={"mean": "frac_pagina", "size": "n_pagina"})
    comp = comp.join(pag, on=["rut", "anio", "pagina"])

    r = comp.groupby(["fuente", "motivo"])["difiere"].agg(["size", "sum", "mean"])
    r["mean"] = (100 * r["mean"]).round(2)
    tabla(r.rename(columns={"size": "cifras", "sum": "difieren", "mean": "%"}), "cifras comparadas con su XML")

    dif = comp[comp["difiere"]].copy()
    dif["huella"], dif["detalle"] = zip(*[huella(p, x) for p, x in zip(dif["pdf"], dif["xml"])])
    print(f"\n{len(dif)} cifras distintas; buscando otra columna / otra linea / otro monto...")
    dif = otros_montos(dif, comp)
    dif = ancla(dif)
    dif = dif.sort_values(["rut", "anio", "pagina"])
    print("confianza OCR de las palabras...")
    dif = confianza(dif)
    dif["pagina_mal"] = (dif["frac_pagina"] >= 0.5) & (dif["n_pagina"] >= 6)
    dif["dif_abs"] = (dif["pdf"].fillna(0).abs() - dif["xml"].abs()).abs()

    dif["clase"] = [clase(r) for r in dif.itertuples()]
    tabla(pd.crosstab(dif["huella"], dif["motivo"], margins=True), "huella x motivo (cifras distintas)")
    tabla(pd.crosstab([dif["motivo"], dif["pagina_mal"]], dif["clase"], margins=True),
          "clase: documento (el PDF la repite) / lectura (confirmada) / revisar (base de la muestra)")
    tabla(pd.crosstab([dif["motivo"], dif["huella"]], dif["ancla"]), "ancla: la otra version PDF de la cifra")
    tabla(pd.crosstab(dif["pagina_mal"], dif["motivo"]),
          "pagina con >= 50% de cifras distintas (>= 6 cifras): problema de pagina, no de digito")
    o = dif[dif["motivo"] == "ocr"]
    if len(o):
        tabla(pd.Series(Counter(o.loc[o["huella"] == "un_digito", "detalle"])).sort_values(ascending=False).head(15),
              "OCR un_digito: esperado->leido (top 15)")
        bins = pd.cut(o["conf"], [-1, 50, 70, 85, 95, 100], labels=["<50", "50-70", "70-85", "85-95", ">=95"])
        tabla(pd.crosstab(bins.cat.add_categories("sin_palabra").fillna("sin_palabra"), o["huella"]),
              "OCR: confianza de la palabra leida x huella")
        tabla(o.groupby("anio").size(), "OCR: cifras distintas por anio")
    enc = pd.read_csv(P / "encabezados.csv", dtype={"rut": str}, usecols=["rut", "anio", "nombre_agf", "es_ultimo_envio"])
    enc = enc[enc["es_ultimo_envio"]].drop(columns="es_ultimo_envio")
    dif = dif.merge(enc, on=["rut", "anio"], how="left")
    sh = dif[(dif["huella"] == "sin_huella") & ~dif["pagina_mal"]]
    tabla(sh.groupby(["motivo", "ancla"]).size(), "sin_huella fuera de paginas malas: candidatos a diferencia real")
    tabla(sh.groupby("nombre_agf").size().sort_values(ascending=False).head(10), "sin_huella por AGF (top 10)")

    cols = ["rut", "anio", "nombre_agf", "fuente", "estado", "linea", "columna", "pagina", "motivo", "pdf", "xml",
            "dif_abs", "huella", "detalle", "ancla", "otro_pdf", "conf", "conf_pagina", "frac_pagina", "n_pagina",
            "pagina_mal", "clase"]
    dif[cols].to_csv(V / "diag_lectura.csv", index=False, encoding="utf-8-sig")
    barridos_ecp().to_csv(V / "diag_lectura_ecp.csv", index=False, encoding="utf-8-sig")
    print(f"\n-> {V / 'diag_lectura.csv'} y diag_lectura_ecp.csv")


if __name__ == "__main__":
    main()

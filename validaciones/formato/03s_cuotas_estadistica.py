"""
03s - Notas de cuotas en circulacion e informacion estadistica contra los estados
================================================================================

Primer chequeo cuantitativo del contenido de dos notas que la CMF pide a todos los fondos mutuos
(revision 2026-12-04: la nota existe en el 96% de los fondo-anio; la suma interna generica de tablas en texto
corrido no es confiable, por eso cada nota tiene su lector):

Cuotas en circulacion (NIC 32 / modelo CMF). Cuotas x valor cuota de cada serie:
  - aritmetica: un renglon con valor cuota, cuotas y monto (dos numeros con 4 decimales y un monto entero):
    valor cuota x cuotas / 1.000 = monto impreso (+-1 y 0,001%).
  - activo neto: la suma de cuotas x valor cuota de las series del anio t (los renglones hasta la tabla del
    anio anterior) = activo neto atribuible del ESF en el XML. El producto no depende del orden de las
    columnas, asi que sirve para tablas con o sin monto. No lee la prosa ni las tablas traspuestas (series en
    columnas).

Informacion estadistica (Circular 1997): la fila de diciembre (valor cuota, total de activos del fondo,
remuneracion, participes) por serie. El total de activos de diciembre = total activo del ESF del XML.

Escala: valor cuota en pesos (o dolares) y montos en miles; se acepta la potencia de 10 (0 o 3) que deja la
razon mas cerca de 1.

Clases (por fondo-anio y chequeo): ok (<= TOL_OK), desvio (<= TOL_DESVIO), no_cuadra, sin_lectura. Es un
diagnostico: no entra al 04c hasta revisar una muestra (los "no_cuadra" son primero sospecha de lectura).

Lee:     notas.csv, notas_texto.parquet (03n), hechos del XML
Escribe: cuotas_estadistica.csv (rut, anio, chequeo, clase, nota, valor_nota, valor_xml, rel, detalle)
"""
import re
import sys
import unicodedata

import pandas as pd

from config import CMF_HOME
from motor import hechos

P = CMF_HOME / "procesado"
AN, TA = "ActivoNetoAtribuibleALosParticipes", "TotalActivo"
TOL_OK, TOL_DESVIO = 0.0005, 0.01
RE_DEC4 = re.compile(r"(?<![\d.,])\d{1,3}(?:\.\d{3})*,\d{4}(?![\d])")
RE_ENTERO = re.compile(r"(?<![\d.,])\(?\d{1,3}(?:\.\d{3})+\)?(?![\d,])|(?<![\d.,])\d{1,3}(?![\d.,])")
RE_DIC = re.compile(r"(?i)\b(diciembre|dic)(?:[-./ ]?\d{2,4})?\b")


def norm(t):
    t = unicodedata.normalize("NFKD", str(t).upper())
    return "".join(ch for ch in t if not unicodedata.combining(ch))


def dec4(s):
    return float(s.replace(".", "").replace(",", "."))


def entero(s):
    neg = s.startswith("(")
    v = int(re.sub(r"\D", "", s))
    return -v if neg else v


def renglones_cuotas(texto, anio):
    """[(producto valor cuota x cuotas, monto impreso o None)] de los renglones del anio t: desde el primer
    renglon con dos numeros de 4 decimales hasta la primera linea que nombra el anio anterior."""
    out, empezo = [], False
    for l in texto.splitlines():
        ds = RE_DEC4.findall(l)
        if empezo and str(anio - 1) in l and len(ds) < 2:
            break
        if len(ds) != 2:
            continue
        empezo = True
        resto = RE_DEC4.sub(" ", l)
        ms = [entero(x) for x in RE_ENTERO.findall(resto) if "." in x or x.startswith("(")]
        out.append((dec4(ds[0]) * dec4(ds[1]), ms[-1] if ms else None))
    return out


def escala_rel(valor, xml):
    """(rel, k): valor / (xml x 10^k) con k en (0, 3) lo mas cerca de 1."""
    if not xml or pd.isna(xml) or not valor:
        return None, None
    cands = [(valor / (xml * 10 ** k), k) for k in (0, 3)]
    return min(cands, key=lambda c: abs(c[0] - 1))


def clase(rel):
    if rel is None:
        return "sin_lectura"
    d = abs(rel - 1)
    return "ok" if d <= TOL_OK else "desvio" if d <= TOL_DESVIO else "no_cuadra"


def chequear_cuotas(texto, anio, an_xml):
    """(fila del chequeo activo neto, fila del chequeo aritmetico)."""
    rs = renglones_cuotas(texto, anio)
    prod = sum(p for p, _ in rs)
    rel, k = escala_rel(prod, an_xml)
    fila_an = dict(chequeo="cuotas_activo_neto", clase=clase(rel) if rs else "sin_lectura",
                   valor_nota=round(prod / 10 ** k, 1) if k is not None else None, valor_xml=an_xml,
                   rel=rel, detalle=f"{len(rs)} series")
    con_monto = [(p, m) for p, m in rs if m]
    malos = [(p, m) for p, m in con_monto if abs(p / 1000 - m) > max(1, abs(m) * 1e-5)
             and abs(p - m) > max(1, abs(m) * 1e-5)]
    fila_ar = dict(chequeo="cuotas_aritmetica",
                   clase="sin_lectura" if not con_monto else "no_cuadra" if malos else "ok",
                   valor_nota=len(con_monto), valor_xml=None, rel=None,
                   detalle="; ".join(f"{p / 1000:,.0f} vs {m:,}" for p, m in malos[:3]))
    return fila_an, fila_ar


def totales_diciembre(texto):
    """Total de activos de cada fila de diciembre: el primer monto entero despues del valor cuota."""
    out = []
    for l in texto.splitlines():
        for seg in re.split(r"(?i)(?=\b(?:diciembre|dic)\b)", l):
            if not RE_DIC.match(seg.strip()):
                continue
            m = RE_DEC4.search(seg)
            if not m:
                continue
            ms = [entero(x) for x in RE_ENTERO.findall(seg[m.end():]) if "." in x]
            if ms:
                out.append(ms[0])
    return out


def chequear_estadistica(texto, ta_xml, ta_ant):
    tot = totales_diciembre(texto)
    if not tot or not ta_xml:
        return dict(chequeo="estadistica_total_activo", clase="sin_lectura", valor_nota=None, valor_xml=ta_xml,
                    rel=None, detalle=f"{len(tot)} filas de diciembre")
    mejor = min((escala_rel(t, ta_xml) + (t,) for t in tot), key=lambda c: abs(c[0] - 1))
    rel, k, t = mejor
    c = clase(rel)
    if c != "ok" and ta_ant and any(abs(escala_rel(x, ta_ant)[0] - 1) <= TOL_OK for x in tot):
        c = "solo_anterior"
    return dict(chequeo="estadistica_total_activo", clase=c, valor_nota=t / 10 ** k, valor_xml=ta_xml, rel=rel,
                detalle=f"{len(tot)} filas de diciembre")


def main():
    i = pd.read_csv(P / "notas.csv", dtype={"rut": str}, usecols=["rut", "anio", "n", "titulo"])
    t = pd.read_parquet(P / "notas_texto.parquet").merge(i, on=["rut", "anio", "n"])
    t["tn"] = t["titulo"].map(norm)
    x = hechos.xml()
    sel = lambda cod, ctx: {(r, a): v for r, a, v in
                            x[(x["codigo"] == cod) & (x["serie"] == "") & (x["contexto"] == ctx)]
                            [["rut", "anio", "valor"]].itertuples(index=False)}
    an, ta, ta_ant = sel(AN, "PeriodoActual"), sel(TA, "PeriodoActual"), sel(TA, "PeriodoAnterior")

    filas = []
    cu = t[t["tn"].str.contains("CUOTAS EN CIRCULACION")].drop_duplicates(["rut", "anio"])
    for r in cu.itertuples():
        for f in chequear_cuotas(str(r.texto), int(r.anio), an.get((r.rut, r.anio))):
            filas.append(dict(rut=r.rut, anio=r.anio, nota=r.n, **f))
    es = t[t["tn"].str.contains("INFORMACION ESTADISTICA")].drop_duplicates(["rut", "anio"])
    for r in es.itertuples():
        f = chequear_estadistica(str(r.texto), ta.get((r.rut, r.anio)), ta_ant.get((r.rut, r.anio)))
        filas.append(dict(rut=r.rut, anio=r.anio, nota=r.n, **f))
    d = pd.DataFrame(filas)
    d.to_csv(P / "cuotas_estadistica.csv", index=False, encoding="utf-8-sig")

    pd.set_option("display.width", 220)
    print("fondo-anio por chequeo y clase:")
    print(pd.crosstab(d["chequeo"], d["clase"], margins=True).to_string())
    for ch in d["chequeo"].unique():
        n = d[(d["chequeo"] == ch) & d["clase"].isin(["no_cuadra", "desvio"])]
        if len(n):
            print(f"\n{ch}, no cuadra o desvio (muestra):")
            print(n.sample(min(10, len(n)), random_state=1)[["rut", "anio", "nota", "clase", "valor_nota",
                                                             "valor_xml", "rel", "detalle"]].to_string(index=False))
    print(f"\nsalida: {P / 'cuotas_estadistica.csv'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

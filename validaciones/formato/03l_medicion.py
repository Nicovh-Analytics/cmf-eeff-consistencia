"""
03l - Medicion incoherente entre el ESF y el ERI
================================================

Un activo a costo amortizado reconoce intereses por tasa efectiva, deterioro y la ganancia o perdida al
darlo de baja (NIIF 9 5.7.2; NIC 1.82(aa)); los cambios de valor razonable en resultados son de los activos
y pasivos a valor razonable con efecto en resultados (NIIF 9 5.7.1). Un ERI con "Cambios netos en valor
razonable de activos y pasivos financieros a valor razonable con efecto en resultados" distinto de cero en un
periodo en que el ESF no tiene nada a valor razonable, ni al inicio ni al cierre, no calza: o la cartera esta
mal rotulada en el ESF o la linea del ERI. (Revision 2026-11-28: un fondo con toda la cartera a costo
amortizado en el ESF de 2019 y 2018 y cambios en valor razonable en el ERI de los dos anios.)

Por documento (PDF y XML por separado) y columna:
  ERI de la columna      CambiosNetosEnValorRazonable... (|cifra| >= MIN_MONTO)
  ESF al cierre          activos a VR (y los entregados en garantia) y pasivos a VR de esa columna
  ESF al inicio          actual: la columna anterior del mismo documento; anterior: la columna anterior del
                         documento del anio previo (si no hay, sin_inicio)
  incoherente si al cierre y al inicio no hay nada a valor razonable.

Un cambio de criterio se ve coherente: el anio anterior queda como se presento (costo amortizado, sin cambios
en VR) y desde la fecha de reclasificacion el ESF trae el valor razonable y el ERI sus cambios (NIIF 9 5.6.1 y
5.6.2, prospectivo; NIIF 7.12B revela fecha, motivo y monto). Lo que este chequeo no distingue: una cartera a
VR comprada y vendida dentro del anio (sin saldo al inicio ni al cierre); por eso es hallazgo, no error.

Circular 1990 (SVS, 2010): los fondos tipo 1 (deuda de corto plazo <= 90 dias) llevan la cartera a TIR de
compra y la ajustan a mercado cuando se desvia de su valor de liquidacion mas alla de unas bandas; los EEFF
revelan la cartera a TIR de compra y a tasa de mercado. Esa cartera figura "a costo amortizado" y el ajuste
como "cambios netos en valor razonable": criterio del regulador, que prima (revision 2026-11-28). Se separa:

  ajuste_mercado_cmf     tipo 1 (03k) o una nota que menciona la TIR de compra, el ajuste a mercado o la
                         Circular 1990, y la cartera (costo amortizado + valor razonable) del periodo es la
                         misma en el documento vecino (t+1 para la columna actual, t-1 para la anterior):
                         hallazgo no daniño
  medicion_incoherente   el resto, o la cartera cambia de monto en el vecino al pasar de una cuenta a otra

documento:  ambos (el PDF y el XML: la incoherencia esta en los EEFF y el XML la copia), PDF (solo el PDF: el
            XML trae la cartera en otra cuenta, coherente con el ERI) o XML (solo el XML).

Lee:      hechos del XML y del PDF (motor/hechos)
Escribe:  medicion.csv (rut, anio, columna, documento, cambios_vr, vr_inicio, vr_cierre, ca_inicio, ca_cierre,
          con_inicio, pagina)
"""
import re
import sys

import pandas as pd

from config import CMF_HOME
from motor import hechos

P = CMF_HOME / "procesado"
MIN_MONTO = 10
CAMBIOS = "CambiosNetosEnValorRazonableDeActivosYPasivosFinancierosAValorRazonableConEfectoEnResultados"
VR = ("ActivosFinancierosAValorRazonableConEfectoEnResultados",
      "ActivosFinancierosAValorRazonableConEfectoEnResultadosEntregadosEnGarantia",
      "PasivosFinancierosAValorRazonableConEfectoEnResultados")
CA = "ActivosFinancierosACostoAmortizado"
CTX = {"actual": "PeriodoActual", "anterior": "PeriodoAnterior"}
CARTERA = (CA, VR[0], VR[1])
TOL = 2
RE_AJUSTE = re.compile(r"tir\s+de\s+compra|ajustes?\s+a\s+(?:precios?\s+de\s+|valor\s+de\s+|tasas?\s+de\s+)?mercado|"
                       r"circular\s+(?:n[°º.o]*\s*)?1\.?990\b", re.I)


def tabla(h):
    """{(rut, anio, contexto, estado, codigo): valor} y el conjunto de (rut, anio, contexto) con ESF."""
    h = h[(h["codigo"] != "") & (h["serie"].fillna("") == "")]
    if "codigo_repetido" in h:
        h = h[~h["codigo_repetido"].astype(bool)]
    v = h.set_index(["rut", "anio", "contexto", "estado", "codigo"])["valor"].to_dict()
    esf = set(zip(*[h.loc[h["estado"] == "ESF", c] for c in ("rut", "anio", "contexto")]))
    return v, esf


def suma(v, rut, anio, ctx, codigos):
    return sum(abs(v.get((rut, anio, ctx, "ESF", c)) or 0) for c in codigos)


def cartera_igual(v, esf, rut, anio, col):
    """La cartera (costo amortizado + valor razonable) del periodo es la misma en el documento vecino que lo
    presenta: t+1 (comparativo) para la columna actual, t-1 (cierre) para la anterior. None sin vecino."""
    ctx, vec = (("PeriodoActual", (rut, anio + 1, "PeriodoAnterior")) if col == "actual"
                else ("PeriodoAnterior", (rut, anio - 1, "PeriodoActual")))
    if vec not in esf:
        return None
    return abs(suma(v, rut, anio, ctx, CARTERA) - suma(v, *vec, CARTERA)) <= TOL


def incoherentes(v, esf):
    """[(rut, anio, columna, cambios, vr_inicio, vr_cierre, ca_inicio, ca_cierre, con_inicio, cartera_igual)]"""
    out = []
    for (rut, anio, ctx, est, cod), x in v.items():
        if est != "ERI" or cod != CAMBIOS or pd.isna(x) or abs(x) < MIN_MONTO:
            continue
        col = "actual" if ctx == "PeriodoActual" else "anterior"
        if (rut, anio, ctx) not in esf:
            continue
        ini = (rut, anio, "PeriodoAnterior") if col == "actual" else (rut, anio - 1, "PeriodoAnterior")
        con_inicio = ini in esf
        vr_c, vr_i = suma(v, rut, anio, ctx, VR), (suma(v, *ini, VR) if con_inicio else 0)
        if vr_c or vr_i:
            continue
        out.append((rut, anio, col, x, vr_i if con_inicio else None, vr_c,
                    suma(v, *ini, (CA,)) if con_inicio else None, suma(v, rut, anio, ctx, (CA,)), con_inicio,
                    cartera_igual(v, esf, rut, anio, col)))
    return out


def medir(hx, hp):
    cols = ["rut", "anio", "columna", "cambios_vr", "vr_inicio", "vr_cierre", "ca_inicio", "ca_cierre", "con_inicio",
            "cartera_igual"]
    x = pd.DataFrame(incoherentes(*tabla(hx)), columns=cols).assign(xml=True)
    p = pd.DataFrame(incoherentes(*tabla(hp)), columns=cols).assign(pdf=True)
    k = ["rut", "anio", "columna"]
    d = p.merge(x, on=k, how="outer", suffixes=("", "_xml"))
    solo_x = d["pdf"].isna()
    for c in cols[3:]:                      # solo en el XML: las cifras del XML
        d[c] = d[c].astype(object).where(~solo_x, d[c + "_xml"].astype(object))
    num = ["cambios_vr", "vr_inicio", "vr_cierre", "ca_inicio", "ca_cierre"]
    d[num] = d[num].apply(pd.to_numeric, errors="coerce")
    ep, ex = d["pdf"].fillna(False).astype(bool), d["xml"].fillna(False).astype(bool)
    d["documento"] = ["ambos" if p_ and x_ else "PDF" if p_ else "XML" for p_, x_ in zip(ep, ex)]
    d = d.drop(columns=[c + "_xml" for c in cols[3:] if c != "cambios_vr"])
    pag = hp[(hp["estado"] == "ERI") & (hp["codigo"] == CAMBIOS)].drop_duplicates(["rut", "anio"])
    d = d.merge(pag[["rut", "anio", "pagina"]], on=["rut", "anio"], how="left")
    return d.drop(columns=["pdf", "xml"]).sort_values(k).reset_index(drop=True)


def notas_ajuste(claves):
    """{(rut, anio)} cuyas notas (03n) mencionan la TIR de compra, el ajuste a mercado o la Circular 1990."""
    ruta = P / "notas_texto.parquet"
    if not ruta.exists() or not claves:
        return set()
    t = pd.read_parquet(ruta, filters=[("rut", "in", sorted({r for r, _ in claves}))])
    t = t[[(r, a) in claves for r, a in zip(t["rut"], t["anio"])]]
    return {(r, a) for r, a, x in zip(t["rut"], t["anio"], t["texto"]) if RE_AJUSTE.search(str(x))}


def clasificar(d, tipo_fondo, con_nota):
    """tipo: ajuste_mercado_cmf (criterio del regulador, la cartera no cambia en el vecino) o medicion_incoherente."""
    d = d.copy()
    d["tipo_fondo"] = [tipo_fondo.get((r, a)) for r, a in zip(d["rut"], d["anio"])]
    d["nota_ajuste"] = [(r, a) in con_nota for r, a in zip(d["rut"], d["anio"])]
    regulador = (d["tipo_fondo"] == 1) | d["nota_ajuste"]
    cambia = d["cartera_igual"].map(lambda x: x is False or x == False)  # noqa: E712 (puede venir como objeto)
    d["tipo"] = ["ajuste_mercado_cmf" if r and not c else "medicion_incoherente" for r, c in zip(regulador, cambia)]
    return d


def main():
    d = medir(hechos.xml(), hechos.pdf())
    tf = P / "tipo_fondo.csv"
    tf = pd.read_csv(tf, dtype={"rut": str}) if tf.exists() else pd.DataFrame(columns=["rut", "anio", "tipo"])
    tipo_fondo = {(r, a): (None if pd.isna(t) else int(t)) for r, a, t in zip(tf["rut"], tf["anio"], tf["tipo"])}
    d = clasificar(d, tipo_fondo, notas_ajuste(set(zip(d["rut"], d["anio"]))))
    d.to_csv(P / "medicion.csv", index=False, encoding="utf-8-sig")
    pd.set_option("display.width", 200)
    fa = d[["rut", "anio"]].drop_duplicates()
    print(f"ERI con cambios en valor razonable y ESF sin nada a valor razonable al inicio ni al cierre: {len(d)} "
          f"columnas en {len(fa)} fondo-anio")
    print("por documento:", d["documento"].value_counts().to_dict(),
          f"| sin ESF de inicio: {int((~d['con_inicio'].astype(bool)).sum())}"
          f" | con cartera a costo amortizado: {int((d['ca_cierre'] > 0).sum())}")
    print("\ntipo de fondo x nota que menciona TIR de compra / ajuste a mercado / Circular 1990 (columnas):")
    print(pd.crosstab(d["tipo_fondo"].fillna(0).astype(int), d["nota_ajuste"], margins=True).to_string())
    print("cartera en el documento vecino:", d["cartera_igual"].map({True: "igual", False: "cambia"})
          .fillna("sin vecino").value_counts().to_dict())
    print("clasificacion (fondo-anio):", d.drop_duplicates(["rut", "anio", "tipo"])["tipo"].value_counts().to_dict())
    enc = pd.read_csv(P / "encabezados.csv", dtype={"rut": str, "rut_agf": str},
                      usecols=["rut", "anio", "rut_agf", "es_ultimo_envio"])
    enc = enc[enc["es_ultimo_envio"]].drop_duplicates(["rut", "anio"])
    d = d.merge(enc[["rut", "anio", "rut_agf"]], on=["rut", "anio"], how="left")
    if len(d):
        from config import nombres_agf
        nom = nombres_agf()
        g = d.groupby("rut_agf").agg(columnas=("rut", "size"), fondos=("rut", "nunique"),
                                     anios=("anio", lambda s: f"{s.min()}-{s.max()}"))
        g.index = [str(nom.get(r, r))[:40] for r in g.index]
        print("\npor AGF:")
        print(g.sort_values("columnas", ascending=False).head(12).to_string())
        print("\npor anio del documento:", d.groupby("anio").size().to_dict())
        f = lambda v: "-" if pd.isna(v) else f"{v:,.0f}".replace(",", ".")
        print("\nmuestra:")
        for r in d.sample(min(12, len(d)), random_state=1).sort_values(["rut", "anio"]).itertuples():
            print(f"  {r.rut} {r.anio} {r.columna:<8} {r.documento:<5} cambios VR {f(r.cambios_vr):>12} | "
                  f"costo amortizado inicio {f(r.ca_inicio):>13} cierre {f(r.ca_cierre):>13} | pag {f(r.pagina)}")
    for rut, anio in zip(sys.argv[1::2], map(int, sys.argv[2::2])):
        print(f"\n  {rut} {anio}:")
        print(d[(d["rut"] == rut) & (d["anio"] == anio)].to_string(index=False))
    print(f"\nsalida: {P / 'medicion.csv'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

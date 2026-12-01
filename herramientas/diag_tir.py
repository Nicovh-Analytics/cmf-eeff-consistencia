"""
Tabla de la Circular 1990 en las notas de los fondos tipo 1: como viene escrita
==============================================================================

Los fondos tipo 1 valorizan la cartera a TIR de compra y la ajustan a mercado cuando la desviacion supera 0,1%
(Circular 1990, letra c.2). Algunas notas traen la tabla "A TIR de compra M$ | A tasa de mercado M$ |
Diferencia M$" con una fila de totales; otras, la de NIIF 7.25 "Valor libro | Valor razonable". La mayoria de
las menciones de la TIR de compra es solo la politica (los umbrales 0,1% / 0,6% / 0,8%), sin cifras.

Este diagnostico busca, en el texto plano de las notas (03n), una fila de totales con dos o tres montos dentro
de los 2.500 caracteres que siguen a un encabezado de esas tablas, y mide:
  aritmetica   la diferencia impresa es la resta de las dos columnas (tolerancia 1)
  desviacion   |TIR de compra - mercado| / mercado: sobre 0,1% es una desviacion revelada sobre el limite
Imprime conteos, la distribucion de la desviacion y ejemplos de cada clase, mas encabezados sin fila de totales
leida (otros formatos).

Uso:   PYTHONPATH=. python herramientas/diag_tir.py > verificacion/diag_tir.txt
Lee:   tipo_fondo.csv (03k), notas_texto.parquet (03n)
"""
import re
import sys

import pandas as pd

from config import CMF_HOME

P = CMF_HOME / "procesado"
# encabezado de la TABLA, no de la politica: "TIR de compra" y "mercado" y "M$" o "diferencia" en pocos
# caracteres ("A TIR de compra M$ | A tasa de mercado M$ | Diferencia M$"), o "valorizacion fondos tipo 1"
RE_ENC = re.compile(r"tir\s+de\s+compra[^.]{0,80}?mercado[^.]{0,60}?(?:m\$|diferencia)|"
                    r"valorizaci[oó]n\s+(?:de\s+)?fondos\s+tipo\s+1|"
                    r"valor\s+libro\s*(?:m\$)?\s+valor\s+razonable", re.I)
NUM = r"(?:\(?-?\d{1,3}(?:\.\d{3})*\)?|-)"
# montos separados por espacios en la MISMA linea ([ \t], no \s: \s cruzaba a la linea siguiente)
RE_TOTAL = re.compile(rf"^[ \t]*(total(?:es)?[^\d\n(]*?)[ \t]+({NUM})[ \t]+({NUM})(?:[ \t]+({NUM}))?[ \t]*$",
                      re.I | re.M)
VENTANA = 1500
TOL = 2          # redondeo de cada columna a M$


def num(s):
    if s is None:
        return None
    s = s.strip()
    if s == "-":
        return 0.0
    neg = s.startswith("(") or s.startswith("-")
    v = float(re.sub(r"[^\d]", "", s) or 0)
    return -v if neg else v


def main():
    tf = pd.read_csv(P / "tipo_fondo.csv", dtype={"rut": str})
    t1 = set(zip(tf.loc[tf["tipo"] == 1, "rut"], tf.loc[tf["tipo"] == 1, "anio"]))
    nt = pd.read_parquet(P / "notas_texto.parquet", filters=[("rut", "in", sorted({r for r, _ in t1}))])
    nt = nt[[(r, a) in t1 for r, a in zip(nt["rut"], nt["anio"])]]
    filas, sin_total = [], []
    for r in nt.itertuples():
        txt = str(r.texto)
        for m in RE_ENC.finditer(txt):
            v = txt[m.start(): m.start() + VENTANA]
            t = RE_TOTAL.search(v)
            formato = "libro_razonable" if "libro" in m.group(0).lower() else "tir_mercado"
            if not t:
                sin_total.append((r.rut, r.anio, r.n, formato, v[:500]))
                continue
            a, b, c = num(t.group(2)), num(t.group(3)), num(t.group(4))
            filas.append(dict(rut=r.rut, anio=r.anio, n=r.n, formato=formato, glosa=t.group(1).strip(),
                              tir=a, mercado=b, dif=c, linea=t.group(0).strip()))
    d = pd.DataFrame(filas).drop_duplicates(["rut", "anio", "tir", "mercado"])
    # la misma tabla vuelve como comparativo en el PDF del anio siguiente: una vez por fondo y cifras
    d["repetida"] = d.duplicated(["rut", "tir", "mercado"], keep="first")
    print(f"fondo-anio tipo 1: {len(t1)}; con notas: {nt[['rut', 'anio']].drop_duplicates().shape[0]}")
    if d.empty:
        print("sin filas de totales")
        return 0
    d["resta"] = d["tir"] - d["mercado"]
    d["aritmetica"] = [None if pd.isna(c) else (abs(abs(c) - abs(x)) <= TOL) for c, x in zip(d["dif"], d["resta"])]
    d["desv_pct"] = 100 * d["resta"].abs() / d["mercado"].abs().where(d["mercado"] != 0)
    fa = d[["rut", "anio"]].drop_duplicates()
    print(f"filas de totales leidas: {len(d)} en {len(fa)} fondo-anio; por formato: "
          f"{d['formato'].value_counts().to_dict()}")
    print(f"encabezados sin fila de totales leida: {len(sin_total)} en "
          f"{len({(x[0], x[1]) for x in sin_total})} fondo-anio")
    pd.set_option("display.width", 220)
    for f, g in d.groupby("formato"):
        print(f"\n== {f}: {len(g)} filas")
        print("  aritmetica (con diferencia impresa):", g["aritmetica"].value_counts(dropna=False).to_dict())
        print("  desviacion % (percentiles):",
              g["desv_pct"].describe(percentiles=[.5, .9, .99]).round(4).to_dict())
        u = g[~g["repetida"]]
        print(f"  tablas distintas (sin el comparativo repetido): {len(u)} en {u[['rut', 'anio']].drop_duplicates().shape[0]}"
              f" fondo-anio; sobre 0,1%: {int((u['desv_pct'] > 0.1).sum())}; aritmetica mala: "
              f"{int((u['aritmetica'] == False).sum())}")  # noqa: E712
        g = u
        cols = ["rut", "anio", "n", "tir", "mercado", "dif", "desv_pct", "aritmetica", "linea"]
        print("  sobre 0,1%:")
        print(g[g["desv_pct"] > 0.1][cols].head(12).to_string(index=False))
        print("  aritmetica mala:")
        print(g[g["aritmetica"] == False][cols].head(12).to_string(index=False))  # noqa: E712
        print("  al azar:")
        print(g.sample(min(6, len(g)), random_state=1)[cols].to_string(index=False))
    print("\n== encabezados sin fila de totales (6 ejemplos):")
    for rut, anio, n, f, v in sin_total[:: max(1, len(sin_total) // 6)][:6]:
        limpio = re.sub(r"[ \t]+", " ", v)
        print(f"\n--- {rut} {anio} nota {n} ({f})\n{limpio}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

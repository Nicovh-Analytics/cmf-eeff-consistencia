"""
03q - Tabla de la Circular 1990 en las notas: TIR de compra contra tasa de mercado
==================================================================================

Los fondos tipo 1 (Circular 1578: duracion de la cartera <= 90 dias) valorizan la cartera a TIR de compra y la
ajustan a mercado cuando la desviacion supera 0,1% del valor de la cartera (Circular 1990, SVS 2010; 0,6% u
0,8% por instrumento). Muchas notas revelan la tabla "Valorizacion a TIR de compra M$ | a tasa de mercado M$ |
Diferencia M$" (Circular 1990 letra c.2). De su fila de totales (o, si no tiene, de la linea "Activos
financieros a costo amortizado") se mide:

  desviacion   |TIR de compra - mercado| / mercado
  aritmetica   la diferencia impresa es la resta de las dos columnas (tolerancia TOL, redondeo a M$)

Clases (revision 2026-12-01):
  ok             desviacion <= 0,1% y la resta cuadra
  (mercado_copiado: la columna de mercado es la de la tabla del anio anterior; dato, no clase)
  desviacion     0,1% < desviacion <= MAX_PLAUSIBLE: la nota revela una desviacion sobre el limite sin
                 ajustar (hallazgo normativo; el ajuste puede haberse hecho despues del cierre)
  incoherente    desviacion > MAX_PLAUSIBLE: con duracion <= 90 dias el precio se mueve ~0,25% por punto de
                 tasa; un 1% pide ~4 puntos de tasa en el anio, y la tabla revisada (revision de un fondo, 2026-12-01) traia
                 +27% en un pagare del Banco Central y -6% en depositos: la columna de mercado no corresponde.
                 Error de la nota (cifras que no corresponden)
  invertida      la misma tabla vuelve en el PDF siguiente con las columnas al reves: una de las dos notas tiene
                 los rotulos invertidos (error de la nota; un caso, en la de t; sin desviacion derivada)
  ajustada       sobre 0,1% pero el ESF es la columna de mercado: el fondo ajusto (sin observacion)
  metodo         la diferencia impresa no es la resta de los totales pero si la suma de las diferencias por
                 linea en valor absoluto: presentacion de la nota, no cifra mala
  aritmetica     la diferencia impresa no es la resta ni la suma en valor absoluto: error de la nota

Contra el ESF del XML (cartera = activos a costo amortizado + a valor razonable, con los entregados en
garantia): esf_igual dice que columna de la tabla es la cartera del balance (tir, mercado o ninguna). Si el ESF
es la columna TIR de compra, el activo neto y el valor cuota se calcularon con ella.

La misma tabla vuelve como comparativo en el PDF del anio siguiente: se cuenta una vez (repetida). Solo el
formato TIR de compra / mercado; la tabla NIIF 7.25 "valor libro / valor razonable" es otra revelacion.

Lee:     notas_texto.parquet (03n), tipo_fondo.csv (03k), hechos del XML (motor/hechos)
Escribe: circular1990.csv (una fila por tabla leida)
"""
import re
import sys

import pandas as pd

from config import CMF_HOME
from motor import hechos

P = CMF_HOME / "procesado"
LIMITE = 0.1           # % Circular 1990, nivel cartera
MAX_PLAUSIBLE = 1.0    # %: sobre esto, no es una desviacion de una cartera <= 90 dias
TOL = 2
VENTANA = 1500
RE_ENC = re.compile(r"tir\s+de\s+compra[^.]{0,80}?mercado[^.]{0,60}?(?:m\$|diferencia|variaci[oó]n)|"
                    r"valorizaci[oó]n\s+(?:de\s+)?fondos\s+tipo\s+1", re.I)
NUM = r"(?:\(?-?\d{1,3}(?:\.\d{3})*\)?|-)"
# montos en la MISMA linea ([ \t], no \s)
RE_TOTAL = re.compile(rf"^[ \t]*(total(?:es)?[^\d\n(]*?)[ \t]+({NUM})[ \t]+({NUM})(?:[ \t]+({NUM}))?[ \t]*$",
                      re.I | re.M)
RE_CA = re.compile(rf"^[ \t]*(activos\s+financieros\s+a\s+costo\s+amortizado)[ \t]+({NUM})[ \t]+({NUM})"
                   rf"(?:[ \t]+({NUM}))?[ \t]*$", re.I | re.M)
RE_FILA = re.compile(rf"^[ \t]*([A-Za-zÁÉÍÓÚáéíóúñÑ$*][^\n]*?)[ \t]+({NUM})[ \t]+({NUM})[ \t]+({NUM})[ \t]*$", re.M)


def num(s):
    if s is None:
        return None
    s = s.strip()
    if s == "-":
        return 0.0
    v = float(re.sub(r"[^\d]", "", s) or 0)
    return -v if s.startswith("(") or s.startswith("-") else v


def tablas(texto):
    """[(glosa, tir, mercado, dif, suma_abs_filas, linea)] de cada tabla TIR de compra / mercado del texto."""
    out, hasta = [], -1
    for m in RE_ENC.finditer(texto):
        if m.start() < hasta:                 # otro encabezado de la misma tabla ("fondos tipo 1 ... TIR de compra")
            continue
        v = texto[m.end(): m.end() + VENTANA]
        t = RE_TOTAL.search(v) or RE_CA.search(v)
        if not t:
            continue
        hasta = m.end() + t.end()
        filas = [f for f in RE_FILA.finditer(v[: t.start()]) if not re.match(r"\s*total", f.group(1), re.I)]
        suma = sum(abs(num(f.group(4))) for f in filas) if filas else None
        out.append((t.group(1).strip(), num(t.group(2)), num(t.group(3)), num(t.group(4)), suma,
                    t.group(0).strip()))
    return out


def clasificar(tir, mercado, dif, suma_abs):
    """(clase, desviacion %, aritmetica)."""
    desv = 100 * abs(tir - mercado) / abs(mercado) if mercado else None
    arit = None if dif is None else abs(abs(dif) - abs(tir - mercado)) <= TOL
    if desv is None:
        return "sin_base", desv, arit
    if desv > MAX_PLAUSIBLE:
        return "incoherente", desv, arit
    if arit is False:
        if suma_abs is not None and abs(abs(dif) - suma_abs) <= TOL * 4:
            return "metodo", desv, arit
        return "aritmetica", desv, arit
    return ("desviacion" if desv > LIMITE else "ok"), desv, arit


CARTERA = ("ActivosFinancierosACostoAmortizado", "ActivosFinancierosAValorRazonableConEfectoEnResultados",
           "ActivosFinancierosAValorRazonableConEfectoEnResultadosEntregadosEnGarantia")


def cartera_xml():
    """{(rut, anio, columna): cartera del ESF del XML}."""
    h = hechos.xml()
    h = h[(h["estado"] == "ESF") & h["codigo"].isin(CARTERA) & (h["serie"].fillna("") == "")]
    if "codigo_repetido" in h:
        h = h[~h["codigo_repetido"].astype(bool)]
    h = h.assign(columna=h["contexto"].map({"PeriodoActual": "actual", "PeriodoAnterior": "anterior"}))
    return h.groupby(["rut", "anio", "columna"])["valor"].sum().to_dict()


def igual(x, ref):
    return ref is not None and not pd.isna(x) and abs(x - ref) <= max(TOL, 1e-5 * abs(ref))


def main():
    tf = pd.read_csv(P / "tipo_fondo.csv", dtype={"rut": str})
    t1 = set(zip(tf.loc[tf["tipo"] == 1, "rut"], tf.loc[tf["tipo"] == 1, "anio"]))
    nt = pd.read_parquet(P / "notas_texto.parquet")
    filas = []
    for r in nt.itertuples():
        for k, (glosa, tir, mer, dif, suma, linea) in enumerate(tablas(str(r.texto))):
            clase, desv, arit = clasificar(tir, mer, dif, suma)
            filas.append(dict(rut=r.rut, anio=r.anio, nota=r.n, columna="actual" if k == 0 else "anterior",
                              tipo1=(r.rut, r.anio) in t1, glosa=glosa, tir=tir, mercado=mer, dif=dif,
                              suma_abs_filas=suma, desv_pct=desv, aritmetica=arit, clase=clase, linea=linea))
    d = pd.DataFrame(filas, columns=["rut", "anio", "nota", "columna", "tipo1", "glosa", "tir", "mercado", "dif",
                                     "suma_abs_filas", "desv_pct", "aritmetica", "clase", "linea"])
    d = d.drop_duplicates(["rut", "anio", "tir", "mercado"]).sort_values(["rut", "anio", "columna"])
    cx = cartera_xml()
    d["esf_cartera"] = [cx.get((r, a, c)) for r, a, c in zip(d["rut"], d["anio"], d["columna"])]
    d["esf_igual"] = ["tir" if igual(t, e) else "mercado" if igual(m_, e) else ("sin_esf" if e is None else "ninguna")
                      for t, m_, e in zip(d["tir"], d["mercado"], d["esf_cartera"])]
    # La misma tabla en t (actual) y en t+1 (comparativo) con las columnas al reves: una de las dos notas tiene los
    # rotulos invertidos y no se sabe cual (el fondo pudo ajustar a mercado: entonces la mal rotulada es la de t+1).
    # Un caso, en la de t; la de t+1 no cuenta, y de ninguna se deriva una desviacion.
    d["lo"], d["hi"] = d[["tir", "mercado"]].min(axis=1), d[["tir", "mercado"]].max(axis=1)
    orient = d.groupby(["rut", "lo", "hi"])["tir"].transform("nunique") > 1
    d["repetida"] = d.duplicated(["rut", "lo", "hi"], keep="first")
    d.loc[orient & ~d["repetida"], "clase"] = "invertida"
    # sobre 0,1% con el ESF en la columna de mercado: el fondo ajusto la cartera a mercado (lo que pide la norma)
    d.loc[(d["clase"] == "desviacion") & (d["esf_igual"] == "mercado"), "clase"] = "ajustada"
    d = d.drop(columns=["lo", "hi"])
    # columna de mercado copiada de la tabla del anio anterior (revision 2026-12-01: un fondo de 2015 traia en
    # "mercado" las cifras de mercado de 2014, con un % que no corresponde y el texto "no existio desviacion")
    # (el anio anterior: la columna comparativa del mismo PDF, o la tabla actual del PDF del anio anterior)
    prev = {}
    for r, a, m_, c in zip(d["rut"], d["anio"], d["mercado"], d["columna"]):
        prev.setdefault((r, a - 1 if c == "anterior" else a), []).append(m_)
    d["mercado_copiado"] = [c == "actual" and not igual(m_, t) and any(igual(m_, x) for x in prev.get((r, a - 1), []))
                            for r, a, m_, t, c in zip(d["rut"], d["anio"], d["mercado"], d["tir"], d["columna"])]
    d.to_csv(P / "circular1990.csv", index=False, encoding="utf-8-sig")

    u = d[~d["repetida"]]
    print(f"fondo-anio tipo 1: {len(t1)}; con la tabla TIR de compra / mercado: "
          f"{d.loc[d['tipo1'], ['rut', 'anio']].drop_duplicates().shape[0]} (y {d.loc[~d['tipo1'], ['rut', 'anio']].drop_duplicates().shape[0]} "
          f"que no son tipo 1 en el 03k)")
    print(f"tablas distintas: {len(u)}; por clase: {u['clase'].value_counts().to_dict()}")
    print("desviacion % (tablas distintas):", u["desv_pct"].describe(percentiles=[.5, .9]).round(4).to_dict())
    pd.set_option("display.width", 220)
    print("\nla cartera del ESF (XML) es la columna... (tablas distintas):")
    print(pd.crosstab(u["clase"], u["esf_igual"], margins=True).to_string())
    cols = ["rut", "anio", "nota", "columna", "tir", "mercado", "dif", "suma_abs_filas", "desv_pct", "esf_igual",
            "clase"]
    try:
        from config import nombres_agf
        enc = pd.read_csv(P / "encabezados.csv", dtype={"rut": str, "rut_agf": str}, usecols=["rut", "rut_agf"])
        agf, nom = dict(zip(enc["rut"], enc["rut_agf"])), nombres_agf()
        x = u[u["clase"].isin(["incoherente", "invertida", "aritmetica", "desviacion"])]
        print("\nobservadas por administradora:", x.assign(a=x["rut"].map(agf).map(lambda a: str(nom.get(a, a))[:30]))
              .groupby("a")["clase"].value_counts().unstack(fill_value=0).to_string())
    except (OSError, KeyError, ValueError):
        pass
    print("\ncolumna de mercado igual a la del anio anterior:", int(u["mercado_copiado"].sum()),
          u[u["mercado_copiado"]]["clase"].value_counts().to_dict())
    for c in ("incoherente", "invertida", "aritmetica", "metodo", "desviacion", "ajustada"):
        x = u[u["clase"] == c]
        if len(x):
            print(f"\n{c} ({len(x)}):")
            print(x[cols].head(15).to_string(index=False))
    print(f"\nsalida: {P / 'circular1990.csv'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

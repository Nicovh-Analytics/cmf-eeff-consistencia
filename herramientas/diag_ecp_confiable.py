"""
Por que un bloque del ECP no es confiable (04d: entidades no_evaluable; cobertura: plantilla 1,8 puntos)
=====================================================================================================

El 03d marca confiable un bloque si cada fila suma sus series al Total (suma_series, TOL 2) y los chequeos de la
columna Total cuadran (transacciones, evolucion). Este diagnostico separa, en la columna actual:

  redondeo     solo falla suma_series y por poco: |dif| <= series/2 + 1 (cada serie redondeada a M$)
  series_1_2   falla suma_series en 1 o 2 filas, por mas que el redondeo
  series_3+    falla suma_series en 3 o mas filas (columna corrida, serie perdida o leida dos veces)
  total        cuadran las series y falla un chequeo de la columna Total
  ambos        fallan los dos
y si la columna Total del bloque cuadra en sus chequeos y coincide con el XML (>= 50% de las filas): ese Total
sirve para verificar el estado aunque las series no sumen.

Uso:   PYTHONPATH=. python herramientas/diag_ecp_confiable.py
Lee:   ecp_bloques.csv, ecp_chequeos.csv, encabezados.csv
"""
import sys

import pandas as pd

from config import CMF_HOME, nombres_agf

P = CMF_HOME / "procesado"
TOL = 2


def verdad(s):
    return s.astype(str).str.strip().str.lower().isin(["true", "1", "1.0"])


def main():
    b = pd.read_csv(P / "ecp_bloques.csv", dtype={"rut": str})
    b = b[b["columna"] == "actual"].drop_duplicates(["rut", "anio"])
    ch = pd.read_csv(P / "ecp_chequeos.csv", dtype={"rut": str}, low_memory=False)
    ch = ch[ch["columna"] == "actual"]
    nc = b[~verdad(b["confiable"])].copy()
    print(f"bloques actuales: {len(b)}; no confiables: {len(nc)} ({len(nc) / len(b):.1%}); "
          f"OCR entre ellos: {int(verdad(nc['ocr']).sum())}")
    ch["mal"] = ch["dif"].abs() > TOL
    es_total = verdad(ch["es_total"])
    g = ch.groupby(["rut", "anio"])
    suma = ch[(ch["chequeo"] == "suma_series") & ch["mal"]].groupby(["rut", "anio"])["dif"]
    n_suma, max_suma = suma.size(), suma.apply(lambda d: d.abs().max())
    tot_mal = ch[es_total & ch["mal"]].groupby(["rut", "anio"]).size()
    tot_n = ch[es_total].groupby(["rut", "anio"]).size()
    k = list(zip(nc["rut"], nc["anio"]))
    nc["filas_mal"] = [int(n_suma.get(x, 0)) for x in k]
    nc["max_dif"] = [float(max_suma.get(x, 0)) for x in k]
    nc["total_mal"] = [int(tot_mal.get(x, 0)) for x in k]
    nc["total_chequeos"] = [int(tot_n.get(x, 0)) for x in k]
    series = (nc["n_cols"] - 1).clip(lower=1)

    def motivo(r, s):
        if r.filas_mal and r.total_mal:
            return "ambos"
        if r.total_mal:
            return "total"
        if r.max_dif <= s / 2 + 1:
            return "redondeo"
        return "series_1_2" if r.filas_mal <= 2 else "series_3+"
    nc["motivo"] = [motivo(r, s) for r, s in zip(nc.itertuples(), series)]
    coinc = pd.to_numeric(nc["coincide_xml"], errors="coerce").fillna(0)
    nc["total_sirve"] = (nc["total_mal"] == 0) & (nc["total_chequeos"] > 0) & (coinc >= 0.5)

    pd.set_option("display.width", 200)
    print("\nmotivo x el Total sirve (cuadra y coincide con el XML):")
    print(pd.crosstab(nc["motivo"], nc["total_sirve"], margins=True).to_string())
    print("\nmotivo x numero de columnas del bloque:")
    print(pd.crosstab(nc["motivo"], pd.cut(nc["n_cols"], [0, 2, 4, 6, 8, 10, 20]), margins=True).to_string())
    print("\nmotivo x anio:")
    print(pd.crosstab(nc["motivo"], nc["anio"]).to_string())
    filas = ch[(ch["chequeo"] == "suma_series") & ch["mal"]].merge(nc[["rut", "anio"]], on=["rut", "anio"])
    filas["fila"] = filas["pdf"].astype(str).str.split("=").str[0]
    print("\nfilas donde no suman las series (filas, en bloques no confiables):",
          filas["fila"].value_counts().head(12).to_dict())
    enc = pd.read_csv(P / "encabezados.csv", dtype={"rut": str, "rut_agf": str})
    enc = enc[enc["es_ultimo_envio"]].drop_duplicates(["rut", "anio"])[["rut", "anio", "rut_agf"]]
    nc = nc.merge(enc, on=["rut", "anio"], how="left")
    nom = nombres_agf()
    print("\npor AGF (top 8):")
    for a, x in nc.groupby("rut_agf").size().sort_values(ascending=False).head(8).items():
        y = nc[nc["rut_agf"] == a]
        print(f"  {str(nom.get(a, a))[:40]:<40} {x:>4}  {y['motivo'].value_counts().to_dict()}  "
              f"total sirve {int(y['total_sirve'].sum())}")
    print("\nejemplos por motivo (rut anio pagina n_cols filas_mal max_dif):")
    for m_, y in nc.groupby("motivo"):
        print(f"  {m_}: " + "; ".join(f"{r.rut} {r.anio} p{r.pagina} c{r.n_cols} f{r.filas_mal} d{r.max_dif:,.0f}"
                                      for r in y.head(6).itertuples()))
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""
05s - Segmentos: cada fondo-anio legible y cada estado (ESF, ERI, EFE, ECP) segun cuantos errores y hallazgos
de la parte 1 tiene, con los atributos para cruzar (lectura, ECP confiable, vigencia, anio).

Segmento (por celda fondo-anio x estado, y por fondo-anio con todos sus estados):
    limpio            sin error ni hallazgo
    solo_hallazgo     hallazgos, ningun error
    un_error          un error (con o sin hallazgos)
    varios_errores    dos o mas errores

Los casos de todo el documento (estado "todos": PDF sin estados, borrador, XML de otro periodo) van en la fila
del fondo-anio, no en una celda. No identifica fondos ni AGF en lo que imprime.

Lee:      inventario.csv (05i), casos_unicos.csv (04c), ecp_bloques.csv (03d)
Escribe:  data/procesado/segmentos_celda.csv (rut, anio, estado, n_err, n_hall, segmento, atributos),
          segmentos_fondo_anio.csv y segmentos_resumen.csv (segmento x atributo, en % de las filas del grupo)
"""
import pandas as pd

from config import CMF_HOME
from comun.partes import es_contenido_nota
from comun.presentacion import HALLAZGOS

P = CMF_HOME / "procesado"
ESTADOS = ["ESF", "ERI", "EFE", "ECP"]
SEGMENTOS = ["limpio", "solo_hallazgo", "un_error", "varios_errores"]
LEGIBLE = ("parcial", "evaluable")


def segmento(n_err, n_hall):
    """Segmento de una celda o fondo-anio por su numero de errores y hallazgos."""
    if n_err >= 2:
        return "varios_errores"
    if n_err == 1:
        return "un_error"
    return "solo_hallazgo" if n_hall > 0 else "limpio"


def conteos(cu):
    """Errores y hallazgos de la parte 1 por (rut, anio, estado). La presentacion menor y los hallazgos de las
    notas no cuentan, como en el 05 y el inventario."""
    cu = cu[~es_contenido_nota(cu)]
    tipo = cu["tipo"].astype(str)
    m = pd.DataFrame({"rut": cu["rut"], "anio": cu["anio_doc"].astype(int),
                      "estado": cu["estado_raiz"].where(cu["estado_raiz"].isin(ESTADOS), "todos"),
                      "n_err": tipo.str.startswith("error").astype(int),
                      "n_hall": tipo.isin(HALLAZGOS).astype(int)})
    return m.groupby(["rut", "anio", "estado"], as_index=False)[["n_err", "n_hall"]].sum()


def ecp_confiable(b):
    """Estado del ECP de la columna actual: confiable (las filas suman al Total), no_confiable, sin_bloque."""
    b = b[b["columna"] == "actual"]
    c = b.groupby(["rut", "anio"])["confiable"].agg(lambda s: s.astype(str).str.lower().isin(["true", "1"]).any())
    return c.map({True: "confiable", False: "no_confiable"}).rename("ecp")


def celdas(inv, n, ecp):
    """Una fila por fondo-anio legible x estado, con sus conteos y atributos."""
    leg = inv[inv["motivo"].isin(LEGIBLE)][["rut", "anio", "lectura", "vig"]]
    base = leg.merge(pd.DataFrame({"estado": ESTADOS}), how="cross")
    c = base.merge(n, on=["rut", "anio", "estado"], how="left")
    c[["n_err", "n_hall"]] = c[["n_err", "n_hall"]].fillna(0).astype(int)
    c = c.merge(ecp.reset_index(), on=["rut", "anio"], how="left")
    c["ecp"] = c["ecp"].fillna("sin_bloque")
    c["segmento"] = [segmento(e, h) for e, h in zip(c["n_err"], c["n_hall"])]
    return c


def fondo_anio(c, n):
    """Totales por fondo-anio: suma de sus celdas mas los casos de todo el documento."""
    doc = n[n["estado"] == "todos"].drop(columns="estado")
    f = (c.groupby(["rut", "anio", "lectura", "vig", "ecp"], as_index=False)[["n_err", "n_hall"]].sum()
          .merge(doc, on=["rut", "anio"], how="left", suffixes=("", "_doc")))
    for k in ("n_err", "n_hall"):
        f[k] = f[k] + f.pop(k + "_doc").fillna(0).astype(int)
    f["segmento"] = [segmento(e, h) for e, h in zip(f["n_err"], f["n_hall"])]
    return f


def resumen(d, por, nivel):
    """% de filas de cada segmento por grupo, con n y errores por 100 filas."""
    t = pd.crosstab(d[por], d["segmento"], normalize="index").reindex(columns=SEGMENTOS, fill_value=0) * 100
    t = t.round(1)
    g = d.groupby(por)
    t.insert(0, "n", g.size())
    t["errores_por_100"] = (g["n_err"].sum() / g.size() * 100).round(1)
    t["hallazgos_por_100"] = (g["n_hall"].sum() / g.size() * 100).round(1)
    t = t.reset_index().rename(columns={por: "grupo"})
    t.insert(0, "atributo", por)
    t.insert(0, "nivel", nivel)
    return t


def main():
    inv = pd.read_csv(P / "inventario.csv", dtype={"rut": str})
    cu = pd.read_csv(P / "casos_unicos.csv", dtype={"rut": str}, low_memory=False)
    b = pd.read_csv(P / "ecp_bloques.csv", dtype={"rut": str}, usecols=["rut", "anio", "columna", "confiable"])
    n = conteos(cu)
    c = celdas(inv, n, ecp_confiable(b))
    f = fondo_anio(c, n)
    f["anio_grupo"] = pd.cut(f["anio"], [2010, 2012, 2017, 2022, 2025], labels=["2011-12", "2013-17", "2018-22", "2023-25"])
    c["anio_grupo"] = c["anio"].map(dict(zip(f["anio"], f["anio_grupo"])))

    r = pd.concat([resumen(f.assign(total="todos"), "total", "fondo_anio")]
                  + [resumen(f, k, "fondo_anio") for k in ("lectura", "ecp", "vig", "anio_grupo")]
                  + [resumen(c, "estado", "celda")]
                  + [resumen(c[c["estado"] == "ECP"], "ecp", "celda_ECP")]
                  + [resumen(c[c["estado"] == e].assign(**{"lectura_" + e: c["lectura"]}), "lectura_" + e, "celda_" + e)
                     for e in ESTADOS])
    c.to_csv(P / "segmentos_celda.csv", index=False, encoding="utf-8-sig")
    f.to_csv(P / "segmentos_fondo_anio.csv", index=False, encoding="utf-8-sig")
    r.to_csv(P / "segmentos_resumen.csv", index=False, encoding="utf-8-sig")

    with pd.option_context("display.width", 160, "display.max_columns", 20):
        print(f"fondo-anio legibles {len(f)}; celdas {len(c)}; errores {int(c['n_err'].sum())} en celdas "
              f"+ {int(f['n_err'].sum() - c['n_err'].sum())} de todo el documento")
        print(r.to_string(index=False))


if __name__ == "__main__":
    main()

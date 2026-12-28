"""Datos de los graficos de la parte 1 (errores en los estados financieros), desde las salidas del pipeline.

Lee casos_unicos.csv e inventario.csv y escribe procesado/graficos_*.csv; no copia cifras a mano, para que los
graficos se regeneren cuando cambie el conteo. Solo agregados: ni rut ni administradora.

    python herramientas/datos_graficos.py

Tasas sobre los fondo-anio legibles (inventario): el numero de fondos cambia entre anios, un conteo mostraria
sobre todo cuantos fondos habia. Los anios con muchos escaneados son un piso (lo que no cuadra en OCR es lectura).
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import CMF_HOME  # noqa: E402
from comun.partes import es_contenido_nota  # noqa: E402

P = CMF_HOME / "procesado"

DOCUMENTO = {"error_PDF": "PDF", "error_XML": "XML", "error_cruce": "sin determinar",
             "error_continuidad": "continuidad"}
ORDEN_DOC = ["PDF", "XML", "sin determinar", "continuidad"]
ORDEN_ESTADO = ["ESF", "ERI", "EFE", "ECP", "todos"]


def errores_parte1(cu):
    cu = cu[~es_contenido_nota(cu)]
    e = cu[cu["tipo"].astype(str).str.startswith("error")].copy()
    e["documento"] = e["tipo"].map(DOCUMENTO).fillna("otro")
    e["estado"] = e["estado_raiz"].where(e["estado_raiz"].isin(ORDEN_ESTADO[:-1]), "todos")
    return e


def tablas(cu, inv):
    e = errores_parte1(cu)
    leg = inv[inv["lectura"].isin(["texto", "ocr", "mixto"])]
    n_anio = leg.groupby("anio").size()

    # 1. por anio: % de fondo-anio con error y errores por 100, con la fraccion escaneada (el piso)
    fa = e[["rut", "anio"]].drop_duplicates().assign(con_error=True)
    la = leg.merge(fa, on=["rut", "anio"], how="left")
    la["con_error"] = la["con_error"].fillna(False).astype(bool)
    anio = pd.DataFrame({
        "legibles": n_anio,
        "pct_escaneado": (la["lectura"] != "texto").groupby(la["anio"]).mean() * 100,
        "pct_con_error": la.groupby("anio")["con_error"].mean() * 100,
        "errores_por_100": e.groupby("anio").size().reindex(n_anio.index, fill_value=0) / n_anio * 100,
    })
    # la misma tasa solo en los PDF con texto: separa el piso de los escaneados
    tx = la[la["lectura"] == "texto"]
    anio["pct_con_error_texto"] = tx.groupby("anio")["con_error"].mean() * 100

    # 2. por anio y documento: errores por 100 fondo-anio legibles
    ad = (e.groupby(["anio", "documento"]).size().unstack(fill_value=0)
          .reindex(index=n_anio.index, columns=ORDEN_DOC, fill_value=0))
    ad = ad.div(n_anio, axis=0) * 100

    # 3. por estado y documento (conteo; la base es la misma para los cuatro estados)
    ed = (e.groupby(["estado", "documento"]).size().unstack(fill_value=0)
          .reindex(index=ORDEN_ESTADO, columns=ORDEN_DOC, fill_value=0))
    ed["total"] = ed.sum(axis=1)

    # 4. por mecanismo y documento
    md = e.groupby(["mecanismo", "documento"]).size().unstack(fill_value=0).reindex(columns=ORDEN_DOC, fill_value=0)
    md["total"] = md.sum(axis=1)
    md = md.sort_values("total", ascending=False)
    return {"anio": anio.round(1), "anio_documento": ad.round(2), "estado_documento": ed,
            "mecanismo_documento": md}


def main():
    cu = pd.read_csv(P / "casos_unicos.csv", dtype={"rut": str}, low_memory=False).rename(columns={"anio_doc": "anio"})
    inv = pd.read_csv(P / "inventario.csv", dtype={"rut": str})
    t = tablas(cu, inv)
    pd.set_option("display.width", 160)
    for k, df in t.items():
        df.to_csv(P / f"graficos_{k}.csv", encoding="utf-8-sig")
        print(f"\n{k}:\n{df}")
    print(f"\nerrores parte 1: {int(t['estado_documento']['total'].sum())} -> {P}/graficos_*.csv")


if __name__ == "__main__":
    main()

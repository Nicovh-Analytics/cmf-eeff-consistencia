"""
Detalle de dos causas de cobertura perdida (cobertura.py): el comparativo que "depende" y el ECP "sin_texto"
==========================================================================================================

1. comparativo / depende (1,08 puntos): el estado de t se leyo y hay PDF de t+1, pero el 03e no dejo una
   comparacion evaluable. Por que, por celda fondo-anio x estado:
     t1_sin_leer    el mismo estado del PDF t+1 no se leyo (entidades no_evaluable en t+1)
     sin_filas      t y t+1 leidos, pero el 03e no tiene ninguna linea de ese estado (la columna anterior del
                    PDF t+1 o el subtotal de t no se ubico)
     solo_lectura   el 03e compara pero todas sus lineas son "lectura" (OCR, ubicada solo por glosa, monto 0)
     solo_sin_xml   todas sus lineas son "sin_xml" (falta el XML de t o t+1)
2. ECP / sin_texto (0,21 puntos): PDF escaneado sin el ECP leido. Por fondo-anio: si hay cache OCR, si el
   pase --ecp del 03o ya corrio (ecp_version), y que paginas tiene el OCR.

No toca el pipeline.

Uso:   PYTHONPATH=. python herramientas/diag_cobertura_detalle.py > verificacion/diag_cobertura_detalle.txt
Lee:   cobertura_causas.csv (cobertura.py), perfil_estado.csv (04d), comparativos_pdf.csv (03e),
       cruce_resumen.csv, coords_pdf/*.ocr.json.gz (03o)
"""
import gzip
import json
import sys
from pathlib import Path

import pandas as pd

from config import CMF_HOME, nombres_agf

P = CMF_HOME / "procesado"
LINEA_ESTADO = {
    "total_activo": "ESF", "total_pasivo": "ESF", "activo_neto": "ESF", "efectivo": "ESF",
    "total_ingresos": "ERI", "total_gastos": "ERI", "utilidad_operacion": "ERI", "resultado_eri": "ERI",
    "resultado_eri_despues": "ERI",
    "operacion": "EFE", "financiamiento": "EFE", "aumento_neto": "EFE", "evolucion_efectivo": "EFE",
    "saldo_final": "EFE",
}


def main():
    cc = pd.read_csv(P / "cobertura_causas.csv", dtype={"rut": str, "rut_agf": str})
    pe = pd.read_csv(P / "perfil_estado.csv", dtype={"rut": str})
    ent = {(r, a, e): v for r, a, e, v in zip(pe["rut"], pe["anio"], pe["estado"], pe["entidades"])}
    nom = nombres_agf()
    pd.set_option("display.width", 200)

    # 1. comparativo que depende
    d = cc[(cc["peldano"] == "comparativo") & (cc["causa"] == "depende")].copy()
    c = pd.read_csv(P / "comparativos_pdf.csv", dtype={"rut": str}, usecols=["rut", "anio_t", "linea", "clase"])
    c["estado"] = c["linea"].map(LINEA_ESTADO)
    cl = c.groupby(["rut", "anio_t", "estado"])["clase"].apply(set).to_dict()

    def motivo(r):
        if ent.get((r.rut, r.anio + 1, r.estado)) == "no_evaluable":
            return "t1_sin_leer"
        s = cl.get((r.rut, r.anio, r.estado))
        if not s:
            return "sin_filas"
        if s <= {"lectura"}:
            return "solo_lectura"
        if s <= {"sin_xml"}:
            return "solo_sin_xml"
        return "lectura+sin_xml"
    d["motivo"] = [motivo(r) for r in d.itertuples()]
    n = pe.shape[0]
    print(f"== 1. comparativo / depende: {len(d)} celdas ({100 * d['puntos'].sum() / n:.2f} puntos)")
    print(pd.crosstab(d["motivo"], d["estado"], margins=True).to_string())
    print("\npuntos por motivo:", (100 * d.groupby("motivo")["puntos"].sum() / n).round(2).to_dict())
    print("\npor anio:", pd.crosstab(d["motivo"], d["anio"]).to_string(), sep="\n")
    print("\npor administradora (top 8):")
    for a, k in d.groupby("rut_agf").size().sort_values(ascending=False).head(8).items():
        print(f"  {str(nom.get(a, a))[:40]:<40} {k:>4}  {d[d['rut_agf'] == a]['motivo'].value_counts().to_dict()}")
    if "lectura" in c["clase"].values:
        print("\nlineas del 03e en las celdas solo_lectura:",
              c.merge(d[d["motivo"] == "solo_lectura"][["rut", "anio", "estado"]].rename(columns={"anio": "anio_t"}))
              ["linea"].value_counts().to_dict())
    for m_, g in d.groupby("motivo"):
        print(f"\n  ejemplos {m_}: " + ", ".join(f"{r.rut} {r.anio} {r.estado}" for r in g.head(10).itertuples()))

    # 2. ECP sin texto
    s = cc[(cc["estado"] == "ECP") & (cc["causa"] == "sin_texto") & (cc["peldano"] == "entidades")]
    res = pd.read_csv(P / "cruce_resumen.csv", dtype={"rut": str}, usecols=["rut", "anio", "pdf", "estado"])
    pdf = {(r, a): (f, e) for r, a, f, e in zip(res["rut"], res["anio"], res["pdf"], res["estado"])}
    filas = []
    for r in s.itertuples():
        f, est03 = pdf.get((r.rut, r.anio), (None, None))
        info = dict(rut=r.rut, anio=r.anio, estado_03=est03, cache=False, ecp_version=0, paginas_ocr="", error="")
        if isinstance(f, str):
            ruta = CMF_HOME / "coords_pdf" / r.rut / str(r.anio) / (Path(f).stem + ".ocr.json.gz")
            if ruta.exists():
                try:
                    with gzip.open(ruta, "rt", encoding="utf-8") as fh:
                        j = json.load(fh)
                    info.update(cache=True, ecp_version=j.get("ecp_version", 0), error=str(j.get("error") or ""),
                                paginas_ocr=",".join(sorted(j.get("paginas", {}), key=int)))
                except (OSError, ValueError) as e:
                    info["error"] = str(e)[:40]
        filas.append(info)
    e = pd.DataFrame(filas)
    print(f"\n== 2. ECP / sin_texto: {len(e)} fondo-anio")
    if len(e):
        print("estado del 03:", e["estado_03"].value_counts().to_dict())
        print("con cache OCR:", int(e["cache"].sum()), "| pase --ecp hecho (ecp_version >= 2):",
              int((e["ecp_version"] >= 2).sum()), "| con error:", int((e["error"] != "").sum()))
        print(e.head(25).to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())

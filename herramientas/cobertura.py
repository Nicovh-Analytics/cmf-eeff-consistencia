"""
Desglose de la cobertura perdida: por que un peldano del 04d queda no_evaluable
===============================================================================

El 04d dice cuanto se pudo verificar (cobertura media por celda fondo-anio x estado). Este diagnostico dice
POR QUE se pierde el resto, para elegir donde rinde cada herramienta (OCR, extraccion de tablas, un modelo de
vision para el residuo). No toca el pipeline.

Cada peldano no_evaluable de cada celda recibe una causa:

  estructural          comparativo sin PDF del anio siguiente; continuidad sin XML del anio siguiente
                       (fondo nuevo o que se liquida): no se recupera con herramientas
  documento            el PDF no es del fondo-periodo o no trae estados (03f)
  sin_texto            el PDF no tiene texto en sus primeras paginas (escaneado) y no hay OCR de la pagina
  ocr                  la pagina del estado se leyo por OCR y aun asi no se ubico
  plantilla            PDF con texto y el lector no ubico el estado (plantilla, columnas, encabezado)
  depende              el peldano depende de otro estado o de otro anio que no se leyo (entre_estados,
                       comparativo, continuidad con el anio vecino legible pero el estado de este no)

Puntos perdidos = peldanos no_evaluables / peldanos posibles de la celda (como la cobertura del 04d): su suma
sobre todas las celdas, dividida por el numero de celdas, es exactamente 1 - cobertura media.

Uso:     PYTHONPATH=. python herramientas/cobertura.py
Lee:     perfil_estado.csv (04d), cruce_resumen.csv, encabezados.csv, estructura_efe.csv, ecp_bloques.csv,
         pdf_sin_estados.csv, texto_pdf/ (03), notas.csv (03n)
Escribe: cobertura_causas.csv (rut, anio, estado, peldano, causa)
"""
import json
import sys

import pandas as pd

from config import CMF_HOME, nombres_agf

P = CMF_HOME / "procesado"
DIR_TEXTO = CMF_HOME / "texto_pdf"
PEL = ["entidades", "suma", "entre_estados", "file", "comparativo", "continuidad"]
MIN_TEXTO = 500          # caracteres en las paginas cacheadas: menos, el PDF es imagen


def chars_texto(rut, anio):
    """Caracteres de texto en las paginas cacheadas por el 03 (0 si no hay cache)."""
    js = sorted((DIR_TEXTO / str(rut) / str(anio)).glob("*.json"))
    if not js:
        return 0
    try:
        pags = json.loads(js[-1].read_text(encoding="utf-8")).get("paginas") or []
    except (OSError, ValueError):
        return 0
    return sum(len((p or "").strip()) for p in pags)


def main():
    t = pd.read_csv(P / "perfil_estado.csv", dtype={"rut": str, "rut_agf": str})
    base = pd.read_csv(P / "cruce_resumen.csv", dtype={"rut": str}, usecols=["rut", "anio", "pdf"])
    con_pdf = set(zip(base.loc[base["pdf"].notna(), "rut"], base.loc[base["pdf"].notna(), "anio"]))
    enc = pd.read_csv(P / "encabezados.csv", dtype={"rut": str}, usecols=["rut", "anio", "es_ultimo_envio"])
    con_xml = set(zip(enc["rut"], enc["anio"]))
    # OCR por estado: pagina_ocr es booleana ("False" no vacio contaba como OCR y todo caia en ocr)
    verdad = lambda s: s.astype(str).str.strip().str.lower().isin(["true", "1", "1.0"])
    est = pd.read_csv(P / "estructura_efe.csv", dtype={"rut": str}, usecols=["rut", "anio", "pagina_ocr"])
    ocr_ef = set(zip(*[est.loc[verdad(est["pagina_ocr"]), k] for k in ("rut", "anio")]))
    ecp = pd.read_csv(P / "ecp_bloques.csv", dtype={"rut": str})
    ocr_ecp = (set(zip(*[ecp.loc[verdad(ecp["ocr"]) & (ecp["columna"] == "actual"), k] for k in ("rut", "anio")]))
               if "ocr" in ecp else set())
    print(f"fondo-anio con paginas OCR: ESF/ERI/EFE {len(ocr_ef)}; ECP {len(ocr_ecp)}")
    fa = t[["rut", "anio"]].drop_duplicates()
    texto = {(r, a): chars_texto(r, a) for r, a in zip(fa["rut"], fa["anio"])}

    def causa_lectura(r):
        if r["documento"] == "no":
            return "documento"
        if (r["rut"], r["anio"]) in (ocr_ecp if r["estado"] == "ECP" else ocr_ef):
            return "ocr"
        if texto.get((r["rut"], r["anio"]), 0) < MIN_TEXTO:
            return "sin_texto"
        return "plantilla"

    filas = []
    for _, r in t.iterrows():
        posibles = 4 if r["estado"] == "ECP" else 6
        for p in PEL:
            if r["estado"] == "ECP" and p in ("entre_estados", "comparativo"):
                continue
            if r[p] != "no_evaluable":
                continue
            leido = r["entidades"] != "no_evaluable"
            if p == "comparativo" and (r["rut"], r["anio"] + 1) not in con_pdf:
                c = "estructural"
            elif p == "continuidad" and (r["rut"], r["anio"] + 1) not in con_xml:
                c = "estructural"
            elif p in ("entidades", "suma", "file") or not leido:
                c = causa_lectura(r)
            else:
                c = "depende"
            filas.append(dict(rut=r["rut"], anio=r["anio"], estado=r["estado"], rut_agf=r.get("rut_agf"),
                              peldano=p, causa=c, puntos=1 / posibles))
    d = pd.DataFrame(filas)
    d.to_csv(P / "cobertura_causas.csv", index=False, encoding="utf-8-sig")

    n = len(t)
    pd.set_option("display.width", 200)
    print(f"celdas fondo-anio x estado: {n}; cobertura media {100 * t['cobertura'].mean():.1f}%; "
          f"perdida {100 * d['puntos'].sum() / n:.1f} puntos")
    print("\npuntos de cobertura perdidos por causa (de 100):")
    print((100 * d.groupby("causa")["puntos"].sum() / n).round(2).sort_values(ascending=False).to_string())
    print("\npor causa x peldano (puntos):")
    print((100 * d.pivot_table(index="causa", columns="peldano", values="puntos", aggfunc="sum", fill_value=0)
           / n).round(2).to_string())
    print("\npor causa x estado (puntos):")
    print((100 * d.pivot_table(index="causa", columns="estado", values="puntos", aggfunc="sum", fill_value=0)
           / n).round(2).to_string())
    lect = d[d["causa"].isin(["documento", "sin_texto", "ocr", "plantilla"]) & (d["peldano"] == "entidades")]
    print("\ncelda sin leer (entidades no_evaluable) por causa: fondo-anio x estado")
    print(pd.crosstab(lect["causa"], lect["estado"], margins=True).to_string())
    print("\n  fondo-anio distintos por causa:", lect.drop_duplicates(["rut", "anio", "causa"])["causa"]
          .value_counts().to_dict())
    nom = nombres_agf()
    g = lect.groupby("rut_agf").size().sort_values(ascending=False).head(8)
    print("\ncelda sin leer por AGF (top 8):")
    for r_, k in g.items():
        x = lect[lect["rut_agf"] == r_]
        print(f"  {str(nom.get(r_, r_))[:40]:<40} {k:>4}  {x['causa'].value_counts().to_dict()}")
    print("\ncelda sin leer por anio:", lect.groupby("anio").size().to_dict())
    pl = lect[lect["causa"] == "plantilla"].drop_duplicates(["rut", "anio"])
    if len(pl):
        print("\nejemplos de plantilla (fondo-anio con texto y un estado sin ubicar):",
              ", ".join(f"{r} {a}" for r, a in zip(pl["rut"].head(10), pl["anio"].head(10))))
    # notas
    nt = P / "notas.csv"
    if nt.exists():
        nn = pd.read_csv(nt, dtype={"rut": str}, usecols=["rut", "anio"]).drop_duplicates()
        sin = fa[[(r, a) not in set(zip(nn["rut"], nn["anio"])) for r, a in zip(fa["rut"], fa["anio"])]]
        cs = [("sin_texto" if texto.get((r, a), 0) < MIN_TEXTO else "plantilla") for r, a in zip(sin["rut"], sin["anio"])]
        print(f"\nnotas sin partir: {len(sin)} fondo-anio; {pd.Series(cs).value_counts().to_dict()}")
    print(f"\nsalida: {P / 'cobertura_causas.csv'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

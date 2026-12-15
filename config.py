"""
Parametros compartidos del pipeline
===================================

Una sola definicion para todos los scripts que la necesitan (03b, 04).
"""

import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parent      # raiz del repo (config.py vive ahi)

# Datos fuera del repo: variable de entorno CMF_HOME; sin ella, data/ dentro del repo (no se versiona)
CMF_HOME = Path(os.environ.get("CMF_HOME", RAIZ / "data"))
# Procesos en paralelo de las etapas que leen PDF. Por defecto deja dos nucleos libres; con un disco externo que
# se desconecta bajo carga (revision 2026-12-08), bajarlo: CMF_PROCESOS=4 python run.py
PROCESOS = max(1, int(os.environ.get("CMF_PROCESOS", (os.cpu_count() or 2) - 2)))
# Materialidad: diferencias iguales o menores al umbral se registran como
# observacion y no se revisan a mano. Se aplica sobre la diferencia absoluta,
# en la unidad en que reporta el fondo:
#   "$$"  moneda nacional, montos en miles de pesos (M$) -> 100
#   otra  (PROM, EUR, ...), montos en miles de la moneda   -> 1
UMBRAL_MATERIALIDAD = {"$$": 100}
UMBRAL_OTRA_MONEDA = 1


def umbral_materialidad(moneda) -> int:
    """Umbral para la moneda del fondo. Moneda desconocida o vacia: el umbral
    mas bajo (conservador: se revisa de mas antes que de menos)."""
    return UMBRAL_MATERIALIDAD.get(str(moneda).strip(), UMBRAL_OTRA_MONEDA)


# Casos conocidos (verificados a mano) para validar cada etapa. Identifican
# fondos, por eso viven fuera del repo: verificacion/casos_conocidos.csv
# (columnas: etapa, rut, anio, esperado). Sin el archivo, la validacion se omite.
def casos_conocidos(etapa: str) -> list:
    from pathlib import Path
    import csv
    ruta = Path(__file__).resolve().parent / "verificacion" / "casos_conocidos.csv"
    if not ruta.exists():
        return []
    with open(ruta, encoding="utf-8") as f:
        return [(r["rut"], int(r["anio"]), r["esperado"]) for r in csv.DictReader(f) if r["etapa"] == etapa]

# Fusiones de fondos cuyo patrimonio absorbido se presento en el saldo inicial del ECP (no como
# movimiento del anio): el inicio no empalma con el cierre anterior y no es error sino criterio de
# presentacion, revelado en notas (D-CU12). Verificadas a mano en el PDF; identifican fondos, por eso
# viven fuera del repo: verificacion/fusiones.csv (columnas: rut, anio, fecha, absorbido, evidencia).
# Sin el archivo esos quiebres quedan como error de continuidad.
def fusiones() -> dict:
    from pathlib import Path
    import csv
    ruta = Path(__file__).resolve().parent / "verificacion" / "fusiones.csv"
    if not ruta.exists():
        return {}
    with open(ruta, encoding="utf-8") as f:
        return {(r["rut"], int(r["anio"])): r for r in csv.DictReader(f)}

# Nombre canonico de cada AGF (por rut_agf): el mas reciente que parece razon social de AGF.
# Hay envios con valores genericos en el campo del nombre y AGF que cambian de nombre entre
# anios (compras, fusiones): un solo nombre por rut.
def nombres_agf() -> dict:
    import re
    import pandas as pd
    enc = pd.read_csv(CMF_HOME / "procesado" / "encabezados.csv", dtype={"rut_agf": str},
                      usecols=["rut_agf", "anio", "nombre_agf"]).dropna()
    valido = enc["nombre_agf"].str.contains(r"ADMINISTRADORA|ADM\.? ?GRAL|\bAGF\b|ASSET|FONDOS", case=False, regex=True)
    out = {}
    for rut, g in enc.sort_values("anio").groupby("rut_agf"):
        v = g[valido.loc[g.index]]
        out[rut] = (v if len(v) else g)["nombre_agf"].iloc[-1]
    return out
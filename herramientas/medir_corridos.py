"""
Medicion (no cambia nada): cuantas cifras del PDF cambia la correccion de montos corridos del
emparejador (comun/emparejar.py, _corregir_corridos), que usa el XML para confirmar el corrimiento.

Cada renglon que recibio los montos de su vecino (metodo corrido, glosa_partida o monto_sin_glosa) se
clasifica por lo que tenia impreso junto a su glosa antes de la correccion (actual_leido, anterior_leido):

    sin_monto     nada impreso: la cifra estaba en la linea sin glosa de al lado. Solo la maquina se
                  confunde; la correccion es lectura (criterio l).
    guion         solo "-" (cero) impreso: la glosa tiene su propio guion y la cifra esta en otra linea.
                  Un lector humano asigna mal la cifra: sin la correccion seria error del PDF (criterio e).
    cifra_propia  una cifra distinta impresa junto a la glosa: la correccion la reemplaza por la del
                  vecino. Error del PDF que la correccion esconde (criterio e), salvo que la revision
                  muestre que es un corrimiento de lectura de toda la columna.

guion + cifra_propia es la cota superior de errores del PDF que el XML puede estar escondiendo.
Medido en el 184: 39 renglones en 20 fondo-anio. Desde el 185 la correccion no reemplaza nada impreso,
asi que guion y cifra_propia deben dar 0: la herramienta queda como control.

Uso:  PYTHONPATH=. python herramientas/medir_corridos.py
-> data/procesado/medicion_corridos.csv (un renglon corregido por fila; con rut, no se versiona)
Requiere renglones_pdf.csv con actual_leido / anterior_leido (03b del 184 en adelante).
"""
import sys

import pandas as pd

from config import CMF_HOME

P = CMF_HOME / "procesado"
RECIBE = ("corrido", "glosa_partida", "monto_sin_glosa")
COLS = (("actual", "actual_leido"), ("anterior", "anterior_leido"))
TOL = 0.5
RIESGO = ("guion", "cifra_propia")


def clasificar(fila) -> str:
    """Clase de un renglon que recibio montos (ver docstring del modulo). El peor caso de sus columnas."""
    leidos = [(fila[f], fila[l]) for f, l in COLS]
    impresos = [(f, l) for f, l in leidos if pd.notna(l)]
    if not impresos:
        return "sin_monto"
    if any(l != 0 and (pd.isna(f) or abs(f - l) > TOL) for f, l in impresos):
        return "cifra_propia"
    if all(l == 0 for _, l in impresos):
        return "guion"
    return "igual"                        # lo impreso ya era la cifra final (no cambia nada)


def medir(rg: pd.DataFrame) -> pd.DataFrame:
    """Renglones corregidos con su clase y la mayor diferencia entre lo impreso y lo que quedo."""
    c = rg[rg["metodo"].isin(RECIBE)].copy()
    if c.empty:
        return c.assign(clase=pd.Series(dtype=str), dif=pd.Series(dtype=float))
    c["clase"] = c.apply(clasificar, axis=1)
    difs = [(c[f] - c[l].fillna(0)).abs() for f, l in COLS]
    c["dif"] = pd.concat(difs, axis=1).max(axis=1)
    return c


def main():
    rg = pd.read_csv(P / "renglones_pdf.csv", dtype={"rut": str, "codigo": str}, low_memory=False)
    if "actual_leido" not in rg:
        sys.exit("renglones_pdf.csv no trae actual_leido: correr el 03b del 184 en adelante")
    c = medir(rg)
    fa = rg[["rut", "anio"]].drop_duplicates().shape[0]
    print(f"renglones del PDF: {len(rg)} en {fa} fondo-anio; corregidos por montos corridos: {len(c)} "
          f"en {c[['rut', 'anio']].drop_duplicates().shape[0]} fondo-anio\n")
    print("por clase x metodo:")
    print(pd.crosstab(c["clase"], c["metodo"], margins=True).to_string(), "\n")
    print("por estado x clase:")
    print(pd.crosstab(c["estado"], c["clase"], margins=True).to_string(), "\n")
    r = c[c["clase"].isin(RIESGO)]
    print(f"cota de errores del PDF que la correccion puede esconder (guion + cifra_propia): {len(r)} renglones "
          f"en {r[['rut', 'anio']].drop_duplicates().shape[0]} fondo-anio")
    if len(r):
        print("  por anio:", r.groupby("anio").size().to_dict())
        print("  diferencia impresa vs final, percentiles:",
              r["dif"].quantile([.25, .5, .75, .9]).round(0).to_dict())
    cols = ["rut", "anio", "estado", "pagina", "glosa", "codigo", "metodo", "clase",
            "actual_leido", "actual", "anterior_leido", "anterior", "dif", "ocr"]
    c[[k for k in cols if k in c]].sort_values(["clase", "dif"], ascending=[True, False]).to_csv(
        P / "medicion_corridos.csv", index=False, encoding="utf-8-sig")
    print(f"\n-> {P / 'medicion_corridos.csv'}")


if __name__ == "__main__":
    main()

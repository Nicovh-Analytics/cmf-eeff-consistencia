"""
Diagnostico: factibilidad de los chequeos sobre el contenido de las notas (antes del 03s)
=========================================================================================

Para cada nota que usarian los chequeos de contenido (cuotas x valor cuota, rentabilidad, informacion estadistica,
nota contra la cara, sumas internas) mide, sobre los fondo-anio con XML y PDF:

  hallada      hay una nota con ese titulo (03n)
  con_montos   su texto trae montos con separador de miles (1.234 / 1.234.567)
  con_total    alguna linea "Total ..." con monto
  suma         de las lineas "Total": cuantas cuadran con la suma de las lineas de arriba (alguna suma
               acumulada hacia arriba, de 2 o mas lineas, igual al total en la misma columna, +-1 por
               redondeo), cuantas no y cuantas no se pueden leer (sin lineas con montos arriba)
  marca        una marca de contenido propia de la nota (valor cuota, rentabilidad, "nivel 1", etc.)

Es un diagnostico de la lectura de texto plano: un "no cuadra" puede ser una tabla que el texto corrido
desarma (columnas corridas, subtotales anidados). Sirve para decidir que chequeo es factible y con que
cobertura, no como hallazgo.

Uso:     PYTHONPATH=. python herramientas/diag_notas_factibilidad.py > verificacion/ver_notas_factibilidad.txt
         PYTHONPATH=. python herramientas/diag_notas_factibilidad.py --ejemplos cuotas   (5 textos de esa nota)
Lee:     procesado/notas.csv, notas_texto.parquet, cruce_resumen.csv
"""
import re
import sys
import unicodedata

import pandas as pd

from config import CMF_HOME

P = CMF_HOME / "procesado"

# nota -> (patron del titulo normalizado, patron que excluye, marca de contenido)
NOTAS = {
    "cuotas":       (r"CUOTAS EN CIRCULACION", None, r"VALOR CUOTA"),
    "rentabilidad": (r"RENTABILIDAD", None, r"RENTABILIDAD (NOMINAL|REAL|ACUMULADA)|ULTIMO ANO|ULTIMOS? (DOS|TRES|2|3)"),
    "estadistica":  (r"INFORMACION ESTADISTICA", None, r"VALOR CUOTA"),
    "efectivo":     (r"EFECTIVO Y EFECTIVO EQUIVALENTE", None, r"BANCO|CAJA"),
    "activos_vr":   (r"ACTIVOS FINANCIEROS A VALOR RAZONABLE", r"GARANTIA", r"TOTAL"),
    "costo_amort":  (r"ACTIVOS FINANCIEROS A COSTO AMORTIZADO", r"GARANTIA", r"TOTAL"),
    "partes_rel":   (r"PARTES RELACIONADAS", None, r"REMUNERACION|COMISION"),
    "custodia":     (r"CUSTODIA", None, r"%|PORCENTAJE"),
    "valor_razonable_niif13": (r"VALOR RAZONABLE|JERARQUIA", r"ACTIVOS FINANCIEROS|PASIVOS FINANCIEROS",
                               r"NIVEL\s*(1|I)\b"),
    "otros_gastos": (r"OTROS GASTOS DE OPERACION", None, r"TOTAL"),
}
RE_MONTO = re.compile(r"\(?-?\d{1,3}(?:\.\d{3})+\)?")


def norm(t):
    t = unicodedata.normalize("NFKD", str(t).upper())
    return "".join(ch for ch in t if not unicodedata.combining(ch))


def montos(linea):
    """Montos de la linea, en orden, con signo por parentesis o guion."""
    out = []
    for m in RE_MONTO.findall(linea):
        neg = m.startswith("(") or m.startswith("-")
        v = int(re.sub(r"\D", "", m))
        out.append(-v if neg else v)
    return out


def sumas(texto):
    """(cuadran, no_cuadran, ilegibles) de las lineas 'Total' de la nota."""
    lineas = [l for l in texto.splitlines() if l.strip()]
    ok = no = ileg = 0
    for i, l in enumerate(lineas):
        if not re.match(r"\s*TOTAL", norm(l)):
            continue
        tot = montos(l)
        if not tot:
            continue
        arriba = []
        for k in range(i - 1, max(-1, i - 40), -1):
            if re.match(r"\s*TOTAL", norm(lineas[k])):
                break
            ms = montos(lineas[k])
            if ms:
                arriba.append(ms)
        if len(arriba) < 2:
            ileg += 1
            continue
        hallado = False
        for col in range(len(tot)):
            acum, n = 0, 0
            for ms in arriba:
                if len(ms) <= col:
                    continue
                acum += ms[col]
                n += 1
                if n >= 2 and abs(acum - tot[col]) <= 1:
                    hallado = True
                    break
            if hallado:
                break
        ok, no = (ok + 1, no) if hallado else (ok, no + 1)
    return ok, no, ileg


def main():
    ejemplos = sys.argv[sys.argv.index("--ejemplos") + 1] if "--ejemplos" in sys.argv else None
    res = pd.read_csv(P / "cruce_resumen.csv", dtype={"rut": str}, usecols=["rut", "anio", "pdf"])
    universo = res[res["pdf"].notna()][["rut", "anio"]].drop_duplicates()
    n_univ = len(universo)
    i = pd.read_csv(P / "notas.csv", dtype={"rut": str}, usecols=["rut", "anio", "n", "titulo"])
    t = pd.read_parquet(P / "notas_texto.parquet").merge(i, on=["rut", "anio", "n"])
    t["tn"] = t["titulo"].map(norm)
    con_notas = t[["rut", "anio"]].drop_duplicates().shape[0]
    print(f"fondo-anio con XML y PDF: {n_univ}; con notas partidas: {con_notas} ({con_notas / n_univ:.1%})\n")

    filas = []
    for nombre, (pat, excl, marca) in NOTAS.items():
        sel = t[t["tn"].str.contains(pat) & (~t["tn"].str.contains(excl) if excl else True)]
        sel = sel.drop_duplicates(["rut", "anio"])        # una nota por fondo-anio (la primera)
        if ejemplos == nombre:
            for x in sel.sample(min(5, len(sel)), random_state=1).itertuples():
                print(f"--- {x.rut} {x.anio} nota {x.n}: {x.titulo}\n{x.texto[:1500]}\n")
            return 0
        tx = sel["texto"].astype(str)
        con_m = tx.map(lambda s: bool(RE_MONTO.search(s)))
        con_t = tx.map(lambda s: any(re.match(r"\s*TOTAL", norm(l)) and montos(l) for l in s.splitlines()))
        mar = tx.map(lambda s: bool(re.search(marca, norm(s))))
        s3 = tx.map(sumas)
        ok, no, ileg = (sum(x[k] for x in s3) for k in range(3))
        fa_ok = sum(1 for x in s3 if x[0] and not x[1])
        fa_no = sum(1 for x in s3 if x[1])
        filas.append(dict(nota=nombre, hallada=len(sel), pct_universo=round(len(sel) / n_univ * 100, 1),
                          con_montos=int(con_m.sum()), con_total=int(con_t.sum()), con_marca=int(mar.sum()),
                          totales_cuadran=ok, totales_no=no, totales_ilegibles=ileg,
                          fa_todo_cuadra=fa_ok, fa_alguno_no=fa_no))
    d = pd.DataFrame(filas)
    pd.set_option("display.width", 220)
    print(d.to_string(index=False))
    print("\nlectura: hallada = la nota existe con ese titulo; con_marca = trae el dato que usaria el chequeo; "
          "totales_* = lineas 'Total' de la nota; fa_* = fondo-anio (todo cuadra / alguno no cuadra)")
    print("un 'no cuadra' es primero sospecha de lectura (texto corrido): mirar ejemplos con --ejemplos <nota>")
    return 0


if __name__ == "__main__":
    sys.exit(main())

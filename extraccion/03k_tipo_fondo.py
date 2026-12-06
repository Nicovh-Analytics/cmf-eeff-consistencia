"""
03k - Tipo de fondo (clasificacion CMF 1 a 8) por fondo-anio, desde la Nota 1 del PDF
=====================================================================================

Para medir el impacto de un error contra el umbral de su tipo de fondo (un error de 0,1% del activo neto
es grave en un money market y menor en uno de renta variable) hace falta el tipo de cada fondo-anio. La
CMF lo publica en el informe de valor cuota por fondo (columna "Tipo de fondo", un archivo por fondo con
captcha) y en la ficha; la Nota 1 de los EEFF ("Informacion general") lo dice con la misma glosa, y el
texto de las primeras paginas de cada PDF ya esta en el cache del 03. Se toma la glosa de la Nota 1, por
anio: el tipo puede cambiar.

  1  FM de inversion en instrumentos de deuda de corto plazo con duracion <= 90 dias   (money market)
  2  FM de inversion en instrumentos de deuda de corto plazo con duracion <= 365 dias
  3  FM de inversion en instrumentos de deuda de mediano y largo plazo
  4  FM mixto
  5  FM de inversion en instrumentos de capitalizacion
  6  FM de libre inversion
  7  FM estructurado
  8  FM dirigido a inversionistas calificados

Se buscan las glosas completas (no "mixto" o "estructurado" sueltos: aparecen en otros contextos) en el
texto desde el inicio de las notas. Entre varias, gana la que viene despues de una frase de clasificacion
("es un", "se clasifica", "tipo", "corresponde a"; 80 caracteres antes): la Nota 1 tambien cita la
normativa con otros tipos ("... excepto los fondos mutuos estructurados"); si ninguna la tiene, la primera
despues de "Nota 1" o "Informacion general". La columna contexto guarda los 80 caracteres previos.
Estructurado (7) e inversionistas calificados (8) solo cuentan con frase de clasificacion: el indice de
notas del modelo CMF trae en todos los fondos la nota "Garantia fondos mutuos estructurados", y "para
inversionistas calificados" nombra series (la primera corrida daba 578 fondo-anio estructurados). Sin glosa en ese anio, se completa con el tipo del mismo fondo en el anio vecino
(fuente "vecino"); sin ninguno, queda vacio.

Lee:      texto_pdf/{rut}/{anio}/*.json (03), encabezados.csv
Escribe:  tipo_fondo.csv (rut, anio, tipo, fuente, glosa)
"""
import json
import re
import sys
import unicodedata

import pandas as pd

from config import CMF_HOME

P = CMF_HOME / "procesado"
DIR_TEXTO = CMF_HOME / "texto_pdf"
NOMBRES = {1: "deuda corto plazo <= 90 dias", 2: "deuda corto plazo <= 365 dias", 3: "deuda mediano y largo plazo",
           4: "mixto", 5: "capitalizacion", 6: "libre inversion", 7: "estructurado", 8: "inversionistas calificados"}
# glosas normalizadas (minusculas, sin tildes, espacios simples); "fondo mutuo" o "fm" delante
_FM = r"(?:fondos? mutuos?|fm)\s+(?:de\s+)?"
PATRONES = {
    1: _FM + r"(?:inversion\s+en\s+)?instrumentos\s+de\s+deuda\s+de\s+corto\s+plazo\s+con\s+(?:una\s+)?duracion\s+"
             r"(?:menor\s+o\s+igual\s+a|<=|inferior\s+o\s+igual\s+a)\s*90",
    2: _FM + r"(?:inversion\s+en\s+)?instrumentos\s+de\s+deuda\s+de\s+corto\s+plazo\s+con\s+(?:una\s+)?duracion\s+"
             r"(?:menor\s+o\s+igual\s+a|<=|inferior\s+o\s+igual\s+a)\s*365",
    3: _FM + r"(?:inversion\s+en\s+)?instrumentos\s+de\s+deuda\s+de\s+mediano\s+y\s+largo\s+plazo",
    4: r"(?:fondos? mutuos?|fm)\s+mixtos?\b",
    5: _FM + r"(?:inversion\s+en\s+)?instrumentos\s+de\s+capitalizacion",
    6: _FM + r"libre\s+inversion",
    7: r"(?:fondos? mutuos?|fm)\s+estructurados?\b",
    8: r"(?:fondos? mutuos?|fm)\s+dirigidos?\s+a\s+inversionistas\s+calificados",
}
RE_TIPOS = {t: re.compile(p) for t, p in PATRONES.items()}
SOLO_CON_FRASE = {7, 8}
RE_NOTA1 = re.compile(r"nota\s*(?:n[°o]\s*)?1\b|informacion\s+general|constitucion\s+y\s+objeto|aspectos\s+generales")
RE_NOTAS = re.compile(r"notas\s+a\s+los\s+estados\s+financieros")
RE_CLASIFICA = re.compile(r"\b(?:es\s+un[oa]?|se\s+clasifica|clasificad[oa]|tipo|corresponde\s+a|calificad[oa]\s+como|"
                          r"categoria|definido\s+como)\b")


def normal(t: str) -> str:
    t = unicodedata.normalize("NFKD", t.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", t)


def tipo_de_texto(paginas):
    """(tipo, glosa, contexto) del texto del PDF. Despues de la Nota 1 (o del inicio de las notas; si no hay
    ninguna glosa ahi, en todo el texto): la primera glosa precedida por una frase de clasificacion; si
    ninguna la tiene, la primera."""
    t = normal(" ".join(paginas))
    ini = RE_NOTAS.search(t)
    desde = ini.start() if ini else 0
    n1 = RE_NOTA1.search(t, desde)
    desde = n1.start() if n1 else desde
    for inicio in (desde, 0):
        ms = sorted((m.start(), tipo, m.group(0)) for tipo, rx in RE_TIPOS.items() for m in rx.finditer(t, inicio))
        if ms:
            ctx = lambda i: t[max(0, i - 80):i]
            con = [x for x in ms if RE_CLASIFICA.search(ctx(x[0]))]
            sin = [x for x in ms if x[1] not in SOLO_CON_FRASE]
            if con or sin:
                i, tipo, glosa = (con or sin)[0]
                return tipo, glosa, ctx(i)
    return None, "", ""


def completar(d: pd.DataFrame) -> pd.DataFrame:
    """Sin glosa en un anio: el tipo del mismo fondo en el anio mas cercano que lo tenga."""
    d = d.sort_values(["rut", "anio"]).copy()
    sin = d["tipo"].isna()
    for rut, g in d[sin].groupby("rut"):
        con = d[(d["rut"] == rut) & d["tipo"].notna()]
        for i, r in g.iterrows():
            if len(con):
                j = (con["anio"] - r["anio"]).abs().idxmin()
                d.loc[i, ["tipo", "fuente"]] = [con.loc[j, "tipo"], "vecino"]
    return d


def main():
    enc = pd.read_csv(P / "encabezados.csv", dtype={"rut": str})
    enc = enc[enc["es_ultimo_envio"]].drop_duplicates(["rut", "anio"])
    filas = []
    for r in enc.itertuples():
        jsons = sorted((DIR_TEXTO / r.rut / str(r.anio)).glob("*.json"))
        tipo, glosa, ctx = None, "", ""
        for j in reversed(jsons):                        # el ultimo envio primero
            try:
                paginas = json.loads(j.read_text(encoding="utf-8")).get("paginas") or []
            except (OSError, ValueError):
                continue
            tipo, glosa, ctx = tipo_de_texto(paginas)
            if tipo:
                break
        filas.append(dict(rut=r.rut, anio=r.anio, tipo=tipo, fuente="nota" if tipo else "", glosa=glosa[:120],
                          contexto=ctx))
    d = completar(pd.DataFrame(filas))
    d["tipo"] = d["tipo"].astype("Int64")
    d.to_csv(P / "tipo_fondo.csv", index=False, encoding="utf-8-sig")

    pd.set_option("display.width", 200)
    print(f"fondo-anio: {len(d)}; con tipo de la nota: {(d['fuente'] == 'nota').sum()}; del anio vecino: "
          f"{(d['fuente'] == 'vecino').sum()}; sin tipo: {d['tipo'].isna().sum()}")
    print("\npor tipo (fondo-anio):")
    print(d["tipo"].map(NOMBRES).value_counts(dropna=False).to_string())
    cambios = d.dropna(subset=["tipo"]).groupby("rut")["tipo"].nunique()
    print(f"\nfondos con mas de un tipo en el tiempo: {(cambios > 1).sum()} de {len(cambios)}")
    if (cambios > 1).any():
        x = d[d["rut"].isin(cambios[cambios > 1].index)].pivot_table(index="rut", columns="anio", values="tipo",
                                                                    aggfunc="first")
        print(x.head(15).to_string())
    for rut, anio in zip(sys.argv[1::2], map(int, sys.argv[2::2])):
        x = d[(d["rut"] == rut) & (d["anio"] == anio)]
        print(f"  {rut} {anio}: " + (x[["tipo", "fuente", "contexto", "glosa"]].to_string(index=False, header=False)
                                     if len(x) else "sin fila"))
    print(f"\nsalida: {P / 'tipo_fondo.csv'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

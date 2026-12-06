"""
03n - Notas a los estados financieros: texto completo y una fila por nota
=========================================================================

El cache de texto del 03 guarda las primeras 25 paginas de cada PDF (los estados y el comienzo de las
notas). Las notas dicen lo que los estados no: que contiene cada cuenta (la nota de activos financieros a
valor razonable lista los instrumentos), si se reclasifico el comparativo y por que (NIC 1.41), los
criterios contables. Esta etapa extrae el texto de las paginas que faltan y parte las notas por su
encabezado, para que otras etapas las usen como testigo:

  - 03j: la nota de la cuenta como cuarto testigo de un cruce (la cifra esta en la nota de a o de b)
  - reclasificaciones y reexpresiones del comparativo: si la nota las revela
  - cambio de criterio contable en un patron por AGF y anio (03j)

Encabezado de nota: "NOTA 7 - ACTIVOS FINANCIEROS..." o "7. Activos financieros..." al comienzo de una
linea, con numeros que avanzan (n = anterior + 1 o + 2: una nota "no aplica" que no se imprime). Se toma
desde "Notas a los estados financieros" (despues del indice, si lo hay: la primera aparicion seguida de la
Nota 1 con texto).

Uso:
    python extraccion/03n_notas.py                  extrae lo que falta y parte las notas
    python extraccion/03n_notas.py RUT ANIO ...     ademas, el indice de notas de esos fondo-anio
    python extraccion/03n_notas.py --comparar       solo diagnostico: fondo-anio que se parten distinto con y
                                                    sin la regla de oracion (no escribe nada)

Lee:      data/archivos/{rut}/{anio}/FMNO*.pdf, texto_pdf/ (03, primeras 25 paginas), encabezados.csv
Escribe:  texto_notas/{rut}/{anio}/{pdf}.json (paginas 26 en adelante), notas.csv (rut, anio, n, titulo,
          pagina, caracteres) y notas_texto.parquet (rut, anio, n, texto)
"""
import json
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import pandas as pd

from config import CMF_HOME

P = CMF_HOME / "procesado"
DIR_ARCHIVOS = CMF_HOME / "archivos"
DIR_TEXTO = CMF_HOME / "texto_pdf"
DIR_NOTAS = CMF_HOME / "texto_notas"
DIR_OCR = CMF_HOME / "texto_notas_ocr"      # 03n_ocr: PDF escaneados sin capa de texto
MIN_CARACTERES = 500
DESDE = 25                      # el 03 cachea las paginas 0..24
MAX_PAGINAS = 120
RE_TS = re.compile(r"_(\d{8}_\d{6})_")
RE_INICIO = re.compile(r"notas\s+a\s+los\s+estados\s+financieros", re.I)
RE_NOTA = re.compile(r"^[ \t]*(?:nota\s*(?:n[°º.o]\s*)?)?\(?(\d{1,2})\s*(?:[-.:)–—]\s*|\s+)([A-ZÁÉÍÓÚÑa-záéíóúñ(][^\n]{2,110})$",
                     re.M | re.I)
RE_CON_NOTA = re.compile(r"^\s*nota", re.I)
# "NOTA 1" sola en su linea y el titulo en la siguiente
RE_NOTA_SOLA = re.compile(r"^[ \t]*nota\s*(?:n[°º.o]\s*)?(\d{1,2})[ \t]*[-.:)–—]?[ \t]*\n[ \t]*"
                          r"([A-ZÁÉÍÓÚÑ(][^\n]{2,110})$", re.M | re.I)


def pdf_de(rut, anio, archivo_xml):
    """El PDF del mismo envio que el XML (comparten el timestamp del nombre); si no, el ultimo."""
    c = sorted((DIR_ARCHIVOS / str(rut) / str(anio)).glob("FMNO*.pdf"))
    if not c:
        return None
    m = RE_TS.search(str(archivo_xml))
    exacto = [p for p in c if m and m.group(1) in p.name]
    return (exacto or c)[-1]


def destino(pdf: Path) -> Path:
    return DIR_NOTAS / pdf.relative_to(DIR_ARCHIVOS).with_suffix(".json")


def extraer(pdf_str: str) -> str:
    """Proceso hijo: texto de las paginas DESDE..MAX_PAGINAS. pypdfium2 (varias veces mas rapido que
    pdfplumber; para las notas basta el texto por lineas, sin coordenadas); si falla, pdfplumber."""
    pdf = Path(pdf_str)
    out = {"pdf": pdf.name, "desde": DESDE, "paginas": [], "error": None}
    try:
        import pypdfium2 as pdfium
        d = pdfium.PdfDocument(str(pdf))
        try:
            for i in range(DESDE, min(len(d), MAX_PAGINAS)):
                tp = d[i].get_textpage()
                out["paginas"].append(tp.get_text_range().replace("\r\n", "\n").replace("\r", "\n"))
        finally:
            d.close()
    except Exception:  # noqa: BLE001
        try:
            import pdfplumber
            with pdfplumber.open(pdf) as d:
                out["paginas"] = [(p.extract_text() or "") for p in d.pages[DESDE:MAX_PAGINAS]]
        except Exception as e:  # noqa: BLE001
            out["error"] = f"{type(e).__name__}: {e}"[:300]
    dst = destino(pdf)
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_suffix(".json.part")
    tmp.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    tmp.replace(dst)
    return "error" if out["error"] else "ok"


# el OCR lee el punto del encabezado como coma: "9, ACTIVOS FINANCIEROS A COSTO AMORTIZADO"
RE_COMA_OCR = re.compile(r"^([ \t]*\d{1,2}),[ \t]+(?=[A-ZÁÉÍÓÚÑ]{3})", re.M)


def de_ocr(pdf: Path):
    """Paginas leidas por el 03n_ocr, o None si el PDF no tiene cache OCR."""
    o = DIR_OCR / pdf.relative_to(DIR_ARCHIVOS).with_suffix(".json")
    if not o.exists():
        return None
    return [RE_COMA_OCR.sub(r"\1. ", t) for t in json.loads(o.read_text(encoding="utf-8")).get("paginas", [])] or None


def leer(pdf: Path, ocr=True):
    """(paginas, es_ocr). Todas las paginas en texto: las 25 del cache del 03 y las del cache de notas. Si
    casi no hay texto (PDF escaneado) y el 03n_ocr lo leyo, las paginas del OCR."""
    ini = DIR_TEXTO / pdf.relative_to(DIR_ARCHIVOS).with_suffix(".json")
    a = json.loads(ini.read_text(encoding="utf-8")).get("paginas", []) if ini.exists() else []
    b = json.loads(destino(pdf).read_text(encoding="utf-8")).get("paginas", []) if destino(pdf).exists() else []
    texto = list(a) + list(b)
    if ocr and sum(len(t.strip()) for t in texto) < MIN_CARACTERES:
        o = de_ocr(pdf)
        if o:
            return o, True
    return texto, False


def paginas(pdf: Path, ocr=True):
    return leer(pdf, ocr)[0]


def mayusculas(t):
    letras = [c for c in t if c.isalpha()]
    return sum(c.isupper() for c in letras) / len(letras) if letras else 0


def cabezas(texto, ini, oracion=True, traza=None):
    """Encabezados de nota desde ini, con numeros que avanzan (+1 o +2). traza: lista donde anotar cada
    candidato (n, linea, motivo) con el motivo por el que entra ("ok") o se descarta (diagnostico)."""
    heads, ultimo = [], 0
    ms = sorted(list(RE_NOTA.finditer(texto, ini)) + list(RE_NOTA_SOLA.finditer(texto, ini)), key=lambda m: m.start())
    vistos = set()
    # encabezado o pie de pagina ("12 FONDO MUTUO X", "13 FONDO MUTUO X"): el mismo texto tras 3 o mas numeros
    # distintos (el de la pagina). Un titulo de nota repetido (indice, "continuacion") lleva el mismo numero
    clave = lambda t: re.sub(r"\W+", " ", t.upper()).strip()[:40]
    if ms:
        numeros = pd.DataFrame({"k": [clave(m.group(2)) for m in ms], "n": [m.group(1) for m in ms]})
        distintos = numeros.groupby("k")["n"].nunique()
        repetidos = set(distintos[distintos >= 3].index)
    else:
        repetidos = set()

    def anota(n, m, motivo):
        if traza is not None:
            traza.append((n, " ".join(texto[m.start():m.end()].split())[:110], motivo))

    for m in ms:
        if m.start(2) in vistos:            # el mismo titulo por las dos expresiones
            continue
        vistos.add(m.start(2))
        n = int(m.group(1))
        titulo = m.group(2).strip()
        con_nota = bool(RE_CON_NOTA.match(m.group(0)))
        sep = texto[m.end(1):m.start(2)]
        # "26 NOTA 21 INFORMACION ESTADISTICA (CONTINUACION)" o "45 (7) Activos financieros...": el primer numero
        # es el de la pagina
        interior = re.match(r"nota\s*(?:n[°º.o]\s*)?(\d{1,2})\b\s*[-.:)–—]?\s*(.*)", titulo, re.I)
        parentesis = re.match(r"\((\d{1,2})\)\s*(\S.*)", titulo)
        # el mismo texto tras numeros de pagina distintos es encabezado de pagina, salvo que traiga dentro su
        # numero de nota: "35 (8) Activos financieros..." y "36 (8) ..., continuacion" son la nota 8 y su
        # continuacion (revision 2026-12-03: la nota se perdia y la cadena se cortaba en la 7)
        if clave(titulo) in repetidos and not (interior or parentesis):
            anota(n, m, "encabezado de pagina")
            continue
        if interior:
            n, titulo, con_nota = int(interior.group(1)), interior.group(2).strip(), True
        elif parentesis:
            n, titulo, sep = int(parentesis.group(1)), parentesis.group(2).strip(), ")"
        if re.search(r"continuaci", titulo, re.I):
            anota(n, m, "continuacion")
            continue
        if re.search(r"\.{4,}|\s\d{1,3}\s*$", titulo):       # linea de indice ("..... 12")
            anota(n, m, "indice")
            continue
        # sin Nota 1 reconocible (titulo en imagen o pegado a otro texto) la cadena puede partir en "Nota 2"
        if not (n == ultimo + 1 or (ultimo and n == ultimo + 2) or (not ultimo and n == 2 and con_nota)):
            anota(n, m, f"secuencia (ultimo {ultimo})")
            continue
        # sin "Nota" delante y sin puntuacion tras el numero ("6 No se contemplan limites..."), el titulo va en
        # mayusculas; con puntuacion ("5. Activos financieros...") basta que empiece con mayuscula
        if not con_nota and not re.search(r"[-.:)–—]", sep) and mayusculas(titulo) < 0.6:
            anota(n, m, "sin puntuacion y en minusculas")
            continue
        if not con_nota and not re.match(r"[A-ZÁÉÍÓÚÑ(]", titulo):
            anota(n, m, "empieza en minuscula")
            continue
        # "(9) Activos financieros ... entregados en garantia" (83 caracteres, sin coma) es un titulo: con el numero
        # entre parentesis al comienzo de la linea solo la coma la vuelve oracion
        en_parentesis = bool(parentesis) or (sep.strip().startswith(")") and re.match(r"\s*\(", m.group(0)))
        larga = len(titulo) > 70 and not en_parentesis
        if oracion and not con_nota and mayusculas(titulo) < 0.6 and ("," in titulo or larga):
            anota(n, m, "oracion")
            continue                                             # una oracion, no un titulo
        anota(n, m, "ok")
        heads.append((n, titulo, m.start(), m.end()))
        ultimo = n
    return heads


def partir(pags, oracion=True, traza=None, diag=None):
    """[(n, titulo, pagina, texto)] desde el inicio de las notas. Se prueba desde cada aparicion de "Notas a
    los estados financieros" y, si los encabezados encontrados son un indice (notas casi vacias, como en un
    indice sin puntos ni paginas), desde el final de ese indice."""
    corte = [0]
    for i, t in enumerate(pags):
        corte.append(corte[-1] + len(t) + 1)
    texto = "\n".join(pags)
    pag_de = lambda pos: next(i for i in range(len(pags)) if corte[i + 1] > pos)
    # desde cada aparicion de "Notas a los estados financieros" y, si no basta, desde el comienzo de su pagina
    # (la Nota 1 puede quedar antes del rotulo en el orden del texto: rotulo como encabezado de pagina) y desde
    # el comienzo del documento
    inicios = [m.start() for m in RE_INICIO.finditer(texto)]
    pendientes = inicios + sorted({corte[pag_de(i)] for i in inicios}) + [0]
    if diag is not None and not RE_INICIO.search(texto):
        diag["sin_inicio"] = True
    probados = set()
    while pendientes:
        ini = pendientes.pop(0)
        if ini in probados:
            continue
        probados.add(ini)
        if traza is not None:
            traza.append((None, f"-- desde la posicion {ini} (pagina {pag_de(ini) + 1 if texto else 0})", ""))
        heads = cabezas(texto, ini, oracion, traza)
        if len(heads) < 3 or heads[0][0] not in (1, 2):
            if diag is not None:
                diag.setdefault("motivo", "menos de 3 encabezados" if len(heads) < 3 else "no parte en la nota 1")
            continue
        largos = [(heads[j + 1][2] if j + 1 < len(heads) else len(texto)) - e for j, (_, _, _, e) in enumerate(heads)]
        if sum(x < 15 for x in largos[:-1]) > len(largos[:-1]) / 2:     # indice: notas sin texto
            pendientes.insert(0, heads[-1][3])
            if diag is not None:
                diag["motivo"] = "solo indice"
            continue
        return [(n, titulo[:110], pag_de(s) + 1, texto[e:(heads[j + 1][2] if j + 1 < len(heads) else len(texto))])
                for j, (n, titulo, s, e) in enumerate(heads)]
    return []


def comparar(pdfs):
    """Diagnostico de la regla de oracion: cuantos fondo-anio cambian y, de los que se pierden, que encabezados
    tenian sin la regla y que lineas descarta."""
    perdidos, ganados, distintos = [], 0, 0
    for (rut, anio), pdf in pdfs.items():
        if pdf is None:
            continue
        pags = paginas(pdf)
        traza = []
        con, sin = partir(pags, True, traza), partir(pags, False)
        rech = [(n, linea) for n, linea, mot in traza if mot == "oracion"]
        if bool(con) != bool(sin):
            if sin:
                perdidos.append((rut, anio, sin, rech))
            else:
                ganados += 1
        elif [x[0] for x in con] != [x[0] for x in sin]:
            distintos += 1
    print(f"\nregla de oracion: se pierden {len(perdidos)} fondo-anio, se ganan {ganados}, "
          f"cambian las notas en {distintos}")
    for rut, anio, sin, rech in perdidos[:12]:
        print(f"\n  {rut} {anio}: sin la regla {len(sin)} notas; primeras: "
              + " | ".join(f"{n}. {t[:40]}" for n, t, _, _ in sin[:6]))
        for n, linea in rech[:6]:
            print(f"      descarta n={n}: {linea}")
    return 0


def candidatos(pdf, rut, anio):
    """Diagnostico de un fondo-anio: cada linea que parece encabezado de nota y por que entra o no."""
    if pdf is None:
        print(f"{rut} {anio}: sin PDF")
        return 1
    traza, diag = [], {}
    notas = partir(paginas(pdf), True, traza, diag)
    print(f"{rut} {anio}: {len(notas)} notas partidas; {diag or ''}")
    for n, linea, motivo in traza[:120]:
        print(f"  {'' if n is None else n:>3} {motivo:<32} {linea}")
    return 0


def main():
    enc = pd.read_csv(P / "encabezados.csv", dtype={"rut": str, "rut_agf": str})
    enc = enc[enc["es_ultimo_envio"]].drop_duplicates(["rut", "anio"])
    pdfs = {(r.rut, r.anio): pdf_de(r.rut, r.anio, r.archivo) for r in enc.itertuples()}
    if "--comparar" in sys.argv:
        return comparar(pdfs)
    if "--candidatos" in sys.argv:
        i = sys.argv.index("--candidatos")
        rut, anio = sys.argv[i + 1], int(sys.argv[i + 2])
        return candidatos(pdfs.get((rut, anio)), rut, anio)
    falta = [str(p) for p in pdfs.values() if p is not None and not destino(p).exists()]
    print(f"PDF: {sum(p is not None for p in pdfs.values())}; por extraer: {len(falta)}")
    if falta:
        n_ok = 0
        with ProcessPoolExecutor(max_workers=max(1, (os.cpu_count() or 2) - 1)) as ex:
            for i, f in enumerate(as_completed([ex.submit(extraer, p) for p in falta]), 1):
                n_ok += f.result() == "ok"
                if i % 200 == 0 or i == len(falta):
                    print(f"  {i}/{len(falta)} ({n_ok} ok)", flush=True)

    filas, textos, motivos, sin_partir = [], [], {}, []
    for (rut, anio), pdf in pdfs.items():
        if pdf is None:
            continue
        diag = {}
        pags, ocr = leer(pdf)
        partes = partir(pags, diag=diag)
        if not partes:
            k = ("sin 'Notas a los estados financieros', " if diag.get("sin_inicio") else "") + diag.get("motivo", "?")
            motivos[k] = motivos.get(k, 0) + 1
            sin_partir.append((rut, anio))
        for n, titulo, pag, txt in partes:
            filas.append(dict(rut=rut, anio=anio, n=n, titulo=titulo, pagina=pag, caracteres=len(txt), ocr=ocr))
            textos.append(dict(rut=rut, anio=anio, n=n, texto=txt))
    d = pd.DataFrame(filas)
    d.to_csv(P / "notas.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(textos).to_parquet(P / "notas_texto.parquet", index=False)

    pd.set_option("display.width", 200)
    fa = d[["rut", "anio"]].drop_duplicates()
    print(f"\nfondo-anio con notas partidas: {len(fa)} de {len(pdfs)}; notas por fondo-anio: "
          f"mediana {d.groupby(['rut', 'anio']).size().median():.0f}")
    print("sin partir, por motivo:", dict(sorted(motivos.items(), key=lambda x: -x[1])))
    if "ocr" in d and d["ocr"].any():
        print(f"  de ellos por OCR (03n_ocr): {len(d[d['ocr']][['rut', 'anio']].drop_duplicates())} fondo-anio")
    if sin_partir and "rut_agf" in enc:
        from config import nombres_agf
        nom = nombres_agf()
        agf = enc.set_index(["rut", "anio"])["rut_agf"].astype(str).str.replace(r"\.0$", "", regex=True)
        de_agf = pd.Series([agf.get(k) for k in sin_partir])
        por = de_agf.value_counts().head(8)
        tot = agf.value_counts()
        print("sin partir, por AGF (fondo-anio sin partir / con PDF; ejemplos para --candidatos):")
        for r, n in por.items():
            ej = [f"{a} {b}" for (a, b), x in zip(sin_partir, de_agf) if x == r][:2]
            print(f"  {str(nom.get(r, r))[:40]:<40} {n:>4} / {tot.get(r, 0):<5} {', '.join(ej)}")
    print("\nnotas mas frecuentes (titulo normalizado, fondo-anio):")
    t = d["titulo"].str.upper().str.replace(r"[^A-ZÁÉÍÓÚÑ ]", "", regex=True).str.strip().str[:60]
    print(t.value_counts().head(25).to_string())
    for rut, anio in zip(sys.argv[1::2], map(int, sys.argv[2::2])):
        x = d[(d["rut"] == rut) & (d["anio"] == anio)]
        print(f"\n  {rut} {anio}:" + (" sin notas" if x.empty else ""))
        if len(x):
            print(x[["n", "titulo", "pagina", "caracteres"]].to_string(index=False))
    print(f"\nsalida: {P / 'notas.csv'}, notas_texto.parquet")
    return 0


if __name__ == "__main__":
    sys.exit(main())

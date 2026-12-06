"""
03s - Notas de cuotas en circulacion e informacion estadistica contra los estados
================================================================================

Primer chequeo cuantitativo del contenido de dos notas que la CMF pide a todos los fondos mutuos
(revision 2026-12-04: la nota existe en el 96% de los fondo-anio; la suma interna generica de tablas en texto
corrido no es confiable, por eso cada nota tiene su lector):

Cuotas en circulacion (NIC 32 / modelo CMF). Cuotas x valor cuota de cada serie (el producto no depende del
orden de las columnas: sirve con o sin columna de monto):
  - series: cada serie del XML (cierre del ECP por serie, mayor que 0) busca en los renglones del anio t un
    producto cuotas x valor cuota igual (0,1% o 2 unidades: valor cuota publicado vs contable). ok si todas calzan; no_cuadra si alguna calza y otra no (la
    tabla se leyo y una serie no corresponde); sin_lectura si ninguna (formato que no leemos: prosa, tabla
    traspuesta, cuadro de movimiento con las series en columnas). Revision 2026-12-04: sumar todos los
    renglones contra el activo neto daba 1.357 no_cuadra, casi todos cuadros de movimiento leidos como series.
  - aritmetica: renglon con valor cuota, cuotas y un monto impreso a menos de 10% del producto que no lo
    iguala: ok hasta 3 unidades (redondeo); desvio hasta 0,1% (valor cuota publicado vs contable, no cuenta);
    no_cuadra sobre 0,1% o con un error de digitacion (digitos traspuestos, un digito) de cualquier tamano. Un monto mas lejos no es el de la serie (monto minimo
    de suscripcion, valor inicial de la cuota) y no se mira.

Informacion estadistica (Circular 1997): la fila de diciembre (valor cuota, total de activos del fondo,
remuneracion, participes) por serie. El total de activos de diciembre = total activo del ESF del XML. Si
ninguna fila lo iguala, la suma de los valores distintos de diciembre (hay administradoras que ponen el
patrimonio de la serie en esa columna) contra el total activo y contra el activo neto: ok_suma.

Escala: valor cuota en pesos (o dolares) y montos en miles; se acepta la potencia de 10 (0 o 3) que deja la
razon mas cerca de 1.

Clases (por fondo-anio y chequeo): ok (<= TOL_OK), desvio (<= TOL_DESVIO), no_cuadra (<= TOL_LEJOS: una razon
de 0,01 o 0,08 es otra cifra leida, no un error), sin_lectura; en cuotas_series tambien parcial. Es un
diagnostico: no entra al 04c hasta revisar una muestra (los "no_cuadra" son primero sospecha de lectura).

Lee:     notas.csv, notas_texto.parquet (03n), hechos del XML
Escribe: cuotas_estadistica.csv (rut, anio, chequeo, clase, nota, valor_nota, valor_xml, rel, detalle)
         cuotas_series: valor_nota = series que calzan, valor_xml = series del XML
"""
import re
import sys
import unicodedata

import pandas as pd

from config import CMF_HOME
from motor import hechos

P = CMF_HOME / "procesado"
AN, TA = "ActivoNetoAtribuibleALosParticipes", "TotalActivo"
AN_SERIE = "ActivoNetoAtribuibleAParticipesAl31DeDiciembreValorCuotaPorSerie"
TOL_OK, TOL_DESVIO, TOL_LEJOS, TOL_SERIE = 0.0005, 0.01, 0.10, 0.001
RE_DEC4 = re.compile(r"(?<![\d.,])\d{1,3}(?:\.\d{3})*,\d{4}(?![\d])")
RE_ENTERO = re.compile(r"(?<![\d.,])\(?\d{1,3}(?:\.\d{3})+\)?(?![\d,])|(?<![\d.,])\d{1,3}(?![\d.,])")
RE_DIC = re.compile(r"(?i)\b(diciembre|dic)(?:[-./ ]?\d{2,4})?\b")


def norm(t):
    t = unicodedata.normalize("NFKD", str(t).upper())
    return "".join(ch for ch in t if not unicodedata.combining(ch))


def dec4(s):
    return float(s.replace(".", "").replace(",", "."))


def entero(s):
    neg = s.startswith("(")
    v = int(re.sub(r"\D", "", s))
    return -v if neg else v


RE_MOVIMIENTO = re.compile(r"SALDO|SUSCRIT|APORT|RESCAT|INICI|FINAL|TOTAL|DISTRIBU|COLOCAD|EMITID|CANJE")
RE_NUM = re.compile(r"\(?-?\d{1,3}(?:\.\d{3})*(?:,\d+)?\)?|[-–—]")


def mitad_del_anio(l, izquierda):
    """Renglon con los dos anios lado a lado: la mitad del anio t. Parte donde se repite la etiqueta ("F4 14.472.411,0809
    1.693,2471 F4 4.640.097,9780 -"); si la etiqueta no se repite ("A 807.382 1.181,9991 1.034.361 956,6275"), parte
    los numeros por la mitad (revision 2026-12-06)."""
    w = l.split()
    if len(w) < 3:
        return l
    for k in range(1, len(w)):
        if w[k] == w[0] and not RE_DEC4.fullmatch(w[0]):
            return " ".join(w[:k]) if izquierda else " ".join(w[k:])
    ini = next((k for k, x in enumerate(w) if RE_NUM.fullmatch(x)), None)
    if ini is None:
        return l
    nums = w[ini:]
    if len(nums) >= 4 and len(nums) % 2 == 0 and all(RE_NUM.fullmatch(x) for x in nums):
        h = len(nums) // 2
        return " ".join(w[:ini] + (nums[:h] if izquierda else nums[h:]))
    return l


def anio_de_encabezado(l, anio):
    """El anio de una linea que encabeza una tabla ("Al 31 de diciembre de 2023:", "2024", "Ejercicio 2014"): anio,
    anio - 1 o None (la frase que nombra los dos, o una linea con montos)."""
    if RE_DEC4.search(l) or len(l.strip()) > 70:
        return None
    a, b = str(anio) in l, str(anio - 1) in l
    return anio if a and not b else anio - 1 if b and not a else None


def renglones_cuotas(texto, anio):
    """[(producto valor cuota x cuotas, monto impreso o None, etiqueta de la serie)] de los renglones del anio t.

    - seccion: las lineas que encabezan una tabla con un solo anio ("Al 31 de diciembre de 2024:") marcan de que anio
      son los renglones que siguen; se toman los del anio t (revision 2026-12-06: una nota con la tabla de 2024 antes
      que la de 2025 se leia como 2025).
    - lado a lado: con un encabezado de casi solo los dos anios, la mitad del anio t de cada renglon.
    - renglon de serie: dos numeros de 4 decimales (valor cuota y cuotas), o uno de 4 decimales y las cuotas enteras
      ("807.382 1.181,9991"). Se saltan los renglones de movimiento (saldo, suscritas, rescatadas, total...): el
      cuadro de movimiento con las series en columnas no es una serie por renglon."""
    out, izquierda, lado_a_lado, seccion = [], True, False, None
    for l in texto.splitlines():
        a, b = l.find(str(anio)), l.find(str(anio - 1))
        resto = re.sub(rf"{anio}|{anio - 1}", "", l).strip()
        if a >= 0 and b >= 0 and not RE_DEC4.search(l) and len(resto) <= 25:
            lado_a_lado, izquierda = True, a < b
            continue
        enc = anio_de_encabezado(l, anio)
        if enc is not None and not lado_a_lado:
            seccion = enc
            continue
        if seccion == anio - 1:
            continue
        seg = mitad_del_anio(l, izquierda) if lado_a_lado else l
        et = etiqueta(seg)
        if RE_MOVIMIENTO.search(et):
            continue
        ds = RE_DEC4.findall(seg)
        resto = RE_DEC4.sub(" ", seg)
        ints = [entero(x) for x in RE_ENTERO.findall(resto) if "." in x and not x.startswith("(")]
        if len(ds) == 2:
            out.append((dec4(ds[0]) * dec4(ds[1]), ints[-1] if ints else None, et))
        elif len(ds) == 1 and ints and et:
            out.append((dec4(ds[0]) * ints[0], ints[1] if len(ints) > 1 else None, et))
    return out


def digitacion(a, b):
    """Error de digitacion entre dos enteros: "digitos traspuestos" (los mismos digitos en otro orden: 30.668 vs
    30.686) o "un digito" (mismo largo, una posicion distinta: 97.971.087 vs 96.971.087); "" si no. Vale por sobre la
    tolerancia del valor cuota publicado vs contable (revision 2026-12-06: 30.668 vs 30.686 es 0,06%)."""
    x, y = str(abs(int(a))), str(abs(int(b)))
    if x == y or len(x) != len(y):
        return ""
    if sorted(x) == sorted(y):
        return "digitos traspuestos"
    return "un digito" if sum(c1 != c2 for c1, c2 in zip(x, y)) == 1 else ""


def etiqueta(seg):
    """La serie del renglon: las palabras antes del primer monto o guion ("Serie Clasica 1.451,4023 ..." -> CLASICA;
    "F4 14.472.411,0809 ..." -> F4: un digito dentro de la etiqueta no la corta)."""
    w = []
    for x in seg.split():
        if re.fullmatch(r"\(?-?[\d.,]*\d[\d.,]*\)?|[-–—]", x) and (re.search(r"[.,]", x) or not w or x in "-–—"):
            break
        w.append(x)
    return norm_serie(" ".join(w))


def norm_serie(s):
    """Nombre de serie comparable entre la nota y el XML: sin "serie", espacios ni guiones, en mayusculas (como el
    03i con la cartola)."""
    s = re.sub(r"(?i)\bserie\b", "", norm(s))
    return re.sub(r"[\s\-_.:$]", "", s)


def escala_rel(valor, xml):
    """(rel, k): valor / (xml x 10^k) con k en (0, 3) lo mas cerca de 1."""
    if not xml or pd.isna(xml) or not valor:
        return None, None
    cands = [(valor / (xml * 10 ** k), k) for k in (0, 3)]
    return min(cands, key=lambda c: abs(c[0] - 1))


def clase(rel):
    """ok <= 0,05%; desvio <= 1%; no_cuadra <= 10%; mas lejos es otra cifra leida (sin_lectura)."""
    if rel is None:
        return "sin_lectura"
    d = abs(rel - 1)
    return ("ok" if d <= TOL_OK else "desvio" if d <= TOL_DESVIO else "no_cuadra" if d <= TOL_LEJOS
            else "sin_lectura")


def cerca(a, b, tol=TOL_OK):
    return b and abs(a / b - 1) <= tol


def calza_serie(q, v):
    """Cuotas x valor cuota de la nota contra el saldo de la serie: 0,1% o 2 unidades. El valor cuota impreso es el
    publicado (4 decimales, el de la CMF) y el saldo del ECP sale del contable con mas decimales (revision
    2026-12-04: una serie de 115 no calzaba con 0,05%)."""
    return v and (abs(q / v - 1) <= TOL_SERIE or abs(q - v) <= 2)


def chequear_cuotas(texto, anio, series_xml):
    """(fila del chequeo por series, fila del chequeo aritmetico). series_xml: [(serie, activo neto > 0)] (o solo
    los montos).

    Series: no_cuadra solo con un par concreto, un renglon de la nota cuyo producto no calza con ninguna serie
    del XML y una serie del XML que no calza con ningun renglon (revision 2026-12-04: "1 de 7 series, 1
    renglon" era la tabla leida a medias, no un error); serie sin renglon -> parcial. El detalle lleva la
    etiqueta del renglon y el nombre de la serie del XML; misma_serie si coinciden (la diferencia es de la serie,
    no de la lectura)."""
    series_xml = [x if isinstance(x, tuple) else ("", x) for x in series_xml]
    rs = renglones_cuotas(texto, anio)
    escala = lambda p: [p / 10 ** k for k in (3, 0)]
    serie_ok = [any(calza_serie(q, v) for p, _, _ in rs for q in escala(p)) for _, v in series_xml]
    fila_ok = [any(calza_serie(q, v) for _, v in series_xml for q in escala(p)) for p, _, _ in rs]
    n, calzan = len(series_xml), sum(serie_ok)
    sobran = [(e, p) for (p, _, e), ok in zip(rs, fila_ok) if not ok]
    faltan = [(s_, v) for (s_, v), ok in zip(series_xml, serie_ok) if not ok]
    if not rs or not n or not calzan:
        c = "sin_lectura"
    elif not faltan:
        c = "ok"
    elif sobran and calzan * 2 >= n:
        c = "no_cuadra"
    else:
        c = "parcial"                        # tabla leida a medias (revision 2026-12-06: con 1 de 8 era lectura)
    det = f"{calzan} de {n} series del XML en la nota; {len(rs)} renglones"
    # misma serie solo es evidencia cuando la tabla se leyo casi entera (con 1 de 7 series puede ser otra tabla)
    misma = sorted({e for e, _ in sobran} & {norm_serie(s_) for s_, _ in faltan} - {""}) if calzan * 2 >= n else []
    if c == "no_cuadra":
        k = 3 if any(calza_serie(p / 1000, v) for p, _, _ in rs for _, v in series_xml) else 0
        det += (f"; nota sin serie: {', '.join(f'{e or chr(63)} ({p / 10 ** k:,.0f})' for e, p in sobran[:3])}"
                f"; XML sin renglon: {', '.join(f'{s_ or chr(63)} ({v:,.0f})' for s_, v in faltan[:3])}")
        if misma:
            det += f"; misma serie: {', '.join(misma)}"
    fila_se = dict(chequeo="cuotas_series", clase=c, valor_nota=calzan, valor_xml=n, rel=None, detalle=det,
                   misma_serie=bool(misma) and c == "no_cuadra")
    malos, desvios, vistos = [], [], 0
    for p, m, _ in rs:
        if not m or m % 10000 == 0:          # monto redondo: monto minimo de suscripcion, no el de la serie
            continue
        for k in (3, 0):
            q = p / 10 ** k
            if 0.9 <= q / m <= 1.1:
                vistos += 1
                if abs(q - m) <= 3:          # redondeo de los 4 decimales
                    break
                # digitacion solo si la diferencia excede el redondeo de los 4 decimales (0,001%): 1.040.074.761 vs
                # 1.040.074.765 cambia un digito pero es redondeo (revision 2026-12-06)
                dig = digitacion(round(q), m) if abs(q - m) > max(3, abs(m) * 1e-5) else ""
                if dig or abs(q / m - 1) > TOL_SERIE:
                    malos.append((q, m, dig))
                else:
                    desvios.append((q, m))
                break
    c = "sin_lectura" if not vistos else "no_cuadra" if malos else "desvio" if desvios else "ok"
    fila_ar = dict(chequeo="cuotas_aritmetica", clase=c, valor_nota=vistos, valor_xml=None, rel=None,
                   detalle="; ".join([f"{q:,.0f} vs {m:,}" + (f" ({d})" if d else "") for q, m, d in malos[:3]] +
                                     [f"{q:,.0f} vs {m:,} (desvio)" for q, m in desvios[:2]]))
    return fila_se, fila_ar


def totales_diciembre(texto):
    """Total de activos de cada fila de diciembre: el primer monto entero despues del valor cuota."""
    out = []
    for l in texto.splitlines():
        for seg in re.split(r"(?i)(?=\b(?:diciembre|dic)\b)", l):
            if not RE_DIC.match(seg.strip()):
                continue
            m = RE_DEC4.search(seg)
            if not m:
                continue
            ms = [entero(x) for x in RE_ENTERO.findall(seg[m.end():]) if "." in x]
            if ms:
                out.append(ms[0])
    return out


def chequear_estadistica(texto, ta_xml, ta_ant, an_xml=None):
    """La cifra de diciembre contra el total activo (TA) y el activo neto (AN) del ESF.

    Candidatos: cada fila de diciembre; las sumas acumuladas en el orden de las filas (el patrimonio o el
    activo por serie de la tabla del anio t, aunque despues venga la del anio anterior); la suma de los valores
    distintos (series con el total del fondo repetido y alguna distinta). ok si una fila calza, ok_suma si una
    suma calza. coincide_con: TA, AN o ambos (cuando TA y AN difieren menos que la tolerancia no se distinguen:
    distinguible=False). Revision 2026-12-06: la columna se rotula "Total de activos" en la mayoria de las notas,
    "Activo neto" en otras; el valor cuota y la remuneracion se calculan sobre el activo neto."""
    tot = totales_diciembre(texto)
    base = dict(chequeo="estadistica_total_activo", valor_xml=ta_xml, coincide_con="", distinguible=None)
    if not tot or not ta_xml:
        return dict(base, clase="sin_lectura", valor_nota=None, rel=None, detalle=f"{len(tot)} filas de diciembre")
    acum, sumas = 0, []
    for x in tot:
        acum += x
        sumas.append(acum)
    candidatos = [(x, False) for x in tot] + [(x, True) for x in sumas[1:]] + [(sum(set(tot)), True)]
    refs = [("TA", ta_xml)] + ([("AN", an_xml)] if an_xml else [])
    calzan = {}
    for v, es_suma in candidatos:
        for nom, ref in refs:
            r, k = escala_rel(v, ref)
            if r is not None and abs(r - 1) <= TOL_OK:
                calzan.setdefault(nom, (r, k, v, es_suma))
    distinguible = bool(an_xml) and abs(ta_xml / an_xml - 1) > TOL_OK
    if calzan:
        nom = "TA" if "TA" in calzan else "AN"
        r, k, v, es_suma = calzan[nom]
        con = "ambos" if len(calzan) == 2 or not distinguible else nom
        return dict(base, clase="ok_suma" if es_suma else "ok", valor_nota=v / 10 ** k, rel=r,
                    coincide_con=con, distinguible=distinguible, detalle=f"{len(tot)} filas de diciembre")
    rel, k, t = min((escala_rel(x, ta_xml) + (x,) for x in tot), key=lambda c: abs(c[0] - 1))
    c = clase(rel)
    if ta_ant and any(abs(escala_rel(x, ta_ant)[0] - 1) <= TOL_OK for x in tot):
        c = "solo_anterior"
    return dict(base, clase=c, valor_nota=t / 10 ** k, rel=rel, coincide_con="ninguno", distinguible=distinguible,
                detalle=f"{len(tot)} filas de diciembre")


def main():
    i = pd.read_csv(P / "notas.csv", dtype={"rut": str}, usecols=["rut", "anio", "n", "titulo"])
    t = pd.read_parquet(P / "notas_texto.parquet").merge(i, on=["rut", "anio", "n"])
    t["tn"] = t["titulo"].map(norm)
    x = hechos.xml()
    sel = lambda cod, ctx: {(r, a): v for r, a, v in
                            x[(x["codigo"] == cod) & (x["serie"] == "") & (x["contexto"] == ctx)]
                            [["rut", "anio", "valor"]].itertuples(index=False)}
    an, ta, ta_ant = sel(AN, "PeriodoActual"), sel(TA, "PeriodoActual"), sel(TA, "PeriodoAnterior")
    xs = x[(x["codigo"] == AN_SERIE) & (x["serie"] != "") & (x["contexto"] == "PeriodoActual") & (x["valor"] > 0)]
    series = {k: list(zip(g["serie"], g["valor"])) for k, g in xs.groupby(["rut", "anio"])}

    filas = []
    cu = t[t["tn"].str.contains("CUOTAS EN CIRCULACION")].drop_duplicates(["rut", "anio"])
    for r in cu.itertuples():
        for f in chequear_cuotas(str(r.texto), int(r.anio), series.get((r.rut, r.anio), [])):
            filas.append(dict(rut=r.rut, anio=r.anio, nota=r.n, **f))
    es = t[t["tn"].str.contains("INFORMACION ESTADISTICA")].drop_duplicates(["rut", "anio"])
    for r in es.itertuples():
        f = chequear_estadistica(str(r.texto), ta.get((r.rut, r.anio)), ta_ant.get((r.rut, r.anio)),
                                 an.get((r.rut, r.anio)))
        filas.append(dict(rut=r.rut, anio=r.anio, nota=r.n, **f))
    d = pd.DataFrame(filas)
    d.to_csv(P / "cuotas_estadistica.csv", index=False, encoding="utf-8-sig")

    pd.set_option("display.width", 220)
    print("fondo-anio por chequeo y clase:")
    print(pd.crosstab(d["chequeo"], d["clase"], margins=True).to_string())
    for ch in d["chequeo"].unique():
        n = d[(d["chequeo"] == ch) & d["clase"].isin(["no_cuadra", "desvio"])]
        if len(n):
            print(f"\n{ch}, no cuadra o desvio (muestra):")
            print(n.sample(min(10, len(n)), random_state=1)[["rut", "anio", "nota", "clase", "valor_nota",
                                                             "valor_xml", "rel", "detalle"]].to_string(index=False))
    e = d[(d["chequeo"] == "estadistica_total_activo") & d["clase"].isin(["ok", "ok_suma"])]
    if len(e):
        dist = e[e["distinguible"] == True]                       # noqa: E712
        print(f"\nestadistica: la cifra de diciembre es el total activo o el activo neto? (donde TA y AN difieren mas "
              f"de {TOL_OK:.2%}: {len(dist)} de {len(e)} fondo-anio que calzan)")
        print("  ", dist["coincide_con"].value_counts().to_dict())
    print(f"\nsalida: {P / 'cuotas_estadistica.csv'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

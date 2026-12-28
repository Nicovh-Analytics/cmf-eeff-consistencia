"""
Lector espacial de estados financieros en PDF
=============================================

Reconstruye las lineas de una pagina (glosa + monto actual + monto anterior)
a partir de las palabras con coordenadas que guarda 03a_coordenadas.py.
NO usa el XML: la columna de cada monto se decide por su posicion.

  1. Une trozos de un mismo monto que la extraccion separo pero estan pegados
     ("1"+"5.772.597", "("+"63.180)"); un "(" o "-" a <6 pt es el signo.
  2. Franjas de columnas: bordes derechos (x1) de los montos agrupados; las dos
     franjas de mas a la derecha son actual y anterior (una sola: primer anio).
  3. Enteros de 1-2 digitos a la izquierda de la franja actual = numero de nota.
  4. Cada monto se pega a la glosa mas cercana en vertical (<=12 pt),
     prefiriendo filas que ya tienen montos (glosa partida en dos lineas).
  5. Continuaciones de glosa en minuscula sin montos se unen a la fila anterior.
  6. Montos con formato irregular ("(3.021424)", "((31.340.008.234)") se reportan.
  0. Al cargar: digitos finales apilados en una sola palabra (comun/reparar_palabras.py).

Parametros medidos sobre PDFs reales de distintas plantillas de AGF.
"""

import gzip
import json
import re
from pathlib import Path
from config import CMF_HOME
from comun.reparar_palabras import reparar_apilados, reparar_miles_partido, reparar_parentesis_partido

RE_CONTINUACION = re.compile(r"^[a-záéíóúñ][^\d]{0,40}$")
DIR_COORDS = CMF_HOME / "coords_pdf"
GAP_UNION = 2.0       # trozos de un mismo monto: separados por <1 pt (medido: 0.0-0.1)
GAP_FRANJA = 20.0     # separacion minima entre franjas de columnas (medido: 70-90)
TOL_FRANJA = 20.0     # distancia maxima del borde derecho a la franja (guion centrado: ~13)
TOL_FILA = 12.0       # distancia vertical maxima monto -> glosa (medido: hasta 6)
RE_FECHA_NUM = re.compile(r"^\d{1,2}[./-]\d{1,2}[./-]\d{2,4}$")   # 31.12.2021 es texto, no monto
RE_NUMTOK = re.compile(r"^\(*[-−–—]?[\d.]*\d[\d.]*(,\d{2})?\)*$|^\($|^[-−–—]$|^[\d.]*\)$|^\.$")
RE_GUION = re.compile(r"^[-−–—]$")
RE_MILES_OK = re.compile(r"\d{1,3}(?:\.\d{3})*")
RE_MILES_COMA = re.compile(r"^\(?-?\d{1,3}(?:[.,]\d{3})+\)?[.,]?$")
GAP_ANIOS = 8.0     # anios del encabezado en lineas vecinas (2011: 114 y 118 pt)
TOL_ANIO_MAX = 35.0  # anio del encabezado centrado sobre una columna ancha (2011 OCR: 24 pt del borde)
TOL_CORRIDO = 32.0   # monto alineado a la izquierda bajo un subrayado mas ancho (precision 04c: 3.642 a 28 pt)


RE_BORDE = re.compile(r"^[|\[\]]+|[|\[\]]+$")
# OCR: un monto partido en dos palabras por un espacio entre grupos de miles ("50.032" "665", "45" "123.456").
# Se leia solo una parte (muestra OCR v2.7: 5 de 8 "digitos" eran un grupo entero perdido). Se unen si estan en
# la misma linea, a <= GAP_GRUPO_OCR pt, y la segunda es uno o mas grupos de 3 digitos (sin grupo inicial corto).
GAP_GRUPO_OCR = 6.0
RE_CABEZA = re.compile(r"^\(?[-−–—]?\d{1,3}(?:\.\d{3})*\.?$")
RE_COLA = re.compile(r"^\.?\d{3}(?:\.\d{3})*\)?$")


def _unir_grupos_ocr(palabras):
    orden = sorted(range(len(palabras)), key=lambda i: (round(palabras[i][3] / 3), palabras[i][1]))
    out, previo = [], None
    for i in orden:
        w = palabras[i]
        if (previo is not None and abs(w[3] - previo[3]) <= 3 and -1.5 < w[1] - previo[2] <= GAP_GRUPO_OCR
                and RE_CABEZA.match(previo[0]) and RE_COLA.match(w[0]) and not previo[0].endswith(")")):
            previo[0] = previo[0].rstrip(".") + "." + w[0].lstrip(".")
            previo[2], previo[4] = w[2], max(previo[4], w[4])
            if len(previo) > 5 and len(w) > 5:
                previo[5] = min(previo[5], w[5])
            continue
        previo = list(w)
        out.append(previo)
    return out


def normalizar_ocr(pagina):
    """OCR: '17,553,514' -> '17.553.514' (separador de miles leido como coma). Solo
    con grupos de 3 digitos: '1,40' (decimal) no cambia. Antes, el borde de la tabla pegado al
    monto ('(424.656.326)|', '|(2.535,203)|': diag_plantilla 2026-12-10) se saca si queda un monto."""
    for w in pagina["palabras"]:
        if RE_BORDE.search(w[0]):
            t = RE_BORDE.sub("", w[0])
            if t and re.search(r"\d", t) and (RE_MILES_COMA.match(t) or RE_NUMTOK.match(t)):
                w[0] = t
        if "," in w[0] and RE_MILES_COMA.match(w[0]):
            w[0] = w[0].replace(",", ".")
    pagina["palabras"] = _unir_grupos_ocr(pagina["palabras"])
    return pagina


def _valor_espacial(t):
    """(valor, formato_irregular). '(3.021424)' -> (-3021424, True)."""
    if RE_FECHA_NUM.match(t.strip("()")):
        return None, False          # "31.12.2023" (tambien si llego partida y se unio)
    if RE_GUION.match(t):
        return 0, False
    nucleo = t.strip("()-−–— ")
    nucleo = re.sub(r",\d{2}$", "", nucleo)      # "86.451,00": decimales de presentacion (cifras en miles)
    dig = re.sub(r"\D", "", nucleo)
    if not dig:
        return None, False
    neg = t.startswith("(") or t.endswith(")") or t.lstrip("(")[:1] in "-−–—"
    grupos = nucleo.split(".")
    # "(3.021424)": algun grupo despues del primero con mas de 3 digitos. Grupos
    # de 1-2 digitos son decimales ("1.40", "11.152.4") y no se marcan.
    irregular = (len(grupos) > 1 and all(grupos) and any(len(g) > 3 for g in grupos[1:])
                 and not any(len(g) < 3 for g in grupos[1:]))
    # Parentesis duplicados: "((31.340.008.234)"
    irregular = irregular or t.count("(") > 1 or t.count(")") > 1
    return (-1 if neg else 1) * int(dig), irregular


def tipo_formato(t):
    """Forma impresa de un monto fuera de la convencion del modelo CMF (miles con punto, negativo entre
    parentesis, sin decimales): "parentesis" (sin par o duplicados: "59.820.025)", "((31.340)"),
    "miles" (agrupacion irregular: "26.767.9609"), "decimal" ("86.451,00"), o None."""
    if RE_FECHA_NUM.match(t.strip("()")) or RE_GUION.match(t):
        return None
    if t.count("(") != t.count(")") or t.count("(") > 1:
        return "parentesis"
    nucleo = t.strip("()-−–— ")
    if re.search(r",\d{2}$", nucleo):
        return "decimal"
    grupos = nucleo.split(".")
    if len(grupos) > 1 and all(grupos) and any(len(g) > 3 for g in grupos[1:]) and not any(len(g) < 3 for g in grupos[1:]):
        return "miles"
    return None


def _unir_tocandose(nums):
    """Une trozos de monto pegados en la misma linea ('1'+'5.772.597', '('+'63.180)').
    Un guion a menos de 6 pt antes de un monto es su signo ("- 89.243.084"); un
    guion aislado es un cero (las columnas estan a 50+ pt).
    Primero agrupa por linea (top +-2) y ordena por x0 dentro de cada una: ordenar
    por round(top) mezclaba lineas con top 300.4 / 300.6 y unia montos de columnas
    distintas ("658.2344.963.807")."""
    lineas = []
    for w in sorted(nums, key=lambda w: w[3]):
        if lineas and abs(w[3] - lineas[-1][0][3]) <= 2:
            lineas[-1].append(w)
        else:
            lineas.append([w])
    out = []
    for ln in lineas:
        previo = None
        for w in sorted(ln, key=lambda w: w[1]):
            hueco = w[1] - previo[2] if previo else None
            # Guion o "(" sueltos a menos de 6 pt antes de un monto son su signo:
            # "- 89.243.084", "( 78.329.610)" (el "(" a 2.8 pt).
            signo = (previo is not None and (RE_GUION.match(previo[0]) or previo[0] == "(")
                     and re.match(r"\d", w[0]) and hueco < 6)
            if previo is not None and (-1.5 < hueco < GAP_UNION or signo):
                previo = [previo[0] + w[0], previo[1], w[2], previo[3], max(previo[4], w[4])]
                out[-1] = previo
            else:
                previo = list(w)
                out.append(previo)
    return out


def _es_monto_de_franja(t):
    """Token que sirve para ubicar columnas: monto con separador de miles o de
    3+ digitos (fondos chicos sin separador). Excluye notas (1-2 digitos) y guiones."""
    nucleo = t.strip("()-\u2212\u2013\u2014 ")
    if re.fullmatch(r"(19|20)\d\d", nucleo):
        return False                      # anio del encabezado
    return bool(re.fullmatch(r"\d{1,3}(?:\.\d{3})+|\d{3,}", nucleo))


def _franjas(nums, ancho, notas_x=()):
    """Bordes derechos de las columnas de montos (de izquierda a derecha)."""
    xs = sorted(w[2] for w in nums if w[2] > ancho * 0.45 and _es_monto_de_franja(w[0]))
    grupos = []
    for x in xs:
        if grupos and x - grupos[-1][-1] <= GAP_FRANJA:
            grupos[-1].append(x)
        else:
            grupos.append([x])
    grupos = [g for g in grupos if len(g) >= 2]
    franjas = [sorted(g)[len(g) // 2] for g in grupos]
    if len(franjas) == 1:
        # Columna anterior con puros montos chicos ("(56)", "5": < 100 y sin separador) no
        # forma franja con _es_monto_de_franja y se perdia entera (revision 03d_eri). Se busca
        # a la derecha de la unica franja, con enteros cortos alineados.
        # El "31" de "31 de diciembre" del encabezado tambien es entero corto: se agrupan
        # por posicion y se toma el grupo mas poblado.
        cortos = sorted(w[2] for w in nums if w[2] > franjas[0] + GAP_FRANJA
                        and re.fullmatch(r"\d{1,2}", w[0].strip("()-−–— ")))
        gc = []
        for x in cortos:
            if gc and x - gc[-1][-1] <= GAP_FRANJA / 4:
                gc[-1].append(x)
            else:
                gc.append([x])
        gc = max(gc, key=len, default=[])
        if len(gc) >= 3:
            franjas.append(gc[len(gc) // 2])
    if not franjas:
        # Pagina de un fondo chico sin ningun monto de 3+ digitos (estado en miles de dolares:
        # "39", "25", "(7)"): antes no se leia nada. Solo cuando no hubo franjas, asi que las
        # paginas que ya se leian quedan igual. Columnas de enteros cortos alineados (>= 3);
        # las dos de mas a la derecha (la de notas, si la hay, queda a la izquierda).
        cortos = sorted((w[2], w[0]) for w in nums if w[2] > ancho * 0.45
                        and re.fullmatch(r"\d{1,3}", w[0].strip("()-−–— "))
                        and not re.fullmatch(r"(19|20)\d\d", w[0].strip("()-−–— ")))
        gc = []
        for x, t in cortos:
            if gc and x - gc[-1][-1][0] <= GAP_FRANJA / 4:
                gc[-1].append((x, t))
            else:
                gc.append([(x, t)])
        gc = [g for g in gc if len(g) >= 3]
        # Dos columnas como minimo: una sola suele ser la de notas de un estado con puros
        # guiones, o los numeros de pagina de un indice (en la corrida completa leia basura).
        # Excepcion: una sola columna (fondo en su primer periodo) que tiene montos y no
        # numeros de nota: alguno de 3 digitos o >= 2 negativos "(7)" / "-7".
        # Columna de notas entre parentesis "(14)" bajo el encabezado "Nota": en un fondo en su
        # primer periodo (una sola columna de montos chicos) quedaba como actual y los montos como
        # anterior (precision 04c). Si todas las columnas caen bajo "Nota", se dejan como estaban.
        if notas_x:
            gc = [g for g in gc if not any(abs(g[len(g) // 2][0] - nx) <= 25 for nx in notas_x)] or gc
        def es_de_montos(g):
            ts = [t for _, t in g]
            return (any(len(t.strip("()-−–— ")) == 3 for t in ts)
                    or sum(t.startswith(("(", "-", "−", "–", "—")) for t in ts) >= 2)
        if len(gc) >= 2:
            franjas = [g[len(g) // 2][0] for g in gc][-2:]
        elif len(gc) == 1 and es_de_montos(gc[0]):
            franjas = [gc[0][len(gc[0]) // 2][0]]
    return franjas


# Montos desfasados en vertical de sus glosas (D-CU49, 185-186): columna entera unos pt arriba o abajo
# (texto: 6 pt arriba; OCR: 3-9 pt abajo). La asignacion por cercania pega cada monto a la glosa vecina.
DESFASE_CLUSTER = 5.0      # montos de un mismo renglon (actual y anterior; en OCR difieren hasta 4 pt)
DESFASE_TRAMO = 30.0       # distancia maxima entre renglones de montos de un mismo tramo
DESFASE_SPREAD = 6.0       # el desfase de un tramo es parejo: diferencia maxima entre renglones
ALINEADO_EXACTO = 1.0      # monto en la linea de otra glosa (texto: 0 pt; el OCR mueve 1-2 pt): tramo no desfasado
GUION_OCR = {"=", "==", "=-", "-=", ">", "~", "—", "–", "_", "--"}   # el OCR lee el guion de un monto asi
RE_CONTINUA_GLOSA = re.compile(r"^([a-záéíóúñ]|\((?![A-ZÁÉÍÓÚÑ]))")
RE_REF_NOTA = re.compile(r"^\d{1,2}(\s*\([a-z]\))?$")
RE_LETRAS = re.compile(r"[A-Za-zÁÉÍÓÚÑáéíóúñ]{2,}")


def _es_titulo(texto):
    """Titulo de seccion, sin montos: "Flujos ... de la operacion:", "PASIVOS"."""
    t = texto.strip()
    return t.endswith(":") or (t.upper() == t and len(t.split()) <= 3)


def _asignar_en_orden(filas, piezas):
    """Montos de un tramo con un desfase vertical parejo -> a sus glosas en orden (como los lee una persona).

    Bloques de glosa: filas con letras, con su continuacion (minuscula o "(" a <= 14 pt); las referencias a
    nota sueltas ("14(a)") y la basura del OCR no cuentan. Renglones de montos: piezas a <= DESFASE_CLUSTER pt.
    Un tramo son renglones de montos seguidos (<= DESFASE_TRAMO pt); si tiene tantos renglones como bloques de
    glosa (sin titulos) en su altura, se emparejan en orden siempre que el desfase de cada par este en el
    mismo sentido, sea parejo (<= DESFASE_SPREAD pt entre pares) y no pase de TOL_FILA. Un renglon a <= 2 pt
    de una linea de su bloque cuenta como alineado (desfase 0); uno a <= ALINEADO_EXACTO pt de OTRO bloque descarta el
    tramo (regresion del 186: paginas alineadas con un titulo sin ":" se corrian un renglon). Se
    necesitan al menos dos renglones desfasados: un monto suelto no se mueve. Si el tramo completo no cuadra, se prueba
    cada sub-tramo entre renglones alineados. No usa el XML. Devuelve los indices de piezas asignadas."""
    bloques = []
    for f in sorted(filas, key=lambda f: f["y"]):
        texto = " ".join(w[0] for w in sorted(f["pal"], key=lambda w: w[1]))
        ys = [w[3] for w in f["pal"]]
        if not RE_LETRAS.search(texto) or RE_REF_NOTA.match(texto.strip()):
            continue
        if bloques and RE_CONTINUA_GLOSA.match(texto) and min(ys) - bloques[-1]["y1"] <= 14:
            b = bloques[-1]
            b["y1"], b["ys"] = max(b["y1"], max(ys)), b["ys"] + ys
            continue
        bloques.append({"fila": f, "texto": texto, "y0": min(ys), "y1": max(ys), "ys": ys})
    idx = sorted((i for i, p in enumerate(piezas) if p["col"] in ("act", "ant")), key=lambda i: piezas[i]["y"])
    grupos = []
    for i in idx:
        g = grupos[-1] if grupos else None
        if g and piezas[i]["y"] - piezas[g[0]]["y"] <= DESFASE_CLUSTER and all(piezas[j]["col"] != piezas[i]["col"] for j in g):
            g.append(i)
        else:
            grupos.append([i])
    if len(grupos) < 2 or len(bloques) < 2:
        return set()
    ymed = lambda g: sum(piezas[i]["y"] for i in g) / len(g)

    def alineado(g, b, tol=2.0):
        return any(abs(piezas[i]["y"] - t) <= tol for i in g for t in b["ys"])

    def desfase(g, b):
        y = ymed(g)
        if alineado(g, b) or b["y0"] <= y <= b["y1"]:
            return 0.0
        return y - b["y1"] if y > b["y1"] else y - b["y0"]

    def probar(tramo, excluir=()):
        lo, hi = ymed(tramo[0]) - TOL_FILA, ymed(tramo[-1]) + TOL_FILA
        gl = [b for b in bloques if b["y1"] >= lo and b["y0"] <= hi and not _es_titulo(b["texto"])
              and not any(b is e for e in excluir)]
        if len(gl) != len(tramo):
            return None
        # un renglon de montos en la misma linea que una glosa es de esa glosa: si el orden lo manda a otra,
        # el tramo no esta desfasado (pagina alineada con un titulo sin ":" que descuadra el conteo)
        if any(alineado(g, o, ALINEADO_EXACTO) and o is not b for g, b in zip(tramo, gl) for o in bloques):
            return None
        d = [desfase(g, b) for g, b in zip(tramo, gl)]
        nz = [x for x in d if x]
        # un desfase de columna mueve al menos dos renglones; un monto suelto (p. ej. su glosa no salio en
        # el OCR) no se manda a la glosa de al lado
        if len(nz) < 2 or max(abs(x) for x in d) > TOL_FILA or not (all(x >= 0 for x in d) or all(x <= 0 for x in d)):
            return None
        if max(nz) - min(nz) > DESFASE_SPREAD:
            return None
        return list(zip(tramo, gl))

    usadas, tramo = set(), []
    for g in grupos + [None]:
        if g is not None and (not tramo or ymed(g) - ymed(tramo[-1]) <= DESFASE_TRAMO):
            tramo.append(g)
            continue
        if len(tramo) >= 2:
            pares = probar(tramo)
            if pares is None:                 # sub-tramos entre renglones alineados con algun bloque
                anclados = {id(b) for b in bloques for h in tramo if alineado(h, b)}
                libres, pares = [], []
                for h in tramo + [None]:
                    if h is not None and not any(alineado(h, b) for b in bloques):
                        libres.append(h)
                        continue
                    if len(libres) >= 2:
                        pares += probar(libres, [b for b in bloques if id(b) in anclados]) or []
                    libres = []
            for g2, b in pares:
                for i in g2:
                    if b["fila"][piezas[i]["col"]] is None:
                        b["fila"][piezas[i]["col"]] = piezas[i]["v"]
                        usadas.add(i)
        tramo = [g] if g is not None else []
    return usadas


def filas_espaciales(pagina):
    """Lineas (glosa, actual, anterior, texto) de una pagina con coordenadas,
    mas la lista de montos con formato irregular. Columnas por posicion:
    las dos franjas de mas a la derecha son actual y anterior (una sola franja:
    fondo en su primer anio -> actual); enteros chicos a la izquierda = nota."""
    palabras, ancho = pagina["palabras"], pagina["ancho"]
    es_num = lambda t: bool(RE_NUMTOK.match(t)) and not RE_FECHA_NUM.match(t)
    nums = _unir_tocandose([w for w in palabras if es_num(w[0])])
    textos = [w for w in palabras if not es_num(w[0])]
    notas_x = [w[2] for w in palabras if w[0].strip(".:").lower() in ("nota", "notas", "n°", "nº")]
    franjas = _franjas(nums, ancho, notas_x)
    if not franjas:
        return [], []
    f_act, f_ant = (franjas[-2], franjas[-1]) if len(franjas) >= 2 else (franjas[-1], None)
    # Primer anio NIIF (2011): ESF con 3 columnas "2011 | 2010 | 2010" (la ultima es el
    # balance de apertura al 01-01-2010). Se reconoce por la fila de anios del encabezado:
    # mismo anio en las dos ultimas franjas y el anterior en la tercera desde la derecha.
    if len(franjas) >= 3:
        # Los anios del encabezado no siempre estan a la misma altura: "Al 1 de enero de 2010" en otra linea
        # que "Al 31 de diciembre de 2011 | 2010" (diag_plantilla 2026-12-10: 114 vs 118 pt, la regla no se
        # aplicaba). Se agrupan los anios con hasta GAP_ANIOS pt entre uno y el siguiente.
        anios = []
        for w in palabras:
            # "2011" suelto o fecha "31/12/2011", "01.01.2010", "31-12-2010"
            m = re.fullmatch(r"(?:\d{1,2}[./-]\d{1,2}[./-])?((?:19|20)\d\d)", w[0])
            if m:
                anios.append((w[3], int(m.group(1)), w[2]))
        filas_anio = []
        for top, a, x1 in sorted(anios):
            if filas_anio and top - filas_anio[-1][-1][0] <= GAP_ANIOS:
                filas_anio[-1].append((top, a, x1))
            else:
                filas_anio.append([(top, a, x1)])
        filas_anio = {i: [(a, x1) for _, a, x1 in g] for i, g in enumerate(filas_anio)}
        # El anio va centrado sobre la columna y el monto alineado a la derecha: con columnas anchas queda a
        # 24 pt del borde (diag_plantilla 2026-12-11, ESF 2011 en OCR). Tolerancia hasta casi la mitad del paso
        # entre columnas (sin pasar de TOL_ANIO_MAX), para no tomar el anio de la columna vecina.
        paso = min(b - a for a, b in zip(franjas[-3:], franjas[-2:]))
        tol_anio = max(TOL_FRANJA, min(TOL_ANIO_MAX, 0.45 * paso))
        for ws in filas_anio.values():
            col = [min(((abs(x1 - fx), a) for a, x1 in ws if abs(x1 - fx) <= tol_anio), default=(0, None))[1]
                   for fx in franjas[-3:]]
            if None not in col and col[1] == col[2] and col[0] == col[1] + 1:
                f_act, f_ant = franjas[-3], franjas[-2]      # la columna de apertura queda fuera
                break

    # OCR: el guion de un monto leido como "=" o ">" en la franja de una columna -> "-" (D-CU49)
    if pagina.get("origen") == "ocr":
        guiones = [w for w in textos if w[0] in GUION_OCR
                   and min(abs(w[2] - f_act), abs(w[2] - f_ant) if f_ant else 1e9) <= TOL_FRANJA]
        if guiones:
            textos = [w for w in textos if not any(w is g for g in guiones)]
            nums = nums + [["-"] + list(g[1:]) for g in guiones]

    # Filas de glosa: palabras de texto agrupadas por altura
    filas = []
    for w in sorted(textos, key=lambda w: (w[3], w[1])):
        if filas and abs(w[3] - filas[-1]["y"]) <= 3:
            filas[-1]["pal"].append(w)
        else:
            filas.append({"y": w[3], "pal": [w], "act": None, "ant": None, "nota": None})

    # Montos -> columna por posicion
    irregulares, piezas = [], []
    for w in nums:
        v, irr = _valor_espacial(w[0])
        if v is None:
            continue
        d_act = abs(w[2] - f_act)
        d_ant = abs(w[2] - f_ant) if f_ant else 1e9
        if min(d_act, d_ant) <= TOL_FRANJA:
            col = "act" if d_act <= d_ant else "ant"
            # Digito suelto entre columnas ("5" junto a "93.819"): se descarta solo si
            # compite con un monto alineado de 3+ digitos en la misma fila y columna.
            # Un monto chico real (94, 9) desalineado unos pt se conserva.
            if re.fullmatch(r"\(?\d{1,2}\)?", w[0]) and min(d_act, d_ant) > 5:
                borde = f_act if col == "act" else f_ant
                rival = any(o is not w and abs(o[3] - w[3]) <= 3 and abs(o[2] - borde) <= 5
                            and len(re.sub(r"\D", "", o[0])) >= 3 for o in nums)
                if rival:
                    continue
        elif (TOL_FRANJA < f_act - w[2] <= TOL_CORRIDO and re.search(r"\d\.\d{3}", w[0])
              and not any(o is not w and abs(o[3] - w[3]) <= 3 and abs(o[2] - f_act) <= TOL_FRANJA for o in nums)):
            col = "act"                       # total corrido a la izquierda de su columna
        elif (f_ant and TOL_FRANJA < f_ant - w[2] <= TOL_CORRIDO and w[2] - f_act > TOL_FRANJA
              and re.search(r"\d\.\d{3}", w[0])
              and not any(o is not w and abs(o[3] - w[3]) <= 3 and abs(o[2] - f_ant) <= TOL_FRANJA for o in nums)):
            col = "ant"
        elif re.fullmatch(r"\d{1,2}", w[0]) and ancho * 0.4 < w[2] < f_act - 25:
            col = "nota"
        else:
            continue                          # pie de pagina, numeros de la glosa, etc.
        if irr or tipo_formato(w[0]):
            irregulares.append(w[0])
        piezas.append({"y": w[3], "col": col, "v": v})

    # Asignacion greedy: primero lo que esta en la misma linea (<=2 pt); luego,
    # por cercania, preferiendo filas que ya tienen montos (glosa partida con
    # los valores entre dos lineas de texto).
    en_orden = _asignar_en_orden(filas, piezas)
    piezas = [pz for i, pz in enumerate(piezas) if i not in en_orden]
    pendientes = []
    for pz in piezas:
        cerca_ = [f for f in filas if abs(f["y"] - pz["y"]) <= 2 and f[pz["col"]] is None]
        if cerca_:
            min(cerca_, key=lambda f: abs(f["y"] - pz["y"]))[pz["col"]] = pz["v"]
        else:
            pendientes.append(pz)
    for pz in sorted(pendientes, key=lambda pz: min([abs(f["y"] - pz["y"]) for f in filas] or [1e9])):
        cand = [f for f in filas if abs(f["y"] - pz["y"]) <= TOL_FILA and f[pz["col"]] is None]
        if cand:
            def puntaje(f):
                tiene = f["act"] is not None or f["ant"] is not None
                return abs(f["y"] - pz["y"]) - (4 if tiene else 0)
            min(cand, key=puntaje)[pz["col"]] = pz["v"]
        else:
            filas.append({"y": pz["y"], "pal": [], "act": None, "ant": None, "nota": None, pz["col"]: pz["v"]})
            filas[-1].setdefault("act", None)
    filas.sort(key=lambda f: f["y"])

    # Continuacion de glosa en minuscula sin montos -> se pega a la fila anterior
    unidas = []
    for f in filas:
        glosa = " ".join(w[0] for w in sorted(f["pal"], key=lambda w: w[1]))
        sin_montos = f["act"] is None and f["ant"] is None
        if (unidas and sin_montos and RE_CONTINUACION.match(glosa)
                and f["y"] - unidas[-1]["y"] <= 14):
            unidas[-1]["glosa"] += " " + glosa
            continue
        # "Total pasivos (excluido el activo neto atribuible" / "a participes)  5.711  5.272":
        # el rotulo partido queda en la linea que tiene los montos.
        prev = unidas[-1] if unidas else None
        if (prev and not sin_montos and RE_CONTINUACION.match(glosa)
                and not prev["act"] and not prev["ant"]          # None o 0 ("0" oculto bajo el rotulo)
                and (f["act"] or f["ant"]) and f["y"] - prev["y"] <= 14):
            prev.update(glosa=prev["glosa"] + " " + glosa, act=f["act"], ant=f["ant"], y=f["y"])
            continue
        # Glosa de tres lineas con cada columna en una linea distinta ("...antes de distribucion de  5.264.365" /
        # "beneficios  (6.629.247)", tanda 1 2026-12): la continuacion trae solo las columnas que le faltan a la
        # fila anterior y se completa ahi. Si alguna columna viene en las dos filas, son dos lineas distintas.
        if (prev and not sin_montos and RE_CONTINUACION.match(glosa) and f["y"] - prev["y"] <= 14
                and (prev["act"] is not None or prev["ant"] is not None)
                and all(prev[c] is None or f[c] is None for c in ("act", "ant"))):
            prev["glosa"] += " " + glosa
            for c in ("act", "ant"):
                if prev[c] is None:
                    prev[c] = f[c]
            continue
        unidas.append({"y": f["y"], "glosa": glosa, "act": f["act"], "ant": f["ant"]})
    # Monto del total impreso un poco ARRIBA de su rotulo ("(204.537)" / "Total gastos de operacion"):
    # una fila sin glosa con montos, seguida de cerca por un "Total ..." sin montos -> el monto baja.
    for k in range(len(unidas) - 1):
        a, b = unidas[k], unidas[k + 1]
        if (not a["glosa"].strip() and (a["act"] or a["ant"])
                and b["glosa"].strip().lower().startswith("total")
                and not b["act"] and not b["ant"] and b["y"] - a["y"] <= 20):
            b["act"], b["ant"] = a["act"], a["ant"]
            a["act"] = a["ant"] = None
    # Lo mismo con una sola columna y cualquier rotulo ("(436.007)" 14 pt sobre "Utilidad ... antes de impuesto",
    # que tiene su actual; tanda 2 2026-12): el monto huerfano baja a la fila siguiente si ahi esa columna esta
    # vacia y la fila de arriba ya la tiene, asi no puede ser de la de arriba. Solo montos: un guion suelto entre
    # lineas no baja (en rotulos de dos lineas en mayuscula dejaba el subtotal en 0 en la primera linea).
    for k in range(1, len(unidas) - 1):
        z, a, b = unidas[k - 1], unidas[k], unidas[k + 1]
        cols = [c for c in ("act", "ant") if a[c]]
        if (not a["glosa"].strip() and cols and b["glosa"].strip() and b["y"] - a["y"] <= 20
                and all(a[c] is None or a[c] == 0 for c in ("act", "ant") if c not in cols)
                and all(b[c] is None and z[c] is not None for c in cols)):
            for c in cols:
                b[c], a[c] = a[c], None
    out = []
    for f in unidas:
        if f["act"] is None and f["ant"] is None:
            out.append((f["glosa"], None, None, f["glosa"]))
        else:
            out.append((f["glosa"], f["act"] or 0, f["ant"] or 0, f["glosa"]))
    return out, irregulares


def _leer_cache(ruta):
    if not ruta.exists():
        return None
    with gzip.open(ruta, "rt", encoding="utf-8") as f:
        d = json.load(f)
    return None if d.get("error") else d


def cargar_coords(rut, anio, pdf):
    """Cache del 03a + cache OCR (03a_ocr). Las paginas OCR reemplazan a las del 03a:
    solo se hace OCR de paginas que en el PDF son imagen (casi sin texto)."""
    carpeta = DIR_COORDS / str(rut) / str(anio)
    d = _leer_cache(carpeta / (Path(pdf).stem + ".json.gz"))
    o = _leer_cache(carpeta / (Path(pdf).stem + ".ocr.json.gz"))
    if o and o.get("paginas"):
        d = d or {"pdf": pdf, "error": None, "paginas": {}}
        d["paginas"].update({p: normalizar_ocr(v) for p, v in o["paginas"].items()})
    if d:
        # Ultimo digito de cada monto apilado en una palabra de la fila de arriba (una plantilla de
        # 2023-2025; sus paginas espaciadas cuadraban 93,1% vs 97,7-100% en otras). Ver reparar_palabras.
        # Paginas rearmadas desde los caracteres (03a, texto espaciado): no traen apilados y la
        # reparacion confundia sus digitos sueltos con los de esa plantilla.
        # Montos negativos partidos ("(10.865.439" arriba, ")" en el renglon): en todas las paginas
        for pg in d["paginas"].values():
            if not pg.get("rearmada"):
                pg["palabras"] = reparar_apilados(pg["palabras"])
            pg["palabras"] = reparar_miles_partido(pg["palabras"])
            pg["palabras"] = reparar_parentesis_partido(pg["palabras"])
    return d
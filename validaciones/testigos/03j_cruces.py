"""
03j: cruces de montos entre dos cuentas, de que lado esta el error
===================================================================

El emparejador (E7) asigna el codigo por la glosa. Un cruce es una cifra del PDF que NO es la de su cuenta
en el XML y SI la de otra cuenta del mismo estado y columna (unica, > MIN_MONTO): el PDF la rotula a, el XML
la tiene en b. Se busca por columna (el monto_de del emparejador exige todos los montos del renglon: un
cruce solo en el actual no lo veia). intercambio si b tiene ademas la cifra de a.
El cruce espejo del 04 compara conjuntos de cifras y no lo ve: las dos cifras estan en los dos documentos.

No son cruces: los montos corridos una linea (monto_desalineado, 03h), los de una linea contra un total
(una linea sola = su subtotal: lectura) y las cifras de 0 o chicas.

Cual de los dos cruzo las cuentas lo dicen:
  xml_vecino  el XML del anio vecino (comparativo de t+1 para la columna actual; cierre de t-1 para la
              anterior) trae para a la cifra que el PDF de t le pone: el XML de t es el unico distinto
              (saldo inicial y final cruzados; revision, confirmado)
  pdf_vecino  el PDF del anio vecino trae para a la cifra del XML de t: el PDF de t es el distinto
  identidad   las reglas del catalogo sobre el XML como esta y con las cuentas como las rotula el PDF
              (a <- cifra de b). Si con la lectura del PDF fallan MENOS, el XML cruzo las cuentas. Que
              fallen mas no dice nada en un cruce de un solo lado (quitar la cifra de b la descuadra
              siempre): solo vota por el PDF en un intercambio. Un cruce dentro de la misma suma no vota.

  nota        la nota de la cuenta (03n): si la cifra esta en la nota de a y no en la de b, el XML la cruzo;
              si esta en la de b y no en la de a, el PDF (o nuestra lectura). Desde 1.000 (una cifra chica
              aparece por azar); sin nota de alguna de las dos cuentas, no vota. pagina_nota: en que nota (a o b) y pagina
              esta la cifra, para revisar; testigos: que testigos votan en la celda y por que lado
  referencia  la nota que la propia linea del PDF cita en la columna "Nota N°" (coordenadas del 03a; "6-8" son las
              notas 6 a 8): si es la nota de la cuenta a y trae la cifra, la linea esta respaldada -> XML; si es la
              de la cuenta b, la linea rotula a y remite a la nota de b -> PDF (y referencia incoherente del PDF).
              Revision 2026-11-28: una linea "Otras cuentas por cobrar (11)" cuya nota 11 es de intermediarios.

lado por celda (fondo, anio, estado, columna): XML (solo votos del XML), PDF (solo del PDF),
contradictorio salvo un caso: el PDF vecino con la cuenta a vacia (como el XML de t) frente a la nota de t que
trae la cifra en a es una reclasificacion entre anios (cara y nota de t coherentes) y queda XML;
contradictorio; persistente si cada documento es igual a si mismo en el anio vecino (el XML de t+1 como
el de t, el PDF de t+1 como el de t): la glosa del PDF y la cuenta del XML difieren de forma estable, es
presentacion (un ingreso impreso bajo "pagados", confirmado; otros ingresos y gastos) o el
glosario; glosa_contradictoria si la glosa de la cuenta, en t o en el anio vecino que sirve de testigo, dice
cobro y pago a la vez (03h: "Otros ingresos de operacion pagados", la del modelo CMF): el cruce es efecto
de la glosa, no se puede decir que documento la cruzo; el resto, sin_testigo. Primero se MIDE; luego el 04c: XML -> error del XML (cuenta cruzada),
PDF y persistente -> presentacion (la glosa del PDF dice otra cuenta), el resto revisar.

Uso:
    python validaciones/testigos/03j_cruces.py                 todo
    python validaciones/testigos/03j_cruces.py RUT ANIO ...   ademas, el detalle de esos fondo-anio

Lee:      hechos del XML y del PDF (motor/hechos), renglones_pdf.csv (montos corridos), catalogo/fm
Escribe:  cruces.csv (una fila por cuenta cruzada y columna)
"""
import re
import sys
from collections import defaultdict

import pandas as pd

from comun.emparejar import _catalogo, _totales
from config import CMF_HOME, casos_conocidos
from motor import hechos, reglas

P = CMF_HOME / "procesado"
TOL = 2
MIN_MONTO = 10
SISTEMATICO = 3
CTX = {"PeriodoActual": "actual", "PeriodoAnterior": "anterior"}
VECINO = {"actual": (1, "PeriodoAnterior"), "anterior": (-1, "PeriodoActual")}
COLS = ["rut", "anio", "estado", "columna", "codigo", "monto_de", "tipo", "pagina", "ocr", "pdf", "xml_a", "xml_b",
        "fallas_xml", "fallas_pdf", "xml_vecino", "pdf_vecino", "pdf_vecino_b", "voto_identidad", "voto_xml_vecino",
        "voto_pdf_vecino", "voto_nota", "pagina_nota", "persistente", "anios_mismo_cruce", "lado", "testigos",
        "voto_ref", "ref_nota", "ref_detalle", "voto_criterio", "voto_efe", "voto_signo", "glosa_pdf"]


def cerca(u, v):
    return u is not None and v is not None and not pd.isna(u) and not pd.isna(v) and abs(abs(u) - abs(v)) <= TOL


def valores_xml(x, canon):
    """{(rut, anio, contexto, estado, concepto): cifra} del XML (totales del fondo, sin series)."""
    x = x[x["serie"] == ""].copy()
    x["can"] = x["codigo"].map(lambda c: canon.get(c, c))
    x = x.drop_duplicates(["rut", "anio", "contexto", "estado", "can"])
    return x, x.set_index(["rut", "anio", "contexto", "estado", "can"])["valor"].to_dict()


def valores_pdf(p):
    """Cifras del PDF con codigo (la primera si el codigo se repite en el estado y columna)."""
    p = p[p["codigo"].notna() & (p["serie"].fillna("") == "") & p["valor"].notna()]
    if "codigo_repetido" in p:
        p = p[~p["codigo_repetido"].fillna(False).astype(bool)]
    return p.drop_duplicates(["rut", "anio", "contexto", "estado", "codigo"])


def cruzados(p, x, vx, corridos=frozenset(), totales=frozenset()):
    """Cifras del PDF cuya cuenta del XML tiene otra cifra y que son la cifra de UNA otra cuenta del XML."""
    idx = defaultdict(list)                     # (rut, anio, contexto, estado) -> [(|cifra|, concepto)]
    for k, v in vx.items():
        if v is not None and abs(v) > MIN_MONTO:
            idx[k[:4]].append((abs(v), k[4]))
    filas = []
    for r in p.itertuples():
        a, v = r.codigo, r.valor
        xa = vx.get((r.rut, r.anio, r.contexto, r.estado, a))
        if xa is None or abs(v) <= MIN_MONTO or cerca(v, xa) or (r.rut, r.anio, r.estado, a) in corridos:
            continue
        # una linea contra un total no es cruce (una linea sola = su subtotal: lectura)
        bs = {b for w, b in idx.get((r.rut, r.anio, r.contexto, r.estado), [])
              if b != a and abs(w - abs(v)) <= TOL and (a in totales) == (b in totales)}
        if len(bs) != 1:
            continue
        b = bs.pop()
        filas.append(dict(rut=r.rut, anio=r.anio, estado=r.estado, columna=CTX[r.contexto], codigo=a, monto_de=b,
                          pagina=getattr(r, "pagina", pd.NA), ocr=bool(getattr(r, "ocr", False)), pdf=v,
                          xml_a=xa, xml_b=vx[(r.rut, r.anio, r.contexto, r.estado, b)],
                          glosa_pdf=str(getattr(r, "glosa", "") or "")))
    m = pd.DataFrame(filas, columns=["rut", "anio", "estado", "columna", "codigo", "monto_de", "pagina", "ocr", "pdf",
                                     "xml_a", "xml_b", "glosa_pdf"])
    if m.empty:
        return m.assign(tipo=pd.Series(dtype=str), anios_mismo_cruce=pd.Series(dtype=int))
    par = set(zip(m["rut"], m["anio"], m["estado"], m["columna"], m["codigo"], m["monto_de"]))
    m["tipo"] = ["intercambio" if (r, y, e, c, b, a) in par else "monto_cruzado"
                 for r, y, e, c, a, b in zip(m["rut"], m["anio"], m["estado"], m["columna"], m["codigo"], m["monto_de"])]
    m["anios_mismo_cruce"] = m.groupby(["rut", "estado", "codigo", "monto_de"])["anio"].transform("nunique")
    return m


def fallas(h: pd.DataFrame) -> dict:
    """{(archivo, contexto): identidades del catalogo que no cuadran (|dif| > TOL)}."""
    if h.empty:
        return {}
    e = reglas.por_columna(h)
    if e.empty:
        return {}
    e = e.reset_index()
    e["falla"] = (e["total"] - e["suma_partes"]).abs() > TOL
    return e.groupby(["archivo", "contexto"])["falla"].sum().to_dict()


def votar(m, x, vx, vp):
    """Agrega a cada cruce los testigos y el lado de su celda (fondo, anio, estado, columna)."""
    if m.empty:
        return pd.DataFrame(columns=COLS)
    clave = set(zip(m["rut"], m["anio"]))
    hx = x[[(r, a) in clave for r, a in zip(x["rut"], x["anio"])]]
    base = fallas(hx)
    por = {k: g for k, g in hx.groupby(["rut", "anio"])}
    ctx_de = {v: k for k, v in CTX.items()}
    filas = []
    for (rut, anio, est, col), g in m.groupby(["rut", "anio", "estado", "columna"]):
        ctx = ctx_de[col]
        h = por.get((rut, anio))
        f0 = f1 = None
        if h is not None:
            h1 = h[h["contexto"] == ctx].copy()
            nuevo = dict(zip(g["codigo"], g["xml_b"]))
            sel = (h1["estado"] == est) & h1["can"].isin(nuevo)
            h1.loc[sel, "valor"] = h1.loc[sel, "can"].map(nuevo)
            arch = h1["archivo"].iloc[0] if len(h1) else None
            f0 = base.get((arch, ctx), 0)
            f1 = fallas(h1).get((arch, ctx), 0)
        inter = (g["tipo"] == "intercambio").all()
        v_id = ("XML" if f0 is not None and f1 < f0 else
                "PDF" if f0 is not None and f1 > f0 and inter else "")
        d, ctx_v = VECINO[col]
        for r in g.itertuples():
            xv = vx.get((rut, anio + d, ctx_v, est, r.codigo))
            pv = vp.get((rut, anio + d, ctx_v, est, r.codigo))
            pvb = vp.get((rut, anio + d, ctx_v, est, r.monto_de))     # el PDF vecino en b: si trae la cifra, la movio
            filas.append(dict(r._asdict(), fallas_xml=f0, fallas_pdf=f1, xml_vecino=xv, pdf_vecino=pv,
                              pdf_vecino_b=pvb,
                              voto_identidad=v_id, voto_xml_vecino=cerca(xv, r.pdf) and not cerca(xv, r.xml_a),
                              voto_pdf_vecino=cerca(pv, r.xml_a) and not cerca(pv, r.pdf),
                              persistente=cerca(xv, r.xml_a) and cerca(pv, r.pdf)))
    c = pd.DataFrame(filas).drop(columns="Index", errors="ignore")
    c["voto_nota"] = ""
    c["pagina_nota"] = ""
    c["voto_ref"] = c["ref_nota"] = c["ref_detalle"] = c["voto_criterio"] = c["voto_efe"] = c["voto_signo"] = ""
    return lado_de(c)[COLS]


def lado_de(c):
    """El lado de cada celda (fondo, anio, estado, columna) con todos sus votos."""
    k = [c["rut"], c["anio"], c["estado"], c["columna"]]
    vn = c["voto_nota"] if "voto_nota" in c else pd.Series("", index=c.index)
    cero = pdf_vecino_cero(c)
    vr = c["voto_ref"] if "voto_ref" in c else pd.Series("", index=c.index)
    vc = c["voto_criterio"] if "voto_criterio" in c else pd.Series("", index=c.index)
    ve = c["voto_efe"] if "voto_efe" in c else pd.Series("", index=c.index)
    vs = c["voto_signo"] if "voto_signo" in c else pd.Series("", index=c.index)
    gx = ((c["voto_identidad"] == "XML") | c["voto_xml_vecino"] | (vn == "XML") | (vr == "XML") | (vc == "XML")
          | (ve == "XML")).groupby(k).transform("any")
    gn = ((vn == "XML") | (vr == "XML") | (vc == "XML") | (ve == "XML")).groupby(k).transform("any")
    gp = ((c["voto_identidad"] == "PDF") | (c["voto_pdf_vecino"] & ~cero) | (vn == "PDF") | (vr == "PDF")
          | (ve == "PDF") | (vs == "PDF")).groupby(k).transform("any")
    # el PDF vecino con la cuenta a vacia es un testigo debil: vota solo en su par de cuentas (componente), no
    # arrastra a otro cruce de la misma celda que no comparte cuentas con el (8941 2013, revision del 186)
    kc = k + [componente(c)]
    gc = (c["voto_pdf_vecino"] & cero).groupby(kc).transform("any")
    gs = c["persistente"].groupby(k).transform("any")
    # el PDF vecino con la cuenta a vacia (como el XML de t) frente a la nota de t, que trae la cifra en a: el PDF de
    # t es coherente consigo mismo (cara y nota) y el vecino la presenta en otra cuenta (reclasificacion entre anios);
    # el XML de t es el que no sigue a su PDF
    c["lado"] = ["contradictorio" if a and (b or (z and not n)) else "XML" if a else "PDF" if b or z
                 else "persistente" if s else "sin_testigo" for a, n, b, z, s in zip(gx, gn, gp, gc, gs)]
    c["testigos"] = testigos(c, k, vn, cero, vr, vc, ve, vs, kc=kc)
    return c


def componente(c):
    """Grupo de cada cruce dentro de su celda: los cruces que comparten una cuenta (a o b) van juntos; sin las
    columnas de cuentas, la celda entera es un solo grupo."""
    if "codigo" not in c or "monto_de" not in c:
        return pd.Series(0, index=c.index)
    padre = {}

    def raiz(x):
        while padre.setdefault(x, x) != x:
            padre[x] = padre[padre[x]]
            x = padre[x]
        return x

    celda = list(zip(c["rut"], c["anio"], c["estado"], c["columna"]))
    for kk, a, b in zip(celda, c["codigo"], c["monto_de"]):
        ra, rb = raiz((kk, a)), raiz((kk, b))
        if ra != rb:
            padre[rb] = ra
    ids = {}
    return pd.Series([ids.setdefault(raiz((kk, a)), len(ids)) for kk, a in zip(celda, c["codigo"])], index=c.index)


def pdf_vecino_cero(c):
    """El voto del PDF vecino descansa en una cuenta vacia: el PDF del anio vecino no trae nada en a (igual que el
    XML de t). Dice que el vecino la presenta en otra cuenta, no que el PDF de t la cruzo."""
    xa = pd.to_numeric(c["xml_a"], errors="coerce") if "xml_a" in c else pd.Series(0.0, index=c.index)
    return c["voto_pdf_vecino"].astype(bool) & (xa.fillna(0).abs() <= TOL)


def testigos(c, k, vn, cero=None, vr=None, vc=None, ve=None, vs=None, kc=None):
    """Que testigos votan en la celda, por lado: "XML:identidad+nota PDF:pdf_vecino" (para revisar y para
    separar las celdas que dependen de un solo testigo)."""
    cero = pd.Series(False, index=c.index) if cero is None else cero
    vr = pd.Series("", index=c.index) if vr is None else vr
    vc = pd.Series("", index=c.index) if vc is None else vc
    ve = pd.Series("", index=c.index) if ve is None else ve
    vs = pd.Series("", index=c.index) if vs is None else vs
    pv = c["voto_pdf_vecino"].astype(bool)
    t = pd.DataFrame({"XML:identidad": c["voto_identidad"] == "XML", "XML:xml_vecino": c["voto_xml_vecino"].astype(bool),
                      "XML:nota": vn == "XML", "XML:referencia": vr == "XML",
                      "XML:criterio": vc == "XML", "XML:efe": ve == "XML", "PDF:identidad": c["voto_identidad"] == "PDF",
                      "PDF:pdf_vecino": pv & ~cero, "PDF:pdf_vecino_cero": pv & cero, "PDF:nota": vn == "PDF",
                      "PDF:referencia": vr == "PDF", "PDF:efe": ve == "PDF",
                      "PDF:signo": vs == "PDF"},
                     index=c.index)
    t = t.groupby(k).transform("any")
    if kc is not None:                                  # el testigo debil, por componente (como en lado_de)
        t["PDF:pdf_vecino_cero"] = (pv & cero).groupby(kc).transform("any")
    out = []
    for fila in t.itertuples(index=False):
        lados = {}
        for col, v in zip(t.columns, fila):
            if v:
                lado, testigo = col.split(":")
                lados.setdefault(lado, []).append(testigo)
        out.append(" ".join(f"{l}:{'+'.join(v)}" for l, v in lados.items()))
    return out


# nota de cada cuenta (titulo de la nota en notas.csv, normalizado en mayusculas sin tildes)
NOTA_DE = [
    (r"ActivosFinancierosAValorRazonable", r"ACTIVOS FINANCIEROS A VALOR RAZONABLE"),
    (r"PasivosFinancierosAValorRazonable", r"PASIVOS FINANCIEROS A VALOR RAZONABLE"),
    (r"ActivosFinancierosACostoAmortizado", r"COSTO AMORTIZADO"),
    (r"(?:CuentasPorCobrar|CuentasPorAPagar)AIntermediarios", r"INTERMEDIARIOS"),
    (r"OtrasCuentasPorCobrar|OtrosDocumentosYCuentasPorPagar", r"OTRAS CUENTAS POR COBRAR|OTROS DOCUMENTOS"),
    (r"OtrosActivos|OtrosPasivos", r"OTROS ACTIVOS|OTROS PASIVOS"),
    (r"RescatesPorPagar", r"RESCATES POR PAGAR"),
    (r"RemuneracionesSociedadAdministradora|ComisionDeAdministracion", r"REMUNERACION|PARTES RELACIONADAS"),
    (r"EfectivoYEfectivoEquivalente", r"EFECTIVO Y EFECTIVO EQUIVALENTE"),
    (r"InteresesYReajustes", r"INTERESES Y REAJUSTES"),
    (r"Dividendos", r"DIVIDENDO"),
    (r"OtrosGastosDeOperacion", r"OTROS GASTOS"),
    (r"HonorariosPorCustodia", r"CUSTODIA|GASTOS DE ADMINISTRACION|OTROS GASTOS"),
]
MIN_NOTA = 1000         # una cifra chica aparece por azar en cualquier nota


def norm_titulo(t):
    import unicodedata
    t = unicodedata.normalize("NFKD", str(t).upper())
    return "".join(ch for ch in t if not unicodedata.combining(ch))


def notas_de(codigo, notas_fa):
    """[(pagina, texto)] de las notas cuyo titulo corresponde a la cuenta (vacia si la cuenta no tiene nota).
    notas_fa: [(titulo, texto)] o [(titulo, texto, pagina)]."""
    for rx_cod, rx_tit in NOTA_DE:
        if re.search(rx_cod, str(codigo)):
            return [(x[2] if len(x) > 2 else None, x[1]) for x in notas_fa if re.search(rx_tit, x[0])]
    return []


def esta_en(v, textos):
    """La cifra aparece en el texto (con puntos de miles o sin ellos; no como parte de otra cifra)."""
    n = abs(int(round(v)))
    formas = {f"{n:,}".replace(",", "."), str(n)}
    rx = re.compile(r"(?<![\d.,])(?:" + "|".join(re.escape(f) for f in formas) + r")(?![\d]|[.,]\d)")
    return any(rx.search(t) for t in textos)


def pagina_de(v, notas):
    """Pagina de la primera nota (de [(pagina, texto)]) que trae la cifra."""
    return next((p for p, t in notas if esta_en(v, [t])), None)


def votar_notas(c, notas):
    """Cuarto testigo: la nota de la cuenta. La cifra esta en la nota de a (como la rotula el PDF) y no en la de b:
    el XML la cruzo -> voto XML; en la de b y no en la de a -> voto PDF. Sin nota de alguna de las dos, o en
    ambas, no vota. notas: {(rut, anio): [(titulo normalizado, texto)]}."""
    if c.empty:
        return c
    c = c.copy()
    voto, pag = [], []
    for r in c.itertuples():
        fa = notas.get((r.rut, r.anio))
        na = nb = []
        if fa and not pd.isna(r.pdf) and abs(r.pdf) >= MIN_NOTA:
            na, nb = notas_de(r.codigo, fa), notas_de(r.monto_de, fa)
        if not na or not nb:
            voto.append("")
            pag.append("")
            continue
        ta, tb = [t for _, t in na], [t for _, t in nb]
        ea, eb = esta_en(r.pdf, ta), esta_en(r.pdf, tb)
        # la otra cifra (la que el XML pone en a; en un intercambio, la de b del PDF) en la misma nota: la nota trae
        # las dos cuentas juntas y no distingue
        xa = getattr(r, "xml_a", None)
        otra = xa if xa is not None and not pd.isna(xa) and abs(xa) >= MIN_NOTA else None
        oa, ob = (esta_en(otra, ta), esta_en(otra, tb)) if otra is not None else (False, False)
        voto.append("XML" if ea and not eb and not oa else "PDF" if eb and not ea and not ob else "")
        donde = [f"{l}:p{pagina_de(r.pdf, n)}" for l, e, n in (("a", ea, na), ("b", eb, nb)) if e]
        pag.append(" ".join(donde))
    c["voto_nota"] = voto
    c["pagina_nota"] = pag
    return lado_de(c)


def cargar_notas(claves):
    """{(rut, anio): [(titulo, texto)]} de las notas (03n) de esos fondo-anio."""
    ruta_t, ruta_i = P / "notas_texto.parquet", P / "notas.csv"
    if not ruta_t.exists() or not ruta_i.exists():
        return {}
    ruts = sorted({r for r, _ in claves})
    t = pd.read_parquet(ruta_t, filters=[("rut", "in", ruts)])
    i = pd.read_csv(ruta_i, dtype={"rut": str}, usecols=["rut", "anio", "n", "titulo", "pagina"])
    t = t.merge(i, on=["rut", "anio", "n"])
    t = t[[(r, a) in claves for r, a in zip(t["rut"], t["anio"])]]
    out = {}
    for (r, a), g in t.groupby(["rut", "anio"]):
        out[(r, a)] = [(norm_titulo(x), y, p, n) for x, y, p, n in zip(g["titulo"], g["texto"], g["pagina"], g["n"])]
    return out


# ---- referencia de nota: el numero que el propio estado imprime junto a la linea ("Nota N°") ----
# "10a", "11(a)", "(12a)": la nota con su letra de subnota (revision 2026-12-04: 3 de 8 lineas que "no citaban"
# su nota la citaban asi)
RE_TOK_REF = re.compile(r"^\(?\d{1,2}\)?[,;]?$|^[-–y,]$|^\(?\d{1,2}\s*[-–]\s*\d{1,2}\)?$|^\d{1,2}[-–]$"
                        r"|^\(?\d{1,2}\s?\(?[a-z]\)?\)?[,;]?$")


def numeros_ref(texto):
    """'6-8' -> [6, 7, 8]; '8- 13' -> [8, 13]; '10' -> [10]; '6 y 11' -> [6, 11]; '1,6' -> [16].

    Dos digitos sueltos pegados por una coma ('1,6', '2,0') son el numero de dos cifras partido por el
    lector, o la subnota '12.1' leida a medias: revision 2026-12-01, 8 de 8 eran las notas 11, 12, 16 y 20."""
    if re.fullmatch(r"\s*\(?\d[,.]\d\)?\s*", texto):
        return [int(re.sub(r"\D", "", texto))]
    ns = [int(x) for x in re.findall(r"\d{1,2}", texto)]
    if len(ns) == 2 and re.search(r"\d\s*[-–]\s*\d", texto) and 0 < ns[1] - ns[0] <= 3:
        return list(range(ns[0], ns[1] + 1))
    return ns


def ref_de_linea(pagina, monto):
    """Numeros de nota impresos en la fila de la pagina que trae el monto: palabras cortas entre la glosa y
    la primera columna de montos (a la derecha del 35% del ancho). [] si no se encuentra la fila."""
    if not pagina or monto is None or pd.isna(monto) or abs(monto) < 100:
        return []
    forma = f"{abs(int(round(monto))):,}".replace(",", ".")
    pal = pagina["palabras"]
    filas = [w for w in pal if re.sub(r"[()\s−–—-]", "", str(w[0])) == forma]
    for w in filas:
        fila = [o for o in pal if abs(o[3] - w[3]) <= 3]
        montos = [o for o in fila if re.search(r"\d\.\d{3}|\d{3,}", str(o[0]))]
        borde = min(o[1] for o in montos) if montos else w[1]
        toks = sorted([o for o in fila if pagina.get("ancho", 600) * 0.35 < o[1] < borde - 5
                       and RE_TOK_REF.match(str(o[0]).strip())], key=lambda o: o[1])
        if toks:
            # digitos de un mismo numero vienen como palabras separadas ("1" "0", "1," "5"): se pegan si casi no
            # hay espacio entre ellas (revision 2026-12-01: "1,0", "1,5", "2,0" eran las notas 10, 15 y 20)
            txt = str(toks[0][0])
            for a_, b_ in zip(toks, toks[1:]):
                txt += ("" if b_[1] - a_[2] < 1.5 else " ") + str(b_[0])
            return numeros_ref(txt)
    return []


def votar_referencia(c, notas, refs):
    """Quinto testigo: la nota que la propia linea del PDF cita. refs: {indice de c: [numeros]}. Si la nota
    citada es la de la cuenta a (su titulo) y trae la cifra, la linea del PDF esta respaldada -> voto XML. Si la
    nota citada es la de la cuenta b, la linea rotula a pero remite a la nota de b -> voto PDF, y es tambien
    una referencia incoherente del PDF (la glosa y su nota no hablan de la misma cuenta)."""
    if c.empty:
        return c
    c = c.copy()
    voto, ref, txt = [], [], []
    for i, r in zip(c.index, c.itertuples()):
        ns = refs.get(i, [])
        fa = notas.get((r.rut, r.anio)) or []
        citadas = [x for x in fa if len(x) > 3 and x[3] in ns]
        if not ns or not citadas:
            voto.append("")
            ref.append("" if not ns else "sin_nota")
            txt.append(",".join(map(str, ns)))
            continue
        de = lambda cod: {x[0] for x in notas_de_titulos(cod, citadas)}
        ta, tb = de(r.codigo), de(r.monto_de)
        cifra = not pd.isna(r.pdf) and abs(r.pdf) >= MIN_NOTA and esta_en(r.pdf, [x[1] for x in citadas])
        xa = getattr(r, "xml_a", None)
        if (xa is not None and not pd.isna(xa) and abs(xa) >= MIN_NOTA and cifra
                and esta_en(xa, [x[1] for x in citadas])):
            # intercambio: la nota citada trae las dos cifras (una nota para las dos cuentas): no distingue
            voto.append("")
            ref.append("dos_cifras")
            txt.append(",".join(map(str, ns)) + ": " + " | ".join(x[0][:40] for x in citadas))
            continue
        if ta and not tb:
            v, k = ("XML" if cifra else ""), "cuenta_a" + ("+cifra" if cifra else "")
        elif tb and not ta:
            v, k = "PDF", "cuenta_b" + ("+cifra" if cifra else "")
        else:
            v, k = "", "ambas" if ta and tb else "otra"
        voto.append(v)
        ref.append(k)
        txt.append(",".join(map(str, ns)) + ": " + " | ".join(x[0][:40] for x in citadas))
    c["voto_ref"], c["ref_nota"], c["ref_detalle"] = voto, ref, txt
    return lado_de(c)


def notas_de_titulos(codigo, notas_fa):
    """Las notas de notas_fa cuyo titulo corresponde a la cuenta (NOTA_DE)."""
    for rx_cod, rx_tit in NOTA_DE:
        if re.search(rx_cod, str(codigo)):
            return [x for x in notas_fa if re.search(rx_tit, x[0])]
    return []


def leer_refs(c):
    """{indice de c: numeros de nota de la linea} leyendo las coordenadas (03a) de la pagina de cada cruce."""
    from comun.lector_espacial import cargar_coords
    res = P / "cruce_resumen.csv"
    if c.empty or not res.exists():
        return {}
    pdfs = pd.read_csv(res, dtype={"rut": str}, usecols=["rut", "anio", "pdf"])
    pdfs = {(r, int(a)): f for r, a, f in zip(pdfs["rut"], pdfs["anio"], pdfs["pdf"]) if isinstance(f, str)}
    out = {}
    for (rut, anio), g in c.groupby(["rut", "anio"]):
        nombre = pdfs.get((rut, int(anio)))
        co = cargar_coords(rut, anio, nombre) if nombre else None
        if not co:
            continue
        for i, r in g.iterrows():
            if pd.isna(r.get("pagina")):
                continue
            pg = co["paginas"].get(str(int(r["pagina"])))
            ns = ref_de_linea(pg, r["pdf"])
            if ns:
                out[i] = ns
    return out


def por_glosa(c, ruta=P / "formato.csv"):
    """lado glosa_contradictoria: la cuenta a o b con glosa contradictoria (03h) en t o en el anio vecino."""
    if c.empty or not ruta.exists():
        return c
    f = pd.read_csv(ruta, dtype={"rut": str, "codigo": str}, usecols=["rut", "anio", "estado", "codigo", "tipo"])
    g = set(map(tuple, f[f["tipo"] == "glosa_contradictoria"][["rut", "anio", "estado", "codigo"]].values))
    d = c["columna"].map(lambda x: VECINO[x][0])
    hit = [any(k in g for k in ((r, y, e, a), (r, y + dd, e, a), (r, y, e, b)))
           for r, y, e, a, b, dd in zip(c["rut"], c["anio"], c["estado"], c["codigo"], c["monto_de"], d)]
    k = [c["rut"], c["anio"], c["estado"], c["columna"]]
    hit = pd.Series(hit, index=c.index).groupby(k).transform("any")
    c.loc[hit, "lado"] = "glosa_contradictoria"
    return c


CA_CUENTAS = ("ActivosFinancierosACostoAmortizado", "DiferenciasDeCambioNetasSobreActivosFinancierosACostoAmortizado")
VR_CUENTAS = ("ActivosFinancierosAValorRazonable", "CambiosNetosEnValorRazonable")


def votar_criterio(c, tipo_fondo):
    """Sexto testigo, el criterio de valorizacion del fondo: un fondo tipo 1 (03k) lleva la cartera a costo
    amortizado (TIR de compra, Circular 1990). Si el PDF rotula la cifra en una cuenta de costo amortizado y el XML
    la pone en una de valor razonable, el XML no sigue el criterio del fondo -> voto XML. Revision 2026-11-28: 16
    de 16 cruces costo amortizado / valor razonable de fondos tipo 1 confirmados como error del XML (ESF y nota a
    costo amortizado)."""
    if c.empty:
        return c
    c = c.copy()
    es = lambda x, cuentas: any(str(x).startswith(k) for k in cuentas)
    c["voto_criterio"] = ["XML" if tipo_fondo.get((r, a)) == 1 and es(ca, CA_CUENTAS) and es(vr, VR_CUENTAS) else ""
                          for r, a, ca, vr in zip(c["rut"], c["anio"], c["codigo"], c["monto_de"])]
    return lado_de(c)


SALIDA_EFE = ("OtrosGastosDeOperacionPagados", "MontosPagadosASociedadAdministradoraEIntermediarios")
ENTRADA_EFE = ("OtrosIngresosDeOperacion", "MontosRecibidosDeSociedadAdministradoraEIntermediarios")


def votar_signo(c):
    """Octavo testigo, el signo: en el EFE una cifra positiva (entrada) en una linea de salida ("otros gastos de
    operacion pagados", "montos pagados a la sociedad administradora") que el XML pone en la entrada equivalente,
    o negativa en una de entrada que el XML pone en la salida: el PDF imprime la cifra en la linea que no le
    corresponde -> PDF. Revision de hallazgos (2026-11-30): 5 de 5 ("PDF muestra el monto en positivo en una
    glosa de pagados")."""
    if c.empty:
        return c
    c = c.copy()
    # una pagina OCR pierde los parentesis ("(1.889.229)|"): ahi el signo no es testigo
    ocr = c["ocr"].fillna(False).astype(bool) if "ocr" in c else pd.Series(False, index=c.index)
    sal = lambda x: str(x) in SALIDA_EFE
    ent = lambda x: str(x) in ENTRADA_EFE
    c["voto_signo"] = ["PDF" if e == "EFE" and not o and not pd.isna(v)
                       and ((sal(a) and v > 0 and ent(b)) or (ent(a) and v < 0 and sal(b)))
                       else "" for e, a, b, v, o in zip(c["estado"], c["codigo"], c["monto_de"], c["pdf"], ocr)]
    return lado_de(c)


DIF_EFECTIVO = ("DiferenciasDeCambioNetasSobreEfectivoYEfectivoEquivalente",
                "AjustesPorDiferenciasDeCambioNoRealizadasSobreEfectivoYEfectivoEquivalente")


def votar_efe(c, vx, vp, canon=None):
    """Septimo testigo, el EFE: la diferencia de cambio sobre el efectivo va tambien en el EFE como partida de
    conciliacion (NIC 7.28). En un cruce del ERI donde una de las dos cuentas es esa diferencia de cambio, si el
    EFE (del XML o del PDF, misma columna) trae la cifra en su linea de diferencia de cambio, la cifra es
    diferencia de cambio sobre el efectivo: vota por el lado que la rotula asi. Revision 2026-11-30: un ERI con
    "Diferencias de cambio netas sobre efectivo" 354 que el XML pone en otros."""
    if c.empty:
        return c
    c = c.copy()
    canon = canon or {}
    voto = []
    for r in c.itertuples():
        a_dif, b_dif = str(r.codigo) == DIF_EFECTIVO[0], str(r.monto_de) == DIF_EFECTIVO[0]
        if r.estado != "ERI" or a_dif == b_dif or pd.isna(r.pdf) or abs(r.pdf) <= MIN_MONTO:
            voto.append("")
            continue
        ctx = "PeriodoActual" if r.columna == "actual" else "PeriodoAnterior"
        efe = [vx.get((r.rut, r.anio, ctx, "EFE", canon.get(k, k))) for k in DIF_EFECTIVO] + \
              [vp.get((r.rut, r.anio, ctx, "EFE", k)) for k in DIF_EFECTIVO]
        en_efe = any(v is not None and not pd.isna(v) and cerca(abs(v), abs(r.pdf)) for v in efe)
        voto.append(("XML" if a_dif else "PDF") if en_efe else "")
    c["voto_efe"] = voto
    return lado_de(c)


FUERTES = r"nota|referencia|efe|criterio"

# Conceptos del PDF sin cuenta en el XML de la CMF (codigos.csv oficial): el emparejador los lleva a la cuenta mas
# parecida y el XML los informa, forzado, en otra. "Liquidacion de instrumentos financieros" (no derivados): el
# modelo del EFE solo tiene "Liquidacion de instrumentos financieros derivados" (revision 2026-11-30: presentacion
# por fuerza mayor, no error). {codigo del PDF: palabra que la glosa debe traer para ser de esa cuenta}
SIN_CUENTA_XML = {"LiquidacionDeInstrumentosFinancierosDerivados": "deriv"}


def por_sin_cuenta(c):
    """lado sin_cuenta_xml: la glosa del PDF es un concepto que el modelo del XML no tiene (SIN_CUENTA_XML)."""
    if c.empty or "glosa_pdf" not in c:
        return c
    g = c["glosa_pdf"].fillna("").astype(str).str.lower()
    hit = pd.Series([a in SIN_CUENTA_XML and SIN_CUENTA_XML[a] not in t and t.strip() != ""
                     for a, t in zip(c["codigo"], g)], index=c.index)
    k = [c["rut"], c["anio"], c["estado"], c["columna"]]
    hit = hit.groupby(k).transform("any") & ~c["lado"].isin(["glosa_contradictoria", "medicion"])
    c.loc[hit, "lado"] = "sin_cuenta_xml"
    return c


def por_ocr(c):
    """lado lectura_ocr: celda leida por OCR sin un testigo que no dependa de la lectura (nota, referencia, EFE,
    criterio). El OCR de paginas escaneadas con bordes pierde glosas ("Intereses y reajustes" leido "ARES") y la
    cifra huerfana se pega a la glosa vecina: el cruce es de nuestra lectura (revision de
    hallazgos 2026-11-30)."""
    if c.empty or "ocr" not in c:
        return c
    k = [c["rut"], c["anio"], c["estado"], c["columna"]]
    ocr = c["ocr"].fillna(False).astype(bool).groupby(k).transform("any")
    fuerte = c["testigos"].fillna("").astype(str).str.contains(FUERTES).groupby(k).transform("any")
    c.loc[ocr & ~fuerte & c["lado"].isin(["PDF", "persistente", "sin_testigo", "contradictorio"]), "lado"] = "lectura_ocr"
    return c


def por_medicion(c, ruta=P / "medicion.csv"):
    """lado medicion: cruce costo amortizado / valor razonable del ESF en una columna donde el 03l ve el PDF
    incoherente (ESF a costo amortizado, ERI con cambios en valor razonable) y el XML no: el XML siguio lo que
    mide el ERI, no lo que rotula el ESF. No es la cuenta cruzada del XML; va al hallazgo del 03l."""
    if c.empty or not ruta.exists():
        return c
    m = pd.read_csv(ruta, dtype={"rut": str})
    if "tipo" in m:      # el ajuste a mercado de la Circular 1990 no es incoherencia: el PDF esta bien rotulado
        m = m[m["tipo"] == "medicion_incoherente"]
    pdf = set(zip(*[m.loc[m["documento"] == "PDF", k] for k in ("rut", "anio", "columna")]))
    ca, vr = "ActivosFinancierosACostoAmortizado", "ActivosFinancierosAValorRazonable"
    par = (c["estado"] == "ESF") & pd.Series([(str(a).startswith(ca) and str(b).startswith(vr))
                                              or (str(a).startswith(vr) and str(b).startswith(ca))
                                              for a, b in zip(c["codigo"], c["monto_de"])], index=c.index)
    hit = par & pd.Series([(r, a, col) in pdf for r, a, col in zip(c["rut"], c["anio"], c["columna"])], index=c.index)
    k = [c["rut"], c["anio"], c["estado"], c["columna"]]
    hit = pd.Series(hit, index=c.index).groupby(k).transform("any")
    c.loc[hit & c["lado"].isin(["XML", "contradictorio", "sin_testigo", "persistente"]), "lado"] = "medicion"
    return c


def patron_agf(c, enc):
    """Cuantos fondos de la misma AGF tienen el mismo cruce (el mismo par de cuentas, en cualquier orden,
    misma columna) el mismo anio. Un cruce que se repite en varios fondos de una AGF el mismo anio es un
    patron de la AGF: un cambio de criterio de clasificacion o un error sistematico de su generador de XML
    (revision v2: "valor razonable / costo amortizado podria ser cambio de criterio"); uno suelto, del fondo."""
    if c.empty:
        return c.assign(rut_agf=pd.Series(dtype=str), agf_fondos_mismo_cruce=pd.Series(dtype=int),
                        agf_fondos_anio=pd.Series(dtype=int))
    e = enc[enc["es_ultimo_envio"]].drop_duplicates(["rut", "anio"])
    agf = dict(zip(zip(e["rut"], e["anio"]), e["rut_agf"].astype(str)))
    c = c.copy()
    c["rut_agf"] = [agf.get((r, a), "") for r, a in zip(c["rut"], c["anio"])]
    c["par"] = ["|".join(sorted((a, b))) for a, b in zip(c["codigo"], c["monto_de"])]
    k = ["rut_agf", "anio", "estado", "columna", "par"]
    c["agf_fondos_mismo_cruce"] = c.groupby(k)["rut"].transform("nunique")
    n = e.groupby(["rut_agf", "anio"])["rut"].nunique()
    c["agf_fondos_anio"] = [int(n.get((g, a), 0)) for g, a in zip(c["rut_agf"], c["anio"])]
    return c.drop(columns="par")


def main():
    _, canon = _catalogo()
    x, vx = valores_xml(hechos.xml(), canon)
    p = hechos.pdf()
    p["codigo"] = p["codigo"].map(lambda c: canon.get(c, c) if isinstance(c, str) else c)
    p = valores_pdf(p)
    vp = p.set_index(["rut", "anio", "contexto", "estado", "codigo"])["valor"].to_dict()
    r = pd.read_csv(P / "renglones_pdf.csv", dtype={"rut": str, "codigo": str}, low_memory=False,
                    usecols=lambda c: c in {"rut", "anio", "estado", "codigo", "monto_de_vecino"})
    corr = r[r.get("monto_de_vecino", pd.Series(False, index=r.index)).fillna(False).astype(bool)]
    corridos = set(zip(corr["rut"], corr["anio"], corr["estado"], corr["codigo"]))
    if (P / "formato.csv").exists():        # el monto desalineado en una columna (03h) tampoco es cruce
        f = pd.read_csv(P / "formato.csv", dtype={"rut": str, "codigo": str}, usecols=["rut", "anio", "estado",
                                                                                         "codigo", "tipo"])
        f = f[f["tipo"] == "monto_desalineado_columna"]
        corridos |= set(zip(f["rut"], f["anio"], f["estado"], f["codigo"]))
    corridos = frozenset(corridos)
    m = cruzados(p, x, vx, corridos, _totales())
    c = votar(m, x, vx, vp)
    notas = cargar_notas(set(zip(c["rut"], c["anio"])))
    c = votar_notas(c, notas)
    c = votar_referencia(c, notas, leer_refs(c))
    tf = P / "tipo_fondo.csv"
    tf = pd.read_csv(tf, dtype={"rut": str}) if tf.exists() else pd.DataFrame(columns=["rut", "anio", "tipo"])
    c = votar_criterio(c, {(r, a): int(t) for r, a, t in zip(tf["rut"], tf["anio"], tf["tipo"]) if not pd.isna(t)})
    c = votar_signo(votar_efe(c, vx, vp, canon))
    c = por_sin_cuenta(por_ocr(por_medicion(por_glosa(c))))
    enc = pd.read_csv(P / "encabezados.csv", dtype={"rut": str, "rut_agf": str},
                      usecols=["rut", "anio", "rut_agf", "es_ultimo_envio"])
    c = patron_agf(c, enc)
    c.to_csv(P / "cruces.csv", index=False, encoding="utf-8-sig")

    pd.set_option("display.width", 230)
    print(f"cruces (cuenta x columna): {len(c)} en {c[['rut', 'anio']].drop_duplicates().shape[0]} fondo-anio "
          f"({c['tipo'].value_counts().to_dict()})")
    celdas = c.drop_duplicates(["rut", "anio", "estado", "columna"])
    print("\nlado por celda (fondo, anio, estado, columna):")
    print(pd.crosstab(celdas["lado"], celdas["anios_mismo_cruce"] >= SISTEMATICO,
                      margins=True).rename(columns={False: "puntual", True: "sistematico"}).to_string())
    print("\ntestigos (cuenta x columna): identidad x vecinos")
    print(pd.crosstab(c["voto_identidad"].replace("", "-"),
                      c["voto_xml_vecino"].map({True: "xml_vecino", False: "-"}) + " / "
                      + c["voto_pdf_vecino"].map({True: "pdf_vecino", False: "-"}), margins=True).to_string())
    print("\nvoto de la nota de la cuenta (cuenta x columna):", c["voto_nota"].replace("", "-").value_counts().to_dict())
    print("\ntestigos por celda (lado XML, PDF y contradictorio):")
    print(celdas[celdas["lado"].isin(["XML", "PDF", "contradictorio"])].groupby(["lado", "testigos"]).size()
          .rename("celdas").to_string())
    cer = c[pdf_vecino_cero(c)]
    movio = [cerca(b, p) for b, p in zip(cer["pdf_vecino_b"], cer["pdf"])]
    print(f"voto del PDF vecino con la cuenta a vacia: {len(cer)} cuentas; el vecino trae la cifra en b (la "
          f"reclasifico): {sum(movio)}; no la trae: {len(cer) - sum(movio)}")
    print("\nreferencia de nota de la linea del PDF (cuenta x columna):",
          c["ref_nota"].replace("", "sin_referencia").value_counts().to_dict())
    print("  voto:", c["voto_ref"].replace("", "-").value_counts().to_dict())
    print("  voto de la nota por titulo (filas) x por referencia (columnas):")
    print(pd.crosstab(c["voto_nota"].replace("", "-"), c["voto_ref"].replace("", "-")).to_string())
    inc = c[c["ref_nota"].str.startswith("cuenta_b")]
    print(f"  la linea remite a la nota de la otra cuenta (referencia incoherente del PDF): {len(inc)} cuentas en "
          f"{inc[['rut', 'anio']].drop_duplicates().shape[0]} fondo-anio")
    print("voto del EFE (la diferencia de cambio sobre el efectivo esta tambien en el EFE):",
          c["voto_efe"].replace("", "-").value_counts().to_dict())
    print("voto del signo (EFE: entrada en una linea de salida o al reves):",
          int((c["voto_signo"] == "PDF").sum()), "cuentas")
    print("celdas OCR sin testigo fuera de la lectura (lado lectura_ocr, no son caso):",
          int((celdas["lado"] == "lectura_ocr").sum()))
    print("celdas con un concepto del PDF sin cuenta en el XML (lado sin_cuenta_xml):",
          int((celdas["lado"] == "sin_cuenta_xml").sum()))
    print("voto del criterio (fondo tipo 1, el PDF a costo amortizado y el XML a valor razonable):",
          int((c["voto_criterio"] == "XML").sum()), "cuentas")
    rec = celdas[(celdas["lado"] == "XML") & celdas["testigos"].str.contains("pdf_vecino_cero")]
    print(f"del lado XML con el PDF vecino reclasificado (cuenta a vacia en el vecino; la cara y la nota de t la "
          f"traen en a): {len(rec)}")
    solo_nota = celdas[(celdas["lado"] == "XML") & celdas["testigos"].str.match(r"XML:nota(?:\s|$)")]
    print(f"del lado XML solo por la nota: {len(solo_nota)} de {int((celdas['lado'] == 'XML').sum())}; "
          f"la nota contradice a otro testigo en "
          f"{int(((celdas['lado'] == 'contradictorio') & celdas['testigos'].str.contains('nota')).sum())} celdas")
    print("\nestado x lado (celdas):")
    print(pd.crosstab(celdas["estado"], celdas["lado"], margins=True).to_string())
    corto = lambda s: str(s)[:34]
    ver = c.assign(codigo=c["codigo"].map(corto), monto_de=c["monto_de"].map(corto))
    cols = ["rut", "anio", "estado", "columna", "codigo", "monto_de", "pdf", "xml_a", "fallas_xml", "fallas_pdf",
            "xml_vecino", "pdf_vecino", "anios_mismo_cruce", "lado", "testigos", "pagina_nota"]
    for lado in ("XML", "contradictorio"):
        x_ = ver[ver["lado"] == lado]
        print(f"\nlado {lado} (muestra, {x_[['rut', 'anio', 'estado', 'columna']].drop_duplicates().shape[0]} celdas):")
        print(x_.drop_duplicates(["rut", "anio", "estado", "columna"]).sample(min(15, len(x_.drop_duplicates(
            ["rut", "anio", "estado", "columna"]))), random_state=1).sort_values(["rut", "anio"])[cols]
              .to_string(index=False))
    # patron por AGF y anio: el mismo par de cuentas cruzado en 3 o mas fondos de la AGF el mismo anio
    from config import nombres_agf
    nom = nombres_agf()
    pat = c[c["agf_fondos_mismo_cruce"] >= 3].copy()
    pat["par"] = [" / ".join(sorted((corto(a), corto(b)))) for a, b in zip(pat["codigo"], pat["monto_de"])]
    g = (pat.groupby(["rut_agf", "anio", "estado", "columna", "par"])
            .agg(fondos=("rut", "nunique"), de=("agf_fondos_anio", "first"),
                 lados=("lado", lambda x: ",".join(f"{k}:{v}" for k, v in x.value_counts().items())))
            .reset_index().sort_values(["fondos"], ascending=False))
    g["agf"] = g["rut_agf"].map(lambda r: str(nom.get(r, r))[:28])
    celdas_pat = pat.drop_duplicates(["rut", "anio", "estado", "columna"])
    xml_pat = int((celdas_pat["lado"] == "XML").sum())
    print(f"\npatron por AGF y anio (mismo par cruzado en >= 3 fondos de la AGF el mismo anio): {len(g)} grupos, "
          f"{len(celdas_pat)} celdas; del lado XML {xml_pat} de {int((celdas.lado == 'XML').sum())}")
    if len(g):
        print(g[["agf", "anio", "estado", "columna", "par", "fondos", "de", "lados"]].head(25).to_string(index=False))
    args = sys.argv[1:]
    pedidos = list(zip(args[0::2], map(int, args[1::2]))) + [(a, b) for a, b, _ in casos_conocidos("03j")]
    if pedidos:
        print("\nfondo-anio pedidos:")
        for rut, anio in pedidos:
            x_ = ver[(ver["rut"] == rut) & (ver["anio"] == anio)]
            print(f"  {rut} {anio}:" + (" sin cruce" if x_.empty else ""))
            if len(x_):
                print(x_[cols[2:]].to_string(index=False))
    print(f"\nsalida: {P / 'cruces.csv'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""
04c - Conteo unico de casos: cada error (o inconsistencia de presentacion) cuenta una vez,
aunque lo marquen varias etapas y varias lineas. Diseno: verificacion/diseno_casos_unicos.md.

Unidad: la CELDA donde esta impresa la cifra: rut, anio_doc (anio del documento), documento
(PDF / XML), columna (actual / anterior). La columna "anterior" del PDF de t+1 y el comparativo
que mira el 03e para t son la misma celda.

Senales (esquema comun: fuente, rut, anio_doc, documento, columna, estado, linea, dif, clase):
  03b   estructura_efe_no_suma.csv   subtotal que no suma sus lineas (PDF)
  03b   estructura_efe.csv           subtotal que suma pero difiere del XML: documento sin resolver
  03c   identidades_no_cuadra.csv    identidad rota; el termino distinto del XML es la linea
  03d   ecp_no_cuadra.csv            celdas del ECP; rotulo incorrecto = un caso por fondo-anio
  03d   ecp_bloques.csv              glosa con el anio desactualizado (presentacion)
  04b   casos_senales.csv            las 12 lineas con sus cuatro versiones (patron -> celda)
  07    identidades_xml.csv          identidad rota dentro del XML (falla_grande)
  lector renglones_pdf.csv (03b)     titulo de otro estado sobre la pagina (presentacion)
  03h   formato.csv                  glosa de otra cuenta, montos impresos una linea corridos, estado
                                     impreso dos veces (presentacion, un caso por fondo-anio y tipo)
  03i   testigo_cmf.csv              el envio diario de la AGF a la CMF al 31-dic (activo neto y total del
                                     ESF): arbitro entre PDF y XML; activo neto de los EEFF distinto del envio
  03j   cruces.csv                   cifra que el PDF rotula como una cuenta y el XML pone en otra: del
                                     lado del XML (los documentos del anio vecino siguen al PDF) es error
                                     del XML; del PDF o persistente, presentacion; el resto, revisar
  03f   documento_periodo.csv        el XML (o el PDF) no es el documento de ese fondo-anio: un caso
                                     por fondo-anio que absorbe las senales que comparan PDF con XML
Clase: error / presentacion forman casos; lectura, inmaterial y revisar quedan como contexto.

Caso: senales del mismo rut, anio_doc, documento y columna con la misma |dif| (+-2). Senales sin
documento resuelto (03b distinto del XML) se pegan a un caso de la misma celda y |dif|; si no
hay, quedan como caso "revisar" fuera del conteo de errores.

Contexto (no forma casos; se reporta): candidatos del 04 (fondo-anio) y comparativos del XML
modificados del 07 sin pareja en el 04b.

Lee:      las salidas de 03b (y sus renglones), 03c, 03d, 03f, 03g, 04, 04b y 07 en data/procesado
          encabezados.csv (moneda: umbral de materialidad), notas_texto.parquet (03n: fusiones contadas en las notas)
Escribe:  data/procesado/casos_unicos.csv, casos_unicos_senales.csv
"""
import re
import sys

import pandas as pd

from config import CMF_HOME, casos_conocidos, fusiones, umbral_materialidad
from comun.presentacion import mecanismo

P = CMF_HOME / "procesado"
TOL = 2
ESTADO = {"total_activo": "ESF", "total_pasivo": "ESF", "activo_neto": "ESF", "efectivo": "ESF",
          "total_ingresos": "ERI", "total_gastos": "ERI", "utilidad_operacion": "ERI",
          "resultado_eri": "ERI", "resultado_eri_despues": "ERI",
          "operacion": "EFE", "financiamiento": "EFE", "saldo_final": "EFE",
          "aumento_neto": "EFE", "evolucion_efectivo": "EFE"}       # identidades del EFE (03b)
TOTAL = {"activo_neto", "resultado_eri", "resultado_eri_despues", "saldo_final", "total_activo", "total_pasivo",
         "evolucion_efectivo"}
NIVEL = {"documento": -1, "linea": 0, "subtotal": 1, "total": 2, "identidad": 3}
# Materialidad (D-CU42): una sola regla para las fuentes con diferencia numerica. Hasta v2.7 la aplicaban el 04,
# el 03b y el 03c; la continuidad del 07 y las celdas del ECP (03d) no, y la tanda 1 de precision encontro
# errores reales de 2, 3 y 14 M$ contados como error. Bajo el umbral de la moneda la senal es "inmaterial".
FUENTES_CUANT = {"03b", "03c", "03d", "07", "04b"}
# Fusion revelada en las notas (D-CU42): la palabra, un verbo de hecho ocurrido y el anio del informe en la misma
# ventana. Sin el verbo, el texto del reglamento ("no se cobra remuneracion frente a una fusion o division") se
# tomaba como fusion: 375 fondo-anio en la primera corrida.
RE_FUSION = re.compile(r"fusi[oó]n|fusiona|absor[bv]i|absorci[oó]n|absorbente", re.I)   # "absorvio" en un PDF real
RE_HECHO = re.compile(r"absor[bv]i[oó]|absorbe\b|fusion[oó]|fusionaron|materializ|perfeccion|absorbente|absorbido|"
                      r"se\s+incorpor", re.I)
VENTANA_FUSION = 250
# Glosa de otra cuenta, montos impresos una linea corridos y estado impreso dos veces: los decide el 03h
# (formato.csv). Hasta v1 la glosa de otra cuenta se filtraba con una lista de pares revisados (PARES_GLOSA,
# muestra 2026-11-12); el 03h la reemplaza con una regla general: la glosa es casi la oficial de la otra cuenta
# y dice la palabra que la distingue de la propia ("antes"/"despues", "financiamiento"/"operacion").
# Monto en otra linea (monto_desalineado, completo o en una columna): error del PDF de UBICACION, no
# presentacion (revision 2026-11-26): la cifra esta bien y los totales cuadran, pero dos lineas del estado
# informan un monto que no es el suyo (un ERI con el "antes de distribucion" en la linea de distribucion; un ERI
# 2022 con la utilidad antes de impuestos en "Impuestos"). Un caso por celda con su monto; subtipo
# "ubicacion" en casos_unicos para separarlo de las cifras mal calculadas.
FORMATO = {"rotulo_otra_cuenta": "glosa_otra_cuenta", "monto_desalineado": "ubicacion/monto_desalineado",
           "monto_desalineado_columna": "ubicacion/monto_desalineado_columna", "monto_sin_glosa": "monto_sin_glosa",
           "pagina_repetida": "pagina_repetida", "glosa_contradictoria": "inconsistencia_presentacion"}
PLANTILLA = ("rotulo|glosa_desactualizada|titulo_otro_estado|glosa_otra_cuenta|pagina_repetida|monto_sin_glosa|"
             "cruce/pdf|cruce/persistente|cruce/sin_cuenta_xml|inconsistencia|medicion|ajuste_mercado|circular1990|referencia_nota|referencia_omitida|nota_cuotas|borrador")


def tipo_plantilla(forma):
    f = str(forma)
    return ("circular1990" if "circular1990" in f else "referencia_nota" if "referencia_nota" in f else
            "referencia_omitida" if "referencia_omitida" in f else
            "nota_cuotas" if "nota_cuotas" in f else "borrador" if "borrador" in f else
            "medicion" if "medicion" in f or "ajuste_mercado" in f else "inconsistencia" if "inconsistencia" in f else "rotulo" if "rotulo" in f else "titulo" if "titulo_otro" in f else
            "glosa_cuenta" if "glosa_otra" in f else "sin_glosa" if "sin_glosa" in f else
            "repetida" if "repetida" in f else "cruce_pdf" if "cruce/pdf" in f else
            "sin_cuenta_xml" if "sin_cuenta_xml" in f else
            "cruce_persistente" if "cruce/persistente" in f else "glosa")


# 03f: tipo -> (documento, clase). Revision: los 6 confirmados a mano (fechas del XML, encabezado del PDF).
DOCUMENTO = {"xml_periodo_desfasado": ("XML", "error"), "xml_no_corresponde": ("XML", "error"),
             "pdf_no_corresponde": ("PDF", "error")}
COLS = ["fuente", "rut", "anio_doc", "documento", "columna", "estado", "linea", "nivel", "dif", "clase",
        "forma", "detalle", "pagina"]


def estado_identidad(nombre):
    """Estado de una identidad del 07 por su nombre ("ECP inicio total...", "total activo - ...")."""
    n = str(nombre).lower()
    for e, rx in (("ECP", r"^ecp|serie"), ("EFE", r"^efe|flujo|saldo final|efectivo"),
                  ("ERI", r"^eri|ingreso|gasto|utilidad|resultado"), ("ESF", r"^esf|activo|pasivo")):
        if pd.notna(nombre) and __import__("re").search(rx, n):
            return e
    return "?"


def dif_xml(texto, defecto):
    """'inicio=16052 | cierre_ant=12605' -> |16052| - |12605|; si no hay dos terminos, defecto."""
    vals = []
    for t in str(texto).split("|"):
        if "=" in t:
            try:
                vals.append(float(t.rsplit("=", 1)[1]))
            except ValueError:
                pass
    return abs(vals[0]) - abs(vals[1]) if len(vals) == 2 else defecto


def nivel(linea):
    if linea in TOTAL:
        return "total"
    if linea in ESTADO:
        return "subtotal"
    return "linea"


def clase_de(c):
    c = str(c)
    if c.startswith("probable_error_rotulo"):
        return "presentacion"
    if c.startswith("probable_error"):
        return "error"
    if "inmaterial" in c:
        return "inmaterial"
    if "lectura" in c:
        return "lectura"
    return "revisar"


def doc_de(c):
    c = str(c)
    return "XML" if c.endswith("_xml") else "PDF+XML" if c.endswith("_ambos") else "PDF"


def senales_04():
    """04 cruce espejo, al detalle: en cada candidato material, cada cifra del XML no encontrada en
    el PDF con un monto huerfano del PDF a <= 1% (y >= 1.000, las reglas de par del 04) es una
    senal PDF/XML: se sabe que difieren, no cual esta mal. Redistribucion entre series: un caso
    por fondo-anio (la diferencia neta es cero)."""
    import importlib
    m04 = importlib.import_module("consolidacion.04_candidatos")
    from comun.secciones import SECCION_DE   # el estado_financiero del 04 es por palabras clave: 13 codigos mal (p.ej. OtrosIngresosDeOperacion -> ERI)
    can = pd.read_csv(P / "candidatos.csv", dtype={"rut": str})
    can = can[can["revision"] != "observacion_inmaterial"][["rut", "anio", "tipo", "subtipo_probable",
                                                             "delta_principal", "moneda"]]
    det = pd.read_csv(P / "cruce_detalle.csv", dtype={"rut": str, "serie": str})
    f = det[det["estado"] == "no_encontrado"].merge(can, on=["rut", "anio"])
    hue = pd.read_csv(P / "cruce_huerfanos.csv", dtype={"rut": str})
    H = {k: sorted(set(g["monto_pdf"].abs())) for k, g in hue.groupby(["rut", "anio"])}
    filas = []
    for r in f.itertuples():
        v, hs = abs(r.valor_xml), H.get((r.rut, r.anio), [])
        if not hs or pd.isna(v) or v < m04.MIN_MONTO_PAR:
            continue
        h = min(hs, key=lambda x: abs(x - v))
        if abs(h - v) > m04.MAX_DIF_RELATIVA_PAR * v:
            continue
        # Solo el par que explica la discrepancia que el 04 ya eligio (delta_principal): los demas
        # pares a <= 1% son coincidencias de montos parecidos (1a corrida: 821 senales, 363 casos solo 04)
        redis = r.tipo == "redistribucion"
        if not redis and abs(abs(h - v) - abs(r.delta_principal)) > TOL:
            continue
        sub = str(r.subtipo_probable)
        clase = ("inmaterial" if abs(h - v) <= umbral_materialidad(r.moneda) or sub == "dif_menor" else
                 "presentacion" if sub in ("agregacion_xml", "rotulo_incorrecto") else "error")
        linea = r.codigo + (f"/{r.serie}" if pd.notna(r.serie) else "")
        filas.append(dict(fuente="04", rut=r.rut, anio_doc=r.anio, documento="PDF/XML",
                          columna={"PeriodoActual": "actual", "PeriodoAnterior": "anterior"}.get(r.contexto, "actual"),
                          estado=SECCION_DE.get(r.codigo) or m04.estado_financiero(r.codigo), linea=linea, nivel="linea", dif=h - v,
                          clase=clase, forma=f"espejo/{r.tipo}/{sub}", detalle=f"xml={r.valor_xml} pdf~{h}",
                          pagina=str(r.paginas).split(",")[0] if pd.notna(r.paginas) else pd.NA))
    out = pd.DataFrame(filas, columns=COLS)
    subtotales = importlib.import_module("validaciones.estructura.03b_estructura").SUBTOTALES
    cods = {c for cfg in subtotales.values() for c in [cfg["codigo"], *cfg["partes"]]}
    cods |= {c + x for c in ECP_COD.values() for x in ("", "PorSerie")}
    arch, v = xml_valores(out, cods)
    return ecp_documento(compensa_subtotal(out, subtotales, arch, v), arch, v)


# Codigos del ECP (total; por serie con sufijo PorSerie)
ECP_COD = dict(
    inicio="ActivoNetoAtribuibleALosParticipesAl01DeEnero", aportes="AportesDeCuotas",
    rescates="RescateDeCuotas", neto="AumentoNetoOriginadoPorTransaccionesDeCuotas",
    despues="AumentoDisminucionDelActivoNetoAtribuibleAParticipesOriginadasPorActividadesDeLaOperacion"
            "DespuesDeDistribucionDeBeneficios",
    cierre="ActivoNetoAtribuibleAParticipesAl31DeDiciembreValorCuota")


def xml_valores(s, cods):
    """XML completo (ultimo envio, como el 03b) de los fondo-anio de s, desde cuentas.csv: el
    cruce_detalle no trae subtotales ni todas las partes. (archivo, columna, codigo, serie|'') -> valor."""
    enc = pd.read_csv(P / "encabezados.csv", dtype={"rut": str})
    enc = enc[enc["es_ultimo_envio"]]
    enc = enc[enc.set_index(["rut", "anio"]).index.isin(list(zip(s["rut"], s["anio_doc"])))]
    arch = dict(zip(zip(enc["rut"], enc["anio"]), enc["archivo"]))
    cta = pd.read_csv(P / "cuentas.csv", usecols=["archivo", "contexto", "codigo", "serie", "valor"],
                      dtype={"serie": str})
    cta = cta[cta["codigo"].isin(cods) & cta["archivo"].isin(set(arch.values()))]
    col = cta["contexto"].map({"PeriodoActual": "actual", "PeriodoAnterior": "anterior"})
    v = dict(zip(zip(cta["archivo"], col, cta["codigo"], cta["serie"].fillna("")), cta["valor"].fillna(0)))
    return arch, v


def nums(texto):
    """'aportes=1500 | rescates=-500 | neto=1000' -> {'aportes': 1500.0, ...}"""
    out = {}
    for t in str(texto).split("|"):
        if "=" in t:
            k, x = t.rsplit("=", 1)
            try:
                out[k.strip()] = float(x)
            except ValueError:
                pass
    return out


def ecp_documento(s, arch, v):
    """Revision 04c (solo 04, 2a muestra): 9 de 10 eran ECP por serie con PDF != XML, sin saber cual
    esta mal. Se resuelve con las identidades de cada documento en esa serie y columna:
      transacciones: aportes + rescates = neto     evolucion: inicio + neto + resultado despues = cierre
    XML: desde cuentas.csv. PDF: la columna del 03d (ecp_chequeos) cuyo detalle contiene el monto
    huerfano del PDF (el 03d nombra las columnas serie_1, serie_2..., no por la serie del XML).
      XML no cuadra, PDF si -> error XML       XML cuadra, PDF no -> error PDF
      ambos cuadran y el neto del PDF = el del XML -> desglose (aportes/rescates compensados)
      resto -> sigue PDF/XML"""
    ch = pd.read_csv(P / "ecp_chequeos.csv", dtype={"rut": str, "detalle": str})
    cont = ch[ch["chequeo"] == "continuidad"]
    cont_de = {k: g for k, g in cont.groupby(["rut", "anio", "columna"])}
    ch = ch[ch["chequeo"].isin(["transacciones", "evolucion"])]
    ch_de = {k: g for k, g in ch.groupby(["rut", "anio", "columna"])}

    def xml_cuadra(a, c, serie):
        x = {k: v.get((a, c, cod + ("PorSerie" if serie else ""), serie)) for k, cod in ECP_COD.items()}
        if any(x[k] is None for k in ("aportes", "rescates", "neto")):
            return None, None, None, None
        ok = abs(abs(x["aportes"]) - abs(x["rescates"]) - x["neto"]) <= TOL   # rescates con o sin signo
        if all(x[k] is not None for k in ("inicio", "despues", "cierre")):
            ok = ok and abs(x["inicio"] + x["neto"] + x["despues"] - x["cierre"]) <= TOL
        return ok, x["neto"], x["cierre"], x["inicio"]

    def pdf_cuadra(rut, anio, c, h):
        g = ch_de.get((rut, anio, c))
        if g is None:
            return None, None, None, None, None
        cols = [k for k, gg in g.groupby("col") if any(abs(abs(n) - h) <= TOL
                for t in gg["pdf"] for n in nums(t).values())]
        if len(cols) != 1:
            return None, None, None, None, None
        gg = g[g["col"] == cols[0]]
        uno = lambda chq, k: next((nums(t).get(k) for t in gg.loc[gg["chequeo"] == chq, "pdf"]), None)
        cg = cont_de.get((rut, anio, c))
        cont_ok = None
        # Continuidad de la serie si el 03d la tiene; si no, la del total (revision: el 03d solo la
        # mide en el total, la marco probable_lectura, pero el inicio del PDF no es el cierre anterior
        # y el XML si: todas las series del PDF arrastran el error)
        for cc in (cols[0], "total"):
            if cg is not None and (cg["col"] == cc).any():
                cont_ok = bool(cg.loc[cg["col"] == cc, "cuadra"].astype(bool).all())
                break
        # Si lo unico que no cuadra es un rotulo (la fila "transacciones" trae el inicio sumado;
        # 3a muestra) el PDF no tiene una cifra mala: es la plantilla -> "rotulo"
        malas = gg.loc[~gg["cuadra"].astype(bool), "clase"].astype(str)
        if len(malas) and malas.str.startswith("probable_error_rotulo").all():
            return "rotulo", None, None, None, cont_ok
        return (bool(gg["cuadra"].astype(bool).all()), uno("transacciones", "neto"),
                uno("evolucion", "cierre"), uno("evolucion", "inicio"), cont_ok)

    m = (s["fuente"] == "04") & (s["clase"] == "error") & (s["estado"] == "ECP")
    res = {}
    for i in s.index[m]:
        r = s.loc[i]
        serie = r["linea"].split("/", 1)[1] if "/" in r["linea"] else ""
        h = nums(str(r["detalle"]).replace("~", "=").replace(" ", " | ")).get("pdf")
        a = arch.get((r["rut"], r["anio_doc"]))
        xo, xn, xc, xi = xml_cuadra(a, r["columna"], serie) if a else (None, None, None, None)
        po, pn, pc, pi, pcont = (pdf_cuadra(r["rut"], r["anio_doc"], r["columna"], abs(h)) if h is not None
                                 else (None, None, None, None, None))
        igual = lambda p, x: p is not None and x is not None and abs(abs(p) - abs(x)) <= TOL
        if po == "rotulo":
            res[i] = ("PDF", "presentacion", "rotulo/ecp")
        elif xo is False and po is not False:
            res[i] = ("XML", "error", "ecp_xml_no_cuadra")
        elif xo and po is False:
            res[i] = ("PDF", "error", "ecp_pdf_no_cuadra")
        elif xo and po and (igual(pn, xn) or (igual(pc, xc) and (pi is None or xi is None or igual(pi, xi)))):
            # 2a muestra: aportes/rescates o neto/resultado compensados: cierre igual.
            # Si el cierre es igual pero el inicio no, la diferencia se compenso contra el inicio:
            # eso es continuidad rota, no desglose -> rama siguiente
            res[i] = ("PDF/XML", "presentacion", "desglose/ecp")
        elif xo and po and pcont is False:
            # cada uno cuadra en el anio, pero el inicio del PDF no es el cierre anterior
            res[i] = ("PDF", "error", "ecp_pdf_continuidad")
        else:
            res[i] = ("PDF/XML", "error", "ecp_" + {None: "sin_lectura", True: "ambos_cuadran", False: "ninguno"}[po])
    for i, (doc, clase, forma) in res.items():
        s.at[i, "documento"], s.at[i, "clase"] = doc, clase
        s.at[i, "forma"] = "espejo/" + forma
    print("04 ECP: documento por las identidades de cada uno ->",
          pd.Series([f for _, _, f in res.values()]).value_counts().to_dict())
    return s


def compensa_subtotal(s, subtotales, arch, v):
    """Revision 04c (solo 04, 10 casos): 1 error confirmado; la mayoria eran el PDF y el XML
    desglosando distinto las mismas lineas (montos recibidos metidos en venta/cobro, dif. de cambio
    junto al valor razonable, compra e intereses compensados) con el subtotal igual. Si la linea es
    parte de un subtotal que en el PDF suma, es igual al XML y en el XML suma sus partes, la
    diferencia se compensa dentro del subtotal: presentacion (desglose), no error."""
    sub_de = {c: n for n, cfg in subtotales.items() for c in cfg["partes"]}
    e = pd.read_csv(P / "estructura_efe.csv", dtype={"rut": str})
    e = e[(e["ubicado"] == True) & (e["pdf_suma"] == True) & (e["igual_xml"] == True)]
    ok_pdf = set(zip(e["rut"], e["anio"], e["subtotal"], e["columna"]))
    def xml_suma(rut, anio, n, c):
        cfg, a = subtotales[n], arch.get((rut, anio))
        tot = v.get((a, c, cfg["codigo"], ""))
        if tot is None:
            return False
        suma = sum(v.get((a, c, k, ""), 0) for k in cfg["partes"])
        return abs(abs(suma) - abs(tot)) <= TOL      # signo: mismo criterio que el igual_xml del 03b
    base = s["linea"].str.split("/").str[0]
    n = base.map(sub_de)
    pdf_ok = pd.Series([pd.notna(ni) and f == "error" and (r, a, ni, c) in ok_pdf
                        for r, a, ni, c, f in zip(s["rut"], s["anio_doc"], n, s["columna"], s["clase"])], index=s.index)
    comp = pdf_ok & pd.Series([ok and xml_suma(r, a, ni, c) for ok, r, a, ni, c
                               in zip(pdf_ok, s["rut"], s["anio_doc"], n, s["columna"])], index=s.index)
    print(f"04: {int(pdf_ok.sum())} senales de error en un subtotal que cuadra en el PDF e igual al XML; "
          f"{int((pdf_ok & ~comp).sum())} quedan como error porque el XML no suma sus partes")
    s.loc[comp, "clase"] = "presentacion"
    s.loc[comp, "forma"] = "espejo/desglose/" + n[comp] + "/" + s.loc[comp, "forma"].str.split("/").str[-1]
    print(f"04: {int(comp.sum())} senales de error se compensan dentro de un subtotal que cuadra en ambos -> desglose")
    return s


def senales_rotulos():
    """Presentacion por renglon: titulo de otro estado sobre la pagina (lector) y, desde el 03h, glosa de
    otra cuenta, montos impresos una linea corridos y estado impreso dos veces."""
    ruta = P / "renglones_pdf.csv"
    if not ruta.exists():
        print("(sin renglones_pdf.csv: correr el 03b)")
        return pd.DataFrame(columns=COLS)
    r = pd.read_csv(ruta, dtype={"rut": str, "rotulo": str}, low_memory=False,
                    usecols=["rut", "anio", "pagina", "estado", "rotulo"])
    ti = r[r["rotulo"].notna()].drop_duplicates(["rut", "anio", "pagina"])
    out = [pd.DataFrame({"fuente": "lector", "rut": ti["rut"], "anio_doc": ti["anio"], "documento": "PDF",
                         "columna": "actual", "estado": ti["estado"], "linea": "titulo:" + ti["rotulo"],
                         "nivel": "linea", "dif": 0.0, "clase": "presentacion", "forma": "titulo_otro_estado",
                         "detalle": "titulo " + ti["rotulo"] + " sobre el " + ti["estado"], "pagina": ti["pagina"]})]
    rf = P / "formato.csv"
    n = 0
    if rf.exists():
        f = pd.read_csv(rf, dtype={"rut": str, "codigo": str})
        f = f[f["tipo"].isin(FORMATO) & ~f["ocr"].fillna(False).astype(bool)]
        # la glosa contradictoria que es la del modelo CMF es un hallazgo del modelo (05: formato_modelo.csv),
        # no un caso de cada fondo-anio que la copia; solo la redaccion propia de la AGF es caso
        f = f[~((f["tipo"] == "glosa_contradictoria") & f["detalle"].astype(str).str.startswith("glosa del modelo"))]
        n = len(f)
        forma = f["tipo"].map(FORMATO)
        ubic = forma.str.startswith("ubicacion")
        monto = pd.to_numeric(f["monto"], errors="coerce") if "monto" in f else pd.Series(float("nan"), index=f.index)
        col = f["columna"].where(f["columna"].isin(["actual", "anterior"]), "actual") if "columna" in f else "actual"
        out.append(pd.DataFrame({"fuente": "03h", "rut": f["rut"], "anio_doc": f["anio"], "documento": "PDF",
                                 "columna": col, "estado": f["estado"], "linea": f["codigo"].fillna("pagina"),
                                 "nivel": "linea", "dif": monto.where(ubic, 0.0).fillna(0.0),
                                 "clase": pd.Series("presentacion", index=f.index).where(~ubic, "error"),
                                 "forma": forma, "detalle": f["detalle"], "pagina": f["pagina"]}))
    else:
        print("(sin formato.csv: correr el 03h)")
    print(f"lector: titulo de otro estado en {len(ti)} paginas; 03h: {n} renglones de presentacion "
          f"(glosa de otra cuenta, montos corridos, estado repetido)")
    return pd.concat(out, ignore_index=True)


def senales_testigo():
    """03i: el envio diario de la AGF a la CMF al 31-dic como tercer documento (activo neto y total activo
    del ESF). Si coincide con uno de los dos y no con el otro, dice de que lado esta el error:
      xml_distinto  PDF = CMF, el XML no                     -> error del XML (revision: confirmado)
      pdf_distinto  XML = CMF, el PDF no, por menos de 1%, en el activo neto -> error del PDF (un
                    digito, confirmado); en el total activo, revisar (dos PDF de 2011 no traen los
                    estados y se leyo el total de la cartera de una nota; otro PDF suma bien). Con
                    1% o mas o el PDF en 0 es lectura nuestra (2011: el ESF de 3 columnas)
      eeff_vs_cmf   PDF = XML y el envio diario distinto (activo neto) -> difiere_envio_diario: ajuste
                    posterior al cierre o error en uno de los dos lados (un fondo: los EEFF informan como
                    activo neto el activo total del envio; la diferencia son los pasivos del envio)
    El total activo de los EEFF difiere del ACTIVO_TOT del envio en varias AGF por definicion: ahi el
    patron eeff_vs_cmf no se usa."""
    ruta = P / "testigo_cmf.csv"
    if not ruta.exists():
        print("(sin testigo_cmf.csv: correr el 03i)")
        return pd.DataFrame(columns=COLS)
    t = pd.read_csv(ruta, dtype={"rut": str, "patron": str}, low_memory=False)
    t = t[t["testigo"].isin(["activo_neto", "activo_total"])].copy()
    linea = t["testigo"].map({"activo_neto": "activo_neto", "activo_total": "total_activo"})
    f = lambda v: "-" if pd.isna(v) else f"{v:,.0f}"
    t["detalle"] = [f"CMF {f(c)} | XML {f(x)} | PDF {f(p)}" for c, x, p in zip(t["cmf"], t["xml"], t["pdf"])]
    xd = t["patron"] == "xml_distinto"
    pd_ = t["patron"] == "pdf_distinto"
    # solo en el activo neto: el total activo del envio no siempre es el de los EEFF (definicion), y un PDF
    # de 2011 sin los estados (solo notas) deja leer como "Total activos" el de la cartera de la nota
    # (dos PDF de 2011: la diferencia es el efectivo). Ahi el PDF distinto queda en revisar.
    pdf_err = pd_ & (t["testigo"] == "activo_neto") & (t["pdf"] != 0) & (t["rel_pdf"].abs() < 0.01)
    pdf_rev = pd_ & (t["testigo"] == "activo_total") & (t["pdf"] != 0) & (t["rel_pdf"].abs() < 0.01)
    ev = (t["patron"] == "eeff_vs_cmf") & (t["testigo"] == "activo_neto")
    sel = xd | pd_ | ev
    x = t[sel]
    doc = pd.Series("PDF", index=x.index).where(~xd[sel], "XML").where(~ev[sel], "PDF+XML")
    dif = x["dif_pdf"].where(~xd[sel], x["dif_xml"]).where(~ev[sel], x["dif_xml"])
    clase = pd.Series("lectura", index=x.index)
    clase[xd[sel] | pdf_err[sel]] = "error"
    clase[pdf_rev[sel]] = "revisar"
    clase[ev[sel]] = "presentacion"
    print(f"03i: XML distinto del PDF y de la CMF {int(xd.sum())}; PDF distinto {int(pd_.sum())} "
          f"({int(pdf_err.sum())} por menos de 1%: error; el resto, lectura); activo neto de los EEFF "
          f"distinto del envio diario {int(ev.sum())}")
    return pd.DataFrame({"fuente": "03i", "rut": x["rut"], "anio_doc": x["anio"], "documento": doc,
                         "columna": "actual", "estado": "ESF", "linea": linea[sel], "nivel": "total", "dif": dif,
                         "clase": clase, "forma": "testigo_cmf/" + x["patron"].astype(str), "detalle": x["detalle"],
                         "pagina": pd.NA})


def senales_cruces():
    """03j: una cifra que el PDF rotula como la cuenta a y el XML pone en la cuenta b. lado:
      XML          el XML de t es el unico distinto (el PDF de t y los dos documentos del anio vecino la ponen
                   en a) -> error del XML; bajo la materialidad de la moneda, inmaterial. Revision (5): tres
                   confirmados (uno, comparativo copiado del actual); en uno el XML siguio un desfase visual
                   del PDF; en otro las glosas del PDF no sirven para decidir. Muestra v2: 25 de 25
      PDF          el PDF del anio vecino la pone donde el XML de t -> presentacion (cruce_pdf; o lectura nuestra)
      persistente  cada documento igual a si mismo en el anio vecino -> presentacion (cruce_persistente: la
                   glosa del PDF y la cuenta del XML difieren de forma estable; confirmado en revision; o el glosario)
      glosa_contradictoria  la glosa de la cuenta (en t o en el anio vecino que sirvio de testigo) dice
                   cobro y pago a la vez (03h): el cruce es efecto de esa glosa -> inconsistencia de presentacion
                   ("Otros ingresos de operacion pagados", la glosa del modelo CMF)
      el resto     revisar (se pega a un caso de la misma celda y |dif| si lo hay)"""
    ruta = P / "cruces.csv"
    if not ruta.exists():
        print("(sin cruces.csv: correr el 03j)")
        return pd.DataFrame(columns=COLS)
    c = pd.read_csv(ruta, dtype={"rut": str}, low_memory=False)
    enc = pd.read_csv(P / "encabezados.csv", dtype={"rut": str}, usecols=["rut", "anio", "moneda", "es_ultimo_envio"])
    mon = enc[enc["es_ultimo_envio"]].drop_duplicates(["rut", "anio"]).set_index(["rut", "anio"])["moneda"].to_dict()
    c["dif"] = c["pdf"].abs() - c["xml_a"].abs()
    umbral = pd.Series([umbral_materialidad(mon.get((r, a), "")) for r, a in zip(c["rut"], c["anio"])], index=c.index)
    xml = c["lado"] == "XML"
    clase = pd.Series("revisar", index=c.index)
    clase[xml] = "error"
    clase[xml & (c["dif"].abs() <= umbral)] = "inmaterial"
    clase[c["lado"].isin(["PDF", "persistente", "glosa_contradictoria", "medicion", "sin_cuenta_xml"])] = "presentacion"
    forma = "cruce/" + c["lado"].map({"XML": "xml", "PDF": "pdf", "persistente": "persistente",
                                      "glosa_contradictoria": "inconsistencia",
                                      "sin_cuenta_xml": "sin_cuenta_xml"}).fillna("revisar")
    forma[c["lado"] == "medicion"] = "medicion/cruce"          # va al caso del 03l del fondo-anio
    doc = c["lado"].map({"XML": "XML", "PDF": "PDF", "persistente": "PDF", "glosa_contradictoria": "PDF",
                         "medicion": "PDF", "lectura_ocr": "PDF", "sin_cuenta_xml": "PDF"}).fillna("PDF/XML")
    ocr = c["lado"] == "lectura_ocr"                   # pagina OCR sin testigo fuera de la lectura: no es caso
    clase[ocr] = "lectura"
    forma[ocr] = "cruce/lectura_ocr"
    # Revision de hallazgos (2026-11-30): una cifra en una linea que no le corresponde es error, no presentacion.
    #  - lado PDF con un testigo fuerte (signo, nota, referencia, EFE): error del PDF de ubicacion. Con solo el
    #    PDF vecino (el testigo debil) sigue como cruce_pdf hasta remuestrear.
    #  - persistente (sin testigo de lado): error en uno de los dos documentos, sin determinar cual (11 de 12
    #    en la muestra: 6 del PDF, 5 del XML) -> error_cruce.
    tst = c["testigos"].fillna("").astype(str) if "testigos" in c else pd.Series("", index=c.index)
    fuerte = (c["lado"] == "PDF") & tst.str.contains(r"PDF:[a-z_+]*(?:signo|nota|referencia|efe)")
    clase[fuerte] = "error"
    forma[fuerte] = "ubicacion/cruce"
    pers = c["lado"] == "persistente"
    clase[pers] = "error"
    clase[pers & (c["dif"].abs() <= umbral)] = "inmaterial"
    forma[pers] = "cruce/error_persistente"        # no es plantilla: un caso por celda
    doc[pers] = "cruce"
    f = lambda v: "-" if pd.isna(v) else f"{v:,.0f}"
    print(f"03j: cruces por lado {c.drop_duplicates(['rut', 'anio', 'estado', 'columna'])['lado'].value_counts().to_dict()}"
          f"; del XML materiales {int((clase == 'error').sum())}, inmateriales {int((clase == 'inmaterial').sum())}")
    return pd.DataFrame({"fuente": "03j", "rut": c["rut"], "anio_doc": c["anio"], "documento": doc,
                         "columna": c["columna"], "estado": c["estado"], "linea": c["codigo"], "nivel": "linea",
                         "dif": c["dif"], "clase": clase, "forma": forma,
                         "detalle": [f"PDF {f(p)} como {a[:40]}; XML {f(xa)} ahi y la cifra en {b[:40]}; "
                                     f"vecino XML {f(xv)} PDF {f(pv)}"
                                     for p, a, xa, b, xv, pv in zip(c["pdf"], c["codigo"], c["xml_a"], c["monto_de"],
                                                                    c["xml_vecino"], c["pdf_vecino"])],
                         "pagina": c["pagina"]})


def senales_medicion():
    """03l: el ERI trae cambios en valor razonable y el ESF no tiene nada a valor razonable ni al inicio ni al
    cierre del periodo (NIIF 9 5.7.1-5.7.2). Hallazgo de presentacion, un caso por fondo-anio (las dos
    columnas). documento: PDF si la incoherencia esta en el PDF (sola o copiada al XML); XML si solo el XML."""
    ruta = P / "medicion.csv"
    if not ruta.exists():
        print("(sin medicion.csv: correr el 03l)")
        return pd.DataFrame(columns=COLS)
    d = pd.read_csv(ruta, dtype={"rut": str})
    print(f"03l: {d.drop_duplicates(['rut', 'anio', 'tipo'])['tipo'].value_counts().to_dict() if 'tipo' in d else ''} "
          f"(fondo-anio); columnas {len(d)} en {d[['rut', 'anio']].drop_duplicates().shape[0]} "
          f"fondo-anio ({d['documento'].value_counts().to_dict()})")
    f = lambda v: "-" if pd.isna(v) else f"{v:,.0f}"
    return pd.DataFrame({"fuente": "03l", "rut": d["rut"], "anio_doc": d["anio"],
                         "documento": d["documento"].map({"ambos": "PDF", "PDF": "PDF", "XML": "XML"}),
                         "columna": d["columna"], "estado": "ERI",
                         "linea": "CambiosNetosEnValorRazonableDeActivosYPasivosFinancierosAValorRazonableConEfectoEnResultados",
                         "nivel": "linea", "dif": d["cambios_vr"], "clase": "presentacion",
                         "forma": (d["tipo"] if "tipo" in d else "medicion_incoherente") + "/" + d["documento"],
                         "detalle": [f"cambios VR {f(c)} ({doc}); ESF sin VR al inicio ni al cierre; costo amortizado "
                                     f"inicio {f(ci)} cierre {f(cc)}"
                                     for c, doc, ci, cc in zip(d["cambios_vr"], d["documento"], d["ca_inicio"],
                                                               d["ca_cierre"])],
                         "pagina": d["pagina"]})


def senales_circular1990():
    """03q: tabla de la Circular 1990 en las notas. incoherente y aritmetica: error de la nota (PDF);
    desviacion y metodo: hallazgo (un caso por fondo-anio). La tabla repetida como comparativo no cuenta."""
    ruta = P / "circular1990.csv"
    if not ruta.exists():
        print("(sin circular1990.csv: correr el 03q)")
        return pd.DataFrame(columns=COLS)
    d = pd.read_csv(ruta, dtype={"rut": str})
    d = d[~d["repetida"].astype(str).str.lower().isin(["true", "1"])
          & d["clase"].isin(["incoherente", "invertida", "aritmetica", "desviacion", "metodo"])]
    print(f"03q: tablas de la Circular 1990 con observacion {d['clase'].value_counts().to_dict()}")
    err = d["clase"].isin(["incoherente", "invertida", "aritmetica"])
    f = lambda v: "-" if pd.isna(v) else f"{v:,.0f}"
    return pd.DataFrame({"fuente": "03q", "rut": d["rut"], "anio_doc": d["anio"], "documento": "PDF",
                         "columna": d["columna"], "estado": "ESF", "linea": "nota_circular1990", "nivel": "linea",
                         "dif": (d["tir"] - d["mercado"]).where(d["clase"] != "aritmetica",
                                                                d["dif"].abs() - (d["tir"] - d["mercado"]).abs()),
                         "clase": err.map({True: "error", False: "presentacion"}),
                         "forma": ("nota_tir/" + d["clase"]).where(err, "circular1990/" + d["clase"]),
                         "detalle": [f"nota {n}: TIR de compra {f(a)}, mercado {f(b)}, diferencia impresa {f(c)}; "
                                     f"desviacion {x:.3f}%" + ("; mercado copiado del anio anterior" if cp is True
                                                               or str(cp).lower() == "true" else "")
                                     for n, a, b, c, x, cp in
                                     zip(d["nota"], d["tir"], d["mercado"], d["dif"], d["desv_pct"].fillna(0),
                                         d.get("mercado_copiado", pd.Series(False, index=d.index)))],
                         "pagina": pd.NA})


def senales_referencias():
    """03r: la linea del ESF/ERI remite a una nota de otra cuenta y la cifra esta en la nota de la cuenta
    (NIC 1.113). Hallazgo de presentacion, un caso por fondo-anio (es la plantilla)."""
    ruta = P / "referencias.csv"
    if not ruta.exists():
        print("(sin referencias.csv: correr el 03r)")
        return pd.DataFrame(columns=COLS)
    d = pd.read_csv(ruta, dtype={"rut": str, "nota_xml": str})
    d = d[d["clase"] == "referencia_errada"]
    print(f"03r: referencias a la nota equivocada {len(d)} lineas en {d[['rut', 'anio']].drop_duplicates().shape[0]} "
          f"fondo-anio")
    return pd.DataFrame({"fuente": "03r", "rut": d["rut"], "anio_doc": d["anio"], "documento": "PDF",
                         "columna": "actual", "estado": d["estado"], "linea": d["codigo"], "nivel": "linea",
                         "dif": 0.0, "clase": "presentacion", "forma": "referencia_nota/PDF",
                         "detalle": [f"cita la nota {r} ({t}); la cifra esta en la nota {b}"
                                     for r, t, b in zip(d["refs"], d["titulos"], d["nota_con_cifra"])],
                         "pagina": d["pagina"]})


def senales_omisiones():
    """03r: la linea del ESF/ERI no cita nota, la cita el anio anterior o el siguiente, la nota de la cuenta existe
    y el XML tampoco la cita (NIC 1.113). Hallazgo de presentacion, un caso por fondo-anio."""
    ruta = P / "referencias_omitidas.csv"
    if not ruta.exists():
        print("(sin referencias_omitidas.csv: correr el 03r)")
        return pd.DataFrame(columns=COLS)
    d = pd.read_csv(ruta, dtype={"rut": str, "nota_xml": str, "nota_cuenta": str})
    d = d[d["cuenta"].astype(bool)] if "cuenta" in d else d.iloc[0:0]
    print(f"03r: lineas que omiten su nota {len(d)} en {d[['rut', 'anio']].drop_duplicates().shape[0]} fondo-anio")
    vecino = ["anterior" if a else "siguiente" for a in d["cita_antes"].astype(bool)]
    return pd.DataFrame({"fuente": "03r", "rut": d["rut"], "anio_doc": d["anio"], "documento": "PDF",
                         "columna": "actual", "estado": d["estado"], "linea": d["codigo"], "nivel": "linea",
                         "dif": 0.0, "clase": "presentacion", "forma": "referencia_omitida/PDF",
                         "detalle": [f"no cita nota; la nota de la cuenta es la {n}; el anio {v} si la cita"
                                     for n, v in zip(d["nota_cuenta"], vecino)],
                         "pagina": d["pagina"]})


def senales_cuotas():
    """03s (D-CU34): nota de cuotas en circulacion (estado ESF, linea nota_cuotas, como la nota de la Circular 1990:
    un error dentro de la nota no mueve el activo neto; el 04f no la cuenta en afecta_vc).
    - aritmetica no_cuadra: valor cuota x cuotas no da el monto impreso de la serie (sobre 0,1%, o digitos
      traspuestos / un digito de cualquier tamano): error de la nota (error_PDF). Revision: 5 de 6.
    - series no_cuadra con la misma serie en la nota y en el XML: la nota no da el cierre del ECP por serie.
      Hallazgo hasta remuestrear (4 de 8 antes de corregir el lector).
    La estadistica (total de activos de diciembre) queda fuera hasta revisar una muestra."""
    ruta = P / "cuotas_estadistica.csv"
    if not ruta.exists():
        print("(sin cuotas_estadistica.csv: correr el 03s)")
        return pd.DataFrame(columns=COLS)
    d = pd.read_csv(ruta, dtype={"rut": str})
    ar = d[(d["chequeo"] == "cuotas_aritmetica") & (d["clase"] == "no_cuadra")]
    ms = d["misma_serie"].fillna(False).astype(bool) if "misma_serie" in d else False
    se = d[(d["chequeo"] == "cuotas_series") & (d["clase"] == "no_cuadra") & ms]
    print(f"03s: nota de cuotas que no cuadra consigo misma {len(ar)}; serie de la nota distinta del ECP {len(se)}")
    fila = lambda x, clase, forma: pd.DataFrame({
        "fuente": "03s", "rut": x["rut"], "anio_doc": x["anio"], "documento": "PDF", "columna": "actual",
        "estado": "ESF", "linea": "nota_cuotas", "nivel": "linea", "dif": 0.0, "clase": clase,
        "forma": forma, "detalle": x["detalle"].astype(str), "pagina": pd.NA})
    return pd.concat([fila(ar, "error", "nota_cuotas/aritmetica"),
                      fila(se, "presentacion", "nota_cuotas/serie")], ignore_index=True)


def senales_borrador():
    """03t (D-CU34): PDF publicado con marca de agua (BORRADOR) en todas sus paginas. Hallazgo de documento."""
    ruta = P / "marca_agua.csv"
    if not ruta.exists():
        print("(sin marca_agua.csv: correr el 03t)")
        return pd.DataFrame(columns=COLS)
    d = pd.read_csv(ruta, dtype={"rut": str})
    d = d[d["marca"] == True]                                     # noqa: E712
    print(f"03t: PDF publicado con marca de agua {len(d)}")
    return pd.DataFrame({"fuente": "03t", "rut": d["rut"], "anio_doc": d["anio"], "documento": "PDF",
                         "columna": "actual", "estado": "todos", "linea": "documento_borrador", "nivel": "linea",
                         "dif": 0.0, "clase": "presentacion", "forma": "documento_borrador/PDF",
                         "detalle": [f"marca de agua vectorial de {n} letras en todas las paginas" for n in d["letras"]],
                         "pagina": 1})


def _paginas_ocr(rut, anio):
    """Paginas que el OCR guardo como de estado (titulo + montos) para el fondo-anio."""
    import gzip
    import json
    n = 0
    for f in (CMF_HOME / "coords_pdf" / str(rut) / str(int(anio))).glob("*.ocr.json.gz"):
        try:
            with gzip.open(f, "rt", encoding="utf-8") as h:
                n += len(json.load(h).get("paginas") or {})
        except (OSError, ValueError):
            pass
    return n


def senales_sin_estados():
    """03f (2026-12-11): el PDF publicado abre pero no trae los estados financieros (ni texto ni OCR ubican
    ninguno: solo notas, o 1-2 paginas con la opinion del auditor). Hallazgo de documento. Sin PDF, PDF que
    no abre o con error de lectura no cuentan (eso es del inventario)."""
    ruta = P / "pdf_sin_estados.csv"
    if not ruta.exists():
        print("(sin pdf_sin_estados.csv: correr el 03f)")
        return pd.DataFrame(columns=COLS)
    d = pd.read_csv(ruta, dtype={"rut": str})
    d = d[pd.to_numeric(d["pdf_paginas"], errors="coerce").fillna(0) >= 1]
    # Los estados estan pero el lector no los lee (2026-12-15: un ESF de una columna con 3 montos de M$10;
    # un escaneado de 93 paginas): el 03 los ubica con >= 50% de los montos del XML, o el OCR guardo paginas
    # con titulo de estado y montos. Eso es lectura (inventario: estados_no_ubicados), no del documento.
    con_ocr = {k for k in zip(d["rut"], d["anio"]) if _paginas_ocr(*k)}
    leidos = (pd.to_numeric(d["pct_encontrado"], errors="coerce").fillna(0) >= 50) | pd.Series(
        [k in con_ocr for k in zip(d["rut"], d["anio"])], index=d.index)
    if leidos.any():
        print(f"03f: PDF sin estados ubicados pero con estados presentes (lectura, no hallazgo) {int(leidos.sum())}")
    d = d[~leidos]
    print(f"03f: PDF publicado sin estados financieros {len(d)}")
    return pd.DataFrame({"fuente": "03f", "rut": d["rut"], "anio_doc": d["anio"], "documento": "PDF",
                         "columna": "actual", "estado": "todos", "linea": "pdf_sin_estados", "nivel": "documento",
                         "dif": 0.0, "clase": "presentacion", "forma": "pdf_sin_estados/PDF",
                         "detalle": [f"{int(n)} paginas; ningun estado ubicado (texto ni OCR)" for n in d["pdf_paginas"]],
                         "pagina": pd.NA})


def aplicar_materialidad(t, monedas):
    """Senales de error de fuentes con diferencia numerica, con 0 < |dif| <= umbral de la moneda del
    fondo-anio -> clase "inmaterial" (no forman caso). La diferencia 0 es de las que no miden un monto
    (documento, formato) y no se toca. monedas: {(rut, anio): moneda}."""
    umbral = pd.Series([umbral_materialidad(monedas.get((r, a), "")) for r, a in zip(t["rut"], t["anio_doc"])],
                       index=t.index)
    bajo = (t["fuente"].isin(FUENTES_CUANT) & (t["clase"] == "error") & (t["nivel"] != "documento")
            & (t["adif"] > 0) & (t["adif"] <= umbral))
    t = t.copy()
    t.loc[bajo, "clase"] = "inmaterial"
    return t, bajo


def fusion_en_nota(texto, anio):
    """Fragmento de la nota donde se cuenta una fusion o absorcion ocurrida (verbo de hecho) junto al anio del
    informe, o None."""
    texto = str(texto)
    for m in RE_FUSION.finditer(texto):
        v = texto[max(0, m.start() - VENTANA_FUSION): m.end() + VENTANA_FUSION]
        if RE_HECHO.search(v) and re.search(rf"\b{int(anio)}\b", v):
            return re.sub(r"\s+", " ", texto[max(0, m.start() - 80): m.end() + 120]).strip()
    return None


def fusiones_notas():
    """{(rut, anio): fragmento} de los fondo-anio cuyas notas (03n) cuentan una fusion de ese anio. Todas las
    notas, no solo la 1: hay informes que la cuentan en hechos relevantes o posteriores."""
    ruta = P / "notas_texto.parquet"
    if not ruta.exists():
        print("(sin notas_texto.parquet: correr el 03n para detectar fusiones en la Nota 1)")
        return {}
    n = pd.read_parquet(ruta, columns=["rut", "anio", "n", "texto"])
    n = n[n["texto"].astype(str).str.contains(RE_FUSION)]
    out = {}
    for r in n.sort_values(["rut", "anio", "n"]).itertuples():
        k = (str(r.rut), int(r.anio))
        if k not in out:
            f = fusion_en_nota(r.texto, r.anio)
            if f:
                out[k] = f
    print(f"fusiones contadas en las notas del anio del informe: {len(out)} fondo-anio")
    return out


def senales():
    s = []
    # 03b: subtotal que no suma (PDF)
    b = pd.read_csv(P / "estructura_efe_no_suma.csv", dtype={"rut": str})
    pag = pd.read_csv(P / "estructura_efe.csv", dtype={"rut": str}, usecols=["rut", "anio", "subtotal", "columna", "pagina"])
    b = b.merge(pag.drop_duplicates(["rut", "anio", "subtotal", "columna"]), how="left")
    # Revision 04c: 2 de 4 casos que solo veia el 03b tenian el subtotal igual en PDF y XML (una
    # linea mal leida por nosotros). Sin otra fuente que lo confirme, eso queda en "revisar";
    # linea_distinta / no_sumada / tipeo son errores de una linea con el total correcto: siguen.
    linea = b["clase"].astype(str).str.contains("linea_distinta|linea_no_sumada|tipeo")
    clase_03b = b["clase"].map(clase_de)
    clase_03b = clase_03b.where(~((clase_03b == "error") & (b["igual_xml"] == True) & ~linea), "revisar")
    # 03g (D-CU17): el 03b llama lectura a un subtotal impreso que no es la suma de sus lineas cuando el
    # XML trae la suma. Si la cadena superior y el ancla cierran con la suma interna, el impreso no es la
    # cifra real; con un solo digito distinto (o la misma cifra impresa en t y en el comparativo de t+1)
    # en una pagina de texto, la escribio el emisor: la lectura de texto no cambia un digito.
    ruta_loc = P / "localizacion.csv"
    if not ruta_loc.exists():
        print("(sin localizacion.csv: correr el 03g; los subtotales con un digito distinto no se descartan)")
    if ruta_loc.exists():
        lz = pd.read_csv(ruta_loc, dtype={"rut": str})
        lz = lz[(lz["localizacion"] == "error_subtotal") & (lz["un_digito"] | lz["repite_t1"])]
        k_lz = set(zip(lz["rut"], lz["anio"], lz["subtotal"], lz["columna"]))
        emisor = pd.Series([(r, a, su, c) in k_lz for r, a, su, c
                            in zip(b["rut"], b["anio"], b["subtotal"], b["columna"])], index=b.index)
        # no sube la lectura que el 03b dejo por la segunda lectura (D-CU19): la suma por codigo cuadra
        sube = emisor & (clase_03b == "lectura") & ~b["clase"].isin(["probable_lectura_ocr", "probable_lectura_codigo"])
        clase_03b = clase_03b.where(~sube, "error")
        print(f"03g: {int(sube.sum())} subtotales del 03b de lectura a error (un digito o repetido en t+1, "
              f"la cadena cierra con la suma interna)")
    s.append(pd.DataFrame({"fuente": "03b", "rut": b["rut"], "anio_doc": b["anio"], "documento": "PDF",
                           "columna": b["columna"], "estado": b["subtotal"].map(ESTADO), "linea": b["subtotal"],
                           "nivel": "subtotal", "dif": b["dif"], "clase": clase_03b,
                           "forma": b["clase"], "detalle": b["patron"].astype(str), "pagina": b["pagina"]}))
    # 03b: suma bien pero difiere del XML -> documento sin resolver
    e = pd.read_csv(P / "estructura_efe.csv", dtype={"rut": str})
    e = e[(e["ubicado"] == True) & (e["pdf_suma"] == True) & (e["igual_xml"] == False)
          & ~e["pagina_ocr"].fillna(False).astype(bool)]
    s.append(pd.DataFrame({"fuente": "03b_xml", "rut": e["rut"], "anio_doc": e["anio"], "documento": "?",
                           "columna": e["columna"], "estado": e["subtotal"].map(ESTADO), "linea": e["subtotal"],
                           "nivel": "subtotal", "dif": e["subtotal_pdf"].abs() - e["subtotal_xml"].abs(),
                           "clase": "revisar", "forma": "distinto_xml", "detalle": "", "pagina": e["pagina"]}))
    # 03c: identidad rota; la linea es el termino distinto
    c = pd.read_csv(P / "identidades_no_cuadra.csv", dtype={"rut": str})
    lin = c["terminos_distintos_xml"].fillna("").str.split(",").str[0].replace("", "identidad")
    # variacion_efectivo con el efectivo de inicio distinto del XML: es la celda del ESF anterior (la misma que
    # marca efectivo_esf_efe en la columna anterior), no una celda nueva de la columna actual
    ini = (c["identidad"] == "variacion_efectivo") & (lin == "efectivo_inicio")
    lin = lin.where(~ini, "efectivo")
    c["columna"] = c["columna"].where(~ini, "anterior")
    s.append(pd.DataFrame({"fuente": "03c", "rut": c["rut"], "anio_doc": c["anio"],
                           "documento": c["clase"].map(doc_de), "columna": c["columna"],
                           "estado": lin.map(ESTADO).fillna(c["identidad"].map(
                               {"activo_menos_pasivo": "ESF", "ingresos_menos_gastos": "ERI",
                                "efectivo_esf_efe": "ESF", "variacion_efectivo": "EFE"})),
                           "linea": lin, "nivel": lin.map(lambda x: "identidad" if x == "identidad" else nivel(x)),
                           "dif": c["dif_pdf"].where(~c["clase"].str.endswith("_xml"), c["dif_xml"]),
                           "clase": c["clase"].map(clase_de), "forma": c["clase"], "detalle": c["identidad"],
                           "pagina": c["paginas"].astype(str).str.split(",").str[0]}))
    # 03d: celdas del ECP
    d = pd.read_csv(P / "ecp_no_cuadra.csv", dtype={"rut": str})
    # Cruces con otro estado: si el lado distinto del XML es el otro estado, la celda es la de ese
    # estado (resultado del ERI, activo neto del ESF), no la del ECP
    fuera = {"resultado_eri": ("ERI", "resultado_eri"), "activo_neto_esf": ("ESF", "activo_neto")}
    lado = d["distintos"].map(lambda v: fuera.get(str(v)))
    est_d = [l[0] if isinstance(l, tuple) else "ECP" for l in lado]
    lin_d = [l[1] if isinstance(l, tuple) else f"{ch}/{co}" for l, ch, co in zip(lado, d["chequeo"], d["col"])]
    s.append(pd.DataFrame({"fuente": "03d", "rut": d["rut"], "anio_doc": d["anio"],
                           "documento": d["clase"].map(doc_de),
                           # continuidad (inicio actual vs cierre anterior): el lado que suele fallar es el
                           # comparativo, como en el 07 -> se junta con las omisiones del comparativo
                           "columna": d["columna"].where(d["chequeo"] != "continuidad", "anterior"),
                           "estado": est_d,
                           "linea": lin_d, "nivel": [nivel(x) if x in ESTADO else "linea" for x in lin_d],
                           "dif": [dif_xml(x, v) if str(c).endswith("_xml") else v
                                   for x, v, c in zip(d["xml"], d["dif"], d["clase"])],
                           "clase": d["clase"].map(clase_de), "forma": d["clase"],
                           "detalle": d["distintos"].astype(str), "pagina": d["pagina"]}))
    # 03d: glosa desactualizada (sin el comparativo con desfase 0: lectura, H-ECP3)
    g = pd.read_csv(P / "ecp_bloques.csv", dtype={"rut": str})
    g = g[g["anio_texto"].notna()]
    desf = g["anio"] - g["anio_texto"] - (g["columna"] == "anterior").astype(int)
    g = g[(desf > 0) | ((g["columna"] == "actual") & (desf >= 1))]
    s.append(pd.DataFrame({"fuente": "03d_glosa", "rut": g["rut"], "anio_doc": g["anio"], "documento": "PDF",
                           "columna": g["columna"], "estado": "ECP", "linea": "glosa_anio", "nivel": "linea",
                           "dif": 0.0, "clase": "presentacion", "forma": "glosa_desactualizada",
                           "detalle": "anio_texto=" + g["anio_texto"].astype(int).astype(str),
                           "pagina": g["pagina"]}))
    # 04b: patron -> celda
    x = pd.read_csv(P / "casos_senales.csv", dtype={"rut": str})
    cas = pd.read_csv(P / "casos.csv", dtype={"rut": str})[["caso_id", "tipo", "subtipo"]]
    x = x.drop(columns=[k for k in ("tipo", "subtipo") if k in x]).merge(cas, on="caso_id", how="left")
    celda = {"solo_pdf_t": ("PDF", 0, "actual"), "solo_pdf_t1": ("PDF", 1, "anterior"),
             "solo_xml_t": ("XML", 0, "actual"), "solo_xml_t1": ("XML", 1, "anterior"),
             "reexpresion": ("PDF+XML", 1, "anterior"), "criterio": ("PDFvsXML", 0, "actual"),
             "otro": ("?", 0, "actual")}
    m = x["patron"].map(celda)
    def clase_04b(r):
        if r.motivo_no_caso == "lectura":
            return "lectura"
        if r.motivo_no_caso == "inmaterial":
            return "inmaterial"
        if r.tipo in ("reexpresion", "criterio") or str(r.subtipo).startswith("reclasificacion"):
            return "presentacion"
        if r.tipo == "otro" or r.subtipo == "sin_ancla":
            return "revisar"
        return "error"
    s.append(pd.DataFrame({"fuente": "04b", "rut": x["rut"], "anio_doc": x["anio_t"] + m.str[1],
                           "documento": m.str[0], "columna": m.str[2], "estado": x["estado"], "linea": x["linea"],
                           "nivel": x["linea"].map(nivel), "dif": x["dif_patron"],
                           "clase": [clase_04b(r) for r in x.itertuples()],
                           "forma": x["tipo"].fillna("") + "/" + x["subtipo"].fillna(""),
                           "detalle": x["patron"],
                           "pagina": x["pagina_t1"].where(m.str[1] == 1, x["pagina_t"]),
                           "grupo": ("04b:" + x["caso_id"].astype("Int64").astype(str)).where(x["caso_id"].notna())}))
    # 07: identidad rota dentro del XML
    ruta = P / "identidades_xml.csv"
    if not ruta.exists():
        print("(sin identidades_xml.csv: correr el 07)")
    if ruta.exists():
        ix = pd.read_csv(ruta, dtype={"rut": str})
        ix = ix[ix["falla_grande"] == True]
        s.append(pd.DataFrame({"fuente": "07", "rut": ix["rut"], "anio_doc": ix["anio"], "documento": "XML",
                               # identidades entre columnas ("inicio (act) = cierre (ant)"): el lado
                               # que suele fallar es el comparativo (H5), y asi se junta con el 04b
                               "columna": ix["contexto"].map({"PeriodoActual": "actual",
                                                             "PeriodoAnterior": "anterior"}).fillna("actual")
                                          .where(~ix["identidad"].str.contains(r"\(act\).*\(ant\)"), "anterior"),
                               "estado": ix["identidad"].map(estado_identidad),
                               "linea": ix["identidad"], "nivel": "identidad", "dif": ix["dif"],
                               "clase": ix["identidad"].map(lambda n: "revisar" if "por serie" in str(n) else "error"),
                               "forma": "identidad_xml", "detalle": "", "pagina": pd.NA}))
    # 03f: documento que no corresponde al fondo-anio
    ruta = P / "documento_periodo.csv"
    if not ruta.exists():
        print("(sin documento_periodo.csv: correr el 03f)")
    if ruta.exists():
        dp = pd.read_csv(ruta, dtype={"rut": str})
        dp = dp[dp["tipo"].isin(DOCUMENTO)]
        s.append(pd.DataFrame({"fuente": "03f", "rut": dp["rut"], "anio_doc": dp["anio"],
                               "documento": dp["tipo"].map(lambda x: DOCUMENTO[x][0]), "columna": "actual",
                               "estado": "todos", "linea": dp["tipo"], "nivel": "documento", "dif": 0.0,
                               "clase": dp["tipo"].map(lambda x: DOCUMENTO[x][1]), "forma": "documento/" + dp["tipo"],
                               "detalle": [f"pdf_actual_en_xml={a:.2f} xml_repite_t-1={b if pd.isna(b) else round(b, 2)}"
                                           for a, b in zip(dp["normal"], dp["xml_repite"])],
                               "pagina": pd.NA}))
    s.append(senales_rotulos())
    s.append(senales_testigo())
    s.append(senales_cruces())
    s.append(senales_medicion())
    s.append(senales_circular1990())
    s.append(senales_referencias())
    s.append(senales_omisiones())
    s.append(senales_cuotas())
    s.append(senales_borrador())
    s.append(senales_sin_estados())
    s.append(senales_04())
    t = pd.concat(s, ignore_index=True)
    t = t.reindex(columns=COLS + ["grupo"])
    t["anio_doc"] = t["anio_doc"].astype(int)
    t["adif"] = t["dif"].abs().fillna(0)
    enc = pd.read_csv(P / "encabezados.csv", dtype={"rut": str}, usecols=["rut", "anio", "moneda", "es_ultimo_envio"])
    mon = enc[enc["es_ultimo_envio"]].drop_duplicates(["rut", "anio"]).set_index(["rut", "anio"])["moneda"].to_dict()
    t, bajo = aplicar_materialidad(t, mon)
    print(f"materialidad: {int(bajo.sum())} senales de error bajo el umbral -> inmaterial "
          f"({t.loc[bajo, 'fuente'].value_counts().to_dict()})")
    return t


def agrupar(t):
    """caso_id a las senales error/presentacion; las de documento '?' se pegan despues."""
    forma_caso = t["clase"].isin(["error", "presentacion"]) & ~t["documento"].isin(["?", "PDF/XML"])
    t["caso_id"] = pd.NA
    t["clave"] = t["rut"] + "|" + t["anio_doc"].astype(str) + "|" + t["documento"] + "|" + t["columna"]
    # rotulo y glosa: un caso por fondo-anio (es la plantilla)
    plantilla = t["forma"].astype(str).str.contains(PLANTILLA)
    t.loc[plantilla, "clave"] = (t["rut"] + "|" + t["anio_doc"].astype(str) + "|"
                                 + t["forma"].map(tipo_plantilla))
    # el rotulo que ve el 04 (subtipo rotulo_incorrecto) va al caso de rotulo del 03d del mismo fondo-anio
    forma_caso = forma_caso | (plantilla & (t["fuente"] == "04"))
    # 03f: si el XML (o el PDF) no es el documento del fondo-anio, toda senal que compara el PDF
    # con el XML en ese fondo-anio es sintoma del mismo problema: un caso. Se quedan fuera las del
    # PDF consigo mismo (documento PDF: subtotal que no suma, rotulo, glosa) salvo las del 03c,
    # que clasifican con el XML. Sin esto un XML con las cifras del anio anterior sumaba 3 casos.
    doc = t[(t["fuente"] == "03f") & (t["clase"] == "error")]
    malo = set(zip(doc["rut"], doc["anio_doc"]))
    absorbe = (pd.Series([(r, a) in malo for r, a in zip(t["rut"], t["anio_doc"])], index=t.index)
               & t["clase"].isin(["error", "presentacion", "revisar"])
               & ((t["documento"] != "PDF") | (t["fuente"] == "03c")))
    t.loc[absorbe, "clave"] = t["rut"] + "|" + t["anio_doc"].astype(str) + "|documento"
    t.loc[absorbe, "grupo"] = pd.NA                     # no se une a casos del 04b de otro anio
    plantilla = plantilla | absorbe
    forma_caso = forma_caso | absorbe
    if absorbe.any():
        print(f"03f: {len(malo)} fondo-anio con un documento que no corresponde; "
              f"{int(absorbe.sum()) - len(doc)} senales absorbidas en su caso")
    n = 0
    for _, g in t[forma_caso].sort_values(["clave", "adif"]).groupby("clave", sort=False):
        prev = None
        for i, r in g.iterrows():
            if prev is None or (not plantilla[i] and r.adif - prev > TOL):
                n += 1
            t.at[i, "caso_id"] = n
            prev = r.adif
    # Lo que el 04b ya junto (misma dif en varias lineas, comparativo omitido en 0) sigue junto:
    # se unen los casos que comparten un caso del 04b
    padre = {}
    def raiz(a):
        while padre.get(a, a) != a:
            a = padre[a]
        return a
    for _, g in t[t["caso_id"].notna() & t["grupo"].notna()].groupby("grupo"):
        ids = sorted(set(g["caso_id"]))
        for o in ids[1:]:
            padre[raiz(o)] = raiz(ids[0])
    if padre:
        t["caso_id"] = t["caso_id"].map(lambda c: raiz(c) if pd.notna(c) else c)
    # 07 solo: los casos hechos solo de identidades del XML se juntan por celda (rut, anio, columna):
    # una cuenta mal en el XML rompe varias identidades, cada una con su dif
    solo07 = t[t["caso_id"].notna()].groupby("caso_id")["fuente"].agg(lambda f: set(f) == {"07"})
    ids07 = set(solo07[solo07].index)
    m07 = t["caso_id"].isin(ids07)
    if m07.any():
        prim = t[m07].groupby(["rut", "anio_doc", "columna"])["caso_id"].transform("min")
        t.loc[m07, "caso_id"] = prim
    # 03j: una cuenta cruzada en el XML rompe tambien sus identidades (07) con otras dif: un caso por celda
    # (solo los del XML: los del PDF con testigo fuerte y los error_cruce son su propio caso)
    x03j = t[(t["fuente"] == "03j") & (t["clase"] == "error") & (t["documento"] == "XML") & t["caso_id"].notna()]
    for (rut, anio, col), g in x03j.groupby(["rut", "anio_doc", "columna"]):
        # solo errores: una reclasificacion u otro hallazgo de la misma columna es otro caso
        mismo = t[(t["rut"] == rut) & (t["anio_doc"] == anio) & (t["columna"] == col) & t["caso_id"].notna()
                  & (t["documento"] == "XML") & t["clase"].isin(["error", "inmaterial"])]
        ids = set(mismo["caso_id"])
        t.loc[t["caso_id"].isin(ids), "caso_id"] = min(ids)
    # senales sin documento resuelto o "revisar": se pegan a un caso de la misma celda y |dif|
    casos = t[t["caso_id"].notna()]
    idx = {}
    for r in casos.itertuples():
        if str(r.forma).startswith(("titulo_otro", "glosa_otra", "monto_sin_glosa", "pagina_repetida",
                                    "inconsistencia", "pdf_sin_estados")):
            continue        # dif 0: no es una celda con monto a la que pegar senales
        idx.setdefault((r.rut, r.anio_doc, r.columna), []).append((r.adif, r.caso_id))
    def pegar():
        for i, r in t[t["caso_id"].isna() & (t["documento"].isin(["?", "PDF/XML"]) | (t["clase"] == "revisar"))
                      ].iterrows():
            hit = next((cid for a, cid in idx.get((r.rut, r.anio_doc, r.columna), []) if abs(a - r.adif) <= TOL),
                       None)
            if hit is not None:
                t.at[i, "caso_id"] = hit
    pegar()
    # 04 sin pareja: casos propios PDF/XML (misma celda y |dif|; redistribucion = uno por fondo-anio)
    resto = t[t["caso_id"].isna() & (t["documento"] == "PDF/XML") & t["clase"].isin(["error", "presentacion"])].copy()
    redis = resto["forma"].str.contains("redistribucion")
    resto.loc[redis, "clave"] = resto["rut"] + "|" + resto["anio_doc"].astype(str) + "|redistribucion"
    n = int(pd.to_numeric(t["caso_id"]).max()) if t["caso_id"].notna().any() else 0
    for _, g in resto.sort_values(["clave", "adif"]).groupby("clave", sort=False):
        prev = None
        for i, r in g.iterrows():
            if prev is None or (not redis[i] and r.adif - prev > TOL):
                n += 1
                idx.setdefault((r.rut, r.anio_doc, r.columna), []).append((r.adif, n))
            t.at[i, "caso_id"] = n
            prev = r.adif
    pegar()            # los 03b distintos del XML sin pareja pueden caer en un caso del 04
    return t.drop(columns="clave")


def tipificar(t):
    fus = fusiones()
    fus_n1 = fusiones_notas()
    out = []
    for cid, g in t[t["caso_id"].notna()].groupby("caso_id"):
        otras = (g["fuente"] != "04").any()
        e = g[(g["clase"] == "error") & ~((g["fuente"] == "04") & otras)]
        base = e if len(e) else g[g["clase"] == "presentacion"]
        if base.empty:
            base = g
        raiz = base.assign(_o=base["nivel"].map(NIVEL) + 10 * (base["fuente"] == "04")).sort_values("_o").iloc[0]
        d3f = g[(g["fuente"] == "03f") & (g["clase"] == "error")]
        if len(d3f):
            tipo = "error_" + d3f["documento"].iloc[0]    # el documento entero; la linea raiz dice cual
        elif len(e):
            docs = sorted(set(e["documento"]) - {"?"})
            if len(docs) > 1 and "PDF/XML" in docs:      # el 04 solo dice que difieren: manda el resto
                docs.remove("PDF/XML")
            tipo = "error_" + ("+".join(docs) if docs else "?")
            if set(g["fuente"]) == {"07"}:
                # Entre columnas ("... (act) = ... (ant)"): apertura del anio contra cierre del anterior;
                # puede venir del PDF (el XML lo copia: 3 de 7 en la muestra de precision). Por columna
                # (sumas, activo - pasivo, cruces): el XML no cuadra consigo mismo -> error del XML.
                tipo = ("error_continuidad" if g["linea"].astype(str).str.contains(r"\(act\)").any()
                        else "error_XML")
        else:
            f = str(raiz["forma"])
            tipo = ("desglose" if "desglose" in f else "rotulo" if "rotulo" in f else
                    "titulo_otro_estado" if "titulo_otro" in f else "glosa_otra_cuenta" if "glosa_otra" in f else
                    "monto_sin_glosa" if "sin_glosa" in f else "pagina_repetida" if "repetida" in f else
                    "difiere_envio_diario" if "eeff_vs_cmf" in f else
                    ("medicion_incoherente" if g["forma"].astype(str).str.contains("medicion_incoherente").any()
                     or not g["forma"].astype(str).str.contains("ajuste_mercado").any() else "ajuste_mercado_cmf")
                    if "medicion" in f or "ajuste_mercado" in f else
                    "inconsistencia_presentacion" if "inconsistencia" in f else
                    "cruce_pdf" if "cruce/pdf" in f else "cruce_persistente" if "cruce/persistente" in f else
                    "sin_cuenta_xml" if "sin_cuenta_xml" in f else
                    "nota_tir_metodo" if "circular1990/metodo" in f else
                    "referencia_nota" if "referencia_nota" in f else
                    "referencia_omitida" if "referencia_omitida" in f else
                    "nota_cuotas_serie" if "nota_cuotas/serie" in f else
                    "pdf_sin_estados" if "sin_estados" in f else
                    "documento_borrador" if "borrador" in f else
                    "desviacion_circular1990" if "circular1990" in f else
                    "glosa" if "glosa" in f else
                    "agregacion_xml" if "agregacion" in f else
                    "reexpresion" if "reexpresion" in f else "criterio" if "criterio" in f else "reclasificacion")
        # Fusion presentada en el saldo inicial (D-CU12): el quiebre de continuidad del anio de la
        # fusion es criterio revelado en notas, no error (vale solo para casos de continuidad)
        evid = pd.NA
        fz = fus.get((raiz["rut"], int(raiz["anio_doc"])))
        # continuidad del 03d ("continuidad/total") o del 07: el inicio contra el cierre anterior del ECP
        # ("ECP inicio total (act) = cierre (ant)") y contra el activo neto anterior del ESF
        # ("ECP inicio (act) = ESF activo neto (ant)"): la fusion rompe las dos con la misma dif
        # variacion_efectivo (03c) tambien: el efectivo del absorbido entra sin flujo y rompe la variacion
        es_cont = (g["linea"].astype(str).str.contains(r"continuidad|inicio.*=\s*(?:cierre|ESF activo neto)", regex=True)
                   | ((g["fuente"] == "03c") & (g["detalle"] == "variacion_efectivo"))).all()
        if fz and es_cont:
            tipo = "criterio"
            evid = f"fusion {fz.get('fecha', '')} {fz.get('absorbido', '')}: {fz.get('evidencia', '')}".strip()
        elif es_cont and tipo != "error_XML" and (raiz["rut"], int(raiz["anio_doc"])) in fus_n1:
            # Las notas del informe cuentan una fusion de ese anio (tanda 1 de precision, 2026-12-16): el
            # quiebre de continuidad es la fusion sumada al saldo inicial, no un error. Solo si el quiebre esta
            # en el PDF (o es la identidad del 07): si el PDF es continuo y solo el XML quiebra, la fusion no
            # lo explica y sigue siendo error del XML (un caso revisado asi en 2020).
            tipo = "posible_fusion"
            evid = "notas: " + fus_n1[(raiz["rut"], int(raiz["anio_doc"]))][:200]
        elif tipo == "error_PDF+XML" and es_cont:
            # Quiebre de continuidad en el PDF y en el XML a la vez, sin fusion registrada: en la muestra
            # de precision los 5 eran fusiones (D-CU12). Se revisa la nota antes de llamarlo error.
            tipo = "posible_fusion"
        elif tipo == "error_PDF/XML":
            # Solo dice que PDF y XML difieren en una linea, sin ancla ni otra etapa que diga cual:
            # en la muestra de precision 0 de 6 eran errores (lectura o presentacion distinta).
            tipo = "diferencia_pdf_xml"
        subtipo = ("ubicacion" if tipo.startswith("error") and len(e)
                   and e["forma"].astype(str).str.startswith("ubicacion").all() else "")
        out.append(dict(caso_id=cid, rut=raiz["rut"], anio_doc=raiz["anio_doc"], columna=raiz["columna"],
                        tipo=tipo, subtipo=subtipo, estado_raiz=raiz["estado"], linea_raiz=raiz["linea"], nivel=raiz["nivel"],
                        dif=g["adif"].max(), fuentes=",".join(sorted(set(g["fuente"]))),
                        n_senales=len(g), estados=",".join(sorted(set(g["estado"].dropna()))),
                        lineas=",".join(sorted(set(g["linea"])))[:200], evidencia=evid,
                        pagina=next((p for p in base.sort_values("nivel", key=lambda s: s.map(NIVEL))["pagina"]
                                     if pd.notna(p) and str(p) not in ("", "nan")), pd.NA)))
    return pd.DataFrame(out)

def agregar_localizacion(c):
    """03g: en la celda del caso (fondo-anio-columna-estado), cual cifra del PDF es la mala y con que
    evidencia (impreso, suma de lineas, como cierra el nivel superior, ancla, XML). Es evidencia para la
    revision y el informe: no cambia el tipo del caso. El arrastre se omite (repite al subtotal hijo)."""
    ruta = P / "localizacion.csv"
    if not ruta.exists():
        print("(sin localizacion.csv: correr el 03g)")
        return c
    loc = pd.read_csv(ruta, dtype={"rut": str})
    loc = loc[~loc["localizacion"].str.startswith("arrastre")]
    m = lambda v: "-" if pd.isna(v) else f"{v:,.0f}".replace(",", ".")
    loc["ev"] = [f"{s}: impreso {m(i)}, suma {m(su)}, padre cierra con {ci}, ancla {an}, XML {xs}"
                 for s, i, su, ci, an, xs in zip(loc["subtotal"], loc["impreso"], loc["suma_lineas"],
                                                 loc["cierra"], loc["ancla"], loc["xml_sigue"])]
    agg = (loc.groupby(["rut", "anio", "columna", "estado"])
           .agg(localizacion=("localizacion", lambda s: "+".join(sorted(set(s)))),
                repite_t1=("repite_t1", "any"), evidencia_loc=("ev", " ; ".join))
           .reset_index().rename(columns={"anio": "anio_doc", "estado": "estado_raiz"}))
    c = c.merge(agg, on=["rut", "anio_doc", "columna", "estado_raiz"], how="left")
    e = c[c["tipo"].astype(str).str.startswith("error")]
    print(f"03g: errores con localizacion {e['localizacion'].notna().sum()} de {len(e)}; "
          f"con la misma cifra en t y t+1 (emisor): {int(e['repite_t1'].fillna(False).astype(bool).sum())}")
    return c

def main():
    t = agrupar(senales())
    c = tipificar(t)
    c = c.merge(mecanismo(t), on="caso_id", how="left")      # contra que se comparo (comun/presentacion.py)
    enc = pd.read_csv(P / "encabezados.csv", dtype={"rut": str})
    enc = enc[enc["es_ultimo_envio"]][["rut", "anio", "nombre_agf"]].rename(columns={"anio": "anio_doc"})
    c = c.merge(enc, on=["rut", "anio_doc"], how="left")
    c = agregar_localizacion(c)
    c.to_csv(P / "casos_unicos.csv", index=False, encoding="utf-8-sig")
    t.to_csv(P / "casos_unicos_senales.csv", index=False, encoding="utf-8-sig")

    print("senales por fuente y clase:")
    print(pd.crosstab(t["fuente"], t["clase"], margins=True).to_string())
    err = c[c["tipo"].str.startswith("error")]
    print(f"\ncasos unicos: {len(c)} en {c[['rut', 'anio_doc']].drop_duplicates().shape[0]} fondo-anio"
          f"  (errores: {len(err)} en {err[['rut', 'anio_doc']].drop_duplicates().shape[0]} fondo-anio)")
    print("\ntipo x numero de fuentes:")
    c["n_fuentes"] = c["fuentes"].str.count(",") + 1
    print(pd.crosstab(c["tipo"], c["n_fuentes"], margins=True).to_string())
    print("\nerrores: combinaciones de fuentes mas frecuentes:")
    print(err["fuentes"].value_counts().head(12).to_string())
    print("\nerrores por anio del documento x estado raiz:")
    print(pd.crosstab(err["anio_doc"], err["estado_raiz"], margins=True).to_string())
    sin = t[t["caso_id"].isna() & (t["documento"] == "?") & (t["clase"] == "revisar")]
    lect = t[t["clase"] == "lectura"]
    print(f"\nsin resolver (03b distinto del XML sin pareja): {len(sin)} senales en "
          f"{sin[['rut', 'anio_doc']].drop_duplicates().shape[0]} fondo-anio")
    print(f"cota superior: senales de lectura {len(lect)} en {lect[['rut', 'anio_doc']].drop_duplicates().shape[0]} "
          f"fondo-anio (si todas fueran error)")
    can = pd.read_csv(P / "candidatos.csv", dtype={"rut": str})
    can = can[can["revision"] != "observacion_inmaterial"]
    con = set(zip(c["rut"], c["anio_doc"]))
    solo04 = can[[(r, a) not in con for r, a in zip(can["rut"], can["anio"])]]
    print(f"contexto 04: {len(can)} candidatos materiales; {len(solo04)} sin ningun caso de otra etapa "
          f"(gravedad_auto: {(solo04['revision'] == 'gravedad_auto').sum()})")

    print("\nvalidacion con casos conocidos:")
    for rut, anio, esperado in casos_conocidos("04c"):
        x = c[(c["rut"] == rut) & (c["anio_doc"] == anio)]
        print(f"  {rut} {anio}: " + ("; ".join(f"{r.tipo} {r.estado_raiz}/{r.linea_raiz} [{r.fuentes}] "
                                             f"dif {r.dif:,.0f}" for r in x.itertuples()) or "sin caso"))
        print(f"      esperado: {esperado}")
    print(f"\nsalida: {P / 'casos_unicos.csv'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
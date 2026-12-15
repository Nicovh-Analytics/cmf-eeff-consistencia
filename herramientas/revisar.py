"""Revision manual asistida de una planilla de casos del 03b o del 03c.

Uso (desde la raiz del repo):
    python run.py --revisar verificacion/muestra_03b_esf_eri.xlsx     (si lo agregas a run.py)
    PYTHONPATH=. python herramientas/revisar.py verificacion/muestra_03b_esf_eri.xlsx
    PYTHONPATH=. python herramientas/revisar.py verificacion/muestra_03b_esf_eri.xlsx --todos

Por cada fila sin veredicto:
  1. si existe la ficha del fondo-anio (verificacion/fichas/{rut}_{anio}.xlsx, del 06_ficha) abre la
     ficha; el PDF se abre con p y el XML con v. Sin ficha, abre el PDF del caso en la pagina del
     subtotal (Edge, que respeta #page=N);
     en planillas del 03c (columna "identidad"), una pestana por cada pagina involucrada;
  2. muestra lo que leyo el 03b (subtotal impreso, suma de lineas, XML y detalle) o,
     en el 03c, cada termino de la identidad en PDF y XML lado a lado;
  3. pide el veredicto con una tecla y una nota opcional.
Guarda la planilla despues de CADA respuesta: se puede cortar con q y retomar.
Solo escribe las columnas veredicto / doc_con_error / nota de la planilla.

Planilla del testigo de la nota (muestra_nota.py: columna pagina_nota): abre el PDF en la pagina del estado
y en la de cada nota que trae la cifra; teclas x=XML, e=PDF, r=reclasificacion, n=no_se; el comentario va
a la columna comentario. a / f abren el PDF del anio anterior / siguiente (el vecino de la columna anterior
es t-1; el de la actual, t+1).

Planilla de casos del 04c (columna estado_raiz): abre el PDF en la pagina y, si el caso compara documentos,
el XML; muestra si las sumas del estado cuadran en el PDF y en el XML, y la cuenta del caso en ambos (si el monto
esta en otra linea, en cual). --ciego oculta el tipo y la clase que asigno el pipeline.

Planilla de lectura (muestra_lectura.py: columnas etapa y causa): muestra PDF y XML termino a termino y
el detalle, y la tecla escribe la CAUSA (g d c n a r o) en vez del veredicto.
"""
import os
import re
import subprocess
import sys
from pathlib import Path

import pandas as pd

from config import CMF_HOME, RAIZ

DIR_FICHAS = RAIZ / "verificacion" / "fichas"

VEREDICTOS = {"e": "error_pdf", "x": "error_xml", "l": "lectura", "o": "otro",
              "1": "error_pdf", "2": "error_xml", "3": "lectura", "4": "otro"}
DOC = {"e": "PDF", "x": "XML", "1": "PDF", "2": "XML"}
NOTA = {"x": "XML", "e": "PDF", "r": "reclasificacion", "n": "no_se",
        "1": "XML", "2": "PDF", "3": "reclasificacion", "4": "no_se"}
HALLAZGO = {"h": "hallazgo", "e": "error_pdf", "x": "error_xml", "l": "lectura", "o": "otro", "n": "no_se",
            "1": "hallazgo", "2": "error_pdf", "3": "error_xml", "4": "lectura", "5": "otro", "6": "no_se"}
CAUSAS = {"g": "glosa_pegada", "d": "desfase", "c": "columna", "n": "digitos", "a": "apertura",
          "r": "error_real", "o": "otro"}


def cargar_subtotales():
    """Configuracion de subtotales del 03b (codigo XML y partes), para mostrar el XML."""
    import importlib
    try:
        return importlib.import_module("validaciones.estructura.03b_estructura").SUBTOTALES
    except Exception as e:                      # la revision sigue sin el bloque XML
        print(f"(sin detalle XML: no se pudo leer la configuracion del 03b: {e})")
        return {}


def monto(v):
    return "-" if pd.isna(v) else f"{v:,.0f}".replace(",", ".")


def abrir_pdf(ruta, pagina=None):
    """Abre el PDF en Edge en la pagina indicada; si falla, con el visor por defecto."""
    if not ruta.exists():
        print(f"  (no existe {ruta})")
        return
    url = ruta.resolve().as_uri() + (f"#page={int(pagina)}" if pd.notna(pagina) else "")
    try:
        subprocess.Popen(["cmd", "/c", "start", "", "msedge", url])
    except OSError:
        os.startfile(ruta)              # sin pagina, pero al menos abre


def abrir_xml(ruta):
    """Abre el XML en VS Code (Edge no muestra los XML con caracteres fuera de su encoding declarado).
    Los XML de la CMF vienen en una sola linea: se abre una copia indentada en la carpeta temporal
    (el original no se toca)."""
    if not ruta or not ruta.exists():
        print(f"  (no existe {ruta})")
        return
    import tempfile
    from xml.dom import minidom
    try:
        txt = minidom.parse(str(ruta)).toprettyxml(indent="  ")
        copia = Path(tempfile.gettempdir()) / "revisar_xml" / f"{ruta.parent.parent.name}_{ruta.parent.name}_{ruta.name}"
        copia.parent.mkdir(exist_ok=True)
        copia.write_text("\n".join(l for l in txt.splitlines() if l.strip()), encoding="utf-8")
        txt, ruta = None, copia
    except Exception as e:                          # XML mal formado: se abre el original
        print(f"  (no se pudo indentar: {e}; abro el original)")
    try:
        subprocess.Popen(["cmd", "/c", "code", str(ruta)])
    except OSError:
        os.startfile(ruta)


def guardar(df, planilla):
    while True:
        try:
            df.to_excel(planilla, index=False)
            return
        except PermissionError:
            input(f"  {planilla.name} esta abierto en Excel: cierralo y presiona Enter ")


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    planilla = Path(sys.argv[1])
    df = pd.read_excel(planilla, dtype={"rut": str})
    modo_lect = {"etapa", "causa"} <= set(df.columns)     # revision_lectura.xlsx
    modo_nota = "pagina_nota" in df.columns                # revision_nota.xlsx (muestra_nota.py)
    modo_hall = "que_verificar" in df.columns              # revision_hallazgos.xlsx (muestra_hallazgos.py)
    COL, TECLAS = (("causa", CAUSAS) if modo_lect else ("veredicto", NOTA) if modo_nota
                   else ("veredicto", HALLAZGO) if modo_hall else ("veredicto", VEREDICTOS))
    NOTA_COL = "comentario" if modo_nota else "nota"
    cols_txt = (COL, "nota") if modo_lect else ("veredicto", "comentario") if modo_nota else \
        ("veredicto", "doc_con_error", "nota")
    for c in cols_txt:
        df[c] = df[c].fillna("").astype(str).replace("nan", "") if c in df else ""

    res = pd.read_csv(CMF_HOME / "procesado" / "cruce_resumen.csv",
                      dtype={"rut": str}, usecols=["rut", "anio", "pdf"])
    pdfs = {(r.rut, int(r.anio)): r.pdf for r in res.itertuples() if isinstance(r.pdf, str)}
    enc = pd.read_csv(CMF_HOME / "procesado" / "encabezados.csv", dtype={"rut": str},
                      usecols=["rut", "anio", "archivo", "es_ultimo_envio"])
    xmls = {(r.rut, int(r.anio)): r.archivo for r in enc[enc["es_ultimo_envio"]].itertuples()}

    # XML: solo las cuentas sin serie de los fondos de la planilla (se lee una vez)
    modo_03c = "identidad" in df.columns or "chequeo" in df.columns   # 03c/03d: PDF y XML por termino
    modo_03d = "chequeo" in df.columns or modo_lect
    modo_comp = "pagina_t1" in df.columns       # 03e / 04b: PDF y XML de t y del comparativo de t+1
    # cambios del 04c (verificacion/cambios_04c.py): el caso y sus senales (casos_unicos_senales.csv)
    modo_04c = "estado_raiz" in df.columns and not modo_lect
    sen_04c, otros_fa = {}, {}
    if modo_04c:
        u = pd.read_csv(CMF_HOME / "procesado" / "casos_unicos.csv", dtype={"rut": str})
        sn = CMF_HOME / "procesado" / "casos_unicos_senales.csv"
        sn = pd.read_csv(sn, dtype={"rut": str}, low_memory=False) if sn.exists() else pd.DataFrame()
        for r_ in u.itertuples():
            k_ = (r_.rut, int(r_.anio_doc), str(r_.columna), str(r_.estado_raiz), str(r_.linea_raiz), str(r_.tipo))
            sen_04c.setdefault(k_, []).append(r_.caso_id)
            # otros casos del mismo fondo-anio (errores y hallazgos de la parte 1; sin notas)
            if not str(r_.tipo).startswith(("referencia_", "nota_", "desviacion_")):
                otros_fa.setdefault((r_.rut, int(r_.anio_doc)), []).append(r_)
    subtotales, xml = {}, {}
    # 04c (revision 2026-12-09): panel de cuadre del estado (PDF y XML) y monto de la linea en ambos documentos
    cuadre_pdf, ident_03c, renglones, ecp_chk, ecp_cel, xml_ser = {}, {}, {}, {}, {}, {}
    if modo_04c:
        ruts = set(df["rut"])
        e_ = pd.read_csv(CMF_HOME / "procesado" / "estructura_efe.csv", dtype={"rut": str},
                         usecols=["rut", "anio", "subtotal", "columna", "ubicado", "subtotal_pdf", "suma_lineas_pdf"])
        for q in e_[e_["rut"].isin(ruts) & e_["ubicado"].astype(str).isin(["True", "true", "1"])].itertuples():
            cuadre_pdf.setdefault((q.rut, int(q.anio), q.columna), []).append((q.subtotal, q.subtotal_pdf, q.suma_lineas_pdf))
        i_ = CMF_HOME / "procesado" / "identidades.csv"
        if i_.exists():
            # usecols como lista (con una funcion y low_memory, pandas falla al unir trozos de tipos mixtos)
            cols_i = [c for c in pd.read_csv(i_, nrows=0).columns
                      if c in {"rut", "anio", "identidad", "columna", "cuadra_pdf", "cuadra_xml", "dif_pdf", "dif_xml"}]
            i_ = pd.read_csv(i_, dtype={"rut": str}, usecols=cols_i, low_memory=False)
            for q in i_[i_["rut"].isin(ruts)].itertuples():
                ident_03c.setdefault((q.rut, int(q.anio), q.columna), []).append(
                    (q.identidad, getattr(q, "dif_pdf", None), getattr(q, "dif_xml", None)))
        # ECP: chequeos del 03d (PDF, con sus terminos) y celdas por serie; XML por serie
        ecp_chk, ecp_cel, xml_ser = {}, {}, {}
        c_ = CMF_HOME / "procesado" / "ecp_chequeos.csv"
        if c_.exists():
            c_ = pd.read_csv(c_, dtype={"rut": str}, low_memory=False,
                             usecols=["rut", "anio", "columna", "pagina", "chequeo", "col", "pdf", "xml", "dif", "cuadra"])
            for q in c_[c_["rut"].isin(ruts)].itertuples():
                ecp_chk.setdefault((q.rut, int(q.anio), q.columna), []).append(q)
        c_ = CMF_HOME / "procesado" / "ecp_celdas.csv"
        if c_.exists():
            for ch in pd.read_csv(c_, dtype={"rut": str}, usecols=["rut", "anio", "columna", "k", "serie", "codigo", "valor"],
                                  chunksize=500_000, low_memory=False):
                for q in ch[ch["rut"].isin(ruts)].itertuples():
                    ecp_cel.setdefault((q.rut, int(q.anio), q.columna, str(q.codigo)), []).append((q.serie, q.valor))
        cs_ = pd.read_csv(CMF_HOME / "procesado" / "cuentas.csv", dtype={"rut": str, "serie": str},
                          usecols=["rut", "anio", "contexto", "codigo", "serie", "valor"])
        cs_ = cs_[cs_["serie"].notna() & cs_["rut"].isin(ruts) & cs_["codigo"].str.endswith("PorSerie")]
        for q in cs_.itertuples():
            xml_ser[(q.rut, int(q.anio), q.contexto, q.codigo, q.serie)] = q.valor
        r_ = CMF_HOME / "procesado" / "renglones_pdf.csv"
        if r_.exists():
            for ch in pd.read_csv(r_, dtype={"rut": str}, usecols=["rut", "anio", "estado", "glosa", "actual", "anterior",
                                                                    "codigo"], chunksize=500_000, low_memory=False):
                for q in ch[ch["rut"].isin(ruts)].itertuples():
                    renglones.setdefault((q.rut, int(q.anio), q.estado), []).append((q.glosa, q.codigo, q.actual, q.anterior))
    # 03d: cifras por serie del XML, para los casos de serie (el 03d no empareja nombres de series)
    ECP = {"inicio": "ActivoNetoAtribuibleALosParticipesAl01DeEnero", "aportes": "AportesDeCuotas",
           "rescates": "RescateDeCuotas", "neto": "AumentoNetoOriginadoPorTransaccionesDeCuotas",
           "res_antes": "AumentoDisminucionDelActivoNetoAtribuibleAParticipesOriginadasPorActividadesDeLaOperacionAntesDeDistribucionDeBeneficios",
           "res_despues": "AumentoDisminucionDelActivoNetoAtribuibleAParticipesOriginadasPorActividadesDeLaOperacionDespuesDeDistribucionDeBeneficios",
           "cierre": "ActivoNetoAtribuibleAParticipesAl31DeDiciembreValorCuota"}
    xml_serie = {}
    if modo_03d:
        cs = pd.read_csv(CMF_HOME / "procesado" / "cuentas.csv", dtype={"rut": str, "serie": str},
                         usecols=["rut", "anio", "contexto", "codigo", "serie", "valor"])
        cs = cs[cs["serie"].notna() & cs["rut"].isin(set(df["rut"]))
                & cs["codigo"].isin({c + "PorSerie" for c in ECP.values()})]
        for r_ in cs.itertuples():
            xml_serie.setdefault((r_.rut, int(r_.anio), r_.contexto, r_.codigo), []).append((r_.serie, r_.valor))
    if not modo_03c and not modo_nota:
        subtotales = cargar_subtotales()
        cta = pd.read_csv(CMF_HOME / "procesado" / "cuentas.csv", dtype={"rut": str, "serie": str},
                          usecols=["rut", "anio", "contexto", "codigo", "serie", "valor"])
        cta = cta[cta["serie"].isna() & cta["rut"].isin(set(df["rut"]))]
        xml = {(r.rut, int(r.anio), r.contexto, r.codigo): r.valor for r in cta.itertuples()}

    def terminos(texto):
        """'total_activo=123 | activo_neto=45.0' -> {'total_activo': 123.0, ...}"""
        out = {}
        for t in str(texto).split(" | "):
            if "=" in t:
                k, v = t.rsplit("=", 1)
                out[k.strip()] = float(v) if v.strip() not in ("", "None", "nan") else None
        return out

    def mostrar_series(r):
        """Valores por serie del XML para la fila del caso, marcando el impreso y el esperado."""
        det = str(r.get("detalle", ""))
        m = re.search(r"celda (\w+)/serie_\d+: impreso (-?[\d,]+), cuadraria con (-?[\d,]+)", det)
        fila = m.group(1) if m else next(iter(terminos(r.get("pdf"))), None)
        if fila not in ECP:
            return
        imp, esp = (float(m.group(i).replace(",", "")) for i in (2, 3)) if m else (None, None)
        ctx = "PeriodoActual" if r["columna"] == "actual" else "PeriodoAnterior"
        vals = xml_serie.get((r["rut"], int(r["anio"]), ctx, ECP[fila] + "PorSerie"), [])
        print(f"   XML por serie, fila '{fila}' ({ctx}):" + ("" if vals else " (sin datos por serie)"))
        for serie, v in vals:
            marca = ("  <- igual al impreso" if imp is not None and abs(abs(v) - abs(imp)) <= 2 else
                     "  <- igual al que cuadraria" if esp is not None and abs(abs(v) - abs(esp)) <= 2 else "")
            print(f"      {serie:<20} {monto(v):>16}{marca}")

    def mostrar_03c(r):
        distintos = set(str(r.get("terminos_distintos_xml", r.get("distintos", ""))).split(","))
        print(f"  dif PDF {monto(r.get('dif_pdf', r.get('dif')))} | dif XML {monto(r.get('dif_xml'))}"
              f"   (cuadra_pdf={r.get('cuadra_pdf', r.get('cuadra'))}, cuadra_xml={r.get('cuadra_xml')})")
        print(f"     {'termino':<22} {'PDF':>16} {'XML':>16}")
        tp, tx = terminos(r.get("pdf")), terminos(r.get("xml"))
        if modo_comp:       # 'pdf_t=..' / 'xml_t=..' -> mismas claves 't', 't1'
            tp = {re.sub(r"^pdf_", "", k): v for k, v in tp.items()}
            tx = {re.sub(r"^xml_", "", k): v for k, v in tx.items()}
            tp = {{"t": "anio t", "t1": "comparativo t+1"}.get(k, k): v for k, v in tp.items()}
            tx = {{"t": "anio t", "t1": "comparativo t+1"}.get(k, k): v for k, v in tx.items()}
        for k in tp:
            marca = "  <- distinto" if k in distintos else ""
            print(f"     {k:<22} {monto(tp[k]):>16} {monto(tx.get(k)):>16}{marca}")

    def cuadre_estado(rut, anio, estado, columna, serie=None, pdf_serie=None):
        """Cada suma del estado con su total y su suma, en PDF y en XML (para validar a la vista aunque cuadre).
        PDF: subtotales del 03b, identidades del 03c (su diferencia) y chequeos del ECP del 03d (sus terminos).
        XML: las reglas de suma y cruce del catalogo que tocan el estado (las mismas del 07); en el ECP, tambien
        las de la serie del caso."""
        import catalogo
        ctx = "PeriodoActual" if columna == "actual" else "PeriodoAnterior"
        ok = lambda d: "ok" if pd.notna(d) and abs(d) <= 1 else ("-" if pd.isna(d) else f"NO (dif {monto(d)})")  # noqa: E731
        print(f"  cuadre {estado} ({columna}):{'':<24}{'total':>16}{'suma':>16}")
        for sub, imp, suma in cuadre_pdf.get((rut, anio, columna), []):
            try:
                est_sub = catalogo.subtotal_03b(sub)["estado"]
            except IndexError:                       # aumento_neto, evolucion_efectivo: sin regla con clave_03b
                est_sub = "EFE"
            if est_sub == estado:
                d = suma - imp if pd.notna(imp) and pd.notna(suma) else None
                print(f"    PDF {sub[:30]:<30}{monto(imp):>16}{monto(suma):>16}  {ok(d)}")
        for ide, dp, dx in ident_03c.get((rut, anio, columna), []):
            if estado[:3] in ("ESF", "ERI", "EFE"):
                print(f"    PDF identidad {ide[:20]:<20}{'':>32}  {ok(dp)}  | XML {ok(dx)}")
        if estado == "ECP":
            for q in ecp_chk.get((rut, anio, columna), []):
                if q.chequeo == "suma_series":           # suma de las series = total, por fila: solo las que no cuadran
                    if pd.notna(q.dif) and abs(q.dif) <= 1:
                        continue
                elif q.col != "total" and not (pdf_serie and q.col == pdf_serie):
                    continue
                terms = " ".join(f"{k}={monto(float(v)) if v not in ('None', 'nan', '') else '-'}"
                                 for k, v in (x.split("=", 1) for x in str(q.pdf).split(" | ") if "=" in x))
                print(f"    PDF ECP {q.chequeo}/{q.col}: {terms}  {ok(q.dif)}")
        rg = catalogo.reglas()
        rg = rg[rg["tipo"].isin(["suma", "cruce"]) & (rg["activa"] == "si")]

        def val(term, por_serie=None):
            for alt in term.split("|"):
                cod = alt.split(":", 1)[1]
                v = (xml_ser.get((rut, anio, ctx, cod + "PorSerie", por_serie)) if por_serie
                     else xml.get((rut, anio, ctx, cod)))
                if v is not None:
                    return v
            return None
        for f_ in rg.itertuples():
            ests = {x.split(":", 1)[0] for x in [f_.total] + [x for _, x in catalogo.terminos(f_.partes)]}
            if estado not in ests:
                continue
            for por_serie in ([None] + ([serie] if serie and ests == {"ECP"} else [])):
                tot = val(f_.total, por_serie)
                partes = [(s, val(x, por_serie)) for s, x in catalogo.terminos(f_.partes)]
                if tot is None or all(v is None for _, v in partes):
                    continue
                suma = sum(s * (v or 0) for s, v in partes)
                nom = f_.nombre[:30] if not por_serie else f"{f_.nombre[:22]} [{por_serie[:6]}]"
                print(f"    XML {nom:<30}{monto(tot):>16}{monto(suma):>16}  {ok(suma - tot)}")

    def monto_linea(rut, anio, estado, codigo, columna):
        """La cuenta del caso en PDF y XML lado a lado; si no coinciden, donde esta cada monto en el otro documento."""
        if not re.fullmatch(r"[A-Z][A-Za-z]+", str(codigo)):
            return                                   # lineas del ECP o identidades: no son una cuenta
        ctx = "PeriodoActual" if columna == "actual" else "PeriodoAnterior"
        idx = 2 if columna == "actual" else 3
        rs = renglones.get((rut, anio, estado), [])
        vx = xml.get((rut, anio, ctx, codigo))
        pdf_l = [q for q in rs if q[1] == codigo]
        vp = pdf_l[0][idx] if pdf_l else None
        glosa = pdf_l[0][0] if pdf_l else "(sin renglon con ese codigo)"
        print(f"  linea {codigo[:50]}:")
        print(f"    PDF {monto(vp):>16}  '{str(glosa)[:60]}'")
        print(f"    XML {monto(vx):>16}")
        def igual(a_, b_):
            return pd.notna(a_) and pd.notna(b_) and abs(abs(a_) - abs(b_)) <= 1
        if igual(vp, vx) or (pd.isna(vp) and pd.isna(vx)):
            return
        if pd.notna(vx) and vx:                      # el monto del XML, en que renglon del PDF esta
            for g_, c_, a_, b_ in rs:
                if igual((a_, b_)[idx - 2], vx) and c_ != codigo:
                    print(f"      el {monto(vx)} del XML esta en el PDF en '{str(g_)[:50]}' ({c_})")
        if pd.notna(vp) and vp:                      # el monto del PDF, en que cuenta del XML esta
            for (r0, a0, c0, cod), v in xml.items():
                if (r0, a0, c0) == (rut, anio, ctx) and cod != codigo and igual(v, vp):
                    print(f"      el {monto(vp)} del PDF esta en el XML como {cod[:55]}")

    def mostrar_xml(rut, anio, subtotal, columna):
        cfg = subtotales.get(subtotal)
        if not cfg:
            return
        ctx = "PeriodoActual" if columna == "actual" else "PeriodoAnterior"
        print(f"   XML ({ctx}):")
        for c in cfg["partes"]:
            v = xml.get((rut, anio, ctx, c))
            if v:                                # solo partidas con monto
                print(f"      {c[:45]:<45} {monto(v):>16}")
        print(f"      {'= ' + cfg['codigo'][:43]:<45} {monto(xml.get((rut, anio, ctx, cfg['codigo']))):>16}")

    def ruta_xml(rut, anio):
        nombre = xmls.get((rut, anio))
        return CMF_HOME / "archivos" / rut / str(anio) / nombre if nombre else None

    def ruta_pdf(rut, anio):
        nombre = pdfs.get((rut, anio))
        return CMF_HOME / "archivos" / rut / str(anio) / nombre if nombre else None

    todos = "--todos" in sys.argv
    ciego = "--ciego" in sys.argv          # 04c: sin el tipo ni la clase del pipeline (revision sin sesgo)
    casos = list(df.index) if todos else list(df.index[df[COL].str.strip() == ""])
    print(f"{len(casos)} casos {'(todos)' if todos else 'pendientes'} de {len(df)}.\n  Teclas: "
          + ", ".join(f"{k}={v}" for k, v in TECLAS.items())
          + "\n  p=PDF del caso en su pagina, v=ver XML en VS Code (t y t+1 en planillas de comparativos),"
            " a / f = PDF anio anterior / siguiente, va / vf = XML anio anterior / siguiente,"
            " b=volver al caso anterior,"
            " s=saltar, q=guardar y salir")

    pos = 0
    while 0 <= pos < len(casos):
        i = casos[pos]
        r = df.loc[i]
        anio = int(r["anio"])
        if modo_04c and pd.isna(r.get("pagina")) and ecp_chk.get((r["rut"], anio, str(r["columna"]))):
            r = r.copy()                             # casos del ECP sin pagina: la del bloque del 03d
            r["pagina"] = ecp_chk[(r["rut"], anio, str(r["columna"]))][0].pagina
        if modo_nota:
            print(f"\n[{pos + 1}/{len(casos)}] {r['rut']} {anio}  {r['estado']} ({r['columna']})  [{r['grupo']}]"
                  f"  pag. estado {r.get('pagina_estado', '?')}")
            print(f"  el PDF rotula   {r['cuenta_pdf (a)']}")
            print(f"  el XML la pone  {r['cuenta_xml (b)']}")
            print(f"  cifra {monto(r.get('pdf'))} | XML en a {monto(r.get('xml_a'))} | "
                  f"cuentas en la celda {r.get('cuentas_en_celda', 1)}")
            print(f"  testigos: {r.get('testigos', '') or '-'} | nota con la cifra: {r.get('pagina_nota', '') or '-'}")
            vec = "t+1 (comparativo)" if r["columna"] == "actual" else "t-1 (cierre)"
            print(f"  vecino {vec}: XML en a {monto(r.get('xml_vecino'))} | PDF en a {monto(r.get('pdf_vecino'))}"
                  f" | PDF en b {monto(r.get('pdf_vecino_b'))} | mismo cruce {r.get('anios_mismo_cruce', '')} anios")
        elif modo_lect:
            print(f"\n[{pos + 1}/{len(casos)}] {r['rut']} {anio}  {r['etapa']} {r['que']} ({r['columna']})"
                  f"  pag. {r.get('pagina', '?')}")
            tp, tx = terminos(r.get("pdf")), terminos(r.get("xml"))
            print(f"     {'termino':<22} {'PDF':>16} {'XML':>16}")
            for k in dict.fromkeys([*tp, *tx]):
                print(f"     {k:<22} {monto(tp.get(k)):>16} {monto(tx.get(k)):>16}")
            print("   detalle:")
            for linea in str(r.get("detalle", "")).split(" | "):
                print("     ", linea)
            if r["etapa"] == "03b":
                mostrar_xml(r["rut"], anio, str(r["que"]).removeprefix("no suma: "), r["columna"])
            elif r["etapa"] == "03d":
                chequeo, col = (str(r["que"]).split("/", 1) + [""])[:2]
                if col != "total" or chequeo == "suma_series":
                    mostrar_series(r)
        elif modo_04c:
            tipo_ = "" if ciego else f" {r['tipo']}"
            print(f"\n[{pos + 1}/{len(casos)}] {r['rut']} {anio}  {r['estrato']}{tipo_} "
                  f"{r['estado_raiz']}/{r['linea_raiz']} ({r['columna']})  pag. {r.get('pagina', '?')}")
            print(f"  dif {monto(r.get('dif'))}" + ("" if ciego else f" | {r.get('ahora', '') or '-'}"))
            est_ = str(r["estado_raiz"])
            if est_ in ("ESF", "ERI", "EFE", "ECP"):
                serie_, col_pdf = None, None
                lr_ = str(r["linea_raiz"])
                lin_ = str(r.get("lineas", ""))
                m_k = re.search(r"serie_\d+", lr_ + "," + lin_)
                m_n = re.search(r"PorSerie/([^,]+)", lr_ + "," + lin_)
                if est_ == "ECP" and m_k and "PorSerie/" not in lr_:  # p. ej. transacciones/serie_5
                    col_pdf, serie_ = m_k.group(0), (m_n.group(1) if m_n else None)
                    print(f"  serie del PDF {col_pdf}" + (f" = {serie_} en el XML" if serie_ else ""))
                if est_ == "ECP" and "PorSerie/" in lr_:            # p. ej. AportesDeCuotasPorSerie/CLASICA
                    cod_, serie_ = lr_.split("/", 1)
                    ctx_ = "PeriodoActual" if str(r["columna"]) == "actual" else "PeriodoAnterior"
                    vx_ = xml_ser.get((r["rut"], anio, ctx_, cod_, serie_))
                    cand = ecp_cel.get((r["rut"], anio, str(r["columna"]), cod_), [])
                    m_ = re.search(r"pdf~(-?[\d.]+)", " ".join(str(x) for x in sn[sn["caso_id"].isin(
                        sen_04c.get((r["rut"], anio, str(r["columna"]), est_, lr_, str(r["tipo"])), []))]["detalle"])) \
                        if len(sn) else None
                    ref = float(m_.group(1)) if m_ else vx_
                    if cand and ref is not None:                     # la columna del PDF con el monto de la serie
                        col_pdf = min(cand, key=lambda c: abs((c[1] or 0) - ref))[0]
                    print(f"  serie {serie_}: XML {monto(vx_)} | PDF {monto(ref) if m_ else '-'} (columna {col_pdf or '?'})")
                # identidades entre columnas (inicio act = cierre ant): se miran las dos columnas
                cols_ = ["actual", "anterior"] if "(act)" in lr_ and "(ant)" in lr_ else [str(r["columna"])]
                for c_ in cols_:
                    cuadre_estado(r["rut"], anio, est_, c_, serie_, col_pdf)
            monto_linea(r["rut"], anio, str(r["estado_raiz"]), str(r["linea_raiz"]), str(r["columna"]))
            otros_ = [o for o in otros_fa.get((r["rut"], anio), [])
                      if not (str(o.estado_raiz) == str(r["estado_raiz"]) and str(o.linea_raiz) == str(r["linea_raiz"])
                              and str(o.columna) == str(r["columna"]))]
            if otros_:
                print(f"  otros casos del fondo-anio ({len(otros_)}):")
                for o in sorted(otros_, key=lambda o: -abs(o.dif) if pd.notna(o.dif) else 0)[:8]:
                    tipo_o = "" if ciego else f"{o.tipo:<20} "
                    print(f"    {tipo_o}{o.estado_raiz}/{str(o.linea_raiz)[:45]} ({o.columna}) dif {monto(o.dif)}")
            if modo_hall:
                print(f"  verificar: {r.get('que_verificar', '')}")
                print("  teclas: h hallazgo correcto | e error del PDF | x error del XML | l lectura nuestra | "
                      "o nada (falso) | n no se")
            print(f"  lineas: {r.get('lineas', '')}")
            ids = sen_04c.get((r["rut"], anio, str(r["columna"]), str(r["estado_raiz"]), str(r["linea_raiz"]),
                               str(r["tipo"])), [])
            if ids and len(sn):
                x_ = sn[sn["caso_id"].isin(ids)]
                print("  senales del caso:")
                for q in x_.itertuples():
                    clase_ = "" if ciego else f"[{q.clase}] "
                    print(f"    {clase_}{q.estado}/{q.linea} ({q.columna}) dif {monto(q.dif)}: {str(q.detalle)[:160]}")
            elif r["estrato"] == "se_va":
                print("  (ya no esta como error: ver 'hoy'; las senales de la foto no se guardan)")
            if "04b" in str(r.get("fuentes", "")) or str(r.get("mecanismo", "")) == "entre_anios":
                print("  compara con otro anio: f / vf = PDF / XML t+1, a / va = t-1")
        elif modo_03c:
            que = r["identidad"] if "identidad" in r else f"ECP {r['chequeo']} / {r['col']}"
            print(f"\n[{pos + 1}/{len(casos)}] {r['rut']} {anio}  {que} ({r['columna']})"
                  f"  pag. {r.get('paginas', r.get('pagina', '?'))}  [{r.get('estrato', '')} {r.get('clase', '')}]")
            if str(r.get("detalle", "")).strip() not in ("", "nan"):
                print(f"  detalle: {r['detalle']}")
            mostrar_03c(r)
            if modo_03d and (r["col"] != "total" or r["chequeo"] == "suma_series"):
                mostrar_series(r)
        else:
            print(f"\n[{pos + 1}/{len(casos)}] {r['rut']} {anio}  {r.get('subtotal', '')} ({r.get('columna', '')})"
                  f"  pag. {r.get('pagina', '?')}  [{r.get('clase', '')}, {r.get('patron', '')}]")
            print(f"  impreso {monto(r.get('subtotal_pdf'))} | suma lineas {monto(r.get('suma_lineas_pdf'))}"
                  f" | XML {monto(r.get('subtotal_xml'))} | dif {monto(r.get('dif'))}")
            print("   PDF (lineas sumadas):")
            for linea in str(r.get("detalle", "")).split(" | "):
                print("     ", linea)
            mostrar_xml(r["rut"], anio, r.get("subtotal"), r.get("columna"))
        if r[COL].strip():
            print(f"  ya revisado: {r[COL]}  |  {NOTA_COL}: {r[NOTA_COL] or '-'}")

        pdf = ruta_pdf(r["rut"], anio)
        anio_t = int(r["anio_t"]) if modo_comp and "anio_t" in r and pd.notna(r["anio_t"]) else anio

        def abrir_pdfs_caso():
            if modo_comp:
                # los dos PDF involucrados: t en la pagina de la linea, t+1 en la del comparativo
                pag_t = r["pagina_t"] if "pagina_t" in r else str(r.get("paginas", "")).split(",")[0]
                for a_, p_ in ((anio_t, pag_t), (anio_t + 1, r.get("pagina_t1"))):
                    ruta = ruta_pdf(r["rut"], a_)
                    p_ = int(float(p_)) if pd.notna(p_) and str(p_).strip() not in ("", "<NA>", "nan") else None
                    abrir_pdf(ruta, p_) if ruta else print(f"  (sin PDF de {a_})")
            elif not pdf:
                print("  (sin PDF en cruce_resumen)")
            elif modo_nota:
                pags = [r.get("pagina_estado")] + [int(x) for x in re.findall(r"p(\d+)", str(r.get("pagina_nota", "")))]
                for p_ in dict.fromkeys(pags):
                    p_ = int(float(p_)) if pd.notna(p_) and str(p_).strip() not in ("", "nan") else None
                    abrir_pdf(pdf, p_)
            elif modo_03c or modo_lect:
                for p in str(r.get("paginas", r.get("pagina", ""))).replace(".0", "").split(","):     # ESF y EFE pueden estar en paginas distintas
                    abrir_pdf(pdf, int(p) if p.strip().isdigit() else None)
            else:
                abrir_pdf(pdf, r.get("pagina"))

        # 04c: directo al PDF, y al XML si el caso compara documentos (PDF vs XML, cuenta cruzada, error del XML)
        ficha = DIR_FICHAS / f"{r['rut']}_{anio}.xlsx"
        if modo_04c:
            abrir_pdfs_caso()
            if (str(r.get("mecanismo", "")) in ("entre_documentos", "testigo_cmf")
                    or str(r["tipo"]) in ("error_XML", "error_cruce")):
                abrir_xml(ruta_xml(r["rut"], anio))
        elif ficha.exists() and not modo_nota:
            print(f"  ficha: {ficha.name}   (p = PDF, v = XML)")
            try:
                os.startfile(ficha)
            except (AttributeError, OSError):
                subprocess.Popen(["cmd", "/c", "start", "", str(ficha)])
        else:
            if not modo_nota:
                print("  (sin ficha: PYTHONPATH=. python consolidacion/06_ficha.py --planilla <esta planilla>)")
            abrir_pdfs_caso()

        while True:
            k = input("  veredicto> ").strip().lower()
            if k == "q":
                guardar(df, planilla)
                print(f"guardado: {planilla}")
                return
            if k == "s":
                pos += 1
                break
            if k == "b":
                if pos == 0:
                    print("  (es el primer caso)")
                    continue
                pos -= 1
                break
            if k == "p":
                abrir_pdfs_caso()
                continue
            if k == "v":
                rxs = [ruta_xml(r["rut"], a_) for a_ in ((anio_t, anio_t + 1) if modo_comp else (anio,))]
                for rx in rxs:
                    abrir_xml(rx) if rx else print("  (sin XML en encabezados)")
                if any(rxs):
                    print("  (en el XML: Ctrl+F con el codigo; PeriodoActual/PeriodoAnterior indican la columna)")
                continue
            if k in ("va", "vf"):                                 # XML del anio anterior / siguiente
                otro = anio - 1 if k == "va" else anio + 1
                rx = ruta_xml(r["rut"], otro)
                abrir_xml(rx) if rx else print(f"  (sin XML de {otro})")
                continue
            if k in ("a", "f"):
                otro = anio - 1 if k == "a" else anio + 1
                ruta = ruta_pdf(r["rut"], otro)
                pag = r.get("pagina_t1") if k == "f" else None      # 03e: pagina del comparativo
                pag = int(pag) if pd.notna(pag) and str(pag).strip().isdigit() else None
                abrir_pdf(ruta, pag) if ruta else print(f"  (sin PDF de {otro})")
                continue
            if k in TECLAS:
                df.at[i, COL] = TECLAS[k]
                if not modo_lect and not modo_nota:
                    df.at[i, "doc_con_error"] = {"error_pdf": "PDF", "error_xml": "XML"}.get(TECLAS[k], "")
                anterior = df.at[i, NOTA_COL]
                nota = input(f"  {NOTA_COL} (Enter = {'mantener la anterior' if anterior else 'sin nota'})> ").strip()
                df.at[i, NOTA_COL] = nota or anterior
                guardar(df, planilla)
                pos += 1
                break
            print("  tecla no valida")

    print(f"\nlisto: {planilla}")


if __name__ == "__main__":
    main()
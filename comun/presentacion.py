"""
Grupos de presentacion de los casos (revision 2026-12-07)
=========================================================

El 04c deja ~30 tipos tecnicos (como se detecto el caso). Para leer el resultado y graficarlo se agrupan en
pocos grupos por QUE le pasa a la cifra, no por que etapa lo vio. Solo etiqueta: no cambia conteos ni clases.

Parte 1, errores (la cifra no corresponde), por documento con el error:
  pdf             el PDF no corresponde (al XML, a la cartola o a su propio comparativo)
  xml             el XML no corresponde
  cruce           cuenta cruzada estable: la cifra esta en una cuenta en el PDF y en otra en el XML, igual en el
                  anio vecino, sin testigo que diga cual documento (muestra: 11 de 12 eran error, 6 PDF y 5 XML)
  continuidad     la apertura del anio no calza con el cierre del anterior

Parte 1, hallazgos (no son error de cifra):
  glosa_rotulo    la cifra esta, pero con otro nombre, en otra linea o con una glosa que contradice la cuenta
  apertura        mismo total, otra desagregacion o taxonomia entre PDF y XML (desglose, agregacion,
                  reclasificacion, cuenta sin equivalente en el XML, criterio de la AGF)
  por_confirmar   puede ser error, falta testigo: cuenta cruzada con solo el PDF vecino de testigo (cruce_pdf,
                  hasta remuestrear) y diferencia PDF/XML de una linea sin otra etapa que la confirme
  reexpresion     el anio siguiente cambia la cifra en ambos documentos (cambio de criterio o moneda), o el
                  saldo inicial suma un fondo absorbido (posible_fusion)
  valorizacion    la medicion no calza con la de la CMF (ajuste a mercado, envio diario, medicion incoherente)
  documento       el documento mismo: borrador publicado, pagina repetida

Parte 2, notas: circular1990 y cuotas por la linea de la nota; referencias (nota equivocada); omitida (menor).
"""
import pandas as pd

ERRORES = {"error_PDF": "pdf", "error_XML": "xml", "error_cruce": "cruce", "error_continuidad": "continuidad"}

HALLAZGOS = {
    "glosa_otra_cuenta": "glosa_rotulo", "rotulo": "glosa_rotulo", "titulo_otro_estado": "glosa_rotulo",
    "glosa": "glosa_rotulo", "monto_sin_glosa": "glosa_rotulo", "inconsistencia_presentacion": "glosa_rotulo",
    "desglose": "apertura", "agregacion_xml": "apertura", "sin_cuenta_xml": "apertura", "criterio": "apertura",
    "reclasificacion": "apertura",
    "cruce_pdf": "por_confirmar", "diferencia_pdf_xml": "por_confirmar",
    "reexpresion": "reexpresion", "posible_fusion": "reexpresion",     # fusion sumada al saldo inicial
    "ajuste_mercado_cmf": "valorizacion", "difiere_envio_diario": "valorizacion",
    "medicion_incoherente": "valorizacion",
    "documento_borrador": "documento", "pagina_repetida": "documento", "pdf_sin_estados": "documento",
}

NOTAS = {"nota_tir_metodo": "circular1990", "desviacion_circular1990": "circular1990",
         "nota_cuotas_serie": "cuotas", "referencia_nota": "referencias", "referencia_omitida": "omitida"}
LINEA_NOTA = {"nota_circular1990": "circular1990", "nota_cuotas": "cuotas"}

ETIQUETA = {
    "pdf": "Error en el PDF", "xml": "Error en el XML", "cruce": "Cuenta cruzada (PDF o XML)",
    "continuidad": "Error de continuidad entre anios",
    "glosa_rotulo": "Glosa o rotulo", "apertura": "Apertura distinta PDF/XML", "reexpresion": "Reexpresion",
    "valorizacion": "Valorizacion vs CMF", "por_confirmar": "Por confirmar", "documento": "Documento",
    "circular1990": "Nota Circular 1990", "cuotas": "Nota de cuotas", "referencias": "Referencia a nota errada",
    "omitida": "Referencia a nota omitida",
}


def grupo(casos, parte):
    """Grupo de presentacion por fila. `parte`: Series o escalar (1 = estados, 2 = notas)."""
    tipo = casos["tipo"].astype(str)
    lin = casos["linea_raiz"].astype(str) if "linea_raiz" in casos else pd.Series("", index=casos.index)
    parte = pd.Series(parte, index=casos.index)
    p1 = tipo.map(ERRORES).fillna(tipo.map(HALLAZGOS))
    p2 = tipo.map(NOTAS).fillna(lin.map(LINEA_NOTA))
    return p1.where(parte == 1, p2).fillna("sin_grupo")


# ---------------------------------------------------------------------------
# Mecanismo: COMO se detecto el caso (revision 2026-12-07). El grupo dice que le pasa a la cifra; el mecanismo,
# contra que se comparo. Un descuadre interno (la aritmetica del propio estado) no depende de cual documento
# manda; una diferencia entre documentos si. Por eso el titular puede separarlos.
# ---------------------------------------------------------------------------
MECANISMO_FUENTE = {
    "03b": "interno", "03c": "interno", "03d": "interno", "07": "interno",
    "03i": "testigo_cmf",
    "04b": "entre_anios",
    "04": "entre_documentos", "03b_xml": "entre_documentos", "03j": "entre_documentos", "lector": "entre_documentos",
    "03f": "documento", "03t": "documento",
    "03l": "valorizacion", "03h": "formato", "03d_glosa": "formato",
    "03q": "notas", "03r": "notas", "03s": "notas",
}
# el primero gana cuando un caso tiene senales de varios: lo mas indiscutible primero
ORDEN_MECANISMO = ["interno", "testigo_cmf", "entre_anios", "entre_documentos", "documento", "valorizacion",
                   "formato", "notas", "otro"]
ETIQUETA_MECANISMO = {
    "interno": "No cuadra por dentro", "testigo_cmf": "Difiere de la CMF", "entre_anios": "Difiere entre anios",
    "entre_documentos": "Difiere PDF vs XML", "documento": "Documento", "valorizacion": "Valorizacion",
    "formato": "Formato", "notas": "Notas", "otro": "Otro",
}
# identidades que cruzan columnas: inicio del anio (act) contra cierre del anterior (ant)
RE_ENTRE_ANIOS = r"^continuidad/|\(act\).*\(ant\)"


def mecanismo_senal(senales):
    """Mecanismo de cada senal por su fuente; las identidades entre columnas (03d continuidad, 07 act/ant)
    comparan dos anios, no el estado consigo mismo."""
    m = senales["fuente"].astype(str).map(MECANISMO_FUENTE).fillna("otro")
    cruza = senales["linea"].astype(str).str.contains(RE_ENTRE_ANIOS, regex=True)
    return m.where(~((m == "interno") & cruza), "entre_anios")


def mecanismo(senales):
    """Un mecanismo por caso_id, de las senales de su misma clase (error en un caso con error; si no,
    presentacion). cuadre_interno: alguna senal de error del caso es un descuadre interno."""
    s = senales[senales["caso_id"].notna()].copy()
    s["mec"] = mecanismo_senal(s)
    s["rango"] = s["mec"].map({m: i for i, m in enumerate(ORDEN_MECANISMO)})
    es_err = s["clase"] == "error"
    con_err = s.loc[es_err, "caso_id"].unique()
    propia = es_err | (~s["caso_id"].isin(con_err) & (s["clase"] == "presentacion"))
    base = s[propia]
    base = pd.concat([base, s[~s["caso_id"].isin(base["caso_id"])]])     # caso sin senal propia: todas
    mec = base.sort_values("rango").drop_duplicates("caso_id").set_index("caso_id")["mec"]
    interno = s[es_err & (s["mec"] == "interno")]["caso_id"].unique()
    out = mec.rename("mecanismo").reset_index()
    out["cuadre_interno"] = out["caso_id"].isin(interno)
    return out

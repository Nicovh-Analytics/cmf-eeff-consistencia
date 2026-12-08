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
  reexpresion     el anio siguiente cambia la cifra en ambos documentos (cambio de criterio o moneda)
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
    "reexpresion": "reexpresion",
    "ajuste_mercado_cmf": "valorizacion", "difiere_envio_diario": "valorizacion",
    "medicion_incoherente": "valorizacion",
    "documento_borrador": "documento", "pagina_repetida": "documento",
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

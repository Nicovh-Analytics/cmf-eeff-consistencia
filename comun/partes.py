"""
Las dos partes del resultado (D-CU35, revision 2026-12-06)
==========================================================

Parte 1, estados financieros: los estados entre si, XML contra PDF, la cartola de la CMF como testigo, la
continuidad entre anios y el documento (borrador). Las notas se usan como testigo para atribuir un cruce (03j),
no se evaluan. Es el titular del resumen y la escala de cobertura del 04d (celdas fondo-anio x estado).

Parte 2, notas (en desarrollo): todo lo que evalua las notas. Las referencias de cada linea a su nota (03r: nota
equivocada, nota omitida) y el contenido de la nota (03q: tabla de la Circular 1990; 03s: cuotas en circulacion e
informacion estadistica). Su cobertura es la de las notas partidas (03n). Va en un bloque aparte del resumen y
fuera de la tasa de celdas con error del 04d.
"""
import pandas as pd

LINEAS_NOTA = {"nota_circular1990", "nota_cuotas"}
TIPOS_NOTA = {"nota_cuotas_serie", "nota_tir_metodo", "desviacion_circular1990", "referencia_nota",
              "referencia_omitida"}


def es_contenido_nota(casos: pd.DataFrame) -> pd.Series:
    """True para los casos de la parte 2 (contenido de notas), por la linea raiz o el tipo."""
    no = pd.Series(False, index=casos.index)
    lin = casos["linea_raiz"].astype(str).isin(LINEAS_NOTA) if "linea_raiz" in casos else no
    tip = casos["tipo"].astype(str).isin(TIPOS_NOTA) if "tipo" in casos else no
    return lin | tip

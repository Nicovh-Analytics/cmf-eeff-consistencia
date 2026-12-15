import pandas as pd

from comun.presentacion import ETIQUETA, grupo

# tipos de por_tipo.csv v2.6 (parte, tipo, linea_raiz)
V26 = [(1, t, "") for t in (
    "error_PDF error_XML error_cruce error_continuidad glosa_otra_cuenta ajuste_mercado_cmf reexpresion "
    "inconsistencia_presentacion reclasificacion criterio desglose rotulo cruce_pdf titulo_otro_estado glosa "
    "agregacion_xml sin_cuenta_xml difiere_envio_diario diferencia_pdf_xml medicion_incoherente monto_sin_glosa "
    "documento_borrador pagina_repetida posible_fusion").split()] + [
    (2, "error_PDF", "nota_circular1990"), (2, "error_PDF", "nota_cuotas"), (2, "referencia_nota", ""),
    (2, "nota_cuotas_serie", ""), (2, "nota_tir_metodo", ""), (2, "desviacion_circular1990", ""),
    (2, "referencia_omitida", "")]


def test_todos_los_tipos_v26_tienen_grupo_y_etiqueta():
    d = pd.DataFrame(V26, columns=["parte", "tipo", "linea_raiz"])
    g = grupo(d, d["parte"])
    assert (g != "sin_grupo").all(), d[g == "sin_grupo"]
    assert set(g) <= set(ETIQUETA)


def test_error_pdf_de_notas_va_por_la_linea_y_no_al_grupo_pdf():
    d = pd.DataFrame(V26, columns=["parte", "tipo", "linea_raiz"])
    g = grupo(d, d["parte"])
    assert list(g[(d["parte"] == 2) & (d["tipo"] == "error_PDF")]) == ["circular1990", "cuotas"]
    assert g[(d["parte"] == 1) & (d["tipo"] == "error_PDF")].iloc[0] == "pdf"


def test_tipo_nuevo_queda_sin_grupo():
    d = pd.DataFrame({"tipo": ["tipo_nuevo"]})
    assert grupo(d, 1).iloc[0] == "sin_grupo"


from comun.presentacion import mecanismo, mecanismo_senal


def _sen(filas):
    return pd.DataFrame(filas, columns=["caso_id", "fuente", "linea", "clase"])


def test_interno_gana_y_marca_cuadre():
    s = _sen([(1, "04", "x", "error"), (1, "03b", "flujo_operacion", "error"), (2, "04", "x", "error")])
    m = mecanismo(s).set_index("caso_id")
    assert m.loc[1, "mecanismo"] == "interno" and m.loc[1, "cuadre_interno"]
    assert m.loc[2, "mecanismo"] == "entre_documentos" and not m.loc[2, "cuadre_interno"]


def test_continuidad_entre_columnas_es_entre_anios():
    s = _sen([(1, "03d", "continuidad/total", "error"), (2, "07", "inicio (act) = cierre (ant)", "error"),
              (3, "07", "activo - pasivo = activo neto", "error")])
    assert list(mecanismo_senal(s)) == ["entre_anios", "entre_anios", "interno"]


def test_senal_de_otra_clase_no_define_el_mecanismo_de_un_error():
    # el caso es error por el 04; un 03b de presentacion en la misma celda no lo vuelve interno
    s = _sen([(1, "04", "x", "error"), (1, "03b", "y", "presentacion"), (2, "lector", "r", "presentacion")])
    m = mecanismo(s).set_index("caso_id")
    assert m.loc[1, "mecanismo"] == "entre_documentos" and not m.loc[1, "cuadre_interno"]
    assert m.loc[2, "mecanismo"] == "entre_documentos"

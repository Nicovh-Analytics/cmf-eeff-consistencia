"""04f: impacto contra el activo neto y el umbral del tipo de fondo."""
import importlib

import pandas as pd

m = importlib.import_module("consolidacion.04f_impacto")


def test_afecta_vc():
    assert m.afecta_vc("ECP", "transacciones/total") and m.afecta_vc("ESF", "activo_neto")
    assert m.afecta_vc("ERI", "AumentoDisminucionDeActivoNetoAtribuibleAParticipesOriginadasPorActividadesDeLaOperacion")
    assert not m.afecta_vc("ERI", "ResultadoEnVentaDeInstrumentosFinancieros")
    assert not m.afecta_vc("EFE", "operacion") and not m.afecta_vc("ESF", "OtrasCuentasPorCobrar")


def test_niveles():
    cu = pd.DataFrame([dict(caso_id=1, rut="X", anio_doc=2020, columna="actual", tipo="error_PDF", estado_raiz="ESF",
                            linea_raiz="activo_neto", dif=150.0),        # 0,15% en money market: alto
                       dict(caso_id=2, rut="Y", anio_doc=2020, columna="actual", tipo="error_PDF", estado_raiz="ESF",
                            linea_raiz="activo_neto", dif=150.0),        # 0,15% en renta variable: medio
                       dict(caso_id=3, rut="Y", anio_doc=2020, columna="actual", tipo="error_XML", estado_raiz="ESF",
                            linea_raiz="OtrasCuentasPorCobrar", dif=700.0),   # 0,7% sin tocar el activo neto: alto
                       dict(caso_id=4, rut="Y", anio_doc=2020, columna="actual", tipo="error_XML", estado_raiz="EFE",
                            linea_raiz="operacion", dif=300.0),          # 0,3% < 0,5% del tipo: bajo
                       dict(caso_id=5, rut="Z", anio_doc=2020, columna="actual", tipo="error_PDF", estado_raiz="EFE",
                            linea_raiz="operacion", dif=10.0)])          # sin activo neto
    tf = pd.DataFrame([dict(rut="X", anio=2020, tipo=1), dict(rut="Y", anio=2020, tipo=5)])
    an = {("X", 2020, "actual"): 100000.0, ("Y", 2020, "actual"): 100000.0}
    d = m.impacto(cu, tf, an)
    assert d["impacto"].tolist() == ["alto", "medio", "alto", "bajo", "sin_base"]

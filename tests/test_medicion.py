"""03l: cambios en valor razonable en el ERI sin nada a valor razonable en el ESF."""
import importlib

import pandas as pd

m = importlib.import_module("validaciones.formato.03l_medicion")
AN = "ActivoNetoAtribuibleALosParticipes"


def _h(filas):
    return pd.DataFrame([dict(rut=r, anio=a, contexto=c, estado=e, codigo=k, serie="", valor=v)
                         for r, a, c, e, k, v in filas])


def test_costo_amortizado_con_cambios_en_vr():
    pdf = _h([("X", 2019, "PeriodoActual", "ESF", m.CA, 100.0e6), ("X", 2019, "PeriodoAnterior", "ESF", m.CA, 105.0e6),
              ("X", 2019, "PeriodoActual", "ERI", m.CAMBIOS, 96390.0),
              ("X", 2019, "PeriodoAnterior", "ERI", m.CAMBIOS, -2499.0)])
    xml = _h([("X", 2019, "PeriodoActual", "ESF", m.VR[0], 100.0e6), ("X", 2019, "PeriodoAnterior", "ESF", m.CA, 105.0e6),
              ("X", 2019, "PeriodoActual", "ERI", m.CAMBIOS, 96390.0)])
    d = m.medir(xml, pdf.assign(pagina=4))
    # actual: el PDF no tiene VR ni al inicio ni al cierre; el XML si al cierre -> solo PDF
    # anterior: sin ESF del anio previo -> sin inicio, y el XML no trae cambios en la anterior
    assert d.set_index("columna")["documento"].to_dict() == {"actual": "PDF", "anterior": "PDF"}
    assert bool(d.set_index("columna").loc["actual", "con_inicio"]) is True


def test_cambio_de_criterio_es_coherente():
    # 2019 a costo amortizado (sin cambios en VR); 2020 reclasificado a VR: el ERI 2020 trae cambios en VR
    h = _h([("X", 2020, "PeriodoAnterior", "ESF", m.CA, 100.0e6), ("X", 2020, "PeriodoActual", "ESF", m.VR[0], 101.0e6),
            ("X", 2020, "PeriodoActual", "ERI", m.CAMBIOS, 50000.0)])
    assert m.medir(h, h.assign(pagina=4)).empty


def test_ajuste_mercado_cmf_y_cartera_que_cambia():
    d = pd.DataFrame([dict(rut="X", anio=2019, columna="actual", cartera_igual=True),
                      dict(rut="Y", anio=2019, columna="actual", cartera_igual=False),
                      dict(rut="Z", anio=2019, columna="actual", cartera_igual=None)])
    c = m.clasificar(d, {("X", 2019): 1, ("Y", 2019): 1, ("Z", 2019): 5}, con_nota=set())
    assert c["tipo"].tolist() == ["ajuste_mercado_cmf", "medicion_incoherente", "medicion_incoherente"]
    assert m.RE_AJUSTE.search("valorizados a TIR de compra") and m.RE_AJUSTE.search("Circular N° 1.990")
    assert m.RE_AJUSTE.search("ajustes a precios de mercado")


def test_cartera_igual_en_el_vecino():
    h = _h([("X", 2019, "PeriodoActual", "ESF", m.CA, 100.0), ("X", 2020, "PeriodoAnterior", "ESF", m.VR[0], 100.0),
            ("X", 2021, "PeriodoActual", "ESF", m.CA, 50.0), ("X", 2022, "PeriodoAnterior", "ESF", m.VR[0], 70.0)])
    v, esf = m.tabla(h)
    assert m.cartera_igual(v, esf, "X", 2019, "actual") is True
    assert m.cartera_igual(v, esf, "X", 2021, "actual") is False
    assert m.cartera_igual(v, esf, "X", 2023, "actual") is None

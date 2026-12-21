"""03c variacion_efectivo (tanda 2, 2026-12): aumento neto del EFE = efectivo ESF cierre - efectivo ESF anterior
- diferencia de cambio, sin usar el saldo inicial del EFE. Cifras de casos revisados, sin identificar."""
import importlib

m03c = importlib.import_module("validaciones.estructura.03c_identidades")
var, laxa = m03c._var, m03c._var_laxa


def test_efe_sin_saldo_inicial_no_cuadra():
    """El EFE no imprime el saldo inicial (8.036) y deja el saldo final igual al aumento del anio."""
    assert var(20473, 20473, 8036, 0) == 8036
    assert laxa(20473, 20473, 8036, 0) == 8036


def test_cuadra_con_la_variacion_del_balance():
    assert laxa(12437, 20473, 8036, 0) == 0


def test_con_diferencia_de_cambio():
    """aumento (315.080) = 77.528 - 438.698 - (46.090)."""
    assert var(-315080, 77528, 438698, -46090) == 0


def test_disminucion_impresa_sin_signo_cuadra_en_la_laxa():
    assert var(109392, 125651, 235043, 0) != 0
    assert laxa(109392, 125651, 235043, 0) == 0



def _correr(tmp_path, monkeypatch, efectivo, aumento, saldo_final_anterior=None):
    """03c completo sobre un fondo-anio sintetico (PDF = XML)."""
    import pandas as pd
    monkeypatch.setattr(m03c, "DIR_PROC", tmp_path)
    monkeypatch.setattr(m03c, "exigir", lambda *a, **k: None)
    pd.DataFrame([dict(rut="1", anio=2025, estado="ok", pdf="a.pdf", nombre_agf="X")]).to_csv(
        tmp_path / "cruce_resumen.csv", index=False)
    pd.DataFrame([dict(rut="1", anio=2025, archivo="1_2025", moneda="$$", es_ultimo_envio=True)]).to_csv(
        tmp_path / "encabezados.csv", index=False)
    est = [dict(rut="1", anio=2025, subtotal=s, columna=c, ubicado=True, subtotal_pdf=v, subtotal_xml=v, pagina=5,
                pagina_ocr=False, pagina_espaciada=False)
           for s, c, v in (("aumento_neto", "actual", aumento), ("total_activo", "actual", 100),
                           ("total_activo", "anterior", 100), ("total_pasivo", "actual", 0), ("total_pasivo", "anterior", 0))]
    pd.DataFrame(est).to_csv(tmp_path / "estructura_efe.csv", index=False)
    filas = []
    sf = efectivo if saldo_final_anterior is None else (efectivo[0], saldo_final_anterior)
    for k, (act, ant) in (("efectivo", efectivo), ("saldo_final", sf), ("activo_neto", (100, 100)),
                          ("dif_cambio", (0, 0))):
        for ctx, v in (("PeriodoActual", act), ("PeriodoAnterior", ant)):
            filas.append(dict(archivo="1_2025", contexto=ctx, estado=m03c.LINEAS[k]["estado"],
                              codigo=m03c.LINEAS[k]["codigo"], valor=v, orden=1, coincide="ambos", metodo="tabla",
                              pagina=5, ocr=False, espaciada=False))
    h = pd.DataFrame(filas)
    monkeypatch.setattr(m03c.hechos, "pdf", lambda: h)
    monkeypatch.setattr(m03c.hechos, "xml", lambda: h[["archivo", "contexto", "estado", "codigo", "valor"]].assign(serie=""))
    m03c.main()
    idn = pd.read_csv(tmp_path / "identidades.csv")
    return idn[idn["identidad"] == "variacion_efectivo"], pd.read_csv(tmp_path / "lineas_03c.csv")


def test_main_evalua_la_variacion_y_no_exporta_la_dif_de_cambio(tmp_path, monkeypatch):
    v, lineas = _correr(tmp_path, monkeypatch, efectivo=(20473, 8036), aumento=20473)
    assert len(v) == 1 and v.iloc[0]["dif_pdf"] == 8036
    assert v.iloc[0]["clase"] == "probable_error_ambos"          # el XML trae el mismo EFE
    assert "dif_cambio" not in set(lineas["linea"])               # el 03e no la compara como linea


def test_main_variacion_que_cuadra(tmp_path, monkeypatch):
    v, _ = _correr(tmp_path, monkeypatch, efectivo=(20473, 8036), aumento=12437)
    assert v.iloc[0]["clase"] == "cuadra"


def test_fondo_que_nace_sin_columna_anterior_en_el_efe_no_se_evalua(tmp_path, monkeypatch):
    """ESF con el balance de inicio (21.000) y EFE sin columna anterior: el aumento es todo el efectivo."""
    v, _ = _correr(tmp_path, monkeypatch, efectivo=(39842, 21000), aumento=39842, saldo_final_anterior=0)
    assert v.empty

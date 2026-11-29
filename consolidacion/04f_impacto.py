"""
04f - Impacto de cada caso: la diferencia contra el activo neto del fondo y el umbral de su tipo
================================================================================================

Contar errores pesa igual un tipeo de 150 en una cuenta por cobrar que un activo neto mal impreso por el 2%
del fondo. Aqui cada caso se mide contra el activo neto del fondo-anio (rel = |dif| / activo neto; base: el
mayor de las dos columnas del XML de ese anio, para que un fondo que parte o se liquida, con un cierre
chico, no infle la relacion: un fondo con un cierre anterior de 5.792 y un EFE de 513.007) y contra el umbral de error de valor cuota de su tipo de fondo (03k), con los umbrales de la
industria local (revision 2026-11-27; la CSSF 24/856 de Luxemburgo es una cota mas laxa: 0,20 / 0,50 / 1%):

  tipo 1 (deuda corto plazo <= 90 dias, money market)        0,10%
  tipos 2 y 3 (deuda)                                         0,25%
  tipos 4 a 8 (mixto, capitalizacion, libre inversion...)     0,50%
  sin tipo                                                    0,50%

Nuestros errores son de lo INFORMADO, no del calculo del valor cuota (que sale de la contabilidad diaria).
Por eso dos escalas:

  afecta_vc   el caso toca lo que el lector toma como valor de su cuota: el activo neto del ESF, el ECP
              (inicio, transacciones, resultado, cierre) o el resultado del ERI
                alto  rel >= umbral del tipo (o >= 0,6%)     medio  rel >= 0,01%     bajo  el resto
  resto       clasificacion entre cuentas, subtotales del EFE, cuentas cruzadas: no mueven el activo neto
                alto  rel >= 0,6%     medio  rel >= umbral del tipo     bajo  el resto

  difiere_envio_diario (03i): el activo neto de los EEFF contra el envio diario a la CMF, que es la base
  del valor cuota: diferencia operativa relevante desde 0,01%; alto desde el umbral del tipo.

sin_base: el fondo-anio no tiene activo neto en el XML (o es 0).

Lee:      casos_unicos.csv (04c), tipo_fondo.csv (03k), hechos del XML (activo neto)
Escribe:  casos_impacto.csv (caso_id, rut, anio_doc, columna, tipo, activo_neto, rel_an, tipo_fondo,
          umbral_tipo, afecta_vc, impacto)
"""
import re
import sys

import numpy as np
import pandas as pd

from config import CMF_HOME
from motor import hechos

P = CMF_HOME / "procesado"
UMBRAL_TIPO = {1: 0.0010, 2: 0.0025, 3: 0.0025}      # tipos 4 a 8 y sin tipo: 0,50%
UMBRAL_OTRO = 0.0050
ALTO_SIEMPRE = 0.006
OPERATIVO = 0.0001
AN = "ActivoNetoAtribuibleALosParticipes"
# lineas del ESF y del ERI que son el activo neto o el resultado (no "ResultadoEnVenta...", que es una linea)
RE_VC = re.compile(r"^(?:activo_neto|resultado_eri|resultado_eri_despues|utilidad_operacion)$|"
                   r"^ActivoNetoAtribuible|^UtilidadPerdidaDeLaOperacion|^AumentoDisminucionDeActivoNeto")


def afecta_vc(estado, linea):
    """El caso toca el activo neto o lo que lo mueve: todo el ECP, el activo neto del ESF y el resultado del
    ERI. Los subtotales del EFE, las cuentas del ESF y los ingresos/gastos sueltos no."""
    e, l_ = str(estado), str(linea)
    if e in ("ECP", "todos"):            # todos: el documento no corresponde al fondo-anio (03f)
        return True
    if e in ("ESF", "ERI"):
        return bool(RE_VC.search(l_))
    return False


def nivel(rel, umbral, vc, tipo_caso):
    if rel is None or pd.isna(rel):
        return "sin_base"
    if tipo_caso == "difiere_envio_diario":
        return "alto" if rel >= umbral else "medio" if rel >= OPERATIVO else "bajo"
    if vc:
        return "alto" if rel >= min(umbral, ALTO_SIEMPRE) else "medio" if rel >= OPERATIVO else "bajo"
    return "alto" if rel >= ALTO_SIEMPRE else "medio" if rel >= umbral else "bajo"


def activo_neto(x):
    """{(rut, anio, columna): activo neto del ESF del XML (total del fondo)}."""
    a = x[(x["codigo"] == AN) & (x["estado"] == "ESF") & (x["serie"] == "")]
    col = a["contexto"].map({"PeriodoActual": "actual", "PeriodoAnterior": "anterior"})
    return dict(zip(zip(a["rut"], a["anio"], col), a["valor"].abs()))


def impacto(cu, tf, an):
    tipo_f = dict(zip(zip(tf["rut"], tf["anio"]), tf["tipo"]))
    filas = []
    for r in cu.itertuples():
        col = r.columna if r.columna in ("actual", "anterior") else "actual"
        bases = [b for b in (an.get((r.rut, r.anio_doc, "actual")), an.get((r.rut, r.anio_doc, "anterior")))
                 if b is not None and not pd.isna(b) and b > 0]
        base = max(bases) if bases else None
        rel = abs(r.dif) / base if base and not pd.isna(r.dif) else np.nan
        t = tipo_f.get((r.rut, r.anio_doc))
        t = None if t is None or pd.isna(t) else int(t)
        u = UMBRAL_TIPO.get(t, UMBRAL_OTRO)
        vc = afecta_vc(r.estado_raiz, r.linea_raiz)
        filas.append(dict(caso_id=r.caso_id, rut=r.rut, anio_doc=r.anio_doc, columna=r.columna, tipo=r.tipo,
                          estado_raiz=r.estado_raiz, linea_raiz=r.linea_raiz, dif=r.dif, activo_neto=base,
                          rel_an=rel, tipo_fondo=t, umbral_tipo=u, afecta_vc=vc, impacto=nivel(rel, u, vc, r.tipo)))
    return pd.DataFrame(filas)


def main():
    cu = pd.read_csv(P / "casos_unicos.csv", dtype={"rut": str})
    tf = (pd.read_csv(P / "tipo_fondo.csv", dtype={"rut": str}) if (P / "tipo_fondo.csv").exists()
          else pd.DataFrame(columns=["rut", "anio", "tipo"]))
    d = impacto(cu, tf, activo_neto(hechos.xml()))
    d.to_csv(P / "casos_impacto.csv", index=False, encoding="utf-8-sig")

    pd.set_option("display.width", 200)
    err = d[d["tipo"].astype(str).str.startswith("error")]
    orden = ["alto", "medio", "bajo", "sin_base"]
    print(f"errores: {len(err)}; tocan el activo neto (ECP, activo neto, resultado): {int(err['afecta_vc'].sum())}")
    print("\nerrores por impacto x afecta_vc:")
    print(pd.crosstab(err["impacto"], err["afecta_vc"], margins=True).reindex(orden + ["All"]).to_string())
    print("\nerrores por impacto x tipo:")
    print(pd.crosstab(err["impacto"], err["tipo"], margins=True).reindex(orden + ["All"]).to_string())
    print("\nrel_an de los errores (|dif| / activo neto), percentiles:")
    print((err["rel_an"].describe(percentiles=[.25, .5, .75, .9, .99]).drop("count") * 100).round(4).to_string())
    ev = d[d["tipo"] == "difiere_envio_diario"]
    if len(ev):
        print(f"\ndifiere_envio_diario: {len(ev)}; por impacto {ev['impacto'].value_counts().to_dict()}")
    print(f"\nfondo-anio sin tipo de fondo (umbral 0,50%): {int(d['tipo_fondo'].isna().sum())} casos")
    print(f"salida: {P / 'casos_impacto.csv'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

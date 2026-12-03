"""
Cuadre del estado con sus notas: la nota que cita cada linea del ESF y del ERI
==============================================================================

Cada linea del estado puede citar su nota en la columna "Nota N°". El 03j ya lee esa referencia, pero solo
en las cuentas cruzadas y como testigo. Este diagnostico la lleva a todas las lineas del ESF y del ERI del
PDF (columna actual, |cifra| >= 1.000) y revisa:

  clases: ver clasificar(). en_otra: la nota que si trae la cifra (desplazada, otra_cuenta) o el comienzo
  del texto de la nota citada (sin_cifra), para revisar a ojo.

No toca el pipeline. El EFE no cita notas.

Uso:   PYTHONPATH=. python herramientas/diag_notas_cara.py > verificacion/diag_notas_cara.txt
Lee:   hechos del PDF (motor/hechos), notas (03n), coordenadas (03a), cruce_resumen.csv
"""
import importlib.util
import re
import sys
from pathlib import Path

import pandas as pd

from comun.lector_espacial import cargar_coords
from config import CMF_HOME, nombres_agf
from motor import hechos

P = CMF_HOME / "procesado"
_spec = importlib.util.spec_from_file_location(
    "c03j", Path(__file__).resolve().parents[1] / "validaciones/testigos/03j_cruces.py")
j = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(j)


# Titulos por cuenta para este cuadre (mas amplio que NOTA_DE del 03j, que se hizo para distinguir dos cuentas
# cruzadas): las lineas del ERI citan la nota de la cartera; la comision, la de remuneraciones o partes
# relacionadas. Primera vuelta: "otra_cuenta" eran 1.702 cambios en valor razonable que citan, bien, la nota de
# activos financieros a valor razonable.
TITULOS = [
    (r"CambiosNetosEnValorRazonable|ResultadoEnVenta|DiferenciasDeCambio", r"VALOR RAZONABLE|COSTO AMORTIZADO|INSTRUMENTOS"),
    (r"InteresesYReajustes", r"INTERES|REAJUSTE|VALOR RAZONABLE|COSTO AMORTIZADO|ACTIVOS FINANCIEROS"),
    (r"Dividendos", r"DIVIDENDO|VALOR RAZONABLE|ACTIVOS FINANCIEROS"),
    (r"ComisionDeAdministracion|RemuneracionesSociedadAdministradora", r"REMUNERACION|COMISION|PARTES RELACIONADAS"),
    (r"ActivosFinancierosAValorRazonable", r"VALOR RAZONABLE"),
    (r"PasivosFinancierosAValorRazonable", r"VALOR RAZONABLE|PASIVOS FINANCIEROS"),
    (r"ActivosFinancierosACostoAmortizado", r"COSTO AMORTIZADO"),
    (r"Intermediarios", r"INTERMEDIARIO"),
    (r"OtrasCuentasPorCobrar|OtrosDocumentosYCuentasPorPagar", r"OTRAS CUENTAS|OTROS DOCUMENTOS|CUENTAS POR"),
    (r"OtrosActivos|OtrosPasivos", r"OTROS ACTIVOS|OTROS PASIVOS"),
    (r"RescatesPorPagar", r"RESCATE|CUOTAS"),
    (r"EfectivoYEfectivoEquivalente", r"EFECTIVO"),
    (r"OtrosGastosDeOperacion|TotalGastosDeOperacion|HonorariosPorCustodia|CostosDeTransaccion", r"GASTO|CUSTODIA|COSTO"),
    (r"ActivoNetoAtribuible", r"CUOTAS|ACTIVO NETO"),
]


def titulo_de(codigo, titulo):
    """True/False si el titulo es de la cuenta; None si la cuenta no esta en TITULOS."""
    for rc, rt in TITULOS:
        if re.search(rc, str(codigo)):
            return bool(re.search(rt, titulo))
    return None


def clasificar(codigo, valor, ns, notas_fa):
    """(clase, titulos citados, nota del fondo que trae la cifra con el titulo de la cuenta).

    ok             la nota citada trae la cifra (el titulo no importa: la cifra respalda la referencia)
    desplazada     la nota citada no la trae y una nota vecina (n +- 1) si, con el titulo de la cuenta
    otra_cuenta    la nota citada no la trae, su titulo es de otra cuenta y la cifra esta en una nota de la cuenta
    sin_cifra      la nota citada es de la cuenta (o no se sabe) y no trae la cifra: nota sin total, otro formato
    sin_nota       el numero citado no esta en las notas partidas (fuera: mayor que la ultima nota partida)"""
    citadas = [x for x in notas_fa if x[3] in ns]
    if not citadas:
        fuera = max(ns) > max((x[3] for x in notas_fa), default=0)
        return ("sin_nota_fuera" if fuera else "sin_nota"), "", ""
    tit = " | ".join(x[0][:35] for x in citadas)
    if j.esta_en(valor, [x[1] for x in citadas]):
        return "ok", tit, ""
    con_cifra = [x for x in notas_fa if x[3] not in ns and j.esta_en(valor, [x[1]])
                 and titulo_de(codigo, x[0]) is not False]
    vecina = [x for x in con_cifra if min(abs(x[3] - n) for n in ns) == 1 and titulo_de(codigo, x[0])]
    if vecina:
        return "desplazada", tit, f"{vecina[0][3]}: {vecina[0][0][:30]}"
    propia = [titulo_de(codigo, x[0]) for x in citadas]
    if all(t is False for t in propia) and any(titulo_de(codigo, x[0]) for x in con_cifra):
        x = next(x for x in con_cifra if titulo_de(codigo, x[0]))
        return "otra_cuenta", tit, f"{x[3]}: {x[0][:30]}"
    return "sin_cifra", tit, ""


def main():
    p = hechos.pdf()
    p = p[p["estado"].isin(["ESF", "ERI"]) & (p["contexto"] == "PeriodoActual") & (p["codigo"].fillna("") != "")
          & (p["serie"].fillna("") == "") & p["valor"].notna() & (p["valor"].abs() >= j.MIN_NOTA)
          & p["pagina"].notna()]
    if "codigo_repetido" in p:
        p = p[~p["codigo_repetido"].fillna(False).astype(bool)]
    claves = set(zip(p["rut"], p["anio"]))
    notas = j.cargar_notas(claves)
    p = p[[(r, a) in notas for r, a in zip(p["rut"], p["anio"])]]
    res = pd.read_csv(P / "cruce_resumen.csv", dtype={"rut": str}, usecols=["rut", "anio", "pdf"])
    pdfs = {(r, int(a)): f for r, a, f in zip(res["rut"], res["anio"], res["pdf"]) if isinstance(f, str)}
    filas = []
    for (rut, anio), g in p.groupby(["rut", "anio"]):
        nombre = pdfs.get((rut, int(anio)))
        co = cargar_coords(rut, anio, nombre) if nombre else None
        if not co:
            continue
        for r in g.itertuples():
            pg = co["paginas"].get(str(int(r.pagina)))
            ns = j.ref_de_linea(pg, r.valor)
            if not ns:
                filas.append(dict(rut=rut, anio=anio, estado=r.estado, codigo=r.codigo, valor=r.valor,
                                  pagina=int(r.pagina), refs="", clase="sin_referencia", titulos="", en_otra=""))
                continue
            clase, tit, otra = clasificar(r.codigo, r.valor, ns, notas[(rut, anio)])
            if clase == "sin_cifra":
                cit = [x for x in notas[(rut, anio)] if x[3] in ns]
                otra = " ".join(str(cit[0][1])[:220].split()) if cit else ""
            filas.append(dict(rut=rut, anio=anio, estado=r.estado, codigo=r.codigo, valor=r.valor,
                              pagina=int(r.pagina), refs=",".join(map(str, ns)), clase=clase, titulos=tit,
                              en_otra=otra))
    d = pd.DataFrame(filas)
    d.to_csv(P / "diag_notas_cara.csv", index=False, encoding="utf-8-sig")
    con = d[d["clase"] != "sin_referencia"]
    print(f"lineas ESF/ERI (actual, >= {j.MIN_NOTA:,}) en fondo-anio con notas: {len(d)} en "
          f"{d[['rut', 'anio']].drop_duplicates().shape[0]} fondo-anio; citan nota: {len(con)} "
          f"({len(con) / max(len(d), 1):.0%}) en {con[['rut', 'anio']].drop_duplicates().shape[0]} fondo-anio")
    print("\nclase (lineas con referencia):", con["clase"].value_counts().to_dict())
    pd.set_option("display.width", 220)
    print("\nclase x estado:")
    print(pd.crosstab(con["clase"], con["estado"], margins=True).to_string())
    print("\nclase x cuenta (las 15 con mas lineas):")
    top = con["codigo"].value_counts().head(15).index
    print(pd.crosstab(con.loc[con["codigo"].isin(top), "codigo"].str[:45], con.loc[con["codigo"].isin(top), "clase"])
          .to_string())
    enc = pd.read_csv(P / "encabezados.csv", dtype={"rut": str, "rut_agf": str}, usecols=["rut", "rut_agf"])
    agf, nom = dict(zip(enc["rut"], enc["rut_agf"])), nombres_agf()
    con = con.assign(agf=con["rut"].map(agf).map(lambda a: str(nom.get(a, a))[:30]))
    print("\nclase por administradora (% de sus lineas con referencia):")
    print((100 * pd.crosstab(con["agf"], con["clase"], normalize="index")).round(1).assign(
        lineas=con["agf"].value_counts()).sort_values("lineas", ascending=False).head(12).to_string())
    print("\nclase x anio:")
    print(pd.crosstab(con["clase"], con["anio"]).to_string())
    cols = ["rut", "anio", "estado", "codigo", "valor", "pagina", "refs", "titulos", "en_otra"]
    for c in ("desplazada", "otra_cuenta", "sin_cifra", "sin_nota", "sin_nota_fuera"):
        x = con[con["clase"] == c]
        if len(x):
            print(f"\n{c} (8 al azar de {len(x)}):")
            print(x.sample(min(8, len(x)), random_state=20261201)[cols].assign(codigo=lambda y: y["codigo"].str[:40])
                  .to_string(index=False))
    print(f"\nsalida: {P / 'diag_notas_cara.csv'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

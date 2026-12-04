"""
03r - La nota que cita cada linea del ESF y del ERI
===================================================

NIC 1.113: cada partida del estado se referencia con la informacion relacionada de las notas. El estado imprime
el numero en la columna "Nota N°"; el 03j ya lo lee (ref_de_linea) para las cuentas cruzadas. Aca se lee para
todas las lineas del ESF y del ERI del PDF (columna actual, |cifra| >= 1.000) en los fondo-anio con notas
partidas (03n), y se marca:

  referencia_errada   la nota citada es de otra cuenta (su titulo no es de la linea), no trae la cifra, y la
                      cifra si esta en una nota con el titulo de la cuenta: la linea remite a la nota equivocada

Lo demas no se marca: la nota citada trae la cifra (ok, 83% de las lineas que citan nota); la nota es de la
cuenta pero la cifra no esta en su texto (nota sin total, tabla partida entre paginas: lectura); el numero no
esta entre las notas partidas (03n incompleto). Revision 2026-12-01 (30 casos del diagnostico): las referencias
corridas con el titulo de la cuenta eran 9 de 9 lectura (la cifra estaba en la nota citada, en una tabla que la
particion dejo en la nota siguiente); las de titulo de otra cuenta, 11 de 11 referencias erradas. Esta regla
se escribio con esa muestra: su precision fuera de ella esta por medir.

La nota del XML (atributo Nota de la cuenta, ficha tecnica FMIFR) se guarda como dato: si dice la nota que si
trae la cifra, el XML esta bien referenciado y el PDF no.

OCR (revision 2026-12-04, notas de PDF escaneados por el 03n_ocr): si la pagina del estado o las notas se
leyeron por OCR, un digito perdido cambia la nota citada ("17" leido "1") o el numero de una nota. La
referencia errada solo queda si el XML cita el mismo numero que se leyo en el PDF (la lectura confirmada por
el otro documento, como en el 03e); si no, clase lectura_ocr, no se marca.

Lee:     hechos del PDF y del XML (motor/hechos), notas (03n), coordenadas (03a), cruce_resumen.csv
Escribe: referencias.csv (una fila por linea con referencia: rut, anio, estado, codigo, valor, pagina, refs,
         clase, titulos, nota_con_cifra, nota_xml, ocr)
"""
import importlib.util
import re
import sys
from pathlib import Path

import pandas as pd

from comun.lector_espacial import cargar_coords
from config import CMF_HOME
from motor import hechos

P = CMF_HOME / "procesado"
_spec = importlib.util.spec_from_file_location(
    "c03j", Path(__file__).resolve().parents[1] / "testigos/03j_cruces.py")
j = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(j)

# Titulos por cuenta para este cuadre (mas amplio que NOTA_DE del 03j, hecho para distinguir dos cuentas
# cruzadas): las lineas del ERI citan la nota de la cartera; la comision, la de remuneraciones o partes
# relacionadas.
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
    """(clase, titulos citados, nota que trae la cifra). notas_fa: [(titulo, texto, pagina, n)] del 03j."""
    citadas = [x for x in notas_fa if x[3] in ns]
    if not citadas:
        return "sin_nota", "", ""
    tit = " | ".join(x[0][:35] for x in citadas)
    if j.esta_en(valor, [x[1] for x in citadas]):
        return "ok", tit, ""
    if any(titulo_de(codigo, x[0]) is not False for x in citadas):
        return "sin_cifra", tit, ""          # la nota es de la cuenta (o no se sabe): lectura, no se marca
    buena = next((x for x in notas_fa if x[3] not in ns and titulo_de(codigo, x[0]) and j.esta_en(valor, [x[1]])),
                 None)
    if buena is None:
        return "sin_cifra", tit, ""
    return "referencia_errada", tit, f"{buena[3]}: {buena[0][:40]}"


def main():
    p = hechos.pdf()
    p = p[p["estado"].isin(["ESF", "ERI"]) & (p["contexto"] == "PeriodoActual") & (p["codigo"].fillna("") != "")
          & (p["serie"].fillna("") == "") & p["valor"].notna() & (p["valor"].abs() >= j.MIN_NOTA)
          & p["pagina"].notna()]
    if "codigo_repetido" in p:
        p = p[~p["codigo_repetido"].fillna(False).astype(bool)]
    notas = j.cargar_notas(set(zip(p["rut"], p["anio"])))
    p = p[[(r, a) in notas for r, a in zip(p["rut"], p["anio"])]]
    x = hechos.xml()
    x = x[(x["contexto"] == "PeriodoActual") & (x["serie"].fillna("") == "") & (x["nota"].fillna("").astype(str) != "")]
    nota_xml = {(r, a, c): str(n) for r, a, c, n in zip(x["rut"], x["anio"], x["codigo"], x["nota"])}
    res = pd.read_csv(P / "cruce_resumen.csv", dtype={"rut": str}, usecols=["rut", "anio", "pdf"])
    pdfs = {(r, int(a)): f for r, a, f in zip(res["rut"], res["anio"], res["pdf"]) if isinstance(f, str)}
    n03 = pd.read_csv(P / "notas.csv", dtype={"rut": str})
    o = n03[n03["ocr"].astype(bool)] if "ocr" in n03 else n03.iloc[0:0]
    notas_ocr = set(zip(o["rut"], o["anio"]))           # notas leidas por el 03n_ocr
    filas, lineas = [], 0
    for (rut, anio), g in p.groupby(["rut", "anio"]):
        nombre = pdfs.get((rut, int(anio)))
        co = cargar_coords(rut, anio, nombre) if nombre else None
        if not co:
            continue
        lineas += len(g)
        for r in g.itertuples():
            pg = co["paginas"].get(str(int(r.pagina)))
            ns = j.ref_de_linea(pg, r.valor)
            if not ns:
                continue
            clase, tit, buena = clasificar(r.codigo, r.valor, ns, notas[(rut, anio)])
            nx = nota_xml.get((rut, anio, r.codigo), "")
            ocr = bool(pg and pg.get("origen") == "ocr") or (rut, anio) in notas_ocr
            if clase == "referencia_errada" and ocr and nx != ",".join(map(str, ns)):
                clase = "lectura_ocr"
            filas.append(dict(rut=rut, anio=anio, estado=r.estado, codigo=r.codigo, valor=r.valor,
                              pagina=int(r.pagina), refs=",".join(map(str, ns)), clase=clase, titulos=tit,
                              nota_con_cifra=buena, nota_xml=nx, ocr=ocr))
    d = pd.DataFrame(filas, columns=["rut", "anio", "estado", "codigo", "valor", "pagina", "refs", "clase", "titulos",
                                     "nota_con_cifra", "nota_xml", "ocr"])
    d.to_csv(P / "referencias.csv", index=False, encoding="utf-8-sig")
    print(f"lineas ESF/ERI (actual, >= {j.MIN_NOTA:,}) en fondo-anio con notas: {lineas}; citan nota: {len(d)} "
          f"({len(d) / max(lineas, 1):.0%})")
    print("clase:", d["clase"].value_counts().to_dict())
    e = d[d["clase"] == "referencia_errada"]
    print(f"referencias erradas: {len(e)} lineas en {e[['rut', 'anio']].drop_duplicates().shape[0]} fondo-anio; "
          f"por anio {e.groupby('anio').size().to_dict()}")
    print(f"  de ellas con OCR (pagina del estado o notas), confirmadas por el XML: {int(e['ocr'].sum())}")
    xn = e[e["nota_xml"] != ""]
    if len(xn):
        acierta = [str(n) == str(b).split(":")[0] for n, b in zip(xn["nota_xml"], xn["nota_con_cifra"])]
        print(f"  con nota en el XML: {len(xn)}; el XML cita la nota que trae la cifra: {sum(acierta)}")
    pd.set_option("display.width", 220)
    print(e.sample(min(10, len(e)), random_state=1)[["rut", "anio", "estado", "codigo", "refs", "titulos",
                                                       "nota_con_cifra", "nota_xml"]]
          .assign(codigo=lambda y: y["codigo"].str[:35]).to_string(index=False) if len(e) else "")
    print(f"\nsalida: {P / 'referencias.csv'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

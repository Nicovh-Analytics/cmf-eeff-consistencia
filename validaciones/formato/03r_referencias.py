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

Omision (NIC 1.113, revision 2026-12-04): una cuenta que en el anio anterior o el siguiente cita su nota y en este
no, con la fila del estado encontrada, la columna de notas presente en la pagina (otra linea si cita) y la nota de
la cuenta partida en el anio: la linea omite su referencia. Revision 2026-12-04 (20 casos): cuando el XML tampoco
cita nota, 12 de 12 omisiones reales; cuando el XML si cita, 5 de 8 eran lectura nuestra (nota con letra "10a",
glosa en dos renglones). Cuenta como omision (columna cuenta, hallazgo referencia_omitida en el 04c) solo si el
XML tampoco cita, la pagina y las notas no son OCR, no hay un numero de nota a un renglon del monto (ref_cercana)
y la linea no es un total (Total gastos de operacion: citar la
nota en el total o en cada gasto es eleccion de la plantilla, no lo pide la NIC 1.113).

Lee:     hechos del PDF y del XML (motor/hechos), notas (03n), coordenadas (03a), cruce_resumen.csv
Escribe: referencias.csv (una fila por linea con referencia: rut, anio, estado, codigo, valor, pagina, refs,
         clase, titulos, nota_con_cifra, nota_xml, ocr), referencias_lineas.csv (todas las lineas leidas, con o
         sin referencia) y referencias_omitidas.csv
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


def fila_hallada(pagina, monto):
    """La fila del monto esta en la pagina (misma forma que busca ref_de_linea): sin ella, una referencia
    vacia es lectura y no omision."""
    if not pagina or monto is None or pd.isna(monto):
        return False
    forma = f"{abs(int(round(monto))):,}".replace(",", ".")
    return any(re.sub(r"[()\s−–—-]", "", str(w[0])) == forma for w in pagina["palabras"])


def ref_cercana(pagina, monto, alto=14):
    """Hay un numero de nota en la columna de notas a menos de un renglon (alto pt) de la fila del monto, en un
    renglon sin montos propios (ninguna otra linea lo reclama): la referencia existe pero no esta alineada con
    el monto ("19" entre dos glosas que cita a ambas; montos corridos un renglon abajo de la glosa). Solo
    descarta omisiones, no se usa como referencia (revision 2026-12-04: 3 de 3 de esos casos)."""
    if not pagina or monto is None or pd.isna(monto):
        return False
    forma = f"{abs(int(round(monto))):,}".replace(",", ".")
    pal = pagina["palabras"]
    for w in [w for w in pal if re.sub(r"[()\s−–—-]", "", str(w[0])) == forma]:
        fila = [o for o in pal if abs(o[3] - w[3]) <= 3]
        mts = [o for o in fila if re.search(r"\d\.\d{3}|\d{3,}", str(o[0]))]
        borde = min(o[1] for o in mts) if mts else w[1]
        for o in pal:
            if not (3 < abs(o[3] - w[3]) <= alto and pagina.get("ancho", 600) * 0.35 < o[1] < borde - 5
                    and re.search(r"\d", str(o[0])) and j.RE_TOK_REF.match(str(o[0]).strip())):
                continue
            if not any(abs(x[3] - o[3]) <= 3 and x[1] >= borde - 5 for x in pal):
                return True
    return False


def omisiones(t, notas):
    """Lineas que dejan de citar su nota. t: todas las lineas leidas (referencias_lineas). notas: {(rut, anio):
    [(titulo, texto, pagina, n)]}."""
    t = t[t["fila"]].copy()
    # pagina con columna de notas: alguna linea de la misma pagina cita (si ninguna cita, es la plantilla
    # o el lector no ve la columna: no es omision de una linea)
    con_col = t.groupby(["rut", "anio", "pagina"])["refs"].transform(lambda s: (s != "").any())
    cita = {(r, a, c) for r, a, c, x in zip(t["rut"], t["anio"], t["codigo"], t["refs"]) if x != ""}
    o = t[(t["refs"] == "") & con_col].copy()
    o["cita_antes"] = [(r, a - 1, c) in cita for r, a, c in zip(o["rut"], o["anio"], o["codigo"])]
    o["cita_despues"] = [(r, a + 1, c) in cita for r, a, c in zip(o["rut"], o["anio"], o["codigo"])]
    o = o[o["cita_antes"] | o["cita_despues"]]
    o["nota_cuenta"] = [next((str(x[3]) for x in notas.get((r, a), []) if titulo_de(c, x[0])), "")
                        for r, a, c in zip(o["rut"], o["anio"], o["codigo"])]
    o = o[o["nota_cuenta"] != ""].copy()
    cerca = o["ref_cerca"].astype(bool) if "ref_cerca" in o else pd.Series(False, index=o.index)
    o["cuenta"] = (o["nota_xml"] == "") & ~o["ocr"].astype(bool) & ~o["codigo"].str.startswith("Total") & ~cerca
    return o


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
    filas, todas, lineas = [], [], 0
    for (rut, anio), g in p.groupby(["rut", "anio"]):
        nombre = pdfs.get((rut, int(anio)))
        co = cargar_coords(rut, anio, nombre) if nombre else None
        if not co:
            continue
        lineas += len(g)
        for r in g.itertuples():
            pg = co["paginas"].get(str(int(r.pagina)))
            ns = j.ref_de_linea(pg, r.valor)
            ocr = bool(pg and pg.get("origen") == "ocr") or (rut, anio) in notas_ocr
            todas.append(dict(rut=rut, anio=anio, estado=r.estado, codigo=r.codigo, valor=r.valor,
                              pagina=int(r.pagina), refs=",".join(map(str, ns)),
                              fila=bool(ns) or fila_hallada(pg, r.valor), ocr=ocr,
                              ref_cerca=not ns and ref_cercana(pg, r.valor),
                              nota_xml=nota_xml.get((rut, anio, r.codigo), "")))
            if not ns:
                continue
            clase, tit, buena = clasificar(r.codigo, r.valor, ns, notas[(rut, anio)])
            nx = nota_xml.get((rut, anio, r.codigo), "")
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

    t = pd.DataFrame(todas)
    t.to_csv(P / "referencias_lineas.csv", index=False, encoding="utf-8-sig")
    om = omisiones(t, notas)
    om.to_csv(P / "referencias_omitidas.csv", index=False, encoding="utf-8-sig")
    oc = om[om["cuenta"]] if len(om) else om
    print(f"\nomision de la referencia: lineas leidas {len(t)}, con la fila hallada {int(t['fila'].sum())}; "
          f"sin referencia en una pagina con columna de notas, que cita su nota el anio anterior o el siguiente y con "
          f"la nota de la cuenta partida: {len(om)} lineas en {om[['rut', 'anio']].drop_duplicates().shape[0]} "
          f"fondo-anio (OCR {int(om['ocr'].sum())}; el XML si cita nota en {int((om['nota_xml'] != '').sum())})")
    if len(om):
        print(f"  cuentan (el XML tampoco cita, sin OCR, no es total, sin nota a un renglon): {len(oc)} lineas en "
              f"{oc[['rut', 'anio']].drop_duplicates().shape[0]} fondo-anio")
    if len(oc):
        print("  por anio:", oc.groupby("anio").size().to_dict())
        print("  cuentas mas frecuentes:", oc["codigo"].str[:40].value_counts().head(8).to_dict())
        print(oc.sample(min(12, len(oc)), random_state=1)[["rut", "anio", "estado", "codigo", "pagina", "cita_antes",
                                                          "cita_despues", "nota_cuenta", "nota_xml", "ocr"]]
              .assign(codigo=lambda y: y["codigo"].str[:35]).to_string(index=False))
    print(f"\nsalida: {P / 'referencias.csv'}, referencias_lineas.csv, referencias_omitidas.csv")
    return 0


if __name__ == "__main__":
    sys.exit(main())

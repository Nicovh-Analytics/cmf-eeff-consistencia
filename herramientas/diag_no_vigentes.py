"""
Diagnostico: sonda de fondos no vigentes antes de la corrida completa
=====================================================================

El universo v2.6 son los fondos vigentes a la fecha de descarga (sesgo de supervivencia: solo 6 fondos
"dejan de informar" en 15 anios). El recolector ya trae INCLUIR_NO_VIGENTES, pero el POST con vig=NV
nunca se verifico. Esta sonda, con pocas peticiones:

  1. baja el listado NV y cuenta fondos (dimensiona la corrida: n x 15 anios de POST)
  2. muestra las celdas de las primeras filas (por si el listado trae fecha de cancelacion, que
     permitiria saltar anios sin datos)
  3. hace el POST real para N_PRUEBA fondos NV en ANIOS_PRUEBA y cuenta enlaces XML/PDF

Los HTML quedan en el cache del recolector (data/html/): la corrida completa no los vuelve a pedir.

Uso:     python herramientas/diag_no_vigentes.py > verificacion/ver_no_vigentes.txt
Trae RUT y nombres: la salida va a verificacion/ (no se versiona).
"""

import importlib.util
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "extraccion"))
_spec = importlib.util.spec_from_file_location("recolector", RAIZ / "extraccion" / "01_recolector.py")
rec = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rec)

N_PRUEBA = 5
ANIOS_PRUEBA = (2019, 2014)   # un anio medio y uno antiguo: los NV cerraron en fechas distintas


def main():
    rec.DIR_HTML.mkdir(parents=True, exist_ok=True)
    s = rec.crear_sesion()

    vi = rec.obtener_fondos(s, "VI")
    nv = rec.obtener_fondos(s, "NV")
    ya = {f["rut"] for f in vi}
    solo_nv = [f for f in nv if f["rut"] not in ya]
    print(f"vigentes {len(vi)} | no vigentes {len(nv)} | NV nuevos {len(solo_nv)}")
    print(f"POST extra estimados: {len(solo_nv) * len(rec.ANIOS)} "
          f"(~{len(solo_nv) * len(rec.ANIOS) * 3 / 3600:.1f} h a ~3 s c/u)")
    print("vig en enlaces NV:", sorted({f['vig'] for f in solo_nv}))

    # Celdas crudas: ver que columnas trae el listado NV
    r = rec.pedir(s, "GET", rec.URL_LISTADO, params={"mercado": "V", "Estado": "NV", "entidad": "RGFMU"})
    filas = rec.BeautifulSoup(r.text, "lxml").select("tr")
    print("\nprimeras filas del listado NV:")
    for tr in filas[:4]:
        print("  ", [td.get_text(strip=True) for td in tr.find_all(["td", "th"])])

    print(f"\nPOST de prueba ({N_PRUEBA} fondos x {ANIOS_PRUEBA}):")
    con_datos = 0
    for f in solo_nv[:N_PRUEBA]:
        for anio in ANIOS_PRUEBA:
            html, origen = rec.obtener_html(s, f, anio)
            if html is None:
                print(f"  {f['rut']} {anio}: SIN RESPUESTA")
                continue
            enl = rec.extraer_enlaces(html)
            con_datos += bool(enl)
            tipos = sorted(e["tipo"] for e in enl)
            print(f"  {f['rut']} {anio} [{origen}] html {len(html):>7} chars | enlaces {tipos}")
            if origen == "red":
                rec.dormir(rec.PAUSA_POST)
    print(f"\nfondo-anio con enlaces: {con_datos}/{N_PRUEBA * len(ANIOS_PRUEBA)}")
    print("Si hay enlaces en algunos -> el payload NV sirve: activar INCLUIR_NO_VIGENTES.")
    print("Si todos dan 0 y el html es corto -> revisar el POST en DevTools con un NV.")


if __name__ == "__main__":
    main()

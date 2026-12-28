# Lectura del PDF: cómo se reconstruyen los estados, parámetros y estado (v2.7)

Referencia del lector por reglas: qué hace cada paso, con qué valores y cuánto rinde. Sirve de línea base para
cualquier reemplazo o complemento (por ejemplo, con aprendizaje automático). Los motivos de cada regla están en
[`decisiones.md`](decisiones.md) (D-CU32, D-CU39, D-CU40) y en los *Hallazgos de método* del README.

## 1. Flujo

| paso | script | entrada → salida |
|---|---|---|
| texto y páginas de estados | `validaciones/fidelidad/03_cruce_PDF.py` | PDF → texto de las primeras 25 páginas, páginas de cada estado por título |
| coordenadas | `validaciones/fidelidad/03a_coordenadas.py` | PDF con texto → `coords_pdf/{rut}/{anio}/{pdf}.json.gz`, palabras `[texto, x0, x1, top, bottom]` en puntos (pdfplumber, caracteres unidos en palabras) |
| OCR | `validaciones/fidelidad/03a_ocr.py` + `comun/ocr.py` | páginas sin texto → mismo formato más la confianza de Tesseract como sexto elemento; la página queda con `origen="ocr"` |
| rescate | `03a_ocr.py` (03p) | fondo-año sin ningún estado ubicado → OCR de las primeras 15 páginas más las guiadas por el texto del OCR de notas |
| líneas | `comun/lector_espacial.py`, `comun/lector_multicolumna.py` | palabras → líneas `(glosa, actual, anterior)`; el ECP, por columnas de serie |
| estados | `03b_estructura.py` (ESF, ERI, EFE), `03d_ecp.py` (ECP) | líneas → subtotales ubicados y si suman; bloques del ECP |
| diagnóstico | `herramientas/diag_lectura.py`, `diag_plantilla.py`, `diag_sin_estados.py` | cada cifra distinta del XML → huella, evidencias y clase |

El lector **no usa el XML para leer**: auditar un documento usando como árbitro al documento auditado sesga el
resultado. El XML entra después, para comparar. La única excepción es el emparejador (`comun/emparejar.py`): usa el XML para
confirmar que unos montos sin glosa van a la línea vecina, y desde v2.9 solo los pone en una glosa sin ninguna cifra impresa
(hasta v2.8 podía reemplazar lo impreso: 39 renglones en 20 fondo-año, medido con `herramientas/medir_corridos.py`).

## 2. Parámetros

### Geometría (texto nativo)

| constante | valor | qué decide | medido |
|---|---|---|---|
| `GAP_UNION` | 2,0 pt | trozos del mismo monto | 0,0–0,1 pt |
| `GAP_FRANJA` | 20 pt | separación mínima entre columnas | 70–90 pt |
| `TOL_FRANJA` | 20 pt | borde derecho del monto → su columna | guion centrado ~13 pt |
| `TOL_FILA` | 12 pt | distancia vertical monto → glosa | hasta 6 pt |
| `DESFASE_CLUSTER` | 5 pt | montos de las dos columnas que forman un mismo renglón | |
| `DESFASE_TRAMO` | 30 pt | renglones de montos seguidos que se emparejan en orden con sus glosas | |
| `DESFASE_SPREAD` | 6 pt | diferencia máxima entre los desfases de un tramo (el desfase debe ser parejo) | 6 a 13 pt de desfase en las páginas reales |
| `ALINEADO_EXACTO` | 1 pt | un grupo de montos a esta distancia de otra glosa no se mueve | guion OCR a 2 pt de la glosa vecina |
| `TOL_CORRIDO` | 32 pt | monto alineado a la izquierda bajo un subrayado ancho | 28 pt |
| `GAP_ANIOS` | 8 pt | años del encabezado en dos líneas vecinas (2011) | 114 y 118 pt |
| tolerancia del año | `max(20, min(35, 0,45 × paso entre columnas))` | año centrado sobre una columna ancha; gana el más cercano | 24 pt del borde |
| `HUECO_LETRA` | 1,5 pt | letras de una palabra vs. palabras | −1 a +0,7 dentro; 1,6+ entre |
| `UMBRAL_ESPACIADA` | 0,5 | fracción de palabras de 1 carácter: página con letras espaciadas | |
| `X_MIN` (ECP) | 25% del ancho | las columnas de serie se buscan a la derecha | |
| `MIN_FRANJA` (ECP) | 3 montos | una columna real | |
| `TOL_LINEA` (ECP) | 3,0 pt | palabras de una misma línea | |
| signo | paréntesis o guion pegado (< 6 pt) | | |

Expresiones de lectura: monto `^\(*[-−–—]?[\d.]*\d[\d.]*(,\d{2})?\)*$`; miles con coma por OCR
`^\(?-?\d{1,3}(?:[.,]\d{3})+\)?[.,]?$`; una fecha `31.12.2021` es texto, no monto.

### OCR (Tesseract, idioma español)

| constante | valor | qué decide |
|---|---|---|
| `DPI`, `PSM` | 300, 6 | primera variante |
| `VARIANTES` | (300, 6), (400, 6), (300, 4), (400, 4) | si la confianza numérica de la primera es < `CONF_OK`, se prueban todas y gana la de **mayor confianza**, nunca la que cuadra |
| `CONF_OK` | 90 | confianza numérica suficiente |
| `MIN_MONTOS_GIRO` | 5 | menos montos leídos: se prueba la página girada 270° y 90° (ECP apaisados) y gana la que lee más montos |
| `TOL_LINEA_OCR` | 5,0 pt | en páginas OCR, los montos del ECP quedan 3–5 pt fuera de la línea de su glosa |
| `GAP_GRUPO_OCR` | 6 pt | une un monto partido en dos palabras por un espacio entre grupos de miles (`1.234` + `.567`) |
| borde de tabla | `^[|\[\]]+` / `[|\[\]]+$` | el borde pegado al monto se saca |
| binarizar | no | empeora (98% contra 100% en la calibración) |
| `--repasar` | 4 variantes | páginas con diferencias contra el XML se releen; se reemplaza solo si sube la confianza |

Calibración (EFE sintéticos con cifras conocidas): 100% de montos exactos con imagen limpia, ~99% con escaneo
simulado y ninguna "suma falsa": cuando el OCR erra un dígito, el subtotal deja de sumar. Por eso un estado OCR
que no cuadra se trata como lectura, no como error del PDF.

### Páginas de estados

| constante | valor | qué decide |
|---|---|---|
| `MAX_PAG` | 15 | páginas que se extraen si no se ubicó ningún estado |
| filtro de página de estado | 5 montos con miles, u 8 montos de 1–3 dígitos (`MIN_CHICOS`) | un fondo de pocos días en MUS$ no tiene separador de miles |
| `MIN_CID` | 0,5 | fracción de palabras `(cid:` para considerar la página ilegible |
| `MAX_PALABRAS_IMAGEN` | 80 | título y pie con texto y la tabla como imagen |
| `MAX_TITULO`, `MAX_FILAS_TITULO` | 120 caracteres, 10 filas | un título está arriba y es corto |
| transición IFRS (2011) | `conciliacion` + `ifrs|niif|pcga|...` en el encabezado | la nota de conciliación no es un estado |

### Validación

| constante | valor |
|---|---|
| `TOL` (03b, 03d) | 2 (redondeo al sumar líneas) |
| `MAX_PARTES_AGREGACION` | 3 líneas del PDF por cifra del XML |
| materialidad | 100 en M$ y 1 en otras monedas (`config.py`) |

## 3. Cuánto rinde (v2.7)

| medida | valor |
|---|---|
| fondo-año legibles | 7.418 de 7.430: 6.811 texto, 468 escaneados completos, 139 mixtos |
| subtotales ubicados | 98,7% (antes de leer por posición: 96%) |
| cifras OCR distintas del XML (03b/03c) | 1,41% (antes del diagnóstico: 3,21%) |
| cifras del ECP escaneado | 9.003 leídas, 2,40% distintas del XML |
| columna equivocada | OCR 5, texto 104 |
| ECP | bloque del año en 7.221 de 7.428 (97,2%); confiable (todas las filas suman al Total) 6.161; 732 más con el Total verificable |
| errores por 100 fondo-año (texto / OCR / mixto) | 18,1 / 6,6 / 18,7 |
| por estado en OCR contra texto (errores por 100) | ESF 4,5 / 4,9; ERI 1,7 / 4,6; EFE 0,2 / 6,1; ECP 0,2 / 2,4 |
| escape del OCR (lo tratado como lectura que es error real) | 4 de 30, 13% (IC 5–30%) |

El OCR rinde como el texto en el ESF y casi no detecta nada en el EFE y el ECP: ahí todo lo que no cuadra se trata
como lectura. Es el punto débil medido.

## 4. Fallas conocidas

Huellas de `diag_lectura` sobre las 3.943 cifras del PDF distintas de su XML: cero (monto no leído), escala,
un dígito, transposición, dígito de más o de menos, montos pegados, otra columna, otra línea, otro monto,
sin huella. Confusiones típicas de Tesseract: 8→3, 5→3, 7→1, 9→0, 5→8, 6→0, 3→8. La 8→3 se comete con
confianza alta y un segundo OCR casi no la corrige (55 → 51).

Lo que el lector no resuelve:
- **ECP por series:** 1.060 bloques no confiables y 207 fondo-año sin bloque; los nombres de serie no coinciden
  entre PDF y XML, así que las series no se comparan una a una.
- **ERI con montos de 1–2 dígitos:** las columnas no se forman.
- **Dos fondo-año con estados presentes y no leídos:** un ESF de una sola columna con tres montos, un escaneado
  de 93 páginas.
- **Mixtos:** la lectura se marca por fondo-año, no por página.
- **Un solo renglón desfasado:** un monto suelto lejos de su glosa no se mueve (podría ser el de una glosa que el OCR no leyó); queda como lectura.

## 5. Datos para entrenar o evaluar

| dato | dónde | sirve para |
|---|---|---|
| palabras con coordenadas (y confianza en OCR) | `coords_pdf/` | entrada de cualquier modelo de página |
| páginas de cada estado | `estructura_efe.csv`, `ecp_bloques.csv` | etiquetas de tipo de página |
| cifra del PDF contra cifra del XML por línea | `estructura_efe.csv`, `identidades_no_cuadra.csv`, `ecp_chequeos.csv` | etiquetas débiles: donde coinciden, la lectura es correcta |
| huella de cada cifra distinta | `verificacion/diag_lectura.csv` (privado) | catálogo de errores de lectura |
| revisiones manuales | `verificacion/revision_*.xlsx` (privado) | verdad de terreno de lectura y de errores |

Condiciones para cualquier modelo que reemplace o complemente una parte del lector:
- **Sin el XML en la inferencia.** Puede usarse para entrenar (etiquetas débiles), nunca para leer el documento
  que se audita.
- **Partición por administradora o por plantilla**, no al azar: las plantillas se repiten dentro de una
  administradora y una partición aleatoria mide memoria, no generalización.
- **Medir contra la lista de errores, no solo contra la cobertura.** Un lector que lee más puede crear errores
  falsos (Hallazgo de método 7).
- **Ninguna "suma falsa".** Un modelo que completa cifras para que cuadren esconde errores reales. Por eso se
  prefieren modelos que clasifican o localizan sobre modelos que generan el estado completo.

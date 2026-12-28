<!-- Generado por verificacion/anonimizar_docs.py desde decisiones_privado.md. No editar aqui. -->

# Registro de decisiones

Cada regla del pipeline existe por un caso concreto. Este archivo documenta **qué se decidió, qué caso lo motivó y qué efecto tuvo**, para que cualquier cifra del análisis se pueda rastrear hasta su origen.

Formato de cada entrada: **Caso** (qué se observó) · **Decisión** (qué se hizo) · **Efecto** (cómo cambiaron los números) · **Límite** (lo que la decisión no resuelve).

**Cierre 04/07 (con materialidad por moneda, ver config.py):** de 607 candidatos, 133 con gravedad demostrada por regla (gravedad_auto), 190 observaciones inmateriales y 284 para revisión manual. 07 separa subtotal_vacio (4) de modificado_saldos (69) y marca 204 fondo-año con identidades internas rotas (C/C2).

---

## Premisas del proyecto

**P1. Pregunta.** ¿El PDF auditado y firmado que lee el público es un espejo fiel del XML que la AGF envía a la CMF, en los cuatro estados financieros principales (ESF, ERI, ECP, EFE)?

**P2. El XML es la referencia, no la verdad.** El XML pasa una validación lógico-matemática de la CMF, por eso se usa como punto de comparación. Pero esa validación verifica, por ejemplo, que las series sumen el total, no que cada serie tenga el valor correcto (ver H1). Por lo tanto, **el cruce detecta desacuerdo entre documentos, no cuál de los dos está mal**. La atribución se hace después, caso a caso.

**P3. Alcance actual Fase 1.** Fondos mutuos vigentes, cierres anuales (diciembre) 2011-2025. Desde 2011 los EEFF de fondos mutuos son IFRS y anuales (Circular 1997), y todos los cierres anuales van auditados.

---

## 1. Recolección (`01_recolector.py`)

**D1. Flujo de la fuente.**
- Caso: exploración con DevTools sobre el sitio de la CMF.
- Decisión: tres pasos. (1) GET al listado de fondos (`rut` + `row`). (2) POST a `entidad.php?pestania=3` con `mm`/`aa` en el cuerpo. (3) GET a `ifrs_xml_verarchivo` con los parámetros del enlace.
- Detalle: los campos del CMS (`cid`, `fdid`, `context_iid`, etc.) se verificaron idénticos en dos fondos distintos (rut F01 y F02): son constantes, no tokens de sesión.
- Detalle: el parámetro `row` (rowid de Oracle) no es derivable del RUT; sale del listado. El servidor tolera tanto `+` como `%20` en ese parámetro.

**D2. Solo cierres anuales.**
- Decisión: solo `mm=12`.
- Motivo: es el único período auditado; hace homogénea la comparación.
- Límite: el recolector soporta más alcance (no vigentes, otros meses), pero la fase 1 lo acota. Ver "Extensiones previstas".

**D3. Filtro por prefijo de archivo.**
- Caso: una prueba con 5 fondos bajó 104 archivos donde se esperaban ~50. Bajo la ruta `/fmifr/notas/` conviven tres PDF: `FMNO` (EEFF completos), `FMDA` y `FMDR` (dictamen y declaración de responsabilidad).
- Decisión: filtrar por prefijo del nombre (`FMEF` = XML, `FMNO` = PDF), no por ruta.
- Efecto: ~2 archivos por fondo-año en la corrida completa. El `FMNO` ya incluye el dictamen.

**D4. Recolección reanudable y conservadora.**
- Decisión: caché de HTML en disco (si existe, no se repite el POST); recorrido año → fondo, del más reciente al más antiguo; pausa adaptativa (mínimo 2x el tiempo de respuesta del servidor); User-Agent identificable con correo de contacto; descargas atómicas (`.part` + renombrar).
- Efecto: segunda corrida sobre datos completos = 0 peticiones. Corrida completa sin un solo error del servidor.

**D5. Solo se publica el último envío.**
- Caso: exactamente un XML por fondo-año en toda la descarga.
- Consecuencia: los reenvíos no son observables directamente. Un timestamp tardío puede ser presentación fuera de plazo **o** rectificación posterior; no se pueden distinguir.

**D6. Solo fondos vigentes.**
- Límite: sesgo de supervivencia. Los fondos que cerraron no están, y en los años antiguos el universo es una fracción del actual. Opción preparada en el script (`INCLUIR_NO_VIGENTES`) pero sin verificar contra el sitio.

---

## 2. Parseo de XML (`02_parser.py`)

**D7. Formato largo.**
- Decisión: una fila por cifra (`rut | anio | contexto | codigo | serie | nota | valor`).
- Motivo: no todos los fondos reportan las mismas cuentas ni series; el formato largo no necesita saberlo de antemano.
- Efecto: 4.512 XML → ~1,08 millones de filas, 90 códigos de cuenta distintos. La taxonomía es uniforme entre AGF.

**D8. Escala y signo.**
- Montos en miles (verificado contra el PDF: `5233424` en el XML = `5.233.424` en el PDF).
- Gastos, rescates y compras van en negativo en el XML.

**D9. Reparación de encoding.**
- Caso: 170 XML (3,8%) no parseaban. Archivos declarados UTF-8 con tildes y eñes en Latin-1 (`Compa\xf1ia`, `Ita\xda`, `D\xf3lar`), y uno con `encoding="iso-F03-K"` (el RUT del fondo pegado en la declaración).
- Decisión: intentar UTF-8; si falla, decodificar como cp1252, corregir la declaración y reparsear. Columna `reparado` marca cada caso. El orden importa: cp1252 acepta casi cualquier byte, así que probarlo primero leería mal archivos UTF-8 válidos sin avisar.
- Efecto: 0 errores; los 170 reparados son exactamente los que fallaban.
- Hallazgo: la CMF aceptó y publicó XML que no son XML válido.

**D10. Auditores: normalizar por nombre, no por número.**
- Caso: el número de registro del auditor no identifica a la firma. KPMG aparece como 9, 09, 4, 40, 48 y 899073002; el número 1 incluye a Deloitte, KPMG y EY; hay RUT en el campo de número. Los nombres tienen errores ("KPGM", "ERNEST YOUNG", "x").
- Decisión: firma canónica por palabras clave del nombre (`auditor_firma`). Cambios de marca legítimos: Horwath HB → Crowe; Ernst & Young → EY. Número sin ceros a la izquierda. Columna `auditor_num_inconsistente` cuando el número apunta a otra firma.
- Efecto: Big Four = 97,7% de los envíos (por conteo). 74 envíos con número inconsistente, 26 sin nombre de auditor.

---

## 3. Cruce XML ↔ PDF (`03_cruce_PDF.py`)

**D11. Cruzar por números, no por glosas.**
- Decisión: por cada cifra del XML, buscar si el monto aparece en las páginas de estados del PDF (ida). En reversa, montos del PDF que no existen en el XML (huérfanos).
- Motivo: no requiere mapear ~90 glosas por AGF ni entender cada layout.
- Patrón clave: una discrepancia real aparece como **par**: cifra XML no encontrada + monto huérfano.
- Límite: no verifica que el monto esté en la línea correcta.

**D12. Ubicar páginas de estados por contenido.**
- Decisión: una página es de estados si contiene ≥3 cifras del XML; se deja de leer al empezar las notas (las notas repiten cifras y darían falsos aciertos).
- Huérfanos: solo montos escritos con separador de miles, para excluir años y números de nota.

**D13. Inicio de notas: solo en el encabezado.**
- Caso: AGF G (y otras) incluyen un índice ("Contenido") que menciona "Notas a los estados financieros"; el script lo tomaba como inicio de notas y dejaba de leer justo antes de los estados.
- Decisión: la frase cuenta solo si está en las 3 primeras líneas de la página.
- Efecto: `sin_paginas_de_estados` 1.337 → 114.

**D14. Extracción separada del cruce, con caché y en paralelo.**
- Decisión: etapa 1 guarda el texto de las primeras 25 páginas de cada PDF (y sus metadatos) en JSON; etapa 2 cruza leyendo los JSON. Procesos paralelos (núcleos − 2).
- Efecto: extracción completa en ~17 min con 14 procesos; cada ajuste posterior del cruce toma ~1-2 min.
- Además: chequeo `%PDF` separa archivos que no son PDF (`no_es_pdf`) de PDF dañados.

**D15. Texto espaciado (re-extracción con otra tolerancia).**
- Caso AGF K F04-2023: la tabla del ECP salía como `2 .5 6 1 .2 9 8`. pdfplumber inserta un espacio cuando dos caracteres están a más de `x_tolerance` (3 pt por defecto). Probado: falla con 3, funciona de 4 a 8 sin pegar columnas.
- Caso AGF I F05-2023: mismo problema, pero la extracción sale por columnas (un monto por línea), y el primer detector no lo veía.
- Decisión: detectar páginas espaciadas (letras sueltas en una línea **o** números con dígitos separados), re-extraerlas con `x_tolerance=5` y, por página, usar la versión que encuentra más cifras del XML. Si la marca era falsa, ambas versiones dan lo mismo.

**D16. Signo: convención de presentación.**
- Caso: AGF T presenta los gastos en positivo bajo un título "Gastos" (XML -703, PDF 703). 97 de 125 fondos con este perfil eran de AGF T.
- Decisión: `pct_valor_abs` cuenta el monto aunque el signo difiera; los signos siguen visibles en `signo_distinto`.
- Límite: no distingue convención de error real (un activo en negativo). Refinable restringiéndolo a cuentas de gasto.

**D17. Redondeo ±1.**
- Caso AGF I F05-2023: diferencias de exactamente 1 en ambas direcciones (XML -24.406.945 / PDF (24.406.944)), por redondeo al expresar en miles.
- Decisión: estado `ok_redondeo` para diferencias de ±1, solo en montos ≥1.000 (en cifras chicas, ±1 puede ser coincidencia). Esos montos no cuentan como huérfanos. `pct_tolerante` = ignora signo y redondeo.
- Efecto: +226 fondos al 100% tolerante.

**D18. Montos partidos (candidatos de unión).**
- Caso AGF AA F06-2025: un espacio tras el primer dígito: `8 6.389.311`, `6 .526`, `3 50.354`.
- Decisión: generar la versión unida solo como **candidata**; cuenta si coincide exactamente con una cifra del XML (`ok_union`). No se reescribe el texto porque `15 5.233.424` (nota 15 + monto, en AGF M) también encaja en el patrón.
- Efecto: bajo 90% tolerante 517 → 334. **"Pares" (posibles hallazgos) 184 → 40**: casi todos los "hallazgos" de AGF AA eran montos partidos.

**D19. Estados publicados como imagen.**
- Caso AGF I F05-2023: el EFE es una imagen; la página tiene 228 caracteres (solo el encabezado) y 1 imagen.
- Decisión: marcar páginas con el título de un estado en el encabezado y <500 caracteres, excluyendo índices (`paginas_sin_tabla`). Sin OCR por ahora: agrega su propio error en los dígitos, justo lo que el cruce necesita evitar.
- Efecto: 89 fondos con al menos un estado como imagen.

**D20. Elegir la versión de cada página por montos grandes; varias tolerancias.**
- Caso AGF K F04-2023: la versión re-extraída de la página del ECP era correcta, pero el cruce elegía la original espaciada. Criterio anterior: gana la versión con más aciertos. La versión espaciada ('2 .5 6 1') genera muchos dígitos sueltos que coinciden por azar con cifras chicas del XML (en una simulación: 181 aciertos contra 7 de la versión limpia).
- Caso AGF I F07-2022: la página del ERI seguía espaciada con x_tolerance=5.
- Decisión: puntaje por página = (aciertos en montos ≥ 1.000, aciertos totales); el total solo desempata. Las páginas marcadas se re-extraen con tolerancias 5, 8 y 12, y el cruce elige la mejor. Una tolerancia que pegue columnas produce menos montos válidos y pierde sola.
- Efecto: fondos que usan páginas re-extraídas 222 → 301; 100% tolerante 2.811 → 2.878; bajo 90% tolerante 334 → 228. "Páginas no leídas" quedó disperso (máx. 11 casos por AGF).
- Cierre de etapa: los 115 fondos restantes con perfil "páginas no leídas" se etiquetan como "verificación parcial"; no se persiguen caso a caso.

**D21. Candidatos: emparejar de verdad, no solo "hay faltantes y hay huérfanos".**
- Caso: la regla inicial (al menos una cifra faltante y al menos un huérfano) produjo 916 candidatos (21,5% del universo), no creíble para estados auditados. Un huérfano puede ser un subtotal propio del PDF o hasta un RUT (AGF V F08-2024: `80276200`), y se "emparejaba" con cualquier cifra no leída.
- Firmas de una discrepancia real, observadas en casos concretos:
  - Redistribución: la suma de lo faltante = la suma de lo huérfano (H1, AGF M F09).
  - Discrepancia consistente: la misma diferencia en 2+ cifras distintas, porque un número distinto en una línea se arrastra a los subtotales (AGF C F10-2017: 12.237 en compras, flujo neto y aumento neto de efectivo; AGF F F11-2017: 10 en ventas y flujo neto).
- Decisión: clasificar cada candidato en redistribucion / discrepancia_consistente / par_aislado (un par con diferencia ≤1% y monto ≥1.000) / sin_par_plausible (pasa a verificación parcial). Se usan montos únicos para que las filas repetidas del PDF no cuenten dos veces. Diferencias ≤5 se marcan como posible redondeo acumulado.
- Materialidad: sobre la diferencia, no sobre el tamaño de la línea (AGF C: 12.237, no 87 millones).
- Efecto: candidatos 916 → 607 en la versión actual del 04 (ver README).
- Límite: la clasificación ordena la revisión; no reemplaza la verificación manual de cada caso.

### D22. Clasificación de casos confirmados: subtipo y gravedad

Cada caso confirmado lleva subtipo (mecanismo), gravedad (efecto sobre el documento), ajuste compensatorio, columna (actual/comparativo) y documento con error (PDF/XML/ambos/criterio).

**Gravedad** (independiente del monto y del año):
- 1: la diferencia queda dentro de un subtotal; subtotales y saldo final iguales.
- 2: cambian subtotales relevantes (flujo de operación, total ingresos, aumento neto) o el comparativo se modificó sin revelación; saldo final igual.
- 3: el documento no suma internamente o se contradice.

**Subtipos:** reclasificacion, diferencia_cambio, redistribucion_series, error_aritmetico, transposicion, comparativo_modificado, ajuste_redondeo, linea_sin_codigo, bruto_vs_neto, error_signo, rotulo_incorrecto.

**doc_con_error = criterio** cuando ninguno de los dos documentos está mal (diferencia de presentación). Nunca llega a gravedad 3.

**Materialidad y gravedad son ejes separados.** El hallazgo mide prolijidad del proceso de reporte, no errores materiales: un PDF auditado que no suma es una falla de control aunque la diferencia sea mínima.

---

## 4. Estado del cruce al cierre de la etapa 03

Foto de la corrida de D19 (antes de D20); las cifras vigentes están en el README.

| Estado | Fondos |
|---|---|
| Espejo perfecto (tolerante) | 2.811 |
| ok bajo 90% tolerante | 334 (89 con algún estado-imagen) |
| `sin_texto` (PDF escaneados) | 159 (concentrados en 2011-2013) |
| `sin_paginas_de_estados` | 83 |
| `no_es_pdf` | 15 (13 de ellos en 2021) |

Entre los 264 fondos bajo 90% sin imágenes: 224 con perfil "páginas no leídas" (concentrados en AGF I y AGF K) y 40 "pares".

**Muestra de verificación (cerrada):** 30 casos (15 más materiales + 15 aleatorios, 5 por tipo). 30/30 confirmados; 15/15 en aleatorios. Con n=15 y 0 falsos positivos, la tasa de falsos positivos es < ~20% (95%), no 0%. Gravedad: 12 / 7 / 11 (1/2/3). En aleatorios, 5 de 15 son gravedad 3.

**Reglas de subtipo_probable (04), validadas contra la muestra:** redistribucion_series 3/3, agregacion_xml 9/9 (incluye línea sin código y reclasificación de una línea con código), rotulo_incorrecto 1/1, dif_menor 2/2 redondeos + 1 error aritmético (delta chico no implica gravedad baja). Falso positivo corregido en la firma de series: series con inicio y neto ~0 hacían calzar cierres redondeados.

**Parciales (848), diagnóstico:** 473 con ≤3 cifras faltantes. De sus 424 cifras grandes (≥10.000), búsqueda en todo el texto del PDF: 0 en otra página, 242 ausentes, 182 con un número cercano (≤1%) en páginas de estados: 165 ruido (otro número de magnitud similar), 15 redondeo de ±2 a ±5, 2 diferencia de un dígito (F12-2013, F13-2022; el valor del PDF coincide con otra cifra del XML y por eso no formó par). Conclusión: los parciales esconden muy pocos errores; el hueco del detector existe pero es marginal.

---

## 5. Hallazgos verificados a mano

**H1. AGF M F09, reporte 2024, ECP del período comparativo (2023), por serie.** El total y la serie B coinciden (2.205.457), pero las otras cinco series son distintas. XML: -61.763.459 / 2.410.956 / 858.230 / 63.847.756 / -3.190.558. PDF: 2.100.214 / 2.886 / 52.322 / (11.972) / 19.475. Las cifras del PDF son coherentes con el tamaño de cada serie; las del XML se compensan entre sí. Probable error en la generación del XML (la suma por serie pasa la validación de la CMF). Mismo patrón en AGF M F14. Pendiente: confirmar con el XML 2023 del mismo fondo (continuidad entre períodos).
**Mecanismo demostrado (muestra, ids 22, 23, 30):** en el ECP del período anterior, el XML carga inicio, aportes, rescates y neto por **posición de columna** (orden del PDF ≠ orden de series del XML), mientras los cierres sí quedan en la serie correcta. El resultado por serie queda como diferencia (cierre − inicio − neto), lo que fuerza la cuadratura. La reconstrucción por posición reproduce exactamente los resultados del PDF en los tres fondos. Totales del fondo iguales: la validación CMF por suma no lo detecta. Tres fondos de la misma AGF en el reporte 2024 → problema de proceso de carga, no caso aislado.
**Alcance en el universo (regla automática, ver D22):** 4 fondo-año, todos AGF M: 3 en el reporte 2024 y 1 en el reporte 2022 (comparativo 2021; serie BCH ↔ APVDIGITAL). En el caso 2022 el XML comparativo además difiere del XML 2021 original, que coincide con el PDF.

**H2. XML mal formados aceptados por la CMF durante 15 años.**
- Condición: 170 XML (3,8%) declaran UTF-8 pero contienen caracteres en Latin-1 (ver D9). No son XML válidos y fueron aceptados y publicados.
- Concentración: 5 AGF explican 155 de 170 (91%): AGF I 42 envíos (16 fondos, 2011-2025), AGF AA 39 (28 fondos, 2014-2025), AGF T 30 (9 fondos, 2011-2025), AGF C 23 (5 fondos, 2011-2017), AGF B 21 (5 fondos, 2013-2025).
- Por año (EEFF): entre 2% y 5% cada año de 2011 a 2024; salto a 10,1% en 2025 (43 casos).
- Mecanismo del salto: el error solo se manifiesta si el archivo contiene caracteres no ASCII. En 2025 aparece una variante nueva del nombre del auditor, "PriceWaterhouseCoopers Consultores, Auditores y Compañia Limitada", en exactamente 28 envíos: los 28 reparados de AGF AA auditados por PwC. Hasta 2024 esos fondos registraban "PRICEWATERHOUSECOOPERS Y CIA. LIMITADA", sin ñ: el defecto existía pero estaba latente.
- Control: en 2025, 16 envíos de otras AGF registran "...Y COMPAÑIA LIMITADA" (misma Ñ, mismo año, mismo auditor) y se parsean sin error. El defecto está en el generador de XML de cada AGF, no en la CMF ni en el auditor.
- Conclusión: la recepción de la CMF no rechazó XML mal formados en toda la ventana 2011-2025. El alcance de sus validaciones físicas y lógicas está pendiente de confirmación (solicitud enviada).
- Límite: 170 es un piso. Un generador defectuoso solo se delata cuando el archivo trae tildes o eñes; las AGF sin caracteres especiales en sus datos podrían tener el mismo defecto sin que sea observable.

**H3. Comparativo 2024 modificado sin revelación, con inconsistencia interna (fondo con dos series, AGF R, EEFF 2025).**
- Condición: en el PDF de los EEFF 2025, el ECP comparativo 2024 muestra aportes 799.501 y resultado del ejercicio 80.400. El ERI del mismo PDF muestra un resultado 2024 de 117.437. El PDF 2024 (auditado y publicado en su momento), el XML 2024 y el XML 2025 coinciden entre sí: aportes 762.465 y resultado 117.437. Los saldos inicial (379.076) y final (375.196) coinciden en todas las fuentes. Por serie, la serie B cierra en cero con un resultado de (298.542) en el comparativo del PDF 2025, contra 49.596 en el original.
- Criterio: una reclasificación de cifras comparativas debe revelarse (naturaleza, monto y motivo). El PDF 2025 declara en su nota 2c que no se efectuaron reclasificaciones a los EEFF al 31-12-2025 y 2024.
- Desviación: el comparativo difiere de lo publicado y auditado originalmente, sin revelación, y el documento es inconsistente consigo mismo (dos resultados distintos para 2024).
- Contexto: fusión con otro fondo de la misma AGF vigente desde el 08-02-2024 (nota de información general). Explica el movimiento de series de 2024, pero no un cambio en el comparativo de un año ya cerrado.
- Proceso: PDF 2025 creado y firmado digitalmente el 26-03-2026, misma fecha de autorización de emisión; sin modificación posterior. Auditor: EY en 2024 y 2025.
- Atribución: por continuidad, el documento que se desvía es el PDF 2025. La inconsistencia no fue detectada ni corregida antes de la publicación.
- Método: detectado como candidato por el cruce XML-PDF; atribuido con la capa de continuidad entre períodos y la cuadratura ERI-ECP dentro del mismo documento.

**H4. Error de transposición en el comparativo, "cuadrado" en el XML con un ajuste compensatorio (fondo F15, AGF B, EEFF 2016).**
- Condición: en el reporte 2016, el EFE comparativo 2015 presenta rescates de cuotas por 5.365.609. El reporte 2015 original (XML y PDF, coincidentes) los presenta por 5.635.609: mismos dígitos con "63" y "36" transpuestos. Diferencia: 270.000 (divisible por 9, firma de una transposición).
- PDF 2016: el subtotal del flujo de financiamiento se mantuvo en (4.121.314), el valor original, por lo que la columna no cuadra con sus partidas (1.514.295 − 5.365.609 = (3.851.314)).
- XML 2016: el subtotal de financiamiento se recalculó a (3.851.314) y la venta/cobro de activos financieros aparece reducida en 270.000 (17.177.657 → 16.907.657), con lo que el flujo de operación baja a 3.699.220 y el aumento neto se mantiene en (152.094). El archivo cuadra internamente con dos cifras distintas a las originales y pasó la validación de la CMF.
- Criterio: las cifras comparativas deben corresponder a las publicadas para ese período, salvo reexpresión revelada.
- Desviación: el comparativo difiere del original en dos documentos y de dos formas distintas: con un descuadre visible en el PDF y con un ajuste compensatorio en el XML.
- Mecanismo del ajuste: no determinable con estos datos (puede ser manual o automático del generador del XML).
- Relevancia para el método: demuestra la premisa P2. La validación lógico-matemática verifica que el archivo cuadre, no que sus cifras sean correctas; un error puede quedar "cuadrado" por una partida compensatoria.
- Método: detectado como candidato por el cruce XML-PDF (pares en venta/cobro y flujos), confirmado por cuadratura del PDF y atribuido por continuidad con el reporte 2015.

### H5. Los errores graves se concentran en la columna comparativa

En la muestra, 8 de 11 casos de gravedad 3 están en el comparativo, y 7 de 11 son del PDF auditado. Dos mecanismos:
1. **Errores al rearmar el comparativo:** la columna t-1 se re-digita en vez de copiarse del PDF auditado anterior (transposición, dígitos, cambio de formato). El original t-1 está correcto.
2. **Comparativo modificado sin revelación:** el comparativo difiere del PDF auditado del año anterior y no hay nota de reclasificación (NIC 1.41); en un caso el documento además declara no haber reclasificado.

Implicancia: la capa de continuidad (comparativo t vs. original t-1) es la de mayor rendimiento esperado.

---

### H6. Alcance de la validación del XML, y su cambio en el tiempo

Chequeo: 16 identidades por XML, por columna y por año de ejercicio (07, chequeo C).
1. ERI, EFE, ECP (sumas internas) y cruces ESF↔ECP, ERI↔ECP: 0 fallas en ambas columnas, todos los años.
2. ESF comparativo (suma de activos, suma de pasivos, activo − pasivo): 0 fallas en 2011–2016 (~1.360 XML); 37 fallas en 2017–2024 (~2.700 XML). Columna actual: 0 siempre.
3. Efectivo ESF = saldo final EFE: falla en ambas columnas en 2011–2015 (12–20/año); 0 en la actual desde 2016; en el comparativo 0 en 2016–2017 y casos aislados desde 2018.
Lectura: (3) sugiere una regla incorporada desde los EEFF 2016. (2) y el retorno de fallas en (3) desde los EEFF 2017–2018 sugieren que el comparativo del ESF dejó de validarse en esa fecha, coincidente con la transición SVS → CMF (hipótesis, no verificada).
Preguntas para la CMF: ¿qué reglas se aplican al Periodo Anterior? ¿Cambiaron las reglas o el sistema de recepción entre 2016 y 2018?
Advertencia: una identidad que se cumple no prueba que las cifras estén bien. Puede cumplirse a la fuerza: en el XML 2019 del fondo F16, el EFE comparativo trae saldo inicial 0 y saldo final 65.785 (= aumento neto), cuando el original era 6.283 → 72.068. La identidad inicial + aumento = final cuadra, el ESF del mismo XML dice 72.068 y el cruce efectivo ESF = EFE no se valida. Por eso las identidades del chequeo C miden qué valida la CMF, no la calidad de las cifras; esa la miden el cruce espejo (03/04) y la continuidad (07).
**Entre columnas del mismo XML (07, chequeo C2):** apertura del período actual = cierre del anterior. Ninguna se valida en 2011–2025: EFE inicial = final anterior (40 fallas, 0,9%), ECP inicio = cierre anterior (23), ECP inicio = activo neto ESF anterior (25), ECP por serie (101, 2,4%). Sin corte temporal. Caso F12-2013: efectivo final 2012 en el comparativo 2.434.815 vs 2.414.815 en el XML 2012 original y en el PDF; cada columna cuadra por separado.
**Parciales, muestra de cifras ausentes (5):** 1 error real (F17-2017, flujo de operación del PDF no suma), 1 redondeo, 1 lectura, 2 agregaciones en el XML (F18-2018 línea sin código; F07-2023 diferencia de cambio con código en 0 sumada a valor razonable, repetida en el año siguiente). Junto con los 2 de un dígito (F12, F13): los parciales esconden errores por un mecanismo común: el valor del PDF coincide con otra cifra del XML y no forma huérfano. Se justifica una pasada estructural por subtotales (03b).
Corroboración desde el PDF (03c): en 22 fondo-año la identidad efectivo ESF = saldo final EFE falla solo en el comparativo del XML, mientras el PDF del mismo envío cuadra. El error vive solo en el XML: el documento que lee una persona está bien y el que procesan los sistemas no. Hay patrones de escala (÷1.000), cifras ajenas y dígitos. Se suman 10 casos de activo − pasivo en el comparativo, con diferencias de hasta 563 millones.
El aparente corte de 2016 era un artefacto en dos capas: 76 XML de 2011–2015 traen el código del saldo final con un espacio final (corregido en el 02 con str.strip()), y usan EFE por método indirecto, cuyo aumento neto (AumentoDisminucionNetoDeEfectivoYEfectivoEquivalente) el asignador de estados deja en ECP o ESF (68 y 4 XML). El 07 acepta ese código como alternativa. Con eso, ninguna identidad del XML falla en la columna actual (salvo 1 caso del ECP); todas las fallas están en el comparativo. Las anclas del EFE en comun/secciones.py incluyen ahora los códigos del método indirecto, y el 07 acepta sus totales (FlujoNetoUtilizado..., AumentoDisminucionNeto...) como alternativa: las identidades del EFE se evalúan en los 4.512 XML sin fallas.

### H7. Subtotales con signo invertido en el PDF auditado

Regla (04, tipo signo_invertido): cifra encontrada en el PDF con signo opuesto, fuera de las líneas con convención de presentación (rescates, gastos, compras...).
- 60 fondo-año. Revisión manual 5/5 confirmados.
- 31 son "subtotal único invertido" en fondos que por lo demás cuadran al 100%: si las líneas coinciden en signo con el XML y el XML suma, el subtotal impreso con el signo contrario hace que el PDF no sume. Gravedad 3 demostrable sin revisión. 13 AGF, ejercicios 2012–2025; varios se repiten en años consecutivos (contar también hechos distintos).
- 9 con varias cifras: pasivos entre paréntesis (presentación, gravedad 1) y un caso con 30 cifras invertidas (pendiente: ¿PDF o XML?).
- 20 líneas sueltas: pendientes de muestra.
Lectura: el XML venía correcto y pasó la validación; el PDF firmado no se contrasta con el XML (P2). Ni la CMF ni la auditoría detectaron estos subtotales.
Caso F16 (AGF Y), resultado 2018 = ganancia de 3.888.604: el PDF 2018 la presenta como pérdida en el ERI y como ganancia en el ECP (se contradice). En el PDF 2019 el comparativo pasa ambas a pérdida, y el ECP deja de sumar en las 13 series. El error del año anterior se "corrige" en el comparativo hacia el lado equivocado. El XML trae la ganancia en ambos años.

### H8. PDF no disponibles en la CMF

Enlace de notas (FMNO) roto en 15 fondo-año: el PDF devuelve "ACCION NO PERMITIDA 16" por la ruta de notas. 13 se recuperaron desde la sección de estados financieros anuales del mismo sitio. 2 no están disponibles por ninguna vía: F19 (2020, la sección anual parte en 2021) y F20 (2021, el enlace alternativo tampoco funciona). Se excluyen como pdf_no_disponible.

### H9. XML con las cifras del año anterior, publicado como XML del año

- Condición: en F21, F22 y F23 (AGF Y, reporte 2019), la columna actual del XML 2019 trae
  exactamente las cifras del XML 2018: 100% de las cuentas distintas de cero, con y sin serie
  (83, 81 y 65 cuentas). El PDF 2019 del mismo envío presenta cifras propias de 2019, con 2018
  como comparativo.
- Mecanismo: el XML declara el período 2019 en <Contextos> (01-01-2019 a 31-12-2019) y el
  comparativo 2018, pero las cifras de ambas columnas son las del XML 2018: se actualizó la fecha,
  no los datos. En F23 (fondo iniciado en 2018) el comparativo 2018 declarado es 0, mientras la
  columna "2019" trae las cifras reales de 2018. Cada columna cuadra por separado: pasa una
  validación lógica y solo se detecta contra el XML del año anterior (ver H6, C2).
- Universo: de 4.080 fondo-año con año anterior, 4.026 repiten < 10% de sus cuentas, 14 entre 10%
  y 25%, y solo 4 sobre 75%: estos 3 y un caso parcial (F24-2022, AGF F, 76%).
- Concentración: misma AGF, mismo año, envíos del 6-7 de abril de 2020 → proceso de carga, no caso aislado.
- Por qué no se detectó antes: el cruce espejo (03) busca cada cifra del XML en el PDF sin mirar
  la columna; las cifras "actuales" del XML están en el PDF como comparativo, así que el fondo
  quedaba como espejo. Lo destapó el 03b al ubicar subtotales por glosa aunque su valor no
  coincidiera con el XML.
- F24-2022 (AGF F) confirmado: el PDF 2022 presenta cifras propias que cuadran; el XML repite el
  de 2021 en el 80% de las cuentas, con algunas cifras retocadas (p. ej. operación anterior 1.308.972
  vs 1.308.872 en el XML 2021). 

## H10

F31 2011: anomalía de asignación del resultado por serie (aislada). Serie A +288.073.091 y APV-A −287.042.826 antes de distribución, sobre un activo neto total de 56,3 millones; se compensan (neto 1.030.265; resultado del fondo 2.226.661). Coinciden PDF, XML y comparativo del PDF 2012. Barrido del XML por serie de todo el corpus (pares de series con resultados opuestos que se compensan y superan el activo neto de cada una): único caso. Hipótesis: traspaso de A a APV-A registrado como aporte en APV-A con contrapartida en resultado. Fuera del alcance de consistencia; no publicable sin nota que lo explique. Mismo PDF: fusión de series B+D→F revelada en nota al pie, presentada en el saldo inicial.

## 6. Lecciones de método

- **Un patrón de hallazgo puede ser un artefacto del script.** Con el script anterior a D18, AGF AA habría parecido la AGF con peor fidelidad del mercado. Ningún nombre de AGF se publica sin verificación a mano.
- **Cada regla nació de mirar el texto crudo de un caso concreto**, no de suponer. Cuando una métrica se ve rara: un ejemplo, el texto original, y recién ahí la regla.
- **Los casos seguros se resuelven en automático y quedan marcados; lo que no calza queda visible** para revisión, nunca descartado en silencio.

## 03b – Lectura espacial del EFE y clasificación (2026-10-15)

- Cambio de método: el lector por texto (heurísticas por plantilla, XML como árbitro de lectura)
  se reemplazó por lectura por coordenadas (03a_coordenadas.py + lector_espacial.py). La lectura
  del PDF ya no usa el XML: auditar con el documento auditado como árbitro sesga hacia "arreglar"
  lecturas en la dirección del error.
- Parámetros medidos en PDFs reales: trozos de un monto pegados (<1 pt; medido 0,0–0,1), signo "(" o
  "-" a <6 pt, franjas de columnas por borde derecho (separación 70–90 pt, tolerancia 20), monto→glosa
  ≤12 pt (medido ≤6), notas = enteros de 1–2 dígitos a la izquierda de la franja actual.
- Resuelve sin reglas específicas: columna de nota, fondos en su primer año, montos partidos, negrita
  sobreimpresa (dedupe_chars), texto con letras separadas (AGF I), signos desplazados.
- Resultado vs lector de texto: ubicación 96,1% → 98,7%; no suman 163 → 116; arregla 79, rompe 4.
- Clasificación de los que no suman: probable_error / _tipeo / _linea_no_sumada, probable_lectura,
  revisar_linea_faltante, observacion_inmaterial.
- Materialidad: |dif| ≤ 100 en pesos ($$), ≤ 1 en otra moneda (PROM) → observación, sin revisión.
- Validación: 9/9 probable_error* revisados confirmados como error del PDF (IC95% ~70–100%).
  En los 6 errores reales, el subtotal es correcto y el error está en una línea (tipeo o línea
  que no corresponde): el total viene de la contabilidad y las líneas se digitan a mano.
- Observaciones de formato en el PDF: montos mal agrupados "(3.021424)", doble paréntesis
  "((31.340.008.234)", rótulo de subtotal incorrecto (una plantilla de AGF, 66 casos).
- Pendiente: OCR para EFE como imagen (~192 fondo-año; Tesseract entrega cajas → mismo lector, con
  marca de origen OCR); extensión a ESF y ERI (configuración por estado); ECP requiere N columnas.
- GAP_UNION 1,0 → 2,0 pt (2026-10-21). Una plantilla escribe cada dígito como palabra
  separada, con huecos de hasta 1,4 pt entre dígitos ("160" + ".680"). Con 1,0 se cortaban
  montos y 3 subtotal-columna (F25-2024 x2, F26-2025) caían como probable_error cuando eran
  lectura. Con 2,0: no suman 125 → 122, probable_error* 39 → 36, casos conocidos sin cambios.
  Margen: columnas a 20+ pt, nota a ~30 pt; un espacio real dentro de un monto mide 2,5-3 pt.
- 03b: respaldo de ubicación por glosa única (solo_glosa) cuando el subtotal impreso difiere
  del XML; antes un subtotal mal impreso quedaba "no ubicado" (F27-2025). Ubicación 98,7% → 99,0/98,9%.
  - Extensión a ESF y ERI (2026-10-22): total activo/pasivo/ingresos/gastos. Muestra manual de 37
  probable_error*: 21 error real del PDF, 16 lectura en 4 causas (rótulo de total en 2 líneas con un
  "0" oculto, punto suelto que parte el monto, encabezado MUS$ con años, dígito suelto entre
  columnas). Corregidas las 4: precisión 21/23 (91%); el EFE no empeoró (operación 43→42).
- Hallazgo: en ESF/ERI el error está en el TOTAL impreso (17 de 21: dígito/transposición, valor de
  otra línea, total en blanco), al revés que en el EFE (total correcto, línea mal). 2 errores se
  arrastran al comparativo del año siguiente (como H5).
- Regla de páginas espaciadas: si >50% de las palabras son de 1 carácter, un no-suma es lectura.
- Correcciones al lector por la muestra ESF/ERI: punto suelto como trozo de monto; dígito
  desalineado se descarta solo si compite con un monto alineado; rótulo de total en 2 líneas
  (incluso con un "0" oculto en la primera); monto del total hasta 20 pt sobre su rótulo; MUS$.
  Resultado: 16/16 lecturas resueltas, 22/22 errores conservados (en muestra).
- Mecanismo recurrente: total impreso con el valor de otra línea del mismo estado (F28, F15-2011,
  F29). Candidato a regla automática.
- OCR (2026-10-23/26): Tesseract spa+eng, 300 dpi, psm 6, sin binarizar. Cache aparte (.ocr.json.gz).
  Calibración con EFE sintéticos: 0 sumas falsas; un no-suma en página OCR es lectura, nunca error.
  En PDF reales: 76% de cuadre; causa principal: el OCR lee el separador de miles como coma
  ("17,553,514"), y el lector no lo reconocía como monto. Normalizado al cargar (solo grupos de 3
  dígitos, para no tocar decimales): 90%. Pasadas múltiples (400 dpi, psm 4), elegidas por confianza
  y no por suma: 67% -> 69% en 25 fondos reales; no se adoptan.
- Muestra de no detección (65 casos): EFE probable_error 14/15; errores escondidos en lectura/línea
  faltante 5/35 (14%); en OCR 0/15. Los 5 escondidos comparten firma: total impreso = XML y suma de
  líneas a <2% del total (las lecturas: >90%). Regla probable_error_linea_distinta (< 5%):
  16 casos, incluye los 5 y un caso conocido (F13-2022); fuera de muestra 10/11 confirmados.
- Decimales de presentación ("86.451,00"): 2 casos de lectura (F12-2021, F30-2013) -> el lector
  acepta y descarta ",dd".

---
## Extensiones previstas

- **Fondos mutuos no vigentes** (fase 1b): misma fuente y mismo código; corrige el sesgo de supervivencia. Requiere verificar el POST con `vig=NV`.
- **Trimestres no auditados** (fase 2): contraste auditado vs. no auditado. El caché ya distingue por mes.
- **Fondos de inversión** (fase 3): reutiliza la infraestructura de descarga, pero con parser y reglas de cruce propias (otra taxonomía).

## Pendientes

- Revisión acotada de AGF I y AGF K ("páginas no leídas"), o etiquetarlos como no verificables automáticamente.
- Buscar pares en **todo** el universo (H1 estaba en 94%, no bajo 90%).
- Capa de fechas: dictamen (texto del PDF), modificación del PDF (metadatos), envío (nombre del archivo), plazos por año.
- Confirmar el significado del código de moneda `PROM`.
- 04: reglas automáticas: permutación de series en ECP; suma de huérfanos misma página (linea_sin_codigo); redondeo ±1/±2; excluir fila de saldo acumulado del ECP; comparativo vs XML t-1.
- 04: materialidad n/a o sobre diferencia neta cuando la redistribución deja totales iguales (hoy marca 142–492%).
- Continuidad: emparejar series por monto (cierre t-1 = inicio t) cuando cambia el código (ej. EA-AM → Z).
- Agrupar por rut_agf (nombre_agf trae nombre de fondo en algunos XML).
- Hipótesis a verificar: el XML no acepta gastos con saldo positivo (caso de otros gastos reclasificados a ingresos).
- Respuesta de la CMF sobre el alcance de sus validaciones (solicitud enviada; incorporar al README cuando llegue).## 03d – Cobertura del ECP y cruce con el resultado del ERI (2026-10-29)

Sesión de cobertura del 03d: de 86,5% a 92,4% de fondo-año con el ECP del año leído (97,6% sobre los PDF legibles; 236 fondo-año son escaneados sin OCR de la página del ECP). Los errores del PDF en `evolucion` no subieron (40 → 39): cada regla nueva se validó contra la lista de errores, no solo contra la cobertura.

### Decisiones de lectura

**D-ECP1. Resultado del ERI = resultado del ECP (chequeo `resultado_eri`).**
- Caso: identidad pendiente entre estados; el 03c ya ubicaba líneas del ERI.
- Decisión: el 03c ubica "aumento de activo neto antes de distribución" en el ERI (`lineas_03c.csv`) y el 03d lo compara con la misma fila de la columna Total del ECP. La glosa se busca uniendo líneas previas y siguientes (el monto suele ir en la primera o en la del medio y "antes de distribución" abajo); la página siguiente al ERI se lee solo si en la del ERI no hay candidata, y se corta en el título del ECP (el ECP trae una fila con la misma glosa y el mismo valor: tomarla haría cuadrar la identidad sin probar nada).
- Efecto: ubicación 81,0% → 96,7%; cuadra 98,2% en el PDF y 100% en el XML.
- Límite: primera revisión 12/34 errores reales; los 22 restantes eran lectura y se corrigieron las causas con 3+ casos (D-ECP2 a D-ECP4). Quedan 18 `probable_error_pdf`.

**D-ECP2. Columna anterior con montos menores a 100 (`lector_espacial._franjas`).**
- Caso: un fondo en dólares: toda la columna anterior del ERI tiene montos < 100 ("(56)", "5"); `_es_monto_de_franja` exige separador de miles o 3+ dígitos, la columna no formaba franja y se perdía entera (anterior = 0 en todas las líneas).
- Decisión: si solo hay una franja, se busca a su derecha el grupo más poblado (3+) de enteros cortos alineados. El "31" de "31 de diciembre" del encabezado queda en otro grupo.
- Efecto: `resultado_eri` 25 → 17 `probable_error_pdf`; en el 03b, `distinto_xml` de total_gastos y total_ingresos anterior 56 → 32 y 56 → 35.
- Límite: hizo visible un caso con "73.0" en una columna de enteros, leído 730 (ver D-ECP10).

**D-ECP3. Guion suelto en la primera línea de una glosa partida (`lector_multicolumna`).**
- Caso: un fondo: "Aumento (disminución)…" con un "-" en la columna Total y los montos en la línea siguiente; la regla "un renglón con montos no absorbe otra línea con montos" dejaba el guion (0) como valor.
- Decisión: un renglón con solo guiones absorbe la continuación con montos, que los reemplazan.

**D-ECP4. Tablas apiladas del mismo período.**
- Caso: muchas series: la página trae dos tablas, la primera sin columna Total; el "Total" de la página hacía tomar la última serie de la primera tabla como Total.
- Decisión: "Total" se busca solo en el encabezado de cada tabla; tabla sin Total seguida de otra del mismo período en la misma página → se unen las columnas.
- Efecto: 121 bloques unidos; `resultado_eri` lectura 214 → 145, `cierre_esf` lectura 194 → 127.

**D-ECP5. Dos períodos lado a lado en una tabla.**
- Caso: una plantilla (series y Total de 2016 | series y Total de 2015): el bloque tomaba el Total de 2015 y se fechaba como anterior; el año actual quedaba sin bloque.
- Decisión: dos columnas Total (por rótulo, o por suma si el rótulo no está en las coordenadas) y un año distinto sobre cada mitad → dos bloques. Años sueltos o como fecha ("31/12/2015"); se usa solo la línea de años más cercana a la tabla (el título "2014 y 2013" también queda encima).
- Efecto: 240 bloques partidos. Casos conocidos: F32 2016, F33 2015, F34 2014.

**D-ECP6. Variantes de título y de fila.**
- "cambios en activo neto" sin artículo y "cambios en el patrimonio" (52 fondo-año sin título reconocido).
- Filas "patrimonio neto atribuible" (plantillas con título "activo neto" y filas "patrimonio").
- Hasta 4 letras arrastradas de filas vecinas antes de "activo neto" en texto espaciado ("AARA c tiv o n e to…", un fondo); "Total activo neto" (5 letras) sigue excluido.
- Un año solo en su línea continúa la glosa ("… al 31 de diciembre de" / "2020").
- Montos sobre la glosa (alineación superior de celda): una fila reconocida sin montos toma los del renglón sin nombre inmediatamente anterior (≤ 15 pt).

**D-ECP7. Apertura del bloque.**
- Caso: el saldo inicial también se titula "al 31 de diciembre de <año anterior>" (correcto); el 03d lo leía como cierre y no abría el bloque.
- Decisión: cualquier fila de activo neto abre si no hay bloque abierto, salvo que venga justo después de movimientos (es el cierre de un bloque cuyo inicio no se reconoció). Una apertura sin movimientos se reemplaza solo si estaba titulada como cierre.
- Efecto colateral detectado y corregido: la primera versión mezclaba períodos (un fondo: abría con el cierre de 2023 y sumaba movimientos de 2022). Se vio porque apareció un patrón nuevo concentrado (`distinto=inicio`, 6 casos) y `evolucion` subió de 40 a 53 errores. Con la regla del cierre huérfano volvió a 39.

**D-ECP8. Montos desfasados una fila.**
- Caso: dos fondos: glosas de varias líneas con montos alineados arriba; cada fila lee los montos de la siguiente (aportes negativos, rescates vacíos).
- Decisión: aportes todos negativos, o rescates sin aportes → los errores del bloque pasan a lectura ("montos desfasados una fila"). Rescates positivos no cuentan (hay plantillas que los imprimen sin paréntesis).

**D-ECP9. Fecha por el XML cuando el texto la contradice.**
- Caso: un ECP 2015 con glosa "al 31 de diciembre de 2013"; el 03d priorizaba el año de la glosa y descartaba el bloque.
- Decisión: si el cierre del Total coincide con el XML de una sola columna y el año del texto dice otra cosa, manda el XML; el año del texto queda en `ecp_bloques.anio_texto`.
- Efecto: `solo_anterior` 93 → 55 en la cobertura; da origen al hallazgo de glosa desactualizada.

**D-ECP10. Decimales concatenados, a propósito.**
- Caso: "73.0" en una columna de enteros se lee 730 (03b: transposición falsa).
- Decisión: no se cambia `_valor_espacial`. Distinguir "73,0" de un monto con un grupo de miles faltante exige contrastar con la suma o el XML, que es justo lo que hace la validación. Un caso aislado; mejor un falso positivo descartable en revisión que ocultar un tipeo.

**D-ECP11. Decisión de cobertura por muestra.**
- Caso: tras los arreglos por plantilla quedaban ~230 fondo-año legibles sin bloque, repartidos en varios motivos.
- Decisión: muestra del 10% por motivo (mínimo 3), priorizando una AGF distinta por caso, con etiqueta de patrón; arreglar solo patrones con 3+ casos de 2+ AGF. 38 casos: 31 en 5 patrones.
- Efecto: 90,2% → 92,4%. Lo que queda (108 legibles) son grupos de 2 a 34 casos; se cierra la cobertura.

### Hallazgos

**H-ECP1. Errores en el tramo antes → distribución → después del ECP (5 casos, PDF).** En los cinco el "después de distribución" y el cierre son correctos; el error está en "antes" o en la distribución, por eso el ECP cuadra hasta el cierre y solo lo ve el cruce con el ERI.
- Signo invertido: antes = después − distribución (dif = 2 × distribución) (un fondo).
- Fila desplazada: el resultado impreso en la fila de distribución; antes = "-", en efectivo / en cuotas = "-" (dos fondos, uno de ellos lo repite en el comparativo del año siguiente).
- Reparto compensado: antes y distribución rebajados en el mismo monto; corregido en el comparativo del año siguiente (un fondo).
- Pendiente: regla automática (ubicar "después de distribución" en el ERI; marcar cuando el "después" coincide y el "antes" no).

**H-ECP2. Resultado del ERI inconsistente con el ECP, corregido en el comparativo del año siguiente sin aviso visible (5 casos, PDF).** cinco fondo-año. Más dos errores puntuales del ERI: tipeo en la línea (un caso) y línea omitida (un caso). Pendiente: chequeo de comparativos PDF vs PDF (año t−1 actual vs año t anterior) y búsqueda de nota (`notas_continuidad.py`).

**H-ECP3. Glosa con el año desactualizado (46 fondo-año).** El texto de la glosa dice un año anterior al del bloque (plantilla copiada sin actualizar), mientras el cierre coincide con el XML del año correcto. Muestra: 7/7 confirmados en la columna actual (desfase 1, 2 o 3) y en el comparativo con desfase 2; el comparativo con desfase 0 resultó lectura nuestra (glosas sin año, 3/3) y se excluye del conteo. 2 casos sin determinar. Es un error de forma, no de cifras.

**H-ECP4. Error de cifra en el Total de una serie única.** Un fondo de serie única: el aporte del Total difiere del de la serie; transacciones y cierre calzan con la serie. Pendiente confirmar con el XML.



### Casos conocidos agregados (03d)

F32 2016, F33 2015, F34 2014 (lado a lado), F35 2023 (texto espaciado), F36 2025 (guion suelto), F37 2018 (desfase de filas), F38 2022 (columna anterior con montos chicos). La salida del 03d muestra para cada caso sus bloques (columnas, lado a lado, tablas unidas, fechado).

## 03d tramo, 03e comparativos PDF vs PDF y 04b casos (2026-10-30 a 2026-11-02)

### 03d – Tramo antes → distribución → después (regla automática)

**D-ECP12. Forma del tramo cuando el ECP no cuadra con el ERI.**
- Caso: H-ECP1 (5 casos a mano). El 03c ahora ubica también "aumento de activo neto después de distribución" en el ERI (`resultado_eri_despues`, 95,1% ubicado).
- Decisión: si el "después" del ECP coincide con el del ERI y el "antes" no, se clasifica la forma del tramo, en este orden: `desplazada` (antes ≈ 0 y la distribución del ECP ≈ resultado), `signo` (antes = después − distribución), `compensado` (antes y distribución rebajados en el mismo monto), `antes_vacio`, `tipeo`, `digito_extra`, `otra`. Diferencia bajo materialidad → `observacion_inmaterial`. `antes_vacio` y `digito_extra` → `probable_lectura`; el resto → `probable_error_pdf`.
- Revisión: 7/7 confirmados en las formas que quedan como error. `digito_extra` fue lectura nuestra (dígito pegado, un caso); `antes_vacio` 2 lectura + 1 PDF.
- Límite: falso negativo conocido un caso con el resultado en la fila de distribución; por precisión primero, un cero sigue siendo lectura.

### 03e – Comparativos PDF contra PDF

**D-03e1. Qué compara.** Lo que el PDF de *t* informa en su columna actual contra lo que el PDF de *t+1* informa para ese año en su columna anterior, en 12 líneas: los 6 subtotales del 03b y 6 líneas del 03c (activo neto, utilidad de la operación, efectivo, saldo final, resultado antes y después de distribución). No lee PDF: usa lo que ya ubicaron el 03b y el 03c. El XML de ambos años dice qué documento cambió.
- Clases: `cuadra`, `pdf_corregido_despues` (el PDF de *t* difiere de su XML y el comparativo de *t+1* lo corrige), `pdf_error_comparativo` (el error aparece al copiar el comparativo), `reexpresion` (cada PDF calza con su XML, pero el XML de *t+1* cambió la cifra), `otro`, `sin_xml`, `lectura`.
- Efecto: 45.910 pares en 3.984 fondo-año; 91,3% cuadra, 8,0% lectura.

**D-03e2. Huellas de lectura.** Primera corrida: las clases de error mezclaban columnas no leídas (monto en 0), un dígito de más o de menos, y el ESF 2011 (columna del balance de apertura). Regla: PDF en 0 con XML distinto de 0, o el mismo número con un dígito insertado o quitado → `lectura`; ESF 2011 en `pdf_corregido_despues` → `lectura`.
- Efecto: `pdf_corregido_despues` 151 → 88 (64 fondo-año), `pdf_error_comparativo` 68 → 37 (25 fondo-año).
- Límite: falso negativo conocido un caso (resultado "antes" en 0 en el PDF, error real); misma ambigüedad que `antes_vacio`.

**D-03e3. Marca dudosa: se mantiene, también para "solo glosa".** Una lectura del 03c ubicada solo por glosa, o de OCR, manda el par a `lectura`. En el control (lectura con los dos PDF distintos), 2 de 6 eran errores reales. Muestra de 10 señales marcadas solo por glosa (sin OCR): 8 lectura (4 montos en 0 no leídos, 2 ESF 2011 con 3 columnas, 2 columna o cifra equivocada), 1 error real que ya ve el 03c (efectivo del ESF ≠ saldo final del EFE), 1 "antes" vacío. Se mantiene la regla.

**D-03e4. Patrón de cuatro versiones.** Cada monto tiene cuatro versiones: PDF *t*, XML *t*, comparativo del PDF *t+1* y comparativo del XML *t+1*. El 03e deja `patron` (`solo_pdf_t`, `solo_pdf_t1`, `solo_xml_t`, `solo_xml_t1`, `reexpresion`, `criterio`, `otro`) y `dif_patron`, independiente de la lectura (la duda va en `motivo_t` / `motivo_t1`). A diferencia de `clase`, ve los errores del XML cuando los dos PDF coinciden.

### 04b – De señales a casos

**D-04b1. Un error, varias señales.** Un tipeo en el resultado del ERI aparece en utilidad, resultado antes y después de distribución e ingresos: contado por línea son cuatro hallazgos. El 04b agrupa en un caso las señales del mismo fondo-año y patrón con la misma diferencia (±2).
- Efecto: 1.154 señales → 355 casos en 257 fondo-año (485 señales de lectura y 168 inmateriales no forman caso).

**D-04b2. Familia y nivel.** `tipo` es la familia según el patrón: `pdf`, `error_xml`, `reexpresion`, `criterio`, `otro`. `subtipo` es el nivel, de lo agregado a lo fino: `error_total` (la línea ancla del estado está en el caso: activo neto, resultado del ERI, saldo final de efectivo), `error_suma` (el subtotal no suma sus líneas, `pdf_suma` del 03b), `reclasificacion` (2+ líneas del mismo estado se mueven el mismo monto y el ancla calza; en el ESF, activo y pasivo), `reclasificacion_dc` (EFE: una línea cambia, el saldo final calza y el subtotal suma: el monto fue a o desde el efecto de diferencias de cambio, que no está entre las 12 líneas), `error_linea`, `sin_ancla`, `omision` (el documento distinto trae todas las líneas del caso en 0: un comparativo omitido es un caso, aunque cada línea tenga otra diferencia; 7 casos, de hasta 12 líneas).
- Revisión (muestra del 03e, 39 casos): subtipos de error 11/12 error del PDF; subtipos de reclasificación 18/18 "otro" (reclasificación entre líneas, con o sin nota).

**D-04b3. Lado XML: revisión por lotes.** Patrón `solo_xml_t` / `solo_xml_t1`: los dos PDF coinciden y el XML es el distinto. El 07 los había marcado todos (ninguno `identico`) sin poder decir qué documento estaba mal; con el PDF como testigo, es el XML. Concentración: 115 casos en 15 administradoras, 4 concentran 86. Revisión de 3 representantes por lote (uno por subtipo): 10/10 error del XML, incluidos los subtipos de reclasificación y sin ancla. Los lotes heredan el veredicto. 
- Convención de revisión: si cada documento cuadra y los totales calzan, una distribución distinta entre líneas es "otro"; si hay valores omitidos o montos que no corresponden, es error aunque el total compense.

**D-04b4. Criterio: taxonomía distinta, no error de cifra.** Patrón `criterio`: PDF y XML distintos, igual en los dos años. 55 casos en 16 administradoras; una administradora concentra 13 casos en 11 fondos, casi todos `reclasificacion_dc`. Revisión 2/2: el XML trata distinto la diferencia de cambio y redistribuye partidas (otros ingresos, otros gastos) respecto del PDF. Se cuenta aparte de los errores.

### Hallazgos

**H-03e1. Errores del PDF corregidos en el comparativo del año siguiente, sin aviso visible.** El comparativo del PDF de *t+1* coincide con el XML de ambos años y el PDF de *t* no. Tipeos (un dígito, transposición), subtotales que no suman, resultado del ERI inconsistente con el ECP (H-ECP2). Seis ejemplos verificados.

**H-03e2. Errores introducidos al copiar el comparativo.** El PDF de *t* está bien y su comparativo en el PDF de *t+1* no. Tipeos y glosas cruzadas. Un fondo arrastra en sus comparativos, en PDF y XML, cifras de otra versión o de otro año.

**H-03e3. Reclasificaciones en el PDF que el XML no acompaña.** Montos que pasan entre operación y financiamiento, o hacia la diferencia de cambio, en el PDF de un año y no en el XML (o al revés), con el saldo final intacto. No son errores de cifra: se cuentan como inconsistencias de presentación.

**H-03e4. Reexpresiones (75 casos).** Los dos documentos de *t+1* cambian la cifra de *t*; el 07 lo confirma en 75/75. La mayoría son reclasificaciones dentro del EFE. Dos con causa conocida: un fondo cambia la moneda de presentación (todas las líneas × ~856), y en 2012 tres fondos redefinen efectivo equivalente con aplicación retroactiva, con nota que dice afectar solo al EFE, aunque también cambia el efectivo del ESF (el activo neto no).

**H-04b1. El XML no es espejo de un PDF que no cambió (115 casos).** Formas: comparativo del XML omitido (en 0), miles truncados (920 por 920.492), dígito mal tipeado, una distribución de beneficios que no está en ningún PDF, cifra de otro año. 48 son el XML original corregido al año siguiente y 67 el comparativo del XML de *t+1*. Cuatro administradoras concentran 86 casos.

### Casos conocidos agregados

- 03d: F39 2023 (signo), F40 2020 (desplazada), F41 2023 (compensado), F42 2018 (otra, PDF), F43 2015 (dígito extra, lectura).
- 03e: F44 2021, F45 2016, F46 2017 (no cubierto: la corrección fue en el ECP), F47 2024, F48 2021 (falso negativo).
- 04b: F44 2021, F24 2019, F49 2013, F50 2022, F51 2022.

### Pendientes

- Una administradora figura con un nombre genérico en años recientes de `encabezados.csv`: revisar el campo en el 02.
- 
- 
- Búsqueda de notas para reexpresiones y criterio (extender `notas_continuidad.py`): encontrar la nota y contrastar el alcance que declara con las líneas que cambiaron.
- Gráficos por año: casos apilados por tipo y por estado (tasa por 100 fondo-año, no solo conteo).

## Cobertura de lectura: resultado del ERI, ceros y dígitos apilados (2026-11-03)

Sesión de cobertura guiada por el esquema de casos del 04b: la tabla de cobertura del ancla mostró dónde faltaba el par t / t+1 y cada cambio se midió contra la lista de errores con `comparar_corridas.py` (foto antes, diff después: líneas ubicadas, `probable_error*` nuevos o perdidos en 03c y 03d, casos del 04b). Resultado: resultado del ERI ubicado 4.255 → 4.346 fondo-año; ERI sin par en el 03e 244 → 141; ancla limpia ERI 86,5% → 88,5%, ESF 89,2% → 89,3%, EFE 88,7% → 88,8%; lectura del 03c 78 → 60; casos del 04b 355 → 351 (salen 4 artefactos de lectura, no entra ninguno). Cero errores nuevos en todos los pasos.

### Decisiones de lectura

**D-ECP13. Resultado del ERI: cuatro reglas en el 03c (`03c_identidades.py`).** Diagnóstico por motivo (`diag_cobertura_lineas.py`): 146 sin glosa, 63 sin página, 35 sin glosa con OCR.
- **Patrimonio neto.** La regex del resultado antes y después de distribución acepta "activo neto" o "patrimonio neto" (una plantilla).
- **Posición, solo con el XML.** Si no hay candidata por glosa, el "antes" es la única línea de aumento de activo (o patrimonio) neto justo antes de "Distribución de beneficios" (página del ERI y la siguiente, sin pasar del título del ECP). Primera versión: sin el valor del XML quedaba como `solo_glosa`; subió en 16 la lectura del 03d (líneas equivocadas) y no detectaba nada. Se acepta solo si calza con el XML (`posicion_y_valor`, 36 casos).
- **Guion suelto en la primera línea de una glosa partida** (como D-ECP3 en el ECP): "Aumento … originadas  -" / "por actividades … antes de distribución  2.313.023" (un fondo). La fila en cero se emite, pero su glosa pasa como previa a la siguiente. Solo en el resultado del ERI: en otras líneas, una fila en cero arrastrada podría hacer calzar dos candidatas.
- **Fila vecina, solo hacia abajo y con el XML.** La única candidata en 0 en las dos columnas toma la fila de abajo si es continuación (su glosa no empieza con un rótulo propio) y calza con el XML (`vecina_y_valor`, 18). No la de arriba: suele ser la utilidad, con el mismo monto, y taparía un "antes" omitido en el PDF (forma `antes_vacio`, que puede ser error real). No agrega detección: saca líneas de la lectura dudosa.
- Efecto: +91 resultados ubicados (4.255 → 4.346); lectura del chequeo `resultado_eri` del 03d 101 → 117 con la primera versión de la posición, 105 al final.

**D-LE1. Dígitos finales apilados (`comun/reparar_palabras.py`, aplicado en `cargar_coords`).**
- Caso: una plantilla de 2023–2025: texto letra por letra; el último dígito de cada monto de una columna viene como UNA palabra de k dígitos con el ancho de un carácter ("28776" en 5 pt). Sin ese dígito los montos no forman columna y la del año anterior se lee como actual (activo neto "actual" = cifra del año anterior). Las páginas espaciadas de esa AGF cuadraban 93,1%; las de otras AGF, 97,7–100%.
- Decisión: repartir los dígitos, en orden de altura, entre las filas de esa columna cuyo monto termina justo a la izquierda y está incompleto (último grupo de 1–2 dígitos, "3.150.44", o corto sin separador). Condiciones: ancho por dígito < 1,8 pt; receptoras seguidas (≤ 30 pt) y la primera a ≤ 30 pt; al menos una con separador de miles incompleto; exactamente k receptoras.
- Tres iteraciones, cada una medida con el diff:
  1. Ancho < 2,5 pt y receptoras = las k filas siguientes: sacó 6 artefactos del 04b, pero actuaba en otras AGF (glifos duplicados para simular negrita, ~2 pt por dígito) y repartía a filas a 140 pt: 2 `probable_error_pdf` falsos en el ECP (dos fondos).
  2. Ancho < 1,6 pt, primera receptora = fila de la apilada, saltos ≤ 20 pt: sin errores falsos, pero un fondo entró como caso nuevo: la primera receptora era un monto completo (83.797) y el dígito corrió.
  3. Receptoras solo entre montos incompletos y ancho < 1,8 pt (había otra palabra apilada de 1,67 pt por dígito en la misma página): limpio.
- Efecto: actúa en 37 fondo-año (tres administradoras); lectura del 03c 78 → 60; salen del 04b cuatro casos, todos lectura nuestra.
- Límite: la primera versión también bajaba en 47 la lectura de `transacciones` del ECP (otras plantillas): probablemente dígitos apilados con otra forma (más anchos o en tablas de muchas columnas). No se recupera sin una regla propia: venía con errores falsos.

**D-COB1. Lectura en 0: se mantiene la regla.** `diag_ceros.py`: 221 lecturas en 0 con el XML distinto de 0 (111 fondo-año); en 66% el monto está en la página. Muestra de 12 al azar: 10 lectura nuestra, 2 errores reales del PDF (dos montos no digitados), y los dos ya los detecta el 03c por la identidad. La regla "cero = lectura" del 03e no pierde hallazgos.

**D-COB2. ERI sin página: montos de 1–2 dígitos (inmaterial).** 63 fondo-año sin página del ERI en el 03b (`diag_pagina_eri.py`): 38 tienen el ERI con montos mínimos (mediana del mayor monto: 24 miles; 2 sobre 100). Columnas de 1–2 dígitos no forman franja (como D-ECP2, pero con las dos columnas chicas) y la búsqueda por valor calza en cualquier parte. No se amplía: cualquier diferencia sería inmaterial. El resto: totales en 0 en el XML (el PDF imprime guiones) y PDF sin texto.

### Lo que queda sin par en el ERI (141)
ERI de montos mínimos (~38, inmaterial); `sin_glosa` 51 (parte son PDF sin la línea "antes": nada que leer); `sin_glosa_ocr` 20 (OCR 2011–2012); ambiguas 7; resto disperso.

### Herramientas
`comparar_corridas.py` (foto / diff), `diag_cobertura_lineas.py`, `diag_pagina_eri.py`, `diag_ceros.py`, `diag_apilados.py`, `diag_lineas.py` (ahora acepta `p=N` y líneas no ubicadas), `muestra_ceros.py`.

### Casos conocidos agregados
- 03c: F52 2025 y F47 2023 (dígitos apilados: todas las identidades cuadran).
- 03d: F53 2014 (guion suelto en el resultado del ERI: `resultado_eri` cuadra).

### Pendientes
- Dígitos apilados con otra forma en el ECP (otras plantillas).
- Plantilla con la glosa del resultado terminada en "…originado" sin el "antes" (dos administradoras).
- Pico de 47 lecturas en 0 en 2017 sin revisar; grupo de 2011–2013 con las dos columnas en 0 y la fila vecina sin confirmar.
- Primera letra de la glosa perdida en las páginas espaciadas de una plantilla (no afecta las líneas buscadas).

## 04c – Conteo único de casos (2026-11-04/05)

Objetivo: que cada error (o inconsistencia de presentación) cuente una vez aunque lo marquen varias etapas y varias líneas. Junta las señales de 03b, 03c, 03d, 04 (cruce espejo, al detalle), 04b y 07 en una tabla común y las agrupa en casos. Base para los gráficos por año / tipo / estado y para la revisión de notas por caso. Diseño: `verificacion/diseno_casos_unicos.md`.

Resultado: **9.867 señales → 758 casos en 593 fondo-año; 332 errores en 276 fondo-año.**

| tipo | casos |
|---|---|
| error_PDF | 189 |
| error_XML | 62 |
| error_continuidad (identidad del XML rota) | 56 |
| error_PDF/XML (difieren; sin documento atribuible) | 19 |
| error_PDF+XML | 6 |
| reclasificacion | 89 |
| reexpresion | 75 |
| desglose (PDF y XML desglosan distinto; subtotal o cierre igual) | 69 |
| criterio | 55 |
| rotulo | 52 |
| glosa | 46 |
| agregacion_xml | 40 |

### Decisiones

**D-CU1. Unidad: la celda.** Una cifra se identifica por dónde está impresa: `rut`, `anio_doc`, `documento` (PDF / XML / PDF+XML / PDF/XML = difieren sin saber cuál / ? = sin resolver), `columna` (actual / anterior). La columna "anterior" del PDF de t+1 y el comparativo que mira el 03e para t son la misma celda.

**D-CU2. Señal.** Una fila por etapa y cifra con clase `error`, `presentacion`, `lectura`, `inmaterial` o `revisar`. Solo `error` y `presentacion` forman casos; `lectura` e `inmaterial` quedan como contexto (cota superior: 5.809 señales de lectura en 1.120 fondo-año, si todas fueran error). `revisar` y las de documento `?` o `PDF/XML` se pegan a un caso existente de la misma celda y diferencia; si no hay, las del 04 forman caso propio y las demás quedan sin resolver (03b distinto del XML sin pareja: 283 señales en 115 fondo-año).

**D-CU3. Agrupación.**
- Misma celda y |dif| igual (± 2): un caso, aunque cruce líneas y estados (un tipeo en el resultado aparece en el 03b, el 03c, el 03d y el 04).
- Los casos del 04b se mantienen (un caso del 04b = un caso) con union-find sobre su `caso_id`: la omisión de un comparativo en el XML (un fondo) son 12 líneas y un caso.
- Rótulo y glosa: un caso por fondo-año (es la plantilla, no cada celda). El rótulo del 04 (`rotulo_incorrecto`) se une al del 03d (un fondo: un caso con las dos fuentes).
- 07 solo: las identidades del XML rotas en la misma celda se juntan en un caso; las "por serie" quedan en `revisar`.

**D-CU4. Tipo y raíz.** La raíz es la señal más fina (línea > subtotal > total > identidad); con otras fuentes, el 04 no define ni la raíz ni el documento (solo dice que PDF y XML difieren). `error_continuidad` cuando la única fuente es el 07.

**D-CU5. 03b distinto del XML.** Si el subtotal impreso es igual al XML y otra fuente no lo confirma, el `probable_error` del 03b baja a `revisar` (revisión: 2 de 4 casos solo-03b eran una línea mal leída por nosotros). Siguen como error `linea_distinta`, `linea_no_sumada` y `tipeo` (error de una línea con el total bien).

**D-CU6. 04 al detalle.** Cada cifra del XML no encontrada en el PDF, emparejada con el huérfano del PDF más cercano a ≤ 1% (reglas de par del 04), solo si explica el `delta_principal` del candidato (± 2). Sin ese filtro: 821 señales y 363 casos solo-04, casi todos montos parecidos por coincidencia. Inmaterial bajo el umbral o `dif_menor`; `agregacion_xml` y `rotulo_incorrecto` → presentación.

**D-CU7. Estado de las señales del 04 por `comun/secciones.py`.** El `estado_financiero()` del 04 clasifica por palabras clave: 13 códigos quedaban en otro estado (p.ej. `OtrosIngresosDeOperacion` → ERI; `ColocacionDeCuotasEnCirculacion` → ECP por "cuotas"). Se usa el mapa del XML y solo si el código no está, la clasificación del 04. Cambia la distribución por estado, no el conteo. Pendiente: corregirlo en el propio 04.

**D-CU8. Desglose en subtotales (`compensa_subtotal`).** Revisión de casos solo-04 (10): 1 error confirmado; la mayoría eran el PDF y el XML desglosando distinto las mismas líneas (montos recibidos de la administradora dentro de venta/cobro, diferencia de cambio junto al valor razonable, compra e intereses compensados). Si la línea es parte de un subtotal del 03b que en el PDF suma sus líneas, es igual al XML y en el XML suma sus partes (desde `cuentas.csv`: el `cruce_detalle` no trae subtotales ni todas las partes), la diferencia se compensa dentro del subtotal → `desglose` (presentación). 67 señales; 1 queda como error porque el XML no suma.

**D-CU9. Documento del ECP por las identidades de cada uno (`ecp_documento`).** Segunda muestra solo-04 (10): 9 eran ECP por serie con PDF ≠ XML. Para cada señal del 04 en el ECP, en esa serie y columna:
- XML: aportes − |rescates| = neto; inicio + neto + resultado después = cierre (desde `cuentas.csv`).
- PDF: la columna del 03d (`ecp_chequeos`) que contiene el monto huérfano (el 03d nombra las columnas serie_1, serie_2…, no por la serie del XML).

| XML | PDF | resultado |
|---|---|---|
| no cuadra | cuadra o sin lectura | error XML |
| cuadra | no cuadra | error PDF |
| — | solo falla un rótulo (la fila "transacciones" trae el inicio sumado) | rótulo |
| cuadra | cuadra; neto igual, o cierre e inicio iguales | desglose |
| cuadra | cuadra; el inicio no es el cierre anterior (continuidad de la serie o, si el 03d no la tiene, del total) | error PDF |
| resto | | sigue PDF/XML |

Cierre igual con inicio distinto no es desglose: la diferencia se compensó contra el inicio (un fondo: el PDF parte de saldos que no son el cierre anterior; el XML sí; el 03d marcó la continuidad del total como lectura).

### Precisión medida

| muestra | casos | resultado |
|---|---|---|
| errores por fuente única y multi (`revision_04c`) | 27 | 24 reales; 07: 8/8 (la mitad también en el PDF → `error_continuidad`); multi: 4/4 un solo error |
| solo-04, 1ª (`revision_04c_04`) | 10 | 1 error confirmado, 2 posibles, 7 desglose → D-CU8 |
| solo-04, 2ª | 10 | ECP por serie → D-CU9; 2 errores PDF confirmados |
| ramas del ECP (`revision_04c_ecp`) | 8 | desglose 4/4 sin error de cierre; PDF no cuadra 2/4 errores, 1 rótulo (→ regla), 1 fusión |

### Casos conocidos (`casos_conocidos.csv`, etapa 04c)
un fondo: 1 caso error_PDF raíz ERI · otro: error_PDF en el comparativo · otro: omisión del comparativo XML + reclasificación · otro: un rótulo · otro: sin caso.

### Límites y pendientes
- `error_PDF/XML` (19): cada documento coherente y cifras distintas, o el monto del PDF no se ubica en una sola columna del 03d.
- Continuidad por serie: el 03d solo la mide en el total. Reorganizar series en el saldo inicial no se detecta (dos casos vistos). Propuesta: continuidad por serie en el 03d y, si varias series antiguas suman una nueva, "reorganización de series".
- 03d: un salto en el inicio que está solo en el PDF y no en el XML queda como `probable_lectura`.
- Revisión de notas por caso (`muestra_notas.py`) y ficha con PDF y XML lado a lado (extender `06_ficha.py`).

## 06 – Ficha de revisión en forma de estado (2026-11-05)

La ficha pasa a ser el archivo de revisión de un fondo-año: rearma cada estado con lo que dice cada documento y deja las sumas como fórmulas de Excel, para revisar sin rearmar a mano.

**D-FI1. Lectura por líneas.** ESF, ERI y EFE: líneas del PDF (lector espacial del 03b, páginas ubicadas por sus subtotales) emparejadas con las cuentas del XML, primero por glosa parecida y, si no, por valor. Tres bloques: coinciden por glosa (orden del estado), solo por valor (glosa del PDF al lado de la cuenta del XML) y sin coincidencia. Dif = |PDF| − |XML|; el signo distinto se anota aparte (convención de cada documento).

**D-FI2. Verificación con fórmulas.** Por cada subtotal e identidad: el impreso (referencia a su celda), la suma de partes (`SUM`, o `ABS` en las identidades que restan) y la diferencia, en PDF y XML por separado. Partes del PDF: las líneas entre el subtotal anterior y el suyo, como el 03b; partes del XML: sus códigos.

**D-FI3. ECP por serie.** Lado PDF desde la lectura del 03d (`ecp_chequeos`); cada columna del 03d se asocia a la serie del XML con la que comparte más valores. Verificación por serie: transacciones, evolución, suma de series = total y continuidad dentro del mismo reporte.

**D-FI4. Hoja t+1 y veredicto.** Cada cifra de t frente a la misma cifra en el reporte de t+1 (columna anterior), en PDF y XML, más la continuidad cierre t = inicio t+1. Veredicto entre las cuatro versiones: 4 iguales → ok; 3 contra 1 → error en la que discrepa; 2 contra 2 → error en el grupo cuyo documento no cuadra internamente (subtotales e identidades en que participa la cifra), si el otro sí; si no, sin determinar (queda para las notas). El resumen de la hoja Fondo dice qué estados tienen error y en qué documento.

**D-FI5. Cruce y huérfanos.** Las vistas del cruce (identificación numérica del 04: sabe si un monto está en el PDF, no en qué línea) solo quedan cuando no hay lectura por líneas. Huérfanos de t y t+1, del PDF con la glosa de su línea (en el ECP, la fila y serie del 03d) y del XML: es el control de cobertura del lector.

**Ejemplo (un fondo).** La ficha muestra el reparto por serie del ECP errado en el PDF (3 contra 1, corregido sin nota en el comparativo del año siguiente), el resto que reaparece en las transacciones del año siguiente (el PDF no cuadra) y un aumento neto de efectivo con un dígito distinto (2.000) que ninguna etapa marcaba → D-EF1.

## 03b – Identidades del EFE (2026-11-05)

**D-EF1.** El 03b revisaba cada flujo contra sus líneas, no la identidad entre flujos. Se agregan `aumento_neto` (operación + financiamiento) y `evolucion_efectivo` (saldo inicial + aumento neto + diferencias de cambio = saldo final), buscadas después del primer flujo ubicado; si el valor no calza con el XML, por glosa única. Mismo esquema de `estructura_efe.csv` y misma clasificación. Ubicadas: 99,7% y 99,9%.

Efecto en el 04c: errores 332 → **368 casos en 298 fondo-año** (error_PDF 189 → 226). Muchos son ecos de un flujo que no suma (misma celda y diferencia → mismo caso). Precisión del check sin medir: muestra `--efe` (plantilla de una AGF con varios fondos marcados el mismo año, diferencias grandes y resto).

### D-EF2. Identidades del EFE: correcciones y precisión (2026-11-08)

Ajustes a la ubicación de las líneas (`identidades_efe` del 03b), cada uno por un falso positivo de la revisión o de la corrida:
- **Glosa partida**: "Aumento (disminución) neto de efectivo y" sin montos / "efectivo equivalente (315.080)". Se busca la glosa en dos líneas seguidas con el valor en la segunda; por glosa sola no se acepta una línea en 0 si el XML trae monto (un fondo).
- **Parte en cero en el XML**: vale 0 si no se ubica (saldo inicial de un fondo nuevo). Si el XML no trae la cuenta, solo la diferencia de cambio puede faltar: sin aumento neto la identidad no se evalúa.
- **Diferencia de cambio**: se busca aunque el XML diga 0 (hay PDF que la imprimen), pero por glosa nunca en una línea de aumento neto o de saldo ("aumento neto … antes del efecto de las diferencias de cambio" duplicaba el aumento).
- **Una línea, una parte**: el aumento neto se ubica primero (se confirma con su valor) y ninguna línea sirve para dos partes. Con montos corridos una línea respecto de su glosa (un fondo) las identidades quedan sin ubicar en vez de dar error.

Efecto en el 04c: 332 → **362 casos de error en 296 fondo-año** (+30 netos; los ecos de un flujo que no suma quedan en el caso del flujo).

**Precisión** (`revision_04c_efe`, 10 casos): 6 errores reales — tipeo del XML (7.000), dos PDF que no suman, y tres fondos de una misma AGF en 2023-2024 cuyo EFE no presenta el aumento neto o pone en esa línea el saldo final del año anterior (el saldo final cuadra) —; 1 otro (reexpresión del comparativo en el reporte siguiente); 3 de lectura: uno corregido arriba y dos glosas que el 03b no reconoce (saldo final y diferencia de cambio con otra redacción), que quedan para el lector unificado.

**Pendiente (lector unificado)**: sinónimos de glosas en una sola tabla para todas las etapas; montos corridos una línea cuando la glosa de un total ocupa dos líneas (también en la ERI de la ficha).

### D-L1. Lector unificado, paso 1: ESF, ERI y EFE (2026-11-09)

Una sola lectura del PDF y un solo emparejador para todas las etapas (`comun/lector.py`, `comun/emparejar.py`, `comun/glosario.csv`). Ninguna etapa lo usa todavia; `verificacion/diag_lector.py` escribe `procesado/lineas_pdf.csv` y mide.

**Lector** (no usa el XML): envuelve `filas_espaciales` y agrega:
- Estado de cada linea por titulo (en cualquier parte de una linea corta, tambien precedido del nombre del fondo); una pagina sin titulo se clasifica por lineas tipicas (total activo, total gastos, aportes de cuotas, flujo neto) y, si no hay, hereda la anterior.
- Filas de fecha, anio, nota o pagina leidas como montos: `encabezado`, no se emparejan.
- Glosas partidas (`glosa_partida`): montos en la primera linea (la glosa quedo abierta o la siguiente empieza en minuscula), en la ultima (vacia, solo signo "(+)" o cola como "entregados en garantia", "EQUIVALENTE") o repartidos entre las dos.
- `lector_espacial`: una pagina sin ningun monto de 3+ digitos (fondo en miles de dolares) no se leia; ahora, solo cuando no hay franjas, se buscan dos columnas de enteros cortos alineados (un fondo). Con una sola columna leia la de notas o un indice: se exigen dos.

**Emparejador** (usa el XML, no las validaciones): glosario (redacciones y exclusiones; manda sobre la similitud, que llega a 0,99), similitud tambien sobre el texto sin espacios (PDF extraidos pegados o con letras separadas), uno a uno: glosa, luego valor.

**Montos corridos**: la primera version usaba solo el XML y en una muestra de 15 acerto en 2. Corregia un PDF bien leido cuando el corrido estaba en el XML (un fondo: valor razonable 10.583 y venta 552 en el PDF; venta 10.583 y otros 552 en el XML), y tomaba glosas partidas por corrimientos. Ahora se corrige solo con evidencia de lectura: la linea que sobra con montos no es una cuenta (sin glosa, encabezado "...:" o sin codigo), montos >= 100, y ninguna otra linea con la misma glosa ya tiene el monto. Quedan 15 renglones en 14 fondo-anio.

**Cobertura** (4.258 fondo-anio; cuentas del XML con valor != 0 halladas en el PDF / con glosa y valor): ESF 98,2 / 96,1; ERI 98,0 / 96,8; EFE 97,8 / 96,8. Base sin glosario ni corridos: ESF 88,8 en glosa y valor.

**Pendiente**: estados sin renglones (ESF 63, ERI 80, EFE 82): en una muestra de 15, 10 son paginas que no estan en `paginas_estados` del 03 (el 03a solo guarda esas paginas) y 5 paginas con texto sin montos leidos. Propuesta: 03/03a con el rango continuo de paginas. ECP en el paso 1b.

### D-L2. Lector unificado: cobertura de paginas (2026-11-09)

Los estados sin renglones (63 ESF, 80 ERI, 82 EFE fondo-anio) tenian tres causas, revisadas en dos muestras de 15:
- **Paginas que el 03 no ve.** El 03 ubica paginas por contenido (>= N cifras del XML) y pierde las que calzan poco: fondos con montos chicos y estados con diferencias. `comun.lector.paginas_lector` agrega los huecos y una pagina antes y una despues (tres si el 03 vio menos de 4); el 03a las extrae (completa los cache existentes) y el lector usa una pagina agregada solo si trae el titulo de un estado arriba o >= 2 lineas tipicas de un solo estado. Una pagina que nombra 3+ estados (indice, informe del auditor) no cambia el estado.
- **Titulos no reconocidos**: en singular ("Estado de Resultado Integral", "Estado de cambio en el Patrimonio Neto"), con los anios en la misma linea, o un EFE sin titulo propio bajo "Notas a los estados financieros".
- **Texto ilegible**: una plantilla de un anio publica PDF cuyas palabras son "(cid:N)" (fuente sin tabla de caracteres). El 03a_ocr ahora hace OCR tambien de las paginas con mayoria "(cid:": 130 paginas en 14 fondo-anio, con lectura completa en la muestra.

**Resultado** (4.280 de 4.280 fondo-anio leidos; cuentas del XML con valor != 0 halladas / con glosa y valor): ESF 99,1 / 97,0; ERI 98,9 / 97,6; EFE 99,1 / 98,0. Estados sin renglones: 22 / 38 / 28.

El 03b, el 03c y la ficha usan el mismo cache: con el OCR nuevo y las paginas de montos chicos del lector_espacial leen paginas que antes salian vacias. Se mide en la regresion de cada etapa al migrarla.

### D-L3. Lector: titulo impreso de otro estado y fondos en su primer periodo (2026-11-09)

Revision de los 88 estados que seguian sin renglones:
- **Titulo impreso equivocado.** Hay PDF cuyo balance va bajo "Estado de Resultados Integrales" o "Estados de Flujos de efectivo" (la plantilla repite el titulo de otra pagina). El lector seguia el titulo. Ahora, si la pagina tiene >= 2 lineas tipicas de un solo estado y ninguna del titulado (y un solo titulo), manda el contenido; el titulo impreso queda en `rotulo` (`verificacion/diag_lector_rotulos.csv`). Primera corrida: 55 paginas en 49 fondo-anio. Es un candidato a hallazgo de presentacion: se verifica a mano antes de usarlo.
- **Fondo en su primer periodo con montos chicos**: una sola columna de enteros cortos. Se acepta si son montos (alguno de 3 digitos o >= 2 negativos), no notas ni un indice.
- **Limitacion del 03**: en algunos PDF de 2011 las paginas que entrega el 03 son notas (riesgo, vencimientos) y no los estados; el lector no las corrige.

**Resultado**: estados sin renglones 7 / 13 / 12 (ESF / ERI / EFE; antes 63 / 80 / 82). Cuentas del XML halladas / con glosa y valor: ESF 99,5 / 97,4; ERI 99,5 / 98,2; EFE 99,4 / 98,3.

**Precision (rotulos)**: muestra de 10 paginas (5 con rotulo ECP, 5 con rotulo ESF/ERI/EFE), revisadas en el PDF: 10/10 llevan impreso el titulo de otro estado. Se incorporan al 04c como caso de presentacion al migrarlo al lector.

### D-L4. Lector: PDF que el 03 no ubica, tablas como imagen y ficha sobre el lector (2026-11-09)

- **Universo**: el lector lee tambien los fondo-anio que el 03 deja fuera: `sin_texto` (PDF escaneado, con el OCR completo del 03a_ocr) y `sin_paginas_de_estados` (el 03 no encontro cifras del XML en el texto). Sin paginas del 03, el 03a extrae las primeras 15 y el lector usa solo las que traen titulo o lineas tipicas de un estado. Leidos: 4.493 de 4.510 (ok 4.280/4.280, sin_texto 193/195, sin_paginas 20/35). Estos fondo-anio no tienen cruce numerico del 04: la ficha muestra la lectura del PDF pero no huerfanos.
- **Tabla como imagen**: paginas con el titulo de un estado en texto y la tabla como imagen (<= 80 palabras, sin montos; un fondo). El 03 solo hacia OCR de estas paginas dentro de las que ubicaba; el 03a_ocr lo hace en todas las del cache. La lectura por OCR puede traer digitos mal leidos: una diferencia de un PDF leido por OCR se confirma en el PDF.
- **Conector en PDF con letras separadas**: "O t r o s ingresos" empieza con "O " y se tomaba como el conector "o" de una glosa partida (se pegaba a la linea de arriba). El conector debe ir seguido de una palabra de >= 2 letras.
- **Ficha**: las hojas de forma, t-1 y t+1 leen con el lector y el emparejador comunes (sin el emparejador propio ni las paginas del 03b). En 12 casos de prueba: 9 iguales o mejores (tres PDF con texto pegado o letras separadas pasan de 2-3 a 8-17 cuentas por glosa por estado; errores de lectura de saldo final, diferencia de cambio y "468"/"4" desaparecen), uno lee un monto que antes se perdia y uno corregido (el conector).

**Cobertura** (cuentas del XML con valor != 0 halladas / con glosa y valor): ESF 98,9 / 96,7; ERI 98,9 / 97,6; EFE 98,9 / 97,8, sobre 4.510 fondo-anio.

### D-L5. 03b sobre el lector unificado (2026-11-10)

El 03b ubica subtotales e identidades con los renglones del lector ya emparejados (`comun.emparejar.leer_y_emparejar`), en vez de su propia ubicacion por glosa y posicion. La salida (`estructura_efe.csv`, `estructura_efe_no_suma.csv`) y la clasificacion de los que no suman no cambian.

- **Subtotal** = renglon de su codigo (metodo glosa_y_valor / valor / solo_glosa). **Componentes** = renglones del mismo estado entre el subtotal anterior y el suyo. Cortan: el renglon de otro subtotal o identidad del mismo estado (la diferencia de cambio sobre efectivo es parte de la ERI y linea de identidad del EFE: un solo conjunto de cortes cortaba los ingresos), una linea "total/subtotal/flujo neto" que no es parte del subtotal (aunque el emparejador le haya dado otra cuenta) y el activo neto atribuible (linea del ECP o del ESF dentro de otro estado). No se suman las lineas sin cuenta cuyos montos son el anio del documento o un dia de cierre.
- **Identidades del EFE**: cada parte es el renglon de su codigo; salen los parches v4-v7 (glosa partida, una linea una parte, exclusiones de la diferencia de cambio), que ahora resuelve el emparejador.
- **Lectura** (comun/lector.py): son encabezado, sea cual sea el numero al lado, el periodo del estado ("por el periodo comprendido", "desde el ... de"), la unidad ("expresado en miles de"), datos de contacto ("@", "www.", "+56"), fechas en la glosa ("N° 31.12.2018"), dia y anio en una linea de fecha ("31 | 2015"), anios en una linea de seccion ("ACTIVOS 2019") y un titulo con un numero chico (entrada de indice, que ademas no cambia el estado).
- **Clasificacion**: un no-suma es lectura si el bloque paso por la correccion de montos corridos, si la linea de al lado trae el subtotal del XML (montos corridos que el lector no corrigio: un fondo) o si la diferencia es imposible (> 10^13, digitos de OCR pegados).

**Ubicacion** (fondo-anio, 03b anterior -> nuevo): total gastos 96,3 -> 99,0; total ingresos 97,5 -> 99,1; aumento neto 99,3 -> 100; operacion 98,7 -> 99,2; financiamiento 98,8 -> 99,3; el resto +0,1 a +0,3. Universo: tambien los `sin_paginas_de_estados`.

**Regresion contra el 03b anterior** (`verificacion/revision_03b.xlsx`): errores del 04c 367 -> 365 (+6 / -8). Aparecen: el aumento neto impreso en 0 de un fondo (patron ya confirmado de esa AGF, error real), un caso del 07 que cambia de tipo, dos de lectura conocida que vienen del 04b y una diferencia de 7. Se van: lectura que el lector corrige (3), dos diferencias de 6 y 9, el caso del 07 que cambia de tipo y dos del 04 por revisar (dos fondo-anio). En la iteracion se corrigieron 8 falsos positivos de lectura (indice, unidad, periodo, contacto del auditor, total del activo dentro del pasivo).

### D-L6. 03c sobre el lector unificado (2026-11-10)

El 03c ubica sus lineas (activo neto, utilidad de la operacion, efectivo, saldo final y resultado del ERI antes y despues de la distribucion) con los renglones del lector ya emparejados (`comun.emparejar.leer_y_emparejar`): cada linea es el renglon de su codigo. Salen la lectura por pagina, la regex de cada linea, el corte en el titulo del ECP y los respaldos por posicion ("antes de Distribucion") y por fila vecina con guiones. Identidades, clasificacion y salidas no cambian. Universo: tambien los `sin_paginas_de_estados`.

- **Linea dudosa**: una linea emparejada solo por glosa con las DOS columnas distintas al XML no se usa (queda sin ubicar). Casi siempre es otro renglon de glosa parecida (utilidad antes de impuesto no impresa: se tomaba un renglon en 0) o una lectura mala (digitos pegados o cortados). Un error real en una columna deja la otra calzando (glosa y valor); con una sola columna en el XML (primer anio) se acepta. Sin esta regla, 58 de 68 identidades nuevas que no cuadraban venian de estas lineas.
- **Lector**: una pagina con "transicion ... NIIF", "segun PCGA" o "efecto de la transicion" en sus primeras lineas no es un estado (nota de transicion a NIIF de 2011, con las mismas lineas y montos del ERI o el ESF en columnas PCGA / efecto / NIIF). El 03 la toma por contenido y el lector la leia como ERI (un fondo-anio: utilidad tomada de la nota, falso error del PDF).

**Ubicacion** (fondo-anio, 03c anterior -> nuevo): efectivo 4.351 -> 4.409, saldo final 4.375 -> 4.458, resultado despues de distribucion 4.305 -> 4.394, activo neto +7, utilidad +11; resultado antes de distribucion 4.393 -> 4.342 (82 lineas dudosas descartadas; no entra en las identidades y el 03d no cambia). Efectivo ESF = saldo final EFE: cuadra_pdf 98,9 -> 99,7 %.

**Regresion contra el 03c anterior**: probable_error_pdf 40 -> 40, probable_error_xml 35 -> 34, probable_lectura 68 -> 21, probable_lectura_ocr 73 -> 51; 03b, 03d, 04b y 04c sin cambios. El error del XML que se va (un fondo-anio) era un artefacto: el PDF trae un anio mas que el XML (el comparativo del PDF es el periodo actual del XML, en todas las cuentas), asi que ninguna linea calza en valor y el 03c anterior comparaba montos de periodos distintos. Queda como hallazgo a verificar aparte (PDF y XML de periodos distintos), no como error de una identidad. Validacion con casos conocidos: 7 de 7.

### D-L7. 03d: paginas del ECP desde el lector unificado (2026-11-11)

El 03d toma las paginas del ECP del lector (`paginas_de` + `leer_estados`: las que quedan en estado ECP), las mismas que ven el 03b, el 03c y la ficha, y suma los `sin_paginas_de_estados` al universo. Antes leia las paginas del 03 mas las de OCR, solo si traian el titulo del ECP en el texto: perdia las paginas fuera del 03 (el ECP suele calzar poco con las cifras del XML por estar en series), las continuaciones sin titulo y el ECP titulado como otro estado; y leia paginas que solo mencionan el estado (indice). La lectura de filas (`lector_multicolumna` + reglas por glosa) y los chequeos no cambian.

**Diagnostico previo** (`verificacion/diag_03d_paginas.py`): ningun fondo-anio pierde bloques; 62 ganan. Fondo-anio con bloque 4.191 -> 4.241, bloques del anio o el anterior 7.821 -> 7.920; los `sin_paginas_de_estados` pasan de 0 a 18 con bloque.

**Regresion contra el 03d anterior**: los chequeos que cuadran no cambian (evolucion 98,0 -> 97,9 por los bloques nuevos), 03b, 03c, 04b y 04c sin cambios. probable_error* +7 casos (fondo-anio-columna), -0, todos de bloques que antes no se leian: el rotulo del aumento neto por transacciones (impreso inicio + aportes - rescates) en dos fondos de una AGF, confirmado contra el PDF (en un comparativo sale como error del PDF en la evolucion: misma causa); y la continuidad del XML en un fondo-anio, cuyo ECP del comparativo viene titulado "Estado de Flujo de Efectivo" (titulo de otro estado, confirmado) y cuyo XML no corresponde al periodo del PDF (pendiente de verificar a mano). Casos conocidos del 03d: 18 de 18.

**Fuera de alcance**: emparejar las filas del ECP con el glosario y las columnas con las series del XML. Las reglas por glosa del 03d validan los casos conocidos; cambiarlas no gana cobertura.

### D-CU10. Documento que no corresponde al fondo-anio (03f) (2026-11-11)

Los chequeos de fidelidad comparan el PDF con el XML linea a linea. Si uno de los dos no es el documento del fondo-anio, cada linea difiere: el error se contaba varias veces (un fondo-anio: 3 casos) o ninguna (sin cifras en comun, el cruce y las identidades no encuentran pares: dos fondo-anio no tenian caso). Nueva etapa `validaciones/fidelidad/03f_documento.py`: por fondo-anio, fraccion de montos del PDF (>= 1.000, sin anios; renglones del lector, que ahora persiste el 03b en `renglones_pdf.csv`) que estan en el XML, por conjuntos y sin emparejar cuentas, y contra los XML de t-1 y t+1 del mismo fondo.

| tipo | huella | caso |
|---|---|---|
| xml_periodo_desfasado | el XML de t repite el de t-1 (>= 60 %) y el comparativo del PDF es el actual del XML | error_XML |
| xml_no_corresponde | el PDF calza con los XML vecinos; el XML de t con nada | error_XML |
| pdf_no_corresponde | el XML de t calza con sus vecinos; el PDF con ninguno | error_PDF |

Solo con el PDF actual < 40 % presente en el XML; los "no corresponde" con < 10 % y >= 20 montos (el primer anio NIIF lee parcial y queda `sin_explicar`, sin senal). Separacion limpia: 6 casos contra 4.469 normales, nada en la zona intermedia salvo 3 de 2011.

**04c**: un caso por fondo-anio (raiz `todos/<tipo>`), que absorbe las senales que comparan PDF con XML en ese fondo-anio y las del 03c (clasifican con el XML); quedan aparte las del PDF consigo mismo (subtotal que no suma, rotulo, glosa). 127 senales absorbidas.

**Revision (6 de 6 confirmados a mano)**: tres fondo-anio del mismo anio y uno mas: el XML trae las fechas del periodo (actual 2019, anterior 2018) con las cifras del anio anterior. un fondo-anio: el PDF calza con el comparativo del XML de t+1 y con el actual del de t-1; el XML de t no calza con nada. un fondo-anio: el PDF es el de otro fondo de la misma AGF (otro fondo de la misma administradora).

**Regresion 04c** (con el 03d migrado, que no se habia propagado): 789 -> 797 casos. Por el 03f: 5 casos de documento XML (2 de ellos reemplazan 4 casos de sintomas) y 1 de documento PDF. Por el 03d: 3 rotulos (dos fondos de una AGF), un fondo-anio resuelto como error del PDF (antes PDF/XML), un fondo-anio: tipeo en el ECP (impreso -12.043, era -12.403; confirmado) y otro: diferencia de 23 en el resultado del comparativo, la misma del PDF anterior reimpresa.

### D-CU11. Rotulos equivocados del PDF como casos de presentacion (2026-11-12)

Dos hallazgos que ya dejaba el lector pasan al 04c como presentacion (nunca error), un caso por fondo-anio y tipo, aparte del rotulo del ECP (aumento neto impreso como saldo):

- **titulo_otro_estado**: pagina cuyo titulo impreso es el de otro estado y el contenido es inequivoco (D-L3; revision del lector 10/10). 60 paginas en 54 fondo-anio.
- **glosa_otra_cuenta**: el emparejador marca `glosa_de` en un renglon cuya glosa el glosario reconoce (1,0, no por similitud) como otra cuenta que ya tiene su propio renglon con glosa y valor, y cuya cuenta asignada el glosario no reconoce. El 03b lo persiste en `renglones_pdf.csv`. 169 renglones marcados; muestra estratificada por par (2 por par) contra el texto leido y el PDF:

| par (cuenta del renglon <- glosa impresa) | veredicto |
|---|---|
| flujo de financiamiento <- "flujo neto ... de la operacion" | rotulo (tres fondo-anio) |
| resultado despues de distribucion <- "... antes de distribucion" | rotulo (dos fondo-anio, PDF) |
| resultado antes de distribucion <- "... despues de distribucion" | rotulo (dos fondo-anio, PDF) |
| utilidad antes de impuesto <- "... despues de impuesto" | rotulo (dos fondo-anio) |
| activo neto <- "Total pasivo (excluido el activo neto ...)" | rotulo (un fondo, dos anios) |
| dif. de cambio a costo amortizado <- "Cambios netos en valor razonable ... a costo amortizado" | rotulo (un fondo-anio, PDF) |
| distribucion <- "... antes de distribucion" | lectura (glosa partida, OCR) |
| saldo inicial <- "saldo final" | XML desfasado (03f): el emparejador cruza por valor |
| ajustes por dif. de cambio no realizadas <- dif. de cambio netas | otro codigo XML para el mismo concepto |
| activo neto / otros activos <- total activo; total ingresos <- total gastos | glosario o total repetido |

Cuentan solo los 6 pares de rotulo (`PARES_GLOSA` del 04c) y solo si la glosa dice la palabra de la otra cuenta ("antes", "despues", "operacion", "total pasivo", "valor razonable ... costo amortizado"): una glosa generica sin "antes" ni "despues" no es un rotulo malo. 130 renglones en 126 fondo-anio.

Los casos de rotulo tienen dif 0: no reciben senales sueltas de la misma celda.

**Regresion 04c**: 798 -> 978 casos (+126 glosa_otra_cuenta, +54 titulo_otro_estado); errores sin cambio (370). Ningun otro conteo cambia.

### D-L8. Cobertura del ECP (03d) (2026-11-12)

Diagnostico por causa de cada fondo-anio-columna sin bloque del ECP (`verificacion/diag_03d_cobertura.py`): sin pagina ECP en el lector, paginas sin bloque, bloques de otro anio, o sin cierre en el XML (primer anio del fondo: el XML trae el comparativo en 0 o no lo trae; no es un hueco). Cuatro arreglos:

1. **Fondos sin series** (`partir_dos_periodos`): el ECP es una tabla de 2 columnas, el anio y el anterior. Se reconoce porque el cierre de la 2a columna es el inicio de la 1a (la continuidad queda dentro de la tabla, sin XML) y se parte en dos bloques de una columna. Antes se leia como serie + total y el comparativo quedaba sin bloque (un fondo en 10 anios). 56 bloques.
2. **Rotulo de unidades con montos**: "Nota MUS$ MUS$ ..." con los montos del inicio a su altura (una linea sobre la glosa) cuenta como linea sin texto, que el 03d ya juntaba con la glosa de abajo (un fondo-anio: pagina sin bloque).
3. **OCR de paginas apaisadas**: en escaneados el ECP por series viene girado; Tesseract no gira solo (0 montos derecho, 28 girado 270). `comun.ocr.ocr_orientada`: si la lectura derecha trae menos de 5 montos se prueba girada 270 y 90 y se queda la que lee mas montos (no "la que suma"). `03a_ocr --ecp` pasa por OCR las paginas entre los estados ya guardados de los escaneados (el titulo del ECP sin articulo o "patrimonio" no calzaba con su filtro, y la pagina del comparativo no trae titulo). Escaneados sin pagina ECP: 363 -> 16 fondo-anio-columna.
4. **Tramo de distribucion en paginas OCR**: no se aplica (un digito mal leido imita cualquier forma del tramo); queda `probable_lectura_ocr`.

**Cobertura** (fondo-anio con bloque): actual 4.150 -> 4.331 (92,0 -> 96,0 %), anterior 3.862 -> 4.070 (85,6 -> 90,2 %). Hueco real restante: 300 en el actual y ~317 en el comparativo, repartido en plantillas sueltas (bloques de otro anio, paginas sin bloque).

**Regresion**: 03b, 03c y 04b sin cambios; casos conocidos del 03d 18/18. 03d: +434 `probable_lectura_ocr` (tablas de series por OCR) y +26 `probable_error*`, todos de bloques nuevos: rotulo del aumento neto en tres fondo-anio escaneados de una AGF (exige igualdad exacta con inicio + aportes - rescates: un OCR con digitos errados no la produce) y continuidad del XML en un fondo-anio (el PDF cuadra). 04c: 978 -> 984 casos (rotulo +3, glosa desactualizada +2, error_XML +1); errores 370 -> 371.

### D-L9. Suma de series del ECP: columnas por tabla y montos chicos (2026-11-17)

**Origen.** Muestra de las senales de lectura (`verificacion/muestra_lectura.py`, 25 casos revisados en el PDF): las 8 de la suma de series (series != columna Total) eran del lector, no del documento. `verificacion/diag_suma_series.py` rehace la asignacion de montos a columnas (franjas) de `comun/lector_multicolumna` y mira si la diferencia es exactamente un monto perdido. De 4.038 senales `probable_lectura` de la suma de series, ~2.900 se explicaban por montos que el lector descartaba sin aviso:

- **Choque**: dos montos de la misma linea en la misma franja; se guardaba el primero.
- **Lejos**: monto a mas de la tolerancia de toda franja; se descartaba como nota.
- **Nota**: entero de 1-2 digitos a mas de 5 pt de la franja, descartado como numero de nota aunque estuviera dentro de la tabla.

Tres causas y tres arreglos:

1. **Franjas por tabla** (`_por_tabla`). Las franjas se calculaban por pagina. En paginas con dos tablas apiladas (actual arriba, anterior abajo) con distinto numero de series o distinto ancho, la mezcla dejaba series de una tabla "lejos" y hacia chocar el Total de la otra con su ultima serie (un fondo-anio: el bloque del anio anterior tomaba una serie como Total). Si la pagina trae 2+ tablas, cada una se relee con sus propias franjas, desde el cierre de la anterior hasta su cierre; si la relectura no da exactamente un bloque, queda el de la pagina. Choques: 225 -> 22.
2. **Columnas de montos chicos** (`filas_multicolumna(cortos=True)`). Una franja solo se formaba con montos de 3+ digitos o con separador de miles: una serie con montos de 1-2 digitos y guiones (fondos o series pequenas) nunca formaba columna y todos sus montos se perdian. La variante agrega franjas con enteros cortos alineados (3+ en la columna, no a la izquierda de la primera franja por mas de 1,5 pasos: ahi va la columna de notas) y solo descarta como nota un entero corto a la izquierda de la primera franja. **Aplicada sola empeoraba** (suma de series que no cuadra ~5.000 -> 8.018; bloques confiables 80% -> 63%; un Total perdido): agregaba columnas falsas. Por eso es una variante por pagina, que se usa solo si deja menos filas sin sumar al Total, con los mismos bloques, sin perder ningun Total y sin perder filas, montos por fila ni chequeos por columna (`_cubre`). La revision encontro ademas que los dias de las glosas ("al 1 de enero", "al 31 de diciembre") formaban una columna falsa en tablas anchas: borraban las series del inicio y del cierre y con ellas los chequeos que destapan rotulos (tres fondo-anio); un entero corto con un mes a su derecha se excluye de la variante (`_fechas_glosa`). 666 bloques usan la variante (`ecp_bloques.csv`: `cortos`).
3. **Columnas antes del 25% del ancho.** En tablas de 15+ series las primeras columnas quedan a la izquierda del umbral donde empieza la busqueda de franjas y se perdian enteras (un fondo-anio: dos series). Se agregan hacia la izquierda solo si siguen el paso regular de las columnas, una a una.

**Resultado** (contra la foto anterior al cambio):

| | antes | despues |
|---|---|---|
| suma de series: `probable_lectura` | 3.665 | 1.735 |
| suma de series: `observacion_inmaterial` | 972 | 610 |
| suma de series que cuadra | 91,6% | 95,6% |
| bloques confiables | 80,3% | 85,5% |
| bloques con columna Total | 98,9% | 99,3% |
| senales de lectura (todas las etapas) | 6.252 | 4.342 |
| casos 04c / errores | 984 / 371 | 990 / 377 |

03b, 03c y 04b sin cambios; casos conocidos del 03d 18/18.

**Revision de los errores que cambian** (`verificacion/muestra_dl9.py` -> `revision_dl9.xlsx`, veredicto en el PDF; `verificacion/planilla_ecp_forma.py` arma cada ECP en forma de estado con la lectura antes / ahora y el XML). Una celda se identifica por sus montos y no por el numero de serie: una columna agregada a la izquierda corre los indices y 30 pares "nuevo / se va" eran la misma celda. Los errores nuevos son reales: rotulos del aumento neto en cuatro fondos de una AGF, tipeos de celda (dos fondos), un error del XML (un fondo-anio) y una distribucion de beneficios en cuotas descontada dos veces en el resultado del ECP y compensada en aportes (un fondo-anio y su comparativo: cierre = ESF; aportes del ECP = colocacion del EFE + la distribucion). Dos continuidades nuevas son fusiones sumadas al saldo inicial, reveladas en notas (dos fondo-anio): son criterio, no error (pendiente: `config/fusiones.csv` en el 04c).

**Limite conocido.** Un tipeo que cambia el largo de un monto chico (un fondo-anio: el PDF imprime -4 por -14) es indistinguible de una lectura que pierde un digito y queda `probable_lectura`. Antes salia como error por una explicacion equivocada (una suma de aportes que fallaba porque no se leia una serie). Lo resolveria cruzar contra el XML por serie: si la correccion que cuadra la fila y la columna es la cifra del XML, el error es del PDF.

Herramientas de revision: `herramientas/revisar.py` reconoce la planilla de lectura (columnas `etapa` y `causa`, teclas por causa); `06_ficha` ordena la hoja "ECP cruce" como el estado (antes, alfabetico del XML).

### D-CU12. Fusiones presentadas en el saldo inicial: criterio, no error (2026-11-17)

En la revision del D-L9 aparecieron quiebres de continuidad del ECP (inicio del anio != cierre del anio anterior, en el PDF y en el XML) que no son errores: el fondo absorbio a otro y presento el patrimonio absorbido **en el saldo inicial** del anio de la fusion, en vez de como movimiento en la fecha de la fusion, sin reexpresar el comparativo. La tabla cuadra por dentro; la diferencia entre anios es el patrimonio del fondo absorbido, serie por serie, y la fusion esta revelada en notas.

- Un fondo-anio: fusion del primer trimestre, revelada en la Nota 1 (informacion general). Quiebre de varios millones, repartido en cuatro series; una serie sin cambio.
- Un fondo-anio: fusion de fin de anio. Una serie del absorbido, sin cuotas a la fecha de la fusion, se presenta con su saldo inicial y sus movimientos del anio "solo con el proposito de mostrar los movimientos" (nota al pie del ECP); las demas series del absorbido entran como aportes. Quiebre = el saldo inicial de esa serie.
- Un fondo-anio (caso conocido del 03d): fusion sumada al inicio.

Es un criterio discutible: fusiones bajo control comun (misma AGF) no estan en NIIF 3; lo usual es incorporar desde la fecha de la fusion o reexpresar el comparativo. Sumar al 1 de enero sin reexpresar deja el ECP sin empalme y, si la fusion es a mitad de anio, imputa al absorbente movimientos del absorbido anteriores a la fusion. Se registra como **criterio** con la evidencia, no como error.

**Implementacion.** `config.fusiones()` lee `verificacion/fusiones.csv` (rut, anio, fecha, absorbido, evidencia; fuera del repo porque identifica fondos, como los casos conocidos). En el 04c, un caso cuyas senales son todas de continuidad y cuyo fondo-anio esta en la lista pasa a tipo `criterio`, con la columna `evidencia`. Sin el archivo, esos quiebres quedan como error de continuidad. Agregar un fondo a la lista exige ver la nota en el PDF.

**Pendiente.** Detectarlo sin lista: con la capa de notas (texto completo del PDF), buscar "absorbio / fusion" en la nota de informacion general de los fondo-anio con quiebre de continuidad en PDF y XML.

### D-L10. Paginas con texto espaciado: palabras rearmadas desde los caracteres (2026-11-18)

**Origen.** Revision de lectura del 04c: en algunas plantillas el PDF posiciona cada caracter por separado y `extract_words` corta entre letras de una glosa y entre digitos de un mismo monto ("7 0 . 6 9 8"). El lector perdia montos y rotulos de esas paginas. `verificacion/diag_chars.py` mostro que los caracteres vienen bien posicionados y con los blancos explicitos: el problema era solo la agrupacion en palabras (caracteres de una misma palabra separados entre -1 y +0,7 pt; entre palabras, 1,6 pt o mas y con blanco).

**Decision.** En el 03a, una pagina es "espaciada" si al menos el 50% de sus palabras con letras tiene un solo caracter. En esas paginas las palabras se rearman desde `page.chars`: por linea (top +-3 pt), en orden de x, cortando en un blanco explicito o en un hueco mayor a 1,5 pt. La pagina queda marcada `rearmada`. `--espaciadas` rehace solo esas paginas en los caches existentes, sin volver a extraer el resto.

En el lector, la reparacion de digitos apilados (`reparar_apilados`) no se aplica a las paginas rearmadas: no traen apilados y la reparacion confundia sus digitos sueltos con los de esa plantilla.

**Verificacion.** Errores del 04c que aparecen o se van contra la foto `antes_espaciado` (`verificacion/cambios_04c.py`), revisados en el PDF. Los rotulos del ECP que aparecen al leer bien las paginas espaciadas (cinco fondo-anio) son el patron ya conocido: el renglon de aumento neto por transacciones imprime inicio + aportes - rescates. Confirmados en el PDF; dan dos filas por serie (transacciones y evolucion) y un caso `rotulo` por fondo-anio en el 04c.

### D-CU13. 04b: lineas derivadas del EFE y un nombre por AGF (2026-11-18)

**Lineas derivadas.** El 03e agrego al EFE el aumento neto y la evolucion del efectivo. El 04b no las tenia en su mapa de estados y fallaba con estado vacio; ahora son del EFE. Son **derivadas**: se mueven cada vez que se mueve operacion o financiamiento, asi que no deciden el subtipo. El subtipo se decide con las lineas no derivadas del caso (`base`), o con todas si el caso solo tiene derivadas. Sin esto, un error de una linea de flujo contaba como tres lineas y salia `error_total` en vez de `error_linea` o `reclasificacion_dc`.

`reclasificacion_dc` (EFE, una sola linea de flujo cambia y el saldo no) se extiende al caso en que la unica linea que cambia es el aumento neto.

**Un nombre por AGF.** `config.nombres_agf()` da un nombre por rut de AGF: el del ultimo anio cuyo nombre parece de AGF (ADMINISTRADORA, AGF, ASSET, FONDOS...), o el ultimo si ninguno. Hay envios con valores genericos en el campo del nombre y AGF que cambian de nombre entre anios (compras, fusiones); antes una misma AGF salia en varias filas de los resumenes por AGF del 04, el 04b y el 07, y sus casos se repartian entre ellas.

**Revision.** `herramientas/revisar.py` agrega el modo 04c: muestra los campos del caso y sus senales (`casos_unicos_senales.csv`).

### D-CU14. 03e: subtotal impreso sin cifra (omision del PDF) y montos negativos partidos (2026-11-18)

**Origen.** Revision del 04c: tres errores reales del PDF se perdian por el filtro de cero del 03e. Un 0 en el PDF donde el XML tiene monto se mandaba siempre a lectura, porque casi siempre es una columna o fila que el lector no leyo. Pero a veces el PDF imprime el subtotal en blanco o con "-".

**Decision.** Si en el mismo documento, columna y estado hay al menos dos lineas (`MIN_LEIDAS`) leidas con monto e iguales al XML, la columna se leyo bien y el 0 es un subtotal impreso sin cifra: `omision_pdf`, no lectura. Claves: (rut, anio, actual, estado) para el PDF t y (rut, anio+1, anterior, estado) para el comparativo del PDF t+1. En el 04b queda como `pdf/omision`, en el documento y la columna donde falta la cifra (aunque se detecte comparando con el anio siguiente).

**Resultado.** 15 subtotales sin cifra en 15 fondo-anio; 04b +15 casos `pdf/omision`. Verificados en el PDF:
- Dos fondo-anio: flujo neto de financiamiento sin cifra.
- Un fondo-anio: resultado antes de distribucion impreso "-" en el actual; distribucion "-" y resultado despues de distribucion 1.915.995 (los montos del renglon "antes" van en la segunda linea de su rotulo y los del "despues" en la primera).
- Un fondo-anio, falso negativo conocido del 03e, ahora se detecta.

**Falso positivo y reparacion del lector.** Un fondo-anio: un monto negativo que no cupo en la celda, "(10.865.439" en la linea de arriba y ")" sola en la linea del renglon. El lector descartaba ambas piezas y la regla tomaba el renglon como subtotal sin cifra. Se corrige en la lectura, no en la regla: `reparar_parentesis_partido` (`comun/reparar_palabras`) une un "(digitos" sin cierre con una ")" sola hasta 16 pt mas abajo y pegada a su borde derecho (+-6 pt), en la linea de la ")". Se aplica a todas las paginas, tambien a las rearmadas.

Efecto: ese fondo-anio cuadra; 03b -1 `probable_lectura` y -1 `revisar_linea_faltante`; 03d -3 `probable_lectura` en evolucion y -3 en suma de series, y un fondo-anio sale de `probable_error_pdf` (evolucion, anterior, dif 12.147): era lectura, los rescates "(28.652" partidos; con el monto la evolucion cuadra. Sin errores nuevos.

**Limites.** La regla depende de que la columna se haya leido bien en otras lineas del mismo estado. Un fondo-anio con subtotal en blanco en un renglon ubicado solo por glosa sigue como lectura.

### D-CU15. Muestra de precision de los errores del 04c y lo que corrigio (2026-11-19)

**Origen.** Las revisiones anteriores fueron dirigidas (diffs, casos raros, AGF puntuales): no habia una medida de cuanto creerle al conteo de errores. `verificacion/muestra_precision.py`: muestra aleatoria estratificada por tipo de error (semilla fija, minimo 5 por estrato, resto proporcional), 60 casos de 381, revisados en el PDF y el XML. Confirmado = el error existe en el documento que dice el tipo.

**Resultado de la muestra (antes de corregir).** Precision 69% (+-11) con el documento correcto; 73% contando todo error real.

| tipo | errores | muestra | confirmados | causa de lo no confirmado |
|---|---|---|---|---|
| error_PDF | 236 | 28 | 20 | 5 lectura, 3 presentacion |
| error_PDF+XML | 5 | 5 | 0 | las 5 son fusiones |
| error_PDF/XML | 14 | 6 | 0 | lectura o presentacion distinta PDF/XML |
| error_XML | 76 | 12 | 9 | 2 eran del PDF, 1 sin decidir |
| error_continuidad | 50 | 9 | 7 | 2 fondos en su primer anio |

Revisados despues: F54 2013 y F40 2020 eran errores del PDF (ECP con la distribucion reinvertida sin linea de reinversion; resultado impreso en el renglon de distribucion), no lectura; F55 2021 y F56 2017 si eran del XML (el PDF tenia ademas otro error, ver falsos negativos).

**Correcciones.**
- 04c: quiebre de continuidad en PDF y XML a la vez sin fusion registrada -> `posible_fusion` (revisar la nota), no error. Una diferencia PDF/XML de una linea sin ancla ni otra etapa -> `diferencia_pdf_xml`, no error.
- 07: identidades entre columnas (apertura actual = cierre anterior) no se evaluan en el primer anio del fondo (sin XML t-1 y cierre anterior en 0): 555 filas.
- Lector: monto con espacio antes de un grupo de miles ("46.755 .468", `reparar_miles_partido`); total corrido hasta 32 pt a la izquierda de su columna, solo con separador de miles (`TOL_CORRIDO`; sin separador tomaba el anio "2015"); en paginas sin montos de 3 digitos, la columna bajo el encabezado "Nota" no es columna de montos (notas entre parentesis en un fondo de primer periodo quedaban como actual y los montos como anterior).
- 03e: version atipica. Si una de las cuatro versiones esta a mas de 20 veces la dispersion de las otras tres, se clasifica como si las otras fueran iguales (dos errores a la vez, uno grande y uno chico). La diferencia se mide contra la otra version del mismo anio, no contra la mediana, para que el 04c la junte con las otras senales del mismo error.

**Efecto.** Errores 381 -> 354, sin errores nuevos salvo los falsos negativos recuperados. Precision estimada con la misma muestra ~87% (error_PDF ~88%, error_XML ~92%, continuidad 7/7): optimista, porque se corrigio sobre la muestra que la mide. La cifra que vale es la de una muestra nueva.

**Falsos negativos.** La precision no mide lo que se escapa. Revision de los 12 fondo-anio "otro" del 03e: 2 errores reales del PDF sin caso (un fondo-anio: EFE con 2,8 millones de diferencia, corregido al anio siguiente, y el XML t distinto en 610; otro), que motivaron la regla de version atipica.

**Medicion: flujos de cuotas ECP vs EFE (no es chequeo todavia).** `verificacion/medir_flujos_cuotas.py`, solo XML. Los aportes y rescates del EFE (caja) deberian salir de los del ECP (devengado) ajustados por rescates por pagar. 81,4% de los fondo-anio se explican con tres convenciones de presentacion: caja (EFE = ECP ajustado por rescates por pagar, 61%), devengado (EFE = ECP, 15%) y distribucion reinvertida en cuotas (aporte sin caja, 1%), mas canjes, fusiones e inmateriales. Lo que no cierra (~19%) se concentra en pocas AGF y puede ser otra convencion: no se lee como tasa de error. Senales para revision manual: ECP con rescates al doble del EFE (dos fondo-anio de 2011) y aportes del ECP muy por encima de lo cobrado (candidatos a fusion sin registrar).

**Pendiente.** Notas de las 5 posibles fusiones; PDF con solo notas sin estados (un fondo-anio) que el 03f no marca; separar en el 07 la continuidad de la coherencia interna del XML (hoy todo es `error_continuidad`); contar una sola vez las identidades repetidas entre etapas (03c y 07); muestra aleatoria nueva para la precision final.

### D-CU16. Referencias oficiales de la CMF, identidades del generador y precision final (2026-11-23)

**Referencias oficiales** (en `data/cmf-eeff/referencias/`, fuera del repo; enlaces en el README):
- Ficha tecnica e instructivo de la Circular 1997 (XML de fondos mutuos): cifras en miles de la moneda funcional sin decimales; el atributo `Nota` es el numero de la nota asociada (en general solo en el periodo actual); el XML trae el numero de la ultima nota informada y si el EFE es directo o indirecto. No publica reglas de cuadre ni de validacion.
- Planilla generadora del XML: los totales estan protegidos y calculados por formula. De ahi salen las identidades oficiales (`identidades_oficiales.csv`), el signo esperado de cada linea (`signos_oficiales.csv`) y los codigos del modelo (`codigos_oficiales.csv`).
- Esquema XSD: `CodigoCuenta` es texto libre (no hay catalogo de codigos), `Serie` de 5 caracteres como maximo, `Nota` entera.
- Respuesta de la CMF a una consulta del autor (noviembre de 2026): "no existe" un procedimiento de verificacion de correspondencia entre las cifras del XML y las del PDF de un mismo envio en la entrada de los archivos. Es el hueco que cubre este proyecto.

**Identidades oficiales en el 07.** Se agregaron las 8 identidades del generador que faltaban: la cadena del ERI (utilidad antes + impuesto = despues; resultado antes de distribucion = utilidad despues de impuesto; resultado despues = antes + distribucion), el ECP (resultado despues = antes + distribucion en efectivo + en cuotas) y el EFE indirecto (subtotal de ajustes, subtotal de variaciones, flujo de operacion, financiamiento). Se evaluaron en los 4.512 XML (las del EFE indirecto en sus 76) y no fallan nunca: el XML es coherente por construccion con las formulas de la planilla. Sus errores internos estan donde la planilla no controla: la columna comparativa del ESF y los cruces entre estados. La coherencia aritmetica del XML no garantiza que diga lo mismo que el PDF.

El modelo oficial confirma dos lecturas de la revision: el cierre del ECP es inicio + transacciones + resultado despues de distribucion, sin linea de reinversion (la distribucion pagada en cuotas vuelve como aporte); y el EFE directo no tiene linea de distribuciones pagadas (van en "Otros" del financiamiento).

**Correcciones de esta ronda.** Fusiones registradas con su nota (cinco fondo-anio): pasan de `posible_fusion` a `criterio`. Un caso solo del 07 con identidades por columna (sumas, activo - pasivo, cruces) es `error_XML`; `error_continuidad` queda para la apertura contra el cierre anterior (16 casos cambian de nombre). Errores: 354 -> 349.

**Precision final.** Muestra aleatoria nueva (semilla 20261120), estratificada, 60 casos, revisada despues de todas las correcciones y sin corregir nada sobre ella.

| tipo | errores | muestra | confirmados | precision | IC 95% |
|---|---|---|---|---|---|
| error_PDF | 233 | 36 | 34 | 94% | 82-98% |
| error_XML | 91 | 16 | 14 | 88% | 64-97% |
| error_continuidad | 25 | 8 | 8 | 100% | 68-100% |
| **total** | **349** | **60** | | **93% (+-6)** | ~325 confirmados |

Primera pasada: 88% (+-8). La cifra final sale de una revision de consistencia de 7 veredictos, sin volver a mirar el resto: el mismo caso con el mismo veredicto que en la primera muestra (2), notas que describian un error del documento marcadas como "otro" o con el documento equivocado (3), y una suma verificada en el PDF (1) y una nota completada (1). Se declaran las dos cifras.

Lo mas frecuente es un subtotal digitado mal con las lineas correctas. Lo no confirmado son diferencias de presentacion entre PDF y XML sin un documento demostrablemente malo (una linea presentada en uno y no en el otro, montos de 2 a 10 en miles de dolares).

**Hallazgos de documento (fuera del conteo por linea).** PDF ilegibles (dos fondo-anio), PDF con solo la opinion del auditor (dos) y 15 PDF escaneados sin OCR (lotes de 2012 y 2015) que no se verifican. La escalera (`perfil_estado`) los deja con documento = no y el resto no evaluable.

**Mediciones (no cambian casos todavia).**
- Fila desplazada (`medir_filas_desplazadas.py`): subtotales impresos un renglon mas abajo. Un fondo con la misma plantilla corrida tres anios seguidos (un fondo): un error recurrente se ve como criterio (el PDF t y el comparativo del t+1 coinciden entre si y difieren del XML). Pendiente: regla en el 04b que lo junte en un caso `pdf/fila_desplazada` y le gane a criterio.
- Conformidad del XML (`medir_conformidad_xml.py`): codigos fuera del modelo, series de mas de 5 caracteres, notas no enteras. Una serie informada con el codigo de otra (un fondo-anio: dos series "G") rompe los cruces por serie: hay que detectar (archivo, contexto, codigo, serie) repetidos.
- Notas (`piloto_notas.py`, 50 PDF): el texto completo se extrae en 0,1-0,2 s por PDF; 96% de las referencias a notas calzan con el titulo de la nota; un documento con todas las referencias corridas en uno, en el PDF y copiado al XML (un fondo-anio).

**Pendiente para despues de v1.** Regla de fila desplazada; series repetidas en el parser; capa de notas (referencias, ultima nota informada, informacion estadistica por serie = cierre del ECP); cartola diaria como tercera fuente; signos contra el modelo (medir primero).

### D-CU17. Localizacion: cual cifra esta mala cuando un subtotal del PDF no suma (2026-11-24)

**Problema.** El 03b detecta que un subtotal del PDF no es la suma de sus lineas, pero no dice cual cifra esta mala: el subtotal impreso, una linea, o la lectura. Los veredictos manuales razonaban cada caso desde cero y salieron inconsistentes entre muestras (cuatro veredictos de la primera muestra).

**Protocolo** (footing, cross-footing y amarre entre estados, el procedimiento de auditoria), en el 03g (`localizacion.csv`):
1. Suma interna: d = subtotal impreso - suma de sus lineas.
2. Propagacion: el nivel superior (subtotales del EFE -> aumento neto -> evolucion del efectivo -> efectivo del ESF; total activo/pasivo -> activo neto; ingresos/gastos -> utilidad) cierra con el impreso o con la suma interna. Con la suma interna, el subtotal impreso es el malo (`error_subtotal`); con el impreso, una linea (`error_linea`); con ninguno, doble falla (`revisar`).
3. Ancla del EFE: la evolucion del efectivo suma y el saldo final es el efectivo del ESF. Solo un ancla que pasa su propia suma confirma la cadena.
4. Firmas, antes que el error del emisor: redondeo (2 en miles de pesos, 1 en dolares), subtotal con el signo invertido (el 03b compara en valor absoluto), lectura OCR (del 03b), arrastre de un subtotal hijo, fila desplazada (el impreso es otro renglon de la pagina, igualdad exacta), inversion de signo de una linea (2|v| = |d|) y omision de lectura (un renglon de monto |d|); estas tres con montos >= 100.
Marcas: un solo digito distinto entre impreso y suma; la misma cifra impresa en el PDF de t y en el comparativo del PDF de t+1 (`repite_t1`: la escribio el emisor).

El marco general es la localizacion de errores de Fellegi-Holt (1976): el minimo de cifras a cambiar para que se cumplan todas las reglas. El arbol es su version simple; si deja muchos `revisar`, la busqueda minima es el paso siguiente.

**Validacion.**
- Dos casos verificados en el PDF con la cadena completa: un subtotal impreso con 10 de mas que el aumento neto y el saldo final no usan (`error_subtotal`), y una linea impresa con 5.478 de diferencia, con el subtotal correcto segun el aumento neto y el efectivo del ESF (`error_linea`; antes se habia leido como subtotal malo).
- Contra los 98 veredictos de las muestras: 34 casos tienen un subtotal que no suma; todos los errores confirmados caen en error de subtotal, de linea, fila desplazada o arrastre, salvo uno en inversion de signo. 64 no tienen falla de suma (la mayoria de los errores del XML): el arbol localiza dentro del PDF, no valida el XML.
- Contra el 04c: de 27 subtotales con un solo digito distinto y la cadena cerrando con la suma interna, 19 ya eran error_PDF; 3 son errores reales inmateriales (10 a 40 sobre millones; uno repetido en t y t+1) que quedan como inmateriales; 2 son redondeo; 2 de 2 en dolares quedan como en el 03b.

**Regla nueva en el 04c.** El 03b llamaba lectura a un subtotal que difiere de la suma de sus lineas cuando el XML trae la suma. Si ademas la cadena y el ancla cierran con la suma interna y el impreso difiere en un solo digito (o se repite en t+1) en una pagina de texto, es un error del emisor: la lectura de texto falla por estructura (miles partidos, columnas), no cambiando un digito. Cambia 1 caso, verificado en el PDF (un flujo de operacion con un digito distinto). Errores: 349 -> 350.

**Sumas sin caso.** De 648 subtotales que no suman en el PDF, 470 no forman caso y el arbol explica por que: lectura OCR (265), signo del subtotal (42), redondeo, e inmateriales. No hay un hueco sistematico entre el 03b y el 04c.

**Evidencia en el caso.** El 04c agrega a cada caso `localizacion`, `repite_t1` y `evidencia_loc` (impreso, suma, como cierra el padre, ancla, XML); `revisar.py` la muestra. No cambia tipos ni conteos.

**Documento.** En las carpetas con varios PDF (estados financieros, dictamen y declaracion) el pipeline toma siempre los estados financieros con notas. Los PDF con solo la opinion del auditor son lo que subio la AGF, no un error de seleccion.

**Pendiente.** Paso 4 del protocolo (linea por linea contra el XML y el comparativo t+1, para separar linea mal impresa de linea mal leida); ECP en el arbol (via 03d); Fellegi-Holt si `revisar` crece; tipo de opinion del dictamen como variable.

### D-CU18. Precision final de los errores del 04c (2026-11-24)

**Diseno.** Tres muestras aleatorias, estratificadas por tipo, sobre el conteo de su momento. La precision se mide como "el error esta en el documento que dice el tipo" (error_PDF confirmado en el PDF, error_XML en el XML; continuidad acepta cualquiera de los dos). Un caso revisado que sigue existiendo hoy con el mismo tipo conserva su veredicto; los que se fueron (corregidos o reclasificados) no cuentan. Estimador estratificado con los tamanos de hoy.

**Tercera muestra (semilla 20261124): la cifra sin sesgo.** 25 casos nuevos (10 error_PDF, 15 error_XML, cargada al XML que era el estrato mas incierto), revisados en una sola pasada con la localizacion del 03g a la vista y sin volver sobre ningun veredicto.

| tipo | revisados | confirmados | IC 95% (Wilson) |
|---|---|---|---|
| error_PDF | 10 | 10 | 72-100% |
| error_XML | 15 | 15 | 80-100% |
| total | 25 | 25 | 87-100% |

**Las tres muestras juntas** (122 casos que siguen siendo errores hoy, de 139 revisados):

| tipo | errores | revisados | confirmados | precision | IC 95% |
|---|---|---|---|---|---|
| error_PDF | 234 | 68 | 66 | 97% | 90-99% |
| error_XML | 91 | 41 | 39 | 95% | 84-99% |
| error_continuidad | 25 | 13 | 13 | 100% | 77-100% |
| **total** | **350** | **122** | | **96,8% (+-2,6)** | ~339 confirmados |

Error real en algun documento (sea o no el que dice el tipo): 97,4%.

**Lo que se declara junto con la cifra.**
- En las muestras 1 y 2 se volvieron a mirar casos no confirmados (nunca los confirmados), lo que solo puede subir la cifra. Los veredictos que cambiaron se cambiaron por una suma verificada en el PDF (tres casos), con el protocolo de D-CU17. Sin esos cambios la combinada es 94,2% (PDF 94%, XML 93%). La tercera muestra, sin repaso, da 25 de 25.
- El limite inferior del XML (84%) es ancho: 41 casos revisados.
- No confirmados: 2 del PDF y 2 del XML son diferencias de presentacion entre PDF y XML sin un documento demostrablemente malo (una linea en uno y no en el otro, montos chicos) o criterio de distribucion; 1 error_XML esta en el PDF (un caso).

**Conteo (no precision).** La revision muestra errores de origen contados mas de una vez: el mismo problema en dos celdas del mismo documento (un ESF comparativo completo mal), un descuadre arrastrado por varios anios (un ECP por serie), o un error del PDF heredado por el XML. Son errores reales (la precision no cambia), pero el conteo por celda sobrestima los errores de origen. Pendiente: agrupar por causa (con la fila desplazada recurrente de D-CU16).

### D-CU19. Motor de reglas (v2): catalogo, hechos y dos lecturas independientes del PDF (2026-11-25)

**Arquitectura.** Las reglas contables pasan a ser datos y no codigo:
- `catalogo/fm/reglas.csv` y `conceptos.csv`: 26 reglas activas (20 del generador oficial de la CMF, 3 cruces entre estados y 3 de continuidad) y los 88 codigos del modelo con estado, orden, clave corta, signo oficial y glosa. `catalogo/extraer_oficial.py` los saca de la planilla generadora (cifrada con la clave de solo lectura de Excel; se guarda como .xlsx) y las pruebas comparan el catalogo contra esa extraccion. Dos reglas oficiales del ECP (distribucion = efectivo + cuotas; despues = antes + distribucion) quedan inactivas hasta medirlas.
- `motor/hechos.py`: una tabla larga por documento (`hechos_xml.parquet`, 1.078.117 cifras del ultimo envio; `hechos_pdf.parquet`, 438.862 cifras de los renglones con codigo del lector).
- `motor/reglas.py`: evalua las reglas del catalogo por columna, entre columnas, o sobre cifras sueltas (`evaluar`).
El 07, el 03b (subtotales) y el 03c (identidades) leen las reglas del catalogo; cada migracion se verifico identica a la anterior (prueba de equivalencia y diff contra la foto sin cambios).

**Hallazgos de la planilla oficial.** El EFE indirecto no tiene formula para el aumento neto (se digita): la regla operacion + financiamiento = aumento es del proyecto. El codigo del saldo final del EFE indirecto viene con un espacio al final en la propia planilla: es el origen de los 76 XML con ese espacio (hallazgo 4 del README).

**Medicion: reglas sobre los hechos del PDF contra el 03b y el 03c.** El motor toma el mismo subtotal impreso en el 100% de los casos. Acuerdo con el 03c: 99,99% (26.171 identidades) usando el signo oficial en las partes (el PDF imprime signos de presentacion: gastos sin parentesis). Acuerdo con el 03b: 99,45% (70.588 subtotales). Los desacuerdos tienen dos causas independientes: el 03b suma por POSICION y falla cuando el corte del bloque se equivoca (un numero de nota, el titulo, el bloque vecino); el motor suma por CODIGO y falla cuando el emparejador no asigno el codigo (293 casos). En una muestra de 12 de los 89 donde el 03b no cuadra y el motor si, ninguno era una linea real que el motor dejara fuera: 5 eran sumas de mas del 03b, 4 una linea con el signo invertido (lectura o formato) y 3 el signo del subtotal. Consecuencia para el lector: dos lecturas independientes; si alguna cuadra no es error, si ninguna cuadra es candidato y va al arbol del 03g.

**Regla 1 (03c): el resultado con el signo invertido es error del PDF.** Si todos los terminos de una identidad son iguales al XML en valor absoluto, el XML cuadra y el total (utilidad, activo neto) tiene el signo contrario al XML, el PDF informa el resultado al reves. Antes quedaba como `revisar_signo` (fuera del conteo). Verificado 2 de 2: dos ERI, con el resultado correcto en el ECP del mismo PDF y corregidos al anio siguiente.

**Regla 2 (04c): la suma por codigo baja lecturas del 03b.** Si la suma por codigo con el SIGNO IMPRESO cuadra con el mismo subtotal impreso que leyo el 03b, la senal del 03b baja a lectura; si el error es real lo ven otras etapas y el caso se mantiene (un EFE corregido al anio siguiente). Solo con el signo impreso: con el signo oficial tambien "cuadraria" un saldo inicial negativo mal impreso (un error confirmado de D-CU16), que es una cifra mala y no presentacion. Cambia 1 caso (un total de ingresos que si suma).

**Efecto.** Errores 350 -> 351 (+2 regla 1, -1 regla 2); fondo-anio con error 281 -> 283 (6,3%); celdas con error 298 -> 299 (1,68%); los grupos de AGF no cambian.

**Resguardo.** Un error de programacion en la regla 1 (una variable que pisaba el diccionario de subtotales) hizo que el 03c evaluara 1 fondo-anio de 4.400; la cadena siguio y el 04 se cayo al final. El 03b, el 03c y el 03d se autochequean: si evaluan menos del 90% de su universo se detienen antes de escribir sus salidas (`comun/autochequeo.py`). La foto de comparacion cubre ahora tambien el 07, el 03g, el 04d y las cifras de portada.

**Pendiente.** Lector con estructura (que renglones forman cada subtotal) para pasar el 03b al motor con las dos lecturas; regla de error de origen (un error arrastrado cuenta una vez); observaciones de formato (parentesis sin pareja) como categoria propia.

### D-CU20. Emparejador sin el XML como arbitro (E7) (2026-11-25)

**Cambio.** Hasta v1 el emparejador asignaba a cada renglon del PDF el codigo del XML cuyo MONTO calzaba: el XML era arbitro de lo que decia el PDF. Un XML con dos cuentas cruzadas quedaba invisible (el renglon tomaba el codigo de la otra cuenta y "coincidia"). En v2 la glosa decide entre los codigos del catalogo (vocabulario de `conceptos.csv`, un concepto por renglon via `canon`); el XML solo desempata glosas de igual puntaje y queda como TESTIGO: si todos los montos de un renglon son los de otra cuenta del XML, se marca (`monto_de`; `monto_de_vecino` si es la cuenta del renglon de al lado sin montos). La salida usa el codigo canonico y guarda el sinonimo de la plantilla en `codigo_plantilla`.

**Reglas nuevas.** Por posicion: un renglon sin codigo toma la unica cuenta que falta entre sus vecinos en el orden de la plantilla (parecido >= 0,6; filtro por metodo directo/indirecto del EFE; los titulos terminados en ":" y las glosas con forma de total solo toman totales). Resguardos: paginas nucleo (no notas), paginas repetidas (el mismo estado impreso dos veces) y texto duplicado. Glosario con `puntaje` (0,95 para las variantes "corriente" de total activo/pasivo; exclusiones como "activo neto" en total activo).

**Casos que lo motivaron.** un fondo (su unico total era "Total activo corriente"), un fondo (EFE impreso dos veces; regla de empate que asignaba el mismo codigo dos veces), un fondo (titulo con montos que tomaba dividendos), notas en 2011 y 2017 (asignaciones sueltas por posicion).

**Consecuencia: cruces de v1 que eran del emparejador.** Tres "cruces del XML" anotados en la revision de v1 (tres fondo-anio) no existen en los datos: XML y PDF coinciden cifra por cifra, tambien en el comparativo del anio siguiente. Eran lecturas del emparejador de v1 (rotulo "despues" impreso dos veces; "Total activo neto" tomado como total activo). Queda el rotulo repetido como presentacion.

### D-CU21. Formato de presentacion contra el modelo CMF (03h) y la glosa contradictoria del modelo (2026-11-26)

**Categoria propia.** Un hallazgo de formato no cambia ninguna cifra: dice como se presento. El 03h lo mide por renglon (`formato.csv`), por fondo-anio (`formato_fondo.csv`, con la adherencia: parecido medio 0-1 de cada glosa con la oficial de su cuenta) y por AGF y anio (`formato_agf.csv`). Tipos: parentesis, miles, decimal, signo_modelo, signo_mixto, rotulo_otra_cuenta, redaccion_ambigua, monto_desalineado (y por columna), monto_sin_glosa, intercambio, monto_cruzado, titulo_otro_estado, pagina_repetida, glosa_desactualizada, glosa_contradictoria. IFRS (NIC 1 / NIC 7) queda como contraste posterior.

**Decisiones de medicion.** El "(+)" del modelo dice como suma la cuenta, no que no pueda ser negativa: el primer `signo_modelo` marcaba 94% de los fondo-anio. Queda para el ESF (todo (+)) y, en ERI y EFE, `signo_mixto`: en el mismo estado unas cuentas (-) impresas negativas y otras positivas, la minoria es hallazgo; si todas van positivas es la convencion de la AGF (`sin_signo`). Rotulo de otra cuenta solo si la glosa es casi la oficial de la otra cuenta (>= 0,85) Y dice la palabra que la distingue ("antes"/"despues", "financiamiento"/"operacion"); si no, `redaccion_ambigua` (glosas cortadas que sirven a las dos).

**La glosa contradictoria esta en el propio modelo.** La glosa oficial de `OtrosIngresosDeOperacion` es "Otros ingresos de operacion pagados (+)": un ingreso "pagado" no deja ver si es cobro o pago (NIC 7.18(a) pide cobros y pagos brutos por separado). Es la unica del modelo que mezcla direcciones. La copian 1.016 de 3.680 fondo-anio que imprimen la cuenta (27,6%), en 11 de 26 AGF. Es un hallazgo del MODELO (una fila en la portada), no un caso por cada fondo-anio que la copia. La redaccion propia contradictoria si es caso de la AGF (`inconsistencia_presentacion`): "Otros gastos de operacion percibidos" (una AGF). Regla: sustantivo de una direccion con participio de la otra; "pagos de capital (cupones) ... recibidos" no es contradiccion (el pago lo hace el emisor): "pagos", dividendos e intereses no tienen direccion propia.

**Efecto en el 03j.** Un cruce de montos en una cuenta con glosa contradictoria (en t o en el anio vecino que sirve de testigo) no es error del XML: el cruce es efecto de la glosa (un fondo-anio: el XML de 2017 y el de 2018 eligen cuentas distintas para la misma cifra porque el PDF la llama "otros ingresos ... pagados"; revision: las glosas no sirven para decidir).

### D-CU22. Testigo externo: el envio diario de la AGF a la CMF (03i) (2026-11-25)

**Fuente.** La cartola diaria por fondo de la CMF (lo que cada AGF informa a diario: valor cuota, cuotas, patrimonio por serie, participes, remuneraciones y el activo total del fondo), bajada a mano al 31-dic de cada anio (tiene captcha). No la encontramos en la API publica de la CMF. Se compara contra el ESF: activo neto (suma del patrimonio de las series) y total activo; ademas el cierre del ECP por serie y la coherencia cuotas x valor cuota. La escala (pesos vs miles) se deduce por fondo-anio como potencia de 10.

**Uso como arbitro (solo activo neto, salvo XML).** Si el envio coincide con uno de los dos documentos y no con el otro, dice de que lado esta el error:
- XML distinto del PDF y del envio -> error del XML (un fondo-anio, confirmado).
- PDF distinto, activo neto, por menos de 1% -> error del PDF (un fondo-anio, confirmado). Con 1% o mas, o el PDF en 0, es lectura nuestra (2011: ESF de tres columnas).
- PDF distinto en el total activo -> revisar: dos PDF de 2011 no traen los estados (solo notas) y se leyo el total de la cartera de una nota; ademas el total activo del envio no siempre es el de los EEFF (definicion).
- PDF = XML y distinto del envio (activo neto) -> `difiere_envio_diario` (16 fondo-anio): ajuste posterior al cierre o error en uno de los dos lados (un fondo-anio: los EEFF informan como activo neto el activo total del envio; la diferencia son los pasivos del envio).

**Pendiente.** Las 113 series con 1% o mas de diferencia y los otros 15 `difiere_envio_diario`.

### D-CU23. Cruces de cuentas (03j), monto en otra linea y error de origen (04e) (2026-11-26)

**Cruces (03j).** Una cifra del PDF que no es la de su cuenta en el XML y si la de UNA otra cuenta del mismo estado y columna (> 10; no linea contra total; no montos corridos). El cruce espejo del 04 no lo ve (las dos cifras estan en los dos documentos). De que lado esta lo dicen los documentos del anio vecino (comparativo de t+1 para el actual, cierre de t-1 para el anterior) y las identidades:
- XML: el PDF de t y los dos documentos del anio vecino ponen la cifra en a; el XML de t es el unico distinto -> error del XML (bajo la materialidad, inmaterial).
- PDF: el PDF del anio vecino la pone donde el XML de t -> presentacion (`cruce_pdf`).
- persistente: cada documento igual a si mismo en el anio vecino: la glosa del PDF y la cuenta del XML difieren de forma estable -> presentacion (`cruce_persistente`; un fondo, confirmado; o el glosario).
- La identidad solo vota por el XML (con la lectura del PDF fallan menos reglas). Que fallen mas no dice nada en un cruce de un solo lado: la primera version votaba "PDF" en 524 de 567 filas por eso.
Resultado: 831 cruces en 712 celdas; lado XML 144 celdas -> 114 casos de error del XML que solo ve el 03j. Revision de 5: tres confirmados, uno el XML siguio un desfase visual del PDF (nota "05-07-30" partida), uno indeterminado (glosas; ver D-CU21). un caso de la revision de v1 sale del lado XML. Precision del estrato: muestra v2.

**Monto en otra linea (error de ubicacion).** Revision 2026-11-26: un monto impreso en la linea de otra cuenta es error del PDF aunque la cifra este bien y los totales cuadren: dos lineas del estado informan un monto que no es el suyo. Subtipo `ubicacion` en `casos_unicos.csv`, separado de las cifras mal calculadas; la glosa de otra cuenta con su monto correcto, el titulo de otro estado y el formato siguen siendo presentacion. Formas: desalineado completo (un fondo) y en una columna: la celda de la cuenta vacia y su monto (el del XML) en el renglon vecino (dos fondo-anio, confirmados). 16 casos. Dos resguardos aprendidos:
- El guion (0) cuenta como celda vacia SOLO entre una linea y un subtotal/total. Entre dos lineas, con una en guion, un monto corrido y dos cuentas cruzadas se ven igual: la primera version convirtio en error del PDF unos 300 cruces que el 03j daba al XML (entre ellos dos confirmados del XML).
- Un total que el XML trae en 0 con su cifra en una linea no es del PDF (un fondo-anio: total activo 0 en el XML y el total en otros activos).
Pendiente: el patron del EFE "saldo inicial en blanco y su monto en diferencias de cambio" (cuatro fondos): puede ser plantilla o el lector (glosa de dos lineas).
Monto sin glosa (presentacion): renglon con montos y sin texto que el total suma (7; uno).

**Error de origen (04e).** Un error impreso una vez reaparece en otras celdas con la misma diferencia (el subtotal que lo arrastra, el XML que lo copio, el comparativo del anio siguiente, la continuidad). Se unen casos de celdas distintas con la misma |dif| (+-2; dentro del mismo documento y columna, +-0,5%: la cadena de subtotales suma redondeos) por cuatro vias: PDF->XML, t->t+1, dentro del documento y entre documentos. Cada grupo conexo es un error de origen; el origen es el caso mas temprano (anio, comparativo antes que actual, PDF antes que XML, linea antes que total y, entre subtotales, el componente antes que el agregado: un EFE financiamiento -> aumento neto). Solo diferencias > 10.

**Cifras al 2026-11-26 (antes de la muestra v2).** Errores 476 (error_PDF 251, de ellos 16 de ubicacion; error_XML 202, de ellos 114 solo del 03j; continuidad 23); errores de origen 443 (33 con efectos); fondo-anio con error 397 (8,8%); celdas con error 2,35%. Desde v1 (351 errores, 1,68%) la suba viene casi entera de los cruces del XML que v1 no podia ver.

### D-CU20. Emparejador sin el XML como arbitro (E7) (2026-11-25)

**Cambio.** Hasta v1 el emparejador asignaba a cada renglon del PDF el codigo del XML cuyo MONTO calzaba: el XML era arbitro de lo que decia el PDF. Un XML con dos cuentas cruzadas quedaba invisible (el renglon tomaba el codigo de la otra cuenta y "coincidia"). En v2 la glosa decide entre los codigos del catalogo (vocabulario de `conceptos.csv`, un concepto por renglon via `canon`); el XML solo desempata glosas de igual puntaje y queda como TESTIGO: si todos los montos de un renglon son los de otra cuenta del XML, se marca (`monto_de`; `monto_de_vecino` si es la cuenta del renglon de al lado sin montos). La salida usa el codigo canonico y guarda el sinonimo de la plantilla en `codigo_plantilla`.

**Reglas nuevas.** Por posicion: un renglon sin codigo toma la unica cuenta que falta entre sus vecinos en el orden de la plantilla (parecido >= 0,6; filtro por metodo directo/indirecto del EFE; los titulos terminados en ":" y las glosas con forma de total solo toman totales). Resguardos: paginas nucleo (no notas), paginas repetidas (el mismo estado impreso dos veces) y texto duplicado. Glosario con `puntaje` (0,95 para las variantes "corriente" de total activo/pasivo; exclusiones como "activo neto" en total activo).

**Casos que lo motivaron.** un fondo (su unico total era "Total activo corriente"), un fondo (EFE impreso dos veces; regla de empate que asignaba el mismo codigo dos veces), un fondo (titulo con montos que tomaba dividendos), notas en 2011 y 2017 (asignaciones sueltas por posicion).

**Consecuencia: cruces de v1 que eran del emparejador.** Tres "cruces del XML" anotados en la revision de v1 (tres fondo-anio) no existen en los datos: XML y PDF coinciden cifra por cifra, tambien en el comparativo del anio siguiente. Eran lecturas del emparejador de v1 (rotulo "despues" impreso dos veces; "Total activo neto" tomado como total activo). Queda el rotulo repetido como presentacion.

### D-CU21. Formato de presentacion contra el modelo CMF (03h) y la glosa contradictoria del modelo (2026-11-26)

**Categoria propia.** Un hallazgo de formato no cambia ninguna cifra: dice como se presento. El 03h lo mide por renglon (`formato.csv`), por fondo-anio (`formato_fondo.csv`, con la adherencia: parecido medio 0-1 de cada glosa con la oficial de su cuenta) y por AGF y anio (`formato_agf.csv`). Tipos: parentesis, miles, decimal, signo_modelo, signo_mixto, rotulo_otra_cuenta, redaccion_ambigua, monto_desalineado (y por columna), monto_sin_glosa, intercambio, monto_cruzado, titulo_otro_estado, pagina_repetida, glosa_desactualizada, glosa_contradictoria. IFRS (NIC 1 / NIC 7) queda como contraste posterior.

**Decisiones de medicion.** El "(+)" del modelo dice como suma la cuenta, no que no pueda ser negativa: el primer `signo_modelo` marcaba 94% de los fondo-anio. Queda para el ESF (todo (+)) y, en ERI y EFE, `signo_mixto`: en el mismo estado unas cuentas (-) impresas negativas y otras positivas, la minoria es hallazgo; si todas van positivas es la convencion de la AGF (`sin_signo`). Rotulo de otra cuenta solo si la glosa es casi la oficial de la otra cuenta (>= 0,85) Y dice la palabra que la distingue ("antes"/"despues", "financiamiento"/"operacion"); si no, `redaccion_ambigua` (glosas cortadas que sirven a las dos).

**La glosa contradictoria esta en el propio modelo.** La glosa oficial de `OtrosIngresosDeOperacion` es "Otros ingresos de operacion pagados (+)": un ingreso "pagado" no deja ver si es cobro o pago (NIC 7.18(a) pide cobros y pagos brutos por separado). Es la unica del modelo que mezcla direcciones. La copian 1.016 de 3.680 fondo-anio que imprimen la cuenta (27,6%), en 11 de 26 AGF. Es un hallazgo del MODELO (una fila en la portada), no un caso por cada fondo-anio que la copia. La redaccion propia contradictoria si es caso de la AGF (`inconsistencia_presentacion`): "Otros gastos de operacion percibidos" (una AGF). Regla: sustantivo de una direccion con participio de la otra; "pagos de capital (cupones) ... recibidos" no es contradiccion (el pago lo hace el emisor): "pagos", dividendos e intereses no tienen direccion propia.

**Efecto en el 03j.** Un cruce de montos en una cuenta con glosa contradictoria (en t o en el anio vecino que sirve de testigo) no es error del XML: el cruce es efecto de la glosa (un fondo-anio: el XML de 2017 y el de 2018 eligen cuentas distintas para la misma cifra porque el PDF la llama "otros ingresos ... pagados"; revision: las glosas no sirven para decidir).

### D-CU22. Testigo externo: el envio diario de la AGF a la CMF (03i) (2026-11-25)

**Fuente.** La cartola diaria por fondo de la CMF (lo que cada AGF informa a diario: valor cuota, cuotas, patrimonio por serie, participes, remuneraciones y el activo total del fondo), bajada a mano al 31-dic de cada anio (tiene captcha). No la encontramos en la API publica de la CMF. Se compara contra el ESF: activo neto (suma del patrimonio de las series) y total activo; ademas el cierre del ECP por serie y la coherencia cuotas x valor cuota. La escala (pesos vs miles) se deduce por fondo-anio como potencia de 10.

**Uso como arbitro (solo activo neto, salvo XML).** Si el envio coincide con uno de los dos documentos y no con el otro, dice de que lado esta el error:
- XML distinto del PDF y del envio -> error del XML (un fondo-anio, confirmado).
- PDF distinto, activo neto, por menos de 1% -> error del PDF (un fondo-anio, confirmado). Con 1% o mas, o el PDF en 0, es lectura nuestra (2011: ESF de tres columnas).
- PDF distinto en el total activo -> revisar: dos PDF de 2011 no traen los estados (solo notas) y se leyo el total de la cartera de una nota; ademas el total activo del envio no siempre es el de los EEFF (definicion).
- PDF = XML y distinto del envio (activo neto) -> `difiere_envio_diario` (16 fondo-anio): ajuste posterior al cierre o error en uno de los dos lados (un fondo-anio: los EEFF informan como activo neto el activo total del envio; la diferencia son los pasivos del envio).

**Pendiente.** Las 113 series con 1% o mas de diferencia y los otros 15 `difiere_envio_diario`.

### D-CU23. Cruces de cuentas (03j), monto en otra linea y error de origen (04e) (2026-11-26)

**Cruces (03j).** Una cifra del PDF que no es la de su cuenta en el XML y si la de UNA otra cuenta del mismo estado y columna (> 10; no linea contra total; no montos corridos). El cruce espejo del 04 no lo ve (las dos cifras estan en los dos documentos). De que lado esta lo dicen los documentos del anio vecino (comparativo de t+1 para el actual, cierre de t-1 para el anterior) y las identidades:
- XML: el PDF de t y los dos documentos del anio vecino ponen la cifra en a; el XML de t es el unico distinto -> error del XML (bajo la materialidad, inmaterial).
- PDF: el PDF del anio vecino la pone donde el XML de t -> presentacion (`cruce_pdf`).
- persistente: cada documento igual a si mismo en el anio vecino: la glosa del PDF y la cuenta del XML difieren de forma estable -> presentacion (`cruce_persistente`; un fondo, confirmado; o el glosario).
- La identidad solo vota por el XML (con la lectura del PDF fallan menos reglas). Que fallen mas no dice nada en un cruce de un solo lado: la primera version votaba "PDF" en 524 de 567 filas por eso.
Resultado: 831 cruces en 712 celdas; lado XML 144 celdas -> 114 casos de error del XML que solo ve el 03j. Revision de 5: tres confirmados, uno el XML siguio un desfase visual del PDF (nota "05-07-30" partida), uno indeterminado (glosas; ver D-CU21). un caso de la revision de v1 sale del lado XML. Precision del estrato en la muestra v2: 25 de 25 (IC 95% 87-100%).

**Monto en otra linea (error de ubicacion).** Revision 2026-11-26: un monto impreso en la linea de otra cuenta es error del PDF aunque la cifra este bien y los totales cuadren: dos lineas del estado informan un monto que no es el suyo. Subtipo `ubicacion` en `casos_unicos.csv`, separado de las cifras mal calculadas; la glosa de otra cuenta con su monto correcto, el titulo de otro estado y el formato siguen siendo presentacion. Formas: desalineado completo (un fondo) y en una columna: la celda de la cuenta vacia y su monto (el del XML) en el renglon vecino (dos fondo-anio, confirmados). 16 casos. Dos resguardos aprendidos:
- El guion (0) cuenta como celda vacia SOLO entre una linea y un subtotal/total. Entre dos lineas, con una en guion, un monto corrido y dos cuentas cruzadas se ven igual: la primera version convirtio en error del PDF unos 300 cruces que el 03j daba al XML (entre ellos dos confirmados del XML).
- Un total que el XML trae en 0 con su cifra en una linea no es del PDF (un fondo-anio: total activo 0 en el XML y el total en otros activos).
Patron del EFE "saldo inicial con guion y su monto en diferencias de cambio" (cuatro fondo-anio): confirmado en el PDF (uno: saldo inicial "-" y 17.353, el saldo final del anio anterior, en "Diferencias de cambio"); no es el lector.
Monto sin glosa (presentacion): renglon con montos y sin texto que el total suma (7; uno).

**Error de origen (04e).** Un error impreso una vez reaparece en otras celdas con la misma diferencia (el subtotal que lo arrastra, el XML que lo copio, el comparativo del anio siguiente, la continuidad). Se unen casos de celdas distintas con la misma |dif| (+-2; dentro del mismo documento y columna, +-0,5%: la cadena de subtotales suma redondeos) por cuatro vias: PDF->XML, t->t+1, dentro del documento y entre documentos. Cada grupo conexo es un error de origen; el origen es el caso mas temprano (anio, comparativo antes que actual, PDF antes que XML, linea antes que total y, entre subtotales, el componente antes que el agregado: un EFE financiamiento -> aumento neto). Solo diferencias > 10.

**Precision v2 (muestra 2026-11-27, semilla 20261126).** 60 casos sin veredicto previo, estratificados, con 25 para el estrato nuevo (error_XML que solo ve el 03j) y el resto repartido con minimo 5 por estrato; revisados en una pasada. 60 de 60 confirmados en el documento que dice el tipo. Los veredictos anteriores siguen valiendo para los casos que existen hoy con el mismo tipo (175 de 199; 24 se fueron o cambiaron de tipo con las reglas de v2). Estimador estratificado con los tamanos de hoy:

| estrato | errores | revisados | confirmados | precision | IC 95% |
|---|---|---|---|---|---|
| error_PDF | 251 | 86 | 84 | 98% | 92-99% |
| error_XML (etapas anteriores) | 88 | 46 | 44 | 96% | 85-99% |
| error_XML solo del 03j | 114 | 25 | 25 | 100% | 87-100% |
| error_continuidad | 23 | 18 | 18 | 100% | 82-100% |
| **total** | **476** | **175** | | **98,0% (+-1,6)** | ~466 confirmados |

Notas de la revision para despues: un cruce valor razonable / costo amortizado podria ser cambio de criterio de una AGF (medir si se repite en sus fondos el mismo anio); la nota explicativa de la cuenta seria un cuarto testigo del 03j (capa de notas); el total activo contra el envio diario queda en revisar (definicion distinta).

**Cifras al 2026-11-27.** Errores 476 (error_PDF 251, de ellos 16 de ubicacion; error_XML 202, de ellos 114 solo del 03j; continuidad 23); errores de origen 443 (33 con efectos); fondo-anio con error 397 (8,8%); celdas con error 2,35% (418 de 17.756); precision 98,0% +-1,6 (175 revisados). AGF contra la tasa global: 3 por debajo (0,65-1,11%), 4 por encima (3,38-5,92%), 8 no se distinguen, 12 con pocas celdas. Desde v1 (350 errores, 1,68%, 96,8% +-2,6) la suba viene casi entera de los cruces del XML que v1 no podia ver.

### D-CU24. Impacto de los errores: activo neto y tipo de fondo (2026-11-28)

**Por que.** El conteo pesa igual un tipeo de 150 en una cuenta por cobrar que un activo neto mal informado por el 2% del fondo. Se mide cada caso contra el activo neto del fondo-anio y contra el umbral de error de valor cuota de su tipo de fondo.

**Tipo de fondo (03k).** La clasificacion CMF (1 a 8) sale de la Nota 1 de los EEFF, por anio (el tipo puede cambiar): 3.567 fondo-anio de la nota, 712 del anio vecino del mismo fondo, 233 sin tipo (5%; umbral 0,50%). Resguardos aprendidos: el indice de notas del modelo CMF trae en todos los fondos la nota "Garantia fondos mutuos estructurados" (la primera corrida daba 578 fondo-anio estructurados; con el resguardo, 19, todos con "es un fondo mutuo estructurado"); estructurado e inversionistas calificados solo cuentan con frase de clasificacion; gana la glosa precedida por "es un", "se clasifica", "tipo". Verificado contra el informe de valor cuota de la CMF en un fondo (tipo 3 en todos los anios). 78 de 401 fondos cambian de tipo en el tiempo (mixto a capitalizacion o libre inversion; estructurados que al vencer pasan a deuda).

**Umbrales (revision 2026-11-27, practica de la industria local).** Tipo 1 (money market) 0,10%; tipos 2 y 3 (deuda) 0,25%; tipos 4 a 8 y sin tipo 0,50%; alto en cualquier tipo desde 0,6%; diferencia operativa relevante entre la base de calculo y el valor cuota informado desde 0,01%. La CSSF 24/856 (Luxemburgo) es una cota mas laxa: 0,20 / 0,50 / 1%.

**Escalas.** Nuestros errores son de lo informado, no del calculo diario del valor cuota.
- Toca el activo neto (activo neto del ESF, todo el ECP, resultado del ERI): alto >= umbral del tipo; medio >= 0,01%; bajo el resto.
- No lo toca (clasificacion, subtotales del EFE, cuentas cruzadas): alto >= 0,6%; medio >= umbral del tipo; bajo el resto.
- EEFF distintos del envio diario (03i, base del valor cuota): alto >= umbral del tipo; medio >= 0,01%.
Base: el mayor activo neto de las dos columnas del XML del anio (un fondo con un cierre anterior de 5.792 y un EFE de 513.007: un fondo que parte o se liquida no infla la relacion).

**Resultado.** 225 de 476 errores de impacto alto (47%): 70 de los 127 que tocan el activo neto, 155 de los 349 que no; medio 34; bajo 217. Los errores son bimodales: la cuarta parte bajo 0,02% del activo neto, la cuarta parte sobre 4% (lineas completas: subtotal sin cifra, toda la cartera en otra cuenta, XML con un digito o una escala distinta: un XML descuadra por exactamente 1.000.000.000). Envio diario: 16, 15 desde 0,01%, 3 sobre el umbral del tipo.

### D-CU25. Notas a los EEFF como testigo de las cuentas cruzadas (2026-11-28)

**Por que.** El 03j decidia de que lado esta una cuenta cruzada con los documentos del anio vecino. Cuando el vecino no ayuda (fondo nuevo, cuenta vacia en el vecino, cruce que se repite igual todos los anios) quedaba sin testigo o como presentacion. Las notas dicen que contiene cada cuenta: son el testigo que faltaba.

**Notas (03n).** Texto de las paginas 26 a 120 de cada PDF (pypdfium2; el 03 ya guarda las 25 primeras) y una fila por nota, partida por su encabezado con numeros que avanzan. Resguardos aprendidos en la corrida: el indice de notas sin puntos ni paginas (notas casi vacias -> se parte despues del indice); "26 NOTA 21 ... (CONTINUACION)" (el 26 es la pagina); listas y oraciones numeradas dentro de una nota ("1. Normas e interpretaciones que han sido emitidas...", que antes partian 382 fondo-anio en notas falsas); titulos entre parentesis "(7) Activos financieros..."; "NOTA 1" con el titulo en la linea siguiente; encabezados de pagina repetidos ("12 FONDO MUTUO X": el mismo texto tras tres o mas numeros distintos; un titulo de nota repetido lleva siempre el mismo numero y se conserva). Resultado: 4.247 de 4.512 fondo-anio partidos (94,1%), mediana 29 notas; sin partir, 202 sin el rotulo "Notas a los estados financieros".

**Testigos nuevos del 03j.**
- **Nota de la cuenta (por titulo).** La cifra esta en la nota de la cuenta que rotula el PDF y no en la de la cuenta del XML -> XML; al reves -> PDF. Desde 1.000; no vota si alguna de las dos cuentas no tiene nota, si la cifra esta en las dos, o si la nota trae tambien la otra cifra del intercambio (una nota para las dos cuentas).
- **Referencia de nota.** La nota que la propia linea del PDF cita en la columna "Nota N°" (leida de las coordenadas del 03a en la pagina del cruce; "6-8" son las notas 6 a 8). Nota de la cuenta del PDF con la cifra -> XML; nota de la otra cuenta -> PDF y referencia incoherente del PDF (la glosa y su nota hablan de cuentas distintas: un fondo, "Otras cuentas por cobrar (11)" con la nota 11 de intermediarios). Contra la nota por titulo: 101 coinciden, 0 se contradicen; agrega 26 votos.
- **Criterio del fondo.** Fondo tipo 1 (03k): la cartera va a costo amortizado (TIR de compra, Circular 1990). PDF a costo amortizado y XML a valor razonable -> XML.
- **PDF vecino con la cuenta vacia.** Que el PDF del anio vecino tenga vacia la cuenta a (como el XML de t) dice que el vecino la presenta en otra cuenta, no que el PDF de t la cruzo. Frente a la nota de t, que trae la cifra en a, es una reclasificacion entre anios y el lado es XML. En 113 de 133 de estos votos el vecino trae la cifra en la otra cuenta.

**Revision (43 celdas: reclasificadas, contradictorias, solo nota al azar y las de mayor cifra).** 39 resueltas, 39 errores del XML; 4 sin resolver. Las contradictorias resueltas (6) eran del XML: fallaba el testigo del PDF vecino, el mas debil. Las sin resolver son incoherencias del propio PDF (la glosa del ESF y su nota hablan de cuentas distintas; ESF a costo amortizado y nota a valor razonable). Con la muestra v2, el estrato de errores del XML del 03j queda en 57 de 57 (IC 95% 94-100%).

**Efecto.** Lado XML del 03j: 179 -> 245 celdas; las que dependen solo de la nota, 67 -> 1. Los cruces costo amortizado / valor razonable que se repiten todos los anios en fondos tipo 1 (tres fondos de dos administradoras) dejan de ser presentacion persistente: el XML de la administradora mapea mal la cartera tipo 1. Errores 476 -> 571 (XML 202 -> 297); fondo-anio con error 397 -> 448 (9,9%).

**No resuelve.** 265 fondo-anio sin notas partidas; la referencia se lee en 322 de 831 cuentas cruzadas (el EFE no cita notas); la referencia incoherente del PDF (5 cuentas en 3 fondo-anio) queda como dato, no como hallazgo.

### D-CU26. Medicion: cambios en valor razonable sobre cartera a costo amortizado y la Circular 1990 (2026-11-28)

**Por que.** Revision de un fondo: el ESF trae toda la cartera a costo amortizado (2019 y 2018) y el ERI "Cambios netos en valor razonable de activos financieros a valor razonable con efecto en resultados". Bajo NIIF 9 (5.7.1 y 5.7.2) un activo a costo amortizado no genera cambios de valor razonable en resultados.

**Regla (03l).** Por documento (PDF y XML) y columna: ERI con cambios en valor razonable y ESF sin nada a valor razonable al inicio ni al cierre del periodo. Un cambio de criterio se ve coherente (revision: el anio anterior queda como se presento y desde la fecha de reclasificacion el ESF trae el valor razonable y el ERI sus cambios; NIIF 9 5.6.1 prospectivo, NIIF 7.12B). Resultado: 220 columnas en 150 fondo-anio, 12 administradoras, todos los anios.

**Circular 1990 (SVS, 2010).** Los fondos tipo 1 llevan la cartera a TIR de compra y la ajustan a mercado cuando la desviacion supera 0,1% de la cartera (nota de un fondo revisado: "no debiendo existir desviaciones superiores a 0,1%"). El ajuste aparece como cambio de valor razonable sobre una cartera rotulada a costo amortizado. Es orden del regulador y prima (revision 2026-11-28). De las 220 columnas, 210 son de fondos tipo 1 y en 197 la nota menciona la TIR de compra, el ajuste a mercado o la Circular 1990.
- `ajuste_mercado_cmf` (hallazgo no daniño): tipo 1 o nota que lo revela, y la cartera (costo amortizado + valor razonable) del periodo con el mismo monto en el documento vecino. 135 fondo-anio.
- `medicion_incoherente`: el resto (no son tipo 1 y no lo revelan) o la cartera cambia de monto en el vecino al pasar de una cuenta a otra. 15 fondo-anio.

**Consecuencia para el 03j.** Una cartera tipo 1 rotulada a costo amortizado esta bien rotulada: el XML que la pone a valor razonable es error del XML (revision: 16 de 16 confirmados, "ESF y nota a costo amortizado"). Solo los cruces de una columna con medicion incoherente del PDF salen del conteo de errores (lado medicion, al hallazgo del 03l). Revision de un fondo: el fondo paso en 2024 de valorizar a mercado a tipo 1 a costo amortizado (nota del cambio; variacion TIR de compra / mercado 6.315 sobre 24.455.378, 0,026%); el XML siguio a valor razonable.

**Pendiente.** Leer de las notas de los fondos tipo 1 la tabla "Valorizacion TIR de compra / valor mercado / variacion": desviacion declarada > 0,1% (incumplimiento revelado de la Circular 1990), variacion distinta de la resta (error aritmetico de la nota), TIR de compra distinta de la linea del ESF.

### D-CU27. Error o presentacion: una cifra en una linea que no le corresponde es error (2026-11-30)

**Por que.** Revision de hallazgos (36 casos de cruce_persistente, cruce_pdf y glosa_otra_cuenta): 11 de 12 cruces persistentes eran error de un documento (6 del PDF, 5 del XML) y no presentacion estable; en cruce_pdf, 6 eran error del PDF. El conteo trataba como presentacion cifras numericamente mal ubicadas.

**Definicion (revision 2026-11-30).** Es error cuando la informacion queda numericamente mal presentada: una cifra en una glosa que no le corresponde. Es presentacion cuando la forma no cambia el numero: el concepto del PDF no tiene cuenta en el XML y se netea con otra (fuerza mayor), la glosa esta incompleta pero es coherente, o la planilla de presentacion de la administradora.

**Cambios (parches 94-97).**
- **Testigo del signo (03j).** En el EFE, una cifra positiva en una linea de salida ("otros gastos de operacion pagados", "montos pagados a la sociedad administradora") que el XML pone en la entrada equivalente, o negativa en una de entrada -> PDF. Revision: 17 de 17 (5 en la muestra de hallazgos, 12 en la de cruces).
- **Cruce del lado PDF con testigo fuerte** (signo, nota, referencia, EFE) -> error_PDF de ubicacion. Con solo el PDF vecino (testigo debil) sigue como hallazgo cruce_pdf.
- **Cruce persistente sin testigo de lado** -> error_cruce: error en uno de los dos documentos, sin determinar cual.
- **Lectura OCR (03j).** Celda leida por OCR sin un testigo independiente de la lectura (nota, referencia, EFE, criterio) -> lado lectura_ocr, no es caso. El OCR de escaneados con bordes pierde glosas y la cifra huerfana se pega a la glosa vecina (un fondo: "Intereses y reajustes" leido "ARES"); y pierde parentesis, por eso el signo no vota en paginas OCR. 54 celdas.
- **Cuadro de vencimientos (lector).** La nota de riesgo de liquidez (NIIF 7.39) repite las lineas del pasivo por tramo y se leia como ESF (un fondo: el activo neto de los participes como total pasivo). Se salta como la nota de transicion.
- **Concepto sin cuenta en el XML (03j).** "Liquidacion de instrumentos financieros" (no derivados): el modelo del EFE (codigos.csv oficial) solo tiene "...derivados"; el emparejador la llevaba a derivados y el XML la informa, forzado, en otros ingresos o resultado en venta. Presentacion por fuerza mayor -> hallazgo sin_cuenta_xml (31 celdas, una administradora en dos anios).

**Revision de los errores nuevos (revision_cruces, 30 casos).** error_PDF del 03j: 14 de 15 (el que fallo es del testigo EFE: la nota respaldaba al PDF; EFE 2 de 3, el mas debil de los fuertes). error_cruce: 17 de 21; los 4 restantes eran la liquidacion sin cuenta del XML, que con el parche 97 salen del conteo (15 de 16).

**Efecto.** Errores 571 -> 840 (error_PDF 251 -> 417, error_XML 297 -> 296, error_cruce 104, continuidad 23); fondo-anio con error 9,9% -> 14,1%. Hallazgos 1.273 -> 1.028. Precision 98,3% +-1,3 (206 revisados) -> 97,2% +-2,3 (243). Cruces del 03j (711 celdas): XML 242, PDF 217, persistente 95, lectura_ocr 54, sin_cuenta_xml 31, sin_testigo 31, glosa contradictoria 27, contradictorio 12, medicion 2.

**No resuelve.** cruce_pdf (57) queda como hallazgo hasta remuestrear; 43 celdas sin testigo o contradictorias; el testigo de cartera a costo amortizado (ERI del XML con diferencias de cambio a costo amortizado sin cartera a costo amortizado en ningun documento: dos fondos) queda propuesto.

### D-CU28. Gravedad por consecuencia y cobertura corregida (2026-11-30)

**Gravedad.** El 04f ya media dos escalas; el 05 encabezaba con "impacto alto" sumando ambas (418 de 840), y en una cartera mal clasificada el 0,6% del activo neto se alcanza siempre: "alto" media tamano, no consecuencia. El resumen separa:
- errores que mueven el activo neto (activo neto del ESF, ECP, resultado del ERI): 127 en 121 fondo-anio; sobre el umbral del tipo de fondo (0,10% money market, 0,25% deuda, 0,50% resto) 70, desde 0,01% 22, menos 35.
- errores de clasificacion y otras lineas: 713, no mueven el activo neto; su tamano queda como dato.

**Cobertura.** Dos correcciones del perfil (04d) y de su diagnostico:
- El 04d marcaba "no" en entidades del ECP (14,2%) cuando el bloque se leia pero sus series no sumaban al Total: no es un error encontrado y contaba como peldano evaluado. Pasa a no_evaluable (cobertura 93,6% -> 92,7%).
- De esos 639 bloques, en 436 la columna Total cuadra en todos sus chequeos y coincide con el XML: el Total verifica el estado aunque las series no sumen (las series quedan sin verificar). Solo 12 eran redondeo. Cobertura 92,7% -> 93,9%; ECP con entidades 82,7% -> 92,3%.
- cobertura.py contaba como OCR una pagina_ocr "False" (texto no vacio): todo caia en OCR y la plantilla salia en 0. Corregido (y la misma lectura en el 03f, columna informativa).

Perdida de cobertura (6,1 puntos): estructural 2,99 (sin anio siguiente), depende 1,12, plantilla 0,94 (0,77 del ECP), documento 0,45, OCR 0,35, sin texto 0,21. El OCR ya no es la palanca principal; lo recuperable que queda es el lector del ECP (235 fondo-anio) y es detalle por serie.

### D-CU29. La nota de la Circular 1990: TIR de compra contra tasa de mercado (2026-12-01)

**Por que.** Los fondos tipo 1 (Circular 1578: duracion de la cartera <= 90 dias) valorizan la cartera a TIR de compra y la ajustan a mercado cuando la desviacion supera 0,1% de la cartera (Circular 1990, SVS 2010; 0,6% u 0,8% por instrumento). Muchas notas revelan la tabla "valorizacion a TIR de compra / a tasa de mercado / diferencia" (letra c.2). Es el primer chequeo sobre el contenido de una nota, no sobre los estados.

**Lectura (03q).** Texto plano de las notas (03n). Encabezado de la tabla, no de la politica: "TIR de compra", "mercado" y "M$" o "diferencia" a pocos caracteres, o "valorizacion fondos tipo 1" (las menciones de la politica traen 0,1% / 0,6% / 0,8% y no son tabla). Fila de totales con los montos en la misma linea, o la linea "Activos financieros a costo amortizado" si no hay totales (una administradora). 203 tablas distintas en unos 180 de los 651 fondo-anio tipo 1; la tabla que vuelve como comparativo en el PDF siguiente se cuenta una vez. Contra el ESF del XML: 166 tablas tienen la cartera del balance en la columna TIR de compra, 24 en la de mercado, 13 en ninguna.

**Clases (revision 2026-12-01).**
- **ok** (163): desviacion <= 0,1% y la resta cuadra. Mediana de la desviacion 0,021%.
- **incoherente** (16, error de la nota): desviacion > 1%. Con duracion <= 90 dias el precio se mueve ~0,25% por punto de tasa; 1% pide unos 4 puntos de tasa en el anio. Revision: un fondo trae +27% en un pagare del Banco Central y -6% en depositos, con duracion de 51 dias segun su propio cuadro de vencimientos (cuyo total es igual a la columna TIR: la columna mala es la de mercado); otro de la misma administradora, +36% y -4% con el mismo patron; un fondo de otra administradora trae en "mercado" las cifras de mercado del anio anterior, un % que no corresponde (-0,028% sobre una diferencia de 22%) y el texto "no existio una desviacion superior a 0,1%". Se marca el dato mercado_copiado.
- **invertida** (6, error de la nota): la misma tabla vuelve en el comparativo del anio siguiente con TIR de compra y mercado al reves (seis tablas de una administradora en un mismo anio). Una de las dos notas esta mal rotulada y no se sabe cual: un fondo que ajusto a mercado tambien lleva la cartera a mercado, asi que el ESF no decide. Un caso, en la nota de t; de ninguna se deriva una desviacion.
- **aritmetica** (2, error de la nota): la diferencia impresa no es la resta de las columnas ni la suma de las diferencias por linea.
- **metodo** (4, hallazgo): la diferencia impresa es la suma de las diferencias por linea en valor absoluto, no la resta de los totales.
- **desviacion** (3, hallazgo normativo): desviacion > 0,1% con la cartera del ESF a TIR de compra: la nota revela una desviacion sobre el limite sin ajustar.
- **ajustada** (7, sin observacion): desviacion > 0,1% con el ESF a la columna de mercado: el fondo ajusto, que es lo que pide la norma.

**Concentracion.** 19 de los 24 errores son de una administradora (12 incoherentes, las 6 invertidas, 1 aritmetica), casi todos entre 2018 y 2020: la forma en que esa administradora arma la nota, no errores independientes.

**Efecto.** Errores 840 -> 864 (error_PDF 417 -> 441); fondo-anio con error 14,1% -> 14,5%; hallazgos 1.028 -> 1.035. No mueven el activo neto (linea nota_circular1990). Los 24 entran al estrato error_PDF de la precision sin estar en sus muestras; 3 revisados a mano, 3 confirmados.

**No resuelve.** La tabla por instrumento (limite de 0,6% / 0,8%) y la tabla NIIF 7.25 "valor libro / valor razonable" no se leen; tampoco cual de las dos notas de una tabla invertida esta mal rotulada.

### D-CU30. La nota que cita cada linea del ESF y del ERI (2026-12-02)

**Por que.** NIC 1.113: cada partida de los estados se referencia con su informacion en las notas. El estado imprime el numero en la columna "Nota N°"; el XML lo trae en el atributo `Nota` de cada cuenta y declara `NumUltimaNotaInformada` (ficha tecnica FMIFR, Circular 1.997). No hay numeracion fija de notas: la Circular remite a un modelo ilustrativo de la SVS como guia. El 03j ya leia la referencia, solo en las cuentas cruzadas y como testigo.

**Diagnostico (herramientas/diag_notas_cara.py).** 74.820 lineas del ESF y ERI (columna actual, >= 1.000) en 4.245 fondo-anio con notas partidas; 28.300 (38%) citan nota. Primera vuelta: 3.710 "otra cuenta" eran el mapeo de titulos del 03j (hecho para distinguir dos cuentas cruzadas: "cambios netos en valor razonable" cita, bien, la nota de activos financieros a valor razonable). Con la cifra como prueba (la nota citada trae la cifra: ok, sea cual sea su titulo): 23.597 ok (83%); 2.443 citan un numero que no esta entre las notas partidas (03n incompleto en cuatro administradoras); 2.115 citan una nota de la cuenta que no trae la cifra en su texto (tabla fuera del texto, nota sin total: lectura).

**Revision del diagnostico (30 casos, 2026-12-01).** Referencias a la nota vecina con el titulo de la cuenta: 11 de 11 lectura (la cifra estaba en la nota citada; la particion dejo la tabla en la nota siguiente). Referencias a una nota de otra cuenta: 11 hallazgos; 8 eran el lector: digitos de un numero de nota como palabras separadas ("1,6", "1,0", "2,0" eran las notas 16, 10 y 20).

**Regla (03r).** referencia_errada: la nota citada tiene el titulo de otra cuenta, no trae la cifra, y la cifra esta en una nota con el titulo de la cuenta. Lector (03j ref_de_linea): los digitos separados por menos de 1,5 pt se pegan. Resultado: 145 lineas en 79 fondo-anio; 54 lineas de 2012 (varios fondos de una administradora en 2012: una plantilla con una nota agregada sin actualizar los numeros que citan los estados).

**El XML.** De las 128 referencias erradas con nota en el XML, 108 citan el mismo numero equivocado que el PDF (la referencia se arma una vez y se copia a los dos documentos) y 20 la nota correcta.

**Precision (muestra fuera de la revision del diagnostico, 15 casos, un fondo-anio cada uno).** XML igual al PDF: 8 de 10; las 2 restantes, notas mal partidas ("Medicion de valor razonable" como titulo de la nota del efectivo). XML con la nota correcta: 5 de 5 (el PDF esta mal, no la lectura). Total 13 de 15 (87%).

**Clase.** Hallazgo de presentacion (`referencia_nota`, un caso por fondo-anio): no cambia ninguna cifra. Hallazgos 1.035 -> 1.114; fondo-anio con error o hallazgo 28,3% -> 29,3%; errores sin cambio (864).

**No resuelve.** Cuentas que citan su nota en unos anios y en otros no (NIC 1.113, omision de la referencia); el XML contra el PDF en todas las lineas (aca solo en las erradas); `NumUltimaNotaInformada` contra la ultima nota partida..

### D-CU31. Cobertura: lectura dudosa confirmada por el XML y peldanos que aplican (2026-12-02)

**Diagnostico (herramientas/diag_cobertura_detalle.py).** De los 1,12 puntos de cobertura perdidos por "depende", 0,98 eran el comparativo del 03e (PDF de t contra la columna anterior del PDF de t+1): 1.064 celdas donde todas las lineas quedaban en "lectura" porque una de las dos cifras se leyo por OCR o se ubico solo por su glosa. Concentrado en las administradoras y anios con PDF escaneados (cuatro administradoras, sobre todo 2011-2012 y 2017-2018): cada PDF con OCR dejaba sin comparativo su anio y el anterior. Las celdas del ECP "sin texto" (51 fondo-anio): 42 ya habian pasado por el pase --ecp del 03o y el 03d no encuentra el bloque en el OCR; las otras 9 no ganaron bloque con el pase. Quedan como estan.

**Regla (03e).** Una lectura dudosa igual a su XML esta confirmada: la duda era que la cifra se hubiera leido mal y el XML la desmiente. Las dudosas que difieren de su XML siguen como lectura (no se generan errores por OCR). Confirmadas: 3.032 de 3.131 (PDF t) y 2.190 de 2.263 (PDF t+1).

**Efecto.** Cobertura media 93,9% -> 94,8% ("depende" 1,12 -> 0,24 puntos). Errores 864 -> 866 (2 error_PDF del comparativo; uno mueve el activo neto: 127 -> 128). Reexpresiones 88 -> 106 (los dos PDF coinciden con su XML y el XML de t+1 cambio la cifra de t). Hallazgos 1.114 -> 1.131.

**Cobertura de lo que aplica (04d, 05).** Sin PDF del anio siguiente no hay comparativo; sin XML del anio siguiente no hay continuidad (ultimo anio de la serie, fondo que se liquida). Esa celda se analizo con los demas peldanos; esos dos no le aplican y salen del denominador (revision 2026-12-02: "no es que no sea parte de la cobertura, es que no forma parte del analisis comparativo"). cobertura_aplicable: 97,8%. La cobertura de siempre (94,8%) se mantiene para comparar con versiones anteriores.

**Lo que falta (2,2 puntos de lo aplicable).** ECP sin verificar 0,94 (0,77 por plantilla: columnas por serie), PDF que no es del fondo-periodo 0,45, OCR 0,35, peldanos que dependen de otro estado o anio 0,24, ECP escaneado sin OCR util 0,21.

### D-CU32. Notas de PDF escaneados y encabezados con numero de pagina (2026-12-04)

**Por que.** 259 fondo-anio quedaban sin notas partidas (03n) y en otros la cadena de notas se cortaba: sin notas no hay testigo de nota (03j), referencias (03r) ni tabla de la Circular 1990 (03q) para ese fondo-anio.

**Encabezados con numero de pagina (parches 122-123).** Una administradora imprime el numero de pagina delante del de la nota ("35 (8) Activos financieros...", y "36 (8) ..., continuacion" en las paginas siguientes). El mismo texto tras numeros de pagina distintos se descartaba como encabezado de pagina, se perdia la nota y la cadena se cortaba (un fondo: 7 notas partidas de 28). Ahora, si la linea trae dentro su numero de nota (entre parentesis o "Nota N"), es nota o continuacion. Un titulo largo sin coma con el numero entre parentesis ("(9) Activos financieros ... entregados en garantia", 83 caracteres) ya no se rechaza como oracion. Revision: 28 de 28 notas en ese fondo; una nota recuperada en otras tres administradoras.

**PDF escaneados (parche 124).** Los fondo-anio que seguian sin partir eran PDF sin capa de texto (0 caracteres en todas sus paginas; las notas completas en la imagen). Etapa nueva 03n_ocr (03m en run.py): Tesseract sobre todas las paginas (hasta 120) de los PDF con menos de 500 caracteres de texto, texto corrido (psm 4); el 03n usa ese texto y marca las notas ocr=True. El OCR lee el punto del encabezado como coma ("9, ACTIVOS..."): se normaliza al comienzo de linea seguido de mayusculas. 159 PDF, 9.266 paginas, 25 minutos; 156 con notas partidas. Fondo-anio con notas 4.257 -> 4.415; sin partir 255 -> 97, ninguno por falta de texto.

**PDF mal descargados.** Un PDF que PDFium no abria era una descarga truncada; diag_pdf_danados.py (cabecera %PDF, %%EOF, apertura, menos de 20 KB) encontro uno mas, de pocos bytes con un mensaje en vez del PDF. Los dos se bajaron a mano. PDF sin estados legibles 19 -> 17.

**Referencias con OCR (parche 125).** En paginas OCR un digito perdido cambia la nota citada ("17" leido "1", "11" leido "1": dos fondo-anio). Si la pagina del estado o las notas son OCR, la referencia errada queda solo si el XML cita el mismo numero leido en el PDF; si no, lectura_ocr (7 lineas). Revision: un fondo, 4 referencias erradas confirmadas por el XML, todas con la nota siguiente a la que trae la cifra y sin nota 18 en el PDF: notas renumeradas sin actualizar los estados (pagina 42: "5 Efectivo y efectivo equivalente", el ESF cita 6). Error del documento, el mismo patron de la plantilla de 2012 (D-CU30).

**Efecto.** Errores 866 -> 872 (error_PDF 443 -> 447, error_XML 296 -> 299, error_cruce 104 -> 103: mas notas como testigo); referencias erradas 145 -> 163 lineas, 79 -> 86 fondo-anio; hallazgos 1.131 -> 1.138; con error o hallazgo 29,4% -> 29,6%; cobertura 94,8% -> 94,9%. Precision sin cambio (los casos nuevos no estan en las muestras).

**No resuelve.** 97 fondo-anio sin notas partidas (formatos que el 03n no reconoce); el OCR de notas no gira paginas apaisadas (no hace falta para los encabezados); paginas giradas en PDF con texto no tienen manejo especial en el 03a (no medido).

### D-CU33. Lineas que omiten su nota (NIC 1.113) y presentacion menor (2026-12-04)

**Por que.** La NIC 1.113 pide que cada partida de los estados remita a la informacion relacionada en las notas. El 03r ya veia la nota equivocada (D-CU30); faltaba la linea que deja de citar su nota.

**Regla (03r).** Una linea del ESF/ERI omite su nota si: se encontro su fila en la pagina; otra linea de la misma pagina si cita nota (hay columna de notas); la misma cuenta cita su nota el anio anterior o el siguiente; y ese anio existe una nota con el titulo de la cuenta. Cuenta como hallazgo solo si ademas el XML tampoco cita nota para la cuenta, la pagina y las notas no son OCR, la linea no es un total y no hay un numero de nota a un renglon del monto en un renglon sin montos propios (ref_cercana).

**Revision (40 casos, dos muestras).**
- Primera (20): cuando el XML tampoco cita, 12 de 12 omisiones reales; cuando el XML si cita, 5 de 8 eran lectura nuestra (nota con letra "10a", "11(a)", "(12a)"; glosa en dos renglones con el monto desalineado). Los 5 del total de gastos eran omisiones, pero citar la nota en el total o en cada gasto es eleccion de la plantilla: los totales se excluyen.
- Segunda (20, solo las que cuentan): glosa larga 10 de 12, resto 7 de 7, 1 sin decidir ("19" entre dos glosas que cita a ambas: un fondo). Los 3 dudosos tenian el numero de nota fuera del renglon del monto: ref_cercana los descarta sin asignar la referencia (un intento previo de buscar la nota en los renglones de arriba, parches 128-129, le robaba la nota a la linea vecina con "-": referencias erradas 163 -> 384; revertido).
- Precision de las que cuentan, sin totales: 24 de 26 (92%).

**Lector.** El numero de nota con letra se lee como la nota ("10a" -> 10): lineas que citan nota 38% -> 40%; referencias erradas 163 -> 181 (95 fondo-anio), errores 872 -> 874 (el 03j con mas testigos de referencia).

**Activo neto atribuible.** Se mantiene: es la partida propia del fondo (NIC 32, pasivo de los participes), no un total de lineas; su nota de cuotas en circulacion revela su composicion por serie y los mismos fondos la citan otros anios.

**Presentacion menor (05).** 596 lineas en 454 fondo-anio (10,1%). Es forma sin cifra en juego: en el titular moveria "con error o hallazgo" de 29,8% a 36%. Va en su propia linea del resumen y en por_tipo con clase menor, fuera del titular.

**No resuelve.** Las 251 lineas en que el XML cita nota y el PDF no (5 de 8 eran lectura); la glosa en varios renglones como referencia (solo descarta omisiones); 102 lineas OCR.

### D-CU34. Notas de cuotas en circulacion e informacion estadistica contra los estados; EEFF publicado como borrador (2026-12-06)

**Por que.** Primer chequeo cuantitativo del contenido de notas que la CMF pide a todos los fondos. Factibilidad (diag_notas_factibilidad): la nota de cuotas y la de informacion estadistica existen en el 96% de los fondo-anio, pero la suma interna generica de tablas leidas como texto corrido no es confiable (cuadros de movimiento con rescates en positivo, filas mensuales, porcentajes): cada nota tiene su lector (03s). Las sumas internas de tablas complejas quedan para cuando se extraigan coordenadas de las paginas de notas.

**Lector de cuotas (03s).** Cuotas x valor cuota de cada serie (el producto no depende del orden de las columnas). Renglon de serie: dos numeros con 4 decimales, o uno con 4 decimales y las cuotas enteras ("807.382 1.181,9991"). Secciones por anio ("Al 31 de diciembre de 2024:", "2024": se toman los renglones del anio t); dos anios lado a lado (encabezado "2022 2021" o "31.12.2022 31.12.2021": la mitad del anio t, partiendo donde se repite la etiqueta o por la mitad de los numeros); se saltan los renglones de movimiento (saldo, suscritas, rescatadas, total). La etiqueta del renglon y el nombre de la serie del XML van en el detalle ("misma serie").

**Chequeos y clases.**
- Series: cada serie del XML (cierre del ECP por serie) busca un producto igual en la nota: 0,1% o 2 unidades (valor cuota publicado, 4 decimales, vs contable; el redondeo solo explica ~1 unidad). no_cuadra solo con un par concreto (renglon que no calza + serie sin renglon) y al menos la mitad de las series calzando; si no, parcial (tabla leida a medias). ok 2.419, no_cuadra 147, parcial 164, sin_lectura 1.616 (prosa, tablas traspuestas).
- Aritmetica: valor cuota x cuotas = monto impreso. ok hasta 3 unidades; desvio hasta 0,1% (valor cuota publicado vs contable: no cuenta, 173); no_cuadra sobre 0,1%, o un error de digitacion (digitos traspuestos, un digito) que exceda el redondeo de 0,001% aunque sea chico (un fondo: 30.668 impreso vs 30.686, 0,06%, el total de la nota lo arrastra). no_cuadra 12.
- Estadistica: el total de activos de la fila de diciembre contra el total activo (TA) y el activo neto (AN) del ESF; una fila, sumas acumuladas en el orden de las filas (activo por serie de la tabla del anio t) o suma de valores distintos. ok 3.717, ok_suma 129, no_cuadra 13, desvio 8.

**Que reporta la columna "Total de activos".** El valor cuota y la remuneracion se calculan sobre el activo neto, pero en los fondo-anio donde TA y AN se distinguen (difieren mas de 0,05%: 2.898 de 3.846 que calzan) la cifra es el total activo en 2.795 (96%) y el activo neto en 100. La ficha tecnica del XML (Circular 1997) dice que Total Activos no se informa por serie; no se pudo leer el texto de la circular sobre la nota. Queda como dato, no como hallazgo.

**Revision.** Muestra de 20 (antes de los ajustes del lector): aritmetica 5 de 6 errores reales; series 4 de 8 (las otras 4: renglones de movimiento, tabla del anio anterior, etiquetas; corregidas en el lector); estadistica 0 de 6 (sin la suma por serie ni el activo neto; corregido). Caso revisado: un fondo series A y R con cuotas x valor cuota distinto del ECP del propio PDF (448 vs 446, 1.677 vs 1.680; ECP del PDF = XML): error de la nota.

**EEFF publicado como borrador (03t).** Un fondo tiene en la CMF el PDF con la marca "BORRADOR" en todas las paginas. No esta en el texto ni en el OCR: son 8 trazados vectoriales, uno por letra, gris semitransparente (192, 192, 192, alfa 128), en diagonal. La busqueda de "borrador"/"draft" en el texto daba 89 coincidencias, todas el parrafo de nuevas normas ("borrador de exposicion", "Exposure Draft"). Firma en las primeras 3 paginas (al menos 4 trazados semitransparentes del tamano de una letra, del mismo color): 1 de 4.510 PDF del ultimo envio. El mismo PDF trae la nota de cuotas con digitos traspuestos.

**Entrada al 04c.** Aritmetica no_cuadra -> error_PDF (dato numerico que no corresponde; estado ESF, linea nota_cuotas: no mueve el activo neto). Series no_cuadra con misma serie -> hallazgo nota_cuotas_serie hasta remuestrear. Borrador -> hallazgo documento_borrador. La estadistica no entra hasta revisar una muestra.

**Efecto.** Errores 874 -> 886 (error_PDF 449 -> 461); fondo-anio con error 14,6% -> 14,8%; errores que mueven el activo neto 128 (sin cambio); hallazgos 1.146 -> 1.230; con error o hallazgo 29,8% -> 31,2%; tasa de celdas con error 3,92% -> 3,99%. Precision sin cambio (los casos nuevos no estan en las muestras de precision).

**No resuelve.** 1.616 notas de cuotas sin lectura (prosa, tablas traspuestas, series en columnas): un lector con coordenadas las cubriria. El cuadro de movimiento de cuotas (inicio + suscritas - rescatadas = final, y continuidad entre anios) no se lee. Remuestrear series y estadistica antes de pasarlas a error.

### D-CU35. Dos partes: estados financieros y notas (2026-12-06)

**Por que.** Con las referencias (03r) y el contenido de las notas (03q, 03s) el resumen mezclaba dos preguntas distintas: si los estados financieros son consistentes con los otros registros oficiales, y si las notas estan bien. Los ultimos bloques sobre notas movian el titular en decimas, con cobertura y precision propias (notas partidas 97,9%; cuotas legibles 63%; series y estadistica sin remuestrear). Completar el analisis de las notas (lector con coordenadas, cuadro de movimiento de cuotas, sumas internas) es un trabajo aparte.

**Division (comun/partes.py, una sola regla para el 04d, 04e y 05).**
- Parte 1, estados financieros: los estados entre si, XML contra PDF, la cartola de la CMF como testigo, la continuidad entre anios y el documento (borrador). Las notas se usan como testigo para atribuir un cruce (03j): son instrumento, no objeto evaluado. Es el titular y la escala de cobertura (celdas fondo-anio x estado).
- Parte 2, notas (en desarrollo): todo lo que evalua las notas. Referencias (03r: nota equivocada, nota omitida) y contenido (03q: tabla de la Circular 1990; 03s: cuotas en circulacion e informacion estadistica). Por linea raiz (nota_circular1990, nota_cuotas) o por tipo (referencia_nota, referencia_omitida, nota_cuotas_serie, nota_tir_metodo, desviacion_circular1990). Va en su propio bloque del resumen, fuera de la tasa de celdas con error, del analisis de origen y del impacto.

Las referencias van a la parte 2 aunque el numero se imprima en la cara del estado: su verificacion depende de partir y leer las notas, y no son un peldano de la escala de celdas. No tienen errores, solo hallazgos.

**Numeros (parte 1).** Errores 850 en 640 fondo-anio (14,2%): error_PDF 425, error_XML 299, error_cruce 103, error_continuidad 23. Mueven el activo neto 128 (70 sobre el umbral del tipo). Hallazgos 1.045; con error o hallazgo 1.266 fondo-anio (28,1%). Tasa de celdas con error 3,79%. Precision 97,2% +-2,3 (243 revisados; las muestras eran todas de la parte 1).

**Numeros (parte 2).** Errores 36 en 36 fondo-anio (24 de la Circular 1990, 12 de la aritmetica de cuotas). Hallazgos 185 (referencias a la nota equivocada 95, series de cuotas 83, metodo TIR 4, desviacion Circular 1990 3); 218 fondo-anio con error o hallazgo (4,8%), 143 sin caso en la parte 1. Presentacion menor: 454 lineas que omiten su nota.

**Efecto.** El titular deja de mezclar escalas: 14,2% con error y 28,1% con error o hallazgo (antes, todo junto, 14,8% y 31,2%). La parte 2 se publica como adelanto con su propia cobertura y precision.

### D-CU36. Universo completo: fondos que ya no existen (2026-12-08)

**Problema.** La fase 1 bajaba solo los fondos vigentes (4.512 fondo-anio). Un fondo que se liquida o se fusiona sale del listado de vigentes con todos sus estados financieros: el universo tenia sesgo de supervivencia y, en los anios antiguos, era una fraccion del real (D-1, "Limite").

**Decision.** El recolector incluye los no vigentes (`INCLUIR_NO_VIGENTES=True`). El listado de la CMF tiene 1.555 fondos mutuos (447 vigentes, 1.108 no vigentes); 1.085 tienen estados anuales publicados (432 y 653), con 7.430 fondo-anio. La descarga se valido antes con una sonda de 10 fondos no vigentes (3 con enlaces). La descarga reintenta una vez un error de disco y lo registra (`error_disco`) en vez de cortar.

**Efecto.** Diez PDF de 2021 de fondos no vigentes devolvian "accion no permitida": ocho se obtuvieron del sitio de su administradora (registro privado de la fuente alternativa, fuera del repo) y dos no estan en ninguna parte (`pdf_no_disponible_cmf`). El hallazgo H6 (la columna actual del XML nunca falla las identidades del ESF; la comparativa si) se mantiene con los no vigentes.

### D-CU37. Inventario antes de muestrear y tasas sobre lo legible (2026-12-08, 2026-12-15)

**Problema.** Los problemas de lectura aparecian de a uno al revisar casos, y las tasas se calculaban sobre todos los fondo-anio, incluidos los que no se pueden leer.

**Decision.** `herramientas/inventario.py` (etapa 05i) asigna a cada fondo-anio un motivo, el primer filtro que no pasa: sin par PDF-XML (sin XML, XML que no se lee, sin PDF, PDF de error, PDF que no abre), el PDF publicado no trae estados, estados presentes que el lector no arma, o legible (texto, escaneado completo o mixto; evaluable o parcial). Las tasas de errores y hallazgos van sobre los legibles, por lectura, anio y vigencia. Se aplica siempre antes de una muestra.

**Numeros.** 7.418 legibles (99,8%): 6.811 texto, 468 escaneados, 139 mixtos. No legibles: 2 sin PDF, 8 PDF sin estados, 2 lectura nuestra. Reenvios y huecos: 0 (la CMF publica solo el ultimo envio).

### D-CU38. Mecanismo de deteccion y cuadre por documento (2026-12-07)

Cada caso lleva el mecanismo con que se detecto (interno, testigo CMF, entre anios, entre documentos, documento, valorizacion, formato, notas; gana el mas indiscutible, `comun/presentacion.py`). El resumen separa lo que un documento no cuadra por dentro (no depende de cual documento manda) de lo que difiere entre documentos. Denominador del PDF: fondo-anio con algun subtotal ubicado por el 03b. Resultado: el PDF no cuadra por dentro en el 4,2% de los fondo-anio y el XML en el 0,7%.

### D-CU39. Diagnostico de lectura por huella (2026-12-10, 2026-12-11)

**Problema.** La muestra de los escaneados iba a medir cuantas lecturas OCR son error real; revisandola a ciegas, cada patron de lectura se habria descubierto y corregido de a uno.

**Decision.** `herramientas/diag_lectura.py` clasifica cada cifra del PDF distinta de su XML (3.943) por su huella: cero, escala, un digito (con el par esperado -> leido), transposicion, digito de mas o de menos, montos pegados, otra columna, otra linea, otro monto, sin huella. Tres evidencias independientes: la otra version PDF de la cifra (comparativo del anio siguiente), la confianza de Tesseract de la palabra y de la pagina, y la fraccion de la pagina que difiere. Clase: documento (el otro PDF repite la cifra), lectura (huella confirmada o confusion tipica del OCR), revisar (base de la muestra). `diag_plantilla.py` muestra paginas reales de cada grupo; `diag_sin_estados.py`, en que paso se pierde un PDF sin estados.

**Correcciones (todas con test que falla sin ellas).**
- La nota de conciliacion de la transicion a IFRS (2011) se tomaba como estado: con OCR las palabras del encabezado quedan en filas distintas; se mira el encabezado entero.
- Encabezado 2011 de tres columnas: los anios a dos alturas (hasta 8 pt) y centrados sobre columnas anchas (hasta 45% del paso entre columnas, tope 35 pt).
- OCR: el borde de la tabla pegado al monto se saca; un monto partido en dos palabras por un espacio entre grupos de miles se une.
- ECP escaneado: los montos quedan 3-5 pt fuera de la linea de su glosa; la linea se arma con 5 pt en paginas OCR.
- `03a_ocr --repasar`: las paginas con diferencias se vuelven a leer con cuatro variantes y se queda la de mayor confianza de Tesseract, nunca la que cuadra.

**Efecto.** Cifras escaneadas distintas del XML: 3,2% -> 1,4%; columna equivocada en OCR 161 -> 5; cifras del ECP escaneado leidas +27%. Errores 1.289 -> 1.290: esos problemas ya quedaban como lectura y no inflaban el conteo. La confusion 8 -> 3 casi no baja con el repaso (Tesseract la comete con confianza alta): se clasifica por el par de digitos. Los dos patrones del ECP de la muestra de precision resultaron aislados (0 y 2 bloques en toda la base).

### D-CU40. Rescate de PDF sin estados y PDF publicado sin estados (2026-12-11, 2026-12-15)

**Problema.** 20 fondo-anio sin ningun estado ubicado (03f). El rescate OCR solo entraba con el PDF sin texto o sin paginas de estados; un PDF con notas en texto y estados escaneados quedaba "ok" con tablas de notas tomadas como estados.

**Decision.** Para los fondo-anio de `pdf_sin_estados.csv`, el 03p pasa OCR por las primeras 15 paginas ademas de las guiadas por el texto del 03n_ocr. El filtro de pagina de estado acepta 8 numeros chicos ademas de 5 montos con miles (un fondo de 11 dias en MUS$). Hallazgo de documento `pdf_sin_estados`: el PDF abre y ni el texto ni el OCR ubican ningun estado; no cuenta si el 03 ubica los estados con >= 50% de los montos del XML o el OCR guardo paginas de estado (eso es lectura).

**Efecto.** 20 -> 12: 2 caches danados al copiar los datos, 6 recuperados por OCR, 2 sin PDF, 2 estados presentes que el lector no arma, y 8 PDF publicados sin estados (4 de 2011 de una misma plantilla con solo las notas; 4 de una o dos paginas).

### D-CU41. Precision v2.7 (2026-12-15)

**Muestra de errores.** 60 errores de la parte 1 al azar, estratificados por mecanismo (interno 16, entre documentos 26, entre anios 10, otros 8), 37 de fondos no vigentes, sin repetir casos de muestras anteriores, revisados a ciegas (`revisar.py --ciego`: la ficha muestra PDF, XML y sus sumas, no el tipo). Confirmado (error con el documento identificado) 53/60, 88% (IC 78-94%); deteccion (la diferencia existe) 56/60, 93% (84-97%); ponderados por el numero de errores de cada estrato dan lo mismo. Atribucion: el tipo apunta al documento del veredicto en 43 de 44. Cuentas cruzadas sin documento que la revision resolvio: 7 de 7 del XML. Falsos positivos: 3 lecturas (2 del ECP, 1 del ERI) y una fusion revelada en la Nota 1.

**Muestra de escaneados.** 30 cifras OCR de la clase revisar del diag_lectura, una por fondo-anio, estratificadas por huella: 4 errores reales (13%; IC 5-30%), 2 de ellos rotulos que el 03d ya cuenta. Las tasas de los escaneados son un piso.

La precision de v2.6 (97,2% sobre 243) mide otra version del motor; queda como referencia en su tag.

### D-CU42. Materialidad en todas las etapas con monto y fusion contada en las notas (2026-12-16, 2026-12-17)

**Problema.** La tanda 1 de precision (30 errores al azar, a ciegas) encontro tres errores reales de 2, 3 y 14 M$ contados como error: la continuidad del XML (07) y las celdas del ECP (03d) no aplicaban el umbral de materialidad que si aplicaban el 04, el 03b y el 03c. Y una fusion por absorcion sumada al saldo inicial del 1 de enero quedo como error de continuidad: la regla de D-CU12 solo la reconocia si el quiebre estaba en el PDF y en el XML a la vez, o si la fusion estaba en la lista privada.

**Decision.**
- Materialidad: en el 04c, toda senal de error de una fuente con diferencia numerica (03b, 03c, 03d, 07, 04b) con 0 < |dif| <= umbral de la moneda (100 en M$, 1 en otra moneda) pasa a "inmaterial" y no forma caso. Las diferencias 0 (documento, formato) no se tocan.
- Fusion: si alguna nota del informe (03n) cuenta una fusion o absorcion ocurrida (la palabra, un verbo de hecho: absorbio, se fusiono, se materializo, absorbente, absorbido; y el anio del informe, a menos de 250 caracteres), el quiebre de continuidad del ECP de ese fondo-anio es posible_fusion (hallazgo de reexpresion), con el fragmento como evidencia. Sin el verbo, el texto del reglamento ("no se cobra remuneracion frente a una fusion o division") pasaba por fusion: 375 fondo-anio en la primera corrida. Se buscan todas las notas, no solo la 1: un informe la contaba en la nota 30. La nota del anio siguiente que repite una fusion anterior no cuenta.

Solo si el quiebre esta en el PDF (o es la identidad del 07): si el PDF es continuo y solo el XML quiebra, la fusion no lo explica y sigue como error del XML (un caso de 2020 revisado asi; el aviso general de fusiones de la administradora lo habia convertido en posible_fusion).

**Efecto.** Errores 1.290 -> 1.271. Materialidad: 32 senales de error pasan a inmateriales (07: 22, 03d: 6, 03c: 4); los errores de 2 o 3 que quedan son de fondos en dolares (umbral 1 MUSD). Errores de continuidad 37 -> 30, del XML 436 -> 424, XML que no cuadra por dentro 50 -> 43, que mueven el activo neto 230 -> 220 (sobre el umbral del tipo 130 -> 128); fondo-anio con error 974 -> 958 (12,9%). Fusion contada en las notas: 3 fondo-anio con evidencia (5 casos), los dos de la muestra entre ellos; la regla de D-CU12 deja 3 mas sin evidencia (2012). El conteo de fondo-anio con una fusion mencionada en sus notas (774) incluye avisos generales de la administradora; solo actua sobre un quiebre de continuidad del PDF.

### D-CU43. Lector: cifra del anterior sobre su glosa, glosa en tres lineas y monto suelto entre dos lineas (2026-12-21)

**Problema.** En la tanda 2, cuatro errores revisados eran lecturas: la columna anterior impresa unos puntos sobre su glosa, una glosa de tres lineas con cada columna en una linea distinta, y un monto sin glosa entre dos lineas que el lector dejaba huerfano.

**Decision.** En `comun/lector_espacial.py`:
- Continuacion de glosa: una linea que continua la glosa (`RE_CONTINUACION`) a 14 pt o menos de la anterior se une a ella si cada columna tiene monto en a lo mas una de las dos; la columna vacia toma el monto de la otra linea. Si las dos traen las dos columnas, no se unen.
- Monto suelto: una linea sin glosa con montos distintos de cero baja a la linea siguiente (a 20 pt o menos) si esa linea tiene glosa y no tiene montos en esas columnas, y la de arriba si los tiene. Solo montos distintos de cero: la primera version bajaba tambien los "-" sueltos al primer renglon de un encabezado de dos lineas en mayusculas del EFE y creaba 4 errores de financiamiento falsos (dos fondo-anio de 2019).
- No se mueve: la cifra en la linea de distribucion sin guion (es un error del PDF) ni una glosa con su propio guion.

**Efecto.** Errores 1.271 -> 1.267 (PDF 657 -> 653): desaparecen los 4 de la tanda 2, ninguno nuevo. Dos casos del mismo fondo con "-" impreso siguen como error del PDF. 7 tests en `tests/test_lectura_180.py`.

### D-CU44. Identidad de la variacion del efectivo entre anios (2026-12-21, 2026-12-22)

**Problema.** Un EFE sin saldo inicial (un fondo de 2025) suma los flujos y llega al saldo final del ESF: el estado cuadra por dentro, pero el aumento neto no es la variacion del efectivo: le sobra el saldo inicial omitido, un 39% del aumento neto. Ninguna identidad lo veia: `efectivo_esf_efe` compara solo el saldo final.

**Decision.** Nueva identidad en el 03c, columna actual: aumento neto = efectivo del ESF de t - efectivo de inicio (saldo final del ESF de t-1) - diferencia de cambio. La variante laxa prueba los signos del aumento neto y de la diferencia de cambio. El aumento neto se toma como subtotal del 03b. La diferencia de cambio entra como termino (0 si la linea no existe y el XML no la trae) pero no se exporta a `lineas_03c.csv`: el 03e la comparaba entre anios y creaba 18 errores falsos. No se evalua sin columna anterior en el EFE (fondo nuevo: saldo final anterior 0 en PDF y XML). En el 04c, una diferencia en el efectivo de inicio va a la celda del ESF anterior, para no duplicar el caso de `efectivo_esf_efe` de la columna anterior.

**Efecto.** n = 6.550 fondo-anio; cuadra el PDF 98,8%, el XML 99,4%. 13 casos nuevos: diferencia de cambio del XML neteada en el saldo inicial (cuatro fondo-anio), aumento neto del XML y del PDF, y 3 de atribucion dudosa. Errores 1.267 -> 1.283; fondo-anio con error 958 (12,9%). Tests de integracion en `tests/test_variacion_efectivo.py` (los de formula sola no detectaron que la identidad no se evaluaba).

### D-CU45. Materialidad contra la propia partida (2026-12-22)

**Problema.** El umbral de D-CU42 (100 M$ o 1 en otra moneda) mide la diferencia contra el activo neto. Un EFE que no cuadra por una diferencia chica frente al activo neto de un fondo de cientos de millones queda "inmaterial", aunque esa diferencia es el 39% de su aumento neto. NIA 450 pide considerar el monto y la naturaleza.

**Decision.** El 04f agrega `rel_partida` = |dif| / max(|valor de la linea en el XML|, |dif|), con el valor de la linea en la serie total. Con la linea del XML en 0 (cuenta cruzada: la cifra esta en otra linea) la partida pesa 100%. Sin linea propia (identidades entre estados, ECP por serie) queda sin calcular. Corte provisional `material_partida`: 10%. No reemplaza el umbral: se informa al lado.

**Efecto.** Con base 1.073 de 1.341 errores (con las notas). De 533 bajo el umbral del activo neto, 391 son 10% o mas de su linea: 364 de ellos son montos en la linea equivocada; de las 169 cifras distintas, 35 (21%) pesan 10% o mas.

### D-CU46. Signo de la distribucion de beneficios: sin chequeo nuevo (2026-12-22)

**Problema.** En la tanda 2 aparecio una distribucion en cuotas impresa positiva en el PDF (un fondo, dos anios), corregida en el comparativo del anio siguiente. Se evaluo un chequeo de signo.

**Decision.** No se agrega. En el XML la distribucion nunca es positiva en el total (0 de 2.444); hay 4 positivas por serie en 2015-2016 (lista privada). En el PDF, el 03h ya marca el signo distinto entre columnas o series (`signo_mixto`) y marco los dos casos.

### D-CU47. Evidencia sobre el generador del XML (2026-12-23)

**Problema.** Varios errores del XML se repiten con la misma forma en fondos distintos: no parecen tipeos sino la forma en que se arma el archivo.

**Hallazgos (sin cambio de reglas).**
- Diferencia de cambio sobre el efectivo neteada en el saldo inicial del EFE y la linea de diferencia de cambio en 0: dos fondos (revisados); se revisa si los otros dos casos del D-CU44 comparten la forma.
- Comparativo digitado: el activo neto del PeriodoAnterior del XML no cuadra con sus lineas y la CMF lo acepto (un caso revisado).
- PeriodoAnterior del EFE con montos en un fondo sin anio anterior (saldo inicial del actual 0; saldo final anterior negativo): un caso.

Consistente con H6 (la validacion de la CMF revisa la columna actual). Queda como evidencia para la consulta por transparencia, sin nombrar fondos.

### D-CU48. Precision v2.8: censo mas muestras al azar (2026-12-23)

**Problema.** La precision de v2.7 (60 casos) tenia intervalos anchos por estrato (53-98% en el mas chico) y medía un motor que despues cambio (D-CU42 a D-CU45). Rehacer una muestra completa en cada version no escala.

**Decision.** La precision se estima por estrato (mecanismo x riesgo de lectura: OCR o ECP): los errores con veredicto exacto vigente (censo: muestras y revisiones anteriores cuyo caso sigue con la misma celda y diferencia) cuentan con su veredicto; los demas, con la precision de la muestra al azar del estrato. Las muestras al azar se juntan por estrato (sacar en dos pasos sin reponer equivale a una sola muestra). IC: Agresti-Coull con correccion por poblacion finita sobre la parte estimada; se informa aparte la cifra solo a ciegas (Wilson). Tres tandas al azar sobre el motor de hoy (tres tandas), mas los 57 de v2.7 que siguen existiendo. "Otro" cuenta como deteccion solo si la nota dice que el documento no se puede determinar. Se emparejan veredictos por clave (rut, anio, columna, estado, linea, |dif| +-1), no por caso_id, que el 04c renumera.

**Efecto.** 152 al azar a ciegas: confirmado 142 (93,4%; IC 88-96%), deteccion 148 (97,4%; 93-99%), atribucion 120 de 126 (95,2%). Estimado sobre los 1.283 errores (446 con veredicto): 91,6% (86-97%) y 97,3% (93-99%). El estrato mas debil es el PDF y el XML difieren (38 de 44; estimado 87,2%, 78-97%), el 58% de los errores. Los 6 fallos de atribucion son todos del 03h (formato contra el modelo CMF; 4 de comision de administracion): el tipo marca al PDF cuando la cifra que no calza con el modelo esta en el XML. Falsos positivos conocidos: 11 (4 lectura, 7 otro). Supuesto: el censo previo no se revisa de nuevo; por eso se publica tambien la cifra solo a ciegas.

### D-CU49. El XML no reemplaza lo impreso; el lector asigna los montos desfasados en vertical (2026-12-24 a 2026-12-28)

**Problema.** El emparejador (`_corregir_corridos`) movia montos a la linea vecina cuando esa linea no era una cuenta, con el XML como confirmacion. Auditar el PDF con el XML de arbitro sesga el resultado: una cifra impresa junto a su glosa podia quedar reemplazada y un error del PDF, oculto.

**Medicion (184).** `herramientas/medir_corridos.py` clasifica cada renglon corregido contra lo leido antes de corregir (que el 03b ahora guarda en `renglones_pdf.csv`): de 32.325 correcciones, 32.286 llenaban una glosa sin montos; 39 renglones en 20 fondo-anio tocaban algo impreso (17 guiones, 22 cifras propias).

**Decision (185).** El XML solo llena una racha de glosas sin ninguna cifra ni guion impreso. Efecto: 39 -> 0 renglones; 9 errores nuevos. En revision, 6 eran lectura (montos impresos unos puntos sobre o bajo su glosa: seis fondo-anio) y 3 diferencias reales de clasificacion sin documento determinado (un fondo, dos anios).

**Decision (186).** En `comun/lector_espacial.py`, antes de la asignacion por cercania, `_asignar_en_orden` arma bloques de glosa (con sus continuaciones) y grupos de montos de las dos columnas (a 5 pt o menos); un tramo son grupos a 30 pt o menos entre si. Si el tramo tiene tantos grupos como bloques, se emparejan en orden cuando el desfase es del mismo signo, de a lo mas `TOL_FILA`, parejo (diferencia de 6 pt o menos) y mueve al menos dos renglones. Si no cuadra entero, se prueba por subtramos entre grupos alineados. En paginas OCR, `=`, `>`, `~` y similares a la altura de una columna cuentan como guion. Tres versiones:
- a: +160 errores falsos en paginas alineadas. Un titulo sin ":" igualaba los conteos y el tramo se corria un renglon. Se rechaza el emparejamiento que mueve un grupo alineado (1 pt o menos) con otra glosa; 1 pt y no 2 porque en OCR un guion queda a 2 pt de la glosa vecina (un caso).
- b: 2 errores falsos en ERI escaneados (dos fondo-anio de 2017): la glosa de la comision de administracion no salio en el OCR y sus montos, en una fila de basura sin letras, se iban a la glosa siguiente.
- c: un solo renglon desfasado no se mueve (podria ser el de una glosa que el OCR no leyo).

**Efecto.** Contra la base del 185 (1.292 errores): salen 7, ninguno nuevo. Las 5 lecturas de desfase, una lectura previa que el 185 resolvia mal con fragmentos de glosa (un EFE escaneado de 2014), y un cruce que pasa a presentacion (D-CU50). Queda una lectura conocida (un fondo-anio de 2017). Errores 1.285, fondo-anio con error 960 (12,9%). El 03b tarda 512 s (477 con el 185). 13 tests en `tests/test_lectura_186.py`, 8 con paginas reales reconstruidas de sus coordenadas, sin titulos con nombres: las 3 alineadas no deben cambiar, las 5 con desfase se corrigen; el 185 pasaba 5 de 11, la primera version 8.

### D-CU50. Cruces: el voto debil del PDF vecino vale solo para su par de cuentas (2026-12-27)

**Problema.** Al pasar el 186, desaparecieron dos cruces confirmados como error del XML en la tanda 3, en la misma celda (ESF, columna anterior, un fondo de 2013). El 186 leyo bien un guion OCR (`>`) en el ESF del anio anterior, y eso activo el voto del PDF vecino con la cuenta vacia en uno de los cruces (un monto chico que el PDF de t reclasifico en el comparativo). Ese voto se agrupaba por celda y arrastro al otro cruce (la cartera), que no comparte cuentas con el y es persistente: cada documento igual a si mismo en los dos anios.

**Decision.** En `03j_cruces.py`, `componente()` agrupa los cruces de una celda que comparten una cuenta (a o b). El voto debil (`pdf_vecino_cero`) se agrupa por componente; los demas votos siguen por celda. En un intercambio (a <-> b) las dos filas son un componente y el voto vale para ambas.

**Efecto.** Persistente 150 -> 151, contradictorio 27 -> 26, XML 381 -> 382; error_cruce +1 (vuelve la cartera); el monto reclasificado queda como presentacion. 2 tests en `tests/test_cruces.py`.
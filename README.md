# Auditoría automatizada de estados financieros de fondos mutuos (CMF Chile)

¿El estado financiero auditado que lee el público es un espejo fiel de lo que la administradora reporta al regulador?

Este proyecto descarga los estados financieros anuales de los fondos mutuos chilenos publicados por la CMF (2011–2025) y los audita en forma automática, con los mismos criterios que usaría un auditor: cuadraturas, consistencia entre documentos y continuidad entre períodos.

> *English summary: an automated audit of ~4,500 annual financial statements of Chilean mutual funds published by the regulator (CMF). It cross-checks the machine-readable XML against the signed PDF, verifies continuity between years, recomputes subtotals of the balance sheet, income statement and cash-flow statement directly from the PDF using word coordinates (OCR for scanned pages), and checks accounting identities across statements. Every flagging rule was validated against the original documents by manual review. Result (v2.6, financial statements): 850 errors in 640 of 4,512 fund-years (128 of them move the fund's net assets, 70 above the fund-type NAV-error threshold), at 97.2% ± 2.3 precision on 243 hand-checked cases; a second, in-progress part checks the notes (cross-references and the content of some notes); v2 also finds accounts swapped in the XML that a figure-by-figure cross-check cannot see, using the notes to the financial statements as a witness, and one contradictory line label in the regulator's own template, copied in 27.6% of the fund-years that print that line. The regulator confirmed it does not check XML against PDF on filing.*

---

## Por qué importa

Cada fondo mutuo entrega a la CMF dos versiones de sus estados financieros:

- un **XML** estructurado, que pasa por las validaciones físicas y lógicas de la CMF, y
- un **PDF** con los estados auditados y firmados, que es lo que lee el inversionista.

Nadie verifica de forma sistemática que digan lo mismo. Consultada por este proyecto, la CMF respondió (noviembre de 2026) que no existe un procedimiento de verificación de correspondencia entre las cifras del XML y las del PDF de un mismo envío al recibirlos. Tampoco se verifica que el "año anterior" que muestra cada reporte coincida con lo que se auditó ese año, ni que el PDF sume.

## En cifras (v2.6, fondos mutuos)

El resultado tiene dos partes. La **parte 1, estados financieros**, revisa los estados entre sí, el XML contra el PDF, la cartola diaria de la CMF y la continuidad entre años; es el titular. La **parte 2, notas** (en desarrollo), revisa si los estados citan bien sus notas y si el contenido de algunas notas cuadra; tiene su propia cobertura y precisión y no entra en las cifras de la parte 1.

### Parte 1: estados financieros

| | |
|---|---|
| estados financieros anuales revisados | **4.512** fondo-año (432 fondos, 27 administradoras, 2011–2025) |
| celdas fondo-año × estado evaluables | 98,4% (17 PDF no se pueden verificar: 0 páginas, solo la opinión del auditor o escaneados sin texto) |
| celdas evaluables sin ningún error | 95,6% |
| **cobertura** de los peldaños de verificación | **97,8%** de los que aplican a cada celda; 94,9% contando el comparativo y la continuidad del último año, que no tienen año siguiente con que compararse |
| **errores**, contados una vez aunque los vean varias etapas | **850**: 425 en el PDF (188 de ellos, un monto impreso en la línea de otra cuenta), 299 en el XML (la mayoría, cuentas cruzadas que el cruce de cifras no ve), 103 cuentas cruzadas en uno de los dos documentos sin poder decir cuál, 23 de continuidad |
| errores de origen (un error arrastrado a otra celda o al año siguiente cuenta una vez) | 684; 162 se propagan a otro estado, al XML o al año siguiente |
| **errores que mueven el activo neto** (activo neto del ESF, ECP, resultado del ERI) | **128** en 122 fondo-año: **70** superan el umbral de error de valor cuota de su tipo de fondo (0,10% money market, 0,25% deuda, 0,50% el resto), 22 desde 0,01%, 36 menos |
| errores de clasificación y otras líneas (no mueven el activo neto) | 722: cuenta equivocada, subtotal del EFE, cuenta cruzada. Tamaño sobre el activo neto: 350 desde 0,6%, 28 desde el umbral del tipo, 344 menos |
| estados financieros distintos del envío diario a la CMF (base del valor cuota) | 16; 15 desde 0,01% del activo neto, 3 sobre el umbral de su tipo |
| fondo-año con al menos un error | **640 (14,2%)** |
| **precisión** (243 casos revisados a mano en siete muestras) | **97,2% ± 2,3** (PDF 98%, ubicación del PDF por testigo 95%, XML 96%, cuentas cruzadas del XML 56/56, documento sin determinar 94%, continuidad 100%) |
| hallazgos que no son error (presentación, reexpresiones, reclasificaciones, desglose distinto, rótulos, ajuste a mercado, conceptos sin cuenta en el XML) | 1.045 en 830 fondo-año (18,4%); con error o hallazgo, 1.266 fondo-año (28,1%) |
| cartera a costo amortizado con cambios en valor razonable en el ERI | 135 fondo-año con el ajuste a mercado de la Circular 1990 (fondos tipo 1: criterio del regulador, no es error); 14 sin esa explicación (medición incoherente) |
| estado financiero publicado como borrador | 1 de 4.510: la marca "BORRADOR" dibujada en todas las páginas del PDF oficial |
| glosa contradictoria del propio modelo CMF ("Otros ingresos de operación pagados") | la copian 1.016 de 3.680 fondo-año que imprimen la cuenta (27,6%), en 11 de 26 administradoras |

### Parte 2: notas (en desarrollo)

| | |
|---|---|
| notas separadas por número | 4.415 fondo-año (97,9%); los PDF escaneados, por OCR |
| líneas del ESF y del ERI que citan su nota | 31.220 (40%); 95 fondo-año remiten a la nota de otra cuenta (13 de 15 confirmadas en la muestra de v2.4) |
| líneas que dejan de citar su nota (NIC 1.113) | 596 líneas en 454 fondo-año: la cuenta cita su nota otro año y este no, el XML tampoco, y la nota está en el PDF (24 de 26 confirmadas). Presentación menor: no entra en el "con error o hallazgo" |
| tabla TIR de compra / mercado de la Circular 1990 | 203 tablas en unos 180 fondo-año tipo 1: 24 errores de la nota (16 con una columna de mercado que no corresponde, 6 invertidas entre un año y el siguiente, 2 mal restadas), 3 desviaciones sobre el 0,1% sin ajustar, 4 que suman las brechas en valor absoluto |
| nota de cuotas en circulación | legible en 2.730 de 4.346 notas: 12 donde valor cuota × cuotas no da el monto impreso (error de la nota, 5 de 6 confirmados), 83 donde una serie de la nota no da el cierre del ECP |
| información estadística (fila de diciembre) | cuadra con el ESF en 3.846 de 4.334; donde total activo y activo neto se distinguen, la columna "Total de activos" es el total activo en el 96% y el activo neto en el 3,5% |
| total parte 2 | 36 errores en 36 fondo-año; 185 hallazgos; 218 fondo-año con error o hallazgo (4,8%), 143 de ellos sin caso en la parte 1 |

La **gravedad** separa primero lo que mueve el activo neto, que es lo que el partícipe lee como el valor de su cuota, de los errores de clasificación, que no lo mueven. Una cartera puesta en la cuenta equivocada siempre supera el 0,6% del activo neto: su tamaño es un dato, no una consecuencia. El impacto mide cada error contra el activo neto del fondo (el mayor de las dos columnas del año) y el umbral de su tipo de fondo, tomado de la Nota 1 de los estados financieros (95% de los fondo-año; el resto usa 0,50%). Los umbrales son los de la industria local para errores de valor cuota, más estrictos que la referencia europea (CSSF 24/856: 0,20 / 0,50 / 1%). Nuestros errores son de lo informado, no del cálculo diario del valor cuota: un error sobre el umbral significa que el estado financiero informa mal una cifra en una magnitud que un auditor consideraría material, no que el valor cuota con que operaron los partícipes estuviera mal.

Un **error** es una cifra que no cuadra con su propio documento, que difiere entre documentos cuando uno de ellos es demostrablemente el malo, o un monto impreso en la línea de otra cuenta. Por administradora, la tasa de celdas con error (parte 1) es 3,79%: comparando el intervalo de confianza de cada una con esa tasa, 6 están por debajo (0,94–2,53%), 3 por encima (5,14–9,30%), 6 no se distinguen y 12 tienen pocas celdas para decirlo. No se publican resultados por fondo ni por administradora (ver *Uso responsable*). Las cifras salen de `consolidacion/05_resumen.py`; el contraste de los hallazgos con NIC 1, NIC 7 y NIIF 9 está en [`docs/contraste_ifrs.md`](docs/contraste_ifrs.md). Las cifras de cada versión anterior quedan en su tag (`v1-fm` a `v2.5-fm`); qué cambió en cada una, en [`docs/CAMBIOS.md`](docs/CAMBIOS.md).

## Cómo funciona

El pipeline (`run.py`) corre en cinco bloques:

1. **Extracción:** descarga el XML y el PDF de cada fondo-año desde la CMF y pasa el XML a tablas.
2. **Lectura del PDF por posición:** reconstruye ESF, ERI, EFE y ECP desde las coordenadas de cada palabra (OCR con Tesseract para las páginas escaneadas), sin usar el XML para leer.
3. **Validaciones:** subtotales, identidades entre estados, cruce espejo XML ↔ PDF, comparativos contra el año siguiente, continuidad, formato contra el modelo CMF, testigos externos (cartola diaria, notas) y contenido de algunas notas.
4. **Consolidación:** junta las señales de todas las etapas en casos únicos, une cada error con sus efectos (error de origen) y mide su impacto contra el activo neto.
5. **Revisión:** ficha Excel por caso (XML, PDF y año anterior lado a lado) para la verificación manual.

La tabla completa de etapas y scripts está en [`docs/etapas.md`](docs/etapas.md); los resultados de cada etapa por sí sola, en [`docs/resultados_por_etapa.md`](docs/resultados_por_etapa.md); cada regla y el caso que la originó, en [`docs/decisiones.md`](docs/decisiones.md).

## Validación

**Precisión del conteo final (04c).** Siete muestras aleatorias estratificadas por tipo de error; las últimas cubren los tipos nuevos (cuentas cruzadas del XML, testigo de la nota, cuentas cruzadas con testigo del PDF o sin documento determinado). Un caso cuenta como confirmado si el error está en el documento que dice su tipo; para las cuentas cruzadas sin documento determinado, si es error de alguno de los dos. Los veredictos anteriores valen para los casos que siguen existiendo hoy con el mismo tipo (243 de 268).

| tipo | errores | revisados | confirmados | precisión (IC 95%) |
|---|---|---|---|---|
| error del PDF (etapas de v1, comparativo y nota de la Circular 1990) | 277 | 86 | 84 | 98% (92–99%) |
| error del PDF: cifra en otra cuenta, con testigo (03j) | 166 | 22 | 21 | 95% (78–99%) |
| error del XML (etapas de v1) | 86 | 45 | 43 | 96% (85–99%) |
| error del XML: cuentas cruzadas (03j) | 210 | 56 | 56 | 100% (94–100%) |
| cuenta cruzada, documento sin determinar (03j) | 102 | 16 | 15 | 94% (72–99%) |
| continuidad | 23 | 18 | 18 | 100% (82–100%) |
| **total** | **866**³ | **243** | **237** | **97,2% ± 2,3**⁴ |

Los 24 errores de la nota de la Circular 1990 (03q) entran al estrato del PDF sin estar en sus muestras; se revisaron 3 a mano, los tres confirmados. La precisión del estrato se recalcula con la próxima muestra.

³ Dos cuentas cruzadas sin documento determinado que además ven otras etapas no tienen casos revisados y no entran al estimador.

En las dos primeras muestras se volvieron a mirar casos no confirmados (nunca los confirmados), lo que solo puede subir la cifra. Las siguientes se revisaron en una sola pasada, sin volver sobre ningún veredicto. Lo no confirmado son diferencias de presentación entre PDF y XML sin un documento demostrablemente malo.

⁴ Precisión ponderada por el número de errores de cada estrato (los estratos se muestrearon con tamaños distintos). La proporción simple de la muestra es 237/243 = 97,5%.

La validación de cada etapa por separado está en [`docs/resultados_por_etapa.md`](docs/resultados_por_etapa.md#validación-por-etapa).


## Hallazgos de método

**1. El cruce por números tiene un punto ciego.** Buscar cada cifra del XML en el PDF no detecta un error si el valor equivocado coincide con otra cifra del documento, porque no queda ningún monto huérfano. Por eso el 03b no busca cifras: **reconstruye cada estado y verifica que sume**. Medido: de 70 fondo-año con error estructural en el PDF, **35 no aparecen** entre los candidatos del cruce espejo. Lo mismo con el 03c: de 40 fondo-año con una identidad rota en el PDF, **30 no son candidatos** del cruce espejo; y de 29 con la identidad rota solo en el XML, 19 tampoco. Y con el 03d: de 57 fondo-año con error del PDF en el ECP, **37 no son candidatos** del cruce espejo.

**2. Leer el PDF por posición, no por texto.** La primera versión del 03b leía el texto extraído y acumuló reglas por cada plantilla de AGF: números de nota, montos partidos por la extracción, negrita simulada, glosas en dos líneas. Además usaba el XML para decidir cómo leer el PDF, y **auditar un documento usando como árbitro al documento auditado sesga el resultado**. La versión final usa la geometría de la página:

- los trozos de un monto están pegados (< 1 pt) y las columnas separadas por 70–90 pt;
- la columna de cada monto se decide por su borde derecho;
- el signo es el paréntesis o guion pegado (< 6 pt).

Con eso, el ruido de lectura cayó a la mitad y la ubicación de subtotales subió de 96% a 98,7%, sin usar el XML para leer.

**3. Que cuadre no significa que se leyó bien.** En 2011, primer año con NIIF, el estado de situación trae tres columnas: el año, el anterior y el balance de apertura. El lector tomaba las dos de la derecha (anterior y apertura) y, como cada columna suma por sí sola, el 03b no veía nada raro; además, al no coincidir con el XML, la búsqueda del total seguía hasta una nota de transición con cifras parecidas. Lo destapó el 03c, porque el efectivo del ESF dejaba de calzar con el EFE en un solo año. Corregido el lector (se reconoce la fila de fechas "2011 · 2010 · 2010"), las diferencias del ESF contra el XML en el 03b bajaron a la mitad.

**4. Un patrón limpio en el tiempo también puede ser nuestro.** El cruce efectivo ESF = saldo final EFE del XML fallaba en la columna actual entre 2011 y 2015 (12 a 20 casos por año) y nunca desde 2016: parecía el año en que el regulador empezó a validarlo. Al contar cuántos XML traían el código del saldo final, faltaban exactamente esos casos. 76 XML de esos años escriben el código con un espacio al final (`SaldoFinalDeEfectivoYEfectivoEquivalente `), el parser no lo reconocía y la identidad comparaba contra un saldo vacío. Se corrige limpiando los códigos al leer el XML. Corregido eso, apareció una segunda capa: esos mismos 76 XML presentan el flujo de efectivo por método indirecto, con su propia taxonomía: el aumento neto y los flujos netos tienen otros códigos, que además el asignador de estados no reconocía como del EFE. La identidad del EFE fallaba porque tomaba como cero el término que no encontraba. Con ambas plantillas reconocidas, las identidades del EFE se evalúan en los 4.512 XML y no fallan en ninguno. Antes de atribuir un patrón a una política, hay que descartar que sea un cambio de formato de los datos.

**5. Una regla de lectura puede abrir una puerta y cerrar otra.** Para leer el saldo inicial titulado "al 31 de diciembre del año anterior" (que es correcto), el 03d pasó a abrir un bloque con cualquier fila de activo neto. La cobertura subió, pero en plantillas donde la fila de inicio no se reconocía, el bloque abría con el cierre de un año y sumaba los movimientos del otro. Se notó porque los errores del PDF subieron de 40 a 53 con un patrón nuevo concentrado (saldo inicial distinto del XML). Desde entonces cada cambio de lectura se mide contra la lista de errores, no solo contra la cobertura; con la regla corregida (un cierre que viene después de movimientos no abre bloque) volvieron a 39 y la cobertura subió de 86,5% a 92,4%. Las causas que quedaban se priorizaron con una muestra del 10% por motivo, una administradora distinta por caso, y se arreglaron solo los patrones con tres o más casos en dos o más administradoras.

**6. Contar casos, no líneas, y usar un tercer documento como testigo.** El 07 marcaba un comparativo del XML modificado sin poder decir si era una reexpresión legítima o un error. Con los dos PDF como testigos, cuando ambos coinciden y el XML no, el que está mal es el XML (10/10 en revisión). Y un error en un total se repite en cada línea que lo arrastra: agrupar las señales con la misma diferencia redujo 1.147 señales a 351 casos, que es lo que se revisa y se cuenta.

**7. Cada cambio de lectura se mide contra la lista de errores, no solo contra la cobertura.** Antes y después de cada regla se compara qué líneas se ubican, qué errores aparecen o desaparecen y qué casos cambian. Un ejemplo: en una plantilla, el último dígito de cada monto venía apilado en una sola palabra y la columna del año anterior se leía como actual. La primera reparación sacó seis artefactos de lectura, pero creó dos errores falsos en otra plantilla, donde los glifos duplicados para simular negrita tenían una forma parecida. Se acotó dos veces, hasta que dejó de abrir errores. Con ese control, el resultado del ERI ubicado subió de 4.255 a 4.346 fondo-año y los casos bajaron de 355 a 351 (cuatro eran lectura nuestra), sin errores nuevos.

**8. Saber que no suma no dice qué cifra está mala.** Cuando un subtotal del PDF no es la suma de sus líneas, el 03g sigue la cadena como en una auditoría (suma vertical, el nivel superior, el amarre con el balance): si el aumento neto y el saldo de efectivo cierran con la suma de las líneas, el subtotal impreso es el malo; si cierran con el impreso, es una línea. Antes de llamarlo error se descartan las firmas de lectura (signo, OCR, fila desplazada, una línea con el doble de la diferencia, redondeo por moneda). Dos pruebas resultaron útiles: un solo dígito distinto en una página de texto (la lectura de texto falla por estructura, no cambiando un dígito) y la misma cifra impresa en el informe del año y en el comparativo del siguiente (dos archivos distintos con el mismo número: lo escribió el emisor). Con eso apareció un error que el 03b daba por lectura. El marco general es la localización de errores de Fellegi y Holt (1976): el mínimo de cifras que hay que cambiar para que se cumplan todas las reglas.

**9. Materialidad.** Como en una auditoría real, las diferencias iguales o menores a un umbral se registran como observación pero no se revisan: 100 en fondos en pesos (montos en M$) y 1 en fondos en otra moneda. Es una sola definición (`config.py`) que usan el cruce espejo (04), la estructura (03b) y las identidades (03c).

## Limitaciones

- **PDF escaneados:** se leen con OCR (Tesseract). El 10% de los subtotales escaneados que no cuadra se trata como lectura, nunca como error, así que en esos documentos el método puede no ver un error real.
- **Comparativos (03e/04b):** 12 líneas por fondo-año; el ECP y el detalle línea a línea todavía no entran a los casos. Lo que el 03c marca como dudoso (OCR o línea ubicada solo por glosa) se trata como lectura: de las marcadas por glosa, 1 de 10 era un error real.
- **ERI con montos de 1–2 dígitos** (unos 40 fondo-año casi sin actividad): las columnas no se forman y el ERI no se ubica. Cualquier diferencia ahí sería inmaterial.
- **ECP:** se verifica el 92,3% de los fondo-año; en 436 de ellos solo la columna Total, porque en la lectura las series no suman al Total. El resto (346) queda sin verificar: plantilla 235, sin texto 51, OCR 35, documento 25. Las series no se comparan con el XML una a una (sus nombres no coinciden entre documentos); una serie mal impresa se detecta solo cuando rompe a la vez su columna y la suma de su fila.
- **2011:** algunas plantillas del primer año NIIF tienen un encabezado que el lector aún no reconoce; esos casos quedan como lectura, no como error.
- **Solo fondos vigentes** (sesgo de supervivencia) y **solo el último envío** de cada fondo-año (los reenvíos no son observables).
- **El cruce detecta desacuerdo, no culpa.** Cuál de los dos documentos tiene el error se determina con un tercer punto (el otro documento, el comparativo del año siguiente, el amarre entre estados) y, en las muestras, en revisión manual.
- **El conteo es por celda:** un error que se arrastra a varias celdas cuenta en cada una; el 04e lo une a su origen (684 errores de origen para 850 errores) cuando la diferencia es la misma. Un arrastre que suma otra diferencia en el camino queda como dos errores.
- **La precisión se midió con 243 casos:** los límites inferiores por tipo van de 72% (cuentas cruzadas sin documento determinado, 16 revisados) a 94% (cuentas cruzadas del XML). Los hallazgos que no son error tienen precisión medida solo en una muestra de 36.
- **Cuentas cruzadas sin documento determinado (103):** se sabe que uno de los dos documentos está mal, no cuál; en la muestra, 12 eran del XML y 3 del PDF. Las que solo tienen como testigo al PDF del año vecino (57) siguen como hallazgo hasta medirlas.
- **Cobertura:** 97,8% de los peldaños que aplican. Lo que falta (2,2 puntos): ECP que no se pudo verificar 0,94 (0,77 por plantilla), PDF que no es del fondo-periodo 0,45, OCR 0,35, peldaños que dependen de otro estado o año 0,24, ECP escaneado sin OCR útil 0,21.
- **Cuentas cruzadas en el XML:** se cuentan como error porque el XML no dice lo mismo que su propio PDF. Las que se repiten en tres o más fondos de una administradora el mismo año (51 de 242 celdas) son un mapeo sistemático del XML de esa administradora, no errores independientes.
- **Notas:** 259 fondo-año no se pudieron partir en notas (163 sin texto); la referencia de nota se lee en una minoría de las cuentas cruzadas (el EFE no cita notas).

## Uso responsable

Los resultados son **observaciones técnicas sobre documentos públicos**, no imputaciones. Este repositorio no publica nombres de administradoras ni de fondos asociados a observaciones: en la documentación, las administradoras aparecen como "AGF A", "AGF B"… y los fondos como "F01", "F02"…, con claves que se mantienen fuera del repositorio. Los casos conocidos que usa la validación automática tampoco se versionan. Ningún caso se discute sin verificación manual contra el documento original.

## Cómo correrlo

```bash
python -m venv .venv && source .venv/Scripts/activate     # Windows/Git Bash; en Linux: .venv/bin/activate
pip install -r requirements.txt
python run.py --lista          # etapas disponibles
python run.py                  # pipeline completo (la descarga es lenta y reanudable)
python run.py --solo 03b       # una etapa
python run.py --desde 04       # desde una etapa en adelante
pytest -q                      # tests (no requieren datos ni red)
```

El OCR requiere Tesseract instalado (con el idioma español); si no está, la etapa se omite con un aviso. Los datos van en la carpeta definida por `CMF_HOME` (variable de entorno).

Los datos (`data/`) y las planillas de verificación manual (`verificacion/`) no se versionan.

## Estructura

```
run.py                      orquestador del pipeline
config.py                   rutas y parámetros compartidos (materialidad)
extraccion/                 01 descarga, 02 parser del XML, 03k tipo de fondo, 03n notas y su OCR
validaciones/fidelidad/     03 cruce espejo, 03a coordenadas y OCR, 03f documento
validaciones/estructura/    03b subtotales, 03c identidades, 03d ECP, 03e comparativos, 03g localización
validaciones/formato/       03h formato, 03l medición, 03q Circular 1990, 03r referencias, 03s cuotas, 03t borrador
validaciones/testigos/      03i cartola diaria CMF, 03j cuentas cruzadas
validaciones/continuidad/   07 comparativo vs año anterior e identidades del XML
consolidacion/              04 candidatos, 04b casos, 04c conteo único, 04d escalera, 04e origen, 04f impacto, 05 resumen, 06 ficha
motor/                      hechos del XML y del PDF, lecturas y reglas comunes
catalogo/                   cuentas e identidades del modelo CMF, como datos
comun/                      lectores por coordenadas, OCR, secciones, emparejamiento
herramientas/               diagnósticos y revisión manual asistida
tests/                      tests unitarios (pytest)
docs/                       decisiones, cambios por versión, etapas, resultados por etapa, contraste IFRS, mapa
```

---

Autor: Nicolás Valdenegro H. — Contador Auditor. Proyecto personal de portafolio en análisis de datos.

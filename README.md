# Auditoría automatizada de estados financieros de fondos mutuos (CMF Chile)

[![tests](https://github.com/Nicovh-Analytics/cmf-eeff-consistencia/actions/workflows/tests.yml/badge.svg?branch=v2-motor)](https://github.com/Nicovh-Analytics/cmf-eeff-consistencia/actions/workflows/tests.yml)

¿El estado financiero auditado que lee el público es un espejo fiel de lo que la administradora reporta al regulador?

Este proyecto descarga los estados financieros anuales de los fondos mutuos chilenos publicados por la CMF (2011–2025), de los fondos vigentes y de los que ya no existen, y los audita en forma automática, con los mismos criterios que usaría un auditor: cuadraturas, consistencia entre documentos y continuidad entre períodos.

> *English summary: an automated audit of 7,430 annual financial statements of Chilean mutual funds published by the regulator (CMF), 2011–2025, including the 653 funds that no longer exist. It cross-checks the machine-readable XML against the signed PDF, verifies continuity between years, recomputes subtotals of the balance sheet, income statement and cash-flow statement directly from the PDF using word coordinates (OCR for scanned pages), and checks accounting identities across statements. 7,418 fund-years (99.8%) can be read; of the other 12, 8 published PDFs do not contain the financial statements at all. Result (v2.9, financial statements): 1,285 errors in 960 of the 7,418 readable fund-years (12.9%); 217 of them move the fund's net assets, 125 above the fund-type NAV-error threshold. A blind, stratified review of 152 errors confirmed 93% with the faulty document identified (95% CI 88–96%) and 97% as real discrepancies (93–99%); weighted over all errors, 92% (86–97%). A second review shows the rates for scanned documents are a floor. One contradictory line label in the regulator's own template is copied in 29.7% of the fund-years that print that line. The regulator confirmed it does not check XML against PDF on filing.*

---

## Por qué importa

Cada fondo mutuo entrega a la CMF dos versiones de sus estados financieros:

- un **XML** estructurado, que pasa por las validaciones físicas y lógicas de la CMF, y
- un **PDF** con los estados auditados y firmados, que es lo que lee el inversionista.

Nadie verifica de forma sistemática que digan lo mismo. Consultada por este proyecto, la CMF respondió (noviembre de 2026) que no existe un procedimiento de verificación de correspondencia entre las cifras del XML y las del PDF de un mismo envío al recibirlos. Tampoco se verifica que el "año anterior" que muestra cada reporte coincida con lo que se auditó ese año, ni que el PDF sume.

## En cifras (v2.9, fondos mutuos)

Las cifras se presentan como un embudo: primero qué documentos existen, luego cuáles se pueden leer y por qué no los demás, y recién sobre lo legible, cuántos tienen errores y hallazgos. El resultado tiene dos partes. La **parte 1, estados financieros**, revisa los estados entre sí, el XML contra el PDF, la cartola diaria de la CMF y la continuidad entre años; es el titular. La **parte 2, notas** (en desarrollo), revisa si los estados citan bien sus notas y si el contenido de algunas notas cuadra; tiene su propia cobertura y no entra en las cifras de la parte 1.

### 1. Universo

| | |
|---|---|
| fondos mutuos en el listado de la CMF | 1.555: 447 vigentes y 1.108 que ya no existen |
| fondos con estados financieros anuales publicados | **1.085** (432 vigentes, 653 no vigentes), de 30 administradoras |
| estados financieros anuales (fondo-año) | **7.430**, 2011–2025: 4.512 de fondos vigentes y 2.918 de fondos que ya no existen |
| reenvíos y años sin informar | ninguno observable: la CMF publica solo el último envío, y ningún fondo deja de informar un año para volver después |

Incluir los fondos que ya no existen corrige el sesgo de supervivencia de las versiones anteriores, que solo miraban los vigentes: un fondo que se liquida o se fusiona deja de estar en el listado de vigentes junto con todos sus estados financieros.

### 2. Qué se puede leer

Cada fondo-año recibe un solo motivo, el primer filtro que no pasa (`herramientas/inventario.py`):

| | fondo-año | |
|---|---|---|
| **legible** | **7.418 (99,8%)** | 6.811 con texto nativo, 468 escaneados completos (OCR), 139 mixtos (alguna página escaneada) |
| no legible: no hay un PDF que comparar | 2 | el sitio de la CMF entrega un archivo de error en vez del PDF; tampoco está en el sitio de la administradora |
| no legible: **el PDF publicado no trae los estados** | **8** | trae solo las notas, o una o dos páginas con la opinión del auditor. Es un hallazgo del documento: el XML existe, pero el PDF que lee el público no tiene los estados |
| no legible: lectura nuestra | 2 | los estados están, pero el lector no los arma (un balance de una columna con tres montos, un escaneado de 93 páginas) |

Diez PDF de 2021 tampoco se podían bajar desde la CMF ("acción no permitida"); ocho se obtuvieron del sitio de su administradora. Sobre los legibles, el 98,5% de las celdas fondo-año × estado se pueden evaluar, y la cobertura de los peldaños de verificación que aplican a cada celda es **97,8%** (93,4% contando el comparativo y la continuidad del último año, que no tienen año siguiente con que compararse).

### 3. Errores y hallazgos, sobre lo legible

#### Parte 1: estados financieros

| | |
|---|---|
| **errores**, contados una vez aunque los vean varias etapas | **1.285**: 660 en el PDF (254 de ellos, un monto impreso en la línea de otra cuenta), 433 en el XML (la mayoría, cuentas cruzadas que el cruce de cifras no ve), 162 cuentas cruzadas en uno de los dos documentos sin poder decir cuál, 30 de continuidad |
| fondo-año con al menos un error | **960: 12,9% de los legibles** (17,3 errores por cada 100 fondo-año) |
| cómo se detectaron | 744 el PDF y el XML difieren; 417 un documento no cuadra por dentro; 91 difieren entre años; 33 de formato, documento o contra la CMF |
| documentos que no cuadran por dentro | el PDF en 317 fondo-año (4,3%); el XML en 53 (0,7%) |
| errores de origen (un error arrastrado a otra celda o al año siguiente cuenta una vez) | 1.044; 236 se propagan a otro estado, al XML o al año siguiente |
| **errores que mueven el activo neto** (activo neto del ESF, ECP, resultado del ERI) | **217** en 208 fondo-año: **125** superan el umbral de error de valor cuota de su tipo de fondo (0,10% money market, 0,25% deuda, 0,50% el resto), 49 desde 0,01%, 43 menos |
| errores de clasificación y otras líneas (no mueven el activo neto) | 1.068: cuenta equivocada, subtotal del EFE, cuenta cruzada. Tamaño sobre el activo neto: 523 desde 0,6%, 42 desde el umbral del tipo, 503 menos |
| errores bajo el umbral del activo neto que pesan en su propia línea | 392 de 533 son el 10% o más de la línea donde están (EFE 152, ESF 142, ERI 98); casi todos, un monto en la línea equivocada |
| estados financieros distintos del envío diario a la CMF (base del valor cuota) | 28; 26 desde 0,01% del activo neto, 3 sobre el umbral de su tipo |
| **precisión** (152 errores revisados a ciegas, al azar por estrato; medida en v2.8) | **93%** con el documento malo identificado (142 de 152; IC 95% 88–96%); **97%** son diferencias reales (148; 93–99%); sobre todos los errores, 92% (86–97%) y 97% (93–99%); el tipo apunta al documento correcto en 120 de 126 |
| hallazgos que no son error (presentación, reexpresiones, reclasificaciones, desglose distinto, rótulos, ajuste a mercado, conceptos sin cuenta en el XML) | 1.648 (8 de ellos, el PDF publicado sin estados); 1.309 fondo-año legibles tienen alguno (17,5%); con error o hallazgo, **26,2%** de los legibles |
| estado financiero publicado como borrador | 1: la marca "BORRADOR" dibujada en todas las páginas del PDF oficial |
| glosa contradictoria del propio modelo CMF ("Otros ingresos de operación pagados") | la copian 1.825 de 6.145 fondo-año que imprimen la cuenta (29,7%), en 14 de 28 administradoras |

**Por cómo se leyó el documento**, la tasa de fondo-año con error es 13,5% en los PDF con texto, 12,2% en los mixtos y 4,9% en los escaneados. La de los escaneados es un **piso**, no una señal de que esos estados estén mejor: lo que en una página escaneada no cuadra se trata como lectura, y una muestra de esas cifras encontró un 13% de errores reales (4 de 30, IC 5–30%). Por vigencia: 14,0% en los fondos vigentes y 11,2% en los que ya no existen.

**Por año**, la tasa de fondo-año con error es 9–10% en 2011–2012, los años con más escaneados (23–30% de los legibles); entre 13% y 16% en casi todos los años de 2013 a 2022 (2018: 9,9%), y 10–13% en 2023–2025.

#### Parte 2: notas (en desarrollo)

| | |
|---|---|
| notas separadas por número | 7.138 fondo-año (96,1%); los PDF escaneados, por OCR |
| líneas del ESF y del ERI que citan su nota | 48.875 de 122.187 (40%); 269 líneas en 139 fondo-año remiten a la nota de otra cuenta |
| líneas que dejan de citar su nota (NIC 1.113) | 945 líneas en 700 fondo-año: la cuenta cita su nota otro año y este no, el XML tampoco, y la nota está en el PDF. Presentación menor: no entra en el "con error o hallazgo" |
| tabla TIR de compra / mercado de la Circular 1990 | en 304 de 979 fondo-año tipo 1 (346 tablas): 40 errores de la nota (29 con una columna de mercado que no corresponde, 8 invertidas entre un año y el siguiente, 3 mal restadas), 9 desviaciones sobre el 0,1% sin ajustar, 5 que suman las brechas en valor absoluto |
| nota de cuotas en circulación | 18 donde valor cuota × cuotas no da el monto impreso (error de la nota); 102 donde una serie de la nota no da el cierre del ECP |
| información estadística (fila de diciembre) | cuadra con el ESF en 6.118 de 6.266 legibles; donde total activo y activo neto se distinguen, la columna "Total de activos" es el total activo en el 95% y el activo neto en el 5% |
| total parte 2 | 58 errores en 58 fondo-año; 255 hallazgos; 308 fondo-año con error o hallazgo (4,2% de los legibles), 206 de ellos sin caso en la parte 1 |

La **gravedad** separa primero lo que mueve el activo neto, que es lo que el partícipe lee como el valor de su cuota, de los errores de clasificación, que no lo mueven. Una cartera puesta en la cuenta equivocada siempre supera el 0,6% del activo neto: su tamaño es un dato, no una consecuencia. El impacto mide cada error contra el activo neto del fondo (el mayor de las dos columnas del año) y el umbral de su tipo de fondo, tomado de la Nota 1 de los estados financieros (el resto usa 0,50%). Los umbrales son los de la industria local para errores de valor cuota, más estrictos que la referencia europea (CSSF 24/856: 0,20 / 0,50 / 1%). Nuestros errores son de lo informado, no del cálculo diario del valor cuota: un error sobre el umbral significa que el estado financiero informa mal una cifra en una magnitud que un auditor consideraría material, no que el valor cuota con que operaron los partícipes estuviera mal.

Un **error** es una cifra que no cuadra con su propio documento, que difiere entre documentos cuando uno de ellos es demostrablemente el malo, o un monto impreso en la línea de otra cuenta. Por administradora, la tasa de celdas con error (parte 1) es 3,48%: comparando el intervalo de confianza de cada una con esa tasa, 10 están por debajo (0,34–2,48%), 6 por encima (4,65–10,89%), 3 no se distinguen y 11 tienen pocas celdas para decirlo. No se publican resultados por fondo ni por administradora (ver *Uso responsable*). Las cifras salen de `consolidacion/05_resumen.py` y `herramientas/inventario.py`; el contraste de los hallazgos con NIC 1, NIC 7 y NIIF 9 está en [`docs/contraste_ifrs.md`](docs/contraste_ifrs.md). Las cifras de cada versión anterior quedan en su tag (`v1-fm` a `v2.7-fm`); qué cambió en cada una, en [`docs/CAMBIOS.md`](docs/CAMBIOS.md).

## Cómo funciona

El pipeline (`run.py`) corre en cinco bloques:

1. **Extracción:** descarga el XML y el PDF de cada fondo-año desde la CMF y pasa el XML a tablas.
2. **Lectura del PDF por posición:** reconstruye ESF, ERI, EFE y ECP desde las coordenadas de cada palabra (OCR con Tesseract para las páginas escaneadas, con un rescate para los PDF donde el texto no ubica los estados), sin usar el XML para leer (con una excepción acotada, ver *Limitaciones*).
3. **Validaciones:** subtotales, identidades entre estados, cruce espejo XML ↔ PDF, comparativos contra el año siguiente, continuidad, formato contra el modelo CMF, testigos externos (cartola diaria, notas) y contenido de algunas notas.
4. **Consolidación:** junta las señales de todas las etapas en casos únicos, une cada error con sus efectos (error de origen) y mide su impacto contra el activo neto.
5. **Revisión:** ficha Excel por caso (XML, PDF y año anterior lado a lado) para la verificación manual.

Antes de muestrear se diagnostica la base, no se corrige caso a caso: el inventario dice qué se puede leer y por qué no lo demás, y tres diagnósticos (`herramientas/diag_lectura.py`, `diag_plantilla.py`, `diag_sin_estados.py`) clasifican cada diferencia entre el PDF y el XML por su huella (un dígito, otra columna, otra fila, monto no leído, página completa) para corregir lo sistemático del lector primero y revisar a mano solo lo que queda.

La tabla completa de etapas y scripts está en [`docs/etapas.md`](docs/etapas.md); los resultados de cada etapa por sí sola, en [`docs/resultados_por_etapa.md`](docs/resultados_por_etapa.md); los parámetros del lector del PDF y del OCR y cuánto rinde, en [`docs/lectura.md`](docs/lectura.md); cada regla y el caso que la originó, en [`docs/decisiones.md`](docs/decisiones.md).

## Validación

**Precisión del conteo final (v2.8).** 152 errores de la parte 1 sacados al azar dentro de cada estrato (cómo se detectaron × riesgo de lectura: OCR o ECP), en cuatro muestras: la de v2.7 y tres tandas sobre el motor de hoy, sin repetir casos. Se revisaron a ciegas: la ficha muestra el PDF, el XML y las sumas de cada uno, pero no el tipo de error que asignó el pipeline. Cada caso tiene uno de cinco veredictos: error del PDF, error del XML, error de los dos, lectura nuestra (falso positivo) u otro. "Otro" cuenta como diferencia real solo si la revisión dejó escrito que el documento malo no se puede determinar.

| cómo se detectó | errores en v2.8 | con veredicto | al azar | error con el documento identificado | diferencia real | estimado sobre todos los errores |
|---|---|---|---|---|---|---|
| el documento no cuadra por dentro | 417 | 199 | 49 | 47 (96%; IC 86–99%) | 47 | 98,1% (94–99) |
| el PDF y el XML difieren | 742 | 146 | 44 | 38 (86%; 73–94%) | 42 | 87,2% (78–97) |
| difieren entre años | 91 | 69 | 30 | 29 (97%; 83–99%) | 30 | 96,0% (93–97) |
| formato, documento, contra la CMF | 33 | 32 | 29 | 28 (97%; 83–99%) | 29 | 96,9% |
| **total** | **1.283** | **446** | **152** | **142: 93% (IC 88–96%)** | **148: 97% (93–99%)** | **91,6% (86–97)** |

El estimado junta los 446 errores que ya tienen veredicto (las cuatro muestras y revisiones anteriores cuyo caso sigue igual) con la precisión de la muestra al azar de cada estrato para los 837 que no lo tienen; el intervalo es el de la parte estimada. La muestra se tomó sobre el conteo de v2.8; en v2.9 salieron 2 de esos errores (una lectura y un cambio de cuenta del comparativo) y entraron 4 (3 diferencias de clasificación y una lectura conocida), y no se volvió a muestrear. Queda bajo la cifra a ciegas porque el estrato más débil, el PDF y el XML difieren, es el 58% de los errores y el que tiene menos revisados. Por gravedad, a ciegas: 73 de 79 materiales (92%) y 69 de 73 inmateriales (95%). Los 11 falsos positivos conocidos son 4 lecturas nuestras y 7 "otro": diferencias que no son error (como una reclasificación del comparativo revelada en nota) o que la revisión no pudo establecer. Los 6 casos en que el tipo apunta al documento equivocado son todos del chequeo de formato contra el modelo CMF (4 de ellos, la comisión de administración): el formato marca al PDF cuando la cifra que no calza está en el XML.

**Lo que se escapa en los escaneados.** El pipeline trata como lectura lo que no cuadra en una página escaneada. Para medir cuánto error real esconde eso, se revisaron 30 de esas cifras (una por fondo-año, estratificadas por la huella que deja la diferencia): 4 eran errores reales (13%; IC 5–30%), dos de ellos un rótulo que el 03d ya cuenta como hallazgo. Las tasas de los años y documentos escaneados son por eso un piso.

La muestra de v2.6 (243 casos en siete muestras estratificadas por tipo de error, 97,2% ± 2,3) medía otra versión del motor, sin los fondos que ya no existen ni los errores que hoy se detectan; queda como referencia en el tag `v2.6-fm`. La validación de cada etapa por separado está en [`docs/resultados_por_etapa.md`](docs/resultados_por_etapa.md#validación-por-etapa).


## Hallazgos de método

Cada cifra de esta sección es la de la versión en que se midió.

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

**9. Diagnosticar la base antes de muestrear.** Revisar casos al azar descubre los problemas de lectura de a uno; clasificar todas las diferencias por su huella los muestra juntos. Antes de la muestra de los escaneados, las 3.943 cifras del PDF distintas de su XML se clasificaron por huella y por tres evidencias independientes: la otra versión impresa de la misma cifra (el comparativo del año siguiente), la confianza del OCR y qué fracción de la página difiere. Aparecieron cinco patrones con su causa: la nota de transición a IFRS tomada como estado en 2011, el encabezado de tres columnas de 2011 a dos alturas o centrado sobre columnas anchas, el borde de la tabla pegado al monto en el OCR, un monto partido en dos palabras por un espacio entre grupos de miles, y los montos del ECP escaneado unos puntos fuera de la línea de su glosa. Corregidos, las cifras escaneadas distintas del XML bajaron de 3,2% a 1,4%, la columna equivocada en OCR de 161 a 5, y el ECP escaneado leído subió 27%. El número de errores no cambió (1.289 → 1.290): esos problemas ya quedaban como lectura y no inflaban el conteo. La confusión más frecuente de Tesseract (el 8 leído como 3) casi no la corrige un segundo OCR con otras variantes (55 → 51): la comete con confianza alta, así que se clasifica como lectura por su par de dígitos, no por la confianza.

**10. El PDF publicado puede no traer los estados.** De los 20 fondo-año donde ningún estado se ubicaba, el diagnóstico paso a paso separó cinco causas: un caché dañado al copiar los datos (2); PDF con las notas en texto y los estados escaneados, escaneados donde el texto del OCR apuntaba a páginas de notas, o un fondo de once días con montos de dos dígitos que el filtro de páginas descartaba (6, recuperados con OCR); sin PDF (2); estados presentes que el lector no arma (2), y **8 PDF publicados sin los estados**: cuatro de 2011 de una misma plantilla traen solo las notas, y cuatro traen una o dos páginas. Para el público, ese fondo-año no tiene estados financieros, aunque el XML sí los tenga.

**11. Materialidad.** Como en una auditoría real, las diferencias iguales o menores a un umbral se registran como observación pero no se revisan: 100 en fondos en pesos (montos en M$) y 1 en fondos en otra moneda. Es una sola definición (`config.py`) para todas las etapas que comparan montos: el cruce espejo (04), la estructura (03b), las identidades (03c), el ECP (03d), los comparativos (04b) y la continuidad del XML (07); hasta v2.7 las tres últimas no la aplicaban. Pero el monto no es todo (NIA 450 pide mirar también la naturaleza): una diferencia chica contra el activo neto puede ser casi toda la línea donde está. Por eso el 04f mide además cada error contra su propia línea del XML (`rel_partida`): de los 533 errores bajo el umbral del activo neto, 392 son el 10% o más de su línea.

**12. Un estado puede cuadrar por dentro y no cuadrar con el año anterior.** Un EFE sin saldo inicial suma sus flujos hasta el saldo final del balance: cuadra, y la identidad efectivo del ESF = saldo final del EFE también. Lo que no cuadra es la variación: el aumento neto del año tiene que ser el efectivo de hoy menos el del balance anterior (y la diferencia de cambio). Con esa identidad (03c, 6.550 fondo-año evaluados) aparecieron 13 casos que nada veía, entre ellos un patrón del XML repetido en fondos distintos: la diferencia de cambio sumada al saldo inicial y su línea en 0.

## Limitaciones

- **PDF escaneados:** se leen con OCR (Tesseract). Lo que no cuadra en una página escaneada se trata como lectura, nunca como error; una muestra encontró que el 13% de eso es error real (IC 5–30%). Las tasas de los escaneados (468 fondo-año completos y 139 mixtos, concentrados en 2011–2012) son un piso.
- **Comparativos (03e/04b):** 12 líneas por fondo-año; el ECP y el detalle línea a línea todavía no entran a los casos. Lo que el 03c marca como dudoso (OCR o línea ubicada solo por glosa) se trata como lectura.
- **ERI con montos de 1–2 dígitos** (fondos casi sin actividad o recién creados): las columnas no se forman y el estado no se ubica. Cualquier diferencia ahí sería inmaterial.
- **ECP:** se lee el bloque del año en 7.221 de 7.428 fondo-año (97,2%); el 85,6% de los bloques es confiable (todas las filas suman al Total y el Total cuadra) y en 733 más solo se verifica el Total. Las series no se comparan con el XML una a una (sus nombres no coinciden entre documentos); una serie mal impresa se detecta solo cuando rompe a la vez su columna y la suma de su fila.
- **Solo el último envío** de cada fondo-año: la CMF publica la última versión y los reenvíos no son observables.
- **Documentos que ya no están en la CMF:** diez PDF de 2021 de fondos que ya no existen no se podían bajar; ocho se obtuvieron del sitio de la administradora y dos no están en ninguna parte.
- **El cruce detecta desacuerdo, no culpa.** Cuál de los dos documentos tiene el error se determina con un tercer punto (el otro documento, el comparativo del año siguiente, el amarre entre estados) y, en las muestras, en revisión manual.
- **El conteo es por celda:** un error que se arrastra a varias celdas cuenta en cada una; el 04e lo une a su origen (1.044 errores de origen para 1.285 errores) cuando la diferencia es la misma. Un arrastre que suma otra diferencia en el camino queda como dos errores.
- **La precisión se midió con 152 casos:** el intervalo más ancho es el del PDF y el XML difieren (estimado 78–97%), el estrato con más errores sin revisar. Mide falsos positivos, no lo que se escapa: un error que el pipeline no marca no entra en ninguna muestra. Los hallazgos que no son error tienen precisión medida solo en una muestra de 36 (v2.6).
- **El XML ya no reemplaza cifras impresas (medido y eliminado en v2.9).** El emparejador (`comun/emparejar.py`) usa el XML para confirmar que unos montos sin glosa van a la línea vecina, pero solo los pone en una glosa que no tiene ninguna cifra ni guion impreso. Hasta v2.8 también podía reemplazar lo impreso: se midió en 39 renglones de 20 fondo-año (17 guiones y 22 cifras propias, de 32.325 correcciones). Los montos desfasados en vertical de su glosa los asigna ahora el lector por geometría, sin el XML. Queda una lectura conocida de ese tipo, sin corregir.
- **Cuentas cruzadas sin documento determinado (162):** se sabe que uno de los dos documentos está mal, no cuál; en la muestra, las 7 que se pudieron resolver eran del XML. Las que solo tienen como testigo al PDF del año vecino siguen como hallazgo.
- **Cobertura:** 97,8% de los peldaños que aplican; lo que falta es sobre todo ECP que no se pudo verificar y OCR.
- **Cuentas cruzadas en el XML:** se cuentan como error porque el XML no dice lo mismo que su propio PDF. Las que se repiten en tres o más fondos de una administradora el mismo año (92 de 382 celdas, en 23 grupos administradora-año) son un mapeo sistemático del XML de esa administradora, no errores independientes.
- **Notas:** 292 fondo-año no se pudieron partir en notas; la referencia de nota se lee en una minoría de las cuentas cruzadas (el EFE no cita notas).

## Uso responsable

Los resultados son **observaciones técnicas sobre documentos públicos**, no imputaciones. Este repositorio no publica nombres de administradoras ni de fondos asociados a observaciones: en la documentación, las administradoras aparecen como "AGF A", "AGF B"… y los fondos como "F01", "F02"…, con claves que se mantienen fuera del repositorio. Los casos conocidos que usa la validación automática tampoco se versionan. Ningún caso se discute sin verificación manual contra el documento original.

## Cómo correrlo

Requiere Python 3.12 o más (pandas 3). Los tests corren en GitHub Actions con 3.12 y 3.13.

```bash
python -m venv .venv && source .venv/Scripts/activate     # Windows/Git Bash; en Linux: .venv/bin/activate
pip install -r requirements.txt
python run.py --lista          # etapas disponibles
python run.py                  # pipeline completo (la descarga es lenta y reanudable)
python run.py --solo 03b       # una etapa
python run.py --desde 04       # desde una etapa en adelante (05i: inventario del universo; 05s: segmentos)
pytest -q                      # tests (no requieren datos ni red)
```

El OCR requiere Tesseract instalado (con el idioma español); si no está, la etapa se omite con un aviso. Los datos van en la carpeta definida por la variable de entorno `CMF_HOME` (sin ella, `data/` dentro del repo). Las etapas que leen PDF usan todos los núcleos menos dos; `CMF_PROCESOS=4 python run.py` los limita (útil con un disco externo que se desconecta bajo carga).

Los datos (`data/`) y las planillas de verificación manual (`verificacion/`) no se versionan.

## Estructura

```
run.py                      orquestador del pipeline
config.py                   rutas y parámetros compartidos (materialidad)
extraccion/                 01 descarga, 02 parser del XML, 03k tipo de fondo, 03n notas y su OCR
validaciones/fidelidad/     03 cruce espejo, 03a coordenadas, OCR y rescate de escaneados, 03f documento
validaciones/estructura/    03b subtotales, 03c identidades, 03d ECP, 03e comparativos, 03g localización
validaciones/formato/       03h formato, 03l medición, 03q Circular 1990, 03r referencias, 03s cuotas, 03t borrador
validaciones/testigos/      03i cartola diaria CMF, 03j cuentas cruzadas
validaciones/continuidad/   07 comparativo vs año anterior e identidades del XML
consolidacion/              04 candidatos, 04b casos, 04c conteo único, 04d escalera, 04e origen, 04f impacto, 05 resumen, 05s segmentos, 06 ficha
motor/                      hechos del XML y del PDF, lecturas y reglas comunes
catalogo/                   cuentas e identidades del modelo CMF, como datos
comun/                      lectores por coordenadas, OCR, secciones, emparejamiento
herramientas/               inventario del universo, diagnósticos de lectura y revisión manual asistida
tests/                      tests unitarios (pytest)
docs/                       decisiones, cambios por versión, etapas, resultados por etapa, contraste IFRS, mapa
```

## Sobre el uso de IA

Este proyecto se desarrolló con Claude (Anthropic) como asistente de programación y análisis. Gran parte del código surgió de esa colaboración: yo definí las preguntas, el criterio de auditoría (qué cuadra contra qué, qué documento sirve de testigo, qué es error y qué es presentación, el umbral de materialidad) y la interpretación de los resultados; revisé y ejecuté cada etapa y revisé a mano las muestras de precisión contra los documentos originales. Varias hipótesis, mías y de la IA, se descartaron al contrastarlas con los datos; quedan en [`docs/decisiones.md`](docs/decisiones.md). La consulta a la CMF y la responsabilidad por lo publicado son mías.

---

Autor: Nicolás Valdenegro H. — Contador Auditor. Proyecto personal de portafolio en análisis de datos.

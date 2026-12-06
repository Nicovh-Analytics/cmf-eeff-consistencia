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

Un **error** es una cifra que no cuadra con su propio documento, que difiere entre documentos cuando uno de ellos es demostrablemente el malo, o un monto impreso en la línea de otra cuenta. Por administradora, la tasa de celdas con error (parte 1) es 3,79%: comparando el intervalo de confianza de cada una con esa tasa, 6 están por debajo (0,94–2,53%), 3 por encima (5,14–9,30%), 6 no se distinguen y 12 tienen pocas celdas para decirlo. No se publican resultados por fondo ni por administradora (ver *Uso responsable*). Las cifras salen de `consolidacion/05_resumen.py`; el contraste de los hallazgos con NIC 1, NIC 7 y NIIF 9 está en [`docs/contraste_ifrs.md`](docs/contraste_ifrs.md). Las cifras de v1 quedan en el tag `v1-fm`, las de v2 en `v2-fm`, las de v2.1 en `v2.1-fm`, las de v2.2 en `v2.2-fm`, las de v2.3 en `v2.3-fm`, las de v2.4 en `v2.4-fm` y las de v2.5 en `v2.5-fm`.

## Qué cambió desde v1

**Por qué una v2.** La v1 respondía la pregunta para fondos mutuos con reglas escritas en el código de cada etapa. La v2 reconstruye el motor para que las reglas contables sean datos (un catálogo con las cuentas y las identidades del modelo CMF), las cifras de cada documento sean una tabla común (hechos del XML y del PDF) y cada etapa evalúe el mismo catálogo. Así el mismo motor se puede aplicar después a fondos de inversión. En el camino, la v2 deja de usar el XML como árbitro de lo que dice el PDF, y eso destapó errores que la v1 no podía ver.

**Cifras: v1 y v2.**

| | v1 | v2 |
|---|---|---|
| errores (casos únicos) | 350 | 476 |
| en el PDF | 234 | 251, de ellos 16 de ubicación (monto en otra línea) |
| en el XML | 91 | 202, de ellos 114 que solo se ven cruzando cuentas |
| de continuidad | 25 | 23 |
| errores de origen (un error arrastrado cuenta una vez) | — | 443 (33 se propagan a otra celda, al XML o al año siguiente) |
| fondo-año con al menos un error | 281 (6,2%) | 397 (8,8%) |
| celdas con error | 1,68% | 2,35% |
| precisión (casos revisados a mano) | 96,8% ± 2,6 (122 casos) | 98,0% ± 1,6 (175 casos) |
| precisión de los errores del XML que solo se ven cruzando cuentas | — | 25 de 25 (IC 95% 87–100%) |
| hallazgos que no son error | 676 | 1.191 |

**De dónde viene la diferencia.**
- **Cuentas cruzadas en el XML (+114).** El cruce espejo compara conjuntos de cifras: si el XML pone una cifra en la cuenta equivocada, las dos cifras siguen estando en ambos documentos y no se ve. La v1 además asignaba a cada renglón del PDF la cuenta del XML con el mismo monto, lo que escondía el cruce. La v2 asigna la cuenta por la glosa y decide de qué lado está el error con los documentos del año vecino: si el PDF del año y los dos documentos del año siguiente (o anterior) ponen la cifra en una cuenta y solo el XML la pone en otra, el error es del XML.
- **Monto en otra línea (+16).** Un monto impreso en la línea de otra cuenta (por ejemplo, la utilidad antes de impuestos impresa en la línea de impuestos) es un error del PDF aunque los totales cuadren: dos líneas del estado informan un monto que no es el suyo. Se cuentan aparte de las cifras mal calculadas.
- **Errores de origen.** El conteo sigue siendo por celda, pero ahora se une cada error con sus efectos (el subtotal que lo arrastra, el XML que lo copió, el comparativo del año siguiente). Resuelve el límite de la v1 "un error de origen cuenta más de una vez".

**Categorías nuevas (no son error).**
- **Formato de presentación** contra el modelo de la CMF: signos mixtos, rótulos de otra cuenta, montos sin glosa, páginas repetidas, títulos de otro estado. Se mide por fondo-año y por administradora, con la adherencia de la redacción al modelo.
- **Glosa contradictoria del propio modelo CMF.** La glosa oficial de "otros ingresos de operación" es "Otros ingresos de operación pagados": no deja ver si es cobro o pago (NIC 7.18(a) pide cobros y pagos brutos por separado). La copian 1.016 de 3.680 fondo-año que imprimen la cuenta (27,6%), en 11 de 26 administradoras. Es un hallazgo del modelo, no de cada fondo.
- **Testigo externo.** El envío diario de cada administradora a la CMF al 31 de diciembre (cartola diaria) se usa como tercer documento para el activo neto: cuando coincide con uno de los dos y no con el otro, dice cuál está mal. En 16 fondo-año los estados financieros (PDF y XML de acuerdo) difieren del envío diario.

**Lo que se corrigió de la v1.** Tres "cruces del XML" anotados en la revisión de la v1 eran lecturas del emparejador antiguo (un rótulo impreso dos veces, "total activo neto" tomado como total activo): XML y PDF coinciden cifra por cifra.

**Límites que siguen.**
- La precisión se mide con 175 casos: los límites inferiores por estrato van de 82% (continuidad) a 92% (PDF).
- El lector de PDF no cubre las páginas escaneadas sin texto ni todas las plantillas; lo que no se pudo leer queda como "no evaluable".
- Una cuenta clasificada distinto en el XML puede responder a un cambio de criterio de la administradora; se cuenta como error porque el XML no dice lo mismo que su propio PDF, pero falta medir si esos casos se agrupan por administradora y año.

## Qué cambió en v2.6: notas y dos partes

- **Las notas, completas.** Los encabezados con el número de página delante del de la nota ("35 (8) Activos financieros…") se descartaban y la cadena de notas se cortaba; los PDF escaneados no tenían notas. Con un OCR de texto corrido para esos PDF (159, 25 minutos) las notas separadas pasan de 4.257 a 4.415 fondo-año. Dos PDF mal descargados se bajaron de nuevo.
- **Las notas citadas, mejor leídas.** Un número de nota con letra ("10a", "11(a)") se lee como la nota; las líneas que citan nota pasan de 38% a 40%. En páginas OCR, una referencia a la nota equivocada solo cuenta si el XML cita el mismo número.
- **Líneas que dejan de citar su nota** (NIC 1.113), **nota de cuotas en circulación** e **información estadística**: tres chequeos nuevos sobre las notas, con sus muestras.
- **Un EEFF publicado como borrador**: la marca no está en el texto, está dibujada; se detecta por la forma de los trazados.
- **Dos partes.** Los chequeos que evalúan las notas (referencias y contenido) salen del titular a una parte propia: el titular pasa a medir solo los estados financieros (850 errores en 640 fondo-año, 14,2%; con error o hallazgo 28,1%). Todo junto serían 886 errores en 669 fondo-año (14,8%) y 31,2% con error o hallazgo.

## Qué cambió en v2.5: cobertura

- **Una lectura dudosa igual a su XML está confirmada.** El comparativo entre el PDF de un año y la columna anterior del PDF siguiente descartaba toda cifra leída por OCR o ubicada solo por su glosa. Si esa cifra es igual a la del XML, la duda (que se haya leído mal) queda desmentida: 3.032 de 3.131 y 2.190 de 2.263 lecturas dudosas lo estaban. La cobertura sube de 93,9% a 94,8%; aparecen 2 errores y 18 reexpresiones que antes no se veían.
- **Cobertura de lo que aplica.** Sin PDF ni XML del año siguiente (último año de la serie, fondo que se liquida) no hay comparativo ni continuidad que revisar; esa celda se revisó con todo lo demás. Contados solo los peldaños que aplican, la cobertura es 97,8%.

## Qué cambió en v2.4: la nota que cita cada línea

NIC 1.113 pide referenciar cada partida de los estados con su información en las notas. El estado imprime el número en la columna "Nota"; el XML lo trae en el atributo `Nota` de cada cuenta (ficha técnica de envío). Para cada línea del ESF y del ERI que cita una nota se revisa que la nota citada traiga la cifra.

- El 83% de las 28.300 líneas que citan nota cuadra con ella. Del resto, la mayoría es lectura: la nota es de la cuenta pero la tabla con la cifra quedó fuera del texto, o la nota no se pudo separar.
- **Referencia a la nota equivocada** (145 líneas en 79 fondo-año): la nota citada es de otra cuenta ("Rentabilidad del fondo" para la comisión, "Administración de riesgos" para el efectivo) y la cifra está en la nota que corresponde. 54 de las 145 son de 2012: una plantilla con una nota agregada sin actualizar los números que citan los estados. En una muestra fuera de la que sirvió para escribir la regla, 13 de 15 confirmadas; las otras 2, notas mal separadas.
- **El XML repite el error.** En 108 de las 128 líneas con nota en el XML, el XML cita el mismo número equivocado que el PDF: la referencia se arma una vez y se copia a los dos documentos.

Es un hallazgo de presentación, no un error de cifra: no cambia ningún monto.

## Qué cambió en v2.3: la nota de la Circular 1990

Los fondos tipo 1 (duración de la cartera de 90 días o menos) valorizan su cartera a TIR de compra y deben ajustarla a mercado cuando la diferencia supera 0,1% (Circular 1990, 2010). Muchas notas revelan la tabla "valorización a TIR de compra / a tasa de mercado / diferencia". Es el primer chequeo sobre el contenido de una nota y no sobre los estados: se lee la fila de totales, se comprueba la resta y se mide la desviación.

- **Una columna de mercado que no corresponde** (16 tablas). Con una duración de 90 días, el precio de la cartera se mueve cerca de 0,25% por cada punto de tasa; una desviación sobre 1% pediría movimientos de tasa que no ocurrieron. En las tablas revisadas, un pagaré del Banco Central figura 27% y 36% sobre su valor a TIR de compra mientras los depósitos quedan 4–6% por debajo, y otra trae en "mercado" las cifras del año anterior junto a un texto que dice que no hubo desviación.
- **Columnas invertidas** (6): la misma tabla vuelve en el comparativo del año siguiente con TIR de compra y mercado al revés. Una de las dos notas está mal rotulada; no se puede decir cuál (un fondo que ajustó a mercado también lleva la cartera a mercado).
- **Diferencia mal restada** (2) y **brechas sumadas en valor absoluto** en vez de restar los totales (4, hallazgo de presentación).
- **Desviación sobre 0,1% con la cartera a TIR de compra** (3, hallazgo normativo). Las desviaciones sobre 0,1% con el balance a valor de mercado son el ajuste que pide la norma y no se marcan.

19 de los 24 errores son de una misma administradora, casi todos entre 2018 y 2020: la forma en que arma esa nota, no errores independientes.

## Qué cambió en v2.2: error o presentación

Una revisión de 36 hallazgos mostró que la mayoría de las cuentas cruzadas que se contaban como presentación eran una cifra numéricamente mal ubicada: 11 de 12 cruces que se repiten igual todos los años eran error de un documento. La regla quedó así: **es error** cuando una cifra está en una glosa que no le corresponde; **es presentación** cuando la forma no cambia el número (el concepto no tiene cuenta en el XML y se netea con otra, una glosa incompleta pero coherente, la planilla de la administradora).

- **Testigo del signo.** En el EFE, un "pagado" en positivo o un "recibido" en negativo que el XML pone en la cuenta opuesta es una cifra en la línea que no le corresponde: error del PDF. 17 de 17 confirmados.
- **Cuenta cruzada del lado del PDF con testigo fuerte** (signo, nota, referencia de nota, EFE): error del PDF de ubicación. Con solo el PDF del año vecino como testigo sigue como hallazgo.
- **Cuenta cruzada estable sin testigo de lado:** error en uno de los dos documentos, sin determinar cuál (104).
- **Lectura, no error.** Páginas escaneadas con bordes donde el OCR pierde la glosa y la cifra queda junto a la glosa vecina (54 celdas), y la nota de riesgo de liquidez, cuyo cuadro de vencimientos repite las líneas del pasivo y se leía como balance.
- **Concepto sin cuenta en el XML.** "Liquidación de instrumentos financieros" que no son derivados: el modelo de la CMF solo tiene la cuenta de derivados y el XML la informa, forzado, en otra. Presentación por fuerza mayor (31 celdas).

La cobertura se corrigió en dos sentidos: un ECP leído cuyas series no suman al Total ya no cuenta como verificado, y uno cuya columna Total cuadra y coincide con el XML sí (436 fondo-año; las series quedan sin verificar).

| | v2.1 | v2.2 |
|---|---|---|
| errores | 571 | 840 |
| mueven el activo neto (sobre el umbral) | 127 (70) | 127 (70) |
| en el PDF | 251 (16 de ubicación) | 417 (182 de ubicación) |
| cuentas cruzadas sin documento determinado | — | 104 |
| fondo-año con al menos un error | 448 (9,9%) | 634 (14,1%) |
| hallazgos que no son error | 1.273 | 1.028 |
| precisión | 98,3% ± 1,3 (206 casos) | 97,2% ± 2,3 (243 casos) |
| cobertura media | 93,6% | 93,9% |

Los errores que mueven el activo neto no cambian: lo que se movió es la clasificación entre cuentas.

## Qué cambió en v2.1: las notas como testigo

La v2 decidía de qué lado está una cuenta cruzada con los documentos del año vecino. Cuando el vecino no ayuda (fondo nuevo, cuenta vacía en el vecino, el mismo cruce todos los años), el caso quedaba sin testigo o como presentación. La v2.1 lee las notas de cada PDF (4.247 de 4.512 fondo-año partidos en notas, 94%) y suma tres testigos:

- **la nota de la cuenta**: la cifra está en la nota de la cuenta que rotula el PDF y no en la de la cuenta del XML;
- **la referencia de nota**: la nota que la propia línea del estado cita en la columna "Nota N°". Contra el testigo anterior, coinciden en 101 casos y no se contradicen en ninguno;
- **el criterio del fondo**: un fondo tipo 1 (money market) lleva su cartera a costo amortizado por norma del regulador; el XML que la pone a valor razonable no sigue al fondo.

Con eso, 66 celdas más quedan del lado del XML y casi ninguna depende de un solo testigo. Los cruces costo amortizado / valor razonable que se repetían todos los años en fondos tipo 1 dejan de ser presentación: el XML de la administradora mapea mal la cartera. Una revisión de 43 celdas resolvió 39, todas errores del XML; las 4 sin resolver son incoherencias del propio PDF (la glosa y su nota hablan de cuentas distintas).

**Ajuste a mercado de la Circular 1990.** El ERI de 150 fondo-año trae cambios de valor razonable sobre una cartera que el ESF presenta a costo amortizado, lo que bajo NIIF 9 no calza. En 135 es la práctica que ordena la Circular 1990 de la CMF a los fondos tipo 1 (cartera a TIR de compra, ajustada a mercado cuando se desvía más de 0,1%), revelada en las notas: se cuenta como hallazgo no dañino. Los 15 restantes no tienen esa explicación.

| | v2 | v2.1 |
|---|---|---|
| errores | 476 | 571 |
| en el XML | 202 (114 cuentas cruzadas) | 297 (211 cuentas cruzadas) |
| fondo-año con al menos un error | 397 (8,8%) | 448 (9,9%) |
| precisión | 98,0% ± 1,6 (175 casos) | 98,3% ± 1,3 (206 casos) |
| cuentas cruzadas del XML revisadas | 25 de 25 | 57 de 57 (IC 95% 94–100%) |

## Qué hace

| etapa | script | qué hace |
|---|---|---|
| 1 | `01_recolector.py` | Descarga XML y PDF de cada fondo-año desde el sitio de la CMF. Es reanudable y conservador con el servidor. |
| 2 | `02_parser.py` | Pasa el XML a tablas: encabezados (fondo, AGF, moneda, auditor) y cuentas (código, serie, período, valor). |
| 3 | `03_cruce_PDF.py` | **Cruce espejo:** busca cada cifra del XML en el PDF del mismo envío. |
| 3a | `03a_coordenadas.py` | Extrae las palabras de las páginas de estados **con su posición** en la página. |
| 3o | `03a_ocr.py` + `ocr.py` | OCR (Tesseract) de las páginas de estados publicadas como imagen, con el mismo formato de coordenadas. |
| 3b | `03b_estructura.py` + `lector_espacial.py` | **Estructura:** reconstruye EFE, ESF y ERI desde el PDF y verifica que cada subtotal sea la suma de sus líneas. |
| 3c | `03c_identidades.py` | **Identidades entre estados:** activo − pasivo = activo neto, ingresos − gastos = utilidad, efectivo del ESF = saldo final del EFE. |
| 3d | `03d_ecp.py` + `lector_multicolumna.py` | **Estado de cambios en el activo neto (ECP):** lo lee desde el PDF con una columna por serie y verifica cada serie, el total y su cruce con el ESF y con el año anterior. |
| 3e | `03e_comparativos.py` | **Cuatro versiones de cada monto:** PDF y XML del año, y el comparativo de ambos en el informe siguiente; la versión que no calza dice qué documento cambió. |
| 3f | `03f_documento.py` | **Documento:** que el PDF y el XML sean del fondo y período declarados; PDF sin estados legibles. |
| 3h | `03h_formato.py` | **Formato de presentación** contra el modelo CMF: signos, rótulos de otra cuenta, montos corridos o sin glosa, títulos y fechas, glosas contradictorias; adherencia de la redacción por fondo-año y administradora. |
| 3i | `03i_testigo_cmf.py` | **Testigo externo:** el envío diario de la administradora a la CMF al 31 de diciembre (cartola diaria) contra el activo neto y el total activo del ESF. |
| 3k | `03k_tipo_fondo.py` | **Tipo de fondo** (clasificación CMF 1 a 8) desde la Nota 1 de cada año. |
| 3m | `03n_ocr.py` | **OCR de notas:** texto corrido de los PDF escaneados sin capa de texto, para partir sus notas. |
| 3n | `03n_notas.py` | **Notas:** texto completo de cada PDF y una fila por nota, partida por su encabezado. |
| 3l | `03l_medicion.py` | **Medición:** ERI con cambios en valor razonable sin nada a valor razonable en el ESF; separa el ajuste a mercado de la Circular 1990. |
| 3q | `03q_circular1990.py` | **Nota de la Circular 1990:** la tabla TIR de compra / mercado de los fondos tipo 1: resta, desviación sobre 0,1%, columna de mercado imposible para la duración del fondo, columnas invertidas entre años; cuál columna es la cartera del ESF. |
| 3r | `03r_referencias.py` | **Referencias a notas:** la nota que cita cada línea del ESF y del ERI existe, es de la cuenta y trae la cifra (NIC 1.113); la nota que cita el XML; la línea que deja de citar su nota. |
| 3s | `03s_cuotas_estadistica.py` | **Cuotas e información estadística:** cuotas × valor cuota de cada serie contra el cierre del ECP y contra el monto impreso; total de activos de diciembre contra el ESF. |
| 3t | `03t_marca_agua.py` | **Borrador:** PDF publicado con una marca de agua dibujada en todas sus páginas. |
| 3j | `03j_cruces.py` | **Cuentas cruzadas:** una cifra que el PDF rotula como una cuenta y el XML pone en otra; deciden el lado los documentos del año vecino, la nota de la cuenta, la nota que cita la línea y el criterio del fondo. |
| 3g | `03g_localizacion.py` | **Localización:** cuando un subtotal del PDF no suma, sigue la cadena hasta el efectivo del balance para decir qué cifra está mala (el subtotal impreso o una línea) o si es lectura. |
| 4 | `04_candidatos.py` | Tipifica las discrepancias del cruce (redistribución entre series, signo invertido, rótulo, agregación), les asigna gravedad y aplica materialidad. |
| 4b | `04b_casos.py` | Agrupa en casos las señales de los comparativos con la misma diferencia. |
| 4c | `04c_casos_unicos.py` | **Conteo único:** junta las señales de todas las etapas en casos (cada error cuenta una vez) y los tipifica: error del PDF, del XML, de continuidad, o presentación. |
| 4e | `04e_origen.py` | **Error de origen:** une cada error con sus efectos (el subtotal que lo arrastra, el XML que lo copió, el comparativo del año siguiente) y cuenta el origen una vez. |
| 4f | `04f_impacto.py` | **Impacto:** la diferencia de cada caso sobre el activo neto del fondo, contra el umbral de error de valor cuota de su tipo de fondo (el tipo sale de la Nota 1, etapa `03k`). |
| 4d | `04d_perfil_estado.py` | **Escalera de verificación** por fondo-año y estado: qué se pudo verificar y qué quedó limpio. |
| 5 | `05_resumen.py` | Cifras de portada. |
| 6 | `06_ficha.py` | Ficha Excel por caso: XML, PDF y año anterior, lado a lado, para revisión manual. |
| 7 | `07_continuidad.py` | **Continuidad:** compara el comparativo de cada año con el original del año anterior, el arrastre de saldos y las identidades contables dentro del XML (incluidas las 23 del generador oficial de la CMF). |

Cada regla del pipeline existe por un caso concreto. El registro está en [`docs/decisiones.md`](docs/decisiones.md): qué se decidió, por qué, qué efecto tuvo y qué no resuelve.

## Resultados por etapa

**Universo:** 4.512 estados financieros anuales de fondos mutuos vigentes, 2011–2025. Las cifras de esta sección son las de cada etapa por sí sola (señales); el conteo único de errores, que junta lo que ven varias etapas, es el de *En cifras*.

### Estructura de los estados leída desde el PDF (03b)

Se reconstruyen desde el PDF seis subtotales —flujo de operación y de financiamiento (EFE), total activo y total pasivo (ESF), total ingresos y total gastos (ERI)— y se verifica que cada uno sea la suma de sus líneas. La lectura usa solo la geometría de la página; el XML no interviene en cómo se lee el PDF.

| | |
|---|---|
| fondo-año analizados | 4.473 (193 de ellos escaneados, leídos con OCR) |
| subtotales ubicados en el PDF | 97,5% a 99,3% según el subtotal |
| subtotales de estados publicados como imagen (OCR) | 2.477 leídos, 2.236 cuadran (90%); los que no cuadran se tratan como lectura, nunca como error |
| subtotal-columna que no suman | 474 (233 de ellos, lectura de OCR) |
| **clasificados como probable error del PDF** | **71** |

Cada caso que no suma se clasifica:

| clase | qué significa |
|---|---|
| `probable_error` / `_tipeo` / `_linea_no_sumada` | las líneas no suman al total impreso, por un dígito, una transposición o una línea que no entra |
| `probable_error_linea_distinta` | el total impreso coincide con el XML, pero una línea del PDF está mal (la suma difiere < 5%) |
| `probable_lectura` / `probable_lectura_ocr` | la diferencia es grosera (líneas que faltan, dígitos pegados): el error es nuestro |
| `observacion_inmaterial` | diferencia ≤ 100 (M$) o ≤ 1 (otra moneda) |

**Dónde está el error:** en el EFE, el subtotal impreso es correcto y el error está en una línea. En el ESF y el ERI es al revés: en 18 de 22 casos confirmados el error está en el **total impreso** (un dígito, una transposición, el valor de otra línea o el total en blanco), mientras sus partidas coinciden con el XML. En tres casos el total repite el valor de otra línea del mismo estado (ingresos, utilidad, activo neto), lo que apunta a fórmulas mal referenciadas en la planilla que arma el PDF. Varios errores se repiten en el comparativo del año siguiente.

También se registran **observaciones de formato**: agrupación de miles mal escrita (`(3.021424)`), paréntesis duplicados, coma en vez de punto (`4.475,324`), caracteres sueltos impresos entre columnas y un estado de cambios rotulado como "Estado de Flujo de Efectivo".

### Identidades entre estados leídas desde el PDF (03c)

El 03b verifica que cada subtotal sea la suma de sus líneas. No ve un error en una línea que no es subtotal de nada (la utilidad antes de impuesto, el activo neto) ni un estado que suma bien por dentro pero no calza con otro. El 03c verifica tres identidades en el PDF, por columna:

| identidad | filas evaluadas | el PDF cuadra |
|---|---|---|
| total activo − total pasivo = activo neto atribuible a partícipes (ESF) | 8.659 | 99,5% |
| total ingresos − total gastos = utilidad de la operación (ERI) | 8.290 | 99,3% |
| efectivo y equivalente (ESF) = saldo final de efectivo (EFE) | 8.232 | 99,0% |

Las identidades se comprobaron primero en el XML: cuadran en 99,7%–100% de los casos, así que una falla no se debe a una identidad mal planteada. Cuando no cuadra, el XML hace de tercer punto: si un solo término del PDF difiere del XML y el XML cuadra, el error es del PDF; si el PDF cuadra y el XML no, el error es del XML.

| resultado | fondo-año-columna |
|---|---|
| **errores del PDF que el 03b no ve** | **19** |
| **inconsistencias del XML con el PDF correcto** | **22** (todas en el comparativo) |

Los errores del PDF son de cuatro tipos: un dígito distinto en la utilidad (repetido en el comparativo del año siguiente), la línea omitida en una columna, el monto impreso en la línea de al lado (en "impuesto", que el fondo no paga) y el efectivo del ESF distinto del EFE y de su nota.

Las 22 inconsistencias del XML están en la columna del año anterior: el efectivo o el saldo final del comparativo no coincide con lo que el mismo fondo informó el año previo, mientras el otro término sí, y el PDF del mismo envío es consistente. Hay errores de escala (÷1.000), cifras ajenas en el saldo final y dígitos cambiados. El documento que lee una persona está bien; el que procesan los sistemas, no.

### Estado de cambios en el activo neto leído desde el PDF (03d)

El ECP trae una columna por serie más una de total, y cada período en su propio bloque, a veces con series distintas entre años. Se lee por posición y se verifica **por columna, sin el XML y sin emparejar los nombres de las series**: aportes − rescates = aumento neto, inicio + aumento neto + resultado − distribución = cierre, y que las series sumen la columna Total. Con el total se cruzan el activo neto del ESF y el cierre del bloque del año anterior. El XML solo se usa como tercer punto, en la columna Total.

| | |
|---|---|
| fondo-año con el bloque del año leído | 92,4% (año anterior: 86,0%); 97,6% sin los PDF escaneados sin OCR de esa página |
| chequeos de la columna Total que cuadran en el XML | 100% (la lectura asigna bien las filas) |
| cierre del ECP = activo neto del ESF, en el PDF | 98,7% |
| resultado del ERI = resultado del ECP (antes de distribución), en el PDF | 98,2% |

Lo que encontró, verificado a mano:

- **Rótulo incorrecto en 16 fondos:** la fila "aumento neto originado por transacciones de cuotas" muestra inicio + aportes − rescates, es decir, el saldo acumulado con el rótulo del aumento neto. El cierre está bien. Se repite año tras año en el mismo fondo y en fondos correlativos de una misma administradora: es la plantilla, no un tipeo. El cruce espejo (04) ya marcaba parte del patrón como pista (20 fondo-año con subtipo «rótulo incorrecto», solo cuando el saldo acumulado quedaba como cifra huérfana); el 03d lo encuentra en 42 fondo-año, 28 de ellos no marcados por el 04.
- **Cifras de series mal impresas:** un monto de una serie no cuadra ni con su columna ni con la suma de su fila, por un dígito o dos dígitos traspuestos (15 de 15 confirmados).
- **Saldo inicial distinto del cierre del año anterior en el mismo documento**, en PDF y XML a la vez (6 casos). En uno, una nota explica que se sumó al saldo inicial el patrimonio de un fondo absorbido en marzo, cuando debió presentarse como movimiento del período; el comparativo del año anterior no se reexpresó.
- **Otros 7 casos donde solo falla el XML** (el PDF es consistente), siempre en el arrastre del año anterior.
- **Errores en el tramo antes de distribución → distribución → después (5 casos a mano; hoy los marca una regla, 7/7 en revisión):** el ECP cuadra hasta el cierre y solo el cruce con el ERI lo muestra. Tres formas: la distribución restada con el signo invertido (diferencia = 2 × distribución), el resultado impreso en la fila de distribución, y "antes" y distribución rebajados en el mismo monto. En los tres el "después" y el cierre son correctos.
- **Resultado del ERI que no concilia con el ECP y se corrige en el comparativo del año siguiente** sin aviso visible (5 casos).
- **Glosa con el año desactualizado (46 fondo-año):** "al 31 de diciembre de 2013" en el ECP de 2015, con las cifras correctas. Es la plantilla del año anterior sin actualizar.

### Cruce espejo XML ↔ PDF (03, 04)

| | fondo-año |
|---|---|
| evaluados | 4.280 |
| espejo completo (cada cifra del XML está en el PDF) | 2.825 (66%) |
| verificación parcial (alguna página no se pudo leer; sin señales de discrepancia) | 848 |
| **candidatos** (cifra del XML con otro valor en el PDF) | **607** |

Los candidatos se tipifican (discrepancia consistente, par aislado, redistribución entre series, signo invertido) y se les asigna una pista de subtipo: agregación de líneas sin código en el XML, rótulo incorrecto, series cargadas por posición. Con materialidad por moneda:

| revisión | candidatos |
|---|---|
| gravedad demostrada por la regla (no requiere revisión) | 133 |
| observación inmaterial (no se revisa) | 190 |
| revisión manual | 284 |

### Comparativos PDF contra PDF (03e) y casos (04b)

Lo que un PDF informa para el año *t* se contrasta con lo que el PDF del año siguiente presenta como comparativo, en 12 líneas de los cuatro estados (los subtotales del 03b y las líneas del 03c). Con el XML de ambos años, cada monto tiene cuatro versiones, y la que no calza dice qué documento cambió.

| | |
|---|---|
| pares línea-año comparados | 46.104 (3.984 fondo-año) |
| los dos PDF coinciden | 91,3% |
| tratados como lectura (OCR, línea ubicada solo por glosa, monto en 0 o un dígito de más) | 8,0% |

Un mismo error aparece en varias líneas: un tipeo en el resultado se ve en la utilidad, en el resultado antes y después de distribución y en los ingresos. El 04b agrupa en un caso las señales con la misma diferencia: **1.147 señales → 351 casos**, en 254 fondo-año.

| familia | casos | qué es |
|---|---|---|
| PDF | 93 | el PDF de *t* se corrige sin aviso en el comparativo siguiente, o el error aparece al copiar el comparativo: 48 errores de cifra, 40 reclasificaciones entre líneas, 5 sin poder decidir |
| XML | 115 | los dos PDF coinciden y el XML no: comparativo omitido (en 0), miles truncados, dígitos, montos que no están en ningún PDF. El 07 los había marcado como comparativo modificado sin poder decir qué documento estaba mal; cuatro administradoras concentran 86 |
| reexpresión | 75 | los dos documentos del año siguiente cambian la cifra (el 07 lo confirma en 75/75): cambio de moneda de presentación, redefinición de efectivo equivalente, reclasificaciones en el EFE |
| criterio | 55 | PDF y XML distintos de la misma forma en ambos años: el XML clasifica distinto algunas partidas (diferencia de cambio, otros ingresos y gastos) |
| otro | 13 | |

### Continuidad entre años (07)

Para cada par de años consecutivos, el comparativo que presenta el año *t* se contrasta con lo que se reportó y auditó el año *t−1*:

| comparativo vs original | fondo-año |
|---|---|
| idéntico | 3.289 |
| modificado | 518 |
| diferencia menor | 159 |
| saldos modificados | 69 |
| incompleto / subtotal vacío | 44 |

Además, 153 fondo-año tienen al menos una identidad contable rota **dentro del mismo XML** (por ejemplo, una suma de líneas que no da el total).
Además, **3 XML repiten íntegramente las cifras del año anterior**, con el período nuevo declarado: el 100% de sus cuentas es idéntico al XML previo (más 1 caso parcial, con 80%). En el resto del universo, ningún fondo-año supera el 25% de cuentas iguales. El cruce espejo no los detectaba, porque las cifras están en el PDF, pero en la columna del comparativo.

**Alcance de las validaciones de la CMF.** La CMF respondió que no verifica la correspondencia entre el XML y el PDF al recibirlos. El XML se arma con una planilla generadora oficial cuyos totales se calculan por fórmula: de ahí salen 23 identidades, que se evaluaron en los 4.512 XML y no fallan nunca. El XML es coherente por construcción con su planilla; sus errores están donde la planilla no controla: la columna comparativa (las sumas del estado de situación comparativo, activo − pasivo = activo neto, efectivo del ESF = saldo final del EFE) y los cruces con el año anterior. En el cruce del efectivo, el 03c lo confirma desde el PDF: el documento firmado cuadra y el XML del comparativo no. Que el XML cuadre no garantiza que diga lo mismo que el PDF.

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
| **total** | **866**³ | **243** | | **97,2% ± 2,3** |

Los 24 errores de la nota de la Circular 1990 (03q) entran al estrato del PDF sin estar en sus muestras; se revisaron 3 a mano, los tres confirmados. La precisión del estrato se recalcula con la próxima muestra.

³ Dos cuentas cruzadas sin documento determinado que además ven otras etapas no tienen casos revisados y no entran al estimador.

En las dos primeras muestras se volvieron a mirar casos no confirmados (nunca los confirmados), lo que solo puede subir la cifra. Las siguientes se revisaron en una sola pasada, sin volver sobre ningún veredicto. Lo no confirmado son diferencias de presentación entre PDF y XML sin un documento demostrablemente malo.

Cada etapa que marca casos se contrastó con revisión manual del PDF original:

| etapa | validación |
|---|---|
| 04 cruce espejo | muestra de 30 candidatos: 30/30 confirmados |
| 07 continuidad | 8/8 casos conocidos detectados |
| 03b, `probable_error*` del EFE | 9/9 (muestra 1) y 14/15 (muestra 2, independiente) |
| 03b, `probable_error*` del ESF/ERI | 22/22¹ |
| 03b, `probable_error_linea_distinta` | 5/5 en la muestra que la originó; **10/11 fuera de muestra** |
| 03b, no detección | errores reales escondidos en las clases de lectura: 5/35 (14%), hoy capturados por `linea_distinta`; en páginas OCR: 0/15 |
| 03c, errores del PDF que el 03b no ve | 19/19² (población completa) |
| 03c, inconsistencias del XML | 22/22 (población completa); en 21, un solo término difiere del XML del año anterior |
| 03c, no detección | errores reales escondidos en la clase de lectura: 0/10 |
| 03d, errores en la columna Total | 20/25 (los 5 restantes: dígito final impreso en la línea de abajo, fila leída de la línea vecina) |
| 03d, tipeo en una serie | 15/15 |
| 03d, rótulo incorrecto | 16/17 fondos |
| 03d, continuidad (PDF y XML, o solo XML) | 13/13 |
| 03d, no detección | 2 errores reales en 10 casos de lectura; uno de ellos ya estaba marcado por otro chequeo del mismo fondo-año |
| 03d, resultado del ERI = ECP | 12/34 en la primera revisión; las causas de lectura con 3 o más casos se corrigieron y quedan 18 marcados |
| 03d, glosa desactualizada | 7/7 (el comparativo que dice el año actual resultó lectura, 3/3, y se excluye) |
| 03d, tramo antes → distribución → después | 7/7 (antes vacío y dígito de más se tratan como lectura; 1 falso negativo conocido) |
| 03e/04b, errores de cifra del PDF | 11/12 (muestra de 39 casos) |
| 03e/04b, reclasificaciones entre líneas | 18/18 |
| 04b, familia XML | 10/10 (3 representantes por lote; 4 lotes con 86 de 115 casos) |
| 04b, criterio | 2/2 (lote de 13 casos) |
| 03e, no detección | 2 errores reales en 6 lecturas con los PDF distintos; de las marcadas solo por glosa, 1/10 |

¹ Esa muestra (37 casos) también se usó para corregir el lector: 16 eran lectura nuestra, por 4 causas que se corrigieron. La cifra es en muestra.

² Antes de la revisión eran 22: 3 fondos en su primer año (el ESF trae un comparativo a la fecha de inicio y el EFE no tiene columna anterior) se excluyeron con una regla nueva. Como en el 03b, la cifra se midió sobre los mismos casos con que se ajustó la regla; en datos nuevos podría ser menor.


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
- **El conteo es por celda:** un error que se arrastra a varias celdas cuenta en cada una; el 04e lo une a su origen (674 errores de origen para 840 casos) cuando la diferencia es la misma. Un arrastre que suma otra diferencia en el camino queda como dos errores.
- **La precisión se midió con 243 casos:** los límites inferiores por tipo van de 72% (cuentas cruzadas sin documento determinado, 16 revisados) a 94% (cuentas cruzadas del XML). Los hallazgos que no son error tienen precisión medida solo en una muestra de 36.
- **Cuentas cruzadas sin documento determinado (104):** se sabe que uno de los dos documentos está mal, no cuál; en la muestra, 12 eran del XML y 3 del PDF. Las que solo tienen como testigo al PDF del año vecino (57) siguen como hallazgo hasta medirlas.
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
```

El OCR requiere Tesseract instalado (con el idioma español); si no está, la etapa se omite con un aviso. Los datos van en la carpeta definida por `CMF_HOME` (variable de entorno).

Los datos (`data/`) y las planillas de verificación manual (`verificacion/`) no se versionan.

## Estructura

```
run.py                      orquestador del pipeline
config.py                   rutas y parámetros compartidos (materialidad)
extraccion/                 01 descarga, 02 parser del XML
validaciones/fidelidad/     03 cruce espejo, 03a coordenadas, 03a_ocr, 03f documento
validaciones/estructura/    03b subtotales, 03c identidades entre estados, 03d ECP, 03e comparativos, 03g localización
validaciones/continuidad/   07 comparativo vs año anterior e identidades del XML
consolidacion/              04 candidatos, 04b casos, 04c conteo único, 04d escalera, 05 resumen, 06 ficha
comun/                      lector_espacial y lector_multicolumna (lectura por coordenadas), ocr, secciones
herramientas/               diag_coords, revisar (revisión manual asistida), muestra_04
docs/decisiones.md          registro de decisiones y casos
```

---

Autor: Nicolás Valdenegro H. — Contador Auditor. Proyecto personal de portafolio en análisis de datos.
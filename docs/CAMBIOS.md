# Cambios por versión

Historial de las versiones del proyecto para fondos mutuos. Las cifras vigentes están en el [README](../README.md#en-cifras-v29-fondos-mutuos); las de cada versión, en su tag (`v1-fm` a `v2.8-fm`).

## Qué cambió en v2.9: el XML deja de leer por el PDF

- **Medido:** el emparejador usaba el XML para confirmar montos corridos a la línea vecina y, al hacerlo, podía reemplazar una cifra o un guion impresos. De 32.325 correcciones, 39 renglones en 20 fondo-año tocaban algo impreso (17 guiones, 22 cifras propias). `herramientas/medir_corridos.py` lo cuenta desde `renglones_pdf.csv`, que ahora guarda lo leído antes de corregir.
- **Eliminado:** el XML solo llena una glosa sin ninguna cifra impresa. Al sacarlo aparecieron 9 errores: 6 eran montos impresos unos puntos sobre o bajo su glosa (lectura nuestra) y 3 diferencias reales de clasificación sin documento determinado.
- **Lector con desfase vertical.** Cuando los montos de un tramo están corridos en vertical respecto de sus glosas, de forma pareja y en al menos dos renglones, se emparejan en orden por geometría, sin el XML. Un monto suelto no se mueve, y un grupo de montos alineado con otra glosa tampoco. Los guiones que el OCR lee como `=`, `>` o `~` cuentan como guion. Probado con 8 páginas reales: las 3 alineadas no cambian y las 5 con desfase se corrigen.
- **Cruces (03j):** el voto débil (el PDF del año vecino con la cuenta vacía) ya no arrastra a otro cruce de la misma celda que no comparte cuentas con él. Un error del XML que se repetía en los dos años había quedado como presentación.
- **Resultado:** 1.285 errores en 960 de 7.418 fondo-año legibles (12,9%); con error o hallazgo, 26,2%. Contra v2.8 (1.283): entran las 3 diferencias de clasificación y queda 1 de las lecturas, sin corregir; salen 2 errores que ya estaban (una lectura y un cambio de cuenta del comparativo, que pasa a presentación). La precisión es la de la muestra de v2.8.

## Qué cambió en v2.8: precisión con 152 casos y tres chequeos nuevos

- **Materialidad en todas las etapas.** La continuidad del XML (07) y las celdas del ECP (03d) no aplicaban el umbral; 32 señales pasan a inmateriales. Una fusión contada en cualquier nota del informe (con un verbo de hecho y el año) explica el quiebre de continuidad del PDF.
- **Lector.** La cifra del año anterior impresa sobre su glosa, una glosa de tres líneas con cada columna en una línea distinta y un monto suelto entre dos líneas se asignan a su glosa: 4 lecturas que se contaban como error desaparecen, sin errores nuevos.
- **Variación del efectivo** (identidad nueva del 03c): el aumento neto del EFE contra el efectivo del balance de hoy y del anterior. 13 casos nuevos.
- **Materialidad por naturaleza:** cada error medido también contra su propia línea (`rel_partida`). De 533 errores bajo el umbral del activo neto, 391 pesan el 10% o más de su línea.
- **Precisión** con 152 errores al azar, a ciegas, en cuatro muestras: 93% con el documento identificado (IC 88–96%), 97% diferencias reales (93–99%); sobre todos los errores, 92% (86–97%).
- **Resultado:** 1.283 errores en 958 de 7.418 fondo-año legibles (12,9%); con error o hallazgo, 26,2%.

## Qué cambió en v2.7: el universo completo y la lectura diagnosticada

- **Los fondos que ya no existen.** El listado de la CMF tiene 1.555 fondos mutuos: 447 vigentes y 1.108 que se liquidaron o fusionaron. Las versiones anteriores solo bajaban los vigentes (4.512 fondo-año); con los demás, el universo pasa a 1.085 fondos con estados publicados y 7.430 fondo-año. Corrige el sesgo de supervivencia: los fondos que desaparecen se llevan sus estados del listado de vigentes. Diez PDF de 2021 no se podían bajar ("acción no permitida"); ocho se obtuvieron del sitio de su administradora.
- **Inventario antes de muestrear.** Cada fondo-año recibe un motivo: legible (texto, escaneado o mixto) o no legible y por qué. Las tasas de errores y hallazgos se calculan sobre los legibles (7.418) y se separan por lectura, año y vigencia.
- **Escaneados rescatados.** PDF con las notas en texto y los estados escaneados, escaneados donde el texto del OCR apuntaba a notas y un fondo de once días con montos de dos dígitos quedaban sin estados; se leen con OCR de las primeras páginas.
- **PDF publicado sin estados** (hallazgo nuevo, 8 fondo-año): solo notas, o una o dos páginas.
- **Diagnóstico de lectura.** Antes de la muestra de escaneados, cada diferencia entre el PDF y el XML se clasificó por su huella. Cinco patrones corregidos (nota de transición a IFRS, encabezado de 2011, borde de tabla y montos partidos en el OCR, montos del ECP fuera de su línea): las cifras escaneadas distintas del XML bajan de 3,2% a 1,4% sin cambiar el número de errores.
- **Cómo se detectó cada error** (mecanismo): el documento no cuadra por dentro, el PDF y el XML difieren, difieren entre años, otros. Y por documento: el PDF no cuadra por dentro en el 4,2% de los fondo-año, el XML en el 0,7%.
- **Precisión nueva:** 60 errores revisados a ciegas, estratificados por mecanismo: 88% con el documento identificado (IC 78–94%), 93% diferencias reales (84–97%). Y lo que se escapa en los escaneados: 4 de 30 cifras tratadas como lectura eran error (13%; IC 5–30%).
- **Resultado:** 1.290 errores en 974 de 7.418 fondo-año legibles (13,1%); con error o hallazgo, 26,3%.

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

# Resultados y validación por etapa

Cifras de cada etapa por sí sola (señales). El conteo único de errores, que junta lo que ven varias etapas, es el del [README](../README.md#en-cifras-v27-fondos-mutuos).

**Universo:** 4.512 estados financieros anuales de fondos mutuos vigentes, 2011–2025 (cifras de v2.6; el universo de v2.7, con los fondos que ya no existen, es de 7.430 y sus cifras por etapa están en la salida de cada script). Las cifras de esta sección son las de cada etapa por sí sola (señales); el conteo único de errores, que junta lo que ven varias etapas, es el de *En cifras*.

## Estructura de los estados leída desde el PDF (03b)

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

## Identidades entre estados leídas desde el PDF (03c)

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

## Estado de cambios en el activo neto leído desde el PDF (03d)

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

## Cruce espejo XML ↔ PDF (03, 04)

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

## Comparativos PDF contra PDF (03e) y casos (04b)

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

## Continuidad entre años (07)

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

## Validación por etapa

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

# Contraste de los hallazgos con IFRS (NIC 1, NIC 7 y NIIF 9)

> Cifras de la corrida v2 (2026-11-27); medición, v2.1 (2026-11-28).

**Alcance.** Los fondos mutuos chilenos preparan sus estados financieros bajo IFRS y los presentan en el formato del modelo de la CMF (Circular 1997). Este contraste ordena los hallazgos del proyecto según el párrafo de la norma con el que chocan. No es una opinión de auditoría ni un juicio de cumplimiento: dice qué párrafo es pertinente y qué muestra el documento. Dos precisiones:

- **El XML no se rige por IFRS.** Es un formato regulatorio. Sus errores (cuentas cruzadas, comparativo copiado del actual) se juzgan contra la Circular 1997 y contra el PDF del mismo envío, no contra la norma.
- **Cuando el defecto está en el modelo de la CMF,** la administradora que lo copia tiene un argumento a su favor. El hallazgo es del modelo.

Los períodos revisados (2011-2025) están bajo NIC 1. Desde los ejercicios que empiezan el 1 de enero de 2027, la NIIF 18 reemplaza a la NIC 1 y modifica la NIC 7. Los párrafos de este documento son los de la NIC 1 vigente en esos años.

## Hallazgos que contradicen lo que informa una línea

| hallazgo | qué muestra el documento | párrafo pertinente | casos |
|---|---|---|---|
| **Glosa contradictoria del modelo CMF** | la glosa oficial de "otros ingresos de operación" del EFE dice "Otros ingresos de operación **pagados**": un ingreso pagado no deja ver si es cobro o pago | NIC 7.18(a): con el método directo se presentan por separado las principales categorías de cobros y pagos brutos. NIC 1.15: presentación razonable | 1.016 de 3.680 fondo-año que imprimen la cuenta (27,6%), 11 de 26 administradoras. Hallazgo del modelo, no del fondo |
| **Glosa contradictoria de la administradora** | redacción propia que nombra una dirección y la contraria ("Otros gastos de operación **percibidos**") | NIC 7.18(a); NIC 1.15 | 90 casos de inconsistencia de presentación (incluye los cruces de cuentas que esa glosa provoca entre PDF y XML) |
| **Medición incoherente entre ESF y ERI** | el ERI informa cambios netos en valor razonable de activos y pasivos a valor razonable con efecto en resultados, y el ESF no tiene nada a valor razonable ni al inicio ni al cierre del período (por ejemplo, toda la cartera a costo amortizado). O la cartera está mal rotulada en el ESF o la línea del ERI. Un cambio de criterio se ve distinto: el año anterior queda como se presentó y desde la fecha de reclasificación el ESF trae el valor razonable y el ERI sus cambios | NIIF 9 5.7.1 (cambios de valor razonable en resultados: activos a valor razonable con efecto en resultados) y 5.7.2 (costo amortizado: intereses por tasa efectiva, deterioro y baja); NIC 1.82(aa): ganancias por baja de activos a costo amortizado en línea propia; NIIF 7.8 y 7.20(a): saldos y ganancias netas por categoría. Si el año siguiente presenta el comparativo en otra categoría: NIIF 9 4.4.1 y 5.6.1 (la reclasificación es prospectiva, solo por cambio del modelo de negocio; NIIF 7.12B revela fecha, motivo y monto) o NIC 8.49 si es corrección de un error. **Excepción regulatoria:** la Circular 1990 (SVS, 2010) ordena a los fondos tipo 1 (deuda de corto plazo, 90 días o menos) llevar la cartera a TIR de compra y ajustarla a mercado cuando se desvía de su valor de liquidación; ese ajuste aparece como cambio de valor razonable sobre una cartera rotulada a costo amortizado. Es criterio del regulador y se cuenta aparte (`ajuste_mercado_cmf`, hallazgo no dañino) mientras la cartera no cambie de monto cuando el año vecino la presenta en otra cuenta | 135 fondo-año con ajuste a mercado de la Circular 1990 (no dañino); 15 de medición incoherente |
| **Monto en otra línea** | el monto de una cuenta impreso en la línea de otra, con los totales cuadrados: la utilidad antes de impuestos en "Impuestos"; el resultado antes de distribución en "Distribución de beneficios"; el saldo inicial de efectivo en "Diferencias de cambio" | NIC 1.15 y 1.29: presentar por separado las partidas de naturaleza distinta. En el EFE, NIC 7.28: el efecto de la variación del tipo de cambio se presenta por separado para conciliar el efectivo inicial con el final; impreso así, el estado informa un saldo inicial cero y una diferencia de cambio que no existió | 16 (se cuentan como error del PDF, subtipo ubicación) |

## Hallazgos de presentación (no cambian ninguna cifra)

| hallazgo | qué muestra el documento | párrafo pertinente | fondo-año |
|---|---|---|---|
| **Signo mixto** | en el mismo estado, unas cuentas de salida impresas negativas y otras positivas | NIC 1.15 y 1.30A: no reducir la comprensibilidad | 231 (5,1%) |
| **Rótulo de otra cuenta** | la glosa es la oficial de otra cuenta (por ejemplo, "después de distribución" sobre el monto "antes de distribución") | NIC 1.15; NIC 1.29 | 136 (3,0%) |
| **Redacción ambigua** | glosa que sirve a dos cuentas del modelo (por ejemplo, "cuentas y documentos por pagar por operaciones") | NIC 1.30A: no ocultar información significativa ni agrupar partidas de distinta naturaleza | 66 (1,5%) |
| **Monto sin glosa** | un renglón con montos y sin texto que el total suma | NIC 1.29; NIC 1.30A | 7 |
| **Título de otro estado / página repetida** | un estado encabezado con el título de otro, o una página del mismo estado impresa dos veces | NIC 1.51: cada estado financiero se identifica claramente | 48 / 1 |
| **Glosa con fecha desactualizada** | el estado fecha un bloque con otro año (o con otro día: "al 31 de enero" por "al 1 de enero"; el día y el mes aún no se miden) | NIC 1.51(c): la fecha del cierre o el período cubierto | 45 |
| **Formato del número** | decimales ",00" en cifras declaradas en miles, separadores de miles irregulares, paréntesis sin pareja | NIC 1.51(e): el grado de redondeo; NIC 1.15 | 6 (miles), 5 (decimal), 28 (paréntesis) |
| **Reexpresión y reclasificación del comparativo** | la columna "año anterior" del informe siguiente no repite lo que se auditó ese año | NIC 1.38: información comparativa; NIC 1.41: si se reclasifica el comparativo, revelar naturaleza, importe y razón; NIC 1.45: uniformidad de la presentación | 88 reexpresiones, 84 reclasificaciones (falta verificar si la nota lo revela) |

## Lo que no está en la norma

- **Diferencias con el envío diario a la CMF** (16 fondo-año: el activo neto de los estados financieros difiere del informado al regulador el 31 de diciembre). La norma no regula el envío diario. Si la diferencia es un ajuste posterior al cierre, la referencia es NIC 10, pero hay que ver la nota.
- **Errores de cifra** (un subtotal que no suma, un dígito distinto). No son un tema de presentación: el estado informa un monto equivocado.

## Pendiente

- Verificar en las notas si las reclasificaciones del comparativo están reveladas (NIC 1.41). Si lo están, son presentación correcta; si no, son un hallazgo.
- Medir la fecha completa de la glosa de apertura y cierre (día y mes, no solo el año).

**Fuentes.** NIC 1 y NIC 7 en español, texto publicado por la IFRS Foundation (versiones 2024 y 2025). Circular 1997 de la CMF y su modelo de estados financieros (ver referencias oficiales en D-CU16).

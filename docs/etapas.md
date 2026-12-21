# Etapas del pipeline

| etapa | script | qué hace |
|---|---|---|
| 1 | `01_recolector.py` | Descarga XML y PDF de cada fondo-año desde el sitio de la CMF. Es reanudable y conservador con el servidor. |
| 2 | `02_parser.py` | Pasa el XML a tablas: encabezados (fondo, AGF, moneda, auditor) y cuentas (código, serie, período, valor). |
| 3 | `03_cruce_PDF.py` | **Cruce espejo:** busca cada cifra del XML en el PDF del mismo envío. |
| 3a | `03a_coordenadas.py` | Extrae las palabras de las páginas de estados **con su posición** en la página. |
| 3o | `03a_ocr.py` + `ocr.py` | OCR (Tesseract) de las páginas de estados publicadas como imagen, con el mismo formato de coordenadas. |
| 3p | `03a_ocr.py --sin-texto` | **Rescate:** OCR de los PDF escaneados completos y de los que el 03f deja sin ningún estado ubicado (notas en texto con estados escaneados). |
| 3b | `03b_estructura.py` + `lector_espacial.py` | **Estructura:** reconstruye EFE, ESF y ERI desde el PDF y verifica que cada subtotal sea la suma de sus líneas. |
| 3c | `03c_identidades.py` | **Identidades entre estados:** activo − pasivo = activo neto, ingresos − gastos = utilidad, efectivo del ESF = saldo final del EFE, y aumento neto del EFE = variación del efectivo del ESF (sin usar el saldo inicial del EFE). |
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
| 5i | `herramientas/inventario.py` | Universo: cada fondo-año legible o no, con el motivo; tasas de errores y hallazgos sobre lo legible por lectura, año y vigencia. |
| 5s | `05s_segmentos.py` | Segmentos: cada fondo-año legible y cada estado (ESF, ERI, EFE, ECP) como limpio, solo hallazgos, un error o varios errores, cruzado por lectura, ECP confiable, vigencia y año. |
| 6 | `06_ficha.py` | Ficha Excel por caso: XML, PDF y año anterior, lado a lado, para revisión manual. |
| 7 | `07_continuidad.py` | **Continuidad:** compara el comparativo de cada año con el original del año anterior, el arrastre de saldos y las identidades contables dentro del XML (incluidas las 23 del generador oficial de la CMF). |

Cada regla del pipeline existe por un caso concreto. El registro está en [`docs/decisiones.md`](decisiones.md): qué se decidió, por qué, qué efecto tuvo y qué no resuelve.

Qué lee y escribe cada etapa: [`mapa.md`](mapa.md).

"""Montos desfasados en vertical de sus glosas (D-CU49): coordenadas de tres paginas reales, redondeadas al pt.
Revision del 185 (2026-12): seis errores nuevos eran lectura; la persona lee los montos en orden."""
import re

from comun.lector_espacial import filas_espaciales


def _w(t, x1, top):
    return [t, x1 - 4.2 * len(t), float(x1), float(top), float(top) + 8]      # letra chica: columnas a ~62 pt


def _glosa(texto, top, x0=80.0):
    out, x = [], x0
    for p in texto.split():
        out.append([p, x, x + 5.5 * len(p), float(top), float(top) + 8])
        x += 5.5 * len(p) + 3
    return out


def _leer(pal, origen=None):
    pg = {"ancho": 612, "palabras": pal}
    if origen:
        pg["origen"] = origen
    filas, _ = filas_espaciales(pg)
    return {g: (a, b) for g, a, b, _ in filas if g}


def test_montos_6_pt_sobre_su_glosa():
    """EFE de texto: cada monto 6 pt sobre su glosa y 5 bajo la de arriba (antes: el titulo "...operacion:"
    tomaba la compra y cada cuenta el monto de la siguiente)."""
    pal = (_glosa("Flujos de efectivo por actividades de la operacion:", 141)
           + [_w("(7.459.559)", 476, 146), _w("(1.022.356)", 538, 146)] + _glosa("Compra de activos financieros", 152)
           + [_w("6.963.839", 476, 157), _w("-", 538, 157)] + _glosa("Venta de activos financieros", 163)
           + [_w("(22.112)", 476, 168), _w("(2.145)", 538, 168)] + _glosa("Otros gastos de operacion pagados", 174)
           + [_w("32.613", 476, 179), _w("-", 538, 179)] + _glosa("Otros ingresos de operacion percibidos", 185)
           + _glosa("Total flujos netos originados por actividades de la operacion", 197)
           + [_w("(485.219)", 476, 197), _w("(1.024.501)", 538, 197)])
    f = _leer(pal)
    assert f["Compra de activos financieros"] == (-7459559, -1022356)
    assert f["Venta de activos financieros"] == (6963839, 0)
    assert f["Otros gastos de operacion pagados"] == (-22112, -2145)
    assert f["Otros ingresos de operacion percibidos"] == (32613, 0)
    assert f["Total flujos netos originados por actividades de la operacion"] == (-485219, -1024501)
    assert f["Flujos de efectivo por actividades de la operacion:"] == (None, None)


def test_ocr_montos_bajo_su_glosa_con_guiones_leidos_como_igual():
    """ESF OCR: montos 3-9 pt bajo su glosa y el guion leido como "=" (antes: el guion de Rescates caia en
    Remuneraciones y cada monto bajaba una cuenta)."""
    pal = (_glosa("PASIVOS", 256)
           + _glosa("Pasivos financieros", 276) + _glosa("valor razonable efecto", 277, 144) + _glosa("a con 13", 279, 124)
           + [_w("-", 476, 283), _w("-", 551, 284)]
           + _glosa("Cuentas", 286) + _glosa("intermediarios", 287, 140) + _glosa("por pagar a", 288, 91)
           + [_w("-", 476, 293), _w("=", 551, 294)]
           + _glosa("Rescates", 298) + _glosa("por pagar", 300, 93)
           + [_w("-", 476, 307), _w("-", 551, 307)]
           + _glosa("Remuneraciones", 309) + _glosa("sociedad administradora", 310, 140)
           + [_w("40.553", 473, 313), _w("18.308", 551, 314)]
           + _glosa("Otros documentos", 320) + _glosa("cuentas", 322, 148) + _glosa("y por pagar", 323, 119)
           + [_w("71.586", 473, 325), _w("37.019", 551, 325)]
           + _glosa("Otros", 330) + _glosa("pasivos", 331, 96)
           + [_w("=", 476, 338), _w("=", 551, 339)]
           + _glosa("Total pasivo (excluido", 351) + _glosa("el activo neto atribuible", 352, 140)
           + _glosa("a", 355, 230) + [_w("112.139", 473, 355), _w("55.327", 548, 355)])
    f = _leer(pal, "ocr")
    rem = [k for k in f if k.startswith("Remuneraciones")][0]
    otros = [k for k in f if k.startswith("Otros documentos")][0]
    resc = [k for k in f if k.startswith("Rescates")][0]
    assert f[rem] == (40553, 18308)
    assert f[otros] == (71586, 37019)
    assert f[resc] == (0, 0)
    assert "=" not in " ".join(f)


def test_ocr_pasivos_entre_parentesis_bajo_su_glosa():
    """ESF OCR: (603) y (321) del anterior 2 pt mas abajo que el actual y la referencia "14(a)" en su
    propia linea (antes: (603) en Remuneraciones y (321) en una fila "14(a)")."""
    pal = (_glosa("Pasivos financieros", 300) + _glosa("a valor razonable", 302, 180) + [_w("-", 472, 308), _w("-", 558, 309)]
           + _glosa("Cuentas por pagar a", 311) + _glosa("intermediarios", 312, 243) + [_w("-", 472, 320), _w("-", 557, 321)]
           + _glosa("Rescates", 323) + _glosa("por pagar", 326, 146) + [_w("(20.413)", 474, 326), _w("(603)", 560, 328)]
           + _glosa("Remuneraciones", 335) + _glosa("Sociedad Administradora", 336, 206) + [["14(a)", 380, 395, 338.0, 346.0]]
           + [_w("(262)", 474, 339), _w("(321)", 560, 340)]
           + _glosa("Otros documentos", 347) + _glosa("y por pagar", 350, 179) + [_w("-", 472, 355), _w("-", 557, 356)]
           + _glosa("Otros pasivos", 359) + [_w("-", 471, 367), _w("-", 557, 368)]
           + _glosa("Total pasivo", 378) + _glosa("(excluido el activo neto", 379, 225) + _glosa("participes)", 389, 182)
           + [_w("(20.675)", 473, 393), _w("924", 557, 395)])
    f = _leer(pal, "ocr")
    rem = [k for k in f if k.startswith("Remuneraciones")][0]
    resc = [k for k in f if k.startswith("Rescates")][0]
    tot = [k for k in f if k.startswith("Total pasivo")][0]
    assert f[resc] == (-20413, -603)
    assert f[rem] == (-262, -321)
    assert f[tot] == (-20675, 924)


def test_alineados_no_cambian():
    """Montos en la linea de su glosa: la asignacion en orden no toca nada."""
    pal = (_glosa("Compra de activos financieros", 152) + [_w("(7.459.559)", 476, 152), _w("(1.022.356)", 538, 152)]
           + _glosa("Venta de activos financieros", 163) + [_w("6.963.839", 476, 163), _w("1.500", 538, 163)]
           + _glosa("Otros gastos de operacion pagados", 174) + [_w("(22.112)", 476, 174), _w("(2.145)", 538, 174)])
    f = _leer(pal)
    assert f["Venta de activos financieros"] == (6963839, 1500)
    assert f["Otros gastos de operacion pagados"] == (-22112, -2145)


def test_glosa_sin_monto_en_el_tramo_no_empareja():
    """Una cuenta sin monto en medio del tramo (mas glosas que renglones de montos): no se adivina."""
    pal = (_glosa("Compra de activos financieros", 152) + [_w("(7.459.559)", 476, 157)]
           + _glosa("Venta de activos financieros", 163)
           + _glosa("Otros gastos de operacion pagados", 174) + [_w("(22.112)", 476, 179)]
           + _glosa("Otros ingresos de operacion percibidos", 185))
    filas, _ = filas_espaciales({"ancho": 612, "palabras": pal})
    # sin emparejar en orden: la lectura es la de siempre (cercania)
    assert any(g == "Compra de activos financieros" and a == -7459559 for g, a, b, _ in filas)


# Paginas reales (186b): coordenadas del diag (tope al pt; x1 de cada palabra), sin titulos con el nombre del
# fondo. Tres alineadas que la primera version del 186 corria un renglon (titulo sin ":" que cuadraba el
# conteo) y tres desfasadas que se corrigen.
PAGINAS = {
    "alineada_eri": (595, "texto", """
114.0 | Estado@256  de@270  Resultados@324  Integrales@374
140.0 | Al@227  31@242  de@256  diciembre@306  de@320  2012@346  y@355  2011@382
181.0 | Nota@407  31.12.2012@462  31.12.2011@524
193.0 | M$@446  M$@509
206.0 | Ingresos/pérdidas@142  de@153  la@163  operación@204
218.0 | Intereses@107  y@115  Reajustes@155  39.239@464  23.482@534
229.0 | Ingresos@106  por@121  dividendos@167  253.687@464  188.481@534
241.0 | Diferencias@118  de@129  cambio@161  netas@183  sobre@207  activos@238  financieros@284  a@290  costo@314  amortizado@360  .@363  -@463  -@534
252.0 | Diferencias@118  de@129  cambio@161  neta@180  sobre@203  efectivo@237  y@245  efectivo@279  equivalente.@330  (45.110)@464  27.787@534
264.0 | Cambios@107  netos@130  en@142  valor@165  razonable@206  de@217  activos@247  financieros@294  y@301  pasivos@333  financieros@379  -@463  -@534
276.0 | a@77  valor@99  razonable@140  con@157  efecto@183  en@195  resultados.@239  12@409  629.535@464  896.003@534
288.0 | Resultado@112  en@123  Venta@149  de@161  Instrumentos@215  Financieros@263  (4.792)@464  (2.183)@534
299.0 | Otros@94  -@534
312.0 | Total@100  ingresos/pérdidas@172  netos@195  de@207  la@216  operación.@260  872.559@464  1.133.570@534
339.0 | Gastos@99
351.0 | Comisión@111  de@122  administración@183  8@409  (462.423)@464  (397.790)@534
362.0 | Honorarios@116  por@132  custodia@167  y@175  administración@236  -@463  -@534
374.0 | Costos@99  de@111  transacción@158  -@463  -@534
386.0 | Otros@94  gastos@121  de@133  operación@174  (10.785)@464  (10.735)@534
398.0 | Total@103  Gastos@132  de@144  Operación@187  (473.208)@464  (408.525)@534
425.0 | Utilidad@104  de@116  la@126  operación@167  antes@190  de@201  impuesto@240  399.351@464  725.045@534
451.0 | Impuesto@109  a@116  las@129  ganancias@170  por@186  inversiones@233  en@245  el@254  exterior@288  -@463  -@534
476.0 | Utilidad@104  de@116  la@126  Operación@169  después@203  de@215  impuesto@253  399.351@464  725.045@534
504.0 | Aumento@109  de@121  activo@147  neto@166  atribuible@206  a@213  partícipes@254  originadas@297  por@313
516.0 | actividades@116  de@128  la@138  operación@179  antes@202  de@214  distribución@263  de@275  beneficios.@320  399.351@464  725.045@534
542.0 | Distribución@121  de@133  beneficios@176  -@463  -@534
568.0 | Aumento@109  de@121  activo@147  neto@166  atribuible@206  a@213  partícipes@254  originadas@297  por@313
581.0 | actividades@116  de@128  la@138  operación@179  después@213  de@225  distribución@274  de@286  beneficios.@331  399.351@464  725.045@534
"""),
    "alineada_esf": (595, "texto", """
62.0 | ESTADOS@144  DE@158  SITUACION@208  FINANCIERA@262
73.0 | (Expresado@167  en@179  miles@201  de@213  pesos)@241
104.0 | 31.12.2016@416  31.12.2015@486
114.0 | Notas@343  M$@400  M$@470
125.0 | Activo@76
136.0 | Efectivo@83  y@90  efectivo@121  equivalente@167  (16)@347  3.399.484@422  4.313.524@489
146.0 | Activos@80  financieros@124  a@131  valor@152  razonable@191  con@207  efecto@233  en@245  resultado@282  (8)@347  66.009.115@422  85.108.018@489
157.0 | Activos@80  financieros@124  a@131  valor@152  razonable@191  con@207  efecto@233  en@245  resultado@282  -@413  -@480
168.0 | entregado@91  en@103  garantía@136  (10)@347  -@413  -@480
178.0 | Activo@76  financiero@115  a@122  costo@145  amortizado@189  (9)@347  -@413  -@480
189.0 | Cuentas@84  por@99  cobrar@126  a@133  intermediarios@188  (11)@347  a@358  200.841@422  216.605@489
200.0 | Otras@73  cuentas@106  por@120  cobrar@147  (12)@347  a@358  395.801@422  459.481@489
210.0 | Otros@73  activos@102  (14)@347  a@358  -@413  -@480
232.0 | Total@73  Activo@101  70.005.241@422  90.097.628@489
253.0 | Pasivo@78
264.0 | Pasivo@78  financiero@117  a@124  valor@145  razonable@185  con@201  efecto@227  en@239  resultado@276  (13)@347  -@413  -@480
274.0 | Cuentas@84  por@99  pagar@123  a@130  intermediarios@186  (11)@347  b@358  1.339.564@422  1.200.581@489
285.0 | Rescates@88  por@103  pagar@127  30.860@422  65.783@489
296.0 | Remuneraciones@117  sociedad@153  administradora@212  (20)@347  6.784@422  7.750@489
306.0 | Otros@73  documentos@122  y@129  cuentas@161  por@176  pagar@200  (12)@347  b@358  7.236@422  -@480
317.0 | Otros@73  pasivos@105  (14)@347  b@358  -@413  6.419@489
328.0 | Total@99  pasivos@133  (excluido@173  el@182  activo@209  neto@230  atribuible@270  a@277  1.384.444@422  1.280.533@489
339.0 | partícipes)@122
360.0 | Activo@105  neto@125  atribuible@166  a@173  los@188  partícipes@230  68.620.797@422  88.817.095@489
"""),
    "alineada_efe": (612, "texto", """
97.0 | ESTADOS@113  DE@127  FLUJOS@160  DE@174  EFECTIVO@219  DIRECTO@260
107.0 | AL@85  31@96  DE@110  DICIEMBRE@160  DE@174  2015@194  Y@203  2014@223
118.0 | (Cifras@97  en@108  miles@130  de@140  pesos@162  chilenos@194  -@199  M$)@216
139.0 | Nota@389  31.12.2015@456  31.12.2014@538
150.0 | M$@443  M$@524
170.0 | Flujos@96  de@108  efectivo@139  originado@178  por@193  actividades@238  de@249  la@258  operacion@298
181.0 | Compra@108  de@119  activos@146  financieros@188  9@382  (27.518.415)@463  (7.820.511)@548
192.0 | Venta/cobro@123  de@134  activos@161  financieros@203  9@382  20.566.547@460  6.764.048@545
202.0 | Intereses,@113  diferencias@154  de@165  cambio@193  y@200  reajustes@232  recibidos@267  1.354@460  131.565@545
213.0 | Liquidación@122  de@133  instrumentos@181  financieros@222  derivados@259  -@447  -@532
223.0 | Dividendos@120  recibidos@155  53.716@460  18.692@545
234.0 | Montos@107  pagados@138  a@144  sociedad@177  administradora@233  e@239  intermediarios@292  (194.365)@463  (84.205)@548
244.0 | Montos@107  recibidos@141  de@152  sociedad@185  administradora@241  e@247  intermediarios@300  -@447  -@532
255.0 | Otros@99  ingresos@131  de@142  operación@179  -@447  -@532
265.0 | Otros@99  gastos@124  de@134  operación@171  pagados@202  (15.095)@463  (6.452)@548
276.0 | -@447
286.0 | Flujo@93  neto@112  positivo@143  (negativo)@184  originado@222  por@238  actividades@283  de@294  la@303  operación@342  (7.106.259)@463  (996.863)@548
307.0 | Flujos@96  de@108  efectivo@139  originado@178  por@193  actividades@238  de@249  financiamiento@308
318.0 | Colocación@120  de@130  cuotas@155  en@166  circulación@208  16.169.967@460  4.681.716@545
328.0 | Rescates@110  de@121  cuotas@146  en@156  circulación@198  (9.139.420)@463  (3.645.373)@548
339.0 | Otros@99  -@447  -@532
360.0 | Flujo@93  neto@112  positivo@143  (negativo)@184  originado@222  por@238  actividades@283  de@294  financiamiento@353  7.030.548@460  1.036.343@545
381.0 | Aumento@108  (disminución)@162  neto@181  de@192  efectivo@223  y@230  efectivo@261  equivalente@307  (75.711)@463  39.480@545
402.0 | Saldo@93  inicial@117  de@128  efectivo@159  y@166  efectivo@196  equivalente@239  17@384  107.937@460  64.640@545
413.0 | Diferencias@114  de@124  cambio@152  netas@173  sobre@194  efectivo@225  y@232  efectivo@262  equivalente@305  (3.936)@463  3.817@545
433.0 | Saldo@94  final@114  de@125  efectivo@156  y@163  efectivo@194  equivalente@240  17@384  28.290@460  107.937@545
"""),
    "desfase_texto_arriba": (612, "texto", """
52.0 | Estados@291  de@302  Flujo@322  de@333  Efectivo@364
63.0 | Al@123  31@134  de@145  diciembre@184  de@195  2023@215  y@221  por@236  el@244  período@274  comprendido@325  entre@347  10@358  de@369  noviembre@410  al@418  31@429  d
101.0 | 01-01-2023@469  10-11-2022@531
108.0 | ESTADOS@170  DE@182  FLUJO@206  DE@218  EFECTIVO@256  (METODO@294  DIRECTO)@330  Notas@410
114.0 | 31-12-2023@469  31-12-2022@531
128.0 | M$@454  M$@516
141.0 | Flujos@118  de@130  efectivo@161  por@175  actividades@218  de@229  la@237  operación:@278
146.0 | 9@413  (7.459.559)@476  (1.022.356)@538
152.0 | Compra@135  de@146  activos@173  financieros@215
157.0 | 9@413  6.963.839@476  -@538
163.0 | Venta@128  de@139  activos@166  financieros@208
168.0 | (22.112)@476  (2.145)@538
174.0 | Otros@126  gastos@151  de@163  operación@201  pagados@233
179.0 | 32.613@476  -@538
185.0 | Otros@126  ingresos@158  de@170  operación@208  percibidos@248
197.0 | Total@106  flujos@128  netos@150  originados@190  por@205  actividades@247  de@258  la@267  operación@305  (485.219)@476  (1.024.501)@538
211.0 | Flujos@118  de@130  efectivo@161  por@175  actividades@218  de@229  inversión:@266
225.0 | Otros@126  gastos@151  de@163  inversión@198  pagados@230  -@476  -@538
238.0 | Otros@126  ingresos@158  de@170  inversión@205  percibidos@244  -@476  -@538
252.0 | Total@106  flujos@128  netos@150  originados@190  por@205  actividades@247  de@258  inversión@294  -@476  -@538
266.0 | Flujos@118  de@130  efectivo@161  por@175  actividades@218  de@229  financiamiento:@287
279.0 | Aportes@135  1.631.198@476  1.126.170@538
293.0 | Rescates@138  de@149  patrimonio@191  (1.245.296)@476  -@538
306.0 | Total@106  flujos@128  netos@150  utilizados@187  en@198  actividades@240  de@252  financiamiento@308  385.902@476  1.126.170@538
334.0 | Aumento/(disminución)@174  neto@193  de@204  efectivo@235  y@241  efectivo@272  equivalente@317  (99.317)@476  101.669@538
348.0 | Saldo@108  inicial@131  de@142  efectivo@173  y@179  efectivo@210  equivalente@254  101.669@476  -@538
361.0 | Diferencias@129  de@140  cambio@168  netas@190  sobre@212  efectivo@244  y@250  efectivo@281  equivalente@325  -@476  -@538
375.0 | Saldo@108  final@126  de@137  efectivo@168  y@174  efectivo@205  equivalente@249  15@405  2.352@476  101.669@538
"""),
    "desfase_ocr_pasivo": (607, "ocr", """
46.0 | DE@151  PERSONAS@200
65.0 | ESTADOS@90
66.0 | DE@104  SITUACION@154  FINANCIERA@210
76.0 | AL@62  31@72  DE@87  DICIEMBRE@138
77.0 | DE@152  2012@172  Y@181  2011@200
86.0 | (En@63  miles@84  de@95  M$)@140
88.0 | pesos@117
90.0 | -@122
110.0 | 2012@457
111.0 | 2011@532
114.0 | Not@375
115.0 | ACTIVOS@90
116.0 | ota@379
120.0 | M$@455
121.0 | MS@530
136.0 | Efectivo@79
137.0 | efectivo@116  equivalente@160
138.0 | y@86
139.0 | 16@374
140.0 | 182.499@475  79.608@550
146.0 | Activos@77  financieros@119
147.0 | valor@146  razonable@182
148.0 | efecto@221  resultados@270
149.0 | a@125
150.0 | con@197  en@231  7@372  217.490.583@469  187.422.009@550
156.0 | Activos@77  financieros@119
157.0 | valor@145  razonable@182
158.0 | efecto@221  resultados@270
159.0 | a@125
160.0 | con@197  en@231
166.0 | entregados@88
167.0 | garantía@129
168.0 | en@98
169.0 | 8@372
174.0 | -@478  -@552
176.0 | Activos@77  financieros@118
177.0 | amortizado@188
178.0 | costo@145
179.0 | a@125
180.0 | 9@372
184.0 | -@478
185.0 | -@552
186.0 | Cuentas@78
187.0 | cobrar@117  intermediarios@177
189.0 | por@92  a@123
190.0 | 10@374  1.383@474
191.0 | 6.363@549
196.0 | Otras@68
197.0 | cobrar@137
198.0 | cuentas@97
199.0 | por@112
200.0 | 11@373  10.544@474
204.0 | -@552
206.0 | Otros@69
207.0 | activos@96
210.0 | 14@374
214.0 | -@477
215.0 | >@552
225.0 | Total@69  activos@97
229.0 | 217.685.009@474
230.0 | 187.507.980@549
256.0 | PASIVOS@87
276.0 | Pasivos@75  financieros@117
277.0 | valor@144  razonable@180  efecto@219
278.0 | resultados@268
279.0 | a@124  con@196  13@373
280.0 | en@230
283.0 | -@476
284.0 | -@551
286.0 | Cuentas@77
287.0 | intermediarios@173
288.0 | por@91  pagar@113
289.0 | a@119  10@373
293.0 | -@476
294.0 | =@551
298.0 | Rescates@79
300.0 | por@93  pagar@115
307.0 | -@476  -@551
309.0 | Remuneraciones@107
310.0 | sociedad@140  administradora@196
313.0 | 12@373  40.553@473
314.0 | 18.308@551
320.0 | Otros@67  documentos@112
322.0 | cuentas@148
323.0 | y@119  por@162  pagar@184
324.0 | 11@372
325.0 | 71.586@473  37.019@551
330.0 | Otros@67
331.0 | pasivos@96
334.0 | 14@372
338.0 | =@476
339.0 | =@551
351.0 | Total@67  pasivo@94  (excluido@131
352.0 | el@140  activo@165  partícipes)@274
353.0 | neto@184  atribuible@224
355.0 | a@230  112.139@473  55.327@548
370.0 | Activo@72  atribuible@131
371.0 | neto@90  los@150  partícipes@190
372.0 | a@137
374.0 | 217.572.870@473
375.0 | 187.452.653@547
401.0 | N°s@130  1@136  29@154  forman@182
402.0 | integral@232  de@242
403.0 | a@144  parte@202  estos@262  estados@291  financieros.@334
"""),
    "desfase_ocr_parentesis": (612, "ocr", """
63.0 | ASIA@400
85.0 | Estados@293  de@307  Situación@350
86.0 | Financiera@398
97.0 | al@258  31@271  de@286  diciembre@333
98.0 | de@347  2020@372  2019@404
101.0 | y@380
155.0 | Activos@124
158.0 | Notas@399
159.0 | 2020@453
160.0 | 2019@539
171.0 | M$@449
172.0 | M$@535
184.0 | Efectivo@125
185.0 | efectivo@171
186.0 | equivalente@225
187.0 | y@132
188.0 | 6@388
189.0 | 81.702@472
190.0 | 23.424@558
194.0 | .@239
196.0 | Activos@121
197.0 | financieros@172
198.0 | valor@204  razonable@249
199.0 | efecto@300
200.0 | a@180  resultados@362  7(b)@393
201.0 | con@268  en@313  1.443.718@472
202.0 | 944.122@558
208.0 | Activo@116
209.0 | financiero@162
210.0 | amortizado@250
211.0 | a@170  costo@198
212.0 | 8@388
217.0 | -@473
218.0 | -@558
220.0 | Cuentas@125
221.0 | cobrar@173
222.0 | intermediarios@247
223.0 | por@142
224.0 | a@180  9@387
229.0 | -@472
230.0 | -@558
232.0 | Otras@112
233.0 | cobrar@199
234.0 | cuentas@150
235.0 | por@168
236.0 | 10@390
241.0 | -@472
242.0 | -@558
244.0 | Otros@113
245.0 | activos@147
248.0 | 11@388
253.0 | -@472
254.0 | -@558
263.0 | Total@152
264.0 | activo@181
267.0 | 1.525.420@472
268.0 | 967.546@557
282.0 | Pasivos@124
300.0 | Pasivos@121  financieros@173
301.0 | valor@205  razonable@250  efecto@300
302.0 | a@180  resultados@362
303.0 | con@268  14@390
304.0 | en@313
308.0 | -@472
309.0 | -@558
311.0 | Cuentas@124
312.0 | intermediarios@243
314.0 | por@142  pagar@169  a@176
315.0 | 12@389
320.0 | -@472
321.0 | -@557
323.0 | Rescates@128
326.0 | por@146  pagar@173  (20.413)@474
327.0 | 13@390
328.0 | (603)@560
335.0 | Remuneraciones@162
336.0 | Sociedad@206  Administradora@276
338.0 | 14(a)@395
339.0 | (262)@474
340.0 | (321)@560
347.0 | Otros@112
348.0 | documentos@170
349.0 | cuentas@216
350.0 | y@179  por@234  15(b)@395
351.0 | pagar@261
355.0 | -@472
356.0 | -@557
359.0 | Otros@112  pasivos@148
362.0 | 16@389
367.0 | -@471
368.0 | -@557
378.0 | Total@151  pasivo@183
379.0 | (excluido@225  el@236  activo@265
380.0 | atribuible@331
381.0 | neto@288
383.0 | a@338
389.0 | partícipes)@182
393.0 | (20.675)@473
395.0 | 924@557
408.0 | Activo@157
409.0 | atribuible@224  los@247
410.0 | neto@180  partícipes@293
411.0 | a@231
412.0 | 1.504.745@471  966.622@556
"""),
    "ocr_monto_sin_glosa": (612, "ocr", """
89.0 | Estado@271  de@285  Resultados@336  Integrales@384
102.0 | Al@243  de@270  diciembre@318  de@332
103.0 | 31@257  2017@357  2016@390
105.0 | y@365
116.0 | (Expresados@298  miles@338  de@351  pesos)@383
118.0 | en@311
154.0 | ESTADO@114  DE@129  RESULTADOS@192
155.0 | INTEGRALES@250
167.0 | (Expresado@129  Miles@172  de@186  Pesos)@219
168.0 | 31-12-2017|@468  31-12-2016@537
170.0 | en@143
197.0 | PÉRDIDAS@178  OPERACIÓN@263
198.0 | INGRESOS/@129
199.0 | DE@192  LA@205
210.0 | je@470  |@475
212.0 | reajustes@173
213.0 | Intereses@120  12.@429  229@465  17.416.032@533
214.0 | y@128
222.0 | Ingresos@115  por@134  por@134  dividendos...@288  dividendos...@288  |@360  |@360
226.0 | Ingresos@115  ndos@188
228.0 | por@135
241.0 | Diferencias@129  de@143
242.0 | cambio@180  sobre@236  activos@271  financieros@326
243.0 | netas@208
244.0 | a@333
257.0 | amortizado@156
258.0 | costo@101
268.0 | |]@401
270.0 | Diferencias@129  de@143  cambio@180  sobre@236  efectivo@277  efectivo@326
271.0 | 1.196@465  (4.534)@536
272.0 | netas@208
273.0 | y@285
284.0 | Cambios@116
285.0 | valor@186  razonable@233  de@247  activos@282  financieros@337
286.0 | netos@145
287.0 | en@159
288.0 | y@345
300.0 | pasivos@111  financieros@165  valor@199  razonable@249  efecto@300
302.0 | a@173  con@268  en@315
315.0 | resultados@125  rss@471
316.0 | 675.943@465  7.222.802@533
326.0 | EA@540
328.0 | Resultado@123  de@180
329.0 | instrumentos@245  financieros@300  (322.983)@467  En@536
330.0 | en@137  venta@166
342.0 | Otros@102
369.0 | Total@99  ingresos/(pérdidas)@194  de@236  la@247  operación@296
370.0 | netos@222  12.555.385@465  24.475.551@533
406.0 | GASTOS@114
420.0 | (4.580.323)]__@467  (5.177.831)@536
430.0 | PO@398
431.0 | E@438
433.0 | Honorarios@127  custodia@186  administración@266
435.0 | por@145  y@194
446.0 | de@120  transacción@176
447.0 | Costos@106  (20.445)@467  (26.246)@536
460.0 | Otros@101  de@147  operación@196  (175.675)@467  (172.205)@536
461.0 | gastos@133
487.0 | Total@98  de@144  operación@194  (4.776.443)@468
488.0 | gastos@130  (5.376.282)@536
518.0 | Utilidad/(pérdida)@161  de@175  la@186  operación@235
519.0 | de@277  impuesto@325
520.0 | antes@263
532.0 | ==@537
538.0 | Impuestos@124  las@146  ganancias@194  inversiones@269  el@294
539.0 | exterior@336
540.0 | a@131  por@213  en@283
580.0 | Aumento/(disminución)@188
581.0 | de@202  activo@233  atribuible@305
582.0 | neto@257
584.0 | a@313
595.0 | partícipes@120
596.0 | originadas@171  actividades@245  de@261  la@272  operación@321
597.0 | antes@350  7.778.942@464  19.099.269@533
598.0 | por@190
611.0 | de@86  distribución@144  de@159  beneficios@211
622.0 | [a@464  ae@538
627.0 | Distribución@131
628.0 | de@145  beneficios@197
644.0 | Aumento/(disminución)@187  de@202
645.0 | activo@232  atribuible@305
646.0 | neto@257
647.0 | a@313
"""),
    "ocr_efe_desfase_mixto": (607, "ocr", """
118.0 | (MÉTODO@266
119.0 | ESTADO@115  DE@130  FLUJOS@163
120.0 | DE@178  EFECTIVO@223
121.0 | DIRECTO)@310
133.0 | POR@98  LOS@116  EJERCICIOS@168
134.0 | TERMINADOS@228  AL@243
135.0 | 31@253  DE@268  DICIEMBRE@319  DE@333
136.0 | 2014@353  Y@362  2013@382
145.0 | (Expresado@121
146.0 | miles@153  de@164  M$)@209
148.0 | en@132  pesos@186
150.0 | -@191  Q>xEOOOO@251  J@267  0@276  ——@285  +@293  R—o@303  o@310  QwagygAgaaaauuaQa@395  ||@541
155.0 | a@540
174.0 | Nota@387  31.12.2014@451  31.12.2013@527
186.0 | N°@382  MS@437
187.0 | MS@513
208.0 | Flujos@103  de@115  efectivo@146
209.0 | originado@185  actividades@246
210.0 | de@258  la@266  operación@307
211.0 | por@201
221.0 | Compra@116  de@126  activos@154  financieros@196
224.0 | 7@378  (4.677.777)@463  (4.317.065)@538
233.0 | Venta/cobro@131  de@142  activos@169
234.0 | financieros@211
236.0 | 7@378  5.898.338@460
237.0 | 6.048.374@535
246.0 | Intereses,@120  diferencias@162  de@173  cambio@201
247.0 | reajustes@242  recibidos@277
249.0 | y@208  14@380  629@460
250.0 | 174.677@535
258.0 | Liquidación@130  de@140
259.0 | instrumentos@189  financieros@231
260.0 | derivados@268
266.0 | -@451
267.0 | -@526
271.0 | Dividendos@127  recibidos@162
274.0 | 17@380
275.0 | 137.193@534
278.0 | -@451
283.0 | Montos@114  pagados@145  Sociedad@186
284.0 | Administradora@245  intermediarios@305
286.0 | a@151  (64.498)@463
287.0 | e@251  (130.310)@537
295.0 | Montos@114
296.0 | recibidos@149  de@159  Sociedad@194
297.0 | Administradora@253  intermediarios@313
300.0 | e@259
303.0 | -@451
304.0 | -@525
308.0 | Otros@106  ingresos@138  de@149
309.0 | operación@186
312.0 | 2.867@534
316.0 | -@451
320.0 | Otros@106
321.0 | de@141  operación@179  pagados@210
322.0 | gastos@130
324.0 | 20@379  (2.672)@463
325.0 | (2.803)@537
346.0 | Flujo@99  originado@156
347.0 | neto@117  actividades@217  de@228
348.0 | la@238  operación@277
349.0 | por@172  1.154.020@460
350.0 | 1.912.933@534
371.0 | Flujo@99  de@110  efectivo@142
372.0 | originado@180  actividades@241
373.0 | de@253  financiamiento@312
374.0 | por@196
383.0 | Colocación@126  de@137
384.0 | circulación@215
385.0 | cuotas@162
386.0 | en@173
387.0 | 18.053@459  1.505.587@534
395.0 | Rescates@117
396.0 | de@127  circulacién@205
397.0 | cuotas@152
398.0 | en@163
399.0 | (1.158.940)@462
400.0 | (3.290.060)@536
408.0 | Otros@105
412.0 | (137.193)@536
416.0 | -@450
432.0 | Flujo@98
433.0 | originado@156
434.0 | neto@117  actividades@216  de@228  financiamiento@288
435.0 | por@172
436.0 | (1.140.887)@462
437.0 | (1.921.666)@536
457.0 | Aumento@113
458.0 | /@118  (disminución)@173
459.0 | neto@191  de@203  efectivo@234  efectivo@273
460.0 | equivalente@319
461.0 | 13.133@458
462.0 | y@241  (8.733)@536
483.0 | Saldo@98  inicial@122  de@133  efectivo@164
484.0 | efectivo@202  equivalente@246
486.0 | y@171  15@378
487.0 | 21.394@459  30.127@533
495.0 | Diferencias@119
496.0 | de@129  cambio@158
497.0 | sobre@200  efectivo@231  efectivo@269
498.0 | netas@178  equivalente@312
500.0 | y@238
504.0 | -@449  -@524
509.0 | Saldo@98  final@118
510.0 | de@129  efectivo@161  efectivo@199
511.0 | equivalente@246
512.0 | y@168  15@378
513.0 | 34.527@458
514.0 | 21.394@533
"""),
}


def _pagina(nombre):
    ancho, origen, txt = PAGINAS[nombre]
    pal = []
    for linea in txt.strip().splitlines():
        y, resto = linea.split(" | ", 1)
        for t, x1 in re.findall(r"(\S+)@(\d+)", resto):
            pal.append([t, float(x1) - 4.2 * len(t), float(x1), float(y), float(y) + 8])
    pg = {"ancho": ancho, "palabras": pal}
    if origen == "ocr":
        pg["origen"] = "ocr"
    return {g: (a, b) for g, a, b, _ in filas_espaciales(pg)[0] if g}


def _clave(f, inicio):
    return next(k for k in f if k.startswith(inicio))


def test_eri_alineado_con_titulo_sin_dos_puntos_no_se_corre():
    f = _pagina("alineada_eri")
    assert f[_clave(f, "Ingresos/pérdidas de la operación")] == (None, None)
    assert f[_clave(f, "Intereses y Reajustes")] == (39239, 23482)
    assert f[_clave(f, "Diferencias de cambio netas sobre activos")] == (0, 0)
    assert f[_clave(f, "Diferencias de cambio neta sobre efectivo")] == (-45110, 27787)


def test_esf_alineado_con_titulo_activo_no_se_corre():
    f = _pagina("alineada_esf")
    assert f["Activo"] == (None, None)
    assert f[_clave(f, "Efectivo y efectivo equivalente")] == (3399484, 4313524)
    assert f[_clave(f, "Cuentas por cobrar a intermediarios")] == (200841, 216605)


def test_efe_alineado_con_titulo_de_flujos_no_se_corre():
    f = _pagina("alineada_efe")
    assert f[_clave(f, "Flujos de efectivo originado por actividades de la operacion")] == (None, None)
    assert f[_clave(f, "Compra de activos financieros")] == (-27518415, -7820511)
    assert f[_clave(f, "Dividendos recibidos")] == (53716, 18692)


def test_pagina_texto_montos_arriba():
    f = _pagina("desfase_texto_arriba")
    assert f[_clave(f, "Compra de activos financieros")] == (-7459559, -1022356)
    assert f[_clave(f, "Otros ingresos de operación percibidos")] == (32613, 0)


def test_pagina_ocr_pasivo_desfasado():
    f = _pagina("desfase_ocr_pasivo")
    assert f[_clave(f, "Remuneraciones sociedad administradora")] == (40553, 18308)
    assert f[_clave(f, "Otros documentos")] == (71586, 37019)


def test_pagina_ocr_pasivos_entre_parentesis():
    f = _pagina("desfase_ocr_parentesis")
    assert f[_clave(f, "Rescates por pagar")] == (-20413, -603)
    assert f[_clave(f, "Remuneraciones Sociedad Administradora")] == (-262, -321)


def test_monto_suelto_no_va_a_la_glosa_de_al_lado():
    """ERI OCR sin la glosa "Comision de administracion": sus montos quedan en una fila de basura; un solo
    renglon desfasado no es un desfase de columna (la primera version del 186b los mandaba a Honorarios)."""
    f = _pagina("ocr_monto_sin_glosa")
    assert f[_clave(f, "Honorarios")] == (None, None)
    assert f[_clave(f, "Costos de transacción")] == (-20445, -26246)


def test_ocr_efe_desfase_en_varias_lineas():
    f = _pagina("ocr_efe_desfase_mixto")
    assert f[_clave(f, "Dividendos recibidos")] == (0, 137193)
    assert f[_clave(f, "Montos pagados")] == (-64498, -130310)
    assert f[_clave(f, "Otros ingresos de operación")] == (0, 2867)

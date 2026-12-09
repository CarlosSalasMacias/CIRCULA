# Lote 16: precios locales de Ecuador (documentos del usuario; seis valores al catálogo)

Documentos recibidos el 2026-12-03 en PDF. Las cifras las extrajo el buscador con número de página; las tablas de
las pp. 14, 25 y 30 del pliego tarifario y la p. 1 de la estructura de precios se contrastaron leyendo la imagen.

| Documento | Qué aporta | Uso en CIRCULA |
|---|---|---|
| ARCONEL, *Pliego tarifario del SPEE 2026 codificado* (Res. ARCONEL-023/25, 029/25 y 009/26; periodo octubre-diciembre 2026) | Tarifas por grupo de distribuidoras | `electricity_USD_kWh` de Ecuador continental y Galápagos |
| ARCONEL, Resolución ARCONEL-029/25 (31-dic-2025) y anexos | Ratifica el pliego 2026 (023/25); mismas tarifas industriales en medio voltaje para enero-diciembre | Confirma que el valor de media tensión rige todo 2026 |
| EP Petroecuador, *Precios de venta en terminal*, 12-abr a 11-may-2026 | Precios de combustibles por sector, con 15 % de IVA | `natural_gas_USD_MJ` de Ecuador continental |
| Ministerio del Trabajo, Acuerdo MDT-2025-195 (RO Supl. 187, 18-dic-2025) | Salario básico unificado 2026: 482.00 USD/mes (art. único, p. 3) | Base de `labor_USD_worker_y` (véase «Costo anual por trabajador») |
| Decreto Ejecutivo 531 (11-nov-2026) | Ajuste del mecanismo de precios del diésel premium y las gasolinas del segmento automotriz (α = 0.017; umbral de 40 %) | Ninguno: no fija precios industriales |
| SIPP, *Guía general de procesos para proyectos APP* | Remite la tasa social de descuento a la SIPP o al ente rector de la planificación (p. 37), sin valor | Ninguno (véase «Tasa de descuento») |

## Electricidad

El pliego asigna a los consumidores industriales en medio voltaje (600 V a 40 kV) con registrador de demanda horaria
la tarifa 4.4.3, «General con demanda horaria diferenciada» (p. 14). La 4.4.2 excluye expresamente a los industriales.
Cargos del grupo 1 (Ambato, Azogues, CNEL Bolívar, CentroSur, Cotopaxi, Norte, Riobamba, Sur; p. 25) y del grupo 2
(CNEL El Oro a Sucumbíos y Galápagos; p. 30), idénticos:

| Franja | Horas por semana | USD/kWh |
|---|---|---|
| L-V 08:00-18:00 | 50 | 0.1178 |
| L-V 18:00-22:00 | 20 | 0.1318 |
| L-V 22:00-08:00 y S, D, F 22:00-18:00 | 90 | 0.1001 |
| S, D, F 18:00-22:00 | 8 | 0.1178 |

Demanda: 4.576 USD/kW-mes, multiplicada por el FGDI; comercialización: 1.414 USD/mes.

CIRCULA usa un solo precio por kWh. Con operación continua, la media ponderada por horas es 0.1100 USD/kWh. Con
carga constante, la demanda en punta iguala a la máxima, así que FGDI = 1 (4.6.5). Repartido en 7920 h/año, el cargo
por demanda añade 12 × 4.576 / 7920 = 0.0069 USD/kWh. Precio del catálogo: **0.1169 USD/kWh**. La comercialización
(17 USD/año) es despreciable. Con menos horas de operación, el cargo por demanda pesa más: con 4000 h/año el precio
sería 0.1237 USD/kWh. Quito (0.1176, 0.1316, 0.1011; 4.129) y CNEL Guayaquil (0.1142, 0.1262, 0.1002; 4.003)
difieren menos de 2 %.

Galápagos no tiene tarifa propia: es parte del grupo 2. La electricidad allí es más cara de generar (diésel), pero
el pliego la factura igual que en el continente; la diferencia está en la red (factor de emisión), no en el precio.

No se aplican la penalización por factor de potencia (supone FP ≥ 0.94) ni el recargo de 2 % por medición en baja
tensión. El cobro del alumbrado público (SAPG) a industriales tiene límites por rango de consumo en el anexo de la
029/25 (p. 54); no se incluye.

## Gas natural

Gas natural, sector industrial: 5.981393 USD/MMBTU con 15 % de IVA (p. 1). Sin IVA, que la empresa recupera como
crédito tributario: 5.2012 USD/MMBTU, es decir **0.00493 USD/MJ** (1 MMBTU = 1055.056 MJ). Es un precio en
terminal, sin transporte ni distribución. En Ecuador el gas natural por red solo llega a la zona de la planta de Bajo
Alto (El Oro); en el resto del país la alternativa realista es GLP industrial (0.871296 USD/kg con IVA, p. 1) o
diésel 2 industrial (4.352353 USD/galón con IVA), que CIRCULA aún no modela como fuente de calor externo. En
Galápagos no se carga gas natural.

## Tasa de descuento: 12 %, indicativa (añadida el 2026-12-03)

No se encontró la norma oficial de la Secretaría Nacional de Planificación que fije la tasa social de descuento. El
valor se toma de Castillo y Zhangallimbay (2021, *Revista de la CEPAL* 134, pp. 77-98). Según ese artículo, la
SENPLADES evalúa unos 140 proyectos públicos al año con una tasa administrativa fija de 12 % (pp. 77 y 79), igual a
la del BID y el Banco Mundial (10-12 %).

Se carga en Ecuador continental y en Galápagos como **dato indicativo**: la etiqueta pide revisarlo, porque la
fuente es un artículo arbitrado y no la norma. Los autores consideran que el 12 % no tiene fundamento en las
preferencias sociales. Con un descuento decreciente proponen 11 % para los años 1 a 5 y 4 % para los años 6 a 20; la
tasa constante equivalente es 5.91 %. Para un análisis de sensibilidad conviene probar entre 6 % y 12 %. Sube del 8 %
genérico al 12 %, de modo que el CAPEX anualizado de Ecuador aumenta.

La Resolución IESS-DG-2026-0090-R (20-jul-2026) que subió el usuario aprueba el manual de responsabilidad patronal
del IESS. No trae los porcentajes de aporte patronal, así que no sirve para la mano de obra.

## Aportes patronales: lo que dice la ley (añadido el 2026-12-03)

El usuario subió la Ley de Seguridad Social en dos versiones (Ley 2001-55; la codificada con última reforma en el
RO 36-2S, 5-abr-2022, y una copia del MESICIC con reforma hasta 2011; se usa la de 2022), otra copia del Acuerdo
MDT-2025-195 (sin cambios: SBU 2026 = 482.00 USD/mes) y la Resolución C.D. 515 del IESS. La ley no fija la tasa
patronal total:

- Art. 15: las aportaciones individual y patronal del trabajador en relación de dependencia «se calcularán sobre la
  materia gravada, con sujeción a los resultados de los estudios actuariales independientes contratados por el IESS».
  El porcentaje lo fija el Consejo Directivo del IESS, no la ley.
- Art. 159: Seguro General de Riesgos del Trabajo, aporte patronal obligatorio de 0.5 % de la materia gravada.
- Seguro de Desempleo (artículos innumerados añadidos en 2016): 2 % personal y 1 % patronal (fondo solidario).

La tabla completa está en la Resolución C.D. 515 (IESS, Consejo Directivo, 2016; rige desde marzo de 2016). El
usuario la subió primero como texto vacío y luego como PDF escaneado; la tabla se leyó de la imagen de la p. 6
(Anexo Único, disposición primera: trabajadores del sector privado bajo relación de dependencia):

| Concepto | Personal | Patronal | Total |
|---|---|---|---|
| Seguro General de Pensiones (IVM, XIII y XIV pensiones, funerales) | 5.76 | 0.10 | 5.86 |
| Ley Orgánica de Discapacidades | 0.10 | 0.00 | 0.10 |
| Salud (enfermedad y maternidad) | 0.88 | 9.06 | 9.94 |
| Riesgos del Trabajo | 0.00 | 0.20 | 0.20 |
| Seguro de Desempleo (cesantía 2 % personal; desempleo 1 % patronal) | 2.00 | 1.00 | 3.00 |
| Seguro Social Campesino | 0.35 | 0.35 | 0.70 |
| Gastos de administración | 0.36 | 0.44 | 0.80 |
| **Total** | **9.45** | **11.15** | **20.60** |

La suma de la columna patronal da 11.15 %, igual al total impreso. Riesgos del Trabajo figura con 0.20 %, no con el
0.5 % del art. 159 de la ley: la resolución distribuye la tasa por estudio actuarial (art. 15) y se usa su cifra. La
tabla no incluye las contribuciones al SECAP y al IECE (0.5 % cada una) que el empleador privado paga junto con la
planilla del IESS; no se encontró su norma entre los documentos recibidos. Tampoco se verificó si una resolución
posterior a 2016 cambió la tabla.

## Costo anual por trabajador (añadido el 2026-12-03)

Con el Código del Trabajo (codificación 2005-017, última modificación 16-may-2024, edición Lexis), la Ley Orgánica
para la Justicia Laboral (RO 483-3S, 20-abr-2015, que reformó los arts. 111 y 113) y la Resolución C.D. 316 del IESS
(fondo de reserva), el costo anual para el empleador de un trabajador privado con remuneración mensual W es:

| Rubro | Norma | Fórmula | Con W = SBU 2026 (482 USD) |
|---|---|---|---|
| Remuneración | Acuerdo MDT-2025-195 | 12 W | 5 784.00 |
| Décima tercera | Código del Trabajo, art. 111 | 12 W / 12 | 482.00 |
| Décima cuarta | Código del Trabajo, art. 113 | 1 SBU (no depende de W) | 482.00 |
| Fondo de reserva | Código del Trabajo, art. 196; C.D. 316, art. 1 | 8.33 % de 12 W, desde el segundo año | 481.81 |
| Aporte patronal IESS | C.D. 515, Anexo Único, p. 6 | 11.15 % de 12 W | 644.92 |
| **Total** | | 12 W × 1.2781 + 1 SBU | **7 874.72** |

- El aporte se calcula sobre la remuneración; el art. 95 excluye de ella la decimotercera, la decimocuarta y el fondo
  de reserva.
- El fondo de reserva se cuenta todo el año porque la planta opera muchos años; el primer año de cada trabajador no
  lo causa.
- Las vacaciones (art. 69: 15 días al año, uno más por año después del quinto, hasta 15 adicionales) se pagan dentro
  de la remuneración; solo cuestan más si hay que cubrir el turno con otra persona, lo que se refleja en el número
  de trabajadores.
- Excluidos: la participación de utilidades (15 %; depende del beneficio, no es costo fijo), el SECAP y el IECE
  (0.5 % cada uno; norma no recibida) y el desahucio y las indemnizaciones.
- El SBU es el mínimo legal. Un operador de planta suele ganar más, así que 7 874.72 USD es una cota inferior por
  trabajador, no un valor típico.

**En el catálogo (2026-12-03).** La mano de obra pasa a ser `labor_workers` × `labor_USD_worker_y`. El número de
trabajadores es un dato del proyecto (rojo; por defecto 3, que con 20 000 USD/año reproduce los 60 000 USD/año genéricos
anteriores). El costo por trabajador es un precio local: en Ecuador continental, 7 874.72 USD/año, verificado como
mínimo legal (W = SBU); en Galápagos 14 363.32 USD/año, también verificado como mínimo legal, con la remuneración
multiplicada por el índice de precios de Galápagos de 2025-2026, 1.8777 (ver «Tercera entrega»). Con los 3 trabajadores por defecto la mano de obra de Ecuador baja de 60 000 a 23 624 USD/año; una
planta que opera 7 920 h/año suele necesitar más personas para cubrir los turnos, y ese número debe completarlo el
usuario. Las configuraciones guardadas con `labor_USD_y` conservan su total (se reparte entre los 3 trabajadores por
defecto).

## Agua, cenizas, transporte y reactivos (añadido el 2026-12-03)

Nueve documentos más del usuario (tres de ellos se recibieron otra vez en PDF y se leyeron como imagen); las cifras las extrajo el buscador con número de línea y la tabla de agua de
Portoviejo se contrastó en el texto.

| Documento | Qué aporta | Uso en CIRCULA |
|---|---|---|
| GAD Portoviejo, ordenanza de agua potable y saneamiento (RO Ed. Esp. 1866, 12-ene-2022), art. 57 a) | Industrial: cargo fijo 1.75 USD/mes y cargo variable 1.50 USD/m³ (bloque único); saneamiento = 50 % de la facturación del consumo | `water_USD_m3` = 1.50, Ecuador continental, **indicativo** |
| GAD Santa Lucía (Guayas), ordenanza de agua potable y alcantarillado (oct-2016), art. 34 c) | Industrial: 0.85 / 1.00 / 1.25 USD/m³ por bloques (0-15, 15-30, > 30 m³/mes); alcantarillado 2.00 USD/mes | Contraste: coherente con Portoviejo |
| EPMAPS Quito, pliego tarifario (15-nov-2024; PDF firmado, segunda entrega) | Cuadro 2, consumo no residencial: cargo fijo 2.10 USD/mes y 0.72 USD/m³ (bloque único); alcantarillado 38.6 % del consumo (disposición 1), es decir 1.00 USD/m³ con alcantarillado | Contraste: el límite inferior del intervalo cantonal; queda en la fuente de `water_USD_m3` |
| ARCA, Regulación DIR-ARCA-RG-013-2023 | Metodología de tarifas de **riego**; sin valores | Ninguno |
| Concejo Metropolitano de Quito, Ordenanza 090-2025, art. 1609.7 (tarifario EMGIRS-EP) | Residuos no peligrosos: 29.15 USD/t en el relleno sanitario, 39.86 y 42.61 USD/t en las estaciones de transferencia; escombros 0.57 USD/m³ (diurno, 2025, +0.13 USD/m³ al año hasta 0.96) | Base de la tasa de 2026 (abajo) |
| GAD Santa Cruz (Galápagos), Ordenanza 013-CC-GADMSC-2011 (RO Ed. Esp. 291, 30-may-2012) | Tasa mensual de residuos según el consumo eléctrico (kWh/mes); ninguna tasa por tonelada | Ninguno |
| Observaciones de la Cámara de Industrias de Guayaquil (oct-2022) al Informe técnico de pisos tarifarios de carga pesada V 2.0 de la ANT (RO Tercer Suplemento 103, 12-jul-2022) | Tabla b (p. 5, leída del PDF): tarifa mínima por km recorrido, «one way» 1.08 / 1.29 / 1.59 USD/km y «falso flete» 1.74 / 2.02 / 2.54 USD/km para las categorías 1 (3.5-10 t), 2 (10-15 t) y 3 (> 15 t). Anexo 2: 6640 km/mes y 16 días/mes de promedio; cabezal nuevo 47 868 / 104 457 / 136 320 USD | Contraste (ver la nota de transporte): es una fuente secundaria que reproduce la tabla del informe, y la tarifa es por vehículo·km, no por t·km |
| MTOP, Acuerdo Ministerial 018-2016, normas de control de pesos y dimensiones (PDF escaneado, leído como imagen) | Art. 4, Tabla Nacional de Pesos y Dimensiones: peso bruto vehicular máximo, p. ej. camión 2DB 18 t, 3-A 27 t, volqueta V3A 27 t; 48 t es el máximo en la red vial. Da el peso bruto, no la carga útil (falta la tara) | Contraste: cota del peso por vehículo |
| Contrato EMGIRS-EP-GGE-CJU-2023-55 (químicos para lixiviados del relleno de Quito) | Precios sin IVA: hidroxicloruro de aluminio 0.85 USD/kg, sulfato de aluminio 0.90, polímero catiónico 2.64, polímero aniónico 6.00; total 2.12 M USD | Ninguno: no indica volumen ni DQO tratados, así que no da USD/kg DQO |

Notas:

- **Agua.** Se carga solo el cargo variable industrial (1.50 USD/m³), sin el cargo fijo mensual (despreciable) ni el
  saneamiento. Si la purga se descarga al alcantarillado municipal, el saneamiento de Portoviejo lleva el agua a
  2.25 USD/m³. Es indicativo porque cada cantón fija su tarifa; el usuario debe usar la del cantón de la planta. En
  Galápagos sigue el valor genérico.
- **Cenizas.** 29.15 USD/t es la tasa del relleno sanitario de Quito en 2025; desde 2026 se reajusta cada año con
  IPC, índice del constructor y SBU (art. 1609.8), y nunca baja. EMGIRS-EP publica 30.08 USD/t vigente desde el
  1-ene-2026 (emgirs.gob.ec, «Residuos sólidos no peligrosos», consultado el 5-dic-2026; estaciones de transferencia
  Norte 41.13 y Sur 43.97 USD/t): `ash_disposal_USD_t` = 30.08, Ecuador continental, **indicativo**. La misma ordenanza define como escombro la «ceniza que no contenga
  características de peligrosidad» (art. 1609.2 d), que se cobra por m³ en las escombreras; por tonelada, el relleno
  sanitario es la opción comparable. El transporte de las cenizas va aparte en CIRCULA.
- **Transporte.** La carga útil es menor que el peso bruto, así que dividir la tarifa por el peso bruto da una cota
  inferior del costo por t·km. Para la categoría 3 con viaje de ida (1.59 USD/km): más de 1.59/48 = 0.033 USD/t·km
  con el tractocamión de 48 t y más de 1.59/27 = 0.059 USD/t·km con el camión o la volqueta de 27 t. Con «falso
  flete» (2.54 USD/km) las cotas son 0.053 y 0.094. El valor de la literatura que usa CIRCULA, 0.20 USD/t·km por km
  recorrido, más 4.29 USD/t fijos, está por encima de todas, así que los pisos no lo contradicen. No se carga un
  valor de Ecuador: la tabla llega por una fuente secundaria, es una tarifa mínima (la Cámara la discute) y sin la
  tara de cada vehículo no hay un USD/t·km, solo una cota.

## Galápagos y tasa de descuento: segunda entrega (añadido el 2026-12-03)

Trece documentos más del usuario. Las cifras las extrajeron tres buscadores con número de línea; la Disposición
General Cuarta de la LOREG, el párrafo 109 de la sentencia y el índice 1.8 del plan del MEM se contrastaron en el
texto.

| Documento | Qué aporta | Uso en CIRCULA |
|---|---|---|
| Ley Orgánica de Régimen Especial de la Provincia de Galápagos (RO 2S 520, 11-jun-2015) | Disposición General Cuarta: «Las remuneraciones de los trabajadores del sector público y privado de la provincia de Galápagos se pagarán con un incremento que se calculará multiplicando el índice de precios anual al consumidor con respecto a los precios del Ecuador continental», para quienes ingresan desde 2015. La Reformatoria Segunda aplica el mismo índice a la décima cuarta solo de los servidores públicos (LOSEP). Art. 84: los barcos de carga llevan gratis al continente los residuos inorgánicos comercializables y especiales, al menos tres veces al año | `labor_USD_worker_y` de Galápagos, **indicativo** |
| Corte Constitucional, Sentencia 75-15-IN/21 (5-may-2021) | Desestima la inconstitucionalidad de la Disposición General Cuarta y exhorta al INEC a actualizar el IPC de Galápagos. Cita al INEC (may-2016): «los salarios de los trabajadores insulares en general tendrán un incremento equitativo del 80 %» (párr. 109) | Confirma que la norma rige |
| MEM, Plan de Transición Energética de Galápagos (may-2023) | IPC especial de Galápagos «en un valor de 1,8» respecto al continente (INEC, desde 2016; sec. 2.2); el transporte cuesta 3 veces más que en el continente (sec. 2.5); precio de adjudicación del proyecto fotovoltaico 0.45 USD/kWh; costo nivelado 2025 de 0.345 a 0.909 por isla (unidad dudosa en la conversión) | El índice 1.8; lo demás, contraste |
| BID, *Transición energética en Galápagos 2050* (IDB-DP-01078, dic-2024) | Repite las cifras del plan del MEM | Contraste |
| ELECGALAPAGOS, Plan Estratégico 2022-2025 | Precio medio de venta 0.12 USD/kWh (2021), déficit tarifario 4.67 ¢/kWh; generación 2021 de 55 231 MWh, 91.5 % diésel (50 542 MWh: Santa Cruz-Baltra 31 699, San Cristóbal 14 523, Isabela 4 084, Floreana 236) | Contraste: coherente con la tarifa del grupo 2 que ya usa CIRCULA |
| MTOP-SPTM-2016-0048-R, transporte marítimo de carga continente-Galápagos (RO 724, 1-abr-2016; texto original y consolidado) | Permisos, ciclos e inspecciones de las navieras; sanciona «no respetar el tarifario», pero no lo incluye | Ninguno |
| Registro Oficial Suplemento 724 (abr-2016) | Contiene la resolución anterior y el tarifario internacional del puerto de Esmeraldas; ninguna tarifa para Galápagos | Ninguno |
| Decreto Ejecutivo 308 (2024) | El archivo convertido está vacío | Ninguno |
| Castillo y Zhangallimbay (2021), *Revista de la CEPAL* 134 | Ya citado: 12 % administrativo; propuesta decreciente 11 / 4 / 3 / 2 % (0-5, 6-20, 21-50 y 51-100 años) | `discount_rate`, sin cambio |
| BID, *Planificación y priorización ex ante de la inversión pública en los países andinos* (IDB-TN-2171, may-2021) | En Ecuador «el único precio social que se utiliza es la tasa social de descuento (12%)», sin estudio que la respalde | Refuerza el 12 % |
| Perfil del proyecto PROFECPIAM (CUP 50610000.0000.386064, sept-2024) | Tabla 51: «Tasa de descuento 12,00%» en la evaluación económica de un proyecto público con dictamen | Refuerza el 12 % |
| Norma Técnica del Sistema Nacional de Planificación Participativa (RO 3S 635, 2022; reforma 2024) y su Guía metodológica para proyectos de inversión pública | Exigen flujo financiero, VAN, TIR y, si no es viable, evaluación económica; no fijan el valor de la tasa | La tasa sigue **indicativa** |

**Mano de obra en Galápagos (primer cálculo).** Con el índice 1.8 aplicado a la remuneración: 12 × 482 × 1.8 = 10 411.20; décima
tercera 867.60; décima cuarta 482.00 (un SBU: el Código del Trabajo no la ajusta y la LOREG solo la ajusta en el
sector público); fondo de reserva 8.33 % = 867.25; aporte patronal 11.15 % = 1 160.85. Total, 13 788.90 USD/año,
cargado primero como indicativo porque el índice era de 2016. **Lo sustituye el cálculo con el índice de 2025-2026
(«Tercera entrega»).**

**Tasa de descuento.** Tres documentos independientes (Castillo y Zhangallimbay, el BID y un perfil de proyecto de
2024) dicen que Ecuador evalúa con 12 %, pero ninguno de los recibidos es el acto que la fija, así que se mantiene
indicativa.

## Tercera entrega: índice de Galápagos, salarios sectoriales, combustibles y red (añadido el 2026-12-03)

Catorce archivos más. Las cifras las extrajeron cuatro buscadores con número de línea o página; el índice de
Galápagos se leyó directamente del CSV del INEC y la Tabla 2 de Ramirez et al. (2015) en el texto.

| Documento | Qué aporta | Uso en CIRCULA |
|---|---|---|
| INEC, Índice de Precios al Consumidor Espacial de Galápagos (IPCEG), tabulados del periodo jul-2025 a jun-2026, Cuadro 1 | Índice general **1.8777** («En Galápagos se necesita USD 1,88 para comprar la misma cantidad de bienes y servicios que se adquieren en el continente por USD 1,00»); transporte 2.90; vivienda, agua, electricidad y gas 1.53 | `labor_USD_worker_y` de Galápagos, **verificado** |
| INEC (2016), metodología del IPCEG | El índice es una paridad de poder adquisitivo Galápagos/continente hecha para aplicar la Disposición General Cuarta de la LOREG | Respalda el uso del índice |
| Acuerdo MDT-2024-301, Anexo 1: salarios mínimos sectoriales 2025 | No hay rama de residuos ni de biomasa. En las afines: Electricidad, gas y agua, operador de máquinas 484.37 USD/mes, jefe de mantenimiento 509.99; industria química, operador de maquinaria industrial 492.02, trabajador industrial 480.28; ingenios, operador técnico de caldero 488.41 | Contraste: 3-5 % sobre el SBU de 2025; se mantiene el SBU de 2026 (482) como mínimo |
| IESS, Resolución C.D. 625 (31-dic-2020; RO S 403, 4-mar-2021), Reglamento de aseguramiento, recaudación y cartera | No fija tasas de aporte: remite a las C.D. 501 y C.D. 515, que siguen vigentes; deroga partes de las C.D. 516, 554 y 575 | Confirma el 11.15 % patronal |
| OIT, nota técnica sobre la afiliación de independientes (Vinueza, c. 2021) | Independientes: 17.60 % (C.D. 515); nada sobre relación de dependencia | Ninguno |
| Código Orgánico Monetario y Financiero, Libro I (Lexis, reforma 2022; los dos archivos son idénticos) | Las tasas de interés las fija la Junta de Política y Regulación (arts. 130-131); ninguna cifra ni tasa de descuento | Ninguno |
| Decreto Ejecutivo 308 (26-jun-2024), Reglamento Codificado de Regulación de Precios de Derivados de Hidrocarburos (PDF escaneado) | Gas natural: doméstico 0.50 y comercial 1.786087 USD/MMBTU; para la industria y los demás segmentos el precio lo fija cada actor (art. 9.3). Derivados para la industria, igual (art. 4.1). Diésel para generación eléctrica 0.8042 USD/gal; fuel oil 4 para generación 0.48-0.62 USD/gal; nada propio de Galápagos | Confirma que el gas natural industrial no tiene precio regulado: se mantiene el precio en terminal de EP Petroecuador |
| Ramirez, Rivela, Boero, Melendres y Espinoza (2015), LCA of the electricity network in Ecuador (CILCA 2015) | 1 kWh distribuido en 2012 (CML-IA): GWP 0.351 kg CO2-eq, ODP 3.95e-8 kg CFC-11-eq, POCP 1.48e-4 kg C2H4-eq, AP 4.69e-3 kg SO2-eq, EP 5.00e-4 kg PO4-eq; la parte fósil aporta más del 98 % del GWP, AP y ODP | AP y ODP de la red de Ecuador continental, **indicativos**; el AP queda sustituido por el cálculo de la nota 26 |
| Ramirez, Rivela, Boero y Melendres (2019), *Energy Policy* 125:467-477 | Inventario y caracterización por tecnología fósil (FO-SP, FO-ICE, NG-GT, D-GT); p. ej. AP 1.31e-2 kg SO2-eq/kWh con fuel oil en turbina de vapor | Contraste |
| Ramirez et al. (2020), *Renew. Sustain. Energy Rev.* 134:110373 | Las mismas tecnologías más la hidroelectricidad (GWP 3.14-8.38 g CO2-eq/kWh); el impacto del mix por año solo está en figuras | Contraste |
| Lazo-Vásquez, Urbina y Rivela (2021), *Rev. Virtual Quím.*, ACV de Agoyán y Paute | Hidroelectricidad de embalse y de pasada | Contraste |
| «Primer Informe Bienal de Transparencia» (sept-2025) | Es el de **Nicaragua**, no el de Ecuador | Ninguno |

**Mano de obra en Galápagos.** Con el índice de 2025-2026: remuneración 12 × 482 × 1.8777 = 10 860.62; décima
tercera 905.05; décima cuarta 482.00 (sin ajuste); fondo de reserva 8.33 % = 904.69; aporte patronal 11.15 % =
1 210.96. Total, **14 363.32 USD/año**, 1.82 veces el del continente. Pasa a verificado como mínimo legal: ley,
índice oficial vigente y sentencia son fuentes primarias. Si la décima cuarta también se multiplicara, subiría a
14 786.37 (3 % más), así que el valor es una cota inferior, igual que el del continente.

**Red de Ecuador: AP y ODP.** CIRCULA evalúa con TRACI y los estudios ecuatorianos con CML-IA, así que solo AP (kg
SO2-eq) y ODP (kg CFC-11-eq) comparten unidad. Las razones del mix de 2012, AP/GWP = 0.01336 y ODP/GWP = 1.13e-7, son
3.6 y 5.3 veces las genéricas porque la parte térmica del país quema fuel oil con mucho azufre. Como la parte fósil
explica más del 98 % de las tres categorías, se escalan al GWP oficial de 2025: AP = 1.49e-3 kg SO2-eq/kWh (antes
4.1e-4) y ODP = 1.25e-8 kg CFC-11-eq/kWh (antes 2.3e-9). Son indicativos: suponen que la mezcla de tecnologías fósiles
de 2025 se parece a la de 2012 y la caracterización de AP en CML y TRACI no es idéntica. EP, smog, PM y ecotoxicidad
siguen genéricos. En Galápagos (diésel en motores) se tratan aparte en la quinta entrega.
**Sustituido para AP, EP, smog y PM** (2026-12-03): ahora se calculan con datos publicados en
`docs/entrenamiento/26_red_ecuador_traci.md`; el ODP sigue con esta razón.

## Cuarta entrega: flete marítimo a Galápagos, inventario nacional y ACV de la electricidad (añadido el 2026-12-03)

| Documento | Qué da | Uso en CIRCULA |
|---|---|---|
| Resolución SPTMF 009/11 (Registro Oficial 386, 16-feb-2011) | Tarifas de cabotaje Guayaquil–Galápagos «y viceversa», art. 9. Cemento, yeso, cal y arena por tonelada: ruta 1 (San Cristóbal) 58.95, ruta 2 (Santa Cruz) 64.68, ruta 3 (Isabela, Floreana) 71.48 USD/t. Art. 6: cada nave cede un contenedor de 32 m³ para el retorno de desechos | **Cenizas en Galápagos** (indicativo, abajo) |
| Resolución MTOP-SPTM-2020-0054-R (21-ago-2020) | Normativa del transporte de carga a Galápagos: arts. 10-11, las tarifas se revisan periódicamente; transitoria primera, levantamiento técnico en 180 días. No trae cifras de flete | Contexto |
| Resolución MIT-SPTM-2026-0115-R (Registro Oficial 335, 28-jul-2026) | Reforma el art. 13 de la anterior: tres días libres y tarifas de demoraje por W/M y día (5.67-14.41 USD) | Ninguno (el demoraje es evitable) |
| Resolución 010-CGREG-07-03-2023 | Operador portuario de carga en Galápagos: rutas 1 y 2, 30 % del flete más IVA y 10 % sin IVA por gabarra; ruta 3, 20 % más IVA | Recargo sobre el flete |
| Resolución MIT-SPTM-2026-0007-R (Registro Oficial 209, 22-ene-2026) | Tasas de la SPTMF por permisos y matrículas | Ninguno |
| Matriz conjunta 2026 (agenda regulatoria) | Propuestas de reforma normativa | Ninguno |
| Registro Oficial 2015 | El archivo llegó vacío | Ninguno |
| MAATE (2024), Quinta Comunicación Nacional y Primer Reporte Bienal de Transparencia, y su Documento del Inventario Nacional 2022 | Los dos archivos grandes de la Comunicación son idénticos. Inventario 2022, categoría 1.A.1.a (electricidad y calor como actividad principal): CO2 2 605.3 kt, NOx 4.4 kt, CO 0.8 kt, COVDM 0.1 kt, SOx 12.9 kt. No da factor de emisión de la red ni datos de Galápagos | Contraste, sin cambio (abajo) |
| Parra et al. (2020), Appl. Sci. 10, 3806 | ACV de electricidad con aceite de palma y aceite de cocina usado en Floreana (CML 2001). No publica el ACV del diésel por kWh | Ninguno |
| UNECE (2021), Life Cycle Assessment of Electricity Generation Options; Marchi et al. (2026), Sustainability 18, 1994 | ACV por tecnología con ILCD/EF o ReCiPe, regiones sin Ecuador (salvo centrales hidráulicas en la revisión) | Ninguno: otras unidades |
| Ramirez et al. (2020), RSER 134, 110373 | Ya revisado en la tercera entrega | Sin cambio |

**Cenizas en Galápagos (indicativo).** Disposición en el relleno del continente (30.08 USD/t en 2026) más el flete de regreso
y el operador portuario, sin IVA (es crédito tributario de la empresa):

- Santa Cruz: 30.08 + 64.68 × 1.40 = **120.63 USD/t**
- San Cristóbal: 30.08 + 58.95 × 1.40 = **112.61 USD/t**
- Isabela: 30.08 + 71.48 × 1.20 = **115.86 USD/t**

Antes las islas usaban el genérico de 25 USD/t. Es indicativo por tres razones: la tarifa es nominal de 2011 (la última
con cifras entre los documentos; la normativa de 2020 manda revisarla, y no ha llegado una posterior), la ceniza se
trata como carga a granel por peso, y la ceniza podría salir gratis como residuo municipal (contenedor de 32 m³ por
viaje, SPTMF 009/11 art. 6; LOREG art. 84). Por eso el valor es la cota alta para un generador industrial que paga el
flete. Con la inflación de 2011 a 2025 el flete sería mayor.

**Contraste de la red con el inventario.** Las emisiones directas de 1.A.1.a dan, por kg de CO2, 4.95e-3 kg de SOx y
1.69e-3 kg de NOx; en TRACI (SO2 = 1, NOx = 0.7) son 6.1e-3 kg SO2-eq por kg de CO2 solo en chimenea. La razón de ciclo
de vida que usa CIRCULA (Ramirez et al., 2015) es 1.34e-2: la combustión explica algo menos de la mitad y el resto
vendría de la extracción y la refinación del combustible. Es coherente, así que el AP no cambia. El inventario no sirve
para EP, smog ni PM de ciclo de vida: solo trae emisiones directas, y con ellas el EP saldría cinco veces menor que el
valor actual, una subestimación por dejar fuera la cadena de suministro.

## Quinta entrega: red de Galápagos, tasas de residuos, gabarras, tasa de descuento y México (añadido el 2026-12-03)

| Documento | Qué da | Uso en CIRCULA |
|---|---|---|
| Ramirez, Rivela, Boero y Melendres (2019), Energy Policy 125, 467-477 (ya recibido) | Tabla 2, motores de combustión interna a fuel oil (FO-ICE), promedio 2012: CO2 0.672, NOx 6.97e-3, SO2 2.88e-3, PM 3.90e-4 kg/kWh. Tabla 4 (CML, ciclo de vida): GWP 0.776, ODP 1.02e-7, AP 8.21e-3 | **Red de Galápagos** (abajo) |
| McCallum et al. (2021), Applied Energy 299, 117325 | Generadores diésel aislados en Alaska, ReCiPe: por MWh, 1 345 kg CO2-eq, ODP 1.88e-4, acidificación 13.4 kg SO2-eq, oxidantes 20.5 kg NMVOC | Contraste de la red de Galápagos |
| U.S. EPA, AP-42, sección 3.4 (abril 2025) | Factores de emisión de motores diésel grandes, sin control | Contraste (no cargado: factores de EE. UU.) |
| Ordenanza que fija las tasas de gestión integral de residuos, cantón Santa Cruz (Registro Oficial, Edición Especial 291, 30-may-2012) | Tasa mensual por rango de consumo eléctrico (negocios: 1.70 a 160.57 USD/mes), malezas 4.00 USD/m³; financia el retorno al continente de los voluminosos (art. 27 del reglamento) | Ninguno: no hay tarifa por tonelada para un generador industrial |
| Resolución MTOP-SPTM-2016-0116-R (gabarras) | Gabarra desde el fondeadero: 103.60 USD por TEU lleno, 7.97 USD por t o m³ de carga suelta; la paga el armador | Ninguno: ya incluida en el recargo del 10 % de la CGREG 010-2023 |
| Ordenanza de Balzar (Registro Oficial, Edición Especial 926, 2017) | Tasa anual de basura: industrial 10 % de la RBU | Ninguno: tasa fija, no por tonelada |
| CARE (2007), guía de gestión integral de residuos | Metodología municipal; caso San Cristóbal | Ninguno |
| Acuerdo Interministerial 002-2010 (SENPLADES y Finanzas) | Aprueba las normas de inclusión de proyectos en los planes de inversión; las normas van en un anexo que no llegó | Ninguno: no fija la tasa |
| SENPLADES, Anexo 1, estructura y guía de presentación de proyectos | Pide VAN y TIR con «la tasa de descuento utilizada», sin fijarla | Ninguno |
| Candia, Perrotti y Aldunate (2015), CEPAL Serie Manuales 83 | Resumen de las metodologías oficiales de la región. El 12 % que cita es la tasa de Costa Rica (MIDEPLAN); Panamá también usa 12 %. La sección de Ecuador no da tasa | Ninguno: la tasa de Ecuador sigue indicativa |
| SHCP (2020), memoria de la reforma a la Ley del Seguro Social y a la Ley del SAR | Cuotas de retiro, cesantía y vejez al final de la transición: patrón 5.150 % hasta 1 SM y hasta 13.875 % sobre 4 UMA | México (abajo) |
| IMSS, ACDO.AS2.HCT.270126/9.P.DIR (DOF 6-feb-2026) | Costos de mano de obra por m² en construcción; UMA 2026: 117.31 MXN/día | México (abajo) |
| Compendio de agua y saneamiento (2024), Urban Water Cycle Modelling and Management (MDPI), Registros Oficiales 365 (2011), 370 (2018) y el índice de legislación de 2026 | Sin tarifas de agua ni de residuos por unidad para los sitios del catálogo (corrección del 2026-12-09: el RO 370 sí trae el pliego de agua de Isabela, art. 43; la tabla sale desordenada en la extracción de texto; ver la duodécima entrega) | Ninguno |

**Red de Galápagos (indicativa; cambian los resultados de las islas).** Antes, las categorías distintas del GWP
venían de una red genérica escalada con el GWP, que en una red de motores diésel subestima lo que depende del NOx.
Ahora:

- AP, EP y smog: el NOx directo de los motores de combustión interna ecuatorianos (6.97e-3 / 0.672 = 0.0104 kg por kg
  de CO2) por el GWP de cada isla, caracterizado con los factores TRACI del catálogo (0.7, 0.04429 y 24.79). Es una
  cota inferior: no cuenta el SO2 (el diésel tiene poco azufre) ni la cadena de suministro.
- ODP: razón de ciclo de vida de los mismos motores, 1.02e-7 / 0.776.
- PM y ecotoxicidad: siguen genéricas escaladas (el PM medido es de fuel oil, más sucio que el diésel).

| Santa Cruz | Antes | Ahora |
|---|---|---|
| AP (kg SO2-eq/kWh) | 2.49e-3 | 4.91e-3 |
| EP (kg N-eq/kWh) | 2.85e-4 | 3.11e-4 |
| Smog (kg O3-eq/kWh) | 0.039 | 0.174 |
| ODP (kg CFC-11-eq/kWh) | 1.4e-8 | 8.9e-8 |

San Cristóbal e Isabela cambian en la misma proporción. Contraste con los generadores diésel de Alaska (McCallum et al.,
2021): ODP/GWP 1.40e-7 (CIRCULA 1.31e-7); su acidificación (9.96e-3 por kg de CO2-eq) y sus oxidantes (0.015 kg
NMVOC-eq) quedan por encima de los valores de CIRCULA (7.3e-3 y 0.010 kg de NOx), como corresponde a una cota inferior.

**México, mano de obra: sigue pendiente.** La memoria de la SHCP da la tabla de retiro, cesantía y vejez (patrón 5.150 %
para un salario mínimo) y el acuerdo del IMSS da la UMA 2026 (117.31 MXN/día). Falta el salario mínimo 2026 (DOF de
diciembre de 2025) y las demás cuotas con su artículo de la Ley del Seguro Social (enfermedad y maternidad, invalidez y
vida, guarderías, riesgo de trabajo), el 5 % del INFONAVIT y las prestaciones de la Ley Federal del Trabajo.

## Sexta entrega: anexo del Acuerdo 002-2010, NIC 19 y normas monetarias (añadido el 2026-12-03)

| Documento | Qué da | Uso en CIRCULA |
|---|---|---|
| Acuerdo Interministerial 002-2010, texto completo con el anexo (Registro Oficial 365, 18-ene-2011) | Normas de inclusión de proyectos en los planes de inversión. El numeral 4.2.4 pide VAN y TIR, y el 4.2.5 dice que esos indicadores «son referenciales y su utilización dependerá de la metodología»; el esquema de programas (cap. 14) pide VANf, TIRf, VANe y TIRe | Ninguno: el anexo tampoco fija la tasa |
| NIC 19, Beneficios a los empleados (IASB, versión 2010) | Párr. 78: la tasa de descuento de las obligaciones por beneficios se toma de los bonos empresariales de alta calidad (o de los bonos del gobierno donde no haya mercado) | Ninguno: es una tasa contable para pasivos laborales, no una tasa social para evaluar proyectos |
| Resolución JPRM-2022-020-M de la Junta de Política y Regulación Monetaria (RO Suplemento 138, 31-ago-2022, reformada a 2024-05-06) | Sistema de pagos, depósito de valores, calificación de activos de riesgo, cheques | Ninguno |
| SEPS, nota técnica de la norma de riesgo de mercado (Resolución SEPS-IGT-IGS-INSESF-INR-INGINT-2023-0034) | Para los reportes de sensibilidad descuenta con la tasa activa o pasiva referencial del BCE de la semana de corte | Ninguno: tasa de mercado de corto plazo, no social |

La tasa de descuento de Ecuador sigue en 12 %, indicativa. Con el anexo completo ya se puede descartar que el Acuerdo
002-2010 sea el acto que la fija.

## Séptima entrega: transporte marítimo y servicios portuarios (añadido el 2026-12-03)

| Documento | Qué da | Uso en CIRCULA |
|---|---|---|
| Resolución MTOP-SPTM-2018-0082-R (13-ago-2018) | Normativa del transporte de **pasajeros** entre puertos poblados de Galápagos; prohíbe a esas naves llevar carga (art. 5). Las tarifas van en un anexo 2 que no llegó | Ninguno: no es flete de carga |
| Resolución MTOP-SPTM-2016-0060-R, normas de los servicios portuarios (RO 732, 13-abr-2016) | Requisitos del operador portuario de carga en Galápagos (art. 12: centro de acopio en Guayaquil, descarga en San Cristóbal y Santa Cruz, facturación «en base a tarifarios autorizados por la SPTMF») | Ninguno: no trae el tarifario |
| SPTM, Boletín estadístico 2021 | Movimiento de carga y naves del sistema portuario; ficha del terminal de cabotaje Storeocean (Guayaquil), punto de salida de la carga a Galápagos | Ninguno: volúmenes, sin precios |

El flete a Galápagos sigue con la tarifa de 2011 (SPTMF 009/11) y las cenizas de las islas siguen indicativas.

## Octava entrega: reforma de 2020 del operador de carga a Galápagos (añadido el 2026-12-03)

| Documento | Qué da | Uso en CIRCULA |
|---|---|---|
| SPTMF 009/11 (Registro Oficial 386, 16-feb-2011), PDF | Es la tarifa ya cargada; dice que actualiza por inflación la DIGMER 006/06 (RO 281, 31-may-2006) | Confirma la fuente de las cenizas de Galápagos |
| Resolución MTOP-SPTM-2016-0060-R, versión LOTAIP con la reforma MTOP-SPTM-2016-0071-R | Mismo texto que en la séptima entrega; sin tarifario | Ninguno |
| Resolución MTOP-SPTM-2020-0001-R (9-ene-2020; Registro Oficial 153, 3-mar-2020) | Reemplaza el art. 12 de la 2016-0060-R. Transitoria tercera: el CGREG aprueba la **lista de precios máximos** del operador portuario de carga de Galápagos (OPCG), anexa a su permiso. Transitoria cuarta: el OPCG factura también el servicio de gabarra. Reforma el art. 9 de la 2016-0116-R: el precio de la gabarra se pacta en libre competencia y se registra en la SPTMF | Respalda el tratamiento actual: los recargos de la CGREG 010-2023 son esa lista de precios máximos e incluyen la gabarra. No toca el flete naviero |
| Resolución 002-CTPCCG-CGREG-16-05-2024 (comité de contingencias de la carga a Galápagos) | Pide itinerarios más cortos para las rutas 1, 2 y 3 y revisar permisos de dos navieras | Ninguno: sin precios |

El flete Guayaquil–Galápagos sigue siendo el de 2011; ninguna norma posterior recibida lo reemplaza. Las cenizas de las
islas siguen indicativas.

## Novena entrega: agua de San Cristóbal (añadido el 2026-12-09)

| Documento | Qué aporta | Uso en CIRCULA |
|---|---|---|
| GAD Municipal de San Cristóbal, ORD-004-GADCSC-2016, Ordenanza reformatoria a la Ordenanza sustitutiva de agua potable y alcantarillado (aprobada el 6-jul-2016, sancionada el 8-jul-2016; PDF escaneado, leído como imagen) | Art. 7: industrial 1.17 / 1.42 / 1.92 USD/m³ (0-25, 26-50, > 50 m³/mes), cargo básico 5.85 USD (0-5 m³). Art. 8: agua por tanquero, industrial 0.05 USD/galón (150 USD por 3000 galones, unos 13.2 USD/m³); agua cruda 0.02 USD/galón. Art. 9: alcantarillado industrial 45 % del consumo. Disp. general tercera: tarifa fija rural industrial 6.30 USD/mes | `water_USD_m3` = 1.92, Galápagos (San Cristóbal), **verificado** |

- Se carga el bloque de más de 50 m³/mes, el que paga una planta con consumo continuo, sin el alcantarillado (con él,
  1.92 × 1.45 = 2.78 USD/m³), como en Portoviejo. El tanquero queda fuera: es para quien no tiene red.
- La ordenanza entra en vigencia con su publicación en el Registro Oficial, que no se vio; no se halló una reforma
  posterior. Santa Cruz e Isabela siguen con el valor genérico.

## Décima entrega: tarifas de agua de Cuenca y Guaranda (añadido el 2026-12-09)

| Documento | Qué aporta | Uso en CIRCULA |
|---|---|---|
| ETAPA EP, «Conoce nuestras tarifas de agua potable y saneamiento 2024» (facturas desde abril de 2024) | Industrial - construcción: cargo fijo 4.44 USD/mes; 0.890 USD/m³ (0-50 m³) y 1.325 USD/m³ (> 50 m³); alcantarillado = 50 % del valor facturado por agua. Costo de ETAPA: 0.70 (agua) + 0.55 (saneamiento) = 1.25 USD/m³ | Contraste del agua de Ecuador continental |
| Metodología de aplicación del pliego tarifario aprobado en 2021, gradualidad 2 (hoja de cálculo, mar-2023; por la categoría «GAD Guaranda», de la empresa de agua de Guaranda) | Productiva: 0.46 / 0.50 / 0.63 USD/m³ de agua y 0.05 / 0.06 / 0.07 de alcantarillado (0-25, 26-50, > 50 m³); rubro fijo 6.61 USD/mes. No cita la resolución ni la fecha de vigencia | Contraste del agua de Ecuador continental |
| GAD Santa Cruz, ordenanzas 0049-CC-GADMSC-2015 (RO Ed. Esp. 783, 28-nov-2016), 0066-CC-GADMSC-2017 y 100-CC-GADMSC-2020 (RO Ed. Esp. 1506, 29-ene-2021) | Crean la Empresa Pública de Agua Potable y Alcantarillado de Santa Cruz, cuyo directorio fija las tarifas y publica el cuadro tarifario en su web (0066, arts. 25 y 41); ninguna trae tarifas | Ninguno (las tarifas están en la 92-CC-GADMSC-2020, abajo) |

- Con San Cristóbal (1.92), la tarifa industrial del bloque más alto va de 0.63 (Guaranda) a 1.92 USD/m³; Portoviejo
  (1.50) queda dentro. El valor de Ecuador continental no cambia y sigue **indicativo**: no hay tarifa nacional.

## Undécima entrega: agua de Santa Cruz (añadido el 2026-12-09)

| Documento | Qué aporta | Uso en CIRCULA |
|---|---|---|
| GAD Santa Cruz, Ordenanza 92-CC-GADMSC-2020, sustitutiva de la de agua potable y alcantarillado (RO Ed. Esp. 645, 8-jun-2020; deroga la 0066; PDF escaneado, leído como imagen) | Art. 33, Puerto Ayora, industrial: tarifa básica fija 6.75 USD (0-5 m³), 1.35 / 1.45 / 1.55 USD/m³ (5-25, 25-50, > 50 m³/mes); art. 34, Bellavista: 6.55 USD y 1.31 / 1.41 / 1.51 USD/m³; art. 35: alcantarillado industrial 55 % del valor del agua; art. 37: hidrantes, agua tratada 1.45 y cruda 0.50 USD/m³. Nada sobre residuos | `water_USD_m3` = 1.55, Galápagos (Santa Cruz), **verificado** |

- Bloque de más de 50 m³/mes en Puerto Ayora, sin alcantarillado (con él, 1.55 × 1.55 = 2.40 USD/m³), como en San
  Cristóbal y Portoviejo. Salvedades: plan de gradualidad hasta 2023 (transitoria primera) y revisión del pliego cada
  dos años (disposición general tercera); no se halló un pliego posterior. Isabela sigue con el valor genérico.

## Duodécima entrega: agua de Isabela (añadido el 2026-12-09)

| Documento | Qué aporta | Uso en CIRCULA |
|---|---|---|
| GAD Isabela, Ordenanza municipal que regula el servicio público y funcionamiento del sistema de agua potable y su estructura tarifaria (RO 370, 19-nov-2018), art. 43 | Pliego con medidor; la tarifa se aplica a todo el consumo según el nivel mensual (pago = m³ × tarifa). Productiva: 1.62 (5-20 m³), 1.95 (25-30), 2.27 (35-60), 2.43 (70-100) y 2.60 USD/m³ (150 m³ o más). Tanquero 2.97 USD/m³ (art. 44); costos administrativos 1.00 USD (art. 47). Deroga la ordenanza del nuevo sistema (RO 524, 4-mar-2016) | `water_USD_m3` = 2.60, Galápagos (Isabela), **verificado** (tarifa nominal) |
| Reforma de 2021 (RO EE 1630, 27-jul-2021) | Rebaja del 50 % de julio a diciembre de 2021 (pandemia) | Ninguno (vencida) |
| Reforma de 2025 (RO EE 619, 24-sep-2025) | Medidores y procedimiento; sin tarifas | Ninguno |
| Reforma de 2026 (RO EE 1601, 19-ago-2026) | Disposición transitoria: cobro del 50 % hasta la implementación del nuevo sistema de agua potable (plan maestro de COPADE), como compensación ordenada por un juez por la calidad del agua | Salvedad en la fuente: hoy se cobra 1.30 USD/m³ |
| Ordenanza del nuevo sistema (RO 524, 2016, PDF escaneado) y ordenanza y reforma anteriores que reglamentan el servicio | Derogadas por la de 2018 | Ninguno |
| Presentación de la tasa de residuos sólidos de Santa Cruz (2021, inducción CGREG) | Cobro por funda (10-120 L), no por tonelada | Ninguno: pasarla a USD/t exige una densidad supuesta |

- Se carga la tarifa nominal (2.60 USD/m³, 150 m³/mes o más) y no la rebajada: la rebaja es una compensación temporal
  por un servicio que no cumple la norma de calidad, ligada a obras pendientes, y CIRCULA evalúa la planta a lo largo
  de su vida útil. Con la rebaja vigente el costo actual es 1.30 USD/m³; el usuario puede cargarlo a mano.

## Pendiente

- Transporte: el informe o la resolución de la ANT (fuente primaria) y la tara o la carga útil de los vehículos, o
  un flete real cotizado en USD/t para una ruta conocida.
- Reactivos: un costo de tratamiento por kg de DQO o por m³ con su DQO.
- Galápagos: una tarifa de flete marítimo posterior a 2011 (o una cotización) y la tasa del relleno
  de cada isla, para pasar las cenizas de indicativas a verificadas.
- Tasa de descuento: el acto de la Secretaría Nacional de Planificación que fija el 12 % (el Acuerdo 002-2010,
  ya completo, no la fija; podría estar en una norma técnica posterior o en la guía de dictamen de prioridad).
- México: salario mínimo 2026 (DOF), cuotas del IMSS por artículo, INFONAVIT y prestaciones de ley; agua.
- Red: un ACV del mix reciente con TRACI, o con EP, smog y PM en unidades convertibles; para Galápagos, las emisiones
  medidas de sus motores diésel (auditorías ambientales de ELECGALÁPAGOS).

## Búsqueda de fuentes TRACI para la red de Ecuador (2026-12-03)

Objetivo: quitar la marca «Dato local: revise» de las categorías de la red de Ecuador continental distintas del GWP.
Se buscó por tres vías; las referencias marcadas «sin verificar» solo se vieron en resúmenes de buscadores.

1. **ACV publicado de la red con TRACI: no existe** en lo encontrado. Todos los ACV del mix ecuatoriano usan CML-IA
   (Ramirez et al., 2015, 2019, 2020), ReCiPe (Arcentales et al., 2023, por km) o GEMIS (Ayala-Chauvin et al., 2021).
   El único trabajo ecuatoriano con TRACI 2.1 que apareció es un ACV de cacao (Torres Castillo et al., 2025, Ciencia
   UNEMI), no de electricidad. Sin abrir: tesis EPN CD-6231 (ACV de Agoyán y Paute), porque el proxy bloquea el
   repositorio.
2. **ecoinvent:** no se pudo confirmar que tenga un conjunto de datos con geografía EC (Roibás et al., 2016, J. Clean.
   Prod., escriben que no lo tenía; versión no declarada). TRACI 2.1 figura entre los métodos de ecoinvent 3.10 y
   3.10.1 (informe de implementación, sin verificar). La licencia educativa gratuita es solo para países de renta baja
   y media-baja; Ecuador y Chile probablemente no califican (sin verificar). No hay valores públicos.
3. **Cálculo propio:** el obstáculo no es el método sino el inventario. Ningún estudio tabula las siete categorías
   TRACI por tecnología para el trópico (solo FV en EE. UU. y Canadá). La vía viable es caracterizar con los factores
   TRACI del catálogo (ya verificados) el inventario por kWh de cada tecnología ecuatoriana de Ramirez et al. (2019,
   Energy Policy 125:467-477; 2020, RSER 134:110373), ponderado con la generación de 2025 por tecnología de CENACE o
   ARCONEL. El resultado tendría estado «calculado con datos publicados», no «verificado».

Contraste de GWP de la hidroelectricidad, a resolver antes de calcular: Ramirez et al. (2020) dan 3.14 (pasada) y
8.38 g CO2-eq/kWh (embalse); Briones-Hidrovo et al. (2017, Renewable Energy; sin verificar) dan 547 kg CO2-eq/MWh para
un embalse ecuatoriano al incluir el metano del embalse. El factor oficial del S.N.I. es de combustión y no incluye
ese metano.

Documentos pedidos al investigador: material suplementario de Ramirez et al. (2019) y apéndice A de Ramirez et al.
(2020), con el inventario por kWh; generación por tecnología de 2025 (Informe Anual CENACE 2025 o Estadística Anual y
Multianual del Sector Eléctrico 2025); Briones-Hidrovo et al. (2017); tesis EPN CD-6231.

Resultado de la vía 3: AP, EP, smog y PM de la red EC calculados con datos publicados; método, cifras y limitaciones en
[26_red_ecuador_traci.md](26_red_ecuador_traci.md).

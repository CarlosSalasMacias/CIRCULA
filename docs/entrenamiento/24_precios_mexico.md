# Lote 17: precios locales de México (ocho documentos; dos valores al catálogo)

Documentos recibidos el 2026-12-03, convertidos a texto. Las cifras se leyeron en el texto convertido con su número
de línea. Las páginas del DOF y de Banxico que indicó el usuario no se pudieron abrir desde la sesión (el dominio no
resuelve), así que no se usaron.

| Documento | Qué aporta | Uso en CIRCULA |
|---|---|---|
| SHCP, Unidad de Inversiones (2022), *Estimación de la tasa social de descuento (o el costo de oportunidad económico de capital) para proyectos de inversión pública* | TSD estimada de 10.9 % con datos 2003-2020; recomienda mantener la oficial en 10 % (resumen ejecutivo y recomendaciones) | `discount_rate` = 0.10 |
| CNE, oficio F00.06.UE/2658/2026 (30-sep-2026), tarifas finales del Suministro Básico desde el 1-oct-2026, Anexo II | Cargos de la tarifa GDMTH (gran demanda en media tensión horaria) por división de distribución | Pendiente: faltan las horas de cada periodo y el tipo de cambio |
| CFE, tarifas reguladas de distribución 2026 (DOF 23-ene-2026; dos copias) | Cargo de distribución GDMT por división, en pesos/kW-mes | Ya incluido en el oficio de la CNE |
| SAT, Anexo 4 de la RMF 2026 (DOF 28-dic-2025), cantidades actualizadas de la LFD | Art. 223, apartado A: derecho por m³ de agua según zona de disponibilidad | No se carga: depende de la zona del municipio |
| SEMARNAT, zonas de disponibilidad 2026 (DOF 31-mar-2026, edición vespertina) | Zona de cada cuenca y acuífero | Sirve para elegir la zona del art. 223 en cada proyecto |
| Banco Central del Ecuador, *Boletín analítico del sector petrolero*, tercer trimestre de 2026 | Producción, exportaciones y precios del crudo ecuatoriano | Ninguno |

## Tasa de descuento

La SHCP fija una tasa social de descuento única de 10 % para los proyectos del sector público. La reestimación de la
Unidad de Inversiones da 10.9 % en promedio, con tendencia a la baja (cerca de 8 % en 2020), y recomienda mantener el
10 %. CIRCULA la usa para anualizar el CAPEX. Es la tasa de un evaluador público; un inversor privado puede exigir
una mayor, y el usuario puede cambiarla en el formulario.

## Electricidad: 0.1227 USD/kWh (añadido el 2026-12-03)

Documentos añadidos: el acuerdo de la CNE CT/11.SE/8-2025 que fija las tarifas finales del suministro básico de 2026
(reproducido en el DOF por CFE el 23-ene-2026, nota 5783862). Trae los periodos horarios en la Tabla 5 y los
criterios de la GDMTH en la Tabla 51. También la serie diaria del tipo de cambio FIX de Banxico (SIE, 2006 a
dic-2026).

La tarifa de una planta industrial en media tensión es la GDMTH. Los cargos son los del Anexo II del oficio de la
CNE, vigentes desde el 1-oct-2026.

**Horas por franja.** Las horas salen de la Tabla 5 del acuerdo, Sistema Interconectado Nacional (SIN), en horas por
semana:

| Temporada | Base | Intermedio | Punta |
|---|---|---|---|
| Verano (primer domingo de abril al sábado anterior al último domingo de octubre; 2026: 203 días) | 56 | 102 | 10 |
| Invierno (162 días) | 56 | 90 | 22 |

Ponderadas por la duración de cada temporada, son 33.3 % base, 57.5 % intermedio y 9.1 % punta. Los días festivos
(que cuentan como domingo) no se incluyen; moverían unas pocas horas de intermedio a base.

**Fórmula.** Se supone operación continua y carga constante (7920 h/año), igual que en Ecuador. Con carga constante,
la demanda máxima de cada periodo es la misma.

> precio (pesos/kWh) = 0.1801 + 0.0076 + 0.0069 + Σ fracción × generación de la franja + 12 × (distribución + capacidad) / 7920

Se convierte con el FIX promedio de octubre de 2026, el mes de la tarifa: 18.434 MXN/USD, promedio de 22 días hábiles.
No se incluyen el cargo fijo de suministro (de 198 a 1114 pesos/mes, despreciable por kWh en una planta de cientos de
kW), el IVA (recuperable) ni el derecho de alumbrado municipal.

**Resultado por división del SIN** (USD/kWh):

| División | USD/kWh |
|---|---|
| Golfo Norte | 0.1105 |
| Noroeste | 0.1107 |
| Norte | 0.1138 |
| Sureste | 0.1190 |
| Golfo Centro | 0.1192 |
| Oriente | 0.1195 |
| Valle de México Centro | 0.1216 |
| **Valle de México Sur (mediana)** | **0.1227** |
| Valle de México Norte | 0.1232 |
| Bajío | 0.1243 |
| Centro Sur | 0.1246 |
| Jalisco | 0.1263 |
| Centro Oriente | 0.1282 |
| Centro Occidente | 0.1289 |
| Peninsular | 0.1339 |

El valor de país es la mediana, 0.1227 USD/kWh. El rango entre divisiones es de ±9 %. Baja California y Baja
California Sur no son del SIN: tienen periodos horarios propios y cargos más altos (en Baja California Sur la
generación en punta es de 3.42 pesos/kWh). Para una planta en esas divisiones hay que recalcular.

## Agua (no se carga)

Art. 223 de la LFD, apartado A, cuota por m³ de agua (pesos, 2026):

| Zona | Superficial | Subterránea |
|---|---|---|
| 1 | 23.6460 | 31.8622 |
| 2 | 10.8860 | 12.3333 |
| 3 | 3.5694 | 4.2944 |
| 4 | 2.7295 | 3.1215 |

Es el derecho federal por extraer agua de una concesión propia, no la tarifa de un organismo operador municipal. Varía
diez veces entre zonas, así que depende de la ubicación exacta de la planta. Queda como dato local por revisar.

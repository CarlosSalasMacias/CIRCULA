# Lote 17: precios locales de México (seis documentos; un valor al catálogo)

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

## Electricidad (pendiente)

La tarifa que corresponde a una planta industrial conectada en media tensión es la GDMTH. Cargos del Anexo II del
oficio de la CNE, división Bajío (desde el 1-oct-2026):

| Cargo | Valor |
|---|---|
| Transmisión, operación del CENACE, servicios conexos | 0.1801 + 0.0076 + 0.0069 pesos/kWh |
| Generación, energía: base / intermedio / punta | 0.8282 / 1.6162 / 1.8674 pesos/kWh |
| Distribución / capacidad | 97.88 / 377.17 pesos/kW-mes |
| Suministro | 427.19 pesos/mes |

Para pasar a un solo precio en USD/kWh faltan dos cosas:

1. Las horas de cada periodo (base, intermedio, punta) por región y temporada. No vienen en estos documentos; están en
   las disposiciones de aplicación de las tarifas finales.
2. El tipo de cambio FIX de Banxico del periodo.

Hay además 16 divisiones con cargos distintos; para un valor de país habría que elegir una o dar el rango.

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

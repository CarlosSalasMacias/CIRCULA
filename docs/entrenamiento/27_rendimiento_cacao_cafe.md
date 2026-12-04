# Lote 16: rendimiento HTC de la cáscara de cacao y de residuos de café (sin cambios en el catálogo)

Contraste del submodelo de rendimiento (`y0` = 0.85, `y_inf` = 0.30, `k_y` = 0.45, `a_ret` = 0.5; indicativos) con
los dos únicos estudios HTC de los residuos del caso de estudio. Extracción con el buscador; las cifras usadas se
contrastaron con el texto de los artículos.

| Artículo | Residuo y condiciones | Qué aporta |
|---|---|---|
| Peneyra R. G., Dela Cruz E. A., Tuates A. M. Jr., Capariño O. A., Norcio R. Z. B. (2025), *J. Japan Inst. Energy* 104:107-117, doi:10.3775/jie.104.107 | Cáscara de mazorca de cacao, reactor de 20 L, 1:12, 180/200/220 °C, 6/9/12 h | Tabla 4: rendimiento en masa seco (MY), HHV y EY por condición, con réplicas |
| Mendoza Martinez C. L., Sermyagina E., Saari J., et al. (2021), *Biomass Bioenergy* 147:106004, doi:10.1016/j.biombioe.2021.106004 | Pergamino y madera de café (además de eucalipto y bambú), 3 h, 1:8, 180-240 °C | Tabla 2: MY, HHV y cenizas (b.s.) por condición |

## 1. Comparación del rendimiento seco

CIRCULA: Y_db = Y_daf (1 − A) + a_ret · A, con la severidad logR0 de `docs/MODELO.md` §3 y las cenizas del catálogo
(cacao 9.50 %; café 3.55 %). Diferencia = CIRCULA − medido, en puntos.

| Residuo | T (°C) | t | logR0 | MY medido (%) | CIRCULA (%) | Diferencia |
|---|---|---|---|---|---|---|
| Cacao (Peneyra) | 180 | 6 h | 4.91 | 82.1 | 53.0 | −29.1 |
| | 180 | 12 h | 5.21 | 81.2 | 50.3 | −30.9 |
| | 200 | 6 h | 5.50 | 77.1 | 48.1 | −29.0 |
| | 200 | 9 h | 5.68 | 71.2 | 46.8 | −24.3 |
| | 200 | 12 h | 5.80 | 65.2 | 46.0 | −19.2 |
| | 220 | 6 h | 6.09 | 61.1 | 44.3 | −16.8 |
| | 220 | 12 h | 6.39 | 58.4 | 42.7 | −15.7 |
| Pergamino de café (Mendoza) | 180 | 3 h | 4.61 | 55.4 | 56.4 | +1.0 |
| | 200 | 3 h | 5.20 | 54.1 | 50.4 | −3.7 |
| | 220 | 3 h | 5.79 | 46.0 | 45.8 | −0.2 |
| | 240 | 3 h | 6.38 | 34.4 | 42.3 | +7.9 |
| Madera de café (Mendoza) | 180-240 | 3 h | 4.61-6.38 | 68.0-46.5 | 56.4-42.3 | −11.6 a −4.2 |

MY medio de las dos réplicas de Peneyra (las corridas 2 y 9 son idénticas en MY, HHV y EY).

## 2. Lectura

- **El rendimiento depende mucho del residuo.** Con la misma curva, CIRCULA acierta el pergamino de café (error medio
  absoluto 3.2 puntos), queda 4-12 puntos bajo en la madera de café y 16-31 puntos bajo en la cáscara de cacao. Es el
  mismo sesgo hacia abajo que dieron Vallejo et al. (2020) y Missaoui et al. (2017) (`20_regresiones_htc.md`), pero
  mucho mayor para el cacao.
- **Peneyra no sirve todavía para calibrar el cacao**, por tres motivos:
  1. **Fuera del dominio de tiempo.** Sus ensayos duran 6-12 h; CIRCULA optimiza entre 30 y 60 min. Llevarlos al
     dominio exige suponer que la severidad logR0 hace equivalentes el tiempo y la temperatura, algo que Funke y
     Ziegler (2010, p. 167) ponen en duda.
  2. **La caracterización del crudo no es propia.** El análisis próximo y el HHV de la cáscara cruda (VM 49.9 %, FC
     20.5 %, cenizas 13.5 %, HHV 17 MJ/kg; p. 111-112) son idénticos a los de Syamsiro et al. (2012, Tabla 1; cacao de
     Indonesia, secado al sol), que están en base «tal como se recibe» con 16.1 % de humedad: por eso VM + FC +
     cenizas suman 83.9 %. Peneyra no los cita en ese pasaje. Si el HHV de 17 MJ/kg tiene un 16 % de humedad, la
     densificación (EDR 1.10-1.45) y el rendimiento energético (EY 84-100 %) de su Tabla 4, que dividen el HHV seco del
     hidrochar entre 17, están inflados. Las cenizas del crudo en base seca serían 16.1 %, no 13.5 %, y la conversión
     de MY a base libre de cenizas queda incierta.
  3. **Incoherencias internas.** El texto da EY de 62-70 % (p. 112) que no están en la Tabla 4 (84-100 %), atribuye a
     200 °C y 6 h el MY de 220 °C y 6 h, y el diseño 3 × 3 declarado tiene solo 7 combinaciones distintas.
- **El MY sí es una medida gravimétrica** (masa seca de hidrochar / masa seca de cáscara, ec. 1) y apunta en la misma
  dirección que Vallejo y Missaoui: el rendimiento de CIRCULA para el cacao es probablemente bajo. El efecto en el caso
  de estudio es conservador en la masa y la energía del hidrochar y desfavorable en el efluente (más DQO). Con
  `y_inf` = 0.55 (prueba en memoria, no adoptada), el LCC del compromiso del cacao baja un 5 % (352 → 335 USD/t seca)
  y el ECOTOX un 27 % (1 757 → 1 280 CTUe/t seca).
- **Retención de cenizas.** Peneyra: 13.5 → 21.16 % a 220 °C y 12 h con MY 58.4 %, lo que da a_ret ≈ 0.9 si ambas
  cenizas están en la misma base. Mendoza, pergamino: 6.8 → 1.4-1.7 % con MY 34-55 %, a_ret ≈ 0.1. El 0.5 de CIRCULA
  queda entre ambos; el efecto en el caso de estudio es despreciable (prueba con 0.9: LCC 352 → 351).

## 3. Decisión

`y0`, `y_inf`, `k_y` y `a_ret` no cambian y siguen indicativos. Una curva propia del cacao necesita rendimientos
medidos en el dominio de CIRCULA (180-250 °C, 30-60 min) con la cáscara caracterizada en base seca. Un parámetro de
rendimiento por residuo cambiaría la estructura del modelo (hoy la curva es común) y obligaría a recalibrar `d₁` con
la densificación del mismo residuo; queda como decisión de modelo pendiente.

Syamsiro M., Saptoadi H., Tambunan B. H., Pambudi N. A. (2012). *Energy Sustain. Dev.* 16:74-77,
doi:10.1016/j.esd.2011.10.005 (ya citado en `20_regresiones_htc.md`).

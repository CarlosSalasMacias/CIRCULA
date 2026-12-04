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

## 4. Actualización: y∞ propio de la cáscara de mazorca de cacao

Dos estudios más miden el rendimiento de la cáscara de mazorca de cacao con agua sola o casi sola (texto completo
leído):

| Estudio | Residuo y ensayo | Condición | Rendimiento (masa seca de hidrochar / masa seca de cáscara) |
|---|---|---|---|
| Landázuri et al. (2023), *J. Clean. Prod.* 426:139044, p. 4-5 y Tabla 1a | CCN-51 de Ecuador; 6 g en 90 mL con 0.18 g de ácido cítrico; autoclave en horno | 150 °C, media de 2, 4 y 6 h | 92.74 % |
| | | 210 °C, media de 2, 4 y 6 h | 65.77 % («no cambia considerablemente» con el tiempo) |
| Susanti et al. (2022), *Mater. Today Proc.* 63:S55-S60, Tabla 1 | Yogyakarta (Indonesia); 4 g en 80 mL de agua; lavado con etanol | 200 °C, 24 h | 63.16 % |
| | | 225 °C, 24 h | 57.44 % |

Cenizas del crudo: 16.5 % tal cual con 6.1 % de humedad (Landázuri, Tabla 1a; 17.6 % b.s.) y 11.7 % (Susanti,
citando a su grupo). Susanti et al. (2024), *Period. Polytech. Chem. Eng.* 68(1):23-34, repite el blanco sin ZnCl₂
(63.16 y 57.4 %). La revisión de Salcedo-Puerto et al. (2025), *Renew. Sustain. Energy Rev.* 208:115048, Tabla 3, no
recoge otros ensayos HTC de esta cáscara.

**Contraste.** En base seca, con a_ret = 0.5, la curva general da 0.48, 0.44 y 0.41 donde se midió 0.66, 0.63 y
0.57: 16-19 puntos bajo, como con Peneyra. A 210 °C el rendimiento ya es estable a las 2 h, así que el valor al que
tiende la curva (y∞) es el término que falla.

**Ajuste.** Con y₀ = 0.85, k_y = 0.45 y a_ret = 0.5 generales, y el rendimiento seco modelado como
(1 − A)·Y_daf + a_ret·A con la ceniza de cada estudio, el y∞ de mínimos cuadrados con los tres puntos de 200-225 °C es
**0.57** (residuos −0.03, −0.01 y +0.03). Con a_ret = 0 o 1 sale 0.67 o 0.47. El punto de 150 °C queda fuera del
dominio y no se usa. Advertencias: Landázuri añade ácido cítrico (2 g/L) y Susanti trabaja a 24 h con lavado con
etanol; ninguno mide entre 30 y 60 min. Como el ensayo de 210 °C es estable desde las 2 h, el ajuste fija el valor al
que tiende la curva, no la caída a severidad baja, que sigue siendo la general.

**Revisión independiente (2026-12-04).** Tres precisiones que ahora recoge Métodos 2.3:
- Base del 65.77 % de Landázuri: la cáscara y el hidrochar se secaron a 40 °C y la cáscara conserva 6.1 % de humedad
  (Tabla 1a). Aquí las cenizas se pasaron a base seca (17.6 %), pero el rendimiento se tomó como seco; si está en la
  base de 6.1 % de humedad, y∞ sale ≈ 0.59. El efecto es pequeño y se declara.
- Las cenizas de Susanti (11.7 %) son de otra publicación, no medidas por ellos, y la cáscara se lavó antes del ensayo.
- El Monte Carlo muestreaba y∞ con ±10 % (0.513-0.627), menos que la incertidumbre del propio ajuste según la retención
  de cenizas (0.47-0.67). El residuo trae ahora su propia amplitud, ±17.5 % (0.470-0.670), mientras el valor sea el
  del catálogo y el usuario no fije otra.

**Decisión.** El residuo puede traer su propio y∞ (propiedad `y_inf` del catálogo, editable en la interfaz como
cualquier propiedad del residuo; vacío = el general). La cáscara de mazorca de cacao trae 0.57; los demás residuos
siguen con 0.30. `d₁` no se recalibra: la densificación sigue la relación general ED = 1 + d₁(1 − Y)^d₂, así que un
rendimiento mayor implica menos densificación, como en los ensayos.

**Efecto en el caso de estudio** (cáscara de cacao en Ecuador, compromiso a 180 °C): Y_daf 0.678 → 0.763, EY
0.760 → 0.826, LCC 407.4 → 393.8 USD/t seca, GWP 74.8 → 66.8 kg CO2-eq/t seca y ECOTOX 1 895 → 1 237 CTUe/t seca; la
ruta directa no cambia (519.5 USD/t) y la humedad de cruce del LCC pasa de 79.9 a 79.4 %.

Landázuri A. C., Prócel L. M., Caisaluisa O., Beltrán K., Holguín E., Yépez S., Orejuela-Escobar L. M., Guerrero V. H.,
Herrera N., Taco R. (2023). *J. Clean. Prod.* 426:139044, doi:10.1016/j.jclepro.2023.139044.
Susanti R. F., Wiratmadja R. G. R., Kristianto H., Arie A. A., Nugroho A. (2022). *Mater. Today Proc.* 63:S55-S60,
doi:10.1016/j.matpr.2022.01.042.
Susanti R. F., Wiratmadja R. G. R. D., Wanta K. C., Arie A. A., Kristianto H. (2024). *Period. Polytech. Chem. Eng.*
68(1):23-34, doi:10.3311/PPch.22328.
Salcedo-Puerto O., Mendoza-Martinez C., Vakkilainen E. (2025). *Renew. Sustain. Energy Rev.* 208:115048,
doi:10.1016/j.rser.2024.115048.

## 5. Actualización: el punto de 150 °C y la severidad del compromiso

El punto de 150 °C de Landázuri et al. (2023) se excluyó por la temperatura, pero el modelo solo depende de log R₀ y
ese ensayo (2-6 h, log R₀ 3.55-4.03) comprende la severidad del compromiso (180 °C, 30 min, log R₀ 3.83). Rendimiento
seco medido 92.74 %; el modelo da 71.9 % (a_ret = 0.5, cenizas 17.6 % b.s.). Ajustando y₀ e y∞ con los cuatro puntos
y k_y general, y₀ llega al límite (0.999) con y∞ = 0.547, y el residuo a 150 °C sigue en −13 puntos (−7 con
a_ret = 1). La forma de la curva (caída desde log R₀ = 3) no reproduce el dato. Además el dato puede estar
sobrestimado: el hidrochar se secó a 40 °C y el ácido cítrico (0.18 g) es el 3 % de la masa de cáscara (6 g).

**Decisión.** El caso base no cambia. El residuo trae un escenario de rendimiento alto (`yield_scenario`:
y₀ = 0.999, y∞ = 0.547) que el informe evalúa en el compromiso sin reoptimizar. Cacao en Ecuador: ECOTOX
1 237 → 695 CTUe/t seca (ruta directa 597), LCC 393.8 → 375.8 USD/t seca.

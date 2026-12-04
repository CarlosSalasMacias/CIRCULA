# Lote 15: gasificación de hidrochar frente a la biomasa cruda (seis textos; sin cambios en el catálogo)

Textos recibidos el 2026-12-02 en PDF, convertidos con `pdftotext -layout`. Los DOI se comprobaron contra Crossref.
Las cifras las extrajo el buscador, con número de línea del texto convertido. Las frases clave de Zeng et al. (2023)
y la Tabla S2 de Fan et al. (2017) se leyeron directamente.

Se buscaba una comparación **con aire**, en el mismo gasificador, entre un hidrochar y la biomasa cruda de la que
procede, con CGE. Es el único dato que fijaría `c_ED_CGE` (lote 14). **Ninguno de los seis textos la da.**

| Artículo | Agente y reactor | ¿Mismo crudo, mismo reactor? | Qué aporta |
|---|---|---|---|
| Vallejo F. et al. (2023), *PLOS ONE* 18:e0291838, doi:10.1371/journal.pone.0291838 | Aire **con GLP** como combustible, en lecho poroso de alúmina | Sí, en un solo punto | Mezcla de residuo de comida y lodo digerido; HTC a 220 °C, 1 h, ED 1.15. H2 5.13 % (crudo) frente a 6.05 % (hidrochar). No da CGE, rendimiento de gas ni PCI del gas. No sirve |
| Nguyen H. N. (2024), *Adv. Bamboo Sci.* 6:100060, doi:10.1016/j.bamboo.2024.100060 | 40 % H2O / 60 % N2 en horno eléctrico, 900 °C; con aire (ER 0.33) **solo el crudo** | Sí, con vapor | Bambú, HTC con CO2 a 240 °C y 60 min; PCS 15.2 → 17.3 MJ/kg. Composición en % en masa; no da CGE ni rendimiento de gas. La conversión del char es más rápida (700 → 410 s) |
| Nguyen H. N. et al. (2025), *Vietnam J. Catal. Adsorpt.* 14(1):1-5, doi:10.62239/jca.2025.001 | 100 % vapor en horno eléctrico, 900 °C | Sí | Bagazo, HTC a 200 °C, 2 h; PCS 15.9 → 17.2-17.9. H2 y CO entre 3 y 5 puntos más altos. No da CGE |
| Salaudeen S. A., Acharya B., Dutta A. (2021), *Renew. Energy* 171:582-591, doi:10.1016/j.renene.2021.02.115 | **Simulación** de equilibrio (Aspen Plus, RGibbs), con vapor | Sí, simulado | Cuatro residuos de fruta, hidrochar de 190 a 260 °C. Más CO y menos H2/CO; PCS del gas 10.1-15.3 MJ/Nm³. No da CGE. Sin pérdidas ni alquitrán |
| Zeng M. et al. (2023), *Energy Convers. Manag.* 283:116864, doi:10.1016/j.enconman.2023.116864 | Vapor en lecho fijo de banco, 900 °C | **No**: compara hidrochar de residuo de comida con álamo crudo | La CGE y la CCE del álamo crudo con vapor son «less than 60 %» (sección 3.5.1). En co-gasificación, la CGE llega a 67.3 %. No sirve para c_ED |
| Fan S. et al. (2017), *Energy Fuels* 31(12):13647-13654, doi:10.1021/acs.energyfuels.7b01785; artículo y material suplementario | Vapor y CO2, lecho fijo de 0.5 g en horno eléctrico, 30 min de agente, 700-900 °C (el SI llega a 1000 °C) | Sí | Alerce y tallo de maíz con torrefacción húmeda a 200 °C, 30 min y 20 bar. CGE en la Tabla 3 (véase abajo). Tabla S2, alerce con vapor a 1000 °C, en mol por mol de C: CO 0.42 → 0.49, H2 0.71 → 0.75, CH4 0.04 → 0.05 |

## Lectura

- Con vapor y calor externo, el pretratamiento hidrotermal da algo más de gas por unidad de carbono. En el material
  suplementario de Fan et al. (2017), Tabla S2, el PCI del gas por mol de C es de 323 kJ con el alerce crudo y de
  360 kJ con el torrefactado (+12 %; PCI de 283, 242 y 802 kJ/mol para CO, H2 y CH4).

## Fan et al. (2017): CGE del artículo principal

Texto principal recibido el 2026-12-02. Las cifras las extrajo el buscador; la Tabla 3 (p. 4) se leyó de la imagen
y el texto confirma los cuatro valores a 900 °C. El análisis elemental está en la Tabla 1 (p. 2), en base seca sin
cenizas.

| Muestra | C | H | N | S | O | Cenizas, % b.s. | PCS Channiwala-Parikh, MJ/kg daf |
|---|---|---|---|---|---|---|---|
| Alerce crudo (RLW) | 47.80 | 7.38 | 0.20 | 0.12 | 44.50 | 0.18 | 20.79 |
| Alerce torrefactado (WTLW) | 50.9 | 6.65 | 0.21 | 0.15 | 42.09 | 0.10 | 21.26 |
| Tallo de maíz crudo (RCS) | 44.92 | 6.54 | 1.28 | 0.34 | 46.92 | 1.85 | 18.55 |
| Tallo de maíz torrefactado (WTCS) | 50.89 | 5.05 | 1.28 | 0.36 | 42.42 | 0.92 | 19.35 |

El artículo da 19.20 y 17.97 MJ/kg para los crudos, calculados con otra correlación (su ref. 23), y no da el PCS de
los torrefactados ni los rendimientos de la torrefacción. La densificación energética se estima, por tanto, con
Channiwala y Parikh: ED ≈ 1.023 para el alerce y 1.043 para el maíz.

| Vapor, CGE % (Tabla 3) | RLW | WTLW | ΔCGE / (ED − 1) | RCS | WTCS | ΔCGE / (ED − 1) |
|---|---|---|---|---|---|---|
| 700 °C | 12.91 | 21.36 | 3.7 | 23.25 | 37.90 | 3.4 |
| 800 °C | 35.08 | 55.83 | 9.1 | 45.69 | 59.05 | 3.1 |
| 900 °C | 67.46 | 72.81 | 2.3 | 60.65 | 68.72 | 1.9 |

- La torrefacción húmeda sube la CGE con vapor en los dos residuos y a todas las temperaturas: a 900 °C, 5.4 puntos
  en el alerce y 8.1 en el maíz. Los autores lo atribuyen a la mayor reactividad: constantes de velocidad 1.1 y 1.2
  veces mayores a 900 °C y energías de activación menores, 146.6 frente a 156.4 kJ/mol en el alerce y 140.3 frente a
  150.3 en el maíz (Tabla 6, p. 6).
- La pendiente aparente con la ED, de 1.9 a 9.1, es de 4 a 18 veces el límite superior de `c_ED_CGE` (0.5). Con una
  ED de apenas 1.02-1.04, la mejora no viene de la densificación energética sino de la reactividad del char en un
  ensayo limitado por la cinética: 0.5 g, 30 min de agente y calor externo. La diferencia se reduce al subir la
  temperatura, de 8.5 a 5.4 puntos en el alerce entre 700 y 900 °C, cuando la conversión se acerca a la completa.
- Por eso este dato no sirve para fijar `c_ED_CGE`. La forma CGE = CGE₀ + c_ED·(ED − 1) no representa un efecto de
  reactividad. En un gasificador autotérmico con aire, a 800-900 °C y con tiempo de residencia suficiente para quemar
  el char, cabe esperar un efecto menor que en este ensayo; ningún texto de los lotes 14 y 15 lo mide.
- Sí indica que el efecto del pretratamiento hidrotermal sobre la CGE es **positivo**, y que en régimen limitado por
  la cinética puede superar lo que permite el intervalo actual de Monte Carlo (de 0 a 0.5). Queda como limitación
  declarada en la nota del parámetro.

## Conclusión del lote

- Los dos trabajos de Nguyen y el de Vallejo hablan de mejor «eficiencia», pero se refieren a la velocidad de
  conversión o al H2, no a la CGE.
- `c_ED_CGE` = 0.25 ± 100 % sigue igual. El hueco no se cierra: falta una CGE con aire de un hidrochar y su biomasa
  cruda en el mismo gasificador autotérmico.

## Actualización: dos medidas con aire cierran el hueco (`c_ED_CGE`: 0.25 ± 100 % → 0)

- **Gunarathne et al. (2014)**, Energy Fuels 28:1992-2002. Hidrochar de residuo de cervecería (HTC a 210-215 °C,
  unas 4 h, rendimiento ~67 %) en un gasificador updraft piloto con aire precalentado a 900 °C (37-50 kg/h). CGE de
  70-80 %, máximo 80 % con el ER más bajo (resumen y p. 1999; Tabla 6). Los pellets sin pretratar de un estudio
  previo del mismo grupo dieron 76 % y unos 6 MJ/Nm³ (p. 1999; la frase no lleva número de referencia). El
  intervalo del hidrochar contiene el valor del crudo.
- **Umeda et al. (2019)**, Biomass Bioenergy 126:142-149. Cedro carbonizado en seco (300-400 °C, 60 min), lecho fijo
  de laboratorio con aire. A 800 °C y ER = 0.2 (Tabla 2): CGE 48.4 % crudo, 43.6, 31.4 y 29.9 % a 300, 350 y 400 °C
  (el texto dice 44.5 % para CAR-300; la tabla, 43.6). A 1 000 °C (Tabla 3): 81.4 % frente a 81.2 %. A 600 °C:
  24.2 frente a 26.6 %. Es torrefacción seca, no HTC, pero mide lo mismo: un sólido de mayor densidad energética
  frente a su biomasa cruda, con aire.

Con aire, ningún sólido carbonizado da una CGE claramente mayor que su biomasa cruda: la diferencia es nula o negativa,
salvo a 600 °C, donde ambas son muy bajas. Las pendientes positivas (Zeng et al., 2021) se midieron con vapor y calor
externo. Por eso `c_ED_CGE` pasa a 0 (estado «literatura»), sin rango de Monte Carlo; el término se conserva como
opción. Efecto en el caso de la cáscara de cacao en Ecuador: ver CHANGELOG.

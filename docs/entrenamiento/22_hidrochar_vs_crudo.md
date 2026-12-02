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
| Fan S. et al. (2017), *Energy Fuels* 31(12):13647-13654, doi:10.1021/acs.energyfuels.7b01785; **solo el material suplementario** | Vapor y CO2, 700-1000 °C | Sí | Alerce y rastrojo de maíz con torrefacción húmeda (180-200 °C). Tabla S2, alerce con vapor a 1000 °C, en mol por mol de C: CO 0.42 → 0.49, H2 0.71 → 0.75, CH4 0.04 → 0.05 |

## Lectura

- Con vapor y calor externo, el pretratamiento hidrotermal da algo más de gas por unidad de carbono. En Fan et al.
  (2017), el PCI del gas por mol de C es de 323 kJ con el alerce crudo y de 360 kJ con el torrefactado
  (+12 %; PCI de 283, 242 y 802 kJ/mol para CO, H2 y CH4). Sin el análisis elemental, que está en el artículo y no
  en el material suplementario, no se puede pasar a CGE. Si el PCS por kg de carbono del torrefactado sube un
  porcentaje parecido, el efecto sobre la CGE es pequeño. Esto es coherente con el límite superior de `c_ED_CGE`
  (0.5), sacado de Zeng et al. (2021) con vapor.
- Los dos trabajos de Nguyen y el de Vallejo hablan de mejor «eficiencia», pero se refieren a la velocidad de
  conversión o al H2, no a la CGE.
- `c_ED_CGE` = 0.25 ± 100 % sigue igual. El hueco no se cierra: falta una CGE con aire de un hidrochar y su biomasa
  cruda en el mismo gasificador. Si se consigue el texto principal de Fan et al. (2017), se puede calcular la CGE
  con vapor del alerce crudo y del torrefactado como verificación adicional del límite superior.

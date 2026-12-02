# Lote de catálogo 11: densidad aparente de la cáscara de cacao y del raquis de banano (Estrada-Botello et al., 2024)

Estrada-Botello M. A., Gayosso-Rodríguez S., Pérez-Cabrera C. A., Villanueva-Couoh E. (2024). Caracterización física y
química de residuos orgánicos locales con uso potencial como componentes de sustratos hortícolas. *Bioagro*
36(2):211-222. doi:10.51372/bioagro362.9. PDF recibido el 2026-12-02; Cuadro 3 contrastado con el PDF.

Nueve residuos de Tabasco (México), recogidos sin compostar y secados al aire; los fibrosos (cascarilla del fruto del
cacao, fibra del raquis de plátano, entre otros) se molieron con molino de martillos sin tamizar. Densidad aparente =
peso seco (24 h a 75 °C) / volumen total del recipiente (p. 214). Cuadro 3 (p. 216), letras de Tukey (P ≤ 0.05):

| Residuo | Da (g/cm³) | kg/m³ | Antes (indicativo) | Ahora |
|---|---|---|---|---|
| Cascarilla del fruto del cacao (CC) | 0.27 b | 270 | 200 | **270, verificado** |
| Fibra del raquis de plátano (FRP) | 0.13 e | 130 | 120 | **130, verificado** |

- **Estado del material:** molido y seco, no fresco. Es el mismo estado que el de la medida de Jekayinfa y Enweremadu
  (2026) para la cáscara de cacao molida (260 kg/m³, ASTM E873; `13_cascarillas.md` §4), que no se adoptó sola por ese
  motivo; con dos medidas independientes que coinciden (260 y 270), se adopta indicando el estado.
- **Efecto en los resultados: ninguno.** La densidad aparente solo se informa en la tabla de propiedades del residuo; no
  entra en los balances, el ACV ni el LCC (`tests/test_model.py::test_densidad_aparente_no_interviene_en_los_calculos`).
  La densidad del residuo fresco (83-90 % de humedad) sería mayor; si en una versión futura se modela el almacenamiento
  o el transporte por volumen, habrá que medirla.
- Misma región (Tabasco) que la humedad y la composición del raquis (Díaz Molina et al., 2024).

Con esto ninguno de los residuos tropicales ni de los estiércoles tiene propiedades pendientes. Siguen pendientes la humedad y la densidad de la paja de trigo y la humedad del bagazo (revisión final, lote 15).

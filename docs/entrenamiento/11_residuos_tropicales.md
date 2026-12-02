# Lote de catálogo 4: residuos tropicales (Díaz Molina et al., 2024), CGE con hidrochar (Zeng et al., 2021) y artículos sin uso

Seis PDF recibidos el 2026-12-02. Extracción con el buscador; las cifras que entran en el catálogo se contrastaron
visualmente con el PDF (Díaz Molina: Tabla 6, p. 994, y Fig. 2, p. 996; Zeng: Tablas 1-2, pp. 3 y 6).

## 1. Raquis de banano (entra en el catálogo: próximo y elemental)

Díaz Molina N. A. et al. (2024). Evaluation of the bioenergy potential of agricultural and agroindustrial waste
generated in southeastern Mexico. *AIMS Energy* 12(5):984-1009. doi:10.3934/energy.2024046.

Raquis «PPl» de la empresa «La platanera», Cunduacán, Tabasco (Tabla 3, p. 991). Métodos (§2.2-2.3, p. 991): análisis
elemental por cuadruplicado (Perkin Elmer PE2400 CHNS; O por diferencia, Ec. 1); HHV por bomba calorimétrica por
cuadruplicado (Parr 6400, ASTM D5468-02).

| Propiedad (% b.s.) | Antes (indicativo) | Ahora | Estado |
|---|---|---|---|
| Cenizas | 14.0 | 25.92 | verificado |
| Materia volátil | 72.0 | 69.83 | verificado |
| Carbono fijo | 14.0 | 4.25 (por diferencia; Tabla 6: 4.247 ± 4.52) | verificado |
| C / H / N / S | 40.5 / 5.5 / 1.3 / 0.2 | 39.09 / 4.75 / 1.58 / 0.06 | verificado |
| O (por diferencia, incluye cenizas) | 38.5 | 28.60 (Tabla 6: 28.593) | verificado |
| HHV | Channiwala-Parikh (14.6) | Channiwala-Parikh con la nueva composición (15.7) | derivado |
| Humedad (% b.h.) | 75.0 | 90.41 ± 0.42 (residuo fresco) | verificado |
| Densidad aparente | 120 | 130 (Estrada-Botello et al., 2024; lote 11) | verificado |

- Base seca: cenizas + VM + CF = 99.999 % y C + H + O + N + S + cenizas = 99.993 % en la Tabla 6.
- Cenizas coherentes con la compilación del mismo artículo (Tabla 2: 24.7-28.5 % en cuatro de cinco fuentes).
- **HHV medido no adoptado.** La bomba da 13.68 ± 3.22 MJ/kg (Fig. 2; coincide con la medida de la ref. [82] del
  artículo, 13.48). Con ese HHV y la composición de la Tabla 6, el HHV del líquido que exige el balance de energía y el
  que da su composición difieren más que la tolerancia (`tol_HHV_liq` = 15 %) en todo el dominio: el modelo no tendría
  diseños factibles. Se usa Channiwala-Parikh (15.7, +15 % sobre la bomba; los autores obtienen 15.72 en la Fig. 2). Es
  un sesgo conocido hacia más energía en la materia prima y debe tratarse como sensibilidad.
- **Humedad fresca y residuos muy húmedos.** El raquis fresco tiene 9.4 kg de agua por kg seco, más que la razón
  agua/biomasa de buena parte del dominio (5-10) una vez descontada la recirculación: con el modelo anterior el 99.5 % de
  3000 diseños aleatorios violaba `water_makeup` (agua de reposición negativa). Decisión: el residuo se carboniza tal
  cual, sin desaguado previo ni agua añadida, como hace Benavente et al. (2015) con alcachofa (86 %) y naranja (79 %).
  En `model.evaluate` la razón y la recirculación efectivas son Rw_ef = máx(Rw, M/(1 − M)) y
  r_ef = mín(r, 1 − M/((1 − M)·Rw_ef)); salidas `water_ratio_eff`, `water_recycle_eff` y `wet_feed_adjusted`. Los puntos
  antes factibles no cambian (en los residuos con M ≤ 75 % solo cambian los que antes eran infactibles; los casos de
  validación no cambian). Se prefirió a una etapa de prensado previo porque esta exigiría parámetros nuevos sin fuente
  (consumo, humedad de salida, DQO del escurrido). Efecto en la verificación: la banda de Owsianiak para restos de comida
  (84 %) pasa a cerrar los balances.

## 2. Cáscara de mazorca de cacao (no se cambia)

La Tabla 6 da para «CCa» (Comalcalco): humedad 83.20, cenizas 19.73, VM 70.51, CF 9.76, C 48.33, H 5.78, N 1.80,
S 0.23, O 24.13 % y HHV en bomba 16.02 ± 1.54 MJ/kg. No se adopta:

- C en base seca y sin cenizas = 60.2 %, atípico para un residuo lignocelulósico (≈ 48-52 %) y fuera de la
  compilación del propio artículo (Tabla 2: C 41.5-48.8 % con 4-16 % de cenizas).
- Channiwala-Parikh con esa composición da 20.76 MJ/kg, +30 % sobre la bomba; la coherencia energética del líquido falla
  en todo el dominio (exceso de 119 % sobre la tolerancia).
- Mezclar sus cenizas con el elemental indicativo daría una composición sin fuente única.

Sustituida en el lote 7 por Villasana et al. (2023); de Díaz Molina se toma solo la humedad del residuo fresco
(83.20 %), propiedad independiente de la composición (`14_cacao_y_arroz.md`).

## 3. Pendiente de la CGE con la densificación (Zeng et al., 2021)

Zeng M., Ge Z., Ma Y., Zha Z., Zhang H. (2021). On-line analysis of the correlation between gasification
characteristics and microstructure of woody biowaste after hydrothermal carbonization. *Bioresour. Technol.*
342:126009. doi:10.1016/j.biortech.2021.126009.

Serrín de álamo (3 g en 30 mL, 180-240 °C, 2 h); gasificación con vapor (N2:vapor 1:1) a 900 °C en lecho fijo,
1 g de muestra, 60 min. CGE = HHVg·Yg/HHVs (Ec. 8); los valores de la Tabla 2 se reproducen con esa ecuación.

| Muestra | HHVs (MJ/kg, Tabla 1) | ED | CGE (%, Tabla 2) |
|---|---|---|---|
| Crudo | 19.41 | 1.000 | 76.65 |
| HTC180 | 20.06 | 1.033 | 82.95 |
| HTC200 | 21.53 | 1.109 | 84.73 |
| HTC220 | 23.21 | 1.196 | 93.57 |
| HTC240 | 26.85 | 1.383 | 87.13 |

- Pendiente ΔCGE/(ED − 1) ajustada: 0.77 con crudo-220 °C; 0.25 incluyendo 240 °C (la CGE cae a 240 °C).
  `c_ED_CGE` = 0.5 está dentro: pasa de «indicativo» a **«literatura»** y su incertidumbre de ±10 % a **±50 %**, que
  cubre ese intervalo.
- No respalda `CGE_0` (0.60) ni `CGE_max` (0.82): la gasificación con vapor y calor externo da CGE mayores que la
  autotérmica con aire de CIRCULA (sin dilución por N2 ni combustión parcial). Siguen indicativos.
- El HTC dura 2 h (fuera de 30-60 min) y el N de la Tabla 1 (4.91 % en el álamo crudo) es atípico para madera; no
  afecta a la pendiente, que solo usa HHV y CGE.

## 4. Artículos revisados sin uso en el catálogo

| Artículo | Contenido | Motivo |
|---|---|---|
| Adjin-Tetteh et al. (2018), *Ind Crops Prod* 119:304-312, Tabla 1 (p. 307) | Cáscara de cacao de Ghana | H = 0.75 % (atípico frente a 5.8 % en las otras filas de la misma tabla) y HHV calculado con Channiwala-Parikh, no medido |
| Benavente et al. (2015), *J Anal Appl Pyrolysis* 113:89-98 | HTC de alperujo, alcachofa y naranja a 200-250 °C, 2-24 h; composición e HHV (bomba, EN 14918) | Residuos fuera del catálogo y tiempos (≥ 2 h) fuera del dominio (30-60 min); la Tabla 2 titula «HHV» y las Fig. 4-5 «LHV» |
| Kambo y Dutta (2014), *Appl Energy* 135:182-191 | HTC de miscanthus a 190-260 °C | Solo informa 5 min (15 y 30 min «data not shown») y no da HHV del hidrochar, solo de pellets |

Residuos que siguen pendientes: cáscara de cacao, cascarilla de café, cascarilla de arroz, estiércol bovino y gallinaza.

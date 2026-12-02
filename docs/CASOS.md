# Casos de validación

Un caso de validación carga en CIRCULA los supuestos de un estudio publicado y compara los resultados con los que
el estudio reporta. Los casos viven en `circula/cases.py` (solo datos; plantilla en el [README](../README.md)).
Cada comparación es por **hora de operación** y usa el factor de tolerancia del caso: la razón CIRCULA/publicado debe
estar entre 1/factor y factor.

La comparación **no se ajusta**: no se calibra ningún coeficiente de CIRCULA para acercarse al artículo. Una
coincidencia en una métrica no implica coincidencia en sus contribuyentes.

## `leiva2025`: Leiva-González et al. (2025)

> Leiva-González, J., Araya, C., Palacios, J., Vargas, S., Cubillos, F., Diaz-Robles, L., & Vallejo, F. (2025). Multi-objective optimization using life cycle assessment for biomass utilization in hydrothermal carbonization and gasification. *Clean Energy Science and Technology, 3*(4), Article 493. https://doi.org/10.18686/cest493

- **DOI:** https://doi.org/10.18686/cest493
- **Descripción:** Mezcla de biomasa (88.62 % biomasa, 6.06 % agua y 5.32 % cenizas en la corriente de entrada, Tabla 1) valorizada por carbonización hidrotermal (HTC) seguida de gasificación, a escala de planta de 300 kg/h con 300 km de transporte. El artículo es un modelo lineal (LP) en Aspen HYSYS con optimización costo–GWP y ACV TRACI; todos sus resultados son por hora de operación. Región: Chile (red eléctrica con 70 % de origen fósil, p. 14; costos en USD).
- **Cifras publicadas contrastadas con el PDF:** sí (`verified: true`).
- **Tolerancia:** factor 2.
- **Uso:** en la aplicación, paso 1, «Caso de validación (estudio publicado)»; en la CLI, `python run_cli.py --caso leiva2025`.

### Qué se carga y de dónde sale

Parámetros que reporta el artículo:

| Parámetro | Clave | Página o tabla | Nota |
|---|---|---|---|
| Residuo | `feedstock.id` | Tabla 1, p. 4 | Mezcla de la corriente de entrada (88.62 % biomasa, 6.06 % H2O, 5.32 % cenizas). |
| Cenizas (b.s.) | `feedstock.overrides.ash_pct` | Tabla 1, p. 4 | 5.32 % de la corriente de entrada = 5.66 % en base seca (conversión de CIRCULA). |
| Humedad (b.h.) | `feedstock.overrides.moisture_pct` | Tabla 1, p. 4 | 6.06 % de H2O de la corriente de entrada; tratarlo como humedad del residuo es una interpretación de CIRCULA. |
| Alimentación de residuo | `process.feed_kg_h` | p. 4 |  |
| Temperatura HTC (rango) | `process.bounds.T_htc_C` | p. 4 |  |
| Tiempo de residencia HTC (rango) | `process.bounds.t_htc_min` | p. 18 |  |
| Razón agua/biomasa seca (rango) | `process.bounds.water_ratio` | p. 18 | Razón biomasa:agua de 0.1 a 0.2, es decir, 5 a 10 kg de agua por kg de biomasa. |
| Fuente de calor externo | `process.fixed.external_heat_source` | p. 5 | Las entradas de energía (electricidad para calentamiento, bombeo y presurización) provienen de la matriz eléctrica nacional. |
| Integración del calor del vapor propio | `process.fixed.heat_integration` | p. 5, Fig. 1 | Las entradas de energía E1-E2 alimentan el Sistema 1 (HTC) y E3-E4 el Sistema 2 (gasificación y vapor de alta presión); el vapor (corriente 28) es un producto que sale del sistema y no calienta el HTC: heat_integration = none. |
| Crédito de vapor exportado | `process.fixed.steam_credit` | p. 5, Fig. 1 | El artículo no acredita el vapor de alta presión. |
| Distancia de transporte | `lca.transport_km` | p. 7 |  |
| Matriz eléctrica | `lca.grid` | p. 8 | Red «benchmark»: solo su GWP viene del artículo. |
| Red: GWP | `lca.grid_overrides.GWP_kgCO2eq_kWh` | p. 8 | 2.05e-4 kg CO2-eq/kJ = 0.738 kg CO2-eq/kWh; el artículo lo presenta como contribución a la energía requerida y CIRCULA lo interpreta como factor de red. |
| Transporte: costo fijo | `lcca.transport_fixed_USD_t` | p. 7; Tabla 2, p. 8 |  |
| Transporte: costo por distancia | `lcca.transport_USD_tkm` | p. 7; Tabla 2, p. 8 |  |
| Agua | `lcca.water_USD_m3` | p. 7 |  |
| Electricidad | `lcca.electricity_USD_kWh` | p. 8 |  |
| Segundo objetivo | `optimization.objective2` | p. 15 | El artículo minimiza costo y GWP. |

Supuestos de CIRCULA (el artículo no los reporta):

| Parámetro | Clave | Supuesto |
|---|---|---|
| Materia volátil (b.s.) | `feedstock.overrides.VM_pct` | No reportada; mezcla lignocelulósica típica. |
| Carbono fijo (b.s.) | `feedstock.overrides.FC_pct` | No reportado; por cierre VM + FC + cenizas = 100. |
| C (b.s.) | `feedstock.overrides.C_pct` | El artículo no publica la caracterización elemental. |
| H (b.s.) | `feedstock.overrides.H_pct` | El artículo no publica la caracterización elemental. |
| O (b.s.) | `feedstock.overrides.O_pct` | El artículo no publica la caracterización elemental. |
| N (b.s.) | `feedstock.overrides.N_pct` | El artículo no publica la caracterización elemental. |
| S (b.s.) | `feedstock.overrides.S_pct` | El artículo no publica la caracterización elemental. |
| Densidad aparente | `feedstock.overrides.bulk_density_kg_m3` | No reportada. |
| Unidad funcional | `process.functional_unit` | El artículo reporta sus resultados por hora de operación (pp. 10-15); CIRCULA usa «1 h» para compararlos. |
| Horas de operación anuales | `process.operating_h_y` | No reportadas; solo afectan a la anualización de mano de obra y CAPEX. |
| Recuperación de calor ε (rango) | `process.bounds.heat_recovery` | El artículo no modela recuperación de calor; se fija en 0 para no añadir mejoras ausentes. |
| Recirculación de agua r (rango) | `process.bounds.water_recycle` | El artículo no modela recirculación; se fija en 0. |
| Eficiencia de tratamiento del efluente (rango) | `process.bounds.eta_tr` | No reportada; se fija en 0.8 (variable propia de CIRCULA). |
| Razón de equivalencia del gasificador | `process.fixed.ER` | No reportada. |
| Red: acidificación | `lca.grid_overrides.AP_kgSO2eq_kWh` | El TRACI del artículo no indica el factor de red de esta categoría. |
| Red: eutrofización | `lca.grid_overrides.EP_kgNeq_kWh` | El TRACI del artículo no indica el factor de red de esta categoría. |
| Red: formación de smog | `lca.grid_overrides.SMOG_kgO3eq_kWh` | El TRACI del artículo no indica el factor de red de esta categoría. |
| Red: material particulado | `lca.grid_overrides.PM_kgPM25eq_kWh` | El TRACI del artículo no indica el factor de red de esta categoría. |
| Red: ecotoxicidad | `lca.grid_overrides.ECOTOX_CTUe_kWh` | El TRACI del artículo no indica el factor de red de esta categoría. |
| Red: agotamiento del ozono | `lca.grid_overrides.ODP_kgCFC11eq_kWh` | El TRACI del artículo no indica el factor de red de esta categoría. |
| Precio del residuo | `lcca.biomass_USD_t` | El costo del artículo solo incluye OPEX (transporte, agua, aire, energía y bombeo); valor por defecto de CIRCULA. |
| Mano de obra | `lcca.labor_USD_y` | No incluida en el costo del artículo; valor por defecto de CIRCULA. |
| Disposición de cenizas | `lcca.ash_disposal_USD_t` | No incluida en el costo del artículo; valor por defecto de CIRCULA. |
| Reactivos del efluente | `lcca.reagent_USD_kgCOD` | No incluidos en el costo del artículo; valor por defecto de CIRCULA. |
| Tasa de descuento | `lcca.discount_rate` | El artículo no incluye CAPEX; valor por defecto de CIRCULA. |
| Vida útil | `lcca.lifetime_y` | El artículo no incluye CAPEX; valor por defecto de CIRCULA. |
| Peso del LCC en TOPSIS | `optimization.topsis_w_lcc` | El método de selección del compromiso del artículo no se replica; CIRCULA usa TOPSIS con pesos iguales. |
| Población NSGA-II | `optimization.pop` | Ajuste computacional de CIRCULA. |
| Generaciones NSGA-II | `optimization.gens` | Ajuste computacional de CIRCULA. |
| Semilla aleatoria | `optimization.seed` | Ajuste computacional de CIRCULA. |
| Simulaciones Monte Carlo | `uncertainty.n_mc` | El artículo no analiza incertidumbre; ajuste de CIRCULA. |

La mezcla de entrada es la `benchmark_mix` (residuo registrado desde `feedstock_def`) y la red es `benchmark`
(`grid_def`): ambas se definen dentro del caso, no en `catalog.py`. El antiguo `config_benchmark.json` se eliminó; su
contenido es ahora `CASES["leiva2025"]["config"]`.

**Modelo del proceso.** El artículo no usa el vapor propio para calentar el HTC: las entradas de energía E1–E2
(Sistema 1, HTC) y E3–E4 (Sistema 2, gasificación y vapor de alta presión) vienen de la red y el vapor (corriente 28)
es un producto (p. 5, Fig. 1). Por eso el caso fija `process.fixed.heat_integration = "none"` (opción nueva del
modelo, `docs/MODELO.md` §5): todo el calor del HTC y del secado proviene de la fuente externa (electricidad) y todo el
vapor se exporta sin crédito.

### Diferencias de alcance

- El artículo es un modelo lineal (LP) en Aspen HYSYS; CIRCULA usa correlaciones no lineales abiertas.
- El costo del artículo solo incluye OPEX (transporte, agua, aire, energía y bombeo); CIRCULA calcula además residuo, reactivos, cenizas, mano de obra, mantenimiento y CAPEX anualizado, de modo que su LCC total no es comparable con el costo publicado.
- El artículo no publica las ecuaciones de balance ni la caracterización elemental de la mezcla; la composición elemental y los coeficientes de rendimiento de CIRCULA son supuestos.
- El TRACI del ACV del artículo no indica el factor de red de las categorías distintas del GWP; los de CIRCULA son valores indicativos.

### Qué se compara

Las cifras de las pp. 10–12 describen el proceso **antes de optimizar** y se comparan con el punto `base` de CIRCULA
(punto medio de los rangos, sin optimizar); las de la p. 15 (167.05 USD/h y 179 kg CO₂-eq/h) son del compromiso y se
comparan con el compromiso TOPSIS. «E2» (p. 10) es la entrada de energía del HTC y se compara con la electricidad de
calentamiento y operación del HTC de CIRCULA (`GWP_h@htc`, etapa HTC con `heat_integration = none`).

- **Costo (solo OPEX) del compromiso** (`OPEX_equiv_h`, punto `compromise`): Comparable: el artículo solo incluye OPEX (transporte, agua, aire, energía y bombeo); CIRCULA se compara con transporte + agua + electricidad + calor externo (con heat_integration = none, todo el calor es eléctrico).
- **Costo del compromiso frente al LCC total de CIRCULA** (`LCC_h`, punto `compromise`): No comparable término a término: el LCC de CIRCULA añade residuo, reactivos, cenizas, mano de obra, mantenimiento y CAPEX anualizado, que el artículo no incluye.
- **GWP del compromiso** (`GWP_h`, punto `compromise`): Discrepancia (c), diferencia del modelo: el GWP de la red sí viene del artículo (p. 8); la brecha proviene de la demanda eléctrica. CIRCULA calcula el calor del HTC (calentar suspensión de razón agua/biomasa 5-10 hasta T, sin recuperación) y añade secado del hidrochar y tratamiento del efluente, etapas cuyo equivalente el artículo no desglosa.
- **GWP total del proceso** (`GWP_h`, punto `base`): Punto «base» de CIRCULA (punto medio de los rangos = proceso sin optimizar), porque el artículo reporta esta cifra antes de optimizar. Discrepancia (c), diferencia del modelo: el GWP de la red viene del artículo (p. 8); CIRCULA suma HTC, secado y tratamiento del efluente con su propio balance de energía (con una demanda eléctrica mayor que la que implica el artículo).
- **GWP de la etapa E2** (`GWP_h@htc`, punto `base`): Punto «base» de CIRCULA (punto medio de los rangos = proceso sin optimizar), porque el artículo reporta esta cifra antes de optimizar. E2 (p. 10) es la entrada de energía durante la transformación de la biomasa (Sistema 1, HTC; p. 5, Fig. 1); se compara con la electricidad de calentamiento y operación del HTC de CIRCULA (etapa HTC con heat_integration = none, clave GWP_h@htc; incluye bombeo y equipos auxiliares). Discrepancia (c), diferencia del modelo: la demanda térmica y eléctrica del HTC sale de los balances de CIRCULA, no del LP del artículo. Comprobación de orden de magnitud: calentar 300 kg/h de biomasa con la relación biomasa:agua que reporta el artículo (0.1–0.2, p. 18, es decir 5–10 kg de agua por kg) de 25 a ~215 °C exige ~360–700 kWh/h de calor sensible sin recuperación (cp del agua 4.25 y de la biomasa 1.5 kJ/kg·K), es decir ~270–510 kg CO2-eq/h con 0.738 kg CO2-eq/kWh. Los 152 kg CO2-eq/h de E2 (≈ 206 kWh/h) solo son compatibles con ~2.6 kg de agua por kg de biomasa sin recuperación de calor, o con ~55 % de recuperación a 7.5 kg/kg; el artículo no reporta ninguna de las dos cosas (su Tabla 1, p. 4, da solo 6.06 % de agua en la corriente de entrada). La discrepancia apunta, por tanto, a supuestos no publicados del modelo de referencia más que a un error de CIRCULA, pero no puede resolverse sin el inventario de Aspen HYSYS del artículo.
- **Acidificación** (`AP_h`, punto `base`): Punto «base» de CIRCULA (punto medio de los rangos = proceso sin optimizar), porque el artículo reporta esta cifra antes de optimizar. Discrepancia (a), factor de segundo plano indicativo no verificado: ~77 % de la AP de CIRCULA es electricidad de la red con un factor AP/kWh inventado (la red «benchmark» solo tiene verificado el GWP); el resto es combustión (SO2, NOx).
- **Eutrofización** (`EP_h`, punto `base`): Punto «base» de CIRCULA (punto medio de los rangos = proceso sin optimizar), porque el artículo reporta esta cifra antes de optimizar. Discrepancia (b), diferencia de alcance: ~80 % de la EP de CIRCULA son las emisiones al agua (N y DQO del efluente) que CIRCULA caracteriza y el artículo no declara; el resto es electricidad con un factor EP/kWh indicativo (a).
- **Agotamiento del ozono** (`ODP_h`, punto `base`): Punto «base» de CIRCULA (punto medio de los rangos = proceso sin optimizar), porque el artículo reporta esta cifra antes de optimizar. Discrepancia (a), factor de segundo plano indicativo no verificado: ~97 % del ODP de CIRCULA es electricidad de la red con el factor ODP/kWh indicativo de la red «benchmark» (1.5e-8 kg CFC-11-eq/kWh, inventado) y el resto, segundo plano indicativo. Con cualquier demanda eléctrica plausible ese factor ya supera el valor publicado.
- **Material particulado (efectos respiratorios)** (`PM_h`, punto `base`): Punto «base» de CIRCULA (punto medio de los rangos = proceso sin optimizar), porque el artículo reporta esta cifra antes de optimizar. Discrepancia (a) en su mayor parte: ~71 % del PM de CIRCULA es electricidad con un factor PM/kWh indicativo; el resto es la combustión (factor de emisión de PM2.5 de CIRCULA, 0.02 kg/GJ, supuesto) y la combustión sola ya supera el valor publicado (c).
- **Formación de smog** (`SMOG_h`, punto `base`): Punto «base» de CIRCULA (punto medio de los rangos = proceso sin optimizar), porque el artículo reporta esta cifra antes de optimizar. Discrepancia (a) en su mayor parte: ~68 % del smog de CIRCULA es electricidad con un factor smog/kWh indicativo; el resto es combustión y transporte, con factores de segundo plano indicativos.
- **Ecotoxicidad de la purga** (`ECOTOX_h@effluent_emissions`, punto `base`): Punto «base» de CIRCULA (punto medio de los rangos = proceso sin optimizar), porque el artículo reporta esta cifra antes de optimizar. Discrepancia (b), diferencia de alcance: CIRCULA caracteriza los orgánicos del efluente (~19 kg/h tras el tratamiento) con una especiación supuesta (70 % ácido acético, 20 % furfural, 10 % fenol) y USEtox de TRACI 2.2; el artículo no declara la composición de la purga ni sus factores. La especiación es un supuesto de CIRCULA no verificado.
- **Ecotoxicidad de los gases** (`ECOTOX_h@gasification`, punto `base`): Punto «base» de CIRCULA (punto medio de los rangos = proceso sin optimizar), porque el artículo reporta esta cifra antes de optimizar. La etapa «gasificación y combustión» de CIRCULA incluye además la electricidad del soplante, las cenizas y su transporte; solo las emisiones al aire son equivalentes.

Las claves `circula_output` salen de las mismas variables que el resto de resultados (`pipeline.point_outputs`).

### Resultados de la comparación

Configuración del caso sin cambios (semilla 42, población 40, 40 generaciones, 500 simulaciones Monte Carlo).
CIRCULA queda dentro de un factor 2 en 2 de 11 métricas comparables (y en 3 de 12 contando las no equivalentes) respecto de Leiva-González et al. (2025).

Clasificación de cada discrepancia: **(a)** factor de segundo plano indicativo no verificado (en particular, los
factores por kWh de la red «benchmark» distintos del GWP, que no vienen del artículo); **(b)** diferencia de alcance
(lo que CIRCULA calcula y el artículo no declara, p. ej. el N y los orgánicos del efluente o la especiación USEtox);
**(c)** diferencia del modelo (balances y demanda de energía de CIRCULA frente al LP del artículo).

| Métrica (por hora) | Punto | CIRCULA | Publicado | Unidad | Razón | Dentro de ×2 | Clase | Página |
|---|---|---|---|---|---|---|---|---|
| Costo (solo OPEX) del compromiso | compromiso | 142 | 167 | USD/h | 0.847 | ✓ | — (dentro) | p. 15, ec. 4 |
| Costo del compromiso frente al LCC total de CIRCULA | compromiso | 194 | 167 | USD/h | 1.16 | ✓ | — (no equivalente) | p. 15, ec. 4 |
| GWP del compromiso | compromiso | 434 | 179 | kg CO2-eq/h | 2.42 | ✗ | (c) | p. 15, ec. 5 |
| GWP total del proceso | base | 575 | 182 | kg CO2-eq/h | 3.15 | ✗ | (c) | p. 10 |
| GWP de la etapa E2 | base | 398 | 152 | kg CO2-eq/h | 2.62 | ✗ | (c) | p. 10 |
| Acidificación | base | 2.57 | 0.27 | kg SO2-eq/h | 9.52 | ✗ | (a) | p. 11 |
| Eutrofización | base | 1.24 | 0.0391 | kg N-eq/h | 31.8 | ✗ | (b), con parte (a) | p. 11 |
| Agotamiento del ozono | base | 1.16e-05 | 1.1e-08 | kg CFC-11-eq/h | 1.06e+03 | ✗ | (a) | p. 11 |
| Material particulado (efectos respiratorios) | base | 0.321 | 0.0592 | kg PM2.5-eq/h | 5.42 | ✗ | (a), con parte (c) | p. 12 |
| Formación de smog | base | 48.8 | 12.8 | kg O3-eq/h | 3.81 | ✗ | (a), con parte (c) | p. 12 |
| Ecotoxicidad de la purga | base | 4.7e+03 | 114 | CTUe/h | 41.2 | ✗ | (b) | p. 12 |
| Ecotoxicidad de los gases | base | 13.4 | 21.1 | CTUe/h | 0.635 | ✓ | — (dentro) | p. 12 |

Lectura:

- **Costos.** El OPEX equivalente queda dentro del factor 2 (razón 0.85). El LCC total de CIRCULA (razón 1.16) también,
  pero no es equivalente (incluye residuo, reactivos, cenizas, mano de obra, mantenimiento y CAPEX) y la coincidencia
  es fortuita.
- **GWP (c).** El factor de la red sí es el del artículo, así que la brecha (2.4× en el compromiso, 3.2× en el punto
  base) viene de la demanda eléctrica. En el punto base, CIRCULA consume ~760 kWh/h: ~540 kWh/h en el HTC (E2 de
  CIRCULA: 398 kg CO₂-eq/h frente a 152 del artículo, 2.6×), más secado (98 kg CO₂-eq/h) y tratamiento del efluente
  (62 kg CO₂-eq/h). Con el factor 0.738 kg/kWh, los 152 kg del artículo equivalen a ~206 kWh/h para E2.
- **AP, ODP, PM y smog (a).** Entre 68 % y 97 % de cada categoría en CIRCULA es electricidad de la red con factores
  por kWh indicativos e inventados (la red «benchmark» solo tiene verificado el GWP). **ODP (1058×):** viene casi por
  completo (97 %) del factor ODP/kWh de la red `benchmark` (1.5e-8 kg CFC-11-eq/kWh); con ~760 kWh/h da 1.1e-5,
  frente a 1.1e-8 publicado. Con cualquier demanda eléctrica plausible, el factor indicativo ya excede el valor
  publicado: no hay información en esa razón. PM y smog tienen además parte de combustión (factores de emisión de
  CIRCULA).
- **EP (b).** ~80 % de la EP de CIRCULA son las emisiones al agua (N y DQO del efluente), que el artículo no declara.
- **Ecotoxicidad de la purga (b).** Depende de los ~19 kg/h de orgánicos residuales y de una especiación supuesta por
  CIRCULA (70 % ácido acético, 20 % furfural, 10 % fenol) con USEtox de TRACI 2.2; el artículo no declara la
  composición de la purga ni sus factores. La de los gases queda dentro del factor 2.
- Cambiar uno de los supuestos listados obliga a revisar esta tabla. Si el usuario modifica la configuración tras
  cargar el caso, la interfaz y el borrador lo declaran («modificada por el usuario») y no presentan la comparación
  como validación.

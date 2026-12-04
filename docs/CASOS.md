# Casos de validación

Un caso de validación carga en CIRCULA los supuestos de un estudio publicado y compara los resultados con los que
el estudio reporta. Los casos viven en `circula/cases.py` (solo datos; plantilla en el [README](../README.md)).
Cada comparación es por **hora de operación** y usa el factor de tolerancia del caso: la razón CIRCULA/publicado debe
estar entre 1/factor y factor.

La comparación **no se ajusta**: no se calibra ningún coeficiente de CIRCULA para acercarse al artículo del caso. La
única calibración (d₁; la especiación del efluente está informada por datos publicados, sin ajuste) se hizo con datos de entrenamiento y está documentada en
[ENTRENAMIENTO.md](ENTRENAMIENTO.md) y [VALIDACION.md](VALIDACION.md); donde un caso usa esos mismos datos
(`urbanowska2020`), la ficha lo dice. Una coincidencia en una métrica no implica coincidencia en sus contribuyentes.

El selector tiene **exactamente tres casos**: `leiva2025` (ruta idéntica a la de CIRCULA), `urbanowska2020` (validación
del proceso y del efluente) y `benavente2017` (energía, HHV del hidrochar y etapas críticas, con la caracterización real del residuo). Los demás estudios del entrenamiento
(Mendecka, Lombardi, Yin, Corvalán, Gómez, Owsianiak, Golecha, Wang, Taskhiri y Pandey) no son casos: son bibliografía de
entrenamiento y sus verificaciones están en [VALIDACION.md](VALIDACION.md).

Tipos de comparación de una métrica (`reported[].kind`): `ratio` (razón CIRCULA/publicado entre 1/f y f; por defecto),
`min_share` (la participación de una etapa debe superar un umbral publicado) y `top_stage` (cierta etapa o grupo de
etapas debe ser la mayor). La interfaz, el material suplementario (Tabla S3) y el paquete muestran el criterio y el veredicto de cada una.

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
| Tortuosidad de la red vial | `lca.tortuosity` | p. 7 | Los valores de Leiva-González coinciden con los de Golecha y Gan (2016; FC = 4.29 USD/t y β = 0.20 USD/t·km, Tabla 2, p. 325) y el artículo cita la ref. [2]; los aplica **sin tortuosidad ni retorno**: 4.29 + 0.20 × 300 = 64.29 USD/t. CIRCULA fija τ = 1 (por defecto 1.35). |
| Transporte de ida y vuelta | `lca.transport_roundtrip` | p. 7 | Mismo motivo: se fija en falso (por defecto verdadero, k_rt = 2). |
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
| Mano de obra: trabajadores | `lcca.labor_workers` | No incluida en el costo del artículo; valor por defecto de CIRCULA. |
| Mano de obra: costo por trabajador | `lcca.labor_USD_worker_y` | No incluida en el costo del artículo; valor por defecto de CIRCULA. |
| Disposición de cenizas | `lcca.ash_disposal_USD_t` | No incluida en el costo del artículo; valor por defecto de CIRCULA. |
| Reactivos del efluente | `lcca.reagent_USD_kgCOD` | No incluidos en el costo del artículo; valor por defecto de CIRCULA. |
| Tasa de descuento | `lcca.discount_rate` | El artículo no incluye CAPEX; valor por defecto de CIRCULA. |
| Vida útil | `lcca.lifetime_y` | El artículo no incluye CAPEX; valor por defecto de CIRCULA (20 años, Saba et al., 2019). |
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

- Transporte: los valores del artículo coinciden con los de Golecha y Gan (2016; cita la ref. [2]), sin tortuosidad ni retorno (64.29 USD/t); el caso fija τ = 1 y ida sola para reproducirlos. Con los valores por defecto de CIRCULA (τ = 1.35, ida y vuelta) el costo sería 4.29 + 0.20 × 1.35 × 300 × 2 = 166.29 USD/t.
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
- **Ecotoxicidad de la purga** (`ECOTOX_h@effluent_emissions`, punto `base`): Punto «base» de CIRCULA (punto medio de los rangos = proceso sin optimizar), porque el artículo reporta esta cifra antes de optimizar. Discrepancia (b), diferencia de alcance: CIRCULA caracteriza los orgánicos del efluente (~23 kg/h tras el tratamiento en el punto base) con la especiación 0.90 ácido acético / 0.05 furfural / 0.05 fenol (informada por Urbanowska y Corvalán; los compuestos identificados son solo ≈ 4-8 % de la DQO) y USEtox de TRACI 2.2; el artículo no declara la composición de la purga ni sus factores. La especiación es un supuesto de CIRCULA no verificado y la brecha es de magnitud (factor ~22): los orgánicos del efluente de CIRCULA no son los de la purga del artículo.
- **Ecotoxicidad de los gases** (`ECOTOX_h@gasification`, punto `base`): Punto «base» de CIRCULA (punto medio de los rangos = proceso sin optimizar), porque el artículo reporta esta cifra antes de optimizar. La etapa «gasificación y combustión» de CIRCULA incluye además la electricidad del soplante, las cenizas y su transporte; solo las emisiones al aire son equivalentes.

Las claves `circula_output` salen de las mismas variables que el resto de resultados (`pipeline.point_outputs`).


### Resultados de la comparación

Configuración del caso sin cambios (semilla 42, población 40, 40 generaciones, 500 simulaciones Monte Carlo), con los parámetros calibrados del entrenamiento (d₁ = 0.47, especiación 0.90/0.05/0.05). CIRCULA cumple el criterio en 2 de 11 métricas comparables (y en 3 de 12 contando las no equivalentes) respecto de Leiva-González et al. (2025); criterio: razón CIRCULA/publicado dentro de un factor 2.

Clasificación de cada discrepancia: **(a)** factor de segundo plano indicativo no verificado (en particular, los factores por kWh de la red «benchmark» distintos del GWP, que no vienen del artículo); **(b)** diferencia de alcance (lo que CIRCULA calcula y el artículo no declara, p. ej. el N y los orgánicos del efluente o la especiación USEtox); **(c)** diferencia del modelo (balances y demanda de energía de CIRCULA frente al LP del artículo).

| Métrica | Punto | CIRCULA | Publicado | Unidad | Razón | Veredicto | Página |
|---|---|---|---|---|---|---|---|
| Costo (solo OPEX) del compromiso | compromise | 149.5 | 167.1 | USD/h | 0.895 | ✓ | p. 15, ec. 4 |
| Costo del compromiso frente al LCC total de CIRCULA (no equivalente) | compromise | 204.9 | 167.1 | USD/h | 1.23 | ✓ | p. 15, ec. 4 |
| GWP del compromiso | compromise | 462.7 | 179 | kg CO2-eq/h | 2.59 | ✗ | p. 15, ec. 5 |
| GWP total del proceso | base | 606.8 | 182.4 | kg CO2-eq/h | 3.33 | ✗ | p. 10 |
| GWP de la etapa E2 | base | 397.7 | 152 | kg CO2-eq/h | 2.62 | ✗ | p. 10 |
| Acidificación | base | 2.68 | 0.27 | kg SO2-eq/h | 9.93 | ✗ | p. 11 |
| Eutrofización | base | 1.707 | 0.0391 | kg N-eq/h | 43.7 | ✗ | p. 11 |
| Agotamiento del ozono | base | 1.227e-05 | 1.1e-08 | kg CFC-11-eq/h | 1.12e+03 | ✗ | p. 11 |
| Material particulado (efectos respiratorios) | base | 0.3235 | 0.0592 | kg PM2.5-eq/h | 5.46 | ✗ | p. 12 |
| Formación de smog | base | 50.62 | 12.8 | kg O3-eq/h | 3.95 | ✗ | p. 12 |
| Ecotoxicidad de la purga | base | 2533 | 114 | CTUe/h | 22.2 | ✗ | p. 12 |
| Ecotoxicidad de los gases | base | 11.31 | 21.1 | CTUe/h | 0.536 | ✓ | p. 12 |

Lectura:

- **Costos.** El OPEX equivalente queda dentro del factor 2 (razón 0.90). El LCC total de CIRCULA (razón 1.23) también,
  pero no es equivalente (incluye residuo, reactivos, cenizas, mano de obra, mantenimiento y CAPEX) y la coincidencia
  es fortuita. El transporte reproduce los 64.29 USD/t del artículo (τ = 1, sin retorno).
- **GWP (c).** El factor de la red sí es el del artículo, así que la brecha (2.6× en el compromiso, 3.3× en el punto
  base) viene de la demanda eléctrica. En el punto base, CIRCULA consume ~806 kWh/h: ~539 kWh/h en el HTC (E2 de
  CIRCULA: 398 kg CO₂-eq/h frente a 152 del artículo, 2.6×), más secado (98 kg CO₂-eq/h) y tratamiento del efluente
  (94 kg CO₂-eq/h, 128 kWh/h). Con el factor 0.738 kg/kWh, los 152 kg del artículo equivalen a ~206 kWh/h para E2.
  El d₁ calibrado (0.47) sube la DQO teórica del líquido (el hidrochar es menos denso en C) y con ella la electricidad
  del tratamiento: el GWP del punto base pasó de 575 a 607 kg CO₂-eq/h (+5.5 %).
- **AP, ODP, PM y smog (a).** Entre 68 % y 97 % de cada categoría en CIRCULA es electricidad de la red con factores
  por kWh indicativos e inventados (la red «benchmark» solo tiene verificado el GWP). **ODP (1120×):** viene casi por
  completo del factor ODP/kWh de la red `benchmark` (1.5e-8 kg CFC-11-eq/kWh); con ~806 kWh/h da 1.2e-5, frente a
  1.1e-8 publicado. Con cualquier demanda eléctrica plausible, el factor indicativo ya excede el valor publicado: no hay
  información en esa razón. PM y smog tienen además parte de combustión (factores de emisión de CIRCULA).
- **EP (b).** ~80 % de la EP de CIRCULA son las emisiones al agua (N y DQO del efluente), que el artículo no declara.
- **Ecotoxicidad de la purga (b).** Depende de los ~23 kg/h de orgánicos residuales y de la especiación informada por datos
  (90 % ácido acético, 5 % furfural, 5 % fenol; solo ≈ 4-8 % de la DQO está identificada) con USEtox de TRACI 2.2; el artículo no declara la composición de la
  purga ni sus factores. Con la especiación anterior (70/20/10) la razón era 41×; ahora es 22×, todavía fuera del factor 2.
  La de los gases queda dentro del factor 2.
- Cambiar uno de los supuestos listados obliga a revisar esta tabla. Si el usuario modifica la configuración tras
  cargar el caso, la interfaz y el borrador lo declaran («modificada por el usuario») y no presentan la comparación
  como validación.



## `urbanowska2020`: Urbanowska et al. (2020)

> Urbanowska, A., Kabsch-Korbutowicz, M., Wnukowski, M., Seruga, P., Baranowski, M., Pawlak-Kruczek, H., … Niedźwiecki, Ł. (2020). Treatment of liquid by-products of hydrothermal carbonization (HTC) of agricultural digestate using membrane separation. *Energies, 13*(1), 262. https://doi.org/10.3390/en13010262

- **DOI:** https://doi.org/10.3390/en13010262
- **Descripción:** Validación del proceso HTC y de su efluente: digestato agrícola (91.34 % de humedad) carbonizado a 200 °C durante 270 min con razón agua/biomasa seca 12:1 (p. 3); el artículo mide el HHV y la humedad tras prensado del hidrochar (Tabla 1, p. 5) y la DQO del agua de proceso (Tabla 2, p. 6). Es un ensayo de laboratorio sin gasificación ni optimización: el caso fija los seis rangos de decisión a un punto.
- **Cifras publicadas contrastadas con el PDF:** no (`verified: false` hasta que el revisor las contraste; véase la lista de cifras ya contrastadas en [ENTRENAMIENTO.md](ENTRENAMIENTO.md) §5).
- **Tolerancia:** factor 1.5 en las métricas de magnitud.
- **Uso:** en la aplicación, paso 1, «Caso de validación (estudio publicado)»; en la CLI, `python run_cli.py --caso urbanowska2020`.

### Qué se carga y de dónde sale

| Parámetro | Clave | Origen | Valor | Nota |
|---|---|---|---|---|
| Residuo | `feedstock.id` | Artículo: Tabla 1, p. 5 | urbanowska_digestate | Digestato agrícola crudo. |
| Humedad tal como se recibe (b.h.) | `feedstock.overrides.moisture_pct` | Artículo: Tabla 1, p. 5 | 91.34 |  |
| Materia volátil (b.s.) | `feedstock.overrides.VM_pct` | Artículo: Tabla 1, p. 5 | 63.6 |  |
| Cenizas (b.s.) | `feedstock.overrides.ash_pct` | Artículo: Tabla 1, p. 5 | 8.1 |  |
| Carbono fijo (b.s.) | `feedstock.overrides.FC_pct` | Artículo: Tabla 1, p. 5 | 28.3 | Por diferencia (100 − VM − cenizas), calculado por CIRCULA. |
| C (b.s.) | `feedstock.overrides.C_pct` | Artículo: Tabla 1, p. 5 | 41.015 | 44.63 % daf convertido a b.s. con las cenizas (× 0.919). |
| H (b.s.) | `feedstock.overrides.H_pct` | Artículo: Tabla 1, p. 5 | 6.42381 | 6.99 % daf convertido a b.s. con las cenizas. |
| O (b.s.) | `feedstock.overrides.O_pct` | Artículo: Tabla 1, p. 5 | 40.9139 | 44.52 % daf convertido a b.s. con las cenizas. |
| N (b.s.) | `feedstock.overrides.N_pct` | Supuesto de CIRCULA | 3.08784 | SUPUESTO: el resto daf (100 − 44.63 − 6.99 − 44.52 = 3.86 %) se reparte entre N (3.36) y S (0.50). |
| S (b.s.) | `feedstock.overrides.S_pct` | Supuesto de CIRCULA | 0.4595 | SUPUESTO: véase N; el artículo no separa N y S. |
| HHV del residuo | `feedstock.overrides.HHV_MJ_kg` | Artículo: Tabla 1, p. 5 | 19.74 | Base seca (confirmada por la coherencia con el LHV publicado: 5.93 frente a 5.97 y 9.54 frente a 9.63 MJ/kg). |
| Densidad aparente | `feedstock.overrides.bulk_density_kg_m3` | Supuesto de CIRCULA | 400 | No reportada; no afecta a las métricas comparadas. |
| Temperatura HTC | `process.bounds.T_htc_C` | Artículo: p. 3 | [200, 200] | Punto fijo (sin optimización). |
| Tiempo de residencia HTC | `process.bounds.t_htc_min` | Artículo: p. 3 | [270, 270] | 270 min (p. 3 y p. 7). Los 150 min de la p. 5 son de OTRO estudio (ref. [12]), no de este artículo. Fuera del rango por defecto de CIRCULA (30-60 min): el modelo depende de la severidad y log R₀ = 5.38 (200 °C, 270 min) está dentro del dominio de CIRCULA (log R₀ ≈ 3.8-6.2 para 180-250 °C y 30-60 min). |
| Razón agua/biomasa seca | `process.bounds.water_ratio` | Artículo: p. 3 | [12, 12] | 12:1 (p. 3). El autoclave se llenó con digestato SECO y agua destilada (p. 3), de modo que el agua total es 12 kg/kg b.s.; CIRCULA lo representa como agua total = 12 (su humedad como recibida, 91.34 %, solo define el residuo: 10.55:1 de agua propia). Fuera del rango por defecto (5-10). |
| Recuperación de calor ε | `process.bounds.heat_recovery` | Supuesto de CIRCULA | [0, 0] | Ensayo de laboratorio sin recuperación de calor. |
| Recirculación de agua r | `process.bounds.water_recycle` | Supuesto de CIRCULA | [0, 0] | Ensayo en lote sin recirculación. |
| Eficiencia de tratamiento η_tr | `process.bounds.eta_tr` | Supuesto de CIRCULA | [0, 0] | 0: se compara el agua de proceso ANTES del tratamiento (la membrana del artículo es posterior). |
| Alimentación de residuo | `process.feed_kg_h` | Supuesto de CIRCULA | 1000 | Escala de CIRCULA (1 t/h); las métricas comparadas son intensivas. |
| Unidad funcional | `process.functional_unit` | Supuesto de CIRCULA | 1 t dry | Elección de CIRCULA. |
| Horas de operación anuales | `process.operating_h_y` | Supuesto de CIRCULA | 7920 | No aplica a un ensayo de laboratorio. |
| Razón de equivalencia | `process.fixed.ER` | Supuesto de CIRCULA | 0.3 | No aplica: el artículo no incluye gasificación. |
| Fuente de calor externo | `process.fixed.external_heat_source` | Supuesto de CIRCULA | electricity | No reportada. |
| Integración del calor del vapor propio | `process.fixed.heat_integration` | Supuesto de CIRCULA | none | Sin integración: todo el calor es externo. |
| Crédito de vapor exportado | `process.fixed.steam_credit` | Supuesto de CIRCULA | False | No aplica. |
| Matriz eléctrica | `lca.grid` | Supuesto de CIRCULA | EU | No reportada (el artículo no hace ACV); red indicativa de la UE, sin efecto en las métricas. |
| Distancia de transporte | `lca.transport_km` | Supuesto de CIRCULA | 0 | No aplica (ensayo de laboratorio). |

### Diferencias de alcance

- El tiempo de HTC es 270 min (p. 3 y p. 7); los 150 min de la p. 5 son de otro estudio (ref. [12]), no de este artículo.
- El tiempo (270 min) y la razón agua/biomasa (12:1) quedan fuera de los rangos por defecto de CIRCULA (30-60 min y 5-10), pero la severidad log R₀ = 5.38 está dentro del dominio de CIRCULA (log R₀ ≈ 3.8-6.2 para 180-250 °C y 30-60 min). Sin optimización: el caso fija los seis rangos a un punto (el «frente» tiene una solución).
- El N y el S del residuo no se separan en el artículo: el 3.86 % daf restante se reparte como supuesto (N 3.36, S 0.50). El HHV del digestato (19.74 MJ/kg) es en base seca.
- La ultrafiltración de 10 kDa del artículo (0.20-0.45 MPa) elimina como mucho 30 % de la DQO, 10 % de la DBO y 21 % del COD; no reporta su consumo de energía. El caso compara el agua de proceso antes de ese tratamiento (η_tr = 0); el pH (6.3) y el N-NH4 son solo informativos.
- El ensayo HTC se hizo con digestato seco y agua destilada (p. 3); CIRCULA parte del residuo húmedo y ajusta el agua total a 12 kg/kg b.s., con la misma suspensión: no afecta a HHV, humedad de la torta ni DQO, pero sí al agua de reposición (costo).
- Ensayo de laboratorio en lote: CIRCULA modela un proceso continuo con gasificación posterior, cuyos resultados no se comparan aquí.

### Qué se compara y resultado

Un solo punto de operación (200 °C, 270 min, 12:1, sin recuperación, recirculación ni tratamiento): no hay optimización, el «frente» tiene una solución. d₁ se calibró con el dato de HHV del hidrochar de este artículo (junto con Mendecka et al., 2020): su HHV y su densificación no son una validación independiente; la validación cruzada está en [VALIDACION.md](VALIDACION.md). La DQO y la humedad de la torta no se calibraron con este artículo.

CIRCULA cumple el criterio en 3 de 3 métricas comparables (y en 4 de 5 contando las no equivalentes) respecto de Urbanowska et al. (2020); criterio: razón CIRCULA/publicado dentro de un factor 1.5.

| Métrica | Punto | CIRCULA | Publicado | Unidad | Razón | Veredicto | Página |
|---|---|---|---|---|---|---|---|
| HHV del hidrochar | base | 23.84 | 23.63 | MJ/kg d.b. | 1.01 | ✓ | Tabla 1, p. 5 |
| Humedad tras prensado | base | 51.01 | 51.32 | % w.b. | 0.994 | ✓ | Tabla 1, p. 5 |
| DQO del agua de proceso | base | 3.926e+04 | 3.165e+04 | mg/L | 1.24 | ✓ | Tabla 2, p. 6 |
| Carbono orgánico disuelto del agua de proceso (informativo) (no equivalente) | base | 1.337e+04 | 1.528e+04 | mg C/L | 0.875 | ✓ | Tabla 2, p. 6 |
| N-NH4 del agua de proceso (informativo) (no equivalente) | base | 1075 | 700 | mg N/L | 1.54 | ✗ | Tabla 2, p. 6 |

- **HHV del hidrochar**: Comparable: CIRCULA da E_hidrochar / masa seca del hidrochar (con las cenizas retenidas). El HHV publicado es en base seca. d₁ se calibró con este dato (junto con Mendecka et al., 2020): no es una validación independiente; la validación cruzada está en docs/VALIDACION.md.
- **Humedad tras prensado**: Comparable: humedad de la torta tras el filtrado (b.h.). La forma funcional con la severidad es un supuesto de CIRCULA (Funke y Ziegler, 2010); el acuerdo no es una calibración.
- **DQO del agua de proceso**: Comparable: DQO teórica de los orgánicos disueltos de la purga ANTES del tratamiento, dividida entre el volumen del filtrado (η_tr = 0). El artículo mide DQO real (incluye compuestos no modelados) y la ultrafiltración de 10 kDa elimina como mucho 30 %.
- **Carbono orgánico disuelto del agua de proceso (informativo)**: Solo informativo: CIRCULA da el C de los orgánicos disueltos de su líquido (composición elemental del líquido × orgánicos disueltos, ANTES del tratamiento); el artículo mide el COD (carbono orgánico disuelto) de la muestra real, que incluye compuestos no modelados.
- **N-NH4 del agua de proceso (informativo)**: Solo informativo: CIRCULA da el N total del líquido (orgánico + amoniacal), no el N-NH4; el N del residuo es un supuesto (3.36 % daf). El pH (6.3) no se modela.

## `benavente2017`: Benavente et al. (2017)

> Benavente, V., Fullana, A., & Berge, N. D. (2017). Life cycle analysis of hydrothermal carbonization of olive mill waste: Comparison with current management approaches. *Journal of Cleaner Production, 142*, 2637–2648. https://doi.org/10.1016/j.jclepro.2016.11.013

- **DOI:** https://doi.org/10.1016/j.jclepro.2016.11.013
- **Descripción:** Validación de la energía por kg, del HHV del hidrochar y de la comparación informativa de las etapas críticas del ACV de la HTC de orujo de almazara de dos fases (TPOMW, 70 % de agua) en España, escenario T.3.225 (225 °C, 2 h) sin recuperación de calor declarada (ε = 0) y efluente sin tratar (Tabla 4, p. 2642; p. 2644; material suplementario SI-1 y SI-2). Unidad funcional: 1 kg de TPOMW fresco (1 t húmeda en CIRCULA, con las métricas por kg). Se comparan magnitudes de la etapa HTC y propiedades del hidrochar y del líquido; no los créditos de la incineración.
- **Cifras publicadas contrastadas con el PDF:** el caso sigue con `verified: false` (el revisor debe contrastar las cifras del artículo principal); las cifras del material suplementario (SI-1, SI-2, SI-5) se contrastaron con el docx original (véase [ENTRENAMIENTO.md](ENTRENAMIENTO.md) §5).
- **Tolerancia:** factor 2.5 en las métricas de magnitud (se mantiene, no se ajusta a los resultados); filas con tolerancia propia: electricidad 3 y HHV del hidrochar 1.15 (la del validador). Véase «Qué se compara».
- **Uso:** en la aplicación, paso 1, «Caso de validación (estudio publicado)»; en la CLI, `python run_cli.py --caso benavente2017`.

### Qué se carga y de dónde sale

| Parámetro | Clave | Origen | Valor | Nota |
|---|---|---|---|---|
| Residuo | `feedstock.id` | Artículo: SI-1 (material suplementario) | tpomw_benavente | Caracterización del TPOMW fresco (Tabla SI-1, de Benavente et al., 2015); sustituye al proxy de Mendecka et al. (2020) de la versión anterior. |
| Humedad tal como se recibe (b.h.) | `feedstock.overrides.moisture_pct` | Artículo: SI-1 | 70.0 | Agua 70 % (TS 30 %); el artículo dice «> 65 %» (p. 2637). |
| Cenizas (b.s.) | `feedstock.overrides.ash_pct` | Artículo: SI-1 | 5.51 | 5.51 % TS. |
| C (b.s.) | `feedstock.overrides.C_pct` | Artículo: SI-1 | 56.11 | 56.11 % TS (biogénico; fósil 0). |
| H (b.s.) | `feedstock.overrides.H_pct` | Artículo: SI-1 | 7.39 | 7.39 % TS. |
| O (b.s.) | `feedstock.overrides.O_pct` | Supuesto de CIRCULA | 30.2151 | El SI da 32.2552 % TS, pero C + H + N + O + S + cenizas = 102.04 %, fuera del ±2 que acepta el validador (y el balance de masa del modelo no cierra). Se usa el O por diferencia (100 − C − H − N − S − cenizas = 30.2151 %), como hace CIRCULA cuando el O no se informa. El efecto es pequeño (HHV, rendimiento y DQO del líquido: el HHV y el rendimiento no cambian; la DQO teórica cambia 3 %). |
| N (b.s.) | `feedstock.overrides.N_pct` | Artículo: SI-1 | 0.7506 | 0.7506 % TS. |
| S (b.s.) | `feedstock.overrides.S_pct` | Artículo: SI-1 | 0.0243 | 0.0243 % TS. |
| HHV del residuo (b.s.) | `feedstock.overrides.HHV_MJ_kg` | Artículo: SI-1 | 24.81 | «Energy» 24.81 MJ/kg TS. El SI no dice si es HHV o LHV; se usa como HHV b.s. porque coincide con Channiwala y Parikh (24.84 MJ/kg con el O publicado; 25.05 con el O por diferencia): diferencia de 0.1 % (1 %). |
| Materia volátil (b.s.) | `feedstock.overrides.VM_pct` | Supuesto de CIRCULA | 75.0 | El SI no da el análisis próximo: los sólidos volátiles (VS 94.49 % TS) son VM + carbono fijo, no VM. Supuesto: VM 75 % (reparto parecido al del orujo de Mendecka). Ningún cálculo del modelo la usa. |
| Carbono fijo (b.s.) | `feedstock.overrides.FC_pct` | Supuesto de CIRCULA | 19.49 | Por cierre con VS = 94.49 % TS: FC = 94.49 − 75 = 19.49 %. Ningún cálculo del modelo la usa. |
| Densidad aparente | `feedstock.overrides.bulk_density_kg_m3` | Supuesto de CIRCULA | 300.0 | No reportada; no la usa ningún cálculo del modelo. |
| Temperatura HTC | `process.bounds.T_htc_C` | Artículo: Tabla 2, p. 2641; SI-2 | [225, 225] | Escenario T.3.225; punto fijo (sin optimización). |
| Tiempo de residencia HTC | `process.bounds.t_htc_min` | Artículo: SI-2 | [120, 120] | 2 h (120 min) en los experimentos de los tres escenarios (Tabla SI-2 y nota de la Tabla SI-3). Fuera del 30-60 min habitual de CIRCULA, pero el modelo depende de la severidad: log R₀ = 5.76 (225 °C, 120 min), dentro del dominio de calibración (3.83-6.19, de 180 °C/30 min a 250 °C/60 min). El formulario permite hasta 480 min. |
| Razón agua/biomasa seca | `process.bounds.water_ratio` | Supuesto de CIRCULA | [3, 3] | El SI no da la relación agua/sólido ni el volumen del líquido; supuesto: el mínimo de CIRCULA (3, suspensión ≤ 25 % de sólidos; incluye la humedad del residuo, 2.33). Afecta a la concentración del líquido (DQO y COT), no a las demás métricas. |
| Recuperación de calor ε | `process.bounds.heat_recovery` | Supuesto de CIRCULA | [0, 0] | El artículo no declara recuperación de calor en el reactor HTC; supuesto ε = 0. El 56 % de la Tabla 3 (p. 2641) es la eficiencia de recuperación de calor del incinerador de biorresiduos (análisis SA3), no de un intercambiador del HTC, y no se usa. |
| Recirculación de agua r | `process.bounds.water_recycle` | Supuesto de CIRCULA | [0, 0] | No reportada; sin recirculación. |
| Eficiencia de tratamiento η_tr | `process.bounds.eta_tr` | Artículo: p. 2644; SI 1.2 (T.3) | [0, 0] | El líquido de HTC se descarga sin tratar a agua superficial (η_tr = 0). |
| Alimentación de residuo | `process.feed_kg_h` | Artículo: p. 2637 | 1000 | Unidad funcional de 1 kg de TPOMW fresco = «1 t wet» en CIRCULA con las métricas por kg. |
| Unidad funcional | `process.functional_unit` | Artículo: p. 2637 | 1 t wet | 1 kg de TPOMW fresco, sin recolección ni transporte. |
| Horas de operación anuales | `process.operating_h_y` | Supuesto de CIRCULA | 7920 | No reportadas; no afecta a las métricas comparadas. |
| Razón de equivalencia | `process.fixed.ER` | Supuesto de CIRCULA | 0.3 | No aplica: el hidrochar se incinera en el artículo; CIRCULA lo gasifica. |
| Fuente de calor externo | `process.fixed.external_heat_source` | Supuesto de CIRCULA | natural_gas | No reportada en lo consultado; supuesto de gas natural. |
| Integración del calor del vapor propio | `process.fixed.heat_integration` | Supuesto de CIRCULA | none | Sin integración (calor externo): el vapor de la gasificación no existe en el artículo. |
| Crédito de vapor exportado | `process.fixed.steam_credit` | Supuesto de CIRCULA | False | El artículo acredita electricidad y calor del hidrochar incinerado (carbón y gas natural evitados); CIRCULA no lo replica. |
| Matriz eléctrica | `lca.grid` | Artículo: p. 2637 | ES | España; el factor de red (0.17 kg CO2-eq/kWh) es INDICATIVO, con fuente pendiente (el SI no cuantifica los factores de la red de España). |
| Distancia de transporte | `lca.transport_km` | Artículo: p. 2637 | 0 | La unidad funcional excluye recolección y transporte. |

### Diferencias de alcance

- El hidrochar se incinera en el artículo con crédito de electricidad (carbón evitado) y calor (gas natural evitado), frente a la gasificación con vapor de CIRCULA: se comparan magnitudes de la etapa HTC (calor, electricidad), propiedades del hidrochar y del líquido y la jerarquía de etapas, no los créditos ni el balance total.
- El residuo ya NO es un proxy: es la caracterización del TPOMW del material suplementario (SI-1: agua 70 %, cenizas 5.51 % TS, C, H, N, S). Supuestos de CIRCULA sobre ella: O por diferencia (30.2151 %), porque el O del SI (32.2552) hace que C+H+N+O+S+cenizas sume 102.04 % y el validador lo rechaza; VM y FC (el SI solo da VS = 94.49 % TS = VM + FC), que ningún cálculo usa; el «Energy» de 24.81 MJ/kg TS se toma como HHV b.s. (Channiwala y Parikh da 24.84 con el O publicado, 0.1 % de diferencia).
- Tiempo de residencia: 2 h (SI-2), no 60 min. Está fuera del 30-60 min habitual, pero el modelo depende de la severidad: log R₀ = 5.76, dentro del dominio de calibración (3.83-6.19). La razón agua/sólido NO está en el SI (supuesto: el mínimo de CIRCULA, 3), por lo que la DQO y el COT del líquido, que dependen de ella, solo son de orden de magnitud. No se declara recuperación de calor en el reactor HTC (ε = 0); el 56 % de la Tabla 3 es la eficiencia del incinerador. El efluente se descarga sin tratar (η_tr = 0, p. 2644).
- HHV del hidrochar (27.87 MJ/kg b.s. a 225 °C): el SI dice «heating value» sin indicar HHV o LHV; se toma como HHV con la reserva de que, si fuera LHV, el HHV sería ≈ 1.8 MJ/kg mayor. La humedad tras el drenaje (55.13 %) es por gravedad, no por prensado: no es equivalente a la torta de CIRCULA. Los rendimientos de la Tabla SI-2 (sólido 3.7 %, líquido 54.4 %, gas 7 % a 225 °C) NO se usan: no suman 100, su base no está declarada y el rendimiento sólido es incoherente con los rendimientos típicos del hidrochar (dato no utilizable).
- GWP neto de T.3.225: −0.123 kg CO2-eq/kg (SI-5). Incluye el crédito de la incineración del hidrochar (carbón y gas evitados), que CIRCULA no calcula con steam_credit = false, y su signo es distinto del de CIRCULA (que suma emisiones): no se añade como fila. La ecotoxicidad neta (0.203 CTUe/kg) sí se añade como fila informativa (el crédito apenas la afecta; la domina el líquido).
- Las dos métricas de jerarquía son informativas (no equivalentes): el 99 % de la ecotoxicidad del artículo es por metales (Zn y Cu), no modelados por CIRCULA; y en T.3 el artículo no dice que la energía domine el GWP (la electricidad del HTC es 8.3 % y el calor lo cubre sobre todo el incinerador, p. 2646), de modo que la dominancia de la energía es un resultado de CIRCULA con su supuesto de gas natural.
- Calibración: el HHV del hidrochar se compara con un residuo que no entró en la calibración de d₁ (que usó el digestato de Urbanowska y el orujo de Mendecka, a 260 °C), aunque Mendecka es también orujo de oliva; el calor y la electricidad por kg no dependen de d₁.
- Unidad funcional: 1 kg de TPOMW fresco, sin recolección ni transporte; en CIRCULA es «1 t wet» con las métricas divididas entre 1000 (por kg). La red de España (0.17 kg CO2-eq/kWh) es indicativa, con fuente pendiente.
- Tolerancia: 2.5 en el caso (se mantiene; no se ajusta a los resultados). Filas con tolerancia propia: electricidad (3, la cota declarada para el modelo de equipos auxiliares) y HHV (1.15, la del validador). Las cifras del SI se contrastaron con el original (docx); las del artículo principal, según ENTRENAMIENTO.md §5.

### Qué se compara y resultado

Un solo punto de operación (225 °C, **120 min**, agua mínima de CIRCULA, ε = 0, sin tratamiento). Las magnitudes se comparan por kg de TPOMW fresco (unidad funcional «1 t wet» con las métricas divididas entre 1000). Las filas informativas (no equivalentes) no entran en el recuento de métricas comparables. **Sobre ε:** el 56 % de la Tabla 3 de Benavente es la eficiencia del incinerador, no de un intercambiador del HTC, por eso ε = 0. **Sobre el residuo:** ya no es el proxy de Mendecka; el caso no depende de ese estudio (salvo por el supuesto de reparto VM/FC, que no se usa).

**Resultado con las cifras reales** (`python run_cli.py --caso benavente2017`): CIRCULA cumple el criterio en 2 de 3 métricas comparables (y en 6 de 10 contando las no equivalentes) respecto de Benavente et al. (2017); criterio: razón CIRCULA/publicado dentro de un factor 2.5 en las métricas de magnitud y cumplimiento del umbral o del orden de etapas en las de jerarquía. Las filas que no cumplen se informan tal cual: la electricidad del HTC (razón 0.30, por debajo de 1/3, antes 0.35 con el residuo proxy y al borde), la DQO y el COT del líquido (razones 3.4 y 2.7; dependen de la razón agua/sólido, que el SI no da) y la ecotoxicidad neta (razón 74: método y mecanismo distintos, metales Zn y Cu).

| Métrica | Punto | CIRCULA | Publicado | Unidad | Razón | Veredicto | Página |
|---|---|---|---|---|---|---|---|
| Calor consumido (HTC + secado) | base | 1.353 | 2.01 | MJ/kg | 0.673 | ✓ | Tabla 4, p. 2642 |
| Calor consumido (solo la etapa HTC) (no equivalente) | base | 0.9576 | 2.01 | MJ/kg | 0.476 | ✓ | Tabla 4, p. 2642 |
| Electricidad consumida (HTC) | base | 0.009002 | 0.03 | kWh/kg | 0.3 | ✗ | Tabla 4, p. 2642 |
| HHV del hidrochar a 225 °C (b.s.) | base | 30.24 | 27.87 | MJ/kg | 1.09 | ✓ | SI-2 (Tabla SI-2) |
| Humedad del hidrochar tras drenaje (225 °C) (no equivalente) | base | 49.77 | 55.13 | % | 0.903 | ✓ | SI-2 (Tabla SI-2) |
| DQO del líquido (225 °C) (no equivalente) | base | 3e+05 | 88495 | mg/L | 3.39 | ✗ | SI-2 (Tabla SI-2; datos no publicados) |
| COT del líquido (225 °C) (no equivalente) | base | 9.04e+04 | 33144 | mg C/L | 2.73 | ✗ | SI-2 (Tabla SI-2; datos no publicados) |
| Ecotoxicidad de agua dulce neta (T.3.225) (no equivalente) | base | 15.09 | 0.203 | CTUe/kg | 74.3 | ✗ | SI-5 (Tabla SI-5) |
| Fracción de la ecotoxicidad por la descarga líquida (99 %, por metales Zn y Cu) (no equivalente) | base | 0.9991 | 0.99 | fraction | — | ✓ | p. 2644 |
| Energía (HTC + secado) como etapa dominante del GWP (no equivalente) | base | 1 | 1 | rank (1 = largest) | — | ✓ | p. 2644 |

- **Calor consumido (HTC + secado)**: Comparable con reservas: el artículo no declara si los 2.01 MJ/kg incluyen el secado del hidrochar; se compara con el calor neto de CIRCULA para HTC + secado de la torta (la fila siguiente da la otra interpretación). El modelo de calor es distinto (CIRCULA no incluye pre-calentamiento ni pérdidas de planta del artículo).
- **Calor consumido (solo la etapa HTC)**: Cota inferior: el artículo no declara si los 2.01 MJ/kg incluyen el secado; si fueran solo del reactor, CIRCULA los subestimaría. Se informa para mostrar el rango de interpretaciones.
- **Electricidad consumida (HTC)**: Comparable con reservas: bombeo de alta presión + equipos auxiliares de CIRCULA (sin el soplante del gasificador ni el calor eléctrico). Esta fila usa una tolerancia propia de 3 (la del caso es 2.5) porque CIRCULA/publicado = 0.30 queda por DEBAJO del límite de 2.5 (0.4) y también del de 3 (1/3 = 0.333): no cumple con ninguna de las dos. Se mantiene el criterio de 3 como la cota más tolerante declarada de antemano para el modelo de equipos auxiliares y se informa el fallo tal cual: CIRCULA subestima la electricidad del HTC del artículo (que incluye equipos de planta que CIRCULA no modela).
- **HHV del hidrochar a 225 °C (b.s.)**: Comparable con reservas: el SI da «heating value (MJ/kg d.b.)» sin indicar HHV o LHV; se toma como HHV (si fuera LHV, el HHV sería ≈ 1.8 MJ/kg mayor). CIRCULA da el HHV b.s. con las cenizas que retiene (a_ret = 0.5: 5.5 % frente al 2.26 % publicado), por lo que el valor directo es un poco menor que el de las cenizas publicadas (31.4 MJ/kg, VALIDACION.md §1.2). Tolerancia propia de 1.15: es la que usa el validador para el HHV (15 %). El residuo no es el de la calibración de d₁ (Urbanowska y Mendecka), pero Mendecka es también orujo de oliva.
- **Humedad del hidrochar tras drenaje (225 °C)**: No equivalente (informativa): el artículo drena por gravedad y CIRCULA modela la torta tras el filtrado/prensado a partir de la severidad (Funke y Ziegler, 2010).
- **DQO del líquido (225 °C)**: No equivalente (informativa): CIRCULA da la DQO teórica de los orgánicos disueltos, y su concentración depende de la razón agua/sólido, que el SI no da (supuesto: 3, la más concentrada). La comparabilidad es de orden de magnitud: la concentración de CIRCULA escala con el inverso del agua de filtrado.
- **COT del líquido (225 °C)**: No equivalente (informativa): C de los orgánicos disueltos del líquido de CIRCULA frente al COT medido; misma reserva sobre la razón agua/sólido (supuesto: 3, el SI no la da) y sobre el drenaje por gravedad.
- **Ecotoxicidad de agua dulce neta (T.3.225)**: No equivalente (informativa): el valor del artículo incluye la incineración del hidrochar con crédito de carbón y gas natural evitados (su efecto es mínimo en T.3, ~ −0.004 CTUe/kg en T.1), y lo domina la descarga del líquido por los metales Zn y Cu (99 %, p. 2644), que CIRCULA no modela; CIRCULA caracteriza los orgánicos del efluente con USEtox (TRACI 2.2) y la electricidad y el gas con factores indicativos. El resultado de CIRCULA difiere en más de un orden de magnitud del publicado; no hay comparación estricta posible (método y mecanismo distintos), y se informa tal cual.
- **Fracción de la ecotoxicidad por la descarga líquida (99 %, por metales Zn y Cu)**: Coincide en magnitud, mecanismo distinto: el 99 % del artículo es por los metales Zn y Cu del líquido, que CIRCULA no modela; CIRCULA caracteriza los orgánicos del efluente con USEtox (TRACI 2.2) y la electricidad y el gas con factores indicativos. No es una comparación estricta (informativa). Detalle: participación 0.9991 frente al umbral 0.99.
- **Energía (HTC + secado) como etapa dominante del GWP**: No equivalente (informativa): el artículo NO afirma que en T.3 la energía domine el GWP (eso es de T.1/T.2); en T.3 la electricidad del HTC es 8.3 % del GWP y el calor lo cubre sobre todo el incinerador de biorresiduos, con gas natural solo para el déficit (p. 2646). Es un resultado de CIRCULA bajo su supuesto de calor externo por gas natural, sin veredicto frente a lo publicado; se excluyen el transporte y los créditos. Detalle: htc+drying: 98.3 % de las etapas de proceso; la siguiente es gasification (1.7 %).

**Cifras de lo no usado o no incorporado:** GWP neto de T.3.225 (−0.123 kg CO2-eq/kg, SI-5) solo en notas (incluye el crédito de la incineración y el signo difiere); rendimientos de la Tabla SI-2 (sólido 3.7 %, líquido 54.4 %, gas 7 %): base no declarada, no suman 100 e incoherentes con rendimientos típicos del hidrochar, no utilizables. El HHV del hidrochar a 200 y 250 °C se evalúa en [VALIDACION.md](VALIDACION.md) §1.2 (verificación 1), no en el caso.


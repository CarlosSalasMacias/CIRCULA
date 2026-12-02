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
- **Descripción:** Mezcla de biomasa (88.62 % biomasa, 6.06 % agua y 5.32 % cenizas en la corriente de entrada, Tabla 1) valorizada por carbonización hidrotermal (HTC) seguida de gasificación, a escala de planta de 300 kg/h con 300 km de transporte. El artículo es un modelo lineal (LP) en Aspen HYSYS con optimización costo–GWP y ACV TRACI; todos sus resultados son por hora de operación. La región no se declara en los parámetros cargados (los costos están en USD).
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
| Fuente de calor externo | `process.fixed.external_heat_source` | El artículo solo da un precio por kWh (p. 8); CIRCULA supone calor eléctrico. |
| Crédito de vapor exportado | `process.fixed.steam_credit` | El artículo no acredita vapor. |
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

### Diferencias de alcance

- El artículo es un modelo lineal (LP) en Aspen HYSYS; CIRCULA usa correlaciones no lineales abiertas.
- El costo del artículo solo incluye OPEX (transporte, agua, aire, energía y bombeo); CIRCULA calcula además residuo, reactivos, cenizas, mano de obra, mantenimiento y CAPEX anualizado, de modo que su LCC total no es comparable con el costo publicado.
- El artículo no publica las ecuaciones de balance ni la caracterización elemental de la mezcla; la composición elemental y los coeficientes de rendimiento de CIRCULA son supuestos.
- El TRACI del ACV del artículo no indica el factor de red de las categorías distintas del GWP; los de CIRCULA son valores indicativos.

### Qué se compara

- **Costo (solo OPEX) del compromiso** (OPEX_equiv_h, punto `compromise`): Comparable: el artículo solo incluye OPEX (transporte, agua, aire, energía y bombeo); CIRCULA se compara con transporte + agua + electricidad + calor externo.
- **Costo del compromiso frente al LCC total de CIRCULA** (LCC_h, punto `compromise`): No comparable término a término: el LCC de CIRCULA añade residuo, reactivos, cenizas, mano de obra, mantenimiento y CAPEX anualizado, que el artículo no incluye.
- **GWP del compromiso** (GWP_h, punto `compromise`): Comparable en definición (TRACI, cuna a puerta); la red eléctrica se interpreta a partir de 2.05e-4 kg CO2-eq/kJ (p. 8).
- **GWP total del proceso** (GWP_h, punto `compromise`): El artículo no indica a qué punto del frente corresponde este valor; se compara con el compromiso de CIRCULA.
- **GWP de la etapa E2** (GWP_h@htc, punto `compromise`): Correspondencia supuesta: E2 se asocia a la etapa HTC (calor + electricidad) de CIRCULA; las etapas del artículo no coinciden una a una con las de CIRCULA.
- **Acidificación** (AP_h, punto `compromise`): El TRACI del artículo no indica el factor de red de esta categoría; el de CIRCULA es un supuesto.
- **Eutrofización** (EP_h, punto `compromise`): El TRACI del artículo no indica el factor de red de esta categoría; el de CIRCULA es un supuesto.
- **Agotamiento del ozono** (ODP_h, punto `compromise`): El TRACI del artículo no indica el factor de red de esta categoría; el de CIRCULA es un supuesto.
- **Material particulado (efectos respiratorios)** (PM_h, punto `compromise`): El TRACI del artículo no indica el factor de red de esta categoría; el de CIRCULA es un supuesto.
- **Formación de smog** (SMOG_h, punto `compromise`): El TRACI del artículo no indica el factor de red de esta categoría; el de CIRCULA es un supuesto.
- **Ecotoxicidad de la purga** (ECOTOX_h@effluent_emissions, punto `compromise`): CIRCULA caracteriza los orgánicos residuales con una especiación supuesta (ácido acético, furfural, fenol) y USEtox de TRACI 2.2; la composición de la purga del artículo no se publica.
- **Ecotoxicidad de los gases** (ECOTOX_h@gasification, punto `compromise`): La etapa «gasificación y combustión» de CIRCULA incluye además la electricidad del soplante, las cenizas y su transporte; solo las emisiones al aire son equivalentes.

Las claves `circula_output` salen de las mismas variables que el resto de resultados (`pipeline.point_outputs`).
El artículo no indica la etapa del ACV que corresponde a cada una de las suyas (E2 en particular); las
correspondencias con las etapas de CIRCULA son supuestos del caso y están declaradas en cada fila.

### Resultados de la comparación

Configuración del caso sin cambios (semilla 42, población 40, 40 generaciones, 500 simulaciones Monte Carlo),
compromiso TOPSIS. Resultado: CIRCULA queda dentro de un factor 2 en 2 de 11 métricas comparables (y en 2 de 12 contando las no equivalentes) respecto de Leiva-González et al. (2025).

| Métrica (por hora) | CIRCULA | Publicado | Unidad | Razón | Dentro de ×2 | Página |
|---|---|---|---|---|---|---|
| Costo (solo OPEX) del compromiso | 34.5 | 167 | USD/h | 0.207 | ✗ | p. 15, ec. 4 |
| Costo del compromiso frente al LCC total de CIRCULA | 83.5 | 167 | USD/h | 0.5 | ✗ | p. 15, ec. 4 |
| GWP del compromiso | 57.6 | 179 | kg CO2-eq/h | 0.322 | ✗ | p. 15, ec. 5 |
| GWP total del proceso | 57.6 | 182 | kg CO2-eq/h | 0.316 | ✗ | p. 10 |
| GWP de la etapa E2 | 5.78 | 152 | kg CO2-eq/h | 0.038 | ✗ | p. 10 |
| Acidificación | 0.748 | 0.27 | kg SO2-eq/h | 2.77 | ✗ | p. 11 |
| Eutrofización | 0.646 | 0.0391 | kg N-eq/h | 16.5 | ✗ | p. 11 |
| Agotamiento del ozono | 1.13e-06 | 1.1e-08 | kg CFC-11-eq/h | 102 | ✗ | p. 11 |
| Material particulado (efectos respiratorios) | 0.124 | 0.0592 | kg PM2.5-eq/h | 2.09 | ✗ | p. 12 |
| Formación de smog | 17.9 | 12.8 | kg O3-eq/h | 1.4 | ✓ | p. 12 |
| Ecotoxicidad de la purga | 3.16e+03 | 114 | CTUe/h | 27.7 | ✗ | p. 12 |
| Ecotoxicidad de los gases | 15.3 | 21.1 | CTUe/h | 0.723 | ✓ | p. 12 |

Lectura:

- El OPEX equivalente de CIRCULA (transporte + agua + electricidad + calor externo) es 0.21 veces el costo publicado
  y el GWP del compromiso 0.32 veces el publicado: ambos quedan fuera del factor 2. En el caso base (punto medio de los
  rangos) CIRCULA queda dentro de un factor 3 en LCC total y GWP (`tests/test_benchmark.py`), pero el compromiso
  TOPSIS elige la temperatura mínima del rango (180 °C), de menor costo y GWP.
- Acidificación, eutrofización, ODP y ecotoxicidad de la purga quedan muy por encima: dependen de factores de red
  y de la especiación del efluente que el artículo no publica (supuestos de CIRCULA).
- Las cifras de esta tabla dependen de los supuestos listados arriba; cambiar uno exige revisar la comparación.
  Si el usuario modifica la configuración tras cargar el caso, la interfaz y el borrador lo declaran («modificada por
  el usuario») y no presentan la comparación como validación.

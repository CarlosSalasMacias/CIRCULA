"""Casos de validación frente a estudios publicados.

Un caso es SOLO DATOS: para añadir otro basta con agregar una entrada a ``CASES`` (plantilla en
docs/CASOS.md y en el README); no hay que tocar la interfaz, el pipeline ni el borrador.

Campos obligatorios de cada caso (``REQUIRED_FIELDS``; los comprueba tests/test_casos.py):

  title, short, citation (APA 7), doi, description (es, 2-3 frases), config, provenance, reported,
  scope_notes, tolerance, verified.
  Opcionales: ``feedstock_def`` y ``grid_def`` (residuo y red eléctrica propios del caso; ``catalog`` los
  registra para que ``config.feedstock.id`` y ``config.lca.grid`` puedan nombrarlos).

``provenance``: una entrada por parámetro cargado: {key, label, origin, source, note}.
  * key     ruta de la configuración con puntos (p. ej. ``process.feed_kg_h``); para propiedades del residuo y
            de la red, ``feedstock.overrides.<prop>`` y ``lca.grid_overrides.<prop>``.
  * origin  ``"article"`` (el artículo lo reporta; ``source`` = página o tabla) o ``"assumption"`` (supuesto de
            CIRCULA porque el artículo no lo reporta; ``note`` explica cuál).
``reported``: resultados publicados que se comparan: {key, label, value, unit, basis, page, circula_output,
  point, equivalence, like_for_like}. ``circula_output`` es una de estas claves, calculadas por
  ``pipeline.point_outputs`` con las mismas variables que el resto de resultados:
  ``LCC_h`` (costo total, USD/h), ``OPEX_equiv_h`` (transporte + agua + electricidad + calor externo, USD/h),
  ``<CAT>_h`` (impacto total por hora, CAT en GWP, AP, EP, ODP, PM, SMOG, ECOTOX) y ``<CAT>_h@<etapa>``
  (impacto por hora de una etapa: transport, htc, drying, gasification, effluent_treatment,
  effluent_emissions, steam_credit). ``point`` es ``compromise`` (solución TOPSIS), ``base`` (punto medio de los
  rangos), ``min_f1`` (mínimo LCC) o ``min_f2`` (mínimo del segundo objetivo). ``like_for_like`` (opcional,
  por defecto true) es false cuando las definiciones no son equivalentes: la fila se informa, pero no entra en
  el recuento principal del veredicto.
``tolerance``: factor del veredicto (CIRCULA/publicado entre 1/f y f). ``verified``: true si los valores del
  artículo se contrastaron con el PDF.
"""
from __future__ import annotations

import copy

REQUIRED_FIELDS = ("title", "short", "citation", "doi", "description", "config", "provenance", "reported",
                   "scope_notes", "tolerance", "verified")
REQUIRED_REPORTED = ("key", "label", "value", "unit", "basis", "page", "circula_output", "point", "equivalence")
REQUIRED_PROVENANCE = ("key", "label", "origin")
POINTS = ("compromise", "base", "min_f1", "min_f2")
# Claves de configuración que NO cambian el modelo (cómputo, semilla y metadatos): no cuentan como «modificación»
# cuando el servidor comprueba si la configuración coincide con la del caso.
NON_MODEL_KEYS = ("optimization.pop", "optimization.gens", "optimization.seed", "optimization.convergence_seeds",
                  "uncertainty.n_mc", "uncertainty.default_pm", "uncertainty.pm", "meta")

_A = "article"
_S = "assumption"
_LEIVA = "Leiva-González et al. (2025)"
_PEND = "PENDIENTE: verificar"

CASES = {
    "leiva2025": {
        "title": "Optimización multiobjetivo con ACV para la valorización de biomasa por carbonización "
                 "hidrotermal y gasificación",
        "short": "Leiva-González et al. (2025)",
        "citation": ("Leiva-González, J., Araya, C., Palacios, J., Vargas, S., Cubillos, F., Diaz-Robles, L., & "
                     "Vallejo, F. (2025). Multi-objective optimization using life cycle assessment for biomass "
                     "utilization in hydrothermal carbonization and gasification. *Clean Energy Science and "
                     "Technology, 3*(4), Article 493. https://doi.org/10.18686/cest493"),
        "doi": "10.18686/cest493",
        "description": (
            "Mezcla de biomasa (88.62 % biomasa, 6.06 % agua y 5.32 % cenizas en la corriente de entrada, "
            "Tabla 1) valorizada por carbonización hidrotermal (HTC) seguida de gasificación, a escala de planta "
            "de 300 kg/h con 300 km de transporte. El artículo es un modelo lineal (LP) en Aspen HYSYS con "
            "optimización costo–GWP y ACV TRACI; todos sus resultados son por hora de operación. Región: Chile "
            "(red eléctrica con 70 % de origen fósil, p. 14; costos en USD)."),
        "feedstock_def": {
            "id": "benchmark_mix",
            "name": "Mezcla de referencia (Leiva-González et al., 2025)",
            "name_en": "Reference mixture (Leiva-González et al., 2025)",
            "props": {"moisture_pct": 6.06, "VM_pct": 76.0, "FC_pct": 18.34, "ash_pct": 5.66, "C_pct": 47.0,
                      "H_pct": 6.0, "O_pct": 40.79, "N_pct": 0.5, "S_pct": 0.05, "HHV_MJ_kg": None,
                      "bulk_density_kg_m3": 200.0},
            "source": ("Leiva-González et al. (2025), Tabla 1: 5.32 % de cenizas como fracción de la corriente de "
                       "entrada (equivale a 5.66 % en base seca, calculado por CIRCULA). El 6.06 % lo describe el "
                       "artículo como agua de proceso; usarlo como humedad del residuo es una interpretación de "
                       "CIRCULA. El resto de la composición NO está reportado: es SUPUESTA (mezcla lignocelulósica "
                       f"típica). {_PEND}")},
        "grid_def": {
            "id": "benchmark",
            "name": "Referencia (Leiva-González et al., 2025)",
            "props": {"GWP_kgCO2eq_kWh": 0.738, "AP_kgSO2eq_kWh": 2.6e-3, "EP_kgNeq_kWh": 2.9e-4,
                      "SMOG_kgO3eq_kWh": 4.4e-2, "PM_kgPM25eq_kWh": 3.0e-4, "ECOTOX_CTUe_kWh": 1.8,
                      "ODP_kgCFC11eq_kWh": 1.5e-8},
            "verified_props": ["GWP_kgCO2eq_kWh"],
            "source": ("GWP: 2.05e-4 kg CO2-eq/kJ = 0.738 kg CO2-eq/kWh; el artículo lo presenta como «contribución "
                       "a la energía requerida» (Leiva-González et al., 2025, p. 8) y CIRCULA lo interpreta como "
                       f"factor de red. Las demás categorías son indicativas (no reportadas). {_PEND}")},
        "config": {
            "config_version": 1,
            "feedstock": {"id": "benchmark_mix", "overrides": {}},
            "process": {
                "functional_unit": "1 h", "feed_kg_h": 300, "operating_h_y": 7920,
                "bounds": {"T_htc_C": [180, 250], "t_htc_min": [30, 60], "water_ratio": [5, 10],
                           "heat_recovery": [0, 0], "water_recycle": [0, 0], "eta_tr": [0.8, 0.8]},
                "fixed": {"ER": 0.3, "external_heat_source": "electricity", "steam_credit": False,
                          "heat_integration": "none"}},
            "lca": {"grid": "benchmark", "grid_overrides": {}, "transport_km": 300},
            "lcca": {"electricity_USD_kWh": 0.21, "transport_USD_tkm": 0.2, "transport_fixed_USD_t": 4.29,
                     "water_USD_m3": 1.45},
            "optimization": {"objective2": "GWP", "pop": 40, "gens": 40, "seed": 42, "topsis_w_lcc": 0.5},
            "uncertainty": {"n_mc": 500, "default_pm": 0.15, "pm": {}},
            "meta": {"title": "CIRCULA: caso equivalente a Leiva-González et al. (2025); sin recuperación de calor "
                              "(ε = 0) ni recirculación", "authors": "", "affiliation": "", "location": "",
                     "dpi": 300}},
        "provenance": [
            # --- residuo ---
            {"key": "feedstock.id", "label": "Residuo", "origin": _A, "source": "Tabla 1, p. 4",
             "note": "Mezcla de la corriente de entrada (88.62 % biomasa, 6.06 % H2O, 5.32 % cenizas)."},
            {"key": "feedstock.overrides.ash_pct", "label": "Cenizas (b.s.)", "origin": _A, "source": "Tabla 1, p. 4",
             "note": "5.32 % de la corriente de entrada = 5.66 % en base seca (conversión de CIRCULA)."},
            {"key": "feedstock.overrides.moisture_pct", "label": "Humedad (b.h.)", "origin": _A,
             "source": "Tabla 1, p. 4",
             "note": "6.06 % de H2O de la corriente de entrada; tratarlo como humedad del residuo es una "
                     "interpretación de CIRCULA."},
            {"key": "feedstock.overrides.VM_pct", "label": "Materia volátil (b.s.)", "origin": _S,
             "note": "No reportada; mezcla lignocelulósica típica."},
            {"key": "feedstock.overrides.FC_pct", "label": "Carbono fijo (b.s.)", "origin": _S,
             "note": "No reportado; por cierre VM + FC + cenizas = 100."},
            {"key": "feedstock.overrides.C_pct", "label": "C (b.s.)", "origin": _S,
             "note": "El artículo no publica la caracterización elemental."},
            {"key": "feedstock.overrides.H_pct", "label": "H (b.s.)", "origin": _S,
             "note": "El artículo no publica la caracterización elemental."},
            {"key": "feedstock.overrides.O_pct", "label": "O (b.s.)", "origin": _S,
             "note": "El artículo no publica la caracterización elemental."},
            {"key": "feedstock.overrides.N_pct", "label": "N (b.s.)", "origin": _S,
             "note": "El artículo no publica la caracterización elemental."},
            {"key": "feedstock.overrides.S_pct", "label": "S (b.s.)", "origin": _S,
             "note": "El artículo no publica la caracterización elemental."},
            {"key": "feedstock.overrides.bulk_density_kg_m3", "label": "Densidad aparente", "origin": _S,
             "note": "No reportada."},
            # --- proceso ---
            {"key": "process.feed_kg_h", "label": "Alimentación de residuo", "origin": _A, "source": "p. 4"},
            {"key": "process.functional_unit", "label": "Unidad funcional", "origin": _S,
             "note": "El artículo reporta sus resultados por hora de operación (pp. 10-15); CIRCULA usa «1 h» para "
                     "compararlos."},
            {"key": "process.operating_h_y", "label": "Horas de operación anuales", "origin": _S,
             "note": "No reportadas; solo afectan a la anualización de mano de obra y CAPEX."},
            {"key": "process.bounds.T_htc_C", "label": "Temperatura HTC (rango)", "origin": _A, "source": "p. 4"},
            {"key": "process.bounds.t_htc_min", "label": "Tiempo de residencia HTC (rango)", "origin": _A,
             "source": "p. 18"},
            {"key": "process.bounds.water_ratio", "label": "Razón agua/biomasa seca (rango)", "origin": _A,
             "source": "p. 18",
             "note": "Razón biomasa:agua de 0.1 a 0.2, es decir, 5 a 10 kg de agua por kg de biomasa."},
            {"key": "process.bounds.heat_recovery", "label": "Recuperación de calor ε (rango)", "origin": _S,
             "note": "El artículo no modela recuperación de calor; se fija en 0 para no añadir mejoras ausentes."},
            {"key": "process.bounds.water_recycle", "label": "Recirculación de agua r (rango)", "origin": _S,
             "note": "El artículo no modela recirculación; se fija en 0."},
            {"key": "process.bounds.eta_tr", "label": "Eficiencia de tratamiento del efluente (rango)",
             "origin": _S, "note": "No reportada; se fija en 0.8 (variable propia de CIRCULA)."},
            {"key": "process.fixed.ER", "label": "Razón de equivalencia del gasificador", "origin": _S,
             "note": "No reportada."},
            {"key": "process.fixed.external_heat_source", "label": "Fuente de calor externo", "origin": _A,
             "source": "p. 5",
             "note": "Las entradas de energía (electricidad para calentamiento, bombeo y presurización) provienen "
                     "de la matriz eléctrica nacional."},
            {"key": "process.fixed.heat_integration", "label": "Integración del calor del vapor propio",
             "origin": _A, "source": "p. 5, Fig. 1",
             "note": "Las entradas de energía E1-E2 alimentan el Sistema 1 (HTC) y E3-E4 el Sistema 2 "
                     "(gasificación y vapor de alta presión); el vapor (corriente 28) es un producto que sale del "
                     "sistema y no calienta el HTC: heat_integration = none."},
            {"key": "process.fixed.steam_credit", "label": "Crédito de vapor exportado", "origin": _A,
             "source": "p. 5, Fig. 1", "note": "El artículo no acredita el vapor de alta presión."},
            # --- ACV ---
            {"key": "lca.transport_km", "label": "Distancia de transporte", "origin": _A, "source": "p. 7"},
            {"key": "lca.grid", "label": "Matriz eléctrica", "origin": _A, "source": "p. 8",
             "note": "Red «benchmark»: solo su GWP viene del artículo."},
            {"key": "lca.grid_overrides.GWP_kgCO2eq_kWh", "label": "Red: GWP", "origin": _A, "source": "p. 8",
             "note": "2.05e-4 kg CO2-eq/kJ = 0.738 kg CO2-eq/kWh; el artículo lo presenta como contribución a la "
                     "energía requerida y CIRCULA lo interpreta como factor de red."},
            {"key": "lca.grid_overrides.AP_kgSO2eq_kWh", "label": "Red: acidificación", "origin": _S,
             "note": "El TRACI del artículo no indica el factor de red de esta categoría."},
            {"key": "lca.grid_overrides.EP_kgNeq_kWh", "label": "Red: eutrofización", "origin": _S,
             "note": "El TRACI del artículo no indica el factor de red de esta categoría."},
            {"key": "lca.grid_overrides.SMOG_kgO3eq_kWh", "label": "Red: formación de smog", "origin": _S,
             "note": "El TRACI del artículo no indica el factor de red de esta categoría."},
            {"key": "lca.grid_overrides.PM_kgPM25eq_kWh", "label": "Red: material particulado", "origin": _S,
             "note": "El TRACI del artículo no indica el factor de red de esta categoría."},
            {"key": "lca.grid_overrides.ECOTOX_CTUe_kWh", "label": "Red: ecotoxicidad", "origin": _S,
             "note": "El TRACI del artículo no indica el factor de red de esta categoría."},
            {"key": "lca.grid_overrides.ODP_kgCFC11eq_kWh", "label": "Red: agotamiento del ozono", "origin": _S,
             "note": "El TRACI del artículo no indica el factor de red de esta categoría."},
            # --- LCCA ---
            {"key": "lcca.transport_fixed_USD_t", "label": "Transporte: costo fijo", "origin": _A,
             "source": "p. 7; Tabla 2, p. 8"},
            {"key": "lcca.transport_USD_tkm", "label": "Transporte: costo por distancia", "origin": _A,
             "source": "p. 7; Tabla 2, p. 8"},
            {"key": "lcca.water_USD_m3", "label": "Agua", "origin": _A, "source": "p. 7"},
            {"key": "lcca.electricity_USD_kWh", "label": "Electricidad", "origin": _A, "source": "p. 8"},
            {"key": "lcca.biomass_USD_t", "label": "Precio del residuo", "origin": _S,
             "note": "El costo del artículo solo incluye OPEX (transporte, agua, aire, energía y bombeo); "
                     "valor por defecto de CIRCULA."},
            {"key": "lcca.labor_USD_y", "label": "Mano de obra", "origin": _S,
             "note": "No incluida en el costo del artículo; valor por defecto de CIRCULA."},
            {"key": "lcca.ash_disposal_USD_t", "label": "Disposición de cenizas", "origin": _S,
             "note": "No incluida en el costo del artículo; valor por defecto de CIRCULA."},
            {"key": "lcca.reagent_USD_kgCOD", "label": "Reactivos del efluente", "origin": _S,
             "note": "No incluidos en el costo del artículo; valor por defecto de CIRCULA."},
            {"key": "lcca.discount_rate", "label": "Tasa de descuento", "origin": _S,
             "note": "El artículo no incluye CAPEX; valor por defecto de CIRCULA."},
            {"key": "lcca.lifetime_y", "label": "Vida útil", "origin": _S,
             "note": "El artículo no incluye CAPEX; valor por defecto de CIRCULA."},
            # --- optimización e incertidumbre ---
            {"key": "optimization.objective2", "label": "Segundo objetivo", "origin": _A, "source": "p. 15",
             "note": "El artículo minimiza costo y GWP."},
            {"key": "optimization.topsis_w_lcc", "label": "Peso del LCC en TOPSIS", "origin": _S,
             "note": "El método de selección del compromiso del artículo no se replica; CIRCULA usa TOPSIS "
                     "con pesos iguales."},
            {"key": "optimization.pop", "label": "Población NSGA-II", "origin": _S,
             "note": "Ajuste computacional de CIRCULA."},
            {"key": "optimization.gens", "label": "Generaciones NSGA-II", "origin": _S,
             "note": "Ajuste computacional de CIRCULA."},
            {"key": "optimization.seed", "label": "Semilla aleatoria", "origin": _S,
             "note": "Ajuste computacional de CIRCULA."},
            {"key": "uncertainty.n_mc", "label": "Simulaciones Monte Carlo", "origin": _S,
             "note": "El artículo no analiza incertidumbre; ajuste de CIRCULA."},
        ],
        "reported": [
            {"key": "cost_opex_h", "label_en": "OPEX-only cost at the compromise", "label": "Costo (solo OPEX) del compromiso", "value": 167.05, "unit": "USD/h",
             "basis": "por hora", "page": "p. 15, ec. 4", "circula_output": "OPEX_equiv_h", "point": "compromise",
             "equivalence": "Comparable: el artículo solo incluye OPEX (transporte, agua, aire, energía y bombeo); CIRCULA se compara con transporte + agua + electricidad + calor externo (con heat_integration = none, todo el calor es eléctrico)."},
            {"key": "cost_total_h", "label_en": "Compromise cost vs. CIRCULA total LCC", "label": "Costo del compromiso frente al LCC total de CIRCULA",
             "value": 167.05, "unit": "USD/h", "basis": "por hora", "page": "p. 15, ec. 4",
             "circula_output": "LCC_h", "point": "compromise", "like_for_like": False,
             "equivalence": "No comparable término a término: el LCC de CIRCULA añade residuo, reactivos, cenizas, "
                            "mano de obra, mantenimiento y CAPEX anualizado, que el artículo no incluye."},
            {"key": "gwp_compromise_h", "label_en": "GWP at the compromise", "label": "GWP del compromiso", "value": 179.0, "unit": "kg CO2-eq/h",
             "basis": "por hora", "page": "p. 15, ec. 5", "circula_output": "GWP_h", "point": "compromise",
             "equivalence": "Discrepancia (c), diferencia del modelo: el GWP de la red sí viene del artículo (p. 8); la brecha proviene de la demanda eléctrica. CIRCULA calcula el calor del HTC (calentar suspensión de razón agua/biomasa 5-10 hasta T, sin recuperación) y añade secado del hidrochar y tratamiento del efluente, etapas cuyo equivalente el artículo no desglosa."},
            {"key": "gwp_total_h", "label_en": "Total process GWP", "label": "GWP total del proceso", "value": 182.38, "unit": "kg CO2-eq/h",
             "basis": "por hora", "page": "p. 10", "circula_output": "GWP_h", "point": "base",
             "equivalence": "Punto «base» de CIRCULA (punto medio de los rangos = proceso sin optimizar), porque el artículo reporta esta cifra antes de optimizar. Discrepancia (c), diferencia del modelo: el GWP de la red viene del artículo (p. 8); CIRCULA suma HTC, secado y tratamiento del efluente con su propio balance de energía (con una demanda eléctrica mayor que la que implica el artículo)."},
            {"key": "gwp_e2_h", "label_en": "GWP of stage E2", "label": "GWP de la etapa E2", "value": 152.0, "unit": "kg CO2-eq/h",
             "basis": "por hora (83 % del GWP total)", "page": "p. 10", "circula_output": "GWP_h@htc",
             "point": "base",
             "equivalence": "Punto «base» de CIRCULA (punto medio de los rangos = proceso sin optimizar), porque el artículo reporta esta cifra antes de optimizar. E2 (p. 10) es la entrada de energía durante la transformación de la biomasa (Sistema 1, HTC; p. 5, Fig. 1); se compara con la electricidad de calentamiento y operación del HTC de CIRCULA (etapa HTC con heat_integration = none, clave GWP_h@htc; incluye bombeo y equipos auxiliares). Discrepancia (c), diferencia del modelo: la demanda térmica y eléctrica del HTC sale de los balances de CIRCULA, no del LP del artículo."},
            {"key": "ap_h", "label_en": "Acidification", "label": "Acidificación", "value": 0.27, "unit": "kg SO2-eq/h", "basis": "por hora",
             "page": "p. 11", "circula_output": "AP_h", "point": "base",
             "equivalence": "Punto «base» de CIRCULA (punto medio de los rangos = proceso sin optimizar), porque el artículo reporta esta cifra antes de optimizar. Discrepancia (a), factor de segundo plano indicativo no verificado: ~77 % de la AP de CIRCULA es electricidad de la red con un factor AP/kWh inventado (la red «benchmark» solo tiene verificado el GWP); el resto es combustión (SO2, NOx)."},
            {"key": "ep_h", "label_en": "Eutrophication", "label": "Eutrofización", "value": 0.0391, "unit": "kg N-eq/h", "basis": "por hora",
             "page": "p. 11", "circula_output": "EP_h", "point": "base",
             "equivalence": "Punto «base» de CIRCULA (punto medio de los rangos = proceso sin optimizar), porque el artículo reporta esta cifra antes de optimizar. Discrepancia (b), diferencia de alcance: ~80 % de la EP de CIRCULA son las emisiones al agua (N y DQO del efluente) que CIRCULA caracteriza y el artículo no declara; el resto es electricidad con un factor EP/kWh indicativo (a)."},
            {"key": "odp_h", "label_en": "Ozone depletion", "label": "Agotamiento del ozono", "value": 1.10e-8, "unit": "kg CFC-11-eq/h",
             "basis": "por hora", "page": "p. 11", "circula_output": "ODP_h", "point": "base",
             "equivalence": "Punto «base» de CIRCULA (punto medio de los rangos = proceso sin optimizar), porque el artículo reporta esta cifra antes de optimizar. Discrepancia (a), factor de segundo plano indicativo no verificado: ~97 % del ODP de CIRCULA es electricidad de la red con el factor ODP/kWh indicativo de la red «benchmark» (1.5e-8 kg CFC-11-eq/kWh, inventado) y el resto, segundo plano indicativo. Con cualquier demanda eléctrica plausible ese factor ya supera el valor publicado."},
            {"key": "pm_h", "label_en": "Respiratory effects (PM2.5)", "label": "Material particulado (efectos respiratorios)", "value": 0.0592,
             "unit": "kg PM2.5-eq/h", "basis": "por hora", "page": "p. 12", "circula_output": "PM_h",
             "point": "base",
             "equivalence": "Punto «base» de CIRCULA (punto medio de los rangos = proceso sin optimizar), porque el artículo reporta esta cifra antes de optimizar. Discrepancia (a) en su mayor parte: ~71 % del PM de CIRCULA es electricidad con un factor PM/kWh indicativo; el resto es la combustión (factor de emisión de PM2.5 de CIRCULA, 0.02 kg/GJ, supuesto) y la combustión sola ya supera el valor publicado (c)."},
            {"key": "smog_h", "label_en": "Smog formation", "label": "Formación de smog", "value": 12.8, "unit": "kg O3-eq/h",
             "basis": "por hora", "page": "p. 12", "circula_output": "SMOG_h", "point": "base",
             "equivalence": "Punto «base» de CIRCULA (punto medio de los rangos = proceso sin optimizar), porque el artículo reporta esta cifra antes de optimizar. Discrepancia (a) en su mayor parte: ~68 % del smog de CIRCULA es electricidad con un factor smog/kWh indicativo; el resto es combustión y transporte, con factores de segundo plano indicativos."},
            {"key": "ecotox_purge_h", "label_en": "Ecotoxicity of the purge", "label": "Ecotoxicidad de la purga", "value": 114.0, "unit": "CTUe/h",
             "basis": "por hora", "page": "p. 12", "circula_output": "ECOTOX_h@effluent_emissions",
             "point": "base",
             "equivalence": "Punto «base» de CIRCULA (punto medio de los rangos = proceso sin optimizar), porque el artículo reporta esta cifra antes de optimizar. Discrepancia (b), diferencia de alcance: CIRCULA caracteriza los orgánicos del efluente (~19 kg/h tras el tratamiento) con una especiación supuesta (70 % ácido acético, 20 % furfural, 10 % fenol) y USEtox de TRACI 2.2; el artículo no declara la composición de la purga ni sus factores. La especiación es un supuesto de CIRCULA no verificado."},
            {"key": "ecotox_gas_h", "label_en": "Ecotoxicity of the flue gas", "label": "Ecotoxicidad de los gases", "value": 21.1, "unit": "CTUe/h",
             "basis": "por hora", "page": "p. 12", "circula_output": "ECOTOX_h@gasification",
             "point": "base",
             "equivalence": "Punto «base» de CIRCULA (punto medio de los rangos = proceso sin optimizar), porque el artículo reporta esta cifra antes de optimizar. La etapa «gasificación y combustión» de CIRCULA incluye además la electricidad del soplante, las cenizas y su transporte; solo las emisiones al aire son equivalentes."},
        ],
        "scope_notes": [
            "El artículo es un modelo lineal (LP) en Aspen HYSYS; CIRCULA usa correlaciones no lineales abiertas.",
            "El costo del artículo solo incluye OPEX (transporte, agua, aire, energía y bombeo); CIRCULA calcula "
            "además residuo, reactivos, cenizas, mano de obra, mantenimiento y CAPEX anualizado, de modo que su LCC "
            "total no es comparable con el costo publicado.",
            "El artículo no publica las ecuaciones de balance ni la caracterización elemental de la mezcla; la "
            "composición elemental y los coeficientes de rendimiento de CIRCULA son supuestos.",
            "El TRACI del ACV del artículo no indica el factor de red de las categorías distintas del GWP; los de "
            "CIRCULA son valores indicativos.",
        ],
        "tolerance": 2,
        "verified": True,
    },
}


def get_case(case_id):
    if case_id not in CASES:
        raise KeyError(f"Caso de validación desconocido: «{case_id}». Opciones: {', '.join(CASES)}")
    return CASES[case_id]


def config_for(case_id):
    """Copia de la configuración del caso, con ``case_id`` y sin modificar (lista para ``Session.run``)."""
    cfg = copy.deepcopy(get_case(case_id)["config"])
    cfg["case_id"] = case_id
    cfg["case_modified"] = False
    return cfg

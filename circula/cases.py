"""Casos de validación frente a estudios publicados.

Un caso es SOLO DATOS: para añadir otro basta con agregar una entrada a ``CASES`` (plantilla en
docs/CASOS.md y en el README); no hay que tocar la interfaz, el pipeline ni el borrador.

Campos obligatorios de cada caso (``REQUIRED_FIELDS``; los comprueba tests/test_casos.py):

  title, short, citation (APA 7), doi, description (es, 2-3 frases), config, provenance, reported,
  scope_notes, tolerance, verified.
  Opcionales: ``feedstock_def`` y ``grid_def`` (residuo y red eléctrica propios del caso; ``catalog`` los
  registra para que ``config.feedstock.id`` y ``config.lca.grid`` puedan nombrarlos; la red admite
  ``verified_props`` y ``calculated_props``, propiedades verificadas o calculadas con datos publicados).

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
  Campos opcionales de cada ``reported`` (entrenamiento, docs/ENTRENAMIENTO.md):
  * ``kind``  tipo de comparación: ``"ratio"`` (por defecto: razón CIRCULA/publicado entre 1/f y f), ``"min_share"``
              (la participación ``circula_output / denominator`` debe ser ≥ ``value``, el umbral publicado) o
              ``"top_stage"`` (la suma de ``stages`` debe ser la mayor de las etapas ``among`` en la categoría
              ``category``; ``value`` = 1, el puesto publicado).
  * ``per``   ``"kg_wet"``: el valor de CIRCULA (por hora) se divide entre los kg de residuo húmedo alimentados por hora
              (publicado por kg de residuo fresco).
  * ``tolerance`` factor propio de la fila (sustituye al del caso).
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
KINDS = ("ratio", "min_share", "top_stage")
PROCESS_STAGES = ("htc", "drying", "gasification", "effluent_treatment", "effluent_emissions")
# Claves de configuración que NO cambian el modelo (cómputo, semilla y metadatos): no cuentan como «modificación»
# cuando el servidor comprueba si la configuración coincide con la del caso.
NON_MODEL_KEYS = ("optimization.pop", "optimization.gens", "optimization.seed", "optimization.convergence_seeds",
                  "uncertainty.n_mc", "uncertainty.default_pm", "uncertainty.pm", "meta")

_A = "article"
_S = "assumption"
_LEIVA = "Leiva-González et al. (2025)"
_PEND = "PENDIENTE: verificar"


def _db(x_daf, ash_pct):
    """% daf -> % b.s. con las cenizas (b.s.)."""
    return round(x_daf * (1.0 - ash_pct / 100.0), 10)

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
            "location": "CL",
            "feedstock": {"id": "benchmark_mix", "overrides": {}},
            "process": {
                "functional_unit": "1 h", "feed_kg_h": 300, "feed_basis": "wet", "operating_h_y": 7920,
                "bounds": {"T_htc_C": [180, 250], "t_htc_min": [30, 60], "water_ratio": [5, 10],
                           "heat_recovery": [0, 0], "water_recycle": [0, 0], "eta_tr": [0.8, 0.8]},
                "fixed": {"ER": 0.3, "external_heat_source": "electricity", "steam_credit": False,
                          "heat_integration": "none"}},
            "lca": {"grid": "benchmark", "grid_overrides": {}, "transport_km": 300, "tortuosity": 1.0,
                    "transport_roundtrip": False},
            "lcca": {"electricity_USD_kWh": 0.21, "transport_USD_tkm": 0.2, "transport_fixed_USD_t": 4.29,
                     "water_USD_m3": 1.45},
            "optimization": {"objective2": "GWP", "pop": 40, "gens": 40, "seed": 42, "topsis_w_lcc": 0.5},
            "uncertainty": {"n_mc": 500, "default_pm": 0.15, "pm": {}},
            "meta": {"title": "CIRCULA: case equivalent to Leiva-González et al. (2025); no heat recovery "
                              "(ε = 0) and no water recirculation", "authors": "", "affiliation": "", "location": "",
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
            {"key": "lca.tortuosity", "label": "Tortuosidad de la red vial", "origin": _A, "source": "p. 7",
             "note": "Los valores de Leiva-González coinciden con los de Golecha y Gan (2016; FC = 4.29 USD/t y β = 0.20 USD/t·km, "
                     "Tabla 2, p. 325) y el artículo cita la ref. [2]; sin tortuosidad ni retorno: 4.29 + 0.20 × 300 = 64.29 USD/t. Para reproducirlo, CIRCULA "
                     "fija τ = 1 (su valor por defecto es 1.35)."},
            {"key": "lca.transport_roundtrip", "label": "Transporte de ida y vuelta", "origin": _A, "source": "p. 7",
             "note": "Mismo motivo: el artículo aplica β a la distancia de ida (300 km); CIRCULA la fija en falso "
                     "(su valor por defecto es verdadero, k_rt = 2)."},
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
            {"key": "lcca.labor_workers", "label": "Mano de obra: trabajadores", "origin": _S,
             "note": "No incluida en el costo del artículo; valor por defecto de CIRCULA."},
            {"key": "lcca.labor_USD_worker_y", "label": "Mano de obra: costo por trabajador", "origin": _S,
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
             "equivalence": "Punto «base» de CIRCULA (punto medio de los rangos = proceso sin optimizar), porque el artículo reporta esta cifra antes de optimizar. Discrepancia (b), diferencia de alcance: CIRCULA caracteriza los orgánicos del efluente (~23 kg/h tras el tratamiento en el punto base) con la especiación 0.90 ácido acético / 0.05 furfural / 0.05 fenol (informada por Urbanowska y Corvalán; los compuestos identificados son solo ≈ 4-8 % de la DQO) y USEtox de TRACI 2.2; el artículo no declara la composición de la purga ni sus factores. La especiación es un supuesto de CIRCULA no verificado y la brecha es de magnitud (factor ~22): los orgánicos del efluente de CIRCULA no son los de la purga del artículo."},
            {"key": "ecotox_gas_h", "label_en": "Ecotoxicity of the flue gas", "label": "Ecotoxicidad de los gases", "value": 21.1, "unit": "CTUe/h",
             "basis": "por hora", "page": "p. 12", "circula_output": "ECOTOX_h@gasification",
             "point": "base",
             "equivalence": "Punto «base» de CIRCULA (punto medio de los rangos = proceso sin optimizar), porque el artículo reporta esta cifra antes de optimizar. La etapa «gasificación y combustión» de CIRCULA incluye además la electricidad del soplante, las cenizas y su transporte; solo las emisiones al aire son equivalentes."},
        ],
        "scope_notes": [
            "Transporte: los valores del artículo coinciden con los de Golecha y Gan (2016; cita la ref. [2]), sin tortuosidad "
            "ni retorno (64.29 USD/t); el caso fija τ = 1 y ida sola para reproducirlos. Con los valores por defecto de CIRCULA (τ = 1.35, ida y "
            "vuelta) el costo sería 4.29 + 0.20 × 1.35 × 300 × 2 = 166.29 USD/t.",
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
    "urbanowska2020": {
        "title": "Tratamiento de los subproductos líquidos de la carbonización hidrotermal de digestato agrícola "
                 "mediante separación por membranas",
        "short": "Urbanowska et al. (2020)",
        "citation": ("Urbanowska, A., Kabsch-Korbutowicz, M., Wnukowski, M., Seruga, P., Baranowski, M., "
                     "Pawlak-Kruczek, H., … Niedźwiecki, Ł. (2020). Treatment of liquid by-products of hydrothermal "
                     "carbonization (HTC) of agricultural digestate using membrane separation. *Energies, 13*(1), 262. "
                     "https://doi.org/10.3390/en13010262"),
        "doi": "10.3390/en13010262",
        "description": (
            "Validación del proceso HTC y de su efluente: digestato agrícola (91.34 % de humedad) carbonizado a 200 °C "
            "durante 270 min con razón agua/biomasa seca 12:1 (p. 3); el artículo mide el HHV y la humedad tras prensado "
            "del hidrochar (Tabla 1, p. 5) y la DQO del agua de proceso (Tabla 2, p. 6). Es un ensayo de laboratorio sin "
            "gasificación ni optimización: el caso fija los seis rangos de decisión a un punto."),
        "feedstock_def": {
            "id": "urbanowska_digestate",
            "name": "Digestato agrícola (Urbanowska et al., 2020)",
            "name_en": "Agricultural digestate (Urbanowska et al., 2020)",
            "props": {"moisture_pct": 91.34, "VM_pct": 63.6, "FC_pct": round(100.0 - 63.6 - 8.1, 2), "ash_pct": 8.1,
                      "C_pct": _db(44.63, 8.1), "H_pct": _db(6.99, 8.1), "O_pct": _db(44.52, 8.1),
                      "N_pct": _db(3.36, 8.1), "S_pct": _db(0.50, 8.1), "HHV_MJ_kg": 19.74,
                      "bulk_density_kg_m3": 400.0},
            "source": ("Urbanowska et al. (2020), Tabla 1, p. 5: humedad tal como se recibe "
                       "91.34 % b.h., VM 63.6 % b.s., cenizas 8.1 % b.s., FC por diferencia, C/H/O = 44.63/6.99/44.52 % daf "
                       "convertidos a b.s. con las cenizas, HHV 19.74 MJ/kg (base seca: la coherencia con el LHV publicado, 5.93 frente a 5.97 y 9.54 frente a 9.63 MJ/kg, lo confirma). El "
                       "resto daf (3.86 %) se reparte entre N (3.36) y S (0.50) como SUPUESTO de CIRCULA; la densidad "
                       f"aparente es supuesta. {_PEND} (cifras extraídas sin contrastar con el PDF)")},
        "config": {
            "config_version": 1,
            "location": "EU",
            "feedstock": {"id": "urbanowska_digestate", "overrides": {}},
            "process": {
                "functional_unit": "1 t dry", "feed_kg_h": 1000, "feed_basis": "wet", "operating_h_y": 7920,
                "bounds": {"T_htc_C": [200, 200], "t_htc_min": [270, 270], "water_ratio": [12, 12],
                           "heat_recovery": [0, 0], "water_recycle": [0, 0], "eta_tr": [0, 0]},
                "fixed": {"ER": 0.3, "external_heat_source": "electricity", "steam_credit": False,
                          "heat_integration": "none"}},
            "lca": {"grid": "EU", "grid_overrides": {}, "transport_km": 0},
            "lcca": {},
            "optimization": {"objective2": "ECOTOX", "pop": 8, "gens": 2, "seed": 42, "topsis_w_lcc": 0.5,
                            "convergence_seeds": 1},
            "uncertainty": {"n_mc": 500, "default_pm": 0.15, "pm": {}},
            "meta": {"title": "CIRCULA: case equivalent to Urbanowska et al. (2020); HTC at 200 °C and 270 min, without "
                              "effluent treatment", "authors": "", "affiliation": "", "location": "Polonia", "dpi": 300}},
        "provenance": [
            {"key": "feedstock.id", "label": "Residuo", "origin": _A, "source": "Tabla 1, p. 5",
             "note": "Digestato agrícola crudo."},
            {"key": "feedstock.overrides.moisture_pct", "label": "Humedad tal como se recibe (b.h.)", "origin": _A,
             "source": "Tabla 1, p. 5"},
            {"key": "feedstock.overrides.VM_pct", "label": "Materia volátil (b.s.)", "origin": _A, "source": "Tabla 1, p. 5"},
            {"key": "feedstock.overrides.ash_pct", "label": "Cenizas (b.s.)", "origin": _A, "source": "Tabla 1, p. 5"},
            {"key": "feedstock.overrides.FC_pct", "label": "Carbono fijo (b.s.)", "origin": _A, "source": "Tabla 1, p. 5",
             "note": "Por diferencia (100 − VM − cenizas), calculado por CIRCULA."},
            {"key": "feedstock.overrides.C_pct", "label": "C (b.s.)", "origin": _A, "source": "Tabla 1, p. 5",
             "note": "44.63 % daf convertido a b.s. con las cenizas (× 0.919)."},
            {"key": "feedstock.overrides.H_pct", "label": "H (b.s.)", "origin": _A, "source": "Tabla 1, p. 5",
             "note": "6.99 % daf convertido a b.s. con las cenizas."},
            {"key": "feedstock.overrides.O_pct", "label": "O (b.s.)", "origin": _A, "source": "Tabla 1, p. 5",
             "note": "44.52 % daf convertido a b.s. con las cenizas."},
            {"key": "feedstock.overrides.N_pct", "label": "N (b.s.)", "origin": _S,
             "note": "SUPUESTO: el resto daf (100 − 44.63 − 6.99 − 44.52 = 3.86 %) se reparte entre N (3.36) y S (0.50)."},
            {"key": "feedstock.overrides.S_pct", "label": "S (b.s.)", "origin": _S,
             "note": "SUPUESTO: véase N; el artículo no separa N y S."},
            {"key": "feedstock.overrides.HHV_MJ_kg", "label": "HHV del residuo", "origin": _A, "source": "Tabla 1, p. 5",
             "note": "Base seca (confirmada por la coherencia con el LHV publicado: 5.93 frente a 5.97 y 9.54 frente a 9.63 MJ/kg)."},
            {"key": "feedstock.overrides.bulk_density_kg_m3", "label": "Densidad aparente", "origin": _S,
             "note": "No reportada; no afecta a las métricas comparadas."},
            {"key": "process.bounds.T_htc_C", "label": "Temperatura HTC", "origin": _A, "source": "p. 3",
             "note": "Punto fijo (sin optimización)."},
            {"key": "process.bounds.t_htc_min", "label": "Tiempo de residencia HTC", "origin": _A, "source": "p. 3",
             "note": "270 min (p. 3 y p. 7). Los 150 min de la p. 5 son de OTRO estudio (ref. [12]), no de este artículo. Fuera del rango por defecto de "
                     "CIRCULA (30-60 min): el modelo depende de la severidad y log R₀ = 5.38 (200 °C, 270 min) está dentro "
                     "del dominio de CIRCULA (log R₀ ≈ 3.8-6.2 para 180-250 °C y 30-60 min)."},
            {"key": "process.bounds.water_ratio", "label": "Razón agua/biomasa seca", "origin": _A, "source": "p. 3",
             "note": "12:1 (p. 3). El autoclave se llenó con digestato SECO y agua destilada (p. 3), de modo que el agua total "
                     "es 12 kg/kg b.s.; CIRCULA lo representa como agua total = 12 (su humedad como recibida, 91.34 %, solo "
                     "define el residuo: 10.55:1 de agua propia). Fuera del rango por defecto (5-10)."},
            {"key": "process.bounds.heat_recovery", "label": "Recuperación de calor ε", "origin": _S,
             "note": "Ensayo de laboratorio sin recuperación de calor."},
            {"key": "process.bounds.water_recycle", "label": "Recirculación de agua r", "origin": _S,
             "note": "Ensayo en lote sin recirculación."},
            {"key": "process.bounds.eta_tr", "label": "Eficiencia de tratamiento η_tr", "origin": _S,
             "note": "0: se compara el agua de proceso ANTES del tratamiento (la membrana del artículo es posterior)."},
            {"key": "process.feed_kg_h", "label": "Alimentación de residuo", "origin": _S,
             "note": "Escala de CIRCULA (1 t/h); las métricas comparadas son intensivas."},
            {"key": "process.functional_unit", "label": "Unidad funcional", "origin": _S, "note": "Elección de CIRCULA."},
            {"key": "process.operating_h_y", "label": "Horas de operación anuales", "origin": _S,
             "note": "No aplica a un ensayo de laboratorio."},
            {"key": "process.fixed.ER", "label": "Razón de equivalencia", "origin": _S,
             "note": "No aplica: el artículo no incluye gasificación."},
            {"key": "process.fixed.external_heat_source", "label": "Fuente de calor externo", "origin": _S,
             "note": "No reportada."},
            {"key": "process.fixed.heat_integration", "label": "Integración del calor del vapor propio", "origin": _S,
             "note": "Sin integración: todo el calor es externo."},
            {"key": "process.fixed.steam_credit", "label": "Crédito de vapor exportado", "origin": _S,
             "note": "No aplica."},
            {"key": "lca.grid", "label": "Matriz eléctrica", "origin": _S,
             "note": "No reportada (el artículo no hace ACV); red indicativa de la UE, sin efecto en las métricas."},
            {"key": "lca.transport_km", "label": "Distancia de transporte", "origin": _S,
             "note": "No aplica (ensayo de laboratorio)."},
        ],
        "reported": [
            {"key": "hhv_char", "label_en": "Hydrochar HHV", "label": "HHV del hidrochar", "value": 23.63,
             "unit": "MJ/kg d.b.", "basis": "intensiva (base seca)", "page": "Tabla 1, p. 5",
             "circula_output": "HHV_char_db_MJ_kg", "point": "base",
             "equivalence": "Comparable: CIRCULA da E_hidrochar / masa seca del hidrochar (con las cenizas retenidas). El HHV publicado es en base seca. d₁ se calibró con este dato (junto con Mendecka et al., 2020): no es una validación independiente; la validación cruzada está en docs/VALIDACION.md."},
            {"key": "cake_moisture", "label_en": "Moisture after pressing", "label": "Humedad tras prensado",
             "value": 51.32, "unit": "% w.b.", "basis": "intensiva", "page": "Tabla 1, p. 5",
             "circula_output": "cake_moisture_pct", "point": "base",
             "equivalence": "Comparable: humedad de la torta tras el filtrado (b.h.). La forma funcional con la severidad es un supuesto de CIRCULA (Funke y Ziegler, 2010); el acuerdo no es una calibración."},
            {"key": "cod_purge", "label_en": "COD of the process water", "label": "DQO del agua de proceso",
             "value": 31650.0, "unit": "mg/L", "basis": "intensiva", "page": "Tabla 2, p. 6",
             "circula_output": "COD_conc_mg_L", "point": "base",
             "equivalence": "Comparable: DQO teórica de los orgánicos disueltos de la purga ANTES del tratamiento, dividida entre el volumen del filtrado (η_tr = 0). El artículo mide DQO real (incluye compuestos no modelados) y la ultrafiltración de 10 kDa elimina como mucho 30 %."},
            {"key": "doc_purge", "label_en": "Dissolved organic carbon of the process water (informative)",
             "label": "Carbono orgánico disuelto del agua de proceso (informativo)", "value": 15281.0, "unit": "mg C/L",
             "basis": "intensiva", "page": "Tabla 2, p. 6", "circula_output": "DOC_C_conc_mg_L", "point": "base",
             "like_for_like": False,
             "equivalence": "Solo informativo: CIRCULA da el C de los orgánicos disueltos de su líquido (composición elemental del líquido × orgánicos disueltos, ANTES del tratamiento); el artículo mide el COD (carbono orgánico disuelto) de la muestra real, que incluye compuestos no modelados."},
            {"key": "nh4_purge", "label_en": "N-NH4 of the process water (informative)",
             "label": "N-NH4 del agua de proceso (informativo)", "value": 700.0, "unit": "mg N/L",
             "basis": "intensiva", "page": "Tabla 2, p. 6", "circula_output": "N_conc_mg_L", "point": "base",
             "like_for_like": False,
             "equivalence": "Solo informativo: CIRCULA da el N total del líquido (orgánico + amoniacal), no el N-NH4; el N del residuo es un supuesto (3.36 % daf). El pH (6.3) no se modela."},
        ],
        "scope_notes": [
            "El tiempo de HTC es 270 min (p. 3 y p. 7); los 150 min de la p. 5 son de otro estudio (ref. [12]), no de este artículo.",
            "El tiempo (270 min) y la razón agua/biomasa (12:1) quedan fuera de los rangos por defecto de CIRCULA (30-60 min "
            "y 5-10), pero la severidad log R₀ = 5.38 está dentro del dominio de CIRCULA (log R₀ ≈ 3.8-6.2 para 180-250 °C "
            "y 30-60 min). Sin optimización: el caso fija los seis rangos a un punto (el «frente» tiene una solución).",
            "El N y el S del residuo no se separan en el artículo: el 3.86 % daf restante se reparte como supuesto "
            "(N 3.36, S 0.50). El HHV del digestato (19.74 MJ/kg) es en base seca.",
            "La ultrafiltración de 10 kDa del artículo (0.20-0.45 MPa) elimina como mucho 30 % de la DQO, 10 % de la DBO y "
            "21 % del COD; no reporta su consumo de energía. El caso compara el agua de proceso antes de ese tratamiento "
            "(η_tr = 0); el pH (6.3) y el N-NH4 son solo informativos.",
            "El ensayo HTC se hizo con digestato seco y agua destilada (p. 3); CIRCULA parte del residuo húmedo y ajusta el agua "
            "total a 12 kg/kg b.s., con la misma suspensión: no afecta a HHV, humedad de la torta ni DQO, pero sí al agua de "
            "reposición (costo).",
            "Ensayo de laboratorio en lote: CIRCULA modela un proceso continuo con gasificación posterior, cuyos resultados no se "
            "comparan aquí.",
        ],
        "tolerance": 1.5,
        "verified": False,
    },
    "benavente2017": {
        "title": "Análisis de ciclo de vida de la carbonización hidrotermal de residuos de almazara",
        "short": "Benavente et al. (2017)",
        "citation": ("Benavente, V., Fullana, A., & Berge, N. D. (2017). Life cycle analysis of hydrothermal "
                     "carbonization of olive mill waste: Comparison with current management approaches. *Journal of "
                     "Cleaner Production, 142*, 2637–2648. https://doi.org/10.1016/j.jclepro.2016.11.013"),
        "doi": "10.1016/j.jclepro.2016.11.013",
        "description": (
            "Validación de la energía por kg, del HHV del hidrochar y de la comparación informativa de las etapas críticas del ACV de la HTC de "
            "orujo de almazara de dos fases (TPOMW, 70 % de agua) en España, escenario T.3.225 (225 °C, 2 h) sin recuperación de calor declarada "
            "(ε = 0) y efluente sin tratar (Tabla 4, p. 2642; p. 2644; material suplementario SI-1 y SI-2). Unidad funcional: 1 kg de TPOMW "
            "fresco (1 t húmeda en CIRCULA, con las métricas por kg). Se comparan magnitudes de la etapa HTC y propiedades del hidrochar y del "
            "líquido; no los créditos de la incineración."),
        "feedstock_def": {
            "id": "tpomw_benavente",
            "name": "TPOMW de Benavente et al. (2017), SI-1",
            "name_en": "TPOMW from Benavente et al. (2017), SI-1",
            "props": {"moisture_pct": 70.0, "VM_pct": 75.0, "FC_pct": 19.49, "ash_pct": 5.51, "C_pct": 56.11,
                      "H_pct": 7.39, "O_pct": 30.2151, "N_pct": 0.7506, "S_pct": 0.0243, "HHV_MJ_kg": 24.81,
                      "bulk_density_kg_m3": 300.0},
            "source": ("Material suplementario de Benavente et al. (2017), SI-1 (Tabla SI-1; Benavente et al., 2015): agua 70 %, "
                       "cenizas 5.51 % TS, C 56.11, H 7.39, N 0.7506, S 0.0243 % TS, «Energy» 24.81 MJ/kg TS (usado como HHV b.s.: "
                       "coincide con Channiwala y Parikh, 24.84 MJ/kg, con el O publicado). SUPUESTOS de CIRCULA: O por diferencia "
                       "(30.2151 %: el SI da 32.2552 y C+H+N+O+S+cenizas suma 102.04 %, fuera del ±2 del validador); VM 75 y FC 19.49 % "
                       "b.s. (el SI solo da sólidos volátiles = VM + FC = 94.49 % TS; el reparto no lo usa ningún cálculo del modelo); "
                       f"densidad aparente (tampoco se usa). {_PEND}")},
        "config": {
            "config_version": 1,
            "location": "ES",
            "feedstock": {"id": "tpomw_benavente", "overrides": {}},
            "process": {
                "functional_unit": "1 t wet", "feed_kg_h": 1000, "feed_basis": "wet", "operating_h_y": 7920,
                "bounds": {"T_htc_C": [225, 225], "t_htc_min": [120, 120], "water_ratio": [3, 3],
                           "heat_recovery": [0, 0], "water_recycle": [0, 0], "eta_tr": [0, 0]},
                "fixed": {"ER": 0.3, "external_heat_source": "natural_gas", "steam_credit": False,
                          "heat_integration": "none"}},
            "lca": {"grid": "ES", "grid_overrides": {}, "transport_km": 0},
            "lcca": {},
            "optimization": {"objective2": "GWP", "pop": 8, "gens": 2, "seed": 42, "topsis_w_lcc": 0.5,
                            "convergence_seeds": 1},
            "uncertainty": {"n_mc": 500, "default_pm": 0.15, "pm": {}},
            "meta": {"title": "CIRCULA: case equivalent to Benavente et al. (2017), scenario T.3.225",
                     "authors": "", "affiliation": "", "location": "España", "dpi": 300}},
        "provenance": [
            {"key": "feedstock.id", "label": "Residuo", "origin": _A, "source": "SI-1 (material suplementario)",
             "note": "Caracterización del TPOMW fresco (Tabla SI-1, de Benavente et al., 2015); sustituye al proxy de Mendecka et al. (2020) de la versión anterior."},
            {"key": "feedstock.overrides.moisture_pct", "label": "Humedad tal como se recibe (b.h.)", "origin": _A,
             "source": "SI-1", "note": "Agua 70 % (TS 30 %); el artículo dice «> 65 %» (p. 2637)."},
            {"key": "feedstock.overrides.ash_pct", "label": "Cenizas (b.s.)", "origin": _A, "source": "SI-1",
             "note": "5.51 % TS."},
            {"key": "feedstock.overrides.C_pct", "label": "C (b.s.)", "origin": _A, "source": "SI-1",
             "note": "56.11 % TS (biogénico; fósil 0)."},
            {"key": "feedstock.overrides.H_pct", "label": "H (b.s.)", "origin": _A, "source": "SI-1", "note": "7.39 % TS."},
            {"key": "feedstock.overrides.O_pct", "label": "O (b.s.)", "origin": _S,
             "note": "El SI da 32.2552 % TS, pero C + H + N + O + S + cenizas = 102.04 %, fuera del ±2 que acepta el validador (y el balance de masa del modelo no cierra). "
                     "Se usa el O por diferencia (100 − C − H − N − S − cenizas = 30.2151 %), como hace CIRCULA cuando el O no se informa. "
                     "El efecto es pequeño (HHV, rendimiento y DQO del líquido: el HHV y el rendimiento no cambian; la DQO teórica cambia 3 %)."},
            {"key": "feedstock.overrides.N_pct", "label": "N (b.s.)", "origin": _A, "source": "SI-1", "note": "0.7506 % TS."},
            {"key": "feedstock.overrides.S_pct", "label": "S (b.s.)", "origin": _A, "source": "SI-1", "note": "0.0243 % TS."},
            {"key": "feedstock.overrides.HHV_MJ_kg", "label": "HHV del residuo (b.s.)", "origin": _A, "source": "SI-1",
             "note": "«Energy» 24.81 MJ/kg TS. El SI no dice si es HHV o LHV; se usa como HHV b.s. porque coincide con Channiwala y Parikh (24.84 MJ/kg con el O publicado; "
                     "25.05 con el O por diferencia): diferencia de 0.1 % (1 %)."},
            {"key": "feedstock.overrides.VM_pct", "label": "Materia volátil (b.s.)", "origin": _S,
             "note": "El SI no da el análisis próximo: los sólidos volátiles (VS 94.49 % TS) son VM + carbono fijo, no VM. Supuesto: VM 75 % (reparto parecido al del orujo "
                     "de Mendecka). Ningún cálculo del modelo la usa."},
            {"key": "feedstock.overrides.FC_pct", "label": "Carbono fijo (b.s.)", "origin": _S,
             "note": "Por cierre con VS = 94.49 % TS: FC = 94.49 − 75 = 19.49 %. Ningún cálculo del modelo la usa."},
            {"key": "feedstock.overrides.bulk_density_kg_m3", "label": "Densidad aparente", "origin": _S,
             "note": "No reportada; no la usa ningún cálculo del modelo."},
            {"key": "process.bounds.T_htc_C", "label": "Temperatura HTC", "origin": _A, "source": "Tabla 2, p. 2641; SI-2",
             "note": "Escenario T.3.225; punto fijo (sin optimización)."},
            {"key": "process.bounds.t_htc_min", "label": "Tiempo de residencia HTC", "origin": _A, "source": "SI-2",
             "note": "2 h (120 min) en los experimentos de los tres escenarios (Tabla SI-2 y nota de la Tabla SI-3). Fuera del 30-60 min habitual de CIRCULA, "
                     "pero el modelo depende de la severidad: log R₀ = 5.76 (225 °C, 120 min), dentro del dominio de calibración (3.83-6.19, de 180 °C/30 min a 250 °C/60 min). "
                     "El formulario permite hasta 480 min."},
            {"key": "process.bounds.water_ratio", "label": "Razón agua/biomasa seca", "origin": _S,
             "note": "El SI no da la relación agua/sólido ni el volumen del líquido; supuesto: el mínimo de CIRCULA (3, suspensión ≤ 25 % de sólidos; "
                     "incluye la humedad del residuo, 2.33). Afecta a la concentración del líquido (DQO y COT), no a las demás métricas."},
            {"key": "process.bounds.heat_recovery", "label": "Recuperación de calor ε", "origin": _S,
             "note": "El artículo no declara recuperación de calor en el reactor HTC; supuesto ε = 0. El 56 % de la Tabla 3 (p. 2641) es la eficiencia de recuperación de calor del incinerador de biorresiduos (análisis SA3), no de un intercambiador del HTC, y no se usa."},
            {"key": "process.bounds.water_recycle", "label": "Recirculación de agua r", "origin": _S,
             "note": "No reportada; sin recirculación."},
            {"key": "process.bounds.eta_tr", "label": "Eficiencia de tratamiento η_tr", "origin": _A, "source": "p. 2644; SI 1.2 (T.3)",
             "note": "El líquido de HTC se descarga sin tratar a agua superficial (η_tr = 0)."},
            {"key": "process.feed_kg_h", "label": "Alimentación de residuo", "origin": _A, "source": "p. 2637",
             "note": "Unidad funcional de 1 kg de TPOMW fresco = «1 t wet» en CIRCULA con las métricas por kg."},
            {"key": "process.functional_unit", "label": "Unidad funcional", "origin": _A, "source": "p. 2637",
             "note": "1 kg de TPOMW fresco, sin recolección ni transporte."},
            {"key": "process.operating_h_y", "label": "Horas de operación anuales", "origin": _S,
             "note": "No reportadas; no afecta a las métricas comparadas."},
            {"key": "process.fixed.ER", "label": "Razón de equivalencia", "origin": _S,
             "note": "No aplica: el hidrochar se incinera en el artículo; CIRCULA lo gasifica."},
            {"key": "process.fixed.external_heat_source", "label": "Fuente de calor externo", "origin": _S,
             "note": "No reportada en lo consultado; supuesto de gas natural."},
            {"key": "process.fixed.heat_integration", "label": "Integración del calor del vapor propio", "origin": _S,
             "note": "Sin integración (calor externo): el vapor de la gasificación no existe en el artículo."},
            {"key": "process.fixed.steam_credit", "label": "Crédito de vapor exportado", "origin": _S,
             "note": "El artículo acredita electricidad y calor del hidrochar incinerado (carbón y gas natural evitados); CIRCULA no lo replica."},
            {"key": "lca.grid", "label": "Matriz eléctrica", "origin": _A, "source": "p. 2637",
             "note": "España; el factor de red (0.17 kg CO2-eq/kWh) es INDICATIVO, con fuente pendiente (el SI no cuantifica los factores de la red de España)."},
            {"key": "lca.transport_km", "label": "Distancia de transporte", "origin": _A, "source": "p. 2637",
             "note": "La unidad funcional excluye recolección y transporte."},
        ],
        "reported": [
            {"key": "heat_consumed", "label_en": "Heat consumed (HTC + drying)", "label": "Calor consumido (HTC + secado)",
             "value": 2.01, "unit": "MJ/kg", "basis": "por kg de TPOMW fresco", "page": "Tabla 4, p. 2642",
             "circula_output": "Q_htcdry_MJ_h", "per": "kg_wet", "point": "base",
             "equivalence": "Comparable con reservas: el artículo no declara si los 2.01 MJ/kg incluyen el secado del hidrochar; se compara con el calor neto de CIRCULA para HTC + secado de la torta (la fila siguiente da la otra interpretación). El modelo de calor es distinto (CIRCULA no incluye pre-calentamiento ni pérdidas de planta del artículo)."},
            {"key": "heat_htc_only", "label_en": "Heat consumed (HTC stage only)", "label": "Calor consumido (solo la etapa HTC)",
             "value": 2.01, "unit": "MJ/kg", "basis": "por kg de TPOMW fresco", "page": "Tabla 4, p. 2642",
             "circula_output": "Q_htc_MJ_h", "per": "kg_wet", "point": "base", "like_for_like": False,
             "equivalence": "Cota inferior: el artículo no declara si los 2.01 MJ/kg incluyen el secado; si fueran solo del reactor, CIRCULA los subestimaría. Se informa para mostrar el rango de interpretaciones."},
            {"key": "elec_consumed", "label_en": "Electricity consumed (HTC)", "label": "Electricidad consumida (HTC)",
             "value": 0.03, "unit": "kWh/kg", "basis": "por kg de TPOMW fresco", "page": "Tabla 4, p. 2642",
             "circula_output": "W_el_htc_kWh_h", "per": "kg_wet", "point": "base", "tolerance": 3,
             "equivalence": "Comparable con reservas: bombeo de alta presión + equipos auxiliares de CIRCULA (sin el soplante del gasificador ni el calor eléctrico). Esta fila usa una tolerancia propia de 3 (la del caso es 2.5) porque CIRCULA/publicado = 0.30 queda por DEBAJO del límite de 2.5 (0.4) y también del de 3 (1/3 = 0.333): no cumple con ninguna de las dos. Se mantiene el criterio de 3 como la cota más tolerante declarada de antemano para el modelo de equipos auxiliares y se informa el fallo tal cual: CIRCULA subestima la electricidad del HTC del artículo (que incluye equipos de planta que CIRCULA no modela)."},
            {"key": "hhv_char", "label_en": "Hydrochar heating value, 225 °C (d.b.)", "label": "HHV del hidrochar a 225 °C (b.s.)",
             "value": 27.87, "unit": "MJ/kg", "basis": "b.s.", "page": "SI-2 (Tabla SI-2)",
             "circula_output": "HHV_char_db_MJ_kg", "point": "base", "tolerance": 1.15,
             "equivalence": "Comparable con reservas: el SI da «heating value (MJ/kg d.b.)» sin indicar HHV o LHV; se toma como HHV (si fuera LHV, el HHV sería ≈ 1.8 MJ/kg mayor). "
                            "CIRCULA da el HHV b.s. con las cenizas que retiene (a_ret = 0.5: 5.5 % frente al 2.26 % publicado), por lo que el valor directo es un poco menor que el de las cenizas publicadas (31.4 MJ/kg, VALIDACION.md §1.2). "
                            "Tolerancia propia de 1.15: es la que usa el validador para el HHV (15 %). El residuo no es el de la calibración de d₁ (Urbanowska y Mendecka), pero Mendecka es también orujo de oliva."},
            {"key": "hydrochar_moisture", "label_en": "Hydrochar moisture after drainage (225 °C)", "label": "Humedad del hidrochar tras drenaje (225 °C)",
             "value": 55.13, "unit": "%", "basis": "% b.h.", "page": "SI-2 (Tabla SI-2)",
             "circula_output": "cake_moisture_pct", "point": "base", "like_for_like": False,
             "equivalence": "No equivalente (informativa): el artículo drena por gravedad y CIRCULA modela la torta tras el filtrado/prensado a partir de la severidad (Funke y Ziegler, 2010)."},
            {"key": "cod_liquid", "label_en": "COD of the liquid after drainage (225 °C)", "label": "DQO del líquido (225 °C)",
             "value": 88495.0, "unit": "mg/L", "basis": "tras drenaje por gravedad", "page": "SI-2 (Tabla SI-2; datos no publicados)",
             "circula_output": "COD_conc_mg_L", "point": "base", "like_for_like": False,
             "equivalence": "No equivalente (informativa): CIRCULA da la DQO teórica de los orgánicos disueltos, y su concentración depende de la razón agua/sólido, que el SI no da (supuesto: 3, la más concentrada). "
                            "La comparabilidad es de orden de magnitud: la concentración de CIRCULA escala con el inverso del agua de filtrado."},
            {"key": "toc_liquid", "label_en": "TOC of the liquid after drainage (225 °C)", "label": "COT del líquido (225 °C)",
             "value": 33144.0, "unit": "mg C/L", "basis": "tras drenaje por gravedad", "page": "SI-2 (Tabla SI-2; datos no publicados)",
             "circula_output": "DOC_C_conc_mg_L", "point": "base", "like_for_like": False,
             "equivalence": "No equivalente (informativa): C de los orgánicos disueltos del líquido de CIRCULA frente al COT medido; misma reserva sobre la razón agua/sólido (supuesto: 3, el SI no la da) y sobre el drenaje por gravedad."},
            {"key": "et_net", "label_en": "Net freshwater ecotoxicity T.3.225", "label": "Ecotoxicidad de agua dulce neta (T.3.225)",
             "value": 0.203, "unit": "CTUe/kg", "basis": "por kg de TPOMW fresco, neta de la sustitución por la incineración", "page": "SI-5 (Tabla SI-5)",
             "circula_output": "ECOTOX_h", "per": "kg_wet", "point": "base", "like_for_like": False,
             "equivalence": "No equivalente (informativa): el valor del artículo incluye la incineración del hidrochar con crédito de carbón y gas natural evitados (su efecto es mínimo en T.3, ~ −0.004 CTUe/kg en T.1), y lo domina la descarga del líquido por los metales Zn y Cu (99 %, p. 2644), que CIRCULA no modela; "
                            "CIRCULA caracteriza los orgánicos del efluente con USEtox (TRACI 2.2) y la electricidad y el gas con factores indicativos. El resultado de CIRCULA difiere en más de un orden de magnitud del publicado; no hay comparación estricta posible (método y mecanismo distintos), y se informa tal cual."},
            {"key": "ecotox_effluent_share", "label_en": "Ecotoxicity share due to the liquid discharge (min.)",
             "label": "Fracción de la ecotoxicidad por la descarga líquida (99 %, por metales Zn y Cu)", "value": 0.99,
             "unit": "fraction", "basis": "participación en la ecotoxicidad total", "page": "p. 2644",
             "kind": "min_share", "circula_output": "ECOTOX_h@effluent_emissions", "denominator": "ECOTOX_h",
             "point": "base", "like_for_like": False,
             "equivalence": "Coincide en magnitud, mecanismo distinto: el 99 % del artículo es por los metales Zn y Cu del líquido, que CIRCULA no modela; CIRCULA caracteriza los orgánicos del efluente con USEtox (TRACI 2.2) y la electricidad y el gas con factores indicativos. No es una comparación estricta (informativa)."},
            {"key": "gwp_top_stage", "label_en": "Energy (HTC + drying) as the dominant GWP stage",
             "label": "Energía (HTC + secado) como etapa dominante del GWP", "value": 1.0, "unit": "rank (1 = largest)",
             "basis": "entre las etapas de proceso", "page": "p. 2644", "kind": "top_stage", "circula_output": "GWP_h",
             "category": "GWP", "stages": ["htc", "drying"],
             "among": ["htc", "drying", "gasification", "effluent_treatment", "effluent_emissions"], "point": "base",
             "like_for_like": False,
             "equivalence": "No equivalente (informativa): el artículo NO afirma que en T.3 la energía domine el GWP (eso es de T.1/T.2); en T.3 la electricidad del HTC es 8.3 % del GWP y el calor lo cubre sobre todo el incinerador de biorresiduos, con gas natural solo para el déficit (p. 2646). Es un resultado de CIRCULA bajo su supuesto de calor externo por gas natural, sin veredicto frente a lo publicado; se excluyen el transporte y los créditos."},
        ],
        "scope_notes": [
            "El hidrochar se incinera en el artículo con crédito de electricidad (carbón evitado) y calor (gas natural evitado), frente a la gasificación con vapor de "
            "CIRCULA: se comparan magnitudes de la etapa HTC (calor, electricidad), propiedades del hidrochar y del líquido y la jerarquía de etapas, no los créditos ni el balance total.",
            "El residuo ya NO es un proxy: es la caracterización del TPOMW del material suplementario (SI-1: agua 70 %, cenizas 5.51 % TS, C, H, N, S). "
            "Supuestos de CIRCULA sobre ella: O por diferencia (30.2151 %), porque el O del SI (32.2552) hace que C+H+N+O+S+cenizas sume 102.04 % y el validador lo rechaza; "
            "VM y FC (el SI solo da VS = 94.49 % TS = VM + FC), que ningún cálculo usa; el «Energy» de 24.81 MJ/kg TS se toma como HHV b.s. (Channiwala y Parikh da 24.84 con el O publicado, 0.1 % de diferencia).",
            "Tiempo de residencia: 2 h (SI-2), no 60 min. Está fuera del 30-60 min habitual, pero el modelo depende de la severidad: log R₀ = 5.76, dentro del dominio de calibración "
            "(3.83-6.19). La razón agua/sólido NO está en el SI (supuesto: el mínimo de CIRCULA, 3), por lo que la DQO y el COT del líquido, que dependen de ella, solo son de orden de magnitud. "
            "No se declara recuperación de calor en el reactor HTC (ε = 0); el 56 % de la Tabla 3 es la eficiencia del incinerador. El efluente se descarga sin tratar (η_tr = 0, p. 2644).",
            "HHV del hidrochar (27.87 MJ/kg b.s. a 225 °C): el SI dice «heating value» sin indicar HHV o LHV; se toma como HHV con la reserva de que, si fuera LHV, el HHV sería ≈ 1.8 MJ/kg mayor. "
            "La humedad tras el drenaje (55.13 %) es por gravedad, no por prensado: no es equivalente a la torta de CIRCULA. Los rendimientos de la Tabla SI-2 (sólido 3.7 %, líquido 54.4 %, gas 7 % a 225 °C) NO se usan: "
            "no suman 100, su base no está declarada y el rendimiento sólido es incoherente con los rendimientos típicos del hidrochar (dato no utilizable).",
            "GWP neto de T.3.225: −0.123 kg CO2-eq/kg (SI-5). Incluye el crédito de la incineración del hidrochar (carbón y gas evitados), que CIRCULA no calcula con steam_credit = false, "
            "y su signo es distinto del de CIRCULA (que suma emisiones): no se añade como fila. La ecotoxicidad neta (0.203 CTUe/kg) sí se añade como fila informativa (el crédito apenas la afecta; la domina el líquido).",
            "Las dos métricas de jerarquía son informativas (no equivalentes): el 99 % de la ecotoxicidad del artículo es por metales (Zn y Cu), no modelados por CIRCULA; y en T.3 el artículo no dice que la energía domine el GWP (la electricidad del HTC es "
            "8.3 % y el calor lo cubre sobre todo el incinerador, p. 2646), de modo que la dominancia de la energía es un resultado de CIRCULA con su supuesto de gas natural.",
            "Calibración: el HHV del hidrochar se compara con un residuo que no entró en la calibración de d₁ (que usó el digestato de Urbanowska y el orujo de Mendecka, a 260 °C), "
            "aunque Mendecka es también orujo de oliva; el calor y la electricidad por kg no dependen de d₁.",
            "Unidad funcional: 1 kg de TPOMW fresco, sin recolección ni transporte; en CIRCULA es «1 t wet» con las métricas divididas entre 1000 (por kg). La red de España (0.17 kg CO2-eq/kWh) es indicativa, con fuente pendiente.",
            "Tolerancia: 2.5 en el caso (se mantiene; no se ajusta a los resultados). Filas con tolerancia propia: electricidad (3, la cota declarada para el modelo de equipos auxiliares) y HHV (1.15, la del validador). "
            "Las cifras del SI se contrastaron con el original (docx); las del artículo principal, según ENTRENAMIENTO.md §5.",
        ],
        "tolerance": 2.5,
        "verified": False,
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

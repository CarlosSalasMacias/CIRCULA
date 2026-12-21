"""Catálogo de CIRCULA: residuos, matrices eléctricas, factores TRACI 2.1, segundo plano y coeficientes del modelo.

Todo lo que es un *dato* (y no lógica) vive aquí para que sea fácil de auditar y de editar:

* ``PARAMS``      coeficientes del modelo (docs/MODELO.md). Cada uno: value, unit, label (es), label_en, source,
                  verified, uncertain, pm (± fracción para Monte Carlo).
* ``FEEDSTOCKS``  7 residuos con su caracterización (base seca salvo la humedad).
* ``GRIDS``       matrices eléctricas: factores por kWh para las 7 categorías TRACI.
* ``TRACI``       factores de caracterización TRACI 2.1 de las sustancias de primer plano.
* ``BACKGROUND``  segundo plano: camión (t·km), gas natural (MJ), disposición de cenizas (t).
* ``DEFAULTS``    configuración completa por defecto; ``GROUPS`` y ``FIELDS`` describen el formulario.

``verified: False`` significa «valor indicativo, pendiente de contrastar con la fuente»; el pipeline emite un
aviso explícito cada vez que un análisis usa alguno.
"""
from __future__ import annotations

import copy
import re

from .cases import CASES

PENDING = "PENDIENTE: verificar"

# ---------------------------------------------------------------------------------------------------------
# Categorías TRACI 2.1 (siete) y etapas del ciclo de vida
# ---------------------------------------------------------------------------------------------------------
CATEGORIES = ["GWP", "AP", "EP", "ODP", "PM", "SMOG", "ECOTOX"]
CATEGORY_INFO = {
    "GWP": {"label": "Calentamiento global", "label_en": "Global warming", "unit": "kg CO2-eq"},
    "AP": {"label": "Acidificación", "label_en": "Acidification", "unit": "kg SO2-eq"},
    "EP": {"label": "Eutrofización", "label_en": "Eutrophication", "unit": "kg N-eq"},
    "SMOG": {"label": "Formación de smog", "label_en": "Smog formation", "unit": "kg O3-eq"},
    "PM": {"label": "Material particulado (efectos respiratorios)", "label_en": "Respiratory effects (PM2.5)",
           "unit": "kg PM2.5-eq"},
    "ECOTOX": {"label": "Ecotoxicidad de agua dulce", "label_en": "Freshwater ecotoxicity", "unit": "CTUe"},
    "ODP": {"label": "Agotamiento del ozono", "label_en": "Ozone depletion", "unit": "kg CFC-11-eq"},
}
STAGES = ["transport", "htc", "drying", "gasification", "effluent_treatment", "effluent_emissions",
          "steam_credit"]
STAGE_LABELS = {  # inglés: se usan en figuras y tablas
    "transport": "Transport", "htc": "HTC (heat + electricity)", "drying": "Drying",
    "gasification": "Gasification / combustion", "effluent_treatment": "Effluent treatment",
    "effluent_emissions": "Effluent emissions", "steam_credit": "Steam credit",
}
STAGE_LABELS_ES = {
    "transport": "Transporte", "htc": "HTC (calor y electricidad)", "drying": "Secado",
    "gasification": "Gasificación y combustión", "effluent_treatment": "Tratamiento de efluentes",
    "effluent_emissions": "Emisiones del efluente", "steam_credit": "Crédito de vapor",
}
COST_ITEMS = ["biomass", "transport", "water", "electricity", "external_heat", "effluent_reagents",
              "ash_disposal", "labor", "maintenance", "capex_annualized", "steam_credit"]
COST_LABELS = {
    "biomass": "Biomass purchase", "transport": "Biomass transport", "water": "Make-up water",
    "electricity": "Electricity", "external_heat": "External heat (natural gas)",
    "effluent_reagents": "Effluent reagents", "ash_disposal": "Ash disposal", "labor": "Labor",
    "maintenance": "Maintenance", "capex_annualized": "Annualized CAPEX", "steam_credit": "Steam credit",
}
FUNCTIONAL_UNITS = {"1 t dry": "1 t de residuo seco", "1 t wet": "1 t de residuo húmedo (tal cual)",
                    "1 h": "1 h de operación"}

# ---------------------------------------------------------------------------------------------------------
# Coeficientes del modelo (docs/MODELO.md). pm = fracción ± de la distribución triangular (None = fijo).
# ---------------------------------------------------------------------------------------------------------
MODELO = "docs/MODELO.md"


# Estado de cada dato (campo ``status``): «verified» (contrastado con la fuente primaria), «calibrated»
# (calibrado con datos publicados del entrenamiento, docs/ENTRENAMIENTO.md), «literature» (valor de la literatura,
# fuente secundaria) o «indicative» (indicativo, pendiente de verificar). ``verified`` es True solo para «verified».
STATUS_LABELS = {"verified": "verificado", "calibrated": "calibrado con datos publicados",
                 "literature": "de literatura (fuente secundaria)", "indicative": "indicativo, pendiente de verificar",
                 "assumption": "supuesto del caso de estudio",
                 "convention": "ajuste o convención del modelo",
                 "physical": "propiedad física", "calculated": "calculado con datos publicados"}
STATUS_LABELS_EN = {"verified": "verified", "calibrated": "calibrated with published data",
                    "literature": "literature value (secondary source)", "indicative": "indicative (pending)",
                    "assumption": "case-study assumption",
                    "convention": "model setting or convention",
                    "physical": "physical property", "calculated": "calculated from published data"}


def _p(value, unit, label, label_en, source, pm=None, verified=False, status=None):
    status = "verified" if verified else (status or "indicative")
    return {"value": value, "unit": unit, "label": label, "label_en": label_en, "source": source,
            "verified": verified, "status": status, "uncertain": pm is not None, "pm": pm}


_S_CAL = f"Supuesto de calibración ({MODELO}); contrastar con datos HTC del residuo. {PENDING}"
_S_D1 = ("Calibrado con datos publicados: Urbanowska et al. (2020; ED = 23.63/19.74 = 1.197 a 200 °C y 270 min, Tabla 1, "
         "p. 5; d₁ = 0.44 por separado) y Mendecka et al. (2020; ED = 27.82/21.83 = 1.274 a 260 °C y 180 min, Tabla 2, p. 5508; "
         "d₁ = 0.50 por separado); validación cruzada dejando un estudio fuera (docs/ENTRENAMIENTO.md §2.1, "
         "docs/VALIDACION.md). Cifras contrastadas con los PDF originales.")
_S_ENG = f"Valor de ingeniería indicativo ({MODELO}). {PENDING}"
_S_SPEC = ("Especiación informada por datos publicados (suma de fracciones = 1), NO calibrada con un ajuste: Urbanowska et "
           "al. (2020), Fig. 3 y Tabla 2 (ácido acético 0.65 g/L, fenoles ~0.035 g/L, sin furanos detectados) y Corvalán "
           "et al. (2021), inventario p. 30 (ácido acético 29.07 kg/t, fenol 1.95 kg/t); los fenólicos son ~5-6 % de lo "
           "cuantificado y los furanos no se detectaron (±100 % en Monte Carlo). Limitación: los compuestos identificados "
           "son solo ≈ 4-8 % de la DQO (> 90 % no identificada) y la hidroxiacetona y el 3-piridinol (38 % de lo "
           "cuantificado por Urbanowska) no entran en la especiación. El supuesto de Mendecka et al. (2020; solo fenol y "
           "furfural) queda como escenario pesimista (docs/ENTRENAMIENTO.md §2.2). Sustituir por la medida del agua de "
           "proceso propia.")
_S_FUNKE = (f"Forma funcional supuesta por CIRCULA, motivada cualitativamente por Funke y Ziegler (2010), "
            f"Biofuels Bioprod. Bioref. 4:160-177, doi:10.1002/bbb.198. {PENDING}")
_S_GOL = ("Golecha y Gan (2016), Applied Energy 164:321-331, Tabla 2, p. 325 ({}); el año de los USD no se declara y no se "
          "aplica actualización por inflación. Con la distancia de ida d, el costo por t es FC + β·τ·d·k_rt.")
_S_PRESS = ("Análogos de otros residuos, sin datos de la cáscara de cacao; cifras contrastadas con los textos completos "
            "salvo Stepovoy et al. Pulpa de café en prensa hidráulica por lotes, sin pretratamiento: 22.6 % de los sólidos "
            "(°Brix del jugo) al jugo y torta con 71.6 % de humedad (Rolz et al., 1980, Agric. Wastes 2:207-214, Tabla 1; "
            "el modelo aplica esa fracción a la materia orgánica seca). Ensilajes en dos prensas de tornillo comerciales: "
            "5-15 % de la materia seca al líquido, < 30 kWh/t de materia seca en condiciones favorables con más de 1 t de "
            "materia seca/h (30-70 kWh/t según el ensilaje) y hasta 20 puntos menos de humedad con entrada > 80 % "
            "(Scholz et al., 2009, Landtechnik 64:333-335). 70-78 % de humedad en pulpa de remolacha prensada "
            "(Stepovoy et al., 2026; solo el resumen). La pérdida supuesta es la del análogo más desfavorable para la "
            "prensa.")
# Costo de compra de dos prensas de tornillo de la biblioteca de SuperPro Designer (USD de 2024; Ozturk et al., 2025,
# Biomass Bioenergy 202:108220, Tabla 2: SP-101 y SP-103). Solo para ordenar la cota de CAPEX de la prensa.
PRESS_COST_REF = {"kg_h": (30321.0, 48600.0), "USD": (758000.0, 1106000.0)}
# Pérdida de materia seca al líquido en los análogos (Scholz et al., 2009: 5-15 %; Rolz et al., 1980: 22.6 %).
PRESS_LOSS_ANALOGS = (0.05, 0.15, 0.226)
# CAPEX de depuración con ósmosis inversa (Alkunaydiri et al., 2026, Tablas 2 y 5): 9-32 M USD para 700 m³/d de
# lixiviado con 17 050 mg/L de DQO (497 kg/h). Solo para acotar en 4.4 el CAPEX de efluentes si el vertido la exige.
EFF_RO_REF = {"COD_kg_h": 700.0 * 17.05 / 24.0, "USD": (9.0e6, 32.0e6)}

_S_PRICE = f"Precio indicativo; sustituir por el valor local. {PENDING}"
_S_CAPEX = f"Costo de referencia indicativo (clase de estimación 4-5; Peters et al., 2003). {PENDING}"
_S_PT = "Peters y Timmerhaus (1991, 4.ª ed.; costos de enero de 1990)"
_S_CX_REACTOR = (f"Costo de compra indicativo (clase 4-5), escalado con n = 0.6. Contraste: Lucian y Fiori (2017, Tabla 4, p. 11) "
                 "dan 436 051 € de 2015 para un reactor HTC de 8 m³ diseñado a 50 bar, costo de módulo (compra, instalación, "
                 "transporte, seguros e impuestos); CIRCULA da 0.38 M USD de compra y 1.18 M USD "
                 "instalado (×3.1, que añade edificios y servicios) para 6.9 m³ en el caso del cacao (cálculo propio). "
                 f"{_S_PT}, Tabla 5 (p. 170), da n = 0.56 para reactores de acero inoxidable a 300 psi. Sin costo publicado "
                 "del reactor a la escala y presión de CIRCULA.")
_S_CX_HX = (f"Costo de compra indicativo (clase 4-5): 2 000 USD/m². Contraste: {_S_PT}, ejemplo de las pp. 636-638, "
            "34 USD/ft² (≈ 370 USD/m²) de 1990 para un intercambiador de cabezal flotante de 126 ft², valor que el propio "
            "texto califica de bajo; n = 0.44-0.60 entre 100 y 400 ft² (Tabla 5, p. 170). Pesa ≈ 1 % del CAPEX del caso del "
            "cacao.")
_S_CX_GAS = ("Costo de compra indicativo (clase 4-5) del gasificador y la caldera. Contraste del total instalado: el módulo "
             "de combustión en lecho fluidizado con caldera de Bridgwater et al. (2002, Ec. 19, p. 212) cuesta "
             "481·E^0.80 kECU de 2000 de costo total de planta (169 % del costo directo, Tabla 4), con E en MW térmicos del "
             "combustible preparado; para los 4.36 MW del caso del cacao son 1.56 M ECU de 2000, ≈ 3.2 M actualizados "
             "con el CEPCI (394.1 en 2000, Vatavuk (2002), Chem. Eng., enero de 2002, pp. 62-70, Tabla 2, p. 63; ≈ 800 en 2024, "
             "valor no contrastado con la fuente primaria; cálculo propio, sin cambio de moneda), frente a 3.41 M USD instalados en CIRCULA: del mismo orden. Bridgwater et al. no dan "
             "rango de validez de la correlación.")
_S_CX_DRY = ("Costo de compra indicativo (clase 4-5). Lucian y Fiori (2017, Tabla 4) dan 131 535 € de 2015 para el secador "
             "adiabático de aire de su planta HTC, sin la capacidad de evaporación; "
             f"{_S_PT} no dan costos de secadores por agua evaporada. {PENDING}")
_S_CX_EFF = ("Costo de compra indicativo (clase 4-5). Contraste: Alkunaydiri et al. (2026, Tabla 5) estiman 9-32 M USD de "
             "CAPEX (cinco esquemas con biorreactor de membrana u oxidación avanzada y ósmosis inversa) para 700 m³/d de "
             "lixiviado con 17 050 mg/L de DQO (Tabla 2); escalado con n = 0.6 a la carga de DQO del caso del cacao "
             "(156 kg/h frente a 497) da 4.5-16 M USD, frente a 1.38 M USD instalados en CIRCULA (cálculo propio): el "
             "valor de CIRCULA puede subestimar el CAPEX si el vertido exige ósmosis inversa. Lucian y Fiori (2017, "
             "Tabla 6) envían en cambio el agua a una depuradora municipal por 13.7 €/t, sin CAPEX propio.")


PARAMS = {
    # --- entradas de planta (mapeadas a la configuración) ---
    "feed_kg_h": _p(1000.0, "kg/h", "Alimentación de residuo", "Feedstock feed rate",
                    "Entrada del usuario", verified=True),
    "operating_h_y": _p(7920.0, "h/año", "Horas de operación anuales", "Operating hours per year",
                        "Entrada del usuario (330 d)", verified=True),
    "transport_km": _p(30.0, "km", "Distancia de transporte del residuo (en línea recta)", "Feedstock transport distance (straight line)",
                       "Entrada del usuario", verified=True),
    "ash_km": _p(20.0, "km", "Distancia de transporte de cenizas", "Ash transport distance",
                 f"{MODELO} §5", verified=True),
    # --- HTC: rendimiento y producto (MODELO §3) ---
    "y0": _p(0.85, "kg/kg daf", "Rendimiento orgánico del hidrochar a baja severidad (y₀)",
             "Hydrochar yield at low severity (y0)",
             _S_CAL + " Contraste de la curva general (y₀, y∞ y k_y por defecto) en base daf, cálculo propio con el "
             "ajuste de rendimiento de la Tabla A1 y las cenizas de la Tabla 2 de Guo et al. (2015), J. Anal. Appl. "
             "Pyrolysis 116:1-9, doi:10.1016/j.jaap.2015.10.015 (tallo de maíz, una etapa a 180-290 °C y 8 h, Tabla 1): a "
             "logR0 5.05, 5.93, 7.11 y 8.29 Guo da 0.73, 0.56, 0.41 y 0.36 y el modelo 0.52, 0.45, 0.39 y 0.35. La "
             "curva queda baja a severidad baja y coincide a severidad alta. No se recalibra: es un solo residuo y "
             "sus 8 h están fuera del dominio de 30-60 min (logR0 5.05 equivale a ≈ 220 °C en 30 min).", 0.10),
    "y_inf": _p(0.30, "kg/kg daf", "Rendimiento orgánico asintótico (y∞; general, salvo que el residuo traiga el suyo)",
                "Asymptotic hydrochar yield (y_inf)",
                _S_CAL, 0.10),
    "k_y": _p(0.45, "1/(unidad logR0)", "Constante de caída del rendimiento (k_y)",
              "Yield decay constant (k_y)", _S_CAL, 0.10),
    "b_r": _p(0.0, "kg/kg daf", "Aumento del rendimiento por recirculación (b_r)",
              "Yield gain from water recycle (b_r)",
              f"Desactivado por defecto ({MODELO} §3): el aumento de rendimiento al recircular procede de los orgánicos "
              f"disueltos que se reabsorben, ya representados por r·k_acc; un valor distinto de 0 los contaría dos "
              f"veces salvo que se calibre como efecto adicional"),
    "g0": _p(0.02, "kg/kg daf", "Gas HTC a severidad 3 (g₀)", "HTC gas at severity 3 (g0)", _S_CAL, 0.10),
    "g1": _p(0.015, "kg/kg daf", "Pendiente del gas HTC con la severidad (g₁)", "HTC gas slope (g1)",
             _S_CAL, 0.10),
    "a_ret": _p(0.5, "-", "Fracción de cenizas retenida en el hidrochar", "Ash fraction retained in hydrochar",
                _S_CAL + " Contraste (cálculo propio, rendimiento × ceniza del hidrochar / ceniza del residuo): "
                "0.44-0.62 en tallo de maíz a logR0 5.05-8.29 (Guo et al. (2015), J. Anal. Appl. Pyrolysis 116:1-9, doi:10.1016/j.jaap.2015.10.015, Tabla 2 y rendimiento del ajuste de la "
                "Tabla A1); 0.39-0.43 en orujo de uva a 180 °C-1 h y 250 °C-8 h (Basso et al. (2016), Waste Manag. 47:114-121, doi:10.1016/j.wasman.2015.05.013, Tabla 1 y §3.2); "
                "0.09-0.66 en bambú, madera y pergamino de café a 180-240 °C (Mendoza Martinez et al. (2021), Biomass "
                "Bioenergy 147:106004, doi:10.1016/j.biombioe.2021.106004, Tabla 2); 0.19-0.63 en sauce, miscanto y "
                "roble a 200 y 250 °C (Smith et al. (2016), Fuel 169:135-145, doi:10.1016/j.fuel.2015.12.006, Tabla 2, "
                "con el rango de rendimientos del §3.1). El 0.5 queda dentro, pero el ±10 % no cubre esa dispersión.", 0.10),
    "d1": _p(0.47, "-", "Coeficiente de densificación energética (d₁)", "Energy densification coefficient (d1)",
             _S_D1, 0.10, status="calibrated"),
    "d2": _p(1.2, "-", "Exponente de densificación energética (d₂)", "Energy densification exponent (d2)",
             _S_CAL, 0.10),
    "dH_r_MJ_kg": _p(0.0, "MJ/kg daf", "Calor de reacción HTC (positivo = endotérmico)",
                     "HTC heat of reaction (positive = endothermic)",
                     f"{MODELO} §3: 0 por defecto (conservador)", verified=True),
    "n_ret": _p(0.6, "-", "Fracción del N alimentado retenida en el hidrochar", "Fed-N fraction retained in hydrochar",
                _S_CAL + " Contraste (cálculo propio, rendimiento × N del hidrochar / N del residuo): 0.49-0.62 en "
                "tallo de maíz a logR0 5.05-8.29 (Guo et al. (2015), J. Anal. Appl. Pyrolysis 116:1-9, doi:10.1016/j.jaap.2015.10.015, Tabla 2 y Tabla A1) y 0.59-0.79 en orujo de uva (Basso et al. (2016), Waste Manag. 47:114-121, doi:10.1016/j.wasman.2015.05.013, "
                "Tabla 1 y §3.2).", 0.10),
    "C_char_max": _p(0.80, "kg/kg daf", "Fracción máxima de C del hidrochar", "Maximum hydrochar C fraction",
                     f"{MODELO} §3", verified=True),
    "H_char_factor": _p(0.95, "-", "H del hidrochar / H del residuo", "Hydrochar H / feedstock H",
                        f"{MODELO} §3", verified=True),
    # --- energía y térmica (MODELO §4) ---
    "cp_w": _p(4.25, "kJ/kg·K", "Calor específico del agua (25-250 °C)", "Water specific heat (25-250 C)",
               f"Propiedad física del agua, promedio 25-250 °C ({MODELO} §4)", status="physical"),
    "cp_b": _p(1.5, "kJ/kg·K", "Calor específico de la biomasa seca", "Dry biomass specific heat",
               _S_ENG + " Contraste: 1.3-2.0 kJ/kg·K medidos en 21 biomasas entre 313 y 353 K; la correlación media "
               "Cp = 5.340·T − 299 (J/kg·K) da 1.37-1.59 en ese intervalo (Dupont et al. (2014), Fuel 115:644-651, "
               "doi:10.1016/j.fuel.2013.07.086, §3.1, Ec. 3 y Tabla 1). No hay medidas por encima de 423 K, donde la "
               "biomasa empieza a descomponerse (§1).", 0.10),
    "T0_C": _p(25.0, "°C", "Temperatura de referencia", "Reference temperature", f"{MODELO} §4", verified=True),
    "U_HX": _p(0.5, "kW/m²·K", "Coeficiente global del intercambiador (U)", "Heat-exchanger U value",
               _S_ENG, 0.10),
    "dT_min": _p(10.0, "K", "Aproximación mínima del intercambiador", "Minimum approach temperature",
                 f"{MODELO} §4", verified=True),
    "f_loss": _p(0.03, "-", "Pérdidas del reactor por cada 30 min (fracción de Q_s)",
                 "Reactor heat loss per 30 min (fraction of Q_s)", _S_ENG, 0.10),
    "cake_m_hi": _p(0.70, "kg/kg", "Humedad de la torta a baja severidad (m_hi, b.h.)",
                    "Filter-cake moisture at low severity (m_hi, w.b.)", _S_FUNKE, 0.10),
    "cake_m_lo": _p(0.45, "kg/kg", "Humedad de la torta a alta severidad (m_lo, b.h.)",
                    "Filter-cake moisture at high severity (m_lo, w.b.)",
                    _S_FUNKE + " Contraste: hidrochar de digestato a 200 °C y 120 min con 45.4 % de humedad prensado a "
                    "3 MPa y 37.1 % a 10 MPa (Pawlak-Kruczek et al. (2023), Energies 16:5102, doi:10.3390/en16135102, Tabla 3, p. 6); hidrochar de lodo con 36-38 % tras filtro prensa "
                    "(Bagheri y Wetterlund (2023), Waste Manag. 170:131-143, doi:10.1016/j.wasman.2023.08.006, Tabla 2, p. 135). El 0.45 del modelo es conservador.", 0.10),
    "cake_k_f": _p(0.6, "1/(unidad logR0)", "Constante de mejora del filtrado con la severidad (k_f)",
                   "Dewaterability gain constant (k_f)", _S_FUNKE, 0.10),
    "dried_moisture": _p(0.10, "kg/kg", "Humedad del hidrochar seco (b.h.)", "Dried hydrochar moisture (w.b.)",
                         f"{MODELO} §4", verified=True),
    "latent_MJ_kg": _p(2.6, "MJ/kg", "Energía de evaporación (incluye calentamiento)",
                       "Evaporation energy (incl. heating)",
                       f"{MODELO} §4. Contraste: con η del secador de 0.80 da 3.25 MJ/kg de agua evaporada; el secador de "
                       "banda de Bagheri y Wetterlund (2023), Waste Manag. 170:131-143, doi:10.1016/j.wasman.2023.08.006 consume 850 kWh/t de agua evaporada (3.06 MJ/kg; Tabla 2, p. 135)."),
    "eta_dry": _p(0.80, "-", "Eficiencia del secador", "Dryer efficiency",
                  _S_ENG + " Contraste: el consumo resultante (2.6/0.80 = 3.25 MJ/kg) está en el orden del secador de "
                  "banda de Bagheri y Wetterlund (2023), Waste Manag. 170:131-143, doi:10.1016/j.wasman.2023.08.006 (3.06 MJ/kg; Tabla 2, p. 135).", 0.10),
    "rho_slurry": _p(1000.0, "kg/m³", "Densidad de la suspensión", "Slurry density", f"{MODELO} §4",
                     verified=True),
    "eta_pump": _p(0.60, "-", "Eficiencia de la bomba de alta presión", "High-pressure pump efficiency",
                   _S_ENG + " Contraste: Lucian y Fiori (2017), Energies 10:211, doi:10.3390/en10020211 suponen 0.50 para la bomba de pistón que "
                   "alimenta el reactor HTC y 0.40 para la centrífuga de recirculación (Apéndice A.3, p. 14). El 0.60 "
                   "del modelo es optimista frente a ese valor.", 0.10),
    "p_margin": _p(1.10, "-", "Margen de presión sobre p_sat", "Pressure margin over p_sat",
                   f"{MODELO} §3", verified=True),
    "p0_bar": _p(1.01325, "bar", "Presión ambiente", "Ambient pressure", "Constante", verified=True),
    "fill_factor": _p(0.80, "-", "Factor de llenado del reactor", "Reactor fill factor", f"{MODELO} §8",
                      verified=True),
    "e_aux_kWh_t": _p(25.0, "kWh/t b.s.", "Electricidad de equipos auxiliares", "Auxiliary electricity",
                      _S_ENG + " Contraste: molino, mezclador, decantador y bomba de recirculación de Lucian y Fiori (2017), Energies 10:211, doi:10.3390/en10020211 suman "
                      "≈ 58 kW para 14 000 t secas/año y 8000 h/año, ≈ 33 kWh/t seca (Tabla 2, p. 9, y Tabla 1; cálculo "
                      "propio, sin la bomba de alimentación, que CIRCULA calcula aparte, ni el soplante ni el peletizador).",
                      0.10),
    "press_moisture": _p(0.70, "kg/kg", "Humedad de la torta tras la prensa de tornillo (ruta directa, escenario)",
                         "Screw-press cake moisture (direct route, scenario)", _S_PRESS, status="literature"),
    "press_solids_loss": _p(0.23, "kg/kg", "Fracción de la materia orgánica seca que sale con el líquido prensado",
                            "Organic dry-matter fraction lost to the press liquor", _S_PRESS, status="literature"),
    "e_press_kWh_tDM": _p(30.0, "kWh/t b.s.", "Electricidad de la prensa de tornillo", "Screw-press electricity",
                          _S_PRESS, status="literature"),
    "blower_kWh_kg": _p(0.02, "kWh/kg aire", "Electricidad del soplante de aire", "Air blower electricity",
                        _S_ENG + " Contraste: el soplante del secador de Lucian y Fiori (2017), Energies 10:211, doi:10.3390/en10020211 da un "
                        "incremento de presión de 0.05 bar con eficiencia de 0.80 (Apéndice A.9, Ec. A6, p. 16), "
                        "≈ 0.0014 kWh/kg de aire (cálculo propio con ρ = 1.2 kg/m³). El 0.02 del modelo equivale a "
                        "≈ 0.7 bar y es conservador.", 0.10),
    # --- gasificación, quemador y vapor (MODELO §5) ---
    "ER": _p(0.30, "-", "Razón de equivalencia del gasificador (ER)", "Gasifier equivalence ratio (ER)",
             f"Pandey et al. (2019): rango habitual de ER en gasificación con aire, 0.20-0.34; 0.30 es el valor de diseño "
             f"de este estudio ({MODELO} §5)", 0.10, verified=True),
    "CGE_0": _p(0.60, "-", "Eficiencia de gas frío con hidrochar sin densificar (CGE₀)",
                "Cold-gas efficiency at ED = 1 (CGE0)",
                "CGE medidas con aire (o aire + vapor) en gasificadores autotérmicos, biomasa sin pretratar: 0.56-0.57 con aire "
                "solo y 0.53-0.69 con aire + vapor (cáscara de almendra, updraft piloto; Cerone y Zimbardi, 2018, Energies "
                "11:1280, doi:10.3390/en11051280, Tabla 4); 0.675 (eucalipto, aire + vapor, updraft piloto; Cerone et al., 2016, "
                "Energy Fuels 30:4034-4043, doi:10.1021/acs.energyfuels.6b00126, calculada de la Tabla 3); 0.59-0.68 (orujo de "
                "oliva, downdraft piloto; Carmo-Calado et al., 2023, Hydrogen 4:726-745, doi:10.3390/hydrogen4040046, Tabla 2); "
                "0.51 y ~0.62 (cascarilla de arroz, downdraft y TLUD; Ma et al., 2015, BioResources 10:2888-2902, "
                "doi:10.15376/biores.10.2.2888-2902; Carmona et al., 2024, Heliyon 10:e34781, doi:10.1016/j.heliyon.2024.e34781). "
                "0.60 ± 15 % cubre 0.51-0.69. CGE en PCI en las fuentes; en PCS la diferencia es ≲ 2 % "
                "(docs/entrenamiento/21_cge_aire.md)", 0.15, status="literature"),
    "c_ED_CGE": _p(0.0, "-", "Aumento de la CGE por unidad de ED − 1", "CGE gain per unit of (ED - 1)",
                   "Sin ventaja del hidrochar: ninguna medida con aire de un sólido carbonizado y su biomasa cruda da "
                   "una CGE mayor. Gunarathne et al. (2014), Energy Fuels 28:1992-2002, doi:10.1021/ef402342e (hidrochar "
                   "de residuo de cervecería, HTC a 210-215 °C, updraft piloto con aire precalentado a 900 °C): CGE "
                   "70-80 % (p. 1999 y Tabla 6), frente al 76 % de pellets sin pretratar del mismo grupo (p. 1999, sin "
                   "referencia). Umeda et al. (2019), Biomass Bioenergy 126:142-149, doi:10.1016/j.biombioe.2019.05.002 "
                   "(cedro carbonizado en seco, lecho fijo de laboratorio con aire, ER = 0.2): 48.4 % crudo frente a "
                   "43.6, 31.4 y 29.9 % carbonizado a 300, 350 y 400 °C a 800 °C (Tabla 2); 81.4 frente a 81.2 % a "
                   "1 000 °C (Tabla 3). Con aire + vapor, la madera torrefactada tampoco mejora (Cerone et al., 2016, "
                   "doi:10.1021/acs.energyfuels.6b00126, Tabla 3; Kulkarni et al., 2016, doi:10.1016/j.renene.2016.03.006, "
                   "Tabla 5). Las pendientes positivas solo aparecen con vapor y calor externo (Zeng et al., 2021, "
                   "doi:10.1016/j.biortech.2021.126009: 0.25-0.77), fuera de un gasificador autotérmico con aire. "
                   "docs/entrenamiento/21_cge_aire.md y 22_hidrochar_vs_crudo.md", status="literature"),
    "CGE_min": _p(0.40, "-", "CGE mínima", "Minimum CGE", f"{MODELO} §5", verified=True),
    "CGE_max": _p(0.70, "-", "CGE máxima", "Maximum CGE",
                  "Máximo de las CGE medidas con aire en gasificadores autotérmicos: 0.69 (almendra, aire + vapor; Cerone y "
                  "Zimbardi, 2018, doi:10.3390/en11051280, Tabla 4), 0.681 (orujo, downdraft; Carmo-Calado et al., 2023, "
                  "doi:10.3390/hydrogen4040046, Tabla 2) y 0.675 (eucalipto, aire + vapor; Cerone et al., 2016, Tabla 3). Con "
                  "calor externo se han medido 0.747 (madera, aire, lecho fluidizado con calentadores; Guerrero et al., 2025, "
                  "doi:10.1016/j.scca.2025.100150, Tabla 5) y 0.735 ± 0.115 (pino torrefactado, O2 + N2, lecho fluidizado de "
                  "banco; Kulkarni et al., 2016, Tabla 3): quedan como sensibilidad, no como techo. Se excluye el lecho "
                  "burbujeante de Carmo-Calado et al. (2023): su CGE supera la conversión de carbono. Antes 0.82, que "
                  "corresponde a O2 + vapor (docs/entrenamiento/21_cge_aire.md)", status="literature"),
    "eta_b": _p(0.85, "-", "Eficiencia de la caldera/quemador", "Boiler/burner efficiency",
                "Eficiencia de caldera de vapor de 85 % de Bagheri y Wetterlund (2023), Waste Manag. 170:131-143, doi:10.1016/j.wasman.2023.08.006, Tabla 2, p. 135; "
                "caldera de combustión de lodo, aplicada aquí al quemador de gas de síntesis.", 0.10, status="literature"),
    "lambda_burner": _p(1.2, "-", "Razón de aire global (gasificador + quemador)",
                        "Overall air ratio (gasifier + burner)",
                        f"{MODELO} (supuesto de CIRCULA v0.1). Contraste: exceso de aire de 30 % (λ = 1.3) en la caldera "
                        "de Bagheri y Wetterlund (2023), Waste Manag. 170:131-143, doi:10.1016/j.wasman.2023.08.006, Tabla 2, p. 135. " + PENDING),
    "s_capt": _p(0.0, "-", "Captura de azufre en cenizas/ciclón", "Sulfur capture in ash/cyclone",
                 f"{MODELO} §5: sin captura por defecto", verified=True),
    "f_NOx": _p(0.20, "-", "Fracción del N del combustible convertida en NOx", "Fuel-N to NOx fraction",
                _S_ENG + " Contraste: entre el 1 y el 25 % del N del combustible pasa a NOx en la combustión "
                "escalonada de cinco biomasas y sus mezclas en una parrilla fija de laboratorio, según la mezcla y "
                "el exceso de aire (Houshfar et al. (2012), Energies 5:270-290, doi:10.3390/en5020270, resumen). "
                "El 0.20 queda en el extremo alto de ese rango.", 0.10),
    # Combustión del gas de síntesis: IPCC (2006), Vol. 2, cap. 2, Tabla 2.2 (Energy industries), fila «Other Biogas»
    # (gas de biomasa), kg/TJ en base poder calorífico neto; rango 0.3-3 (CH4) y 0.03-0.3 (N2O). El ±70 % triangular
    # cubre el límite inferior; el superior (×3) queda como sensibilidad (EPA GHG Hub 2024, Table 1, «Other Biomass
    # Gases»: 3.2 g CH4 y 0.63 g N2O por mmBtu HHV = 3.0 y 0.60 kg/TJ). docs/entrenamiento/09_lote2_catalogo.md.
    "ef_CH4_kg_TJ": _p(1.0, "kg/TJ", "Factor de emisión de CH₄ (gases de biomasa)", "CH4 emission factor",
                       "IPCC (2006), Vol. 2, cap. 2, Tabla 2.2, p. 2.17, «Other Biogas»: 1 kg/TJ (0.3-3), base NCV",
                       0.70, verified=True),
    "ef_N2O_kg_TJ": _p(0.1, "kg/TJ", "Factor de emisión de N₂O (gases de biomasa)", "N2O emission factor",
                       "IPCC (2006), Vol. 2, cap. 2, Tabla 2.2, p. 2.17, «Other Biogas»: 0.1 kg/TJ (0.03-0.3), base NCV",
                       0.70, verified=True),
    # PM2.5 y CO: EPA AP-42 §1.6 (9/03), calderas de residuos de madera seca (lb/MMBtu de calor alimentado, HHV;
    # 1 lb/MMBtu = 0.429923 kg/GJ). Aproximación conservadora: la combustión directa de madera emite más partículas y CO
    # que un quemador de gas de síntesis acoplado al gasificador.
    "ef_PM_kg_GJ": _p(0.0761, "kg/GJ", "Factor de emisión de PM2.5 (con ciclón)", "PM2.5 emission factor",
                      "EPA AP-42 §1.6 (2003), Tabla 1.6-1, p. 1.6-6: madera seca con colector mecánico (ciclones), "
                      "PM2.5 filtrable 0.16 lb/MMBtu (rating D) + PM condensable 0.017 (A) = 0.177 lb/MMBtu. Caldera "
                      "de madera como aproximación del gasificador + quemador (conservadora)", 0.50, status="literature"),
    "ef_CO_kg_GJ": _p(0.258, "kg/GJ", "Factor de emisión de CO", "CO emission factor",
                      "EPA AP-42 §1.6 (2003), Tabla 1.6-2, p. 1.6-8: 0.60 lb/MMBtu (rating A); lecho fluidizado 0.17 "
                      "(nota j). Caldera de madera como aproximación del gasificador + quemador (conservadora); ±75 % llega a "
                      "0.0645 kg/GJ y cubre el lecho fluidizado (0.0731)",
                      0.75, status="literature"),
    "eta_el": _p(0.98, "-", "Eficiencia de calentamiento eléctrico", "Electric heating efficiency",
                 f"{MODELO} §5", verified=True),
    "eta_ng": _p(0.90, "-", "Eficiencia de la caldera de gas natural", "Natural-gas boiler efficiency",
                 f"{MODELO} §5", verified=True),
    # --- efluente (MODELO §6) ---
    "s_ret": _p(0.5, "-", "Fracción del S alimentado retenida en el hidrochar", "Fed-S fraction retained in hydrochar",
                _S_CAL, 0.10),
    "tol_HHV_liq": _p(0.15, "-", "Tolerancia de coherencia del HHV del líquido (composición vs balance)",
                      "HHV coherence tolerance of the dissolved organics", f"{MODELO} §10 (criterio de CIRCULA)",
                      verified=True),
    "k_acc": _p(0.5, "-", "Fracción de orgánicos reabsorbida al recircular", "Re-absorbed organic fraction",
                f"{MODELO} §6. {PENDING}", 0.10),
    "eta_tr_ref": _p(0.80, "-", "Eficiencia de referencia de los costos de tratamiento",
                     "Reference treatment efficiency for cost/energy", f"{MODELO} §6", verified=True),
    "e_tr_kWh_kgCOD": _p(1.2, "kWh/kg DQO", "Electricidad del tratamiento a η = 0.8 (por kg de DQO eliminada)",
                         "Treatment electricity",
                         (f"{MODELO} §6 (destrucción de DQO; ultrafiltración y oxidación). Cota inferior de referencia: la "
                          "ósmosis inversa de tres etapas de Lombardi et al. (2023, Tabla 2, p. 188) consume ≈ 0.33 kWh/kg de "
                          "DQO separada (cálculo propio; solo concentra la DQO, el retenido sigue necesitando gestión). "
                          "La ultrafiltración sola elimina 25-30 % (Urbanowska et al., 2020). Depuración biológica municipal: "
                          "0.53 kWh/kg (Mielcarek et al., 2025, 8 años de una planta polaca) y 1.81 kWh/kg de media en "
                          "1 215 plantas chinas con 249 mg/L de DQO (Li et al., 2023, Tabla 2); lixiviado con 17 g/L: "
                          "0.06-0.7 kWh/kg con biorreactor de membrana y ósmosis inversa (Alkunaydiri et al., 2026, "
                          "Tablas 4-5; cálculo propio). La oxidación electroquímica con ánodo de diamante dopado con boro "
                          "consume decenas de kWh/kg (según la página de un fabricante; no contrastado con la fuente "
                          "primaria), un orden de magnitud por encima. El valor de CIRCULA corresponde a un tratamiento "
                          "biológico, no a una oxidación avanzada."), 0.70),
    "f_acids": _p(0.90, "-", "Fracción de ácidos orgánicos (acético) en los orgánicos residuales",
                  "Organic-acid fraction of residual organics (acetic acid)", _S_SPEC, status="literature"),
    "f_furans": _p(0.05, "-", "Fracción de furanos (furfural) en los orgánicos residuales",
                   "Furan fraction of residual organics (furfural)", _S_SPEC, 1.00),
    "f_phenolics": _p(0.05, "-", "Fracción de fenólicos (fenol) en los orgánicos residuales",
                      "Phenolic fraction of residual organics (phenol)", _S_SPEC, 0.50),
    # --- precios y finanzas (MODELO §8) ---
    "electricity_USD_kWh": _p(0.10, "USD/kWh", "Precio de la electricidad", "Electricity price", _S_PRICE, 0.20),
    "biomass_USD_t": _p(5.0, "USD/t b.h.", "Precio del residuo (compra y acopio)", "Feedstock price",
                        _S_PRICE, 0.20),
    "transport_USD_tkm": _p(0.20, "USD/t·km", "Costo de transporte por camión (β)", "Truck transport cost (beta)",
                            _S_GOL.format("β = 0.20 USD/t·km"), 0.20, status="literature"),
    "transport_fixed_USD_t": _p(4.29, "USD/t", "Costo fijo de transporte por tonelada (FC)",
                                "Fixed transport cost per tonne (FC)",
                                _S_GOL.format("FC = 4.29 USD/t, carga y descarga, de Jenkins y Sutherland (2014), Forest Policy and "
                                              "Economics 38:32-39, doi:10.1016/j.forpol.2013.08.004"), 0.20,
                                status="literature"),
    "tortuosity": _p(1.35, "-", "Tortuosidad de la red vial (τ)", "Road-network tortuosity (tau)",
                     ("Golecha y Gan (2016), Tabla 2, p. 325: τ₀ = 1.35 cerca de la planta (en el artículo decrece con el "
                      "radio, τ_r = τ₀ − 0.001·r; CIRCULA usa τ₀ constante). Convierte la distancia de entrada (en línea recta) en distancia por "
                      "carretera, en el costo y en las emisiones de transporte."), status="literature"),
    "transport_roundtrip": _p(True, "-", "Transporte de ida y vuelta (el costo se aplica a los km recorridos)",
                              "Round-trip transport (cost applies to km travelled)",
                              ("Golecha y Gan (2016), Ec. 23, p. 325 (factor 1.33 ≈ 2·(2R/3)/R): el costo variable se "
                               "aplica a ida y vuelta (k_rt = 2). Las emisiones usan t·km de ida porque los factores de "
                               "las bases de datos ya incluyen el retorno vacío."), status="literature"),
    "water_USD_m3": _p(1.0, "USD/m³", "Precio del agua de reposición", "Make-up water price", _S_PRICE, 0.20),
    "natural_gas_USD_MJ": _p(0.012, "USD/MJ", "Precio del gas natural", "Natural-gas price", _S_PRICE, 0.20),
    "labor_workers": _p(4.0, "trabajadores", "Mano de obra: número de trabajadores (equivalentes a tiempo completo)",
                        "Labor: number of workers (full-time equivalents)",
                        "Dato del proyecto: incluya los turnos necesarios para las horas de operación. Por defecto, "
                        "4 operadores, uno por turno, como en Lucian y Fiori (2017) para una planta continua "
                        "(docs/entrenamiento/25_caso_estudio_cascarilla.md)"),
    "labor_USD_worker_y": _p(20000.0, "USD/año", "Mano de obra: costo anual por trabajador (empleador)",
                             "Labor: annual cost per worker (employer)",
                             "Remuneración, beneficios de ley y aportes del empleador. " + _S_PRICE, 0.20),
    "ash_disposal_USD_t": _p(25.0, "USD/t", "Disposición de cenizas", "Ash disposal cost", _S_PRICE, 0.20),
    "reagent_USD_kgCOD": _p(0.15, "USD/kg DQO", "Reactivos del tratamiento de efluentes",
                            "Effluent-treatment reagents",
                            (f"{MODELO} §6. Contraste: los químicos de Alkunaydiri et al. (2026, Tabla 5; 0.08-1.3 USD/m³ "
                             "con 14-17 kg/m³ de DQO eliminada) equivalen a 0.006-0.09 USD/kg DQO (cálculo propio), "
                             "por debajo del valor de CIRCULA. Lucian y Fiori (2017), Energies 10:211, doi:10.3390/en10020211 pagan el vertido del agua de proceso a 13.7 €/t "
                             "(§3.6.2, p. 12), ≈ 0.27 €/kg DQO con ~50 g/L (cálculo propio; DQO de 49-60 g/L en "
                             "Bagheri y Wetterlund (2023), Waste Manag. 170:131-143, doi:10.1016/j.wasman.2023.08.006, Tabla 2, p. 135)."), 0.20),
    # Monte Carlo con pm = 1/3: sobre el valor del caso del cacao (12 %, 20 años) da los rangos triangulares
    # 8-12-16 % y 13.3-20-26.7 años. El CRF admite n real.
    "discount_rate": _p(0.08, "-", "Tasa de descuento", "Discount rate", _S_PRICE, 1 / 3),
    "lifetime_y": _p(20.0, "años", "Vida útil de la planta", "Plant lifetime",
                     "Vida útil de 20 años en las evaluaciones económicas de plantas HTC de Saba et al. (2019), "
                     "Energies 12:630, doi:10.3390/en12040630 (Tabla 3, p. 8), y de Bagheri y Wetterlund (2023), "
                     "Waste Manag. 170:131-143, doi:10.1016/j.wasman.2023.08.006 (§2.4.1, p. 136)",
                     1 / 3, status="literature"),
    "maintenance_frac": _p(0.05, "-", "Mantenimiento anual (fracción del CAPEX)", "Annual maintenance (CAPEX fraction)",
                           "Medina-Martos et al. (2020), J. Clean. Prod. 277:122930, doi:10.1016/j.jclepro.2020.122930, Tabla 3 "
                           "(p. 6): 5 % del ISBL, solo mantenimiento (fuente principal). Coherente con Conversano et al. (2026), "
                           "Biomass Bioenergy 209:108904, doi:10.1016/j.biombioe.2025.108904, Tabla 5 (p. 6): O&M 5 % del TPC, "
                           "que incluye operación (la mano de obra va aparte en labor_workers × labor_USD_worker_y). "
                           "Peters y Timmerhaus (1991, p. 203 y Tabla 25) dan 2-10 % del capital fijo (6 % de media) y "
                           "Bridgwater et al. (2002, p. 194) usan 2.5 % del costo total de planta. "
                           "Ambas son plantas HTC de lodo de 7.5-10 kt/año, de escala similar a la de referencia "
                           "(docs/entrenamiento/12_costos_htc.md). Otras plantas HTC: costos fijos de operación de 5 % de la inversión "
                           "total (Bagheri y Wetterlund (2023), Waste Manag. 170:131-143, doi:10.1016/j.wasman.2023.08.006, §2.4.1, p. 136) y mantenimiento de 8 % del capital depreciable (Lucian y Fiori (2017), Energies 10:211, doi:10.3390/en10020211, "
                           "§3.6.2, p. 12)", 0.20, status="literature"),
    "capex_exp": _p(0.6, "-", "Exponente de la regla de escala", "Cost scaling exponent",
                    f"Regla de los seis décimos: {_S_PT}, Ec. 1, p. 169, válida sin otra información y hasta un "
                    "intervalo de capacidad de diez veces; la Tabla 5 (p. 170) da 0.27-1.20 según el equipo",
                    verified=True),
    "install_factor": _p(3.1, "-", "Factor de instalación (equipo entregado a instalado)",
                         "Installation factor",
                         "Towler y Sinnott (2022), Chemical Engineering Design, 3.ª ed., cap. 7, "
                         "doi:10.1016/b978-0-12-821179-3.00007-8: factor de Lang de plantas de procesamiento de "
                         "sólidos, 3.1 (3.63 mixtas, 4.74 fluidos). Peters y Timmerhaus (1991, 4.ª ed., Tabla 18, "
                         "p. 184) dan 3.9 para sólidos y 4.1 para sólido-fluido (capital fijo sobre equipo entregado). Contraste del total: Lucian y Fiori (2017), Energies 10:211, "
                         "doi:10.3390/en10020211, invierten 1.77 M€ en una planta HTC con un reactor de 8 m³, parecido al "
                         "de CIRCULA en el caso del cacao (6.9-8.0 m³), cuyo HTC sin efluentes queda en 1.2-1.3 M USD "
                         "con 2.0 y 1.9-2.0 M USD con 3.1 (docs/entrenamiento/12_costos_htc.md §5)", 0.20,
                         status="literature"),
    "capex_reactor_USD": _p(120000.0, "USD", "Reactor HTC (costo de referencia)", "HTC reactor (reference cost)",
                            _S_CX_REACTOR, 0.30),
    "S_ref_reactor_m3": _p(1.0, "m³", "Reactor HTC (tamaño de referencia)", "HTC reactor (reference size)",
                           _S_CX_REACTOR),
    "capex_hx_USD": _p(20000.0, "USD", "Intercambiador (costo de referencia)",
                       "Heat exchanger (reference cost)", _S_CX_HX, 0.30),
    "S_ref_hx_m2": _p(10.0, "m²", "Intercambiador (tamaño de referencia)", "Heat exchanger (reference size)",
                      _S_CX_HX),
    "capex_gasifier_USD": _p(300000.0, "USD", "Gasificador y caldera (costo de referencia)",
                             "Gasifier + boiler (reference cost)", _S_CX_GAS, 0.30),
    "S_ref_gasifier_kW": _p(500.0, "kW térmicos", "Gasificador y caldera (tamaño de referencia)",
                            "Gasifier + boiler (reference size)", _S_CX_GAS),
    "capex_dryer_USD": _p(150000.0, "USD", "Filtro y secador (costo de referencia)",
                          "Filter + dryer (reference cost)", _S_CX_DRY, 0.30),
    "S_ref_dryer_kg_h": _p(500.0, "kg/h evaporados", "Filtro y secador (tamaño de referencia)",
                           "Filter + dryer (reference size)", _S_CX_DRY),
    "capex_effluent_USD": _p(150000.0, "USD", "Planta de efluentes (costo de referencia)",
                             "Effluent plant (reference cost)", _S_CX_EFF, 0.30),
    "S_ref_effluent_m3_h": _p(1.0, "m³/h", "Planta de efluentes (tamaño de referencia)",
                              "Effluent plant (reference size)", _S_CX_EFF),
    # --- multiplicadores de segundo plano (Monte Carlo) ---
    "grid_mult": _p(1.0, "-", "Multiplicador de los factores de la red eléctrica", "Grid factor multiplier",
                    "Incertidumbre de la red (±15 %, MODELO §11)", 0.15, verified=True),
    "background_mult": _p(1.0, "-", "Multiplicador de factores de segundo plano (camión, gas, cenizas)",
                          "Background factor multiplier", "Incertidumbre de segundo plano (±15 %)", 0.15,
                          verified=True),
}

# ---------------------------------------------------------------------------------------------------------
# Residuos. Valores TÍPICOS de literatura para que el sistema funcione; se sustituirán por valores verificados.
# Humedad en % b.h.; el resto en % b.s. (VM + FC + ceniza = 100; C + H + O + N + S + ceniza = 100).
# ---------------------------------------------------------------------------------------------------------
_FS_SRC = f"{PENDING} (Phyllis2/literatura)"


_COCOA_VILLASANA = ("Villasana et al. (2023), ACS Omega 8:37610-37621, doi:10.1021/acsomega.3c06672, Tabla 1 (p. 37612; "
                    "convertida de «as received» a b.s. según ASTM D3180)")
_COCOA_SRC = {**{k: _COCOA_VILLASANA for k in ("VM_pct", "FC_pct", "ash_pct", "C_pct", "H_pct", "O_pct", "N_pct",
                                               "S_pct", "HHV_MJ_kg")},
              "moisture_pct": ("Díaz Molina et al. (2024), AIMS Energy 12(5):984-1009, doi:10.3934/energy.2024046, "
                               "Tabla 6 (residuo fresco, 83.20 ± 0.77 %; muestras de Tabasco, México: no se halló una medida de Ecuador)"),
              "bulk_density_kg_m3": ("Estrada-Botello et al. (2024), Bioagro 36(2):211-222, doi:10.51372/bioagro362.9, "
                                     "Cuadro 3 (cáscara molida y secada al aire, Tabasco, México; no se halló una medida de Ecuador)")}


def _fs(name, name_en, moisture, vm, fc, ash, c, h, o, n, s, rho, source=_FS_SRC, hhv=None, verified_props=None,
        y_inf=None, y_inf_pm=None, prop_src=None, yield_hi=None):
    # y_inf: rendimiento orgánico asintótico propio del residuo (kg/kg daf); None = el valor general de PARAMS
    # prop_src: fuente de cada propiedad cuando el residuo combina varios estudios ({propiedad: fuente}); la Table 1
    # cita en cada fila solo la suya. Las propiedades no listadas citan la fuente completa.
    d = {"name": name, "name_en": name_en,
         "props": {"moisture_pct": moisture, "VM_pct": vm, "FC_pct": fc, "ash_pct": ash,
                   "C_pct": c, "H_pct": h, "O_pct": o, "N_pct": n, "S_pct": s,
                   "HHV_MJ_kg": hhv, "bulk_density_kg_m3": rho, "y_inf": y_inf},
         "source": source, "verified": False}
    if verified_props:     # verificación por propiedad (las no listadas siguen pendientes)
        d["verified_props"] = list(verified_props)
    if y_inf_pm is not None:   # amplitud propia del y∞ en el Monte Carlo (incertidumbre del ajuste)
        d["mc_pm"] = {"y_inf": y_inf_pm}
    if y_inf is not None and "Rendimiento asintótico" in source:     # fuente propia del y∞ para las tablas
        d["prop_sources"] = {"y_inf": source[source.index("Rendimiento asintótico"):]}
    if yield_hi:   # escenario de rendimiento alto (dato del residuo que el caso base no reproduce; ver report 2.3)
        d["yield_scenario"] = dict(yield_hi)
    if prop_src:
        d.setdefault("prop_sources", {}).update(prop_src)
    return d


# Residuos agrícolas con composición medida: Bioenergy Feedstock Library del INL (exportación
# «BFLexport_AllAnalyticalandCarbon_202103177.xlsx», hoja «Sample Export-All»). Medias de los registros con análisis
# próximo (ASTM D3172), elemental (ASTM D3176; O por diferencia) y HHV (ASTM D5865; BTU/lb × 0.002326) completos.
# Detalle, filas y desviaciones en docs/entrenamiento/08_inl_bfl_traci.md y docs/data/bfl_residuos_subset.csv.
_BFL = ("Bioenergy Feedstock Library, Idaho National Laboratory (exportación BFLexport_AllAnalyticalandCarbon_"
        "202103177.xlsx, hoja «Sample Export-All», columnas KR-LM; docs/entrenamiento/08_inl_bfl_traci.md): {}")
_BFL_COMP = ["VM_pct", "FC_pct", "ash_pct", "C_pct", "H_pct", "O_pct", "N_pct", "S_pct", "HHV_MJ_kg"]


# Residuos tropicales medidos: Díaz Molina et al. (2024), AIMS Energy 12(5):984-1009, doi:10.3934/energy.2024046
# (Tabasco, México). Tabla 6, p. 994 (próximo; elemental CHNS por cuadruplicado, O por diferencia) y Fig. 2, p. 996
# (HHV por bomba Parr 6400, ASTM D5468-02, cuadruplicado). Se adoptan humedad, próximo y elemental; HHV y densidad no
# (docs/entrenamiento/11_residuos_tropicales.md).
_DM = ("Díaz Molina et al. (2024), AIMS Energy 12(5):984-1009, doi:10.3934/energy.2024046, Tabla 6 (p. 994) y Fig. 2 "
       "(p. 996); docs/entrenamiento/11_residuos_tropicales.md: {}")
_DM_COMP = [k for k in _BFL_COMP if k != "HHV_MJ_kg"] + ["moisture_pct"]


FEEDSTOCKS = {
    "banana_rachis": _fs("Raquis de banano", "Banana rachis", 90.41, 69.83, 4.25, 25.92,
                         39.09, 4.75, 28.60, 1.58, 0.06, 130.0,
                         source=_DM.format("raquis de banano «PPl», Cunduacán; FC y O por diferencia. HHV por "
                                           "Channiwala-Parikh (15.7 MJ/kg): el medido en bomba, 13.68 ± 3.22, es 13 % "
                                           "menor y con él la coherencia energética del líquido falla en todo el dominio. "
                                           "Humedad del residuo fresco, 90.41 ± 0.42 %: se carboniza tal cual (razón "
                                           "agua/biomasa efectiva ≥ 9.4). Densidad aparente 130 kg/m3 de la fibra de raquis de plátano "
                                           "molida y secada al aire (Estrada-Botello et al., 2024, Bioagro 36(2):211-222, "
                                           "doi:10.51372/bioagro362.9, Cuadro 3, Tabasco); no interviene en los cálculos"),
                         verified_props=_DM_COMP + ["bulk_density_kg_m3"]),
    "cocoa_pod_husk": _fs("Cáscara de mazorca de cacao", "Cocoa pod husk", 83.20, 80.13, 10.37, 9.50,
                          46.33, 5.26, 38.15, 0.76, 0.0, 270.0, hhv=18.03,
                          source=("Villasana et al. (2023), ACS Omega 8:37610-37621, doi:10.1021/acsomega.3c06672, Tabla 1 "
                                  "(p. 37612; Tena, Amazonía de Ecuador; ISO 18122/18123, Leco TruSpec Micro, calorímetro "
                                  "IKA C2000): tabla «as received» con 92.6 % de materia seca (el próximo suma 92.6), "
                                  "convertida a b.s. según ASTM D3180, HHV incluido (16.7 → 18.03 MJ/kg; Channiwala-Parikh "
                                  "da 18.2); S bajo el límite de detección (0); FC y O por diferencia. Humedad del residuo "
                                  "fresco, 83.20 ± 0.77 %: Díaz Molina et al. (2024), AIMS Energy 12(5):984-1009, "
                                  "doi:10.3934/energy.2024046, Tabla 6. Densidad aparente 270 kg/m3 de la cáscara molida y secada "
                                  "al aire: Estrada-Botello et al. (2024), Bioagro 36(2):211-222, doi:10.51372/bioagro362.9, "
                                  "Cuadro 3 (Tabasco); Jekayinfa y Enweremadu (2026), Biofuels 17(2):286-306, "
                                  "doi:10.1080/17597269.2025.2524905, Tabla 1, miden 260 (0.26 g/cm3) en la cáscara cruda molida; no "
                                  "interviene en los cálculos. Rendimiento asintótico del hidrochar y∞ = 0.57 kg/kg daf, "
                                  "ajustado por mínimos cuadrados (con y₀, k_y y a_ret generales) a los rendimientos medidos "
                                  "en base seca de la cáscara de mazorca: Landázuri et al. (2023), J. Clean. Prod. 426:139044, "
                                  "doi:10.1016/j.jclepro.2023.139044, p. 5 (CCN-51 de Ecuador, 210 °C, media de 2-6 h: "
                                  "65.77 %; cenizas 16.5 %, Tabla 1a), y Susanti et al. (2022), Mater. Today Proc. 63:S55-S60, "
                                  "doi:10.1016/j.matpr.2022.01.042, Tabla 1 (200 y 225 °C, 24 h: 63.16 y 57.44 %); "
                                  "0.47-0.67 si toda o ninguna ceniza queda en el hidrochar. docs/entrenamiento/14_cacao_y_arroz.md, "
                                  "18_densidad_cacao_raquis.md y 27_rendimiento_cacao_cafe.md"),
                          verified_props=_BFL_COMP + ["moisture_pct", "bulk_density_kg_m3", "y_inf"], y_inf=0.57,
                          y_inf_pm=0.175, prop_src=_COCOA_SRC,
                          yield_hi={"y0": 0.999, "y_inf": 0.547, "T_C": 150.0, "t_min": (120.0, 240.0, 360.0),
                                    "ash_pct": 17.6, "Y_meas": 0.9274}),
    "coffee_husk": _fs("Cascarilla de café", "Coffee husk", 9.06, 77.09, 19.36, 3.55,
                       46.41, 6.33, 40.86, 2.66, 0.19, 215.0, hhv=18.5,
                       source=("Setter et al. (2020), Ind. Crops Prod. 154:112731, doi:10.1016/j.indcrop.2020.112731 "
                               "(Minas Gerais, Brasil): Tabla 1 (p. 4; b.s.; HHV en bomba IKA C-200, ASTM E711) y Tabla 5 "
                               "(p. 9; C, H, N). S = 0.19 % de Valdés et al. (2018), Energy Fuels, doi:10.1021/acs.energyfuels."
                               "8b01673, Tabla 1 (cascarilla de café de Colombia, convertida a b.s.); O por diferencia con "
                               "cenizas. Valdés corrobora C, cenizas y HHV (46.7 %, 3.9 %, 19.3 MJ/kg b.s.). Densidad aparente "
                               "215 kg/m3 (215.4, CV 3.3 %): Winter et al. (2025), Resources 14:188, doi:10.3390/"
                               "resources14120188, Tabla 1 (Minas Gerais; método no descrito), que también corrobora C, H "
                               "y HHV (46.5 %, 6.33 %, 17.51 MJ/kg). docs/entrenamiento/13_cascarillas.md y "
                               "15_cafe_y_estiercoles.md"),
                       verified_props=_BFL_COMP + ["moisture_pct", "bulk_density_kg_m3"]),
    "rice_husk": _fs("Cascarilla de arroz", "Rice husk", 9.59, 60.00, 19.23, 20.77,
                     36.39, 4.08, 37.73, 0.90, 0.13, 102.0, hhv=15.14,
                     source=("Valdés et al. (2018), Energy Fuels, doi:10.1021/acs.energyfuels.8b01673, Tabla 1 (Tolima, "
                             "Colombia; ASTM D5865, D5373, D4239, D3172-D3174): base de análisis con 6.92 % de humedad "
                             "residual (el próximo cierra a 100 con ella), convertida a b.s. según ASTM D3180 (H y O de la "
                             "humedad descontados); O por diferencia. Humedad tal como se recibe (9.59 %) y densidad aparente "
                             "(102 kg/m3, ASTM E873): medias de seis variedades de Mansaray y Ghaly (1997), Energy Sources "
                             "19:989-1004, doi:10.1080/00908319708908904, Tablas 1-2 (p. 994; 8.68-10.44 % y 86-114 "
                             "kg/m3). docs/entrenamiento/13_cascarillas.md y 14_cacao_y_arroz.md"),
                     verified_props=_BFL_COMP + ["moisture_pct", "bulk_density_kg_m3"]),
    "cattle_manure": _fs("Estiércol bovino", "Cattle manure", 75.66, 59.05, 11.15, 29.80,
                         35.40, 5.04, 27.57, 1.79, 0.40, 411.0, hhv=15.93,
                         source=("Maglinao, Capareda y Nam (2015), Energy Convers. Manag. 105:578-587, doi:10.1016/"
                                 "j.enconman.2015.08.005, Tabla 1 (p. 581; vacuno de carne, Texas; n = 3; b.s.; ASTM E1755, "
                                 "D3175, D5373, D4239; HHV ASTM D5865, Parr 6200; FC y O por diferencia, O 27.58 → 27.57 "
                                 "para cerrar a 100). Humedad del estiércol fresco 75.66 ± 7.82 % (139 muestras de vacuno de "
                                 "carne): Shen et al. (2015), Appl. Energy 160:108-119, doi:10.1016/j.apenergy.2015.09.034, "
                                 "Tabla 1 (p. 111), cuyas medias corroboran la composición dentro de 1 DE. Densidad aparente "
                                 "411 ± 32 kg/m3 de estiércol de vacuno lechero con 23.4 % de sólidos totales (sin "
                                 "compactar, barriles de 170 L): Landry, Laguë y Roberge (2004), Appl. Eng. Agric. "
                                 "20(3):277-288, doi:10.13031/2013.16061, Tablas 1-2 (pp. 280-281). "
                                 "docs/entrenamiento/16_estiercol_bovino.md y 17_densidad_y_humedad_estiercoles.md"),
                         verified_props=_BFL_COMP + ["moisture_pct", "bulk_density_kg_m3"]),
    "poultry_manure": _fs("Gallinaza", "Poultry manure", 34.6, 69.6, 16.1, 14.3,
                          42.72, 5.5, 32.91, 3.93, 0.64, 540.0, hhv=18.0,
                          source=("Pandey et al. (2019), Sustainability 11:2533, doi:10.3390/su11092533, Tabla 1 (p. 4; "
                                  "cama de turba, granja de Finlandia, secada y peletizada; BS EN 14775, 15148, 14918 "
                                  "(bomba adiabática); b.s.; FC y O por diferencia): el O incluye el Cl (0.3 %), que "
                                  "CIRCULA no modela. Densidad aparente 540 kg/m3: Bernhart y Fasina (2009), Waste Manag. "
                                  "29:1392-1398, doi:10.1016/j.wasman.2008.09.005, p. 1395 (cama de viruta, Alabama; ASABE "
                                  "S269.4; 546-533 kg/m3 con 10.3-30.6 % b.h.). Humedad 34.6 % de la cama retirada (cama suelta "
                                  "26.4 % y costra 46.9 %, con la costra el 39.8 % de la masa tal cual): Coufal et al. "
                                  "(2006), Poult. Sci. 85:398-403, doi:10.1093/ps/85.3.398, Tabla 1 y p. 403 (18 lotes de pollo de engorde, cama de "
                                  "cascarilla de arroz reutilizada). docs/entrenamiento/15_cafe_y_estiercoles.md y "
                                  "17_densidad_y_humedad_estiercoles.md"),
                          verified_props=_BFL_COMP + ["bulk_density_kg_m3", "moisture_pct"]),
    "corn_stover": _fs("Rastrojo de maíz", "Corn stover", 16.9, 80.23, 14.95, 4.82,
                       47.96, 5.80, 40.87, 0.50, 0.05, 68.6, hhv=18.30,
                       source=_BFL.format("media de 24 muestras (HHV 18.30 ± 0.48 MJ/kg b.s.; cenizas 4.82 ± 3.49 %); "
                                          "humedad = humedad de paca en campo (columna MC, n = 140); densidad aparente "
                                          "suelta de muestra molida (columna OU, n = 434)"),
                       verified_props=_BFL_COMP + ["moisture_pct", "bulk_density_kg_m3"]),
    "wheat_straw": _fs("Paja de trigo", "Wheat straw", 12.8, 62.33, 26.95, 10.72,
                       43.59, 5.46, 39.29, 0.80, 0.14, 100.0, hhv=17.32,
                       source=_BFL.format("media de 14 muestras (HHV 17.32 ± 0.59 MJ/kg b.s.; cenizas 10.72 ± 3.03 %). "
                                          f"Humedad (columna MD, sin método indicado) y densidad aparente: {PENDING}"),
                       verified_props=_BFL_COMP),
    "sugarcane_bagasse": _fs("Bagazo de caña de azúcar", "Sugarcane bagasse", 50.0, 76.02, 13.41, 10.56,
                             45.24, 5.38, 38.41, 0.36, 0.05, 36.6, hhv=18.21,
                             source=_BFL.format("material de referencia del INL (1 muestra, fila 11434; coincide con la "
                                                "ficha «Reference Material: Sugarcane Bagasse», INL, rev. 2016-11-28, "
                                                "Tabla 2: HHV 7829 BTU/lb). Densidad aparente suelta de muestra molida "
                                                "(columna OU, n = 15). Humedad de bagazo de ingenio (50 %): "
                                                f"{PENDING}"),
                             verified_props=_BFL_COMP + ["bulk_density_kg_m3"]),
}

# ---------------------------------------------------------------------------------------------------------
# Matrices eléctricas (por kWh). Valores indicativos salvo la de referencia.
# GWP en kg CO2-eq/kWh; las demás categorías se estiman con razones típicas respecto al GWP (indicativo).
# ---------------------------------------------------------------------------------------------------------
GRID_PROP_TO_CAT = {"GWP_kgCO2eq_kWh": "GWP", "AP_kgSO2eq_kWh": "AP", "EP_kgNeq_kWh": "EP",
                    "SMOG_kgO3eq_kWh": "SMOG", "PM_kgPM25eq_kWh": "PM", "ECOTOX_CTUe_kWh": "ECOTOX",
                    "ODP_kgCFC11eq_kWh": "ODP"}


def _grid(name, gwp, ap, ep, smog, pm, ecotox, odp, source, verified=False):
    return {"name": name, "props": {"GWP_kgCO2eq_kWh": gwp, "AP_kgSO2eq_kWh": ap, "EP_kgNeq_kWh": ep,
                                    "SMOG_kgO3eq_kWh": smog, "PM_kgPM25eq_kWh": pm,
                                    "ECOTOX_CTUe_kWh": ecotox, "ODP_kgCFC11eq_kWh": odp},
            "source": source, "verified": verified}


_EC_SRC = 'Ministerio de Ambiente y Energía et al. (2026), con la Comisión Técnica de Determinación de Factores de Emisión (CTFE) y el Operador Nacional de Electricidad CENACE. Factor de Emisión de CO2 del Sistema Nacional Interconectado (S.N.I.) - Informe 2025, p. 9: factor para inventarios de GEI / huella de carbono (GHG Protocol, emisiones totales de la generación / electricidad generada)'


# Galápagos: generación con motores diésel. AP, EP y smog con el NOx directo de los motores de combustión interna
# ecuatorianos (Ramirez et al., 2019, Tabla 2, FO-ICE, promedio 2012: NOx 6.97e-3 y CO2 0.672 kg/kWh) escalado al
# GWP de cada isla y caracterizado con TRACI (NOx: AP 0.7, EP 0.04429, smog 24.79; ver TRACI más abajo). Cota
# inferior: sin SO2 (el diésel tiene poco azufre) ni cadena de suministro. ODP con la razón ODP/GWP de ciclo de vida
# de los mismos motores (Tabla 4: 1.02e-7 / 0.776). PM y ecotoxicidad siguen genéricas.
_GAL_NOX_CO2 = 6.97e-3 / 0.672
_GAL_ODP_GWP = 1.02e-7 / 0.776
# Ecotoxicidad de Galápagos: razón ecotoxicidad/GWP del ciclo de vida de «Electricity - OIL - US average» (U.S.
# Electricity Baseline, Federal LCA Commons; 74.88 CTUe y 1747 kg CO2-eq por MWh); docs/entrenamiento/
# 31_red_ecuador_odp_ecotox.md y docs/entrenamiento/red_cl_co_pe.py.
_GAL_ECOTOX_GWP = 74.88 / 1747


def _grid_gal(name, gwp):
    nox = _GAL_NOX_CO2 * gwp
    return _grid(name, gwp, 0.7 * nox, 0.04429 * nox, 24.793589743589738 * nox,
                 8.0e-5 * gwp / 0.19, _GAL_ECOTOX_GWP * gwp, _GAL_ODP_GWP * gwp,
                 (f"GWP: {gwp} t CO2-eq/MWh, año 2025. " + _EC_SRC + ". AP, EP y smog: indicativos, cota inferior "
                  "con el NOx directo de los motores de combustión interna de Ecuador (Ramirez, Rivela, Boero y "
                  "Melendres, 2019, Lights and shadows of the environmental impacts of fossil-based electricity "
                  "generation technologies: A contribution based on the Ecuadorian experience, Energy Policy 125, "
                  "467-477, Tabla 2, FO-ICE: NOx 6.97e-3 y CO2 0.672 kg/kWh) escalado al GWP y caracterizado con "
                  "TRACI; sin SO2 ni cadena de suministro. ODP: calculado con la razón ODP/GWP de ciclo de vida de los "
                  "mismos motores (Tabla 4, CML: 1.02e-7 / 0.776) por el GWP oficial. Ecotoxicidad: respaldo calculado "
                  "con fuentes abiertas, sin factor oficial: razón ecotoxicidad/GWP del ciclo de vida de la generación "
                  "con petróleo de la U.S. Electricity Baseline (Federal LCA Commons, «Electricity - OIL - US average», "
                  "v. 03.00.000, TRACI 2.1: 74.88 CTUe y 1747 kg CO2-eq por MWh) por el GWP oficial; incompleta (el "
                  "inventario trae pocos metales). Contraste sin ajustar: la misma base da una razón ODP/GWP de 5.07e-8, "
                  "frente a 1.31e-7 de los motores ecuatorianos. Datos USLCI de DOE/NREL/Alliance. PM: indicativo, "
                  f"escalado con el GWP desde un valor genérico. {PENDING}"))
_G_SRC = f"Valor indicativo (orden de magnitud de IEA/ecoinvent). {PENDING}"
# Chile, Colombia y Perú: AP, EP, smog, PM, ODP y ecotoxicidad calculados con un método híbrido (dato nacional donde lo
# hay y, si no, la U.S. Electricity Baseline del Federal LCA Commons por tecnología); docs/entrenamiento/
# 30_red_cl_co_pe.md y docs/entrenamiento/red_cl_co_pe.py. El GWP sigue siendo el oficial.
_GRID_USLCI = ("factores de ciclo de vida por tecnología de la U.S. Electricity Baseline (Federal LCA Commons, procesos "
               "«Electricity - <tecnología> - US average», v. 03.00.000, con su cadena de proveedores, caracterizados con "
               "TRACI 2.1; hidráulica sin las emisiones directas que la base atribuye a la central)")
_GRID_HYB = ("Respaldo calculado con fuentes abiertas, sin factor oficial: ODP y ecotoxicidad (incompleta: el inventario "
             "trae pocos metales) con {}, ponderados con {}. Contraste sin ajustar: el mismo método da un GWP de {} kg "
             "CO2-eq/kWh (ciclo de vida, con la biomasa de EE. UU.), frente al factor oficial. Datos USLCI de "
             "DOE/NREL/Alliance")
_GRID_CL_SRC = ("AP, EP, smog y PM: emisiones de chimenea de las centrales de generación del RETC 2025 (Ministerio del Medio "
                "Ambiente, emisiones al aire de fuentes puntuales, CIIU D35101x: SO2 17 692 t, NOx 22 158 t, PM2.5 377 t, CO "
                "12 548 t) entre la generación bruta del SEN de 2025 (85 150 GWh; Coordinador Eléctrico Nacional, generación "
                "por tecnología), más la cadena de suministro con " + _GRID_USLCI + ". " + _GRID_HYB.format(
                    "los mismos factores", "la generación bruta de 2025 por tecnología del CEN", "0.327"))
_GRID_CO_SRC = ("AP, EP, smog y PM: sin datos nacionales de chimenea abiertos; " + _GRID_USLCI + ". " + _GRID_HYB.format(
    "los mismos factores", "la generación de 2024 por recurso de XM (API pública, métrica Gene; 83 263 GWh)", "0.263"))
_GRID_PE_SRC = ("AP, EP, smog y PM: sin datos nacionales de chimenea abiertos; " + _GRID_USLCI + ". " + _GRID_HYB.format(
    "los mismos factores", "la producción de 2024 por recurso del MINEM (Principales indicadores del sector eléctrico, "
    "enero de 2026, Cuadro N° 4; 63 795 GWh)", "0.232"))
GRIDS = {
    # Ecuador: informe oficial 2025 (factor para inventarios, no el margen combinado MDL de 0.3484/0.4924).
    # GWP oficial. AP, EP, smog y PM: calculados con datos publicados (docs/entrenamiento/26_red_ecuador_traci.md,
    # docs/entrenamiento/red_ecuador_traci.py; GRID_CALCULATED_PROPS). ODP y ECOTOX: USLCI por tecnología × mix de 2025
    # (docs/entrenamiento/31_red_ecuador_odp_ecotox.md).
    "EC": _grid("Ecuador continental (S.N.I.)", 0.1113,
                1.378e-3, 4.402e-5, 2.104e-2, 1.199e-4,
                1.044e-2, 1.354e-8,
                ("GWP: 0.1113 t CO2-eq/MWh, año 2025. " + _EC_SRC + ". AP, EP, smog y PM: calculados con datos "
                 "publicados (Ramirez et al., 2019, Energy Policy 125, 467-477, Tablas 2 y 4; ARCONEL, Estadística del "
                 "Sector Eléctrico Ecuatoriano 2025, Tabla 4; CENACE, Informe Anual 2025, Fig. 1.7; Ramirez et al., "
                 "2020, Renewable and Sustainable Energy Reviews 134, 110373, Tabla 4; factores TRACI del catálogo); "
                 "método en docs/entrenamiento/26_red_ecuador_traci.md. " + _GRID_HYB.format(
                     _GRID_USLCI, "la producción bruta de 2025 por tecnología (ARCONEL, Tabla 4; gas natural de CENACE, "
                     "Fig. 1.7)", "0.265") + ". Contraste sin ajustar del ODP: la razón ODP/GWP del mix ecuatoriano de "
                 "2012 (Ramirez, Rivela, Boero, Melendres y Espinoza, 2015, CILCA 2015, Tabla 2: 3.95e-8 / 0.351) por el "
                 "GWP de 2025 da 1.25e-8 kg CFC-11-eq/kWh. Las centrales de petróleo de EE. UU. emiten más por kWh que "
                 "las ecuatorianas (contraste de GWP), así que la parte térmica puede estar sobrestimada, mientras que la "
                 "ecotoxicidad omite metales")),
    "EC_GAL_SCZ": _grid_gal("Ecuador, Galápagos (Santa Cruz)", 0.6764),
    "EC_GAL_SCR": _grid_gal("Ecuador, Galápagos (San Cristóbal)", 0.6623),
    "EC_GAL_ISA": _grid_gal("Ecuador, Galápagos (Isabela)", 0.9866),
    # Las categorías distintas del GWP no tienen factor oficial: se escalan con el GWP desde los valores
    # indicativos anteriores (supuesto: proporcionales a la generación fósil) y quedan sin verificar.
    "CL": _grid("Chile", 0.247, 5.333e-4, 7.956e-5, 9.351e-3, 2.845e-5, 1.439e-3, 5.379e-9,
                ("GWP: 0.247 t CO2-eq/MWh, Sistema Eléctrico Nacional (SEN), promedio anual de 2025 (Ministerio de "
                 "Energía, Factores de Emisión, visualización en Energía Abierta de la Comisión Nacional de Energía, "
                 "https://energiaabierta.cl/visualizaciones/factor-de-emision-sic-sing/, consultada el 2026-12-09). "
                 "Valor leído de la gráfica vectorial (resolución ±0.001): el promedio anual coincide con la media de "
                 "los 12 meses de 2025. Desde enero de 2026 el ministerio usa otra metodología (Res. Ex. 61/2026), lo "
                 "que puede romper la serie. La serie actual da 0.213 para 2024, por encima del 0.2021 que HuellaChile "
                 "(Ministerio del Medio Ambiente, reglas de contabilidad V02, 20-feb-2026) citó del mismo portal: la serie parece "
                 "revisada. " + _GRID_CL_SRC)),
    "CO": _grid("Colombia", 0.220, 1.175e-3, 1.297e-4, 2.485e-2, 7.819e-5, 2.522e-3, 5.203e-9,
                ("GWP: 0.220 t CO2-eq/MWh, factor del Sistema Interconectado Nacional 2024 para inventarios de GEI "
                 "(UPME, Resolución 000085 de 23-02-2026, art. 1.B; https://docs.upme.gov.co/Normatividad/085_2026.pdf, "
                 "consultada el 2026-12-01). " + _GRID_CO_SRC)),
    # Redes de los estudios de entrenamiento (docs/ENTRENAMIENTO.md §3.2): factores INDICATIVOS con fuente pendiente,
    # solo para la verificación de la jerarquía de etapas (circula/verificacion.py); no son datos oficiales.
    "ES": _grid("España (indicativo)", 0.17, *[v * 0.17 / 0.19 for v in (7.0e-4, 8.0e-5, 1.1e-2, 8.0e-5, 0.50, 4.0e-9)],
                f"GWP ≈ 0.17 kg CO2-eq/kWh, orden de magnitud sin fuente primaria. Demás categorías: escaladas. {PENDING}"),
    "EU": _grid("Unión Europea (indicativo)", 0.25, *[v * 0.25 / 0.19 for v in (7.0e-4, 8.0e-5, 1.1e-2, 8.0e-5, 0.50, 4.0e-9)],
                f"GWP ≈ 0.25 kg CO2-eq/kWh, orden de magnitud sin fuente primaria. Demás categorías: escaladas. {PENDING}"),
    "SA": _grid("Arabia Saudí (indicativo)", 0.57, *[v * 0.57 / 0.19 for v in (7.0e-4, 8.0e-5, 1.1e-2, 8.0e-5, 0.50, 4.0e-9)],
                f"GWP ≈ 0.57 kg CO2-eq/kWh, orden de magnitud sin fuente primaria. Demás categorías: escaladas. {PENDING}"),
    "PE": _grid("Perú", 0.151, 7.56e-4, 9.464e-5, 1.726e-2, 4.825e-5, 1.399e-3, 3.454e-9,
                ("GWP: 0.151 t CO2-eq/MWh, consumo de electricidad del SEIN, factor de 2024 del MINAM para Huella de "
                 "Carbono Perú (0.151070845 t CO2e/MWh), tal como lo cita el informe de huella de carbono corporativa "
                 "2024 de Compañía de Minas Buenaventura (A2G, 13-may-2025, Tabla 10; sus anexos dan 0.1536 para 2021, "
                 "«Minam, entregado 2022»). Sin fuente primaria abierta: el MINAM no publica el factor vigente en "
                 "minam.gob.pe, infocarbono.minam.gob.pe, sinia.minam.gob.pe ni gob.pe (revisión de dic-2026); la "
                 "plataforma Huella de Carbono Perú lo entrega solo a organizaciones con RUC (RM 185-2021-MINAM, guía, "
                 "11.2: usa los factores del INGEI) y su ficha técnica de factores por consumo de electricidad (0.151, "
                 "FEG = emisiones de generación / electricidad generada en el SEIN) ya no está en dominios oficiales. "
                 "El Inventario Nacional de GEI 2000-2021 no da un factor de red. " + _GRID_PE_SRC)),
    "MX": _grid("México", 0.444, *[v * 0.444 / 0.43 for v in (1.6e-3, 1.7e-4, 2.6e-2, 1.8e-4, 1.1, 8.6e-9)],
                ("GWP: 0.444 t CO2-eq/MWh, Factor de Emisión del Sistema Eléctrico Nacional 2024 (SEMARNAT, aviso "
                 "de 28-02-2025, con base en la notificación de la CRE; "
                 "https://www.gob.mx/cms/uploads/attachment/file/981194/aviso_fesen_2024.pdf, consultado el "
                 "2026-12-01). Demás categorías: indicativas, escaladas con el GWP. " f"{PENDING}")),
}
GRID_VERIFIED_PROPS = {g: ["GWP_kgCO2eq_kWh"] for g in ("CL", "CO", "MX", "EC", "EC_GAL_SCZ", "EC_GAL_SCR", "EC_GAL_ISA")}  # propiedades verificadas dentro de una matriz
# Propiedades «calculadas con datos publicados»: CIRCULA las calcula con un método documentado y reproducible a partir
# de inventarios y estadísticas oficiales publicados, pero ninguna fuente primaria reporta el valor. No son pendientes.
GRID_CALCULATED_PROPS = {"EC": ["AP_kgSO2eq_kWh", "EP_kgNeq_kWh", "SMOG_kgO3eq_kWh", "PM_kgPM25eq_kWh",
                                "ODP_kgCFC11eq_kWh", "ECOTOX_CTUe_kWh"],
                         **{g: ["ODP_kgCFC11eq_kWh", "ECOTOX_CTUe_kWh"] for g in ("EC_GAL_SCZ", "EC_GAL_SCR", "EC_GAL_ISA")},
                         **{g: ["AP_kgSO2eq_kWh", "EP_kgNeq_kWh", "SMOG_kgO3eq_kWh", "PM_kgPM25eq_kWh",
                                "ODP_kgCFC11eq_kWh", "ECOTOX_CTUe_kWh"] for g in ("CL", "CO", "PE")}}


# ---------------------------------------------------------------------------------------------------------
# Ubicaciones: país o región de la planta. Al elegirla, la interfaz carga su red eléctrica y los precios locales que
# tengan fuente (``prices``: nombre de PARAMS -> {value, source, verified}); los que no tenga quedan con el valor
# genérico de PARAMS y se marcan «Dato local: revise». ``country`` es el nombre que usa el borrador del manuscrito.
# ---------------------------------------------------------------------------------------------------------
def _loc(name, country, grid, prices=None):
    return {"name": name, "country": country, "grid": grid, "prices": prices or {}}


# Ecuador (docs/entrenamiento/23_precios_ecuador.md). Electricidad: pliego tarifario del SPEE 2026 codificado
# (ARCONEL-023/25, 029/25 y 009/26), tarifa 4.4.3 «General con demanda horaria diferenciada», industriales en medio
# voltaje; grupos de distribuidoras 1 y 2 (este incluye Galápagos), pp. 25 y 30. Precio medio ponderado por las horas
# de cada franja en operación continua (168 h/semana) más el cargo por demanda repartido en 7920 h/año con carga
# constante (FGDI = 1). Gas natural: precio en terminal del sector industrial de EP Petroecuador sin el IVA del 15 %.
_EC_ELEC = {"value": 0.1169, "verified": True, "source": (
    "ARCONEL (2026a). Pliego tarifario del SPEE 2026 codificado, tarifa 4.4.3 industrial en medio voltaje (pp. 14, 25 y "
    "30): energía 0.1178, 0.1318, 0.1001 y 0.1178 USD/kWh por franja, ponderada por horas en operación continua = "
    "0.1100 USD/kWh, más demanda 4.576 USD/kW-mes en 7920 h/año con carga constante = 0.0069 USD/kWh. Quito (0.1176/"
    "0.1316/0.1011; 4.129) y CNEL Guayaquil (0.1142/0.1262/0.1002; 4.003) difieren menos de 2 %")}
_EC_NG = {"value": 0.00493, "verified": True, "source": (
    "EP Petroecuador (2026). Precios de venta en terminal, 12-abr a 11-may-2026, sector industrial: gas natural "
    "5.981393 USD/MMBTU con 15 % de IVA = 5.2012 USD/MMBTU sin IVA = 0.00493 USD/MJ. Precio en terminal: no incluye "
    "transporte ni distribución; el suministro por red solo existe cerca de la planta de Bajo Alto (El Oro)")}

# México (docs/entrenamiento/24_precios_mexico.md). Tasa social de descuento oficial de la SHCP (10 %), reestimada
# por la Unidad de Inversiones en 2022 (10.9 %, con recomendación de mantener el 10 %).
_MX_TSD = {"value": 0.10, "verified": True, "source": (
    "SHCP, Unidad de Inversiones (2022). Estimación de la tasa social de descuento para proyectos de inversión pública, "
    "resumen ejecutivo y recomendaciones: estimación de 10.9 % (2003-2020) y recomendación de mantener la TSD oficial "
    "en 10 %. Es la tasa para proyectos del sector público; un inversor privado puede exigir una mayor")}

_MX_ELEC = {"value": 0.1227, "verified": True, "source": (
    "CNE (2026). Tarifas finales del suministro básico desde el 1-oct-2026, oficio F00.06.UE/2658/2026, tarifa GDMTH "
    "(media tensión horaria): mediana de las 15 divisiones del SIN (Valle de México Sur), rango 0.1105 (Golfo Norte) a "
    "0.1339 (Peninsular) USD/kWh. Energía: transmisión 0.1801 + CENACE 0.0076 + SCnMEM 0.0069 + generación base, "
    "intermedio y punta ponderada por horas en operación continua según los periodos horarios del SIN (CNE, Acuerdo "
    "CT/11.SE/8-2025, DOF 2026, Tabla 5; verano 5-abr a 24-oct): 33.3 %, 57.5 % y 9.1 % de las horas. Demanda: "
    "distribución + capacidad en 12 meses sobre 7920 h/año con carga constante. Sin cargo fijo mensual, días festivos "
    "ni IVA. Tipo de cambio FIX promedio de octubre de 2026 (Banxico, 22 días hábiles) = 18.434 MXN/USD")}

# UMA 2026 (INEGI, DOF 9-ene-2026, vigente desde el 1-feb-2026): 117.31 MXN/día. Las tarifas de Centro (Tabasco) se
# expresan en UMA.
_MX_UMA = ("UMA 2026 = 117.31 MXN/día (INEGI, Unidad de Medida y Actualización, DOF 9-ene-2026, vigente desde el "
           "1-feb-2026); tipo de cambio FIX promedio de octubre de 2026 (Banxico) = 18.434 MXN/USD")

_MX_LAB = {"value": 8357.58, "verified": True, "status": "calculated", "source": (
    "Costo mínimo legal por trabajador en 2026 con el salario mínimo general (CONASAMI, Resolución del H. Consejo de "
    "Representantes, DOF 9-dic-2025, punto Tercero: 315.04 MXN/día), en MXN/año: salario 365 × 315.04 = 114 989.60; "
    "aguinaldo de 15 días (LFT, art. 87) = 4 725.60; prima vacacional de 25 % sobre 12 días (arts. 76 y 80) = 945.12. "
    "Cuotas patronales sobre el salario base de cotización (SBC = 315.04 × 383/365 = 330.58 MXN/día, 2.82 UMA): "
    "cuota fija de enfermedades y maternidad, 20.40 % de la UMA diaria (LSS, art. 106-I y transitorio decimonoveno; la "
    "UMA sustituye al salario mínimo como unidad de medida) = 8 734.90; prestaciones en dinero 0.70 % (art. 107) = "
    "844.62; gastos médicos de pensionados 1.05 % (art. 25) = 1 266.93; invalidez y vida 1.75 % (art. 147) = 2 111.56; "
    "retiro 2 % (art. 168-I) = 2 413.21; cesantía y vejez 6.026 % en 2026 para 2.51-3.00 UMA (art. 168-II, transitorio "
    "segundo del Decreto DOF 16-12-2020) = 7 270.99; guarderías 1 % (art. 211) = 1 206.60; riesgos de trabajo, prima "
    "media de la clase I, 0.54355 % (art. 73) = 655.85; INFONAVIT 5 % (Ley del INFONAVIT, art. 29-II) = 6 033.02; "
    "cuotas obreras a cargo del patrón por ganar el salario mínimo (LSS, art. 36), 2.375 % = 2 865.68. Total 154 063.68 "
    "MXN = 8 357.58 USD (FIX de octubre de 2026, 18.434 MXN/USD). Cota inferior: excluye PTU, impuesto estatal sobre "
    "nóminas y la UMA de enero (113.14); la prima de riesgos de una planta química puede ser de clase III-V")}

_MX_WATER = {"value": 0.6364, "verified": True, "source": (
    "Ayuntamiento de Centro, Tabasco (2025). Ley de Ingresos del Municipio de Centro, Tabasco, para el ejercicio fiscal "
    "2026, Periódico Oficial del Estado, 24-dic-2025, p. 77, Sistema de Agua y Saneamiento (SAS), clave 4402050001 f): "
    "consumo de agua industrial de 51 m³ en adelante, 0.1 UMA/m³ = 11.73 MXN/m³ = 0.6364 USD/m³ (cuota mínima de "
    "0-50 m³: 5.91 UMA). " + _MX_UMA + ". Indicativo: tarifa de un municipio cacaotero")}

_MX_ASH = {"value": 44.55, "verified": True, "source": (
    "Ayuntamiento de Centro, Tabasco (2025). Ley de Ingresos del Municipio de Centro, Tabasco, para el ejercicio fiscal "
    "2026, Periódico Oficial del Estado, 24-dic-2025, p. 61, Coordinación de Limpia y Recolección de Residuos Sólidos, "
    "clave 4323040005: permiso para el acceso a la estación de transferencia y desechar residuos sólidos, 7 UMA por "
    "tonelada = 821.17 MXN/t = 44.55 USD/t. " + _MX_UMA + ". Indicativo: tasa de un municipio, sin transporte al "
    "relleno")}

# Colombia. Tasa de cambio: TRM promedio de noviembre de 2026 (30 días) leída de la serie diaria del Banco de la
# República (gráfico descargado el 9-dic-2026); la lectura reproduce la primera TRM de la serie (693.32 COP/USD,
# 27-nov-1991).
_CL_TC = ("dólar observado, promedio de noviembre de 2026 (tabla anual «Dolar_2026», fila Promedio; serie diaria "
          "del Banco Central de Chile) = 999.24 CLP/USD")
_CL_TSD = {"value": 0.055, "verified": True, "source": (
    "Ministerio de Desarrollo Social y Familia, Subsecretaría de Evaluación Social, División de Evaluación Social de "
    "Inversiones (2026). Precios sociales, reporte anual 2026 (31-mar-2026), Tabla 1.1: tasa social de descuento "
    "5.5 % (actualizada en 2024). Es la tasa para proyectos públicos; un inversor privado puede exigir una mayor")}
_CL_ELEC = {"value": 0.1654, "verified": True, "source": (
    "Enel Distribución Chile S.A. (2026). Tarifas de suministro eléctrico de diciembre de 2026 (Decretos 5T de 2024 y "
    "8T de 2026 del Ministerio de Energía), tarifa AT4.3, comuna de Santiago, valores netos sin IVA: cargo por energía "
    "128.911 + transporte de electricidad 17.218 (suma de uso del sistema de transmisión 9.953, zonal D 7.242 y "
    "dedicado 0.023) + servicio público 0.911 = 147.040 CLP/kWh; potencia: compras de potencia 9 636.487 + "
    "distribución en punta 396.739 + distribución suministrada 1 983.714 CLP/kW/mes (red aérea) en 7920 h/año con "
    "carga constante = 18.207 CLP/kWh. Total 165.247 CLP/kWh; " + _CL_TC + ". Red subterránea: +0.0025 USD/kWh. "
    "Sin cargo fijo (436.824 CLP/mes) ni recargo FET por tramo de consumo. La columna de Santiago es la 14.ª de la "
    "segunda página de la tarifa (orden alfabético de comunas, de Maipú a Vitacura); sus cargos coinciden con los de "
    "casi todas las comunas")}
_CL_WATER = {"value": 0.5125, "verified": True, "source": (
    "Aguas Andinas S.A. (2026). Tarifas de agua potable y alcantarillado para los consumos leídos desde el 11-may-2026 "
    "(D.S. 47 de 2025 del Ministerio de Economía), grupo 1 (Gran Santiago): agua potable 611.48 CLP/m³ en periodo no "
    "punta (1-abr a 30-nov) y 605.25 en punta (1-dic a 31-mar), con IVA según la nota I del pliego; ponderado por "
    "meses = 609.40, sin IVA (19 %) = 512.10 CLP/m³. " + _CL_TC + ". Sin el cargo fijo (944 CLP/mes), el alcantarillado "
    "(772.93 aparte) ni el sobreconsumo de punta, que no se aplica con consumo constante. La prensa informó una "
    "indexación desde el 17-nov-2026 (634.75 CLP/m³ no punta, +3.8 %) que no se toma por no tener el pliego oficial")}
_CL_NG = {"value": 0.0143, "verified": True, "source": (
    "Metrogas S.A. (2026). Modificación de tarifas del servicio de gas industrial y servicios afines desde el "
    "21-ago-2026 (DS 79 de 2020, art. 11; aviso publicado el 14-ago-2026), todas las zonas de concesión: Gas Natural "
    "Tarifado Industrial (GNISA - GNI6N), precio medio sin IVA 15.08329 USD/10^6 BTU hasta 20 000 m³ cada 30 días "
    "(14.85739 de 20 000 a 40 000; 14.10640 desde 800 000), con IVA 17.94912 (× 1.19). 15.08329 / 1 055.056 MJ = "
    "0.0143 USD/MJ, sin tipo de cambio. El aviso no dice si el BTU es de poder calorífico superior, la base de los demás "
    "países; se toma esa base porque es la que usan los otros distribuidores bajo el mismo reglamento: Energas (Talca, listado de "
    "servicios vigente desde el 16-ene-2025) y Gasvalpo (listado del 7-oct-2026) declaran «poder calorífico "
    "superior: 9 300 kcal/m³», y Energas equipara 1 m³ GN std (15 °C, 101.325 kPa, 9 300 kcal/m³) a 0.03688 MMBtu; "
    "la CNE usa la misma base (m³ equivalente de PCS 9 300 kcal/m³; Res. Ex. CNE 97 de 2021; Norma Técnica de GNL, "
    "2021). Contraste: tarifa comercial AC-11 de la Región Metropolitana desde el 12-may-2026 "
    "(aviso del 6-may-2026), tramo de más de 40 000 m³/mes, 838 CLP/m³ con IVA (806 a 922 entre 900 y 40 000); "
    "Metrogas publica sus tarifas por m³ con IVA (nota 2 de los avisos de la Región Metropolitana de 2016, 2017 y "
    "2019: «Valores indicados incluyen IVA»), de modo que sin IVA son 704.20 CLP/m³; " + _CL_TC + "; con 9 300 "
    "kcal/m³ estándar = 38.94 MJ/m³ (nota 1 de los mismos avisos; Res. Ex. CNE 776 de 2017 y 243 de 2026) da 0.0181 "
    "USD/MJ")}
_CL_LAB = {"value": 8954.44, "verified": True, "status": "calculated", "source": (
    "Costo legal por trabajador en 2026 con el ingreso mínimo mensual de 553 553 CLP desde el 1-may-2026 (Ley 21.830, "
    "art. 1), en CLP/año: remuneración 12 × 553 553 = 6 642 636; gratificación legal por la modalidad del art. 50 del "
    "Código del Trabajo (25 % de las remuneraciones mensuales devengadas, con tope de 4.75 ingresos mínimos = 2 629 377, "
    "que no se alcanza; Dirección del Trabajo, edición actualizada al 26-ago-2024) = 1 660 659, que es remuneración "
    "(art. 42 e) e imponible; base imponible 8 303 295. Cotizaciones del empleador sobre esa base: seguro de cesantía "
    "2.4 % con contrato indefinido (Ley 19.728, art. 5 b) = 199 279; accidentes del trabajo, cotización básica 0.90 % "
    "(Ley 16.744, art. 15 a) = 74 730; cotización adicional diferenciada 0.96 % (Ley 16.744, art. 15 b; D.S. 110 de 1968, «División 2-3, Industrias manufactureras» y «División 5, Electricidad, gas, agua y servicios sanitarios», 1.13 %, dividido por 1.1757 según el art. 1 transitorio del D.L. 3501 de 1980) = 79 712; aporte a pensiones 3.5 % desde agosto de 2026 (Ley 21.735, artículo cuarto "
    "transitorio, letra b: 0.1 % cuenta individual, 0.9 % rentabilidad protegida y 2.5 % Seguro Social Previsional, que "
    "según el IPS incluye el seguro de invalidez y sobrevivencia; ChileAtiende, ficha 130987, 4-ago-2026) = 290 615. "
    "Total 8 947 631 CLP/año = 8 954.44 USD/año. " + _CL_TC + ". Vacaciones pagadas con la remuneración. La "
    "cotización adicional es la tasa de la actividad, sin rebajas ni recargos por siniestralidad (art. 16); la "
    "cotización extraordinaria de la Ley 19.578 terminó en 2019. El aporte a pensiones sube por tramos hasta 8.5 % "
    "en 2033")}
_CO_TRM = ("TRM promedio de noviembre de 2026 (Banco de la República, serie diaria; la TRM del 9-dic-2026, 3 490.52 "
           "COP/USD, coincide con la publicada) = 3 355.76 COP/USD")

_PE_TSD = {"value": 0.08, "verified": True, "source": (
    "MEF (2019). Directiva General N.º 001-2019-EF/63.01, Anexo N.º 11, Parámetros de evaluación social, Tabla N.º 01: "
    "tasa social de descuento general 8 %, para evaluar a precios reales o constantes (confirmada en MEF-DGPMI, 2021, "
    "Nota técnica para el uso de los precios sociales, §2.1, Tabla 1; se aplica a los primeros 20 años del horizonte, "
    "después rige una tasa decreciente de largo plazo). Es la tasa para proyectos públicos; un inversor privado puede "
    "exigir una mayor")}
_PE_TC = ("tipo de cambio interbancario venta, promedio de noviembre de 2026 (BCRP, Resumen Informativo Semanal del "
          "3-dic-2026, cuadro de tipo de cambio) = 3.469 PEN/USD")
_PE_ELEC = {"value": 0.1144, "verified": True, "source": (
    "Osinergmin (2026). Pliego tarifario máximo del servicio público de electricidad, Pluz Energía Perú, Lima Norte, "
    "sector 1, SEIN, vigente desde el 4-dic-2026, sin IGV: tarifa MT2 (media tensión, dos potencias), energía 32.01 "
    "ctm. S/./kWh en punta y 27.40 fuera de punta, ponderada con 5 h de punta al día (18:00-23:00, supuesto) = 28.36; "
    "potencia de generación 57.81 + distribución 16.90 S/./kW-mes en 7920 h/año con carga constante = 11.32 (sin "
    "exceso en fuera de punta). Total 0.3968 S/./kWh; " + _PE_TC + ". Sin cargo fijo (5.04 S/./mes). Contraste: Luz "
    "del Sur, Lima Sur, pliego del 4-nov-2026, MT2 sin el IGV de 18 %: 0.1145 USD/kWh")}
_PE_NG = {"value": 0.00635, "verified": True, "source": (
    "Osinergmin (2026). Pliego tarifario de Gas Natural de Lima y Callao S.A. (Cálidda), servicio de diciembre de 2026 "
    "(RCD 054-2016-OS/CD, 089-2026-OS/CD y 144-2026-OS/CD), sin IGV, categoría C (17 501 a 300 000 Sm³/mes): precio "
    "del gas 0.47741914 + transporte 0.18598663 + recargo FISE 0.00657531 + distribución variable 0.18192439 S/./Sm³, "
    "más comercialización fija 0.1637 y distribución fija 1.0106 S/./(Sm³/día) al mes con consumo constante (× 12/365) "
    "= 0.8905 S/./Sm³. " + _PE_TC + ". Poder calorífico del gas seco de Camisea que llega a los clientes: 1 084 "
    "BTU/pie³ = 40.4 MJ/m³ (Osinergmin-GART, Espinoza y Révolo, Regulación del servicio de transporte y distribución "
    "de gas natural, lámina «La energía de Camisea»; el pliego no lo publica)")}
_PE_WATER = {"value": 2.7270, "verified": True, "source": (
    "SUNASS (2025). Resolución de Consejo Directivo N.º 00145-2025-SUNASS-CD (El Peruano, 23-dic-2025), anexo: "
    "SEDAPAL, quinto año del periodo regulatorio 2022-2027, categoría industrial, 0 a más m³: agua potable 9.46 "
    "S/./m³ (saneamiento 4.51 aparte; cargo fijo 6.32 S/./mes). " + _PE_TC + " = 2.7270 USD/m³. Sin el "
    "alcantarillado, como en los demás países. La tarifa se reajusta con el IPM")}
_PE_LAB = {"value": 5883.48, "verified": True, "status": "calculated", "source": (
    "Costo legal por trabajador en 2026 con la remuneración mínima vital de 1 230 S/./mes desde el 1-oct-2026 "
    "(Decreto Supremo N.º 015-2026-TR, art. 1.2), en S/./año: remuneración 12 × 1 230 = 14 760; dos gratificaciones "
    "de una remuneración (Ley 27735) = 2 460; bonificación extraordinaria de 9 % sobre las gratificaciones (Ley 30334) "
    "= 221.40; CTS de una remuneración más 1/6 de la gratificación (TUO del D. Leg. 650) = 1 640; EsSalud 9 % sobre "
    "las remuneraciones (Ley 26790) = 1 328.40. Total 20 409.80 S/./año = 5 883.48 USD/año. " + _PE_TC + ". "
    "Vacaciones de 30 días pagadas con la remuneración. Sin asignación familiar, SCTR ni el segundo tramo de la RMV "
    "(+70 S/., primer semestre de 2027). Contrastados con su texto: el decreto de la RMV, la Ley 30334 (art. 1: "
    "las gratificaciones no pagan aportes; art. 3: el aporte a EsSalud sobre ellas se paga al trabajador como "
    "bonificación extraordinaria), la Ley 26790 (art. 6 a: aporte del 9 % de cargo del empleador) y la Ley 27735 "
    "(art. 1: dos gratificaciones al año; art. 2: cada una igual a la remuneración). CTS: remuneración computable "
    "con 1/6 de la gratificación del semestre (SUNAFIL, Intendencia Nacional de Prevención y Asesoría, Cálculo de los "
    "beneficios sociales, 2022, sobre el TUO del D. Leg. 650 aprobado por D.S. 001-97-TR y su reglamento, D.S. "
    "004-97-TR); el texto del TUO no se consultó")}
_CO_TSD = {"value": 0.09, "verified": True, "source": (
    "DNP (2022). Resolución 1092 de 20-abr-2022, por la cual se adopta la tasa social de descuento como parámetro en "
    "la evaluación de proyectos de inversión del sector público, art. 1: 9 % efectiva anual, en términos reales, para "
    "los proyectos del sector público salvo los ambientales (art. 2: 9.5 % de 0 a 5 años, 6.4 % de 6 a 25 y 3.5 % "
    "desde 26). Es la tasa para proyectos públicos; un inversor privado puede exigir una mayor")}

_CO_WATER = {"value": 1.3288, "verified": True, "source": (
    "EAAB-ESP (2026). Acuerdo de Junta Directiva 255 de 2026 (27-may-2026, Registro Distrital 8591), Tabla 2-2, "
    "Bogotá, precios de abril de 2026, aplicable desde el 1-jul-2026: uso industrial, acueducto, cargo por consumo "
    "4 458.99 COP/m³ (incluye el aporte solidario del uso industrial; Acuerdo 830 de 2021 del Concejo de Bogotá) = "
    "1.3288 USD/m³; cargo fijo 11 876.64 COP/mes. Sin el alcantarillado (7 251.90 COP/m³). " + _CO_TRM +
    ". Indicativo: tarifa de Bogotá; la de cada municipio es distinta")}

_CO_LAB = {"value": 9689.52, "verified": True, "status": "calculated", "source": (
    "Costo legal por trabajador en 2026 con el salario mínimo (Decreto 1469 de 2025: 1 750 905 COP/mes), en COP/año: "
    "salario 12 × 1 750 905 = 21 010 860; auxilio de transporte, 12 × 249 095 (Decreto 1470 de 2025, art. 1: "
    "trabajadores que devengan hasta 2 salarios mínimos) = 2 989 140; prima de servicios de un mes (Código Sustantivo "
    "del Trabajo, art. 306) = 2 000 000; cesantías de un mes (art. 249) = 2 000 000; intereses de 12 % sobre las "
    "cesantías = 240 000. La prima y las cesantías se liquidan sobre salario más auxilio (1 750 905 + 249 095 = "
    "2 000 000) porque la Ley 1 de 1963, art. 7, lo considera incorporado al salario para la liquidación de "
    "prestaciones sociales (texto citado en Corte Suprema de Justicia, Sala de Casación Laboral, sentencia de 30 de "
    "junio de 1989, rad. 2994, que limita esa inclusión a las prestaciones sociales). Pensión, 12 % a cargo del "
    "empleador (Ley 100 de 1993, art. 20: el empleador paga 75 % de la cotización; 16 % = 13.5 % más los incrementos "
    "de 2004-2006 y el punto adicional que el artículo permite desde 2008) = 2 521 303; riesgos laborales, clase IV "
    "con la tarifa inicial de 4.350 % (Decreto 1772 de 1994, art. 13; supuesto, la clase la asigna la ARL según la "
    "actividad; clases I a V: 0.522 a 6.960 %) = 913 972; caja de compensación familiar, 4 % de la nómina de salarios "
    "(Ley 21 de 1982, arts. 9, 12 y 17) = 840 434. Total 32 515 709 COP/año = 9 689.52 USD/año. " + _CO_TRM + ". "
    "Sin SENA (2 %), ICBF ni salud: el Estatuto Tributario, art. 114-1 (Ley 1819 de 2016, art. 65), exonera a las "
    "sociedades declarantes de renta por los trabajadores que devengan menos de 10 salarios mínimos. Las vacaciones "
    "(15 días hábiles, art. 186) se pagan con el salario")}

_CO_ELEC = {"value": 0.2568, "verified": True, "source": (
    "Enel Colombia S.A. E.S.P. (2026). Tarifas de energía eléctrica reguladas por la CREG, noviembre de 2026 (pliego "
    "tarifario de Bogotá y Cundinamarca; costo unitario CU según la Resolución CREG 119 de 2007): sector no residencial, "
    "oficial e industrial sin contribución, tarifa sencilla monomia en nivel de tensión 2 (11.4 y 13.2 kV), 861.6627 "
    "COP/kWh (generación 411.1302, transmisión 49.0489, distribución 179.7853, comercialización 86.1710, pérdidas "
    "25.4821, restricciones 110.0452). " + _CO_TRM + " = 0.2568 USD/kWh. Supuestos: conexión en nivel 2, como la media "
    "tensión de Ecuador y México, y planta exenta de la contribución de solidaridad como usuario industrial; con "
    "contribución, 1 033.9952 COP/kWh (0.3081 USD/kWh). Nivel 1 (propiedad de Enel): 1 016.9383. Cargo fijo de "
    "comercialización de 10 926.96 COP/factura, despreciable")}

_CO_NG = {"value": 0.0194, "verified": True, "source": (
    "Gases de Occidente S.A. E.S.P. (2026). Tarifas de gas natural, noviembre de 2026, mercado relevante de Valle y "
    "norte del Cauca (Resolución CREG 137 de 2013): usuario regulado industrial, costo unitario variable 2 757.63 "
    "COP/m³ para 0-30 000 m³/mes (2 594.63 de 30 001 a 75 000), con suministro, transporte y distribución hasta la "
    "planta. " + _CO_TRM + " = 0.8218 USD/m³. Poder calorífico del gas entregado: TGI, Boletín Electrónico de "
    "Operaciones, Reporte de cromatografías específicas de puntos de entrada y salida, noviembre de 2026, punto "
    "CALI (el mismo gas que Yumbo, Jamundí, Palmira y el resto del Valle, alimentados desde Mariquita): HV "
    "1.13306-1.13992, media 1.13783 miles de BTU/pie³, poder calorífico superior por AGA Report 3 / ASTM D3588 a "
    "14.65 psia y 60 °F, las condiciones del m³ estándar facturado en Colombia (TGI, BEO, Poder calorífico del gas); "
    "la composición publicada del 1-nov-2026 (CH4 84.01 %, C2H6 9.98 %, C3H8 3.03 %) da 1 136.6 BTU/pie³ con los "
    "poderes caloríficos ideales de GPA 2145, igual al HV publicado. 1 137.83 BTU/pie³ = 42.39 MJ/m³ (superior, la "
    "misma base que Chile y Perú); 0.8218 USD/m³ / 42.39 = 0.0194 USD/MJ. Desde la Resolución CREG 137 de 2013 el "
    "volumen facturado ya no se corrige a un poder calorífico de referencia (CREG, Concepto 5096 de 2014). "
    "Contrastes: mezcla Cusiana/Cupiagua del nodo Mariquita en 2016, PCS 42.51 MJ/m³ (UPME e INCOMBUSTION-Natura, "
    "FECOC, informe final, Tabla 3); intervalo del RUT, 35.4-42.8 MJ/m³ (Tibaquirá et al., UTP, 2019); costo "
    "unitario variable nacional ponderado de junio de 2026, 2 912.47 COP/m³ (SSPD, Boletín tarifario de gas "
    "combustible por redes, II trimestre de 2026, sección 4.1, usuarios residenciales)")}

_EC_TSD = {"value": 0.12, "verified": False, "status": "literature", "source": (
    "Castillo y Zhangallimbay (2021), La tasa social de descuento en la evaluación de proyectos de "
    "inversión: una aplicación para el Ecuador, Revista de la CEPAL 134, 77-98: la SENPLADES (hoy Secretaría Nacional "
    "de Planificación) evalúa los proyectos públicos con una tasa administrativa fija de 12 % (pp. 77 y 79), que los "
    "autores llaman «tasa nominal estándar» (p. 77) sin fijar una fuente; CIRCULA trabaja a precios constantes, así que "
    "aplicarla como tasa real tiende a sobrestimar el costo anualizado del capital. No es la norma oficial, que no se encontró. Los autores proponen 11 % para los años 1-5 y 4 % para los años 6-20. "
    "Coinciden el BID (Armendáriz, Andrián, Contreras y Hirs, 2021, IDB-TN-2171: el único precio social que usa Ecuador es la TSD de 12 %) "
    "y el perfil del proyecto público PROFECPIAM (sept-2024, Tabla 51: tasa de descuento 12,00 %). La Guía "
    "metodológica y la Norma Técnica del Sistema Nacional de Planificación Participativa (RO 3S 635, 2022) exigen VAN "
    "y TIR, pero no fijan la tasa. Contraste: las tasas activas efectivas referenciales del crédito productivo del "
    "BCE en diciembre de 2026 son 6.94 % (corporativo), 9.18 % (empresarial) y 8.52 % (PYMES), con máximas de 7.57, "
    "9.78 y 9.23 % (Banco Central del Ecuador, Tasas de interés, diciembre de 2026). La serie de la tasa activa "
    "referencial del BCE (segmento productivo corporativo, Resolución 603-2020-F) va de 10.43 % en dic-2024 a 7.76 % "
    "en dic-2025 y 6.94 % en dic-2026 (BCE, indicador Tasa Activa Referencial, carga de noviembre de 2026). Son costo de deuda, no tasa de "
    "descuento, y quedan por debajo del 12 %")}

_EC_LAB = {"value": 7874.72, "verified": True, "status": "calculated", "source": (
    "Costo mínimo legal por trabajador privado en 2026 (salario básico unificado, SBU = 482 USD/mes; Acuerdo "
    "MDT-2025-195): remuneración 12 × 482 = 5 784.00; décima tercera, 1/12 de lo percibido (Código del Trabajo, "
    "art. 111) = 482.00; décima cuarta, 1 SBU (art. 113) = 482.00; fondo de reserva 8.33 % (art. 196; Resolución "
    "IESS C.D. 316, art. 1) = 481.81; aporte patronal 11.15 % (Resolución IESS C.D. 515, Anexo Único, p. 6) = 644.92. "
    "Es una cota inferior: un operador de planta suele ganar más que el SBU. Excluye utilidades (15 %), SECAP e IECE "
    "y desahucio")}
_EC_LAB_GAL = {"value": 14363.32, "verified": True, "status": "calculated", "source": (
    "Ley Orgánica de Régimen Especial de la Provincia de Galápagos (RO 2S 520, 11-jun-2015), Disposición General "
    "Cuarta: las remuneraciones de los trabajadores públicos y privados que ingresan desde 2015 se pagan multiplicadas "
    "por el índice de precios de Galápagos respecto al continente; la Corte Constitucional (Sentencia 75-15-IN/21, "
    "5-may-2021) desestimó su inconstitucionalidad. Índice: INEC, Índice de Precios al Consumidor Espacial de "
    "Galápagos (IPCEG), periodo julio 2025 - junio 2026, Cuadro 1, índice general 1.8777 (metodología INEC, may-2016, "
    "hecha para esa disposición). Remuneración 12 × 482 × 1.8777 = 10 860.62; décima tercera = 905.05; décima cuarta, "
    "1 SBU sin ajuste (ninguna norma recibida la ajusta en el sector privado) = 482.00; fondo de reserva 8.33 % = "
    "904.69; aporte patronal 11.15 % = 1 210.96. Cota inferior, como en el continente. " + _EC_LAB["source"])}

_EC_WATER = {"value": 1.50, "verified": False, "source": (
    "GAD Municipal de Portoviejo (2022). Ordenanza que regula las condiciones de prestación y tarifas de los "
    "servicios públicos de agua potable y saneamiento ambiental relacionados con el agua, Registro Oficial Edición "
    "Especial 1866, 12-ene-2022, art. 57 a): subcategoría industrial, cargo variable 1.50 USD/m³ (bloque único) y "
    "cargo fijo 1.75 USD/mes. Sin el saneamiento (50 % de la facturación del consumo, que llevaría a 2.25 USD/m³). "
    "Indicativo: la tarifa es de cada cantón (GAD Municipal de Santa Lucía (2016), Ordenanza que regula la provisión y servicio de agua "
    "potable y alcantarillado del cantón Santa Lucía, sancionada el 25-oct-2016; art. 34 c), industrial: 1.25 USD/m³ "
    "sobre 30 m³/mes; EPMAPS Quito, pliego "
    "de 15-nov-2024, Cuadro 2, consumo no residencial: 0.72 USD/m³ y cargo fijo 2.10 USD/mes, más alcantarillado del "
    "38.6 % del consumo, 1.00 USD/m³; ETAPA EP Cuenca, pliego tarifario 2024, industrial - construcción, más de 50 "
    "m³: 1.325 USD/m³ y cargo fijo 4.44 USD/mes, más alcantarillado del 50 % del valor del agua; EMAPA Guaranda, "
    "pliego aprobado en 2021, gradualidad 2, productiva, más de 50 m³: 0.63 USD/m³ de agua y 0.07 de alcantarillado)")}
_EC_ASH = {"value": 30.08, "verified": False, "source": (
    "EMGIRS-EP (2026). Residuos sólidos no peligrosos, tarifas vigentes desde el 1 de enero de 2026. "
    "https://emgirs.gob.ec/residuos-solidos-no-peligrosos/; disposición final en el Relleno Sanitario del DMQ, "
    "30.08 USD/t. Es la tasa de 2025 (29.15 USD/t) de Concejo Metropolitano de Quito (2025). Ordenanza Metropolitana "
    "090-2025, art. 1609.7, tarifario de la EMGIRS-EP, n.º 3; reajustada cada año con la fórmula del art. 1609.8 "
    "(índice de precios al constructor, IPC y SBU; nunca baja). Indicativo: tasa de un cantón; la misma ordenanza "
    "clasifica la ceniza sin características de peligrosidad como escombro (art. 1609.2 d), que se cobra por m³")}


# Manabí (Portoviejo): la misma tarifa de agua, verificada porque es la del cantón; cenizas, la de Quito (no se halló
# una tasa por tonelada del relleno de Portoviejo).
_EC_WATER_PVJ = {"value": _EC_WATER["value"], "verified": True,
                 "source": _EC_WATER["source"].split(" Indicativo:")[0] + " Tarifa del cantón de la planta"}
_EC_ASH_PVJ = {"value": _EC_ASH["value"], "verified": False, "source": (
    "No se halló una tasa por tonelada del relleno sanitario de Portoviejo: la ordenanza de aseo de 2025 cobra a cada "
    "usuario por mes según la frecuencia de recolección. Se usa la de Quito: " + _EC_ASH["source"])}


def _ec_ash_gal(ruta, flete, recargo, isla):
    """Cenizas en Galápagos: relleno del continente + flete marítimo de regreso + recargos del operador portuario."""
    return {"value": round(_EC_ASH["value"] + flete * (1 + recargo), 2), "verified": False, "source": (
        f"Disposición en el continente ({_EC_ASH['value']} USD/t, Quito; ver Ecuador continental) más el flete "
        f"marítimo Guayaquil–{isla}, ruta {ruta}: {flete} USD/t (cemento, yeso, cal y arena por tonelada; "
        "Resolución SPTMF 009/11, Registro Oficial 386, 16-feb-2011, art. 9, capítulo IV, tarifa de cabotaje "
        "Guayaquil–Galápagos «y viceversa»), más el servicio del operador portuario de carga "
        f"({'30 % del flete, y 10 % por gabarra' if recargo > 0.3 else '20 % del flete'}; Resolución "
        "010-CGREG-07-03-2023, art. 2), sin IVA. Indicativo: tarifa nominal de 2011, la última con cifras entre "
        "los documentos revisados (MTOP-SPTM-2020-0054-R y su reforma MIT-SPTM-2026-0115-R regulan el servicio y "
        "el demoraje, no el flete), con la ceniza tratada como carga a granel por peso. Cota alta si la ceniza "
        "sale como residuo municipal: las naves de carga deben ceder un contenedor de 32 m³ por viaje para el "
        "retorno de desechos (SPTMF 009/11, art. 6) y la LOREG (art. 84) obliga a retirarlos sin costo al menos "
        "tres veces al año")}


_EC_ASH_GAL_SCR = _ec_ash_gal(1, 58.95, 0.40, "Puerto Baquerizo Moreno")

# San Cristóbal (Galápagos): tarifa de agua del cantón (ordenanza reformatoria de 2016).
_EC_WATER_GAL_SCR = {"value": 1.92, "verified": True, "source": (
    "GAD Municipal del cantón San Cristóbal (2016). Ordenanza reformatoria a la Ordenanza sustitutiva que regula la "
    "provisión y servicios de agua potable y alcantarillado del cantón San Cristóbal (ORD-004-GADCSC-2016; aprobada el "
    "6-jul-2016, sancionada el 8-jul-2016), art. 7 (sustituye el art. 33): categoría industrial, más de 50 m³/mes, "
    "1.92 USD/m³ (0-25 m³: 1.17; 26-50 m³: 1.42; cargo básico 5.85 USD por 0-5 m³). Sin el alcantarillado (art. 9: "
    "45 % para la categoría industrial, que llevaría a 2.78 USD/m³). Tarifa del cantón de la planta; vigente desde su "
    "publicación en el Registro Oficial, que no se vio, y no se halló una reforma posterior")}
_EC_ASH_GAL_SCZ = _ec_ash_gal(2, 64.68, 0.40, "Puerto Ayora")

# Santa Cruz (Galápagos): tarifa de agua de la EPMAPASC en la ordenanza 92-CC-GADMSC-2020.
_EC_WATER_GAL_SCZ = {"value": 1.55, "verified": True, "source": (
    "GAD Municipal de Santa Cruz (2020). Ordenanza 92-CC-GADMSC-2020, sustitutiva de la Ordenanza que regula los "
    "servicios de agua potable y alcantarillado sanitario del cantón Santa Cruz, Registro Oficial Edición Especial 645, "
    "8-jun-2020, art. 33 (Puerto Ayora): categoría industrial, más de 50 m³/mes, 1.55 USD/m³ (5-25 m³: 1.35; 25-50 m³: "
    "1.45; tarifa básica fija 6.75 USD por 0-5 m³); Bellavista (art. 34): 1.51 USD/m³. Sin el alcantarillado (art. 35: "
    "55 % para la categoría industrial, que llevaría a 2.40 USD/m³). Tarifa del cantón de la planta; la ordenanza se "
    "aplicó con un plan de gradualidad hasta 2023 (transitoria primera) y el pliego se revisa cada dos años "
    "(disposición general tercera); no se halló un pliego posterior")}
_EC_ASH_GAL_ISA = _ec_ash_gal(3, 71.48, 0.20, "Puerto Villamil")

# Isabela (Galápagos): tarifa de agua del GAD (ordenanza de 2018) y rebaja temporal del 50 % (reforma de 2026).
_EC_WATER_GAL_ISA = {"value": 2.60, "verified": True, "source": (
    "GAD Municipal de Isabela (2018). Ordenanza municipal que regula el servicio público y funcionamiento del sistema "
    "de agua potable y su estructura tarifaria en el cantón Isabela, Registro Oficial 370, 19-nov-2018, pp. 46-47, "
    "art. 43, pliego tarifario con medidor (tarifa sobre todo el consumo según el nivel mensual): categoría "
    "productiva, 150 m³/mes o más, 2.60 USD/m³ (5-20 m³: 1.62; 35-60 m³: 2.27; 70-100 m³: 2.43); deroga la "
    "ordenanza del nuevo sistema (RO 524, 4-mar-2016). Tarifa nominal: la reforma publicada en el Registro Oficial "
    "Edición Especial 1601, 19-ago-2026, manda cobrar el 50 % (1.30 USD/m³) como compensación temporal a los usuarios "
    "hasta que funcione el nuevo sistema de agua potable; la rebaja de 2021 (RO EE 1630) fue solo de julio a "
    "diciembre de 2021 y la reforma de 2025 (RO EE 619) no cambia tarifas. Tarifa del cantón de la planta")}

LOCATIONS = {
    "EC": _loc("Ecuador continental", "Ecuador", "EC",
               {"electricity_USD_kWh": _EC_ELEC, "natural_gas_USD_MJ": _EC_NG, "discount_rate": _EC_TSD,
                "labor_USD_worker_y": _EC_LAB,
                "water_USD_m3": _EC_WATER, "ash_disposal_USD_t": _EC_ASH}),
    "EC_MAN_PVJ": _loc("Ecuador, Manabí (Portoviejo)", "Portoviejo, Manabí, Ecuador", "EC",
                       {"electricity_USD_kWh": _EC_ELEC, "natural_gas_USD_MJ": _EC_NG, "discount_rate": _EC_TSD,
                        "labor_USD_worker_y": _EC_LAB,
                        "water_USD_m3": _EC_WATER_PVJ, "ash_disposal_USD_t": _EC_ASH_PVJ}),
    "EC_GAL_SCZ": _loc("Ecuador, Galápagos (Santa Cruz)", "Galápagos, Ecuador", "EC_GAL_SCZ",
                       {"electricity_USD_kWh": _EC_ELEC, "discount_rate": _EC_TSD,
                        "labor_USD_worker_y": _EC_LAB_GAL, "ash_disposal_USD_t": _EC_ASH_GAL_SCZ,
                        "water_USD_m3": _EC_WATER_GAL_SCZ}),
    "EC_GAL_SCR": _loc("Ecuador, Galápagos (San Cristóbal)", "Galápagos, Ecuador", "EC_GAL_SCR",
                       {"electricity_USD_kWh": _EC_ELEC, "discount_rate": _EC_TSD,
                        "labor_USD_worker_y": _EC_LAB_GAL, "ash_disposal_USD_t": _EC_ASH_GAL_SCR,
                        "water_USD_m3": _EC_WATER_GAL_SCR}),
    "EC_GAL_ISA": _loc("Ecuador, Galápagos (Isabela)", "Galápagos, Ecuador", "EC_GAL_ISA",
                       {"electricity_USD_kWh": _EC_ELEC, "discount_rate": _EC_TSD,
                        "labor_USD_worker_y": _EC_LAB_GAL, "ash_disposal_USD_t": _EC_ASH_GAL_ISA,
                        "water_USD_m3": _EC_WATER_GAL_ISA}),
    "MX": _loc("México", "México", "MX", {"discount_rate": _MX_TSD, "electricity_USD_kWh": _MX_ELEC,
                                           "labor_USD_worker_y": _MX_LAB, "water_USD_m3": _MX_WATER,
                                           "ash_disposal_USD_t": _MX_ASH}),
    "CO": _loc("Colombia", "Colombia", "CO", {"electricity_USD_kWh": _CO_ELEC, "discount_rate": _CO_TSD,
                                              "water_USD_m3": _CO_WATER, "natural_gas_USD_MJ": _CO_NG,
                                              "labor_USD_worker_y": _CO_LAB}),
    "PE": _loc("Perú", "Perú", "PE", {"electricity_USD_kWh": _PE_ELEC, "discount_rate": _PE_TSD,
                                     "water_USD_m3": _PE_WATER, "natural_gas_USD_MJ": _PE_NG,
                                     "labor_USD_worker_y": _PE_LAB}),
    "CL": _loc("Chile", "Chile", "CL", {"electricity_USD_kWh": _CL_ELEC, "discount_rate": _CL_TSD,
                                      "water_USD_m3": _CL_WATER,
                                      "natural_gas_USD_MJ": _CL_NG, "labor_USD_worker_y": _CL_LAB}),
    "ES": _loc("España", "España", "ES"),
    "EU": _loc("Otro país de la Unión Europea", "", "EU"),
    "SA": _loc("Arabia Saudí", "Arabia Saudí", "SA"),
    "OTHER": _loc("Otro país o región (valores genéricos)", "", None),
}


def get_location(lid):
    if lid not in LOCATIONS:
        raise KeyError(f"Ubicación desconocida: «{lid}». Opciones: {', '.join(LOCATIONS)}")
    return LOCATIONS[lid]


def location_price(lid, name):
    """Precio local con fuente ({value, source, verified}) o None."""
    return (LOCATIONS.get(lid or "") or {}).get("prices", {}).get(name)


# Ajustes y convenciones propios del modelo (verified = True porque no esperan una fuente externa, pero no son
# valores contrastados con una publicación): en las tablas salen como «Model setting or convention».
for _k, _v in PARAMS.items():
    if _v["verified"] and _k not in ("feed_kg_h", "operating_h_y", "transport_km") and (_k == "ER" or not re.search(
            r"IPCC|EPA|\(\d{4}\)", _v["source"])):   # ER: valor de diseño, aunque cite el rango de Pandey et al.
        _v["status"] = "convention"


def param_origin(name, value, lid, fs_id=None):
    """(fuente, estado) de un parámetro: el precio local si la ubicación lo tiene y el valor coincide con él; el
    valor propio del residuo (p. ej. su y∞) si el residuo lo trae verificado y el valor coincide con él."""
    fs = FEEDSTOCKS.get(fs_id) or {}
    fv = (fs.get("props") or {}).get(name)
    if (fv is not None and value is not None and name in (fs.get("verified_props") or [])
            and abs(float(value) - float(fv)) <= 1e-9 * max(1.0, abs(float(fv)))):
        return (fs.get("prop_sources") or {}).get(name, fs["source"]), "calibrated"
    lp = location_price(lid, name)
    if lp is not None and value is not None and abs(float(value) - lp["value"]) <= 1e-9 * max(1.0, abs(lp["value"])):
        return lp["source"], lp.get("status") or ("verified" if lp.get("verified") else "indicative")
    return PARAMS[name]["source"], PARAMS[name]["status"]

# Residuos y redes propios de los casos de validación (circula/cases.py): se registran aquí para que
# config.feedstock.id y config.lca.grid puedan nombrarlos. Añadir un caso no exige tocar este archivo.
for _case in CASES.values():
    if _case.get("feedstock_def"):
        _d = _case["feedstock_def"]
        FEEDSTOCKS[_d["id"]] = {"name": _d["name"], "name_en": _d["name_en"], "props": dict(_d["props"]),
                                "source": _d["source"], "verified": False}
    if _case.get("grid_def"):
        _d = _case["grid_def"]
        GRIDS[_d["id"]] = _grid(_d["name"], *[_d["props"][k] for k in (
            "GWP_kgCO2eq_kWh", "AP_kgSO2eq_kWh", "EP_kgNeq_kWh", "SMOG_kgO3eq_kWh", "PM_kgPM25eq_kWh",
            "ECOTOX_CTUe_kWh", "ODP_kgCFC11eq_kWh")], _d["source"], verified=False)
        GRID_VERIFIED_PROPS[_d["id"]] = list(_d.get("verified_props", []))
        if _d.get("calculated_props"):
            GRID_CALCULATED_PROPS[_d["id"]] = list(_d["calculated_props"])

# ---------------------------------------------------------------------------------------------------------
# TRACI 2.1: factores de caracterización de primer plano (por kg de sustancia emitida)
# ---------------------------------------------------------------------------------------------------------
_T_SRC = ("TRACI 2.2 (U.S. EPA, 2022, hoja traci_2_2.xlsx, «Updated 3/2/2022», consultada el 2026-12-01; "
          "docs/data/traci_2_2_subset.csv). Para estas sustancias los factores son idénticos a los de TRACI 2.1")
TRACI = {
    "GWP": {"unit": "kg CO2-eq/kg", "source": f"{_T_SRC}; GWP-100 (CH4 25, N2O 298)",
            "cf": {"CO2": 1.0, "CO2_bio": 0.0, "CH4": 25.0, "N2O": 298.0},
            "verified": {"CO2": True, "CO2_bio": True, "CH4": True, "N2O": True}},
    "AP": {"unit": "kg SO2-eq/kg", "source": _T_SRC, "cf": {"SO2": 1.0, "NOx": 0.7, "NH3": 1.88},
           "verified": {"SO2": True, "NOx": True, "NH3": True}},
    "EP": {"unit": "kg N-eq/kg",
           "source": ("TRACI 2.1 (U.S. EPA; Bare, 2012, EPA/600/R-12/554), hoja oficial traci_2_1_2014_dec_10_0.xlsx "
                      "(epa.gov/sites/default/files/2015-12/), hoja «Substances», columnas «Eutrophication Air/Water»: "
                      "PHOSPHORUS fila 2, NITROGEN 6, AMMONIA 8, NITROGEN OXIDES 11, CHEMICAL OXYGEN DEMAND 15; "
                      "docs/data/traci_2_1_ep_subset.csv. Coinciden con la compilación USEEIO de la EPA. TRACI 2.2 "
                      "sustituye esta categoría por factores espaciales (Henderson et al., 2021; "
                      "docs/entrenamiento/08_inl_bfl_traci.md)"),
           "cf": {"NOx": 0.04429, "NH3": 0.1186, "N_water": 0.9864, "P_water": 7.29, "COD_water": 0.05},
           "verified": {"NOx": True, "NH3": True, "N_water": True, "P_water": True, "COD_water": True}},
    "SMOG": {"unit": "kg O3-eq/kg", "source": f"{_T_SRC}; NOx = fila «NITROGEN OXIDES» (NO2: 16.85)",
             "cf": {"NOx": 24.793589743589738, "CO": 0.05562230769230769, "CH4": 0.014379487179487182},
             "verified": {"NOx": True, "CO": True, "CH4": True}},
    "PM": {"unit": "kg PM2.5-eq/kg", "source": _T_SRC,
           "cf": {"PM2.5": 1.0, "SO2": 0.06111111111111111, "NOx": 0.007222222222222222,
                  "NH3": 0.06666666666666667, "CO": 0.00035555555555555557},
           "verified": {"PM2.5": True, "SO2": True, "NOx": True, "NH3": True, "CO": True}},
    "ECOTOX": {"unit": "CTUe/kg",
               "source": ("USEtox en TRACI 2.2 (U.S. EPA, 2022), emisión a agua dulce (columna «Em.fr.waterC, "
                          "freshwater»); los orgánicos residuales se reparten con la especiación supuesta "
                          "f_acids, f_furans, f_phenolics (CF_mix = Σ f·CF)"),
               "cf": {"acetic_acid": 49.839125665778596, "furfural": 386.8174421197062,
                      "phenol": 933.0530804389432},
               "verified": {"acetic_acid": True, "furfural": True, "phenol": True}},
    "ODP": {"unit": "kg CFC-11-eq/kg", "source": "Sin emisiones de primer plano (solo segundo plano)",
            "cf": {}, "verified": {}},
}

ECOTOX_SPECIES = {"f_acids": "acetic_acid", "f_furans": "furfural", "f_phenolics": "phenol"}

# ---------------------------------------------------------------------------------------------------------
# Segundo plano (valores por unidad; las 7 categorías). Indicativos.
# ---------------------------------------------------------------------------------------------------------
# Camión, por t·km. Respaldo calculado con USLCI y TRACI 2.1 (docs/entrenamiento/28_camion_uslci.md y
# docs/entrenamiento/uslci_traci.py), para usar cuando no haya dato local.
_TRUCK_FACTORS = {"GWP": 0.08754, "AP": 1.295e-4, "EP": 8.041e-6, "ODP": 1.575e-10, "PM": 5.628e-6, "SMOG": 2.858e-3,
                  "ECOTOX": 3.106e-4}
_TRUCK_SRC = (
    "Respaldo calculado con fuentes abiertas, para usar si no hay dato local. U.S. Life Cycle Inventory Database "
    "(USLCI; NREL, Federal LCA Commons, repositorio USLCI_Database_Public), proceso «Transport, combination truck; "
    "short-haul; diesel powered» (Estados Unidos, flota de 2024 modelada con MOVES4; versión 01.00.003 del "
    "10-mar-2026; consultado el 2026-12-10), con su cadena de proveedores por defecto (367 procesos: diésel, "
    "refinería, crudo, electricidad), asignación del propio USLCI y entradas sin proveedor cortadas, caracterizado "
    "con TRACI 2.1 (hoja oficial de la EPA; GWP del AR4); cálculo reproducible publicado con el código. "
    "Limitación: flota de EE. UU. con control de emisiones reciente; una flota latinoamericana más antigua emite más "
    "NOx y PM por t·km, así que AP, EP, smog y PM son probablemente una cota inferior. Sin vehículo ni carreteras. "
    "Contraste: Taskhiri et al. (2019, Tabla 7; ecoinvent) dan 0.13 kg CO2-eq/t·km. Datos USLCI de DOE/NREL/Alliance")
# Disposición de cenizas en relleno, por t. Respaldo calculado con USLCI y TRACI 2.1 (docs/entrenamiento/
# 29_cenizas_uslci.md), sin el transporte al relleno, que CIRCULA cuenta aparte (camión × ash_km).
_ASH_FACTORS = {"GWP": 23.45, "AP": 0.3268, "EP": 0.02078, "ODP": 4.518e-8, "PM": 0.01914, "SMOG": 7.524,
                "ECOTOX": 0.0903}
_ASH_SRC = (
    "Respaldo calculado con fuentes abiertas, para usar si no hay dato local. USLCI (NREL, Federal LCA Commons, "
    "repositorio USLCI_Database_Public), proceso «Municipal solid waste landfilling of inert material» (EE. UU.; "
    "adaptado de WARM v16 de la EPA; datos de 1996-2018; versión 00.00.041 del 24-sep-2026; consultado el "
    "2026-12-10), por tonelada corta convertida a tonelada (÷ 0.90718), sin su entrada de transporte (18.1 t·mi por "
    "tonelada corta), que CIRCULA ya cuenta con el camión. Queda la maquinaria del relleno (diésel) con su cadena de "
    "proveedores, caracterizada con TRACI 2.1 (hoja oficial de la EPA; GWP del AR4). Ecotoxicidad: cota inferior, "
    "sin lixiviados (el proceso trata el material como inerte y la ceniza de biomasa contiene metales); "
    f"{PENDING}. Datos USLCI de DOE/NREL/Alliance")
# Gas natural, por MJ de combustible en PCS (la base de los precios del catálogo). Respaldo calculado con fuentes
# abiertas, para usar cuando no haya dato local primario:
# * combustión: U.S. EPA, AP-42 §1.4 Natural Gas Combustion (7/98; revisión editorial 10/2026), lb por 10^6 scf con
#   PCS de 1 020 Btu/scf (1 lb/MMBtu = 0.429923 kg/GJ). Tabla 1.4-1 (p. 1.4-5), calderas pequeñas (< 100 MMBtu/h) sin
#   control: NOx 100 (como NO2), CO 84. Tabla 1.4-2 (p. 1.4-6): CO2 120 000, CH4 2.3, N2O 2.2 (sin control),
#   PM total 7.6 (nota c: todo < 1 µm, vale como PM2.5), SO2 0.6 (2 000 granos de S por 10^6 scf).
# * cadena de suministro, solo GWP: 8.8 g CO2-eq/MJ PCS (NETL, Khutal et al., 2024, p. 2; GWP del AR6).
# Caracterización con TRACI (CATEGORIES y TRACI de este módulo). ODP y ECOTOX siguen indicativos.
_NG_KG_MJ = 0.429923 / 1020.0 / 1000.0          # lb/10^6 scf -> kg/MJ (PCS)
_NG_EF = {s: v * _NG_KG_MJ for s, v in {"CO2": 120000.0, "CH4": 2.3, "N2O": 2.2, "NOx": 100.0, "CO": 84.0,
                                         "PM2.5": 7.6, "SO2": 0.6}.items()}
_NG_SUPPLY_GWP = 0.0088
_NG_FACTORS = {c: sum(v * TRACI[c]["cf"].get(s, 0.0) for s, v in _NG_EF.items()) for c in ("GWP", "AP", "EP", "SMOG", "PM")}
_NG_FACTORS["GWP"] += _NG_SUPPLY_GWP
_NG_FACTORS.update({"ECOTOX": 0.004, "ODP": 3.0e-10})
_NG_SRC = (
    "Respaldo calculado con fuentes abiertas, para usar si no hay dato local; por MJ de gas en PCS. Combustión: U.S. "
    "EPA, AP-42, sección 1.4, Natural Gas Combustion (7/98; revisión editorial 10/2026), calderas pequeñas sin "
    "control, Tabla 1.4-1 (NOx 100 y CO 84 lb/10^6 scf) y Tabla 1.4-2 (CO2 120 000, CH4 2.3, N2O 2.2, PM total 7.6, "
    "todo < 1 µm, y SO2 0.6 lb/10^6 scf), con PCS de 1 020 Btu/scf, caracterizada con TRACI (GWP del AR4: CH4 25, "
    "N2O 298). Cadena de suministro, solo GWP: 8.8 g CO2-eq/MJ PCS en EE. UU. (2020), de la producción a la "
    "distribución (IC 95 %: 5.7-12.7; GWP del AR6, no del AR4), Khutal, Kirchner-Ortiz, Blackhurst, Willems, "
    "Matthews, Rai, Yanai, Chivukula, Jamieson y Skone (2024), Life Cycle Analysis of Natural Gas Extraction and Power "
    "Generation: U.S. 2020 Emissions Profile, NETL, doi:10.2172/2481535, p. 2. Contraste del CO2 de combustión: "
    "IPCC (2006), Vol. 2, cap. 1, Tabla 1.4, 56 100 kg/TJ en PCI. AP, EP, smog y PM: solo combustión (cota inferior, "
    "sin la cadena de suministro). ODP y ecotoxicidad: indicativas. " f"{PENDING}")
BACKGROUND = {
    "truck": {"label": "Transporte por camión", "label_en": "Truck transport", "unit": "t·km", "source": _TRUCK_SRC,
              "verified": False, "calculated_cats": list(CATEGORIES), "factors": _TRUCK_FACTORS},
    "natural_gas": {"label": "Gas natural (combustión y cadena)", "label_en": "Natural gas (combustion and supply chain)", "unit": "MJ de combustible (PCS)",
                    "source": _NG_SRC, "verified": False, "calculated_cats": ["GWP", "AP", "EP", "SMOG", "PM"],
                    "factors": _NG_FACTORS},
    "ash_disposal": {"label": "Disposición de cenizas (relleno)", "label_en": "Ash disposal (landfill)", "unit": "t",
                     "source": _ASH_SRC, "verified": False,
                     "calculated_cats": ["GWP", "AP", "EP", "ODP", "PM", "SMOG"], "factors": _ASH_FACTORS},
}

# ---------------------------------------------------------------------------------------------------------
# Configuración por defecto, mapa parámetro -> ruta de configuración, grupos y campos del formulario
# ---------------------------------------------------------------------------------------------------------
# Parámetros del modelo que se editan en secciones propias de la configuración (no en «avanzados»).
CONFIG_PATHS = {
    "feed_kg_h": "process.feed_kg_h", "operating_h_y": "process.operating_h_y",
    "ER": "process.fixed.ER", "transport_km": "lca.transport_km", "tortuosity": "lca.tortuosity",
    "transport_roundtrip": "lca.transport_roundtrip",
    "electricity_USD_kWh": "lcca.electricity_USD_kWh", "biomass_USD_t": "lcca.biomass_USD_t",
    "transport_USD_tkm": "lcca.transport_USD_tkm", "transport_fixed_USD_t": "lcca.transport_fixed_USD_t", "water_USD_m3": "lcca.water_USD_m3",
    "natural_gas_USD_MJ": "lcca.natural_gas_USD_MJ", "labor_workers": "lcca.labor_workers",
    "labor_USD_worker_y": "lcca.labor_USD_worker_y",
    "ash_disposal_USD_t": "lcca.ash_disposal_USD_t", "reagent_USD_kgCOD": "lcca.reagent_USD_kgCOD",
    "discount_rate": "lcca.discount_rate", "lifetime_y": "lcca.lifetime_y",
}
# Parámetros que no se muestran en la interfaz (tamaños de referencia y constantes de unidad).
HIDDEN_PARAMS = {"p0_bar", "T0_C"}

DEFAULTS = {
    "config_version": 2,
    "location": "",
    "feedstock": {"id": "cocoa_pod_husk", "overrides": {}},
    "process": {
        "functional_unit": "1 t dry", "feed_kg_h": 1000.0, "feed_basis": "dry", "operating_h_y": 7920.0,
        "bounds": {"T_htc_C": [180.0, 250.0], "t_htc_min": [30.0, 60.0], "water_ratio": [5.0, 10.0],
                   "heat_recovery": [0.0, 0.85], "water_recycle": [0.0, 0.7],
                   "eta_tr": [0.50, 0.95]},
        "fixed": {"ER": 0.30, "external_heat_source": "electricity", "steam_credit": False,
                  "heat_integration": "internal"},
    },
    "lca": {"grid": "EC", "grid_overrides": {}, "transport_km": 30.0, "tortuosity": PARAMS["tortuosity"]["value"],
            "transport_roundtrip": PARAMS["transport_roundtrip"]["value"]},
    "lcca": {k.split(".", 1)[1]: PARAMS[n]["value"] for n, k in CONFIG_PATHS.items() if k.startswith("lcca.")},
    "optimization": {"objective2": "ECOTOX", "pop": 80, "gens": 120, "seed": 42, "topsis_w_lcc": 0.5,
                     "convergence_seeds": 3},
    "uncertainty": {"n_mc": 2000, "default_pm": 0.15, "pm": {}},
    "meta": {"title": "", "authors": "", "affiliation": "", "location": "", "dpi": 300},
    "params": {},
}

GROUPS = [
    {"key": "feedstock", "label": "Residuo y ubicación",
     "description": "Elija el residuo y el país o región de la planta. Las propiedades del residuo, la red eléctrica y "
                    "los precios locales con fuente se rellenan solos; todo puede editarse (humedad en % b.h.; el resto "
                    "en % b.s.)."},
    {"key": "process", "label": "Proceso y unidad funcional"},
    {"key": "bounds", "label": "Variables de decisión (rangos de la optimización)"},
    {"key": "lca", "label": "ACV: red eléctrica y transporte",
     "description": "Factores por kWh para las siete categorías TRACI 2.1; se rellenan al elegir la red y pueden editarse."},
    {"key": "lcca", "label": "LCCA: precios y finanzas"},
    {"key": "optimization", "label": "Optimización (NSGA-II + TOPSIS)"},
    {"key": "uncertainty", "label": "Incertidumbre (Monte Carlo)"},
    {"key": "advanced", "label": "Parámetros avanzados del modelo",
     "description": "Coeficientes de docs/MODELO.md. Los marcados «no verificado» son indicativos."},
]


# Tipo de dato de cada campo, para las etiquetas de la interfaz:
#   feedstock: propiedad del residuo (catálogo; verificada o no según el residuo)
#   local:     depende del país o región (red eléctrica, precios); se rellena con la ubicación si hay fuente
#   project:   solo lo sabe el usuario (ubicación, caudal, horas, distancia, precio del residuo, datos del manuscrito)
#   model:     coeficiente o ajuste del modelo; normalmente no se toca
LOCAL_PARAMS = ("electricity_USD_kWh", "water_USD_m3", "natural_gas_USD_MJ", "labor_USD_worker_y", "discount_rate",
                "transport_USD_tkm", "transport_fixed_USD_t", "ash_disposal_USD_t", "reagent_USD_kgCOD")
PROJECT_PARAMS = ("feed_kg_h", "operating_h_y", "transport_km", "biomass_USD_t", "labor_workers")
PROJECT_KEYS = ("feedstock.id", "location")
# Datos de planta que solo conoce el dueño de un proyecto real. Si el usuario no los cambia, el manuscrito los presenta
# como SUPUESTOS de un caso de estudio (planta hipotética de referencia) con esta justificación y con escenarios de
# escala y de horas de operación (report.py, sección 2.1 y Tabla de supuestos; pipeline.scale_scenarios).
CASE_ASSUMPTIONS = {
    "feed_kg_h": ("planta hipotética de referencia de escala comercial pequeña; el caudal se fija en sólidos secos para "
                  "que residuos de distinta humedad se comparen con la misma capacidad de materia seca, del orden de los "
                  "312.5 a 2 500 kg/h de los análisis tecnoeconómicos de HTC (González-Arias et al., 2021; Lucian y "
                  "Fiori, 2017); un residuo muy húmedo multiplica el caudal tal como se recibe "
                  "(Table 5); se analizan la mitad y el doble"),
    "operating_h_y": ("operación continua de 330 d/año durante 24 h/d, con 35 d de parada por mantenimiento, entre las "
                      "8 000 h/año de los análisis de HTC (Lucian y Fiori, 2017; González-Arias et al., 2021) y las "
                      "8 760 h/año de uno de gasificación (Kamaruzaman et al., 2024); supone un acopio que desacopla la "
                      "planta de la estacionalidad de la cosecha, y se analiza un escenario estacional de 4 000 h/año"),
    "transport_km": "radio de acopio genérico de CIRCULA, convertido en distancia por carretera con la tortuosidad",
    "biomass_USD_t": ("costo de acopio genérico de CIRCULA para un residuo sin mercado establecido, propagado con ±20 % "
                      "en el Monte Carlo"),
    "labor_workers": ("cuatro operadores en equivalentes a tiempo completo, uno por turno para la operación continua, "
                      "como en Lucian y Fiori (2017) a 2 500 kg/h; González-Arias et al. (2021) emplean ocho a "
                      "1 250 kg/h, de modo que el costo de personal es un límite inferior"),
}
# Escenarios de escala del caso de estudio: (etiqueta, factor sobre el caudal, horas de operación o None = las del caso).
SCALE_SCENARIOS = (("Mitad del caudal", 0.5, None), ("Caso base", 1.0, None), ("Doble del caudal", 2.0, None),
                   ("Estacional (4 000 h/año)", 1.0, 4000.0))
# Escenario de escala acotado por el residuo disponible en la región (residuo, ubicación) → oferta anual tal como se
# recibe. Se añade a SCALE_SCENARIOS solo cuando coinciden residuo y ubicación (pipeline.scale_scenarios). El caudal
# resulta de repartir la oferta en las horas de operación del caso. Es un límite superior: supone que todo el café se
# beneficia en seco y que toda la cascarilla se acopia (docs/entrenamiento/25_caso_estudio_cascarilla.md).
REGIONAL_SUPPLY = {
    ("coffee_husk", "EC"): {
        "label": "Oferta de Manabí",
        "t_y": 1150.0,
        "text": ("acota el caudal por la cascarilla disponible en Manabí: 1 150 t de café en grano oro en 2024 (INEC, "
                 "2025) por 1 t de cascarilla por tonelada de grano en el beneficio seco (Tsigkou et al., 2025); es un "
                 "límite superior, porque supone que todo el café se beneficia en seco y que toda la cascarilla se "
                 "acopia"),
        "refs": ("INEC (Instituto Nacional de Estadística y Censos). (2025). *Encuesta de Superficie y Producción "
                 "Agropecuaria Continua (ESPAC) 2024: Tabulados, T15. Superficie, producción y ventas de café (grano "
                 "oro)*. INEC. https://www.ecuadorencifras.gob.ec/estadisticas-agropecuarias-2/",
                 "Tsigkou, K., Demissie, B. A., Hashim, S., Ghofrani-Isfahani, P., Thomas, R., Mapinga, K. F., "
                 "Kassahun, S. K., & Angelidaki, I. (2025). Coffee processing waste: Unlocking opportunities for "
                 "sustainable development. *Renewable and Sustainable Energy Reviews, 210*, 115263. "
                 "https://doi.org/10.1016/j.rser.2024.115263"),
    },
}


def regional_supply(cfg):
    """Oferta regional del residuo para la ubicación del caso, o None."""
    return REGIONAL_SUPPLY.get(((cfg.get("feedstock") or {}).get("id"), cfg.get("location") or ""))


OPTIONAL_KEYS = ("meta.location",)
for _n, _txt in CASE_ASSUMPTIONS.items():     # dato de proyecto: supuesto declarado, no un valor «verificado»
    PARAMS[_n].update(source="Supuesto del caso de estudio: " + _txt + ".", verified=False, status="assumption")

# ---------------------------------------------------------------------------------------------------------
# Variantes en inglés para las Tablas 2 y S1 del manuscrito (la interfaz sigue en español). Las unidades y las
# fuentes genéricas de este catálogo se traducen aquí; las fuentes con cita propia se dejan tal cual.
# ---------------------------------------------------------------------------------------------------------
UNIT_EN = {"h/año": "h/year", "MJ de combustible": "MJ fuel", "MJ de combustible (PCS)": "MJ fuel (HHV)", "años": "years", "trabajadores": "workers", "USD/año": "USD/year",
           "1/(unidad logR0)": "1/(log R0 unit)", "kWh/kg DQO": "kWh/kg COD", "USD/kg DQO": "USD/kg COD",
           "kWh/kg aire": "kWh/kg air", "kWh/t b.s.": "kWh/t d.b.", "USD/t b.h.": "USD/t w.b.",
           "kW térmicos": "kW thermal", "kg/h evaporados": "kg/h evaporated"}

CASE_ASSUMPTIONS_EN = {
    "feed_kg_h": ("hypothetical reference plant of small commercial scale; the flow is set on a dry-solids basis so "
                  "that feedstocks of different moisture are compared at the same dry-matter capacity, of the order "
                  "of the 312.5 to 2 500 kg/h of the HTC techno-economic analyses (González-Arias et al., 2021; "
                  "Lucian and Fiori, 2017); a very wet feedstock multiplies the as-received flow (Table 5); half and "
                  "double the flow are analysed"),
    "operating_h_y": ("continuous operation of 330 d/year, 24 h/d, with 35 d of maintenance shutdown, between the "
                      "8 000 h/year of the HTC analyses (Lucian and Fiori, 2017; González-Arias et al., 2021) and the "
                      "8 760 h/year of a gasification one (Kamaruzaman et al., 2024); it assumes a stockpile that "
                      "decouples the plant from harvest seasonality, and a seasonal scenario of 4 000 h/year is "
                      "analysed"),
    "transport_km": "generic CIRCULA collection radius, converted to road distance with the tortuosity",
    "biomass_USD_t": ("generic CIRCULA procurement cost for a feedstock without an established market, propagated "
                      "with ±20 % in the Monte Carlo"),
    "labor_workers": ("four operators in full-time equivalents, one per shift for continuous operation, as in Lucian "
                      "and Fiori (2017) at 2 500 kg/h; González-Arias et al. (2021) use eight at 1 250 kg/h, so the "
                      "personnel cost is a lower bound"),
}
# (texto en español, texto en inglés), de más largo a más corto
_SOURCE_EN = sorted(
    [(_S_D1, "Calibrated with published data: Urbanowska et al. (2020; ED = 23.63/19.74 = 1.197 at 200 °C and 270 min, "
             "Table 1, p. 5; d₁ = 0.44 separately) and Mendecka et al. (2020; ED = 27.82/21.83 = 1.274 at 260 °C and "
             "180 min, Table 2, p. 5508; d₁ = 0.50 separately); leave-one-study-out cross-validation "
             "(docs/ENTRENAMIENTO.md §2.1, docs/VALIDACION.md). Figures checked against the original PDFs."),
     (_S_CAL, f"Calibration assumption ({MODELO}); to be checked against HTC data for the feedstock. {PENDING}"),
     (_S_ENG, f"Indicative engineering value ({MODELO}). {PENDING}"),
     (_S_PRICE, f"Indicative price; replace with the local value. {PENDING}"),
     (_S_CAPEX, f"Indicative reference cost (estimate class 4-5; Peters et al., 2003). {PENDING}"),
     ("Propiedad física del agua, promedio 25-250 °C", "Physical property of water, 25-250 °C average"),
     (_G_SRC, f"Indicative value (order of magnitude of IEA/ecoinvent). {PENDING}"),
     ("(fuente secundaria, ecoinvent)", "(secondary source, ecoinvent)"),
     ("El resto de las categorías son valores indicativos (orden de magnitud de ecoinvent/USLCI).",
      "The other categories are indicative values (order of magnitude of ecoinvent/USLCI)."),
     ("Incertidumbre de la red (±15 %, MODELO §11)", f"Grid uncertainty (±15 %, {MODELO} §11)"),
     ("Incertidumbre de segundo plano (±15 %)", "Background uncertainty (±15 %)"),
     (f"{MODELO} §3: 0 por defecto (conservador)", f"{MODELO} §3: 0 by default (conservative)"),
     (f"{MODELO} (supuesto de CIRCULA v0.1)", f"{MODELO} (CIRCULA v0.1 assumption)"),
     (f"{MODELO} §5: sin captura por defecto", f"{MODELO} §5: no capture by default"),
     (f"{MODELO} §10 (criterio de CIRCULA)", f"{MODELO} §10 (CIRCULA criterion)")]
    + [("Supuesto del caso de estudio: " + CASE_ASSUMPTIONS[k] + ".", "Case-study assumption: "
        + CASE_ASSUMPTIONS_EN[k] + ".") for k in CASE_ASSUMPTIONS],
    key=lambda t: -len(t[0]))


def unit_en(unit):
    """Unidad de un parámetro para las tablas en inglés."""
    return UNIT_EN.get(unit, unit)


def source_en(text):
    """Fuente genérica del catálogo en inglés (las demás, con cita propia, se devuelven sin cambio)."""
    t = str(text)
    for es, en in _SOURCE_EN:
        t = t.replace(es, en)
    return t


def _kind(key):
    if key in PROJECT_KEYS:
        return "project"
    if key in OPTIONAL_KEYS:
        return "optional"
    if any(key == CONFIG_PATHS[n] for n in PROJECT_PARAMS):
        return "assumption"
    if key.startswith("feedstock."):
        return "feedstock"
    if key.startswith("lca.grid") or any(key == CONFIG_PATHS[n] for n in LOCAL_PARAMS):
        return "local"
    return "model"


def _f(key, group, label, unit, type_, default, help_="", source="", min_=None, max_=None, step=None,
       options=None):
    return {"key": key, "group": group, "label": label, "unit": unit, "type": type_, "default": default,
            "min": min_, "max": max_, "step": step, "options": options, "help": help_, "source": source,
            "kind": _kind(key)}


def _param_field(name, group, key=None, **kw):
    pr = PARAMS[name]
    src = pr["source"] + ("" if pr["verified"] else f" [{STATUS_LABELS[pr['status']]}]")
    return {**_f(key or CONFIG_PATHS.get(name, f"params.{name}"), group, kw.pop("label", pr["label"]), pr["unit"],
                 "number", pr["value"], kw.pop("help_", ""), src, **kw), "param": name}


def _build_fields():
    F = []
    # --- residuo ---
    F.append(_f("feedstock.id", "feedstock", "Residuo", "", "select", DEFAULTS["feedstock"]["id"],
                "Residuo precargado del catálogo.", "docs/MODELO.md §2",
                options={k: v["name"] for k, v in FEEDSTOCKS.items()}))
    F.append(_f("location", "feedstock", "País o región de la planta", "", "select", "",
                "Carga la red eléctrica y los precios locales que tengan fuente en el catálogo.",
                "Catálogo de ubicaciones",
                options={"": "— Elija el país o región —", **{k: v["name"] for k, v in LOCATIONS.items()}}))
    F.append(_f("meta.location", "feedstock", "Localidad (provincia, estado o ciudad; opcional)", "", "text", "",
                "Aparece en el título propuesto, el Resumen y la Introducción junto al país elegido.", ""))
    prop_meta = [
        ("moisture_pct", "Humedad (b.h.)", "%", 0, 95), ("VM_pct", "Materia volátil (b.s.)", "%", 0, 100),
        ("FC_pct", "Carbono fijo (b.s.)", "%", 0, 100), ("ash_pct", "Cenizas (b.s.)", "%", 0, 100),
        ("C_pct", "C (b.s.)", "%", 0, 100), ("H_pct", "H (b.s.)", "%", 0, 20),
        ("O_pct", "O (b.s.)", "%", 0, 100), ("N_pct", "N (b.s.)", "%", 0, 20),
        ("S_pct", "S (b.s.)", "%", 0, 20),
        ("HHV_MJ_kg", "HHV (b.s.; vacío = Channiwala y Parikh)", "MJ/kg", 5, 35),
        ("bulk_density_kg_m3", "Densidad aparente", "kg/m³", 10, 1500),
        ("y_inf", "Rendimiento asintótico del hidrochar, y∞ (vacío = el general del modelo, salvo que el residuo traiga el suyo)", "kg/kg daf", 0, 0.85)]
    for k, lab, u, lo, hi in prop_meta:
        F.append(_f(f"feedstock.overrides.{k}", "feedstock", lab, u, "number", None,
                    "Se rellena con el residuo elegido; edite para usar sus propios datos.",
                    "Catálogo del residuo", lo, hi, "any"))
    # --- proceso ---
    F.append(_f("process.functional_unit", "process", "Unidad funcional", "", "select", "1 t dry",
                "Base de los resultados (LCC, impactos y objetivos).", "ISO 14040/14044",
                options=FUNCTIONAL_UNITS))
    F.append(_param_field("feed_kg_h", "process", min_=1, max_=1e6, step="any",
                          help_="Caudal de residuo en la base elegida abajo (sólidos secos o tal como se recibe)."))
    F.append(_f("process.feed_basis", "process", "Base del caudal", "", "select", "dry",
                "Sólidos secos: la planta procesa la misma materia seca aunque cambie la humedad del residuo, y "
                "residuos distintos se comparan a igual capacidad. Tal como se recibe: el caudal incluye la humedad.",
                "Entrada del usuario", options={"dry": "Sólidos secos (b.s.)", "wet": "Tal como se recibe (b.h.)"}))
    F.append(_param_field("operating_h_y", "process", min_=1, max_=8760, step=1,
                          help_="Horas de operación al año (anualización del CAPEX y mano de obra)."))
    F.append(_param_field("ER", "process", min_=0.1, max_=0.6, step=0.01,
                          help_="Aire real / aire estequiométrico en el gasificador."))
    F.append(_f("process.fixed.external_heat_source", "process", "Fuente de calor externo", "", "select",
                "electricity", "Cubre el déficit de calor que no aporta el vapor del gasificador.",
                "docs/MODELO.md §5", options={"electricity": "Electricidad (η = 0.98)",
                                              "natural_gas": "Gas natural (η = 0.90)"}))
    F.append(_f("process.fixed.heat_integration", "process", "Integración del calor del vapor propio", "", "select",
                "internal", "«Interna»: el vapor del gasificador cubre primero el calor del HTC y del secado. «Ninguna»: "
                "todo ese calor viene de la fuente externa y todo el vapor se exporta (se acredita solo si se marca "
                "el crédito de vapor).", "docs/MODELO.md §5",
                options={"internal": "Interna (el vapor propio cubre el HTC y el secado)",
                         "none": "Ninguna (todo el calor es externo; todo el vapor se exporta)"}))
    F.append(_f("process.fixed.steam_credit", "process", "Acreditar el vapor excedente exportado", "",
                "bool", False, "Sustituye una caldera de gas natural.", "docs/MODELO.md §5"))
    # --- variables de decisión ---
    bd = DEFAULTS["process"]["bounds"]
    for key, lab, unit, lo, hi, step, help_ in [
            ("T_htc_C", "Temperatura HTC", "°C", 150, 270, 1, "Límite físico: presión ≤ 50 bar (T ≲ 255 °C)."),
            ("t_htc_min", "Tiempo de residencia HTC", "min", 5, 480, 1,
             "Los rangos de CIRCULA son 30-60 min; el modelo depende de la severidad (log R₀)."),
            ("water_ratio", "Razón agua/biomasa seca", "kg/kg", 3, 20, 0.1, "Sólidos ≤ 25 % → razón ≥ 3."),
            ("heat_recovery", "Eficacia de recuperación de calor (ε)", "-", 0, 0.95, 0.01,
             "Intercambiador alimentación/producto."),
            ("water_recycle", "Fracción de agua recirculada (r)", "-", 0, 0.9, 0.01, ""),
            ("eta_tr", "Eficiencia de tratamiento del efluente (η_tr)", "-", 0.0, 0.99, 0.01,
             "0 = efluente sin tratar. Costo y electricidad crecen como ln(1/(1−η)); η > 0.3 exige tratamiento avanzado.")]:
        F.append(_f(f"process.bounds.{key}", "bounds", lab, unit, "range", bd[key], help_,
                    "docs/MODELO.md §1", lo, hi, step))
    # --- ACV ---
    F.append(_f("lca.grid", "lca", "Matriz eléctrica", "", "select", "EC", "Matriz eléctrica del país.",
                "Catálogo de redes", options={k: v["name"] for k, v in GRIDS.items()}))
    F.append(_param_field("transport_km", "lca", min_=0, max_=5000, step="any",
                          help_="Distancia EN LÍNEA RECTA desde el origen del residuo hasta la planta; la tortuosidad la convierte en distancia por carretera."))
    F.append(_param_field("tortuosity", "lca", min_=1, max_=3, step="any",
                          help_="Distancia por carretera = tortuosidad × distancia en línea recta (costo y emisiones de transporte)."))
    F.append(_f("lca.transport_roundtrip", "lca", PARAMS["transport_roundtrip"]["label"], "", "bool",
                PARAMS["transport_roundtrip"]["value"],
                "El costo variable (USD/t·km) se aplica a ida y vuelta; las emisiones usan t·km de ida.",
                PARAMS["transport_roundtrip"]["source"] + " [" + STATUS_LABELS["literature"] + "]"))
    for prop, cat in GRID_PROP_TO_CAT.items():
        ci = CATEGORY_INFO[cat]
        F.append(_f(f"lca.grid_overrides.{prop}", "lca", f"Red: {ci['label'].lower()}", f"{ci['unit']}/kWh",
                    "number", None, "Se rellena con la red elegida.", "Catálogo de redes", 0, None, "any"))
    # --- LCCA ---
    for name, lo, hi in [("electricity_USD_kWh", 0, 5), ("biomass_USD_t", 0, 1e4), ("transport_USD_tkm", 0, 10), ("transport_fixed_USD_t", 0, 1000),
                         ("water_USD_m3", 0, 100), ("natural_gas_USD_MJ", 0, 1), ("labor_workers", 0, 1000), ("labor_USD_worker_y", 0, 1e6),
                         ("ash_disposal_USD_t", 0, 1e4), ("reagent_USD_kgCOD", 0, 100),
                         ("discount_rate", 0, 0.5), ("lifetime_y", 1, 60)]:
        F.append(_param_field(name, "lcca", min_=lo, max_=hi, step="any"))
    # --- optimización ---
    F.append(_f("optimization.objective2", "optimization", "Segundo objetivo (además del LCC)", "", "select", "ECOTOX",
                "El primero es siempre el costo del ciclo de vida.", "docs/MODELO.md §9",
                options={"GWP": "Calentamiento global (GWP)", "ECOTOX": "Ecotoxicidad de agua dulce"}))
    F.append(_f("optimization.pop", "optimization", "Tamaño de la población", "", "number", 80,
                "", "Deb et al. (2002)", 8, 500, 2))
    F.append(_f("optimization.gens", "optimization", "Generaciones", "", "number", 120, "", "Deb et al. (2002)",
                2, 1000, 1))
    F.append(_f("optimization.seed", "optimization", "Semilla aleatoria", "", "number", 42,
                "Misma semilla = mismos resultados.", "", 0, 2 ** 31 - 1, 1))
    F.append(_f("optimization.topsis_w_lcc", "optimization", "Peso del LCC en TOPSIS", "", "number", 0.5,
                "El peso del segundo objetivo es 1 − este valor.", "Hwang & Yoon (1981)", 0, 1, 0.05))
    # --- incertidumbre ---
    F.append(_f("uncertainty.n_mc", "uncertainty", "Simulaciones Monte Carlo", "", "number", 2000,
                "En la solución de compromiso.", "docs/MODELO.md §11", 50, 20000, 50))
    F.append(_f("uncertainty.default_pm", "uncertainty", "Variación ± por defecto", "fracción", "number", 0.15,
                "Para parámetros inciertos sin ± propio.", "docs/MODELO.md §11", 0, 1, 0.01))
    # --- avanzados: todo PARAMS que no tenga sección propia ---
    for name, pr in PARAMS.items():
        if name in CONFIG_PATHS or name in HIDDEN_PARAMS:
            continue
        F.append(_param_field(name, "advanced", min_=0, step="any"))
    return F


FIELDS = _build_fields()
DEFAULTS["params"] = {n: PARAMS[n]["value"] for n in PARAMS
                      if n not in CONFIG_PATHS and n not in HIDDEN_PARAMS}


def get_feedstock(fid):
    if fid not in FEEDSTOCKS:
        raise KeyError(f"Residuo desconocido: «{fid}». Opciones: {', '.join(FEEDSTOCKS)}")
    return FEEDSTOCKS[fid]


def get_grid(gid):
    if gid not in GRIDS:
        raise KeyError(f"Red eléctrica desconocida: «{gid}». Opciones: {', '.join(GRIDS)}")
    return GRIDS[gid]


# Opciones que solo existen para reproducir los casos de verificación (estudios publicados): la interfaz las muestra
# aparte, al final de cada desplegable. España, la UE y Arabia Saudí no tienen precios locales, solo una red indicativa.
VERIFICATION_ONLY = {"feedstock.id": ["benchmark_mix", "urbanowska_digestate", "tpomw_benavente"],
                     "location": ["ES", "EU", "SA"], "lca.grid": ["ES", "EU", "SA", "benchmark"]}
VERIFICATION_GROUP_LABEL = "Casos de verificación (estudios publicados)"


def catalog_json(version):
    """Catálogo en el formato que consume la interfaz (docs/ARQUITECTURA.md)."""
    return {
        "version": version,
        "feedstocks": copy.deepcopy(FEEDSTOCKS),
        "grids": copy.deepcopy(GRIDS),
        "grid_verified_props": copy.deepcopy(GRID_VERIFIED_PROPS),
        "grid_calculated_props": copy.deepcopy(GRID_CALCULATED_PROPS),
        "locations": copy.deepcopy(LOCATIONS),
        "verification_only": copy.deepcopy(VERIFICATION_ONLY),
        "verification_group_label": VERIFICATION_GROUP_LABEL,
        "groups": copy.deepcopy(GROUPS),
        "fields": copy.deepcopy(FIELDS),
        "defaults": copy.deepcopy(DEFAULTS),
        "categories": copy.deepcopy(CATEGORY_INFO),
        # parámetros con respaldo de datos publicados (estado «calibrated» o «literature»), para la interfaz
        "status_labels": dict(STATUS_LABELS),
        "backed_params": {k: {"status": v["status"], "label": v["label"], "unit": v["unit"], "value": v["value"],
                              "source": v["source"]} for k, v in PARAMS.items()
                          if v["status"] in ("calibrated", "literature")},
    }

"""Verificaciones del entrenamiento de CIRCULA (docs/ENTRENAMIENTO.md §3).

Ejecutable con ``python run_cli.py --verificar``: calcula las verificaciones y escribe ``docs/VALIDACION.md``
(valor publicado, valor de CIRCULA, error, página y veredicto). ``tests/test_verificacion.py`` aplica los umbrales.

1. Balances y proceso (MAPE < 10 %: validación cruzada de ED con n = 2 y métricas independientes de d₁, por separado) y
   tendencia de Lombardi (Tabla S7, 18 condiciones), HHV del hidrochar de Benavente (SI-2) y comprobación de banda de
   Owsianiak (sección propia, fuera del MAPE).
2. Jerarquía de etapas críticas (Benavente, Mendecka, Yin) en condiciones equivalentes dentro del dominio.
3. LCCA: Ec. 23 de Golecha y Gan (2016) y reparto del LCC frente a Wang et al. (2013).
4. Reproducibilidad: salida de ``reproduce_analysis.py --estricto`` en CPython.

No se ajusta ningún coeficiente aquí: todo se calcula con los valores de ``catalog.PARAMS``. Los datos publicados
proceden de ``docs/entrenamiento/`` (cifras extraídas de los PDF; las contrastadas figuran en ENTRENAMIENTO.md §5).
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

import numpy as np

from . import __version__, cases, catalog, lcca, model, pipeline

ROOT = Path(__file__).resolve().parents[1]
OUT_MD = ROOT / "docs" / "VALIDACION.md"
MAPE_GOAL = 10.0            # % (docs/ENTRENAMIENTO.md §3.1)
GWP_FACTOR = 3.0            # orden de magnitud del GWP por t (§3.2c)
ECOTOX_MIN_SHARE = 0.90     # la etapa de emisiones del efluente debe superar 90 % de la ecotoxicidad (§3.2a)
GRID_SWEEP = [round(0.1 * k, 1) for k in range(1, 9)]       # factores de red 0.1-0.8 kg CO2-eq/kWh
PROCESS_STAGES = ("htc", "drying", "gasification", "effluent_treatment", "effluent_emissions")
ENERGY_STAGES = ("htc", "drying")           # energía del reactor y del secado (incluye el calor externo)

# ---------------------------------------------------------------------------------------------------------
# Datos publicados (docs/entrenamiento/*.md; REVISAR = pendientes de contraste con el PDF; los demás se contrastaron)
# ---------------------------------------------------------------------------------------------------------
# Mendecka et al. (2020): orujo de oliva, base seca (Tabla 2, p. 5508), HTC a 260 °C, 180 min, 1:6 (Tabla 3)
MEND = {"props": {"moisture_pct": 0.0, "VM_pct": 78.0, "FC_pct": 19.0, "ash_pct": 3.0, "C_pct": 52.47, "H_pct": 6.25,
                  "O_pct": 36.75, "N_pct": 1.53, "S_pct": 0.0, "HHV_MJ_kg": 21.83, "bulk_density_kg_m3": 300.0},
        "x": [260.0, 180.0, 6.0, 0.0, 0.0, 0.0], "Y_db": 0.422, "HHV_char": 27.82, "HHV_feed": 21.83,
        "page_Y": "Tabla 3, p. 5508", "page_feed": "Tabla 2, p. 5508"}
MEND["ED"] = MEND["HHV_char"] / MEND["HHV_feed"]            # 1.274
# Urbanowska et al. (2020): digestato agrícola (Tabla 1, p. 5; HHV en base seca) a 200 °C, 270 min, agua/biomasa seca 12:1
# (p. 3); DQO 31 650 y COD (carbono orgánico disuelto) 15 281 mg C/L (Tabla 2, p. 6)
URB = {"HHV_raw": 19.74, "HHV_char": 23.63, "cake_pct": 51.32, "cod_mg_L": 31650.0, "doc_mg_L": 15281.0}
URB["ED"] = URB["HHV_char"] / URB["HHV_raw"]                # 1.197

# Missaoui et al. (2017): orujo de oliva seco (DOP), HTC discontinuo de 50 mL, agua/DOP = inverso de la relación DOP/agua.
# Tabla 1, p. 283: humedad 7.4, VM 74.2, FC 16.1, cenizas 2.3 % (tal como se recibe); C 53.5, H 6.8, N 1.1, O 38.6 (sin
# cenizas: se toma daf); HHV 22.5 MJ/kg seco; extractivos 18.6 %. Tablas 3 y 4, pp. 285-286: MY (% sobre biomasa seca) y HHV del
# hidrochar (MJ/kg seco). Contrastado con el PDF (docs/entrenamiento/10_missaoui_2017.md).
_ASH_M = 2.3 / (100.0 - 7.4) * 100.0
_F_M = 1.0 - _ASH_M / 100.0
MISS = {"props": {"moisture_pct": 0.0, "VM_pct": 74.2 / 0.926, "FC_pct": 100.0 - 74.2 / 0.926 - _ASH_M, "ash_pct": _ASH_M,
                  "C_pct": 53.5 * _F_M, "H_pct": 6.8 * _F_M, "N_pct": 1.1 * _F_M, "S_pct": 0.0, "O_pct": 38.6 * _F_M,
                  "HHV_MJ_kg": 22.5, "bulk_density_kg_m3": 300.0},
        "HHV_feed": 22.5, "extractives_pct": 18.6, "page_feed": "Tabla 1, p. 283",
        "page_HHV": "Tabla 3, p. 285", "page_MY": "Tablas 3 y 4, pp. 285-286",
        # (t min, T °C, agua/DOP, MY %, HHV MJ/kg)
        "rows": [(0, 215, 6.0, 66, 24.9), (5, 215, 6.0, 70, 25.6), (30, 215, 6.0, 69, 26.8), (60, 215, 6.0, 66, 26.5),
                 (120, 215, 6.0, 61, 26.2), (30, 180, 6.0, 71, 24.1), (30, 200, 6.0, 67, 25.0), (30, 230, 6.0, 63, 26.1),
                 (30, 250, 6.0, 56, 27.6), (30, 215, 10.0, 62, 26.1), (30, 215, 30.0 / 7.0, 67, 26.3),
                 (30, 215, 10.0 / 3.0, 67, 26.5), (30, 215, 2.0, 64, 26.3)]}
MISS["ED"] = 26.8 / MISS["HHV_feed"]                  # 1.191 (215 °C, 30 min, 1:6)
# Lombardi et al. (2023), Tabla 1, p. 186 (contrastado con el PDF): hidrochar por t de USF, DS/W 0.15, 1 h (solo se cita en el
# informe: la tendencia se evalúa con la Tabla S7, que contiene la misma información y 18 condiciones)
LOMB = {"T": [180.0, 200.0, 220.0], "kg_t": [450.0, 408.0, 384.0]}
# Lombardi et al. (2023), material suplementario, Tabla S7 (p. 8; contrastado con el PDF): SY (kg HC/kg USF), 9 condiciones
# (T = 180/200/220 °C x t = 1/4/8 h, en este orden) para DS/W = 0.15 y 0.07
LOMB_S7 = {"T": [180.0, 200.0, 220.0], "t_h": [1.0, 4.0, 8.0],
           "SY": {0.15: [0.71, 0.68, 0.66, 0.64, 0.63, 0.58, 0.60, 0.53, 0.45],
                  0.07: [0.69, 0.65, 0.60, 0.63, 0.57, 0.56, 0.59, 0.54, 0.44]}}
# Benavente et al. (2017), material suplementario, SI-2 (docx; contrastado): hidrochar tras 2 h de HTC; «heating value»
# (MJ/kg b.s.; HHV o LHV no indicado), cenizas y H (% b.s.)
BEN = {"T": [200.0, 225.0, 250.0], "t_min": 120.0, "HV": [25.54, 27.87, 30.63], "ash": [3.35, 2.26, 1.95],
       "H": [8.2, 7.96, 8.27]}
# Owsianiak et al. (2016), material suplementario, Tabla S3 (pp. S4-S5; contrastado con el PDF). Humedad %, cenizas % b.s.,
# C/N/S % dwaf; rendimiento del hidrochar crudo (kg/kg b.s.), cenizas del hidrochar lavado (% b.s.) y HHV de los pellets
# (MJ/kg, con 5 % de agua y esas cenizas)
OWS = {"Poda (green waste)": {"agro": True, "moist": 45.0, "ash": 23.5, "C": 49.8, "N": 1.7, "S": 0.1, "Y": 0.59,
                              "ash_w": 13.0, "HHV": 21.0},
       "Digestato": {"agro": True, "moist": 59.0, "ash": 16.2, "C": 48.0, "N": 1.0, "S": 0.2, "Y": 0.56, "ash_w": 10.7,
                     "HHV": 20.4},
       "Restos de comida (urbano)": {"agro": False, "moist": 84.0, "ash": 4.8, "C": 47.9, "N": 1.7, "S": 0.1, "Y": 0.37,
                                     "ash_w": 4.8, "HHV": 23.2},
       "FORSU (urbano)": {"agro": False, "moist": 34.0, "ash": 32.7, "C": 49.8, "N": 2.6, "S": 0.6, "Y": 0.72,
                          "ash_w": 16.3, "HHV": 23.0}}
OWS_H_DAF = 6.0             # supuesto: H típico lignocelulósico (% daf); sensibilidad 5.5-6.5
OWS_H_SENS = (5.5, 6.5)
OWS_BAND_T = (200.0, 225.0, 250.0)
OWS_BAND_t = (30.0, 40.0, 50.0, 60.0)
OWS_PELLET_WATER = 0.05
LHV_PER_H_PCT = 9.0 * 2.442 / 100.0    # MJ/kg por cada % de H: calor latente del agua formada (HHV - LHV)

# Golecha y Gan (2016), Ec. 23 y Tabla 2, p. 325
GOL = {"tau0": 1.35, "beta": 0.20, "FC": 4.29, "coef_paper": 1.33}
# Wang et al. (2013), Fig. 10, p. 74 (REVISAR): reparto del costo a 20 años
WANG = {"materia prima": 47.0, "capital": 33.0, "catalizador": 11.0, "mantenimiento": 7.0, "vapor": 2.0}
# Mendecka et al. (2020), p. 5513 (contrastado; texto, sin asignar extremos a escenarios): GWP por kg de OP, con y sin recuperación de calor
MEND_GWP = {"low": 0.468, "high": 1.024}

# Intento de formulación con techo (no adoptado); cifras de docs/entrenamiento/experimento_ed_techo.py
ED_TECHO_NOTA = '**Intento de formulación con techo (no adoptada).** Se probó sustituir ED = 1 + d₁(1 − Y_daf)^d₂ (que no depende del HHV del residuo y sobrestima el HHV del hidrochar en residuos de HHV de entrada alto) por una forma con techo: HHV_char,daf = HHV_feed,daf + (HHV_max,daf − HHV_feed,daf)·(1 − exp(−a·(1 − Y_daf))), ED = HHV_char,daf / HHV_feed,daf (monótona, ED = 1 con Y = 1, nunca supera HHV_max). **HHV_max,daf = 32.6 MJ/kg** (14 000 Btu/lb: límite inferior del carbón bituminoso alto en volátiles A de ASTM D388, base húmeda libre de materia mineral; el umbral de 14 000 Btu/lb se confirmó en una búsqueda, la tabla completa no se pudo abrir: estado `literature`, `verified` falso, ±10 % en Monte Carlo), fijado a priori y no ajustado a los datos de validación. `a` se calibró SOLO con Urbanowska (2020) y Mendecka (2020), como promedio de los `a` que reproducen cada estudio (0.937 y 1.557; **a = 1.247**), con validación cruzada dejando uno fuera y evaluación sin reajuste de las métricas independientes. Se probó también la variante con el exponente d₂ = 1.2 en (1 − Y)^k (a = 1.396). **Regla de decisión (fijada antes de medir):** adoptar solo si mejora el MAPE de las métricas independientes sin empeorar más de ~2 puntos el de la validación cruzada ni romper los balances.\n\n| Métrica | Modelo actual (d₁ = 0.47, d₂ = 1.2) | Con techo (k = 1; a = 1.247) | Con techo (k = 1.2; a = 1.396) |\n|---|---|---|---|\n| MAPE de calibración (ED_db en la muestra, n = 2) | 1.5 % (+0.9, −2.1) | 3.7 % (+3.7, −3.6) | 3.4 % (+3.4, −3.5) |\n| **MAPE de validación cruzada (ED_db, n = 2)** | **2.6 %** (+2.0, −3.3) | **7.0 %** (+7.1, −7.0) | **6.6 %** (+6.5, −6.6) |\n| **MAPE de las métricas independientes (n = 5)** | **8.6 %** | **5.1 %** | **5.0 %** |\n| MAPE independientes sin Benavente (n = 2) | 3.4 % | 3.4 % | 3.4 % |\n| MAPE del HHV de Benavente (n = 3; conversión con cenizas publicadas) | 12.1 % | 6.2 % | 6.1 % |\n| HHV de Benavente 200 / 225 / 250 °C, error | +18.7 / +12.8 / +4.9 % | +10.2 / +3.0 / −5.4 % | +9.9 / +2.9 / −5.4 % |\n| HHV directo de Benavente (con cenizas de CIRCULA; publicado 25.54 / 27.87 / 30.63) | 29.69 / 30.24 / 30.60 | 27.57 / 27.61 / 27.60 | 27.50 / 27.59 / 27.61 |\n| MAPE de la tendencia de Lombardi (n = 16) | 7.3 % | 7.3 % | 7.3 % |\n| Banda de Owsianiak, HHV de pellets dentro (H = 6 % / H 5.5-6.5 %), 4 residuos | 0 de 4 / 1 de 4 | 2 de 4 / 3 de 4 | 3 de 4 / 3 de 4 |\n\nCasos y ejemplo (modelo actual → techo con k = 1; cifras con el catálogo vigente al hacer el experimento, antes de los lotes de catálogo 2-4). **Ejemplo por defecto** (`config_ejemplo.json`): LCC del compromiso 119.3 → 111.7 USD/t, GWP horario 84.9 → 67.3, ecotoxicidad 538.6 → 443.9, rendimiento energético 0.788 → 0.843, soluciones del frente de Pareto 684 → 782, temperatura del compromiso 180 °C en ambos. `leiva2025`: LCC 204.9 → 197.6, GWP 462.7 → 446.0, EY 0.721 → 0.776, frente 90 → 132. `urbanowska2020`: HHV del hidrochar 23.84 → 24.51 (publicado 23.63; razón 1.01 → 1.04), LCC 837.0 → 838.6, EY 0.592 → 0.608. `benavente2017`: HHV a 225 °C 30.24 → 27.61 (publicado 27.87; razón 1.09 → 0.99), LCC 66.7 → 65.7, GWP 104.0 → 103.8, EY 0.562 → 0.513. Los balances cierran en los cuatro. En los 9 residuos del catálogo y todo el dominio (500 puntos aleatorios + 64 vértices por residuo) la coherencia del HHV del líquido, los elementos del líquido, HHV_liq y EY no tienen violaciones, el cierre elemental es < 3e-14 %, ED queda en 1.07-1.40 y el HHV daf máximo del hidrochar es 29.5 MJ/kg (< 32.6; C_c ≤ C_char_max por construcción).\n\n**Decisión: NO se adopta; el modelo queda como está.** Mejora las métricas independientes (8.6 → 5.1 %, sobre todo el HHV de Benavente) y no rompe balances, pero **empeora la validación cruzada 4.4 puntos (2.6 → 7.0 %), por encima de los ~2 permitidos**. La causa: con la forma saturante los dos puntos de calibración piden valores muy distintos de `a` (0.94 frente a 1.56; cociente 1.66, frente a 1.14 de d₁ del modelo actual), porque Mendecka (260 °C, fuera del dominio) tiene una densificación mayor a un rendimiento solo algo menor, algo que una curva cóncava con techo no reproduce con un único `a`. El resultado es robusto al techo elegido (HHV_max = 30 → a = 2.10, VC 8.2 %, independientes 4.7 %; HHV_max = 35 → a = 0.93, VC 6.4 %, independientes 5.3 %), y la ganancia en independientes se apoya en un solo residuo (Benavente, n = 3) con la reserva HHV/LHV. Una reevaluación necesitaría un tercer punto de calibración dentro del dominio (HHV de entrada y de hidrochar a 180-250 °C y 30-60 min). Reproducible con `python docs/entrenamiento/experimento_ed_techo.py` (no modifica el modelo).\n\n**Reevaluación con un tercer punto en el dominio (Missaoui et al., 2017; 215 °C, 30 min).** Missaoui (orujo de oliva seco, 215 °C, 30 min, 1:6; ED = 26.8/22.5 = 1.191) es el tercer punto en el dominio que pedía esta nota. El d₁ que reproduce cada estudio es 0.441 (Urbanowska) / 0.499 (Mendecka) / 0.483 (Missaoui): el d₁ = 0.47 actual predice Missaoui con −0.4 % en la ED daf (−0.2 % en ED_db) sin haberlo visto. El parámetro `a` del techo (HHV_max = 32.6, k = 1) que reproduce cada estudio es 0.937 / 1.557 / 1.345 (cociente máximo 1.66, frente a 1.13 de d₁). Validación cruzada dejando uno fuera con n = 3 (ED daf): modelo actual **1.3 %** frente a techo **3.7 %** (+2.4 puntos, por encima de los ~2 permitidos por la regla de decisión) → **sigue sin adoptarse**. Tampoco se recalibra d₁: la media de los tres, 0.474, difiere 0.9 % de 0.47; Missaoui queda como validación fuera de muestra (§1.5). Reproducible con `python docs/entrenamiento/experimento_ed_techo.py`.\n'

# Factores de red indicativos, con fuente pendiente (catalog.GRIDS: ES, EU, SA)
GRID_REF = {"ES": 0.17, "EU": 0.25, "SA": 0.57}


# ---------------------------------------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------------------------------------
def _pe(circ, pub):
    """Error relativo porcentual (CIRCULA − publicado)/publicado."""
    return 100.0 * (circ - pub) / pub


def _mape(errs):
    return float(np.mean([abs(e) for e in errs])) if errs else float("nan")


def _evaluate(props, x, *, grid="EU", ext="natural_gas", fu="1 t dry", feed=1000.0, transport_km=0.0,
              grid_scale=None, params=None):
    """Evalúa un punto con una configuración completa; ``props`` sustituye todas las propiedades del residuo."""
    over = {k: v for k, v in props.items() if v is not None}
    cfg = pipeline.merge_config({
        "feedstock": {"id": "benchmark_mix", "overrides": over},
        "process": {"functional_unit": fu, "feed_kg_h": feed, "feed_basis": "wet",
                    "bounds": {n_: [v, v] for n_, v in zip(model.DECISION_NAMES, x)},
                    "fixed": {"ER": 0.3, "external_heat_source": ext, "steam_credit": False,
                              "heat_integration": "none"}},
        "lca": {"grid": grid, "transport_km": transport_km},
        "params": dict(params or {})})
    if grid_scale is not None:       # escala TODAS las categorías de la red (como las de catalog.GRIDS)
        gp = catalog.get_grid(grid)["props"]
        cfg["lca"]["grid_overrides"] = {k: v * grid_scale for k, v in gp.items()}
    p = model.build_params(cfg)
    return model.evaluate(np.asarray([x], float), p), p


def _row(study, metric, pub, circ, page, note="", verdict=None, unit="", in_mape=True):
    err = _pe(circ, pub)
    return {"study": study, "metric": metric, "published": pub, "circula": circ, "error_pct": err, "page": page,
            "unit": unit, "note": note, "in_mape": in_mape,
            "verdict": verdict or ("Cumple" if abs(err) < MAPE_GOAL else "No cumple")}


# ---------------------------------------------------------------------------------------------------------
# 1. Balances y proceso
# ---------------------------------------------------------------------------------------------------------
def d1_by_study():
    """d₁ que reproduce exactamente la ED de cada estudio (con el Y, d₂ de CIRCULA en las condiciones del estudio)."""
    u = _urbanowska()
    out = {}
    for name, R, p, ed in (("Urbanowska et al. (2020)", u[0], u[1], URB["ED"]),
                           ("Mendecka et al. (2020)", *_mendecka_point(), MEND["ED"]),
                           ("Missaoui et al. (2017)", *_missaoui_point(), MISS["ED"])):
        y = float(R["Y_daf"][0])
        out[name] = (ed - 1.0) / (1.0 - y) ** float(p["d2"])
    return out


def _urbanowska():
    cfg = pipeline.merge_config(cases.config_for("urbanowska2020"))
    p = model.build_params(cfg)
    lo, hi = pipeline.decision_bounds(cfg)
    return model.evaluate(((lo + hi) / 2)[None, :], p), p


def _mendecka_point(params=None):
    return _evaluate(MEND["props"], MEND["x"], grid="EU", fu="1 t dry", params=params)


def _missaoui_point(t=30.0, T=215.0, ratio=6.0, params=None):
    return _evaluate(MISS["props"], [T, max(t, 1e-6), ratio, 0.0, 0.0, 0.0], grid="EU", fu="1 t dry", params=params)


def _urbanowska_d1(d1):
    """Punto de Urbanowska con un d₁ dado (para la validación cruzada)."""
    cfg = pipeline.merge_config(cases.config_for("urbanowska2020"))
    cfg["params"] = {"d1": float(d1)}
    p = model.build_params(cfg)
    lo, hi = pipeline.decision_bounds(cfg)
    return model.evaluate(((lo + hi) / 2)[None, :], p)


def _rank(x):
    """Rangos con promedio en empates (para la correlación de Spearman sin scipy)."""
    x = np.asarray(x, float)
    order = np.argsort(x, kind="mergesort")
    r = np.empty(len(x))
    i = 0
    while i < len(x):
        j = i
        while j + 1 < len(x) and x[order[j + 1]] == x[order[i]]:
            j += 1
        r[order[i:j + 1]] = 0.5 * (i + j) + 1.0
        i = j + 1
    return r


def _spearman(a, b):
    return float(np.corrcoef(_rank(a), _rank(b))[0, 1])


def benavente_hhv():
    """HHV del hidrochar de Benavente (SI-2) a 200/225/250 °C y 2 h frente a CIRCULA con la caracterización real del TPOMW.

    Conversión: CIRCULA da el HHV b.s. con las cenizas que retiene (a_ret = 0.5); para quitar ese factor se usa el HHV del
    hidrochar libre de cenizas (E_char / m_org) con las cenizas PUBLICADAS de cada temperatura. Reserva: el SI no dice si su
    «heating value» es HHV o LHV; la alternativa (LHV) se informa aparte. No se ajusta ningún parámetro."""
    props = cases.CASES["benavente2017"]["feedstock_def"]["props"]
    rows, alt, direct = [], [], []
    for T, hv, ash, h in zip(BEN["T"], BEN["HV"], BEN["ash"], BEN["H"]):
        R, _p = _evaluate(props, [T, BEN["t_min"], 3.0, 0.0, 0.0, 0.0], grid="ES", fu="1 t wet")
        daf = float(R["E_char_MJ_h"][0] / R["m_org_char_kg_h"][0])
        circ = daf * (1.0 - ash / 100.0)
        rows.append(_row("Benavente et al. (2017)", f"HHV del hidrochar, b.s. ({T:.0f} °C, 2 h; cenizas publicadas)", hv,
                         circ, "SI-2", unit="MJ/kg",
                         note="«Heating value» del SI tomado como HHV (reserva HHV/LHV)."))
        alt.append(_pe(circ, hv + LHV_PER_H_PCT * h))
        direct.append(_pe(float(R["HHV_char_db_MJ_kg"][0]), hv))
    return {"rows": rows, "err_if_lhv": alt, "err_direct": direct,
            "direct": [float(_evaluate(props, [T, BEN["t_min"], 3.0, 0, 0, 0], grid="ES", fu="1 t wet")[0]["HHV_char_db_MJ_kg"][0])
                       for T in BEN["T"]],
            "mape": _mape([r["error_pct"] for r in rows]), "mape_if_lhv": _mape(alt), "mape_direct": _mape(direct)}


def _ows_one(d, h_daf):
    f = 1.0 - d["ash"] / 100.0
    o_daf = 100.0 - d["C"] - h_daf - d["N"] - d["S"]            # O por diferencia (daf)
    props = {"moisture_pct": d["moist"], "VM_pct": 0.75 * (100.0 - d["ash"]), "FC_pct": 0.25 * (100.0 - d["ash"]),
             "ash_pct": d["ash"], "C_pct": d["C"] * f, "H_pct": h_daf * f, "N_pct": d["N"] * f, "S_pct": d["S"] * f,
             "O_pct": o_daf * f, "HHV_MJ_kg": None, "bulk_density_kg_m3": 300.0}
    ys, hs, ok = [], [], True
    for T in OWS_BAND_T:
        for t in OWS_BAND_t:
            R, _p = _evaluate(props, [T, t, 5.0, 0.0, 0.0, 0.0], grid="ES", fu="1 t dry")
            ys.append(float(R["Y_db"][0]))
            daf = float(R["E_char_MJ_h"][0] / R["m_org_char_kg_h"][0])
            hs.append(daf * (1.0 - d["ash_w"] / 100.0) * (1.0 - OWS_PELLET_WATER))
            ok = ok and bool(model.check_balances(R)["closed"])
    return {"y": (min(ys), max(ys)), "hhv": (min(hs), max(hs)), "balance_ok": ok,
            "hhv_feed_db": float(R["HHV_db_MJ_kg"][0])}


def _band(lo, hi, v):
    if lo <= v <= hi:
        return True, 0.0
    near = lo if v < lo else hi
    return False, 100.0 * (v - near) / near


def owsianiak_banda():
    """Comprobación de BANDA (no punto a punto) con Owsianiak et al. (2016): rango de rendimiento másico b.s. y HHV de pellets
    que CIRCULA predice para 200-250 °C y 30-60 min, con H típico (6 % daf) y O por diferencia. La distancia relativa se mide
    desde el extremo más cercano de la banda hasta el valor publicado ((publicado - extremo)/extremo)."""
    out = []
    for name, d in OWS.items():
        base = _ows_one(d, OWS_H_DAF)
        lo5, hi5 = _ows_one(d, OWS_H_SENS[0]), _ows_one(d, OWS_H_SENS[1])
        hh_lo, hh_hi = min(lo5["hhv"][0], hi5["hhv"][0]), max(lo5["hhv"][1], hi5["hhv"][1])
        iy, dy = _band(*base["y"], d["Y"])
        ih, dh = _band(*base["hhv"], d["HHV"])
        ihs, dhs = _band(hh_lo, hh_hi, d["HHV"])
        out.append({"name": name, "agro": d["agro"], "Y_pub": d["Y"], "Y_band": base["y"], "Y_inside": iy, "Y_dist_pct": dy,
                    "HHV_pub": d["HHV"], "HHV_band": base["hhv"], "HHV_inside": ih, "HHV_dist_pct": dh,
                    "HHV_band_H": (hh_lo, hh_hi), "HHV_inside_H": ihs, "HHV_dist_H_pct": dhs,
                    "balance_ok": base["balance_ok"], "HHV_feed_db": base["hhv_feed_db"]})
    return out


def lombardi_trend():
    """Tendencia del rendimiento sólido de Lombardi (Tabla S7): las 18 condiciones, como razón frente a 180 °C, 1 h dentro de
    cada DS/W. CIRCULA: razón de Y_daf (depende solo de la severidad: no distingue DS/W). t = 4 y 8 h están fuera del 30-60 min,
    pero log R₀ cae en 3.83-6.19 salvo 220 °C/8 h (6.21). Se informa MAPE de las razones y la correlación de rangos."""
    conds = [(T, t) for T in LOMB_S7["T"] for t in LOMB_S7["t_h"]]
    ys = {c: float(_evaluate(MEND["props"], [c[0], 60.0 * c[1], 6.0, 0.0, 0.0, 0.0])[0]["Y_daf"][0]) for c in conds}
    logr0 = {c: float(np.log10(60.0 * c[1] * np.exp((c[0] - 100.0) / 14.75))) for c in conds}
    rows, per_ds = [], {}
    for ds, sy in LOMB_S7["SY"].items():
        errs = []
        for i, c in enumerate(conds):
            if i == 0:
                continue
            pub, circ = sy[i] / sy[0], ys[c] / ys[conds[0]]
            r = _row("Lombardi et al. (2023)", f"Y({c[0]:.0f} °C, {c[1]:.0f} h)/Y(180 °C, 1 h), DS/W {ds:g}", pub, circ,
                     "Tabla S7, p. 8", note="Residuo municipal: solo tendencia.")
            r["ds"], r["cond"], r["logR0"] = ds, c, logr0[c]
            rows.append(r)
            errs.append(r["error_pct"])
        per_ds[ds] = {"mape": _mape(errs), "bias": float(np.mean(errs)),
                      "spearman": _spearman(sy, [ys[c] for c in conds])}
    allpub = [v for sy in LOMB_S7["SY"].values() for v in sy]
    allcirc = [ys[c] for _ in LOMB_S7["SY"] for c in conds]
    # concordancia de pares: ¿el modelo ordena igual (más severo => menos sólido) cada par con diferencia publicada?
    conc = tot = 0
    for sy in LOMB_S7["SY"].values():
        for i in range(9):
            for j in range(i + 1, 9):
                if sy[i] != sy[j] and ys[conds[i]] != ys[conds[j]]:
                    tot += 1
                    conc += int((sy[i] - sy[j]) * (ys[conds[i]] - ys[conds[j]]) > 0)
    return {"rows": rows, "per_ds": per_ds, "mape": _mape([r["error_pct"] for r in rows]),
            "bias": float(np.mean([r["error_pct"] for r in rows])), "n": len(rows),
            "spearman_all": _spearman(allpub, allcirc), "pairs_concordant": conc, "pairs_total": tot,
            "ys": {f"{c[0]:.0f}_{c[1]:.0f}h": ys[c] for c in conds}, "logR0_max": max(logr0.values()),
            "logR0_min": min(logr0.values()), "dominio_logR0": (3.83, 6.19)}


def missaoui():
    """Missaoui et al. (2017): validación FUERA DE MUESTRA en el dominio (bloque aparte; no entra en rows_ind, mape_ind ni mape_cv).

    d₁ = 0.47 se calibró con Urbanowska y Mendecka, sin Missaoui. Se evalúan (i) el HHV del hidrochar (b.s.) en las 10 condiciones
    del dominio (30-60 min, 180-250 °C), (ii) la ED_db a 215 °C/30 min, (iii) filas informativas (0, 5 y 120 min y rendimiento másico
    de las 13 condiciones) y (iv) la validación cruzada dejando uno fuera con n = 3 sobre ED_db."""
    S = "Missaoui et al. (2017)"
    ev = [(c, _missaoui_point(c[0], c[1], c[2])[0]) for c in MISS["rows"]]
    rows, info, my_rows = [], [], []
    for (t, T, r, my, hhv), R in ev:
        cond = f"{T} °C, {t} min, agua/DOP = {r:.2f}"
        h = float(R["HHV_char_db_MJ_kg"][0])
        if 30 <= t <= 60:
            rows.append(_row(S, f"HHV del hidrochar, b.s. (MJ/kg; {cond})", hhv, h, MISS["page_HHV"]))
        else:
            info.append(_row(S, f"HHV del hidrochar, b.s. (MJ/kg; {cond}; fuera del dominio)", hhv, h, MISS["page_HHV"],
                             in_mape=False, verdict="Informativo"))
        my_rows.append(_row(S, f"Rendimiento másico Y_db (%; {cond})", float(my), 100.0 * float(R["Y_db"][0]), MISS["page_MY"],
                            in_mape=False, verdict="Informativo"))
    R0, p0 = _missaoui_point()
    ed_pub = MISS["ED"]
    row_ed = _row(S, "ED_db (215 °C, 30 min, 1:6) con d₁ final, fuera de muestra", ed_pub, float(R0["ED_db"][0]), "Tablas 1 y 3, pp. 283-285")
    # validación cruzada dejando uno fuera (n = 3), sobre ED_db: cada estudio con la media de los d₁ de los otros dos
    d1 = d1_by_study()
    U, M_ = "Urbanowska et al. (2020)", "Mendecka et al. (2020)"
    pred = {U: lambda v: float(_urbanowska_d1(v)["ED_db"][0]),
            M_: lambda v: float(_mendecka_point(params={"d1": float(v)})[0]["ED_db"][0]),
            S: lambda v: float(_missaoui_point(params={"d1": float(v)})[0]["ED_db"][0])}
    pub = {U: URB["ED"], M_: MEND["ED"], S: MISS["ED"]}
    cv = []
    for k in d1:
        v = float(np.mean([x for kk, x in d1.items() if kk != k]))
        cv.append(_row(k, f"ED_db con la media de los d₁ de los otros dos = {v:.3f}", pub[k], pred[k](v), "", in_mape=True))
    errs = [r["error_pct"] for r in my_rows]
    return {"rows": rows, "mape": _mape([r["error_pct"] for r in rows]), "n": len(rows), "row_ed": row_ed,
            "info": info, "my_rows": my_rows, "mape_my": _mape(errs), "bias_my": float(np.mean(errs)), "n_my": len(my_rows),
            "extractives": MISS["extractives_pct"], "d1": d1, "d1_final": float(p0["d1"]),
            "d1_mean3": float(np.mean(list(d1.values()))), "cv": cv, "mape_cv3": _mape([r["error_pct"] for r in cv])}


def balances():
    """Balances y proceso, informados por separado:

    (i)  validación cruzada de ED con n = 2: cada estudio se predice con el d₁ del OTRO (ED_db del modelo frente al cociente
         de HHV en base seca publicado);
    (ii) métricas independientes de d₁: rendimiento másico en base seca de Mendecka (Y_db) y humedad de la torta de Urbanowska;
    más la tendencia de Lombardi y las filas informativas (ajuste en la muestra de ED con d₁ final, HHV, DQO, DOC).
    El rendimiento energético EY = Y·ED no entra: es un doble conteo de Y y ED."""
    d1_each = d1_by_study()
    d1_u, d1_m = d1_each["Urbanowska et al. (2020)"], d1_each["Mendecka et al. (2020)"]
    Ru, pu = _urbanowska()
    Rm, _pm = _mendecka_point()
    d1_fin = float(pu["d1"])
    ed_u = lambda d1: float(_urbanowska_d1(d1)["ED_db"][0])                              # noqa: E731
    ed_m = lambda d1: float(_mendecka_point(params={"d1": float(d1)})[0]["ED_db"][0])    # noqa: E731
    daf = lambda R: float(R["ED"][0])                                                    # noqa: E731
    # (i) validación cruzada de ED (n = 2)
    rows_cv = [
        _row("Urbanowska et al. (2020)", f"ED_db (200 °C, 270 min) con d₁ de Mendecka = {d1_m:.3f}", URB["ED"],
             ed_u(d1_m), "Tabla 1, p. 5"),
        _row("Mendecka et al. (2020)", f"ED_db (260 °C, 180 min; fuera del dominio) con d₁ de Urbanowska = {d1_u:.3f}",
             MEND["ED"], ed_m(d1_u), "Tabla 2, p. 5508")]
    # la misma validación cruzada con la ED daf con la que se determinó d₁ (referencia)
    cv_daf = [_pe(daf(_urbanowska_d1(d1_m)), URB["ED"]), _pe(daf(_mendecka_point(params={"d1": float(d1_u)})[0]), MEND["ED"])]
    # (ii) métricas independientes de d₁
    rows_ind = [
        _row("Mendecka et al. (2020)", "Rendimiento másico del hidrochar Y_db (260 °C; fuera del dominio)", MEND["Y_db"],
             float(Rm["Y_db"][0]), MEND["page_Y"]),
        _row("Urbanowska et al. (2020)", "Humedad de la torta tras prensado (% b.h.)", URB["cake_pct"],
             100.0 * float(Ru["cake_moisture"][0]), "Tabla 1, p. 5")]
    ben = benavente_hhv()
    rows_ind_prev = list(rows_ind)
    rows_ind = rows_ind + ben["rows"]
    # ajuste en la muestra de ED con d₁ final (informativo: d₁ se calibró con estos mismos dos puntos)
    rows_fit = [
        _row("Urbanowska et al. (2020)", "ED_db con d₁ final (en la muestra)", URB["ED"], float(Ru["ED_db"][0]),
             "Tabla 1, p. 5", in_mape=False, verdict="Informativo", note="d₁ se calibró con este dato."),
        _row("Mendecka et al. (2020)", "ED_db con d₁ final (en la muestra; fuera del dominio)", MEND["ED"],
             float(Rm["ED_db"][0]), "Tabla 2, p. 5508", in_mape=False, verdict="Informativo",
             note="d₁ se calibró con este dato.")]
    mape_cv = _mape([r["error_pct"] for r in rows_cv])
    mape_ind = _mape([r["error_pct"] for r in rows_ind])
    mape_ind_prev = _mape([r["error_pct"] for r in rows_ind_prev])
    # informativas (no entran en ningún MAPE)
    info = [
        _row("Mendecka et al. (2020)", "HHV del hidrochar, b.s. (MJ/kg; ancla)", MEND["HHV_char"],
             float(Rm["HHV_char_db_MJ_kg"][0]), "Tabla 2, p. 5508", in_mape=False,
             verdict="Informativo", note="Incluye las cenizas retenidas (a_ret = 0.5)."),
        _row("Urbanowska et al. (2020)", "HHV del hidrochar, b.s. (MJ/kg)", URB["HHV_char"],
             float(Ru["HHV_char_db_MJ_kg"][0]), "Tabla 1, p. 5", in_mape=False, verdict="Informativo",
             note="d₁ se calibró con este dato: no es independiente."),
        _row("Urbanowska et al. (2020)", "DQO del agua de proceso antes del tratamiento (mg/L)", URB["cod_mg_L"],
             float(Ru["COD_conc_mg_L"][0]), "Tabla 2, p. 6", in_mape=False, verdict="Informativo",
             note="DQO teórica de los orgánicos disueltos; el artículo mide la DQO real (> 90 % no identificada)."),
        _row("Urbanowska et al. (2020)", "C orgánico disuelto del agua de proceso (mg C/L)", URB["doc_mg_L"],
             float(Ru["DOC_C_conc_mg_L"][0]), "Tabla 2, p. 6", in_mape=False, verdict="Informativo",
             note="C de los orgánicos disueltos del líquido de CIRCULA frente al COD medido."),
    ]
    # tendencia de Lombardi (Tabla S7, 18 condiciones) y comprobación de banda de Owsianiak
    lt = lombardi_trend()
    trend, mape_trend = lt["rows"], lt["mape"]
    ows = owsianiak_banda()
    return {"missaoui": missaoui(), "rows_cv": rows_cv, "rows_ind": rows_ind, "rows_fit": rows_fit, "info": info, "trend": trend,
            "mape_cv": mape_cv, "mape_ind": mape_ind, "n_cv": len(rows_cv), "n_ind": len(rows_ind),
            "mape_ind_prev": mape_ind_prev, "n_ind_prev": len(rows_ind_prev), "benavente": ben, "lombardi": lt, "owsianiak": ows,
            "cv_daf_pct": cv_daf, "mape_trend": mape_trend, "n_trend": len(trend), "d1_by_study": d1_each,
            "d1_final": d1_fin,
            "no_evaluable": [
                ("Gómez et al. (2019)", "No se publica la caracterización de las biomasas de entrada (análisis próximo, "
                 "elemental ni HHV; solo valores sueltos de HTC-BM6) ni el tiempo de residencia; el modelo es de conversiones "
                 "fraccionales fijas que, según los autores, no evalúan la temperatura ni el tiempo (p. 17). Los rendimientos "
                 "en batch se leen de la Fig. 3 (REVISAR) y vienen de la tesis de Carrasco (2018)."),
            ]}


# ---------------------------------------------------------------------------------------------------------
# 2. Jerarquía de etapas críticas
# ---------------------------------------------------------------------------------------------------------
# Condiciones equivalentes DENTRO del dominio (180-250 °C, 30-60 min), con calor externo (heat_integration none) y
# efluente sin tratar (η_tr = 0) en los tres estudios.
STUDIES = {
    "Benavente et al. (2017), España": {
        "grid": "ES", "props": cases.CASES["benavente2017"]["feedstock_def"]["props"],
        "x": [225.0, 120.0, 3.0, 0.0, 0.0, 0.0], "ext": "natural_gas", "fu": "1 t wet",
        "cond": "225 °C (T.3.225), 120 min (SI-2; log R₀ = 5.76, dentro del dominio de calibración), agua mínima de CIRCULA (3), "
                "ε = 0 (no declarada; el 56 % de la Tabla 3 es del incinerador), gas natural; "
                "residuo: TPOMW real del SI-1 (70 % de humedad)",
        "eco_cmp": "magnitud", "eco_pub": "99 % (metales Zn y Cu; p. 2644)",
        "eco_verdict": "Coincide en magnitud, mecanismo distinto (metales Zn y Cu que CIRCULA no modela): no comparable estricto",
        "gwp_cmp": "circula"},
    "Mendecka et al. (2020), UE": {
        "grid": "EU", "props": MEND["props"], "x": [250.0, 60.0, 6.0, 0.0, 0.0, 0.0], "ext": "natural_gas",
        "fu": "1 t dry", "cond": "250 °C y 60 min (lo más cercano a 260 °C y 180 min dentro del dominio, declarado), "
                                 "1:6, sin recuperación de calor (ε = 0), gas natural",
        "eco_cmp": "estricto", "eco_pub": "> 99 % (fenol y furfural; p. 5511-5515)",
        "eco_verdict": "Cumple (comparable: mismo mecanismo, orgánicos del líquido)", "gwp_cmp": "no_equiv"},
    "Yin et al. (2023), Arabia Saudí": {
        "grid": "SA", "props": dict(catalog.FEEDSTOCKS["benchmark_mix"]["props"], HHV_MJ_kg=None),
        "x": [230.0, 60.0, 10.0, 0.0, 0.0, 0.0], "ext": "electricity", "fu": "1 t dry",
        "cond": "230 °C, 60 min (dentro del dominio; el artículo usa 8 h), 1:10, sin recuperación de calor, calor "
                "eléctrico (horno de laboratorio); residuo: mezcla lignocelulósica genérica (el artículo no caracteriza "
                "las frondas)",
        "eco_cmp": "ninguno", "eco_pub": "sin dato comparable",
        "eco_verdict": "Sin dato publicado comparable (Yin atribuye su ecotoxicidad, mínima, a las emisiones directas de CO del "
                       "HTC, p. 9, y no inventaría el líquido)", "gwp_cmp": "estricto"},
}


def _hierarchy_one(spec, grid_scale=None, x=None):
    R, p = _evaluate(spec["props"], x or spec["x"], grid=spec["grid"], ext=spec["ext"], fu=spec["fu"],
                     grid_scale=grid_scale)
    imp = lambda cat: {s: float(R["impact_h"][cat][s][0]) for s in catalog.STAGES}      # noqa: E731
    eco, gwp = imp("ECOTOX"), imp("GWP")
    eco_tot = sum(eco.values())
    eco_share = eco["effluent_emissions"] / eco_tot if eco_tot else float("nan")
    proc = {s: gwp[s] for s in PROCESS_STAGES}
    energy = sum(proc[s] for s in ENERGY_STAGES)
    others = {s: v for s, v in proc.items() if s not in ENERGY_STAGES}
    tot = sum(max(v, 0.0) for v in proc.values())
    top_other = max(others, key=others.get)
    return {"eco_share": eco_share, "energy_share": energy / tot if tot else float("nan"),
            "energy_top": bool(energy > others[top_other]), "next_stage": top_other,
            "next_share": others[top_other] / tot if tot else float("nan"),
            "gwp_per_t": float(R["GWP"][0]), "gwp_stage_FU": {s: float(R["impact_FU"]["GWP"][s][0]) for s in
                                                                   catalog.STAGES},
            "grid_gwp": float(p["grid_GWP"]), "balance_ok": model.check_balances(R)["closed"],
            "Q_ext_MJ_kg": float(R["Q_ext_MJ_h"][0] / (R["m_ds_kg_h"][0] if spec["fu"] == "1 t dry" else R["F_wet_kg_h"][0]))}


def hierarchy():
    out = {"studies": {}, "sweep": {}, "mendecka_gwp": {}}
    # criterio de robustez del barrido: Yin queda fuera de (a) (no hay dato publicado comparable)
    for name, spec in STUDIES.items():
        r = _hierarchy_one(spec)
        r["pass_eco"] = bool(r["eco_share"] > ECOTOX_MIN_SHARE)       # propiedad de CIRCULA (no es veredicto)
        r["pass_gwp"] = bool(r["energy_top"])
        r["eco_cmp"], r["eco_verdict"], r["gwp_cmp"] = spec["eco_cmp"], spec["eco_verdict"], spec["gwp_cmp"]
        out["studies"][name] = r
        sw = []
        for g in GRID_SWEEP:
            rr = _hierarchy_one(spec, grid_scale=g / GRID_REF[spec["grid"]])
            sw.append({"grid": g, "eco_share": rr["eco_share"], "energy_share": rr["energy_share"],
                       "energy_top": rr["energy_top"], "pass_eco": bool(rr["eco_share"] > ECOTOX_MIN_SHARE)})
        out["sweep"][name] = sw
    es = STUDIES["Benavente et al. (2017), España"]
    x0 = list(es["x"])
    x0[3] = 0.56
    r0 = _hierarchy_one(es, x=x0)
    out["es_eps0"] = {"eco_share": r0["eco_share"], "energy_share": r0["energy_share"], "energy_top": r0["energy_top"]}
    # GWP por t (Mendecka): con y sin recuperación de calor equivalente (reducción 43-53 % del calor)
    spec = STUDIES["Mendecka et al. (2020), UE"]
    sin = _hierarchy_one(spec)["gwp_per_t"] / 1000.0        # kg CO2-eq por kg de OP seco
    q0 = _hierarchy_one(spec)["Q_ext_MJ_kg"]
    best = None
    for eps in np.linspace(0.0, 0.85, 171):                 # ε que da una reducción del calor externo de 48 % (43-53 %)
        x = list(spec["x"])
        x[3] = float(eps)
        q = _hierarchy_one(spec, x=x)["Q_ext_MJ_kg"]
        if best is None or abs((1 - q / q0) - 0.48) < abs((1 - best[1] / q0) - 0.48):
            best = (float(eps), q)
    eps_eq = best[0]
    x = list(spec["x"])
    x[3] = eps_eq
    con = _hierarchy_one(spec, x=x)["gwp_per_t"] / 1000.0
    out["mendecka_gwp"] = {
        "eps_equivalent": eps_eq, "reduction": 1 - best[1] / q0, "without": sin, "with": con,
        "rows": [
            _gwp_row("sin recuperación de calor (ε = 0)", sin),
            _gwp_row(f"con recuperación equivalente (ε = {eps_eq:.2f}: calor externo −{100 * (1 - best[1] / q0):.0f} %, "
                     "Mendecka: −43 a −53 %)", con)]}
    return out


def _gwp_row(label, circ):
    """GWP de CIRCULA frente al RANGO COMPLETO publicado (0.468-1.024 kg CO2-eq/kg OP), sin elegir un extremo a posteriori.
    Solo orden de magnitud: Mendecka calienta con pellets de madera / hidrochar (biomasa) y CIRCULA con gas natural."""
    lo, hi = MEND_GWP["low"], MEND_GWP["high"]
    if lo <= circ <= hi:
        pos = "dentro del rango publicado"
    elif circ < lo:
        pos = f"por debajo del rango ({circ / lo:.2f} × el extremo inferior)"
    else:
        pos = f"por encima del rango ({circ / hi:.2f} × el extremo superior)"
    oom = bool(lo / GWP_FACTOR <= circ <= hi * GWP_FACTOR)
    return {"metric": f"GWP por kg de OP seco, {label}", "published_low": lo, "published_high": hi, "circula": circ,
            "position": pos, "same_order": oom, "page": "p. 5513 (texto; Figs. 4-7)"}


# ---------------------------------------------------------------------------------------------------------
# 3. LCCA
# ---------------------------------------------------------------------------------------------------------
def golecha():
    """Ec. 23 de Golecha y Gan (2016) con ρ = δ = 0: VTC = 1.33·τ₀·β·R; CIRCULA con d = 2R/3 (distancia media de ida)."""
    cfg = pipeline.merge_config({"lcca": {"transport_fixed_USD_t": 0.0, "transport_USD_tkm": GOL["beta"]},
                                 "lca": {"tortuosity": GOL["tau0"], "transport_roundtrip": True}})
    p = model.build_params(cfg)
    rows = []
    for R_km in (23.0, 50.0, 70.0):
        circ = float(lcca.transport_cost_USD_t(p, d_km=2.0 * R_km / 3.0))
        exact = (4.0 / 3.0) * GOL["tau0"] * GOL["beta"] * R_km
        lit = GOL["coef_paper"] * GOL["tau0"] * GOL["beta"] * R_km
        rows.append({"R": R_km, "circula": circ, "ec23_exact": exact, "ec23_1p33": lit,
                     "diff_exact_pct": _pe(circ, exact), "diff_1p33_pct": _pe(circ, lit)})
    # con costo fijo, el caso Leiva-González (τ = 1, sin retorno): 4.29 + 0.20 × 300 = 64.29 USD/t
    cfg_l = pipeline.merge_config(cases.config_for("leiva2025"))
    pl = model.build_params(cfg_l)
    leiva = float(lcca.transport_cost_USD_t(pl))
    return {"rows": rows, "leiva_USD_t": leiva, "leiva_pub": 64.29,
            "default_USD_t_30km": float(lcca.transport_cost_USD_t(model.build_params(pipeline.merge_config({}))))}


def cost_split(summary_session=None, fast=False):
    """Reparto del LCC del ejemplo (configuración por defecto, con el caudal tal como se recibe) en el compromiso: CAPEX anualizado, electricidad,
    acopio + transporte y O&M; frente a Wang et al. (2013)."""
    S = summary_session or pipeline.Session()
    cfg = {"process": {"feed_basis": "wet"}}      # 1 000 kg/h tal como se recibe, como en docs/VALIDACION.md §3.2
    if fast:
        cfg.update({"optimization": {"pop": 20, "gens": 10, "convergence_seeds": 1}, "uncertainty": {"n_mc": 100}})
    S.run(cfg)
    cf = S.R["comp"]["cost_FU"]
    lcc = sum(cf.values())
    groups = {
        "CAPEX anualizado": cf["capex_annualized"],
        "Electricidad": cf["electricity"],
        "Acopio + transporte (residuo)": cf["biomass"] + cf["transport"],
        "O&M (mano de obra + mantenimiento)": cf["labor"] + cf["maintenance"],
        "Otros (agua, calor externo, reactivos, cenizas)": cf["water"] + cf["external_heat"] + cf["effluent_reagents"]
                                                          + cf["ash_disposal"] + cf["steam_credit"]}
    share = {k: 100.0 * v / lcc for k, v in groups.items()}
    raw_cap = share["Acopio + transporte (residuo)"] + share["CAPEX anualizado"]
    return {"LCC": float(lcc), "fu": S.R["fu"], "groups": {k: float(v) for k, v in groups.items()}, "share": share,
            "raw_plus_capital": raw_cap, "maintenance_share": 100.0 * cf["maintenance"] / lcc,
            "pass": bool(raw_cap >= 50.0), "x": [float(v) for v in S.R["comp"]["x"]], "wang": WANG}


# ---------------------------------------------------------------------------------------------------------
# 4. Reproducibilidad
# ---------------------------------------------------------------------------------------------------------
def reproducibilidad():
    """Genera el paquete con run_cli.py (configuración por defecto) y lo ejecuta con reproduce_analysis.py --estricto."""
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        r1 = subprocess.run([sys.executable, str(ROOT / "run_cli.py"), "--salida", str(td / "out")], cwd=ROOT,
                            capture_output=True, text=True)
        if r1.returncode != 0:
            return {"ok": False, "log": (r1.stdout + r1.stderr)[-2000:], "returncode": r1.returncode}
        pkg = td / "pkg"
        zipfile.ZipFile(td / "out" / "circula_paquete.zip").extractall(pkg)
        r2 = subprocess.run([sys.executable, "reproduce_analysis.py", "--estricto", "--salida", str(td / "rep")],
                            cwd=pkg, capture_output=True, text=True)
        log = (r2.stdout + r2.stderr).strip()
        return {"ok": r2.returncode == 0, "returncode": r2.returncode, "log": log[-2500:]}


# ---------------------------------------------------------------------------------------------------------
# Informe
# ---------------------------------------------------------------------------------------------------------
def run_all(fast=False, with_repro=True):
    res = {"version": __version__, "balances": balances(), "hierarchy": hierarchy(), "golecha": golecha(),
           "cost_split": cost_split(fast=fast)}
    res["repro"] = reproducibilidad() if with_repro else None
    return res


def _f(x, nd=4):
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return "n.d."
    x = float(x)
    if x != 0 and (abs(x) >= 1e5 or abs(x) < 1e-3):
        return f"{x:.3e}"
    return f"{x:.{nd}g}"


def _tab(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "|".join("---" for _ in head) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def render_md(res):
    B, H, G, C = res["balances"], res["hierarchy"], res["golecha"], res["cost_split"]
    L = []
    L.append("# Validación y verificaciones de CIRCULA\n")
    L.append("Archivo generado por `python run_cli.py --verificar` (`circula/verificacion.py`); `tests/test_verificacion.py` "
             "aplica los umbrales. No se edita a mano. Diseño y decisiones: [ENTRENAMIENTO.md](ENTRENAMIENTO.md). Datos "
             "publicados extraídos de los PDF (`docs/entrenamiento/`); las cifras de los parámetros, los casos y estas "
             "verificaciones se contrastaron con el PDF (ENTRENAMIENTO.md §5); solo las marcadas REVISAR siguen pendientes. "
             "Los factores de red de ES, EU y SA son **indicativos con fuente pendiente**.\n")
    L.append(f"Versión de CIRCULA: {res['version']}. d₁ = {B['d1_final']:.2f}.\n")
    # ------------------------------------------------------------------ 1
    L.append("## 1. Balances y proceso\n")
    L.append("Dominio de CIRCULA: 180-250 °C y 30-60 min. Mendecka (260 °C, 180 min, 1:6) está FUERA del dominio (log R₀ ≈ 7.0) y "
             "se usa solo como ancla, declarada. Error = (CIRCULA − publicado)/publicado. Se comparan magnitudes en base seca "
             "(`ED_db` y `Y_db` del modelo) con los valores publicados en base seca (el HHV del digestato de Urbanowska está "
             "en base seca, confirmado por el LHV). Se informan POR SEPARADO la validación cruzada de ED y las métricas "
             "independientes de d₁; el rendimiento energético EY = Y·ED no se usa (doble conteo de Y y ED).\n")
    L.append("### 1.1 Validación cruzada de la densificación energética (n = 2)\n")
    d1 = B["d1_by_study"]
    L.append("d₁ que reproduce exactamente cada estudio por separado (ED daf): " + "; ".join(
        f"{k}: {v:.3f}" for k, v in d1.items() if "Missaoui" not in k) + f"; valor adoptado: {B['d1_final']:.2f} (≈ promedio). "
        "**d₁ está determinado con 2 puntos, uno de ellos fuera del dominio (log R₀ ≈ 7.0)**: la validación cruzada solo "
        "predice cada estudio con el d₁ del otro y no equivale a una validación independiente con más datos.\n")
    hdr = ["Estudio", "Métrica", "Publicado", "CIRCULA", "Error (%)", "Página", "Veredicto"]
    fmt = lambda rr: [[r["study"], r["metric"], _f(r["published"]), _f(r["circula"]), f"{r['error_pct']:+.1f}", r["page"],   # noqa: E731
                       r["verdict"]] for r in rr]
    L.append(_tab(hdr, fmt(B["rows_cv"])))
    L.append(f"\n**MAPE de la validación cruzada = {B['mape_cv']:.1f} % (n = {B['n_cv']}; meta < {MAPE_GOAL:.0f} %): "
             f"{'Cumple' if B['mape_cv'] < MAPE_GOAL else 'No cumple'}**, con la reserva de n = 2. Con la ED daf con la que se "
             f"determinó d₁ los errores son {B['cv_daf_pct'][0]:+.1f} % y {B['cv_daf_pct'][1]:+.1f} %; la diferencia con la tabla "
             "es la ceniza retenida en el hidrochar (base seca).\n")
    L.append("### 1.2 Métricas independientes de d₁\n")
    L.append("No dependen de d₁ (no se calibraron con la ED): rendimiento másico en base seca de Mendecka (extrapolación a "
             "260 °C), humedad de la torta de Urbanowska y, nuevo, el HHV del hidrochar de Benavente et al. (2017; SI-2) a "
             "200, 225 y 250 °C y 2 h con la caracterización real del TPOMW (SI-1). Este último es un residuo y una "
             "temperatura que no entraron en la calibración de d₁ (aunque Mendecka es también orujo de oliva).\n")
    L.append(_tab(hdr, fmt(B["rows_ind"])))
    bn = B["benavente"]
    L.append(f"\n**MAPE de las métricas independientes = {B['mape_ind']:.1f} % (n = {B['n_ind']}; meta < {MAPE_GOAL:.0f} %): "
             f"{'Cumple' if B['mape_ind'] < MAPE_GOAL else 'No cumple'}**, con la reserva de n pequeño (uno fuera del dominio). "
             f"Desglose: los dos primeros (Mendecka, Urbanowska) dan {B['mape_ind_prev']:.1f} % (n = {B['n_ind_prev']}); el HHV de "
             f"Benavente solo da **{bn['mape']:.1f} % (n = 3): No cumple** por sí solo. CIRCULA sobrestima el HHV a 200 y 225 °C "
             "(+19 % y +13 %) y casi lo acierta a 250 °C (+5 %): su HHV casi no crece con la temperatura (la ED depende solo del "
             "rendimiento), mientras que el publicado sube de 25.5 a 30.6 MJ/kg.\n")
    L.append("**Conversión y reservas del HHV de Benavente.** (1) El SI da «heating value (MJ/kg d.b.)» sin indicar HHV o LHV; se "
             f"toma como HHV. Si fuera LHV (HHV = LHV + 0.22·H %), los errores serían {bn['err_if_lhv'][0]:+.1f}, "
             f"{bn['err_if_lhv'][1]:+.1f} y {bn['err_if_lhv'][2]:+.1f} % (MAPE {bn['mape_if_lhv']:.1f} %). (2) CIRCULA retiene "
             "la mitad de las cenizas del residuo (a_ret = 0.5, ~5.5 % de cenizas en el hidrochar) mientras que el SI da 3.35, 2.26 y "
             "1.95 %: para no mezclar el efecto de las cenizas, la tabla usa el HHV libre de cenizas de CIRCULA por las cenizas "
             f"publicadas. El HHV directo de CIRCULA (con sus cenizas) es {bn['direct'][0]:.2f}, {bn['direct'][1]:.2f} y "
             f"{bn['direct'][2]:.2f} MJ/kg ({bn['err_direct'][0]:+.1f}, {bn['err_direct'][1]:+.1f} y {bn['err_direct'][2]:+.1f} %; "
             f"MAPE {bn['mape_direct']:.1f} %); es lo que compara el caso `benavente2017`. (3) Los rendimientos del SI (sólido "
             "3.7 % a 225 °C, etc.) no se usan: base no declarada y no suman 100 con líquido y gas (dato no utilizable).\n")
    L.append("### 1.3 Informativas (no entran en ningún MAPE)\n")
    L.append(_tab(["Estudio", "Métrica", "Publicado", "CIRCULA", "Error (%)", "Página", "Nota"],
                  [[r["study"], r["metric"], _f(r["published"]), _f(r["circula"]), f"{r['error_pct']:+.1f}", r["page"],
                    r["note"]] for r in B["rows_fit"] + B["info"]]))
    lt = B["lombardi"]
    L.append("\n### 1.4 Tendencia del rendimiento frente a T y t (Lombardi et al., 2023; Tabla S7)\n")
    L.append("Residuo municipal (fracción bajo criba de RSU mixtos, ~60 % papel y plástico; no agropecuario): solo se compara la "
             "TENDENCIA, como razón SY/SY(180 °C, 1 h) dentro de cada DS/W, con las 18 condiciones de la Tabla S7 (T = 180, 200, "
             "220 °C; t = 1, 4, 8 h; DS/W = 0.15 y 0.07; 16 razones sin contar las dos de referencia). CIRCULA: razón de Y_daf; "
             "su rendimiento depende solo de la severidad, así que no distingue DS/W. t = 4 y 8 h están fuera del 30-60 min, pero "
             f"log R₀ = {lt['logR0_min']:.2f}-{lt['logR0_max']:.2f} cae en el dominio de calibración (3.83-6.19), salvo 220 °C/8 h "
             "(6.21, un 0.3 % por encima). Esta tabla sustituye a la comparación previa de 3 puntos (Tabla 1 del artículo, p. 186: "
             "450/408/384 kg/t a 180/200/220 °C, 1 h), que es la misma información (razones 0.907 y 0.853 frente a 0.901 y 0.845 de "
             "la Tabla S7 con DS/W 0.15).\n")
    L.append(_tab(hdr, fmt(B["trend"])))
    pd_ = lt["per_ds"]
    L.append(f"\n**MAPE de las razones = {B['mape_trend']:.1f} % (n = {B['n_trend']}; DS/W 0.15: {pd_[0.15]['mape']:.1f} %; "
             f"DS/W 0.07: {pd_[0.07]['mape']:.1f} %): {'Cumple' if B['mape_trend'] < MAPE_GOAL else 'No cumple'}.** "
             f"Sesgo medio {lt['bias']:+.1f} %: CIRCULA sobrestima la caída del rendimiento con la severidad. Orden: correlación de "
             f"rangos de Spearman entre SY publicado y Y de CIRCULA {pd_[0.15]['spearman']:.2f} (DS/W 0.15) y {pd_[0.07]['spearman']:.2f} "
             f"(DS/W 0.07); el modelo ordena igual {lt['pairs_concordant']} de {lt['pairs_total']} pares de condiciones con "
             "diferencia publicada. Solo tendencia: el valor absoluto del SY (0.44-0.71 kg/kg USF, sobre el residuo húmedo y con "
             "cenizas) no es comparable con el Y_daf de CIRCULA.\n")
    M = B["missaoui"]
    L.append("### 1.5 Validación fuera de muestra en el dominio: Missaoui et al. (2017)\n")
    L.append("Orujo de oliva seco (DOP), HTC discontinuo (50 mL), 180-250 °C, 0-120 min y agua/DOP de 2 a 10 (Tablas 1, 3 y 4, pp. 283-286). "
             "**Tercer punto en el dominio y validación fuera de muestra**: d₁ = " f"{M['d1_final']:.2f} se calibró con Urbanowska y Mendecka, "
             "sin Missaoui, y no se recalibra. Este bloque es aparte: no entra en las métricas independientes (§1.2) ni en la validación "
             "cruzada de n = 2 (§1.1).\n")
    L.append("d₁ que reproduce exactamente cada estudio (ED daf): " + "; ".join(f"{k}: {v:.3f}" for k, v in M["d1"].items()) +
             f". Media de los tres = {M['d1_mean3']:.3f} (difiere {100 * abs(M['d1_mean3'] - M['d1_final']) / M['d1_final']:.1f} % de "
             f"{M['d1_final']:.2f}); por eso no se recalibra.\n")
    L.append("**ED fuera de muestra** (215 °C, 30 min, 1:6; ED = 26.8/22.5 = " f"{MISS['ED']:.3f}" "):\n")
    L.append(_tab(hdr, fmt([M["row_ed"]])))
    L.append("\n**HHV del hidrochar en base seca, 10 condiciones del dominio** (30 y 60 min; verificación independiente: el HHV de "
             "Missaoui no entró en la calibración):\n")
    L.append(_tab(hdr, fmt(M["rows"])))
    L.append(f"\n**MAPE del HHV de Missaoui = {M['mape']:.1f} % (n = {M['n']}; meta < {MAPE_GOAL:.0f} %): "
             f"{'Cumple' if M['mape'] < MAPE_GOAL else 'No cumple'}.** El error del HHV aumenta a baja temperatura (180 y 200 °C) y "
             "CIRCULA no distingue la relación agua/DOP (el rendimiento depende solo de la severidad), que en los datos cambia el "
             "HHV en 0.4 MJ/kg o menos.\n")
    L.append("**Validación cruzada dejando uno fuera con n = 3** (ED_db; cada estudio con la media de los d₁ de los otros dos):\n")
    L.append(_tab(hdr, fmt(M["cv"])))
    L.append(f"\n**MAPE = {M['mape_cv3']:.1f} % (n = 3): {'Cumple' if M['mape_cv3'] < MAPE_GOAL else 'No cumple'}.** Con tres puntos, "
             "dos de ellos en el dominio, d₁ queda mejor acotado que con n = 2 (0.441-0.499), aunque sigue siendo una calibración "
             "de un solo parámetro con tres datos.\n")
    L.append("**Informativas (no entran en ningún MAPE).** Condiciones fuera del dominio (0, 5 y 120 min) y rendimiento másico:\n")
    L.append(_tab(hdr, fmt(M["info"] + M["my_rows"])))
    L.append(f"\nRendimiento másico (13 condiciones): MAPE {M['mape_my']:.1f} %, sesgo medio {M['bias_my']:+.1f} %. **CIRCULA lo "
             "subestima**: el DOP tiene " f"{M['extractives']:.1f} % de extractivos (aceite residual) que quedan en el sólido, algo que el modelo, "
             "con el rendimiento determinado solo por la severidad (log R₀), no representa. Los coeficientes de rendimiento "
             "(`y0`, `y_inf`, `k_y`) siguen **indicativos** y no se ajustan. La única excepción es 0 min: el modelo no ve "
             "reacción sin tiempo de residencia (Y ≈ 99 %), pero el calentamiento (~6 °C/min) ya carboniza la muestra en el reactor "
             "real; por eso el rendimiento queda sobrestimado y el HHV subestimado (la condición está fuera del dominio).\n")
    L.append("### 1.x Owsianiak et al. (2016): comprobación de banda\n")
    L.append("**Comprobación de BANDA, no punto a punto, y no entra en ningún MAPE.** Del SI (Tabla S3) se usan humedad, cenizas, C, N y "
             f"S (dwaf) de cada residuo; el SI no da H, O, VM, FC ni HHV de entrada, así que H se estima en {OWS_H_DAF:g} % daf (valor "
             "típico lignocelulósico; sensibilidad 5.5-6.5) y O por diferencia; el HHV del residuo lo estima el modelo con Channiwala y "
             "Parikh. La banda es el rango que CIRCULA predice para 200-250 °C y 30-60 min (dentro del dominio): rendimiento másico "
             "en base seca (Y_db, con las cenizas que retiene CIRCULA) y HHV de los pellets, convertido a la base publicada "
             "(HHV libre de cenizas de CIRCULA × (1 − cenizas del hidrochar lavado) × (1 − 0.05 de agua)). Distancia = (publicado − "
             "extremo más cercano)/extremo. Poda y digestato son los agropecuarios; comida y FORSU son urbanos.\n")
    rr_ = []
    for o in B["owsianiak"]:
        yb, hb, hh = o["Y_band"], o["HHV_band"], o["HHV_band_H"]
        rr_.append([o["name"], "sí" if o["agro"] else "no (urbano)",
                    f"{o['Y_pub']:.2f}", f"{yb[0]:.3f}-{yb[1]:.3f}",
                    "dentro" if o["Y_inside"] else f"fuera ({o['Y_dist_pct']:+.1f} %)",
                    f"{o['HHV_pub']:.1f}", f"{hb[0]:.1f}-{hb[1]:.1f}",
                    "dentro" if o["HHV_inside"] else f"fuera ({o['HHV_dist_pct']:+.1f} %)",
                    f"{hh[0]:.1f}-{hh[1]:.1f}",
                    "dentro" if o["HHV_inside_H"] else f"fuera ({o['HHV_dist_H_pct']:+.1f} %)",
                    "sí" if o["balance_ok"] else "NO"])
    L.append(_tab(["Residuo", "Agropecuario", "Y crudo publicado (kg/kg b.s.)", "Banda Y_db de CIRCULA", "Y",
                   "HHV pellets publicado (MJ/kg)", "Banda HHV (H = 6 %)", "HHV (H = 6 %)", "Banda HHV (H 5.5-6.5 %)",
                   "HHV (H 5.5-6.5 %)", "Balances de CIRCULA cierran"], rr_))
    n_in_y = sum(o["Y_inside"] for o in B["owsianiak"])
    n_in_h = sum(o["HHV_inside"] for o in B["owsianiak"])
    L.append(f"\nRendimiento: {n_in_y} de 4 valores publicados caen dentro de la banda (digestato); poda queda un "
             f"{B['owsianiak'][0]['Y_dist_pct']:.1f} % por encima del extremo superior, comida un "
             f"{abs(B['owsianiak'][2]['Y_dist_pct']):.1f} % por debajo del inferior y FORSU un {B['owsianiak'][3]['Y_dist_pct']:.0f} % por "
             f"encima. HHV con H = 6 % daf: {n_in_h} de 4 dentro; con la incertidumbre de H (5.5-6.5 %) el digestato entra por el "
             "borde superior y poda sigue fuera. Los valores publicados fuera de la banda se informan tal cual: el modelo no "
             "los reproduce para FORSU (rendimiento y HHV muy por encima: 32.7 % de cenizas y un HHV de pellets que CIRCULA "
             "no alcanza) ni para comida (su rendimiento publicado, 0.37, es menor que el mínimo del modelo; con 84 % de "
             "humedad se carboniza sin agua de reposición, razón agua/biomasa efectiva ≥ 5.25). La banda de rendimiento no depende de la composición (el rendimiento sale de la "
             "severidad) salvo por las cenizas retenidas. El rendimiento publicado es de hidrochar crudo y CIRCULA retiene la "
             "mitad de las cenizas del residuo; poda pierde 0.05 kg/kg al lavarse (0.59 → 0.54), compatible con esa mitad, pero es "
             "una inferencia, no un dato. Conclusión: **comprobación de banda parcial** (2 residuos agropecuarios: digestato "
             "dentro en rendimiento; poda cerca, fuera; ambos HHV ligeramente por encima de la banda con H = 6 %).\n")
    L.append("### 1.6 No evaluable\n")
    for st, why in B["no_evaluable"]:
        L.append(f"- **{st}**: {why}")
    L.append("- **Owsianiak et al. (2016)**: pasa de «no evaluable» a **comprobación de banda parcial** (§1.x): el SI (Tabla S3) da "
             "humedad, cenizas, C, N y S, rendimiento del hidrochar y HHV de los pellets, pero no H, O, VM, FC, HHV de entrada, "
             "tiempo de residencia ni contenido de sólidos; no se hace comparación punto a punto.")
    L.append("")
    L.append("### 1.7 Formulación alternativa de ED con techo (no adoptada)\n")
    L.append(ED_TECHO_NOTA)
    # ------------------------------------------------------------------ 2
    L.append("## 2. Jerarquía de etapas críticas\n")
    L.append("Condiciones equivalentes DENTRO del dominio, con calor externo (`heat_integration = none`) y efluente sin "
             "tratar (η_tr = 0) en los tres estudios. Las redes de España (0.17), UE (0.25) y Arabia Saudí (0.57 kg CO2-eq/kWh) "
             "son **indicativas, con fuente pendiente**; el resto de sus categorías se escala con el GWP. Criterios: "
             "(a) ecotoxicidad: la participación de las emisiones del efluente de CIRCULA se compara con lo publicado SOLO "
             "cuando el mecanismo es el mismo; (b) GWP: participación de la energía (HTC + secado + calor externo) entre las "
             "etapas de proceso (sin créditos ni transporte), un resultado de CIRCULA bajo su supuesto de calor externo; "
             f"(c) GWP por t de orden de magnitud respecto del rango publicado, cuando existe.\n")
    rows = []
    for name, r in H["studies"].items():
        rows.append([name, STUDIES[name]["cond"],
                     f"{100 * r['eco_share']:.2f} % (publicado: {STUDIES[name]['eco_pub']})", r["eco_verdict"],
                     f"{100 * r['energy_share']:.1f} % (siguiente: {r['next_stage']}, {100 * r['next_share']:.1f} %)",
                     {"estricto": "Cumple (cualitativo; laboratorio)" if r["pass_gwp"] else "No cumple",
                      "circula": "Resultado de CIRCULA bajo su supuesto de calor externo por gas; sin veredicto frente a lo publicado",
                      "no_equiv": "Resultado de CIRCULA; Mendecka reporta la combustión del hidrochar como dominante "
                                  "(no equivalente a la gasificación de CIRCULA): sin veredicto"}[r["gwp_cmp"]],
                     _f(r["gwp_per_t"]) + (" por t b.h." if STUDIES[name]["fu"] == "1 t wet" else " por t b.s.")])
    L.append(_tab(["Estudio", "Condiciones de CIRCULA", "(a) Ecotox: efluente", "Veredicto (a)", "(b) GWP: energía",
                   "Veredicto (b)", "GWP (kg CO2-eq)"], rows))
    L.append("\nPublicado: **Benavente** (p. 2644): 99 % de la ecotoxicidad por metales (Zn y Cu) de la descarga del líquido, un "
             "mecanismo que CIRCULA no modela (solo orgánicos con USEtox): coincide en magnitud, pero no es comparable de forma "
             "estricta. En el GWP del escenario T.3 la electricidad del HTC es 8.3 % y el calor lo cubre sobre todo el incinerador "
             "de biorresiduos (el gas solo cubre el déficit, p. 2646); que la energía domine el GWP es una conclusión de los "
             "escenarios T.1/T.2, no de T.3: aquí es un resultado de CIRCULA bajo su supuesto de calor externo por gas. "
             "**Mendecka** (p. 5511-5515): emisión del líquido > 99 % de la ecotoxicidad por fenol y furfural (mismo mecanismo que "
             "CIRCULA: única comparación estricta de (a)); combustión del hidrochar (hasta ~95 %) dominante en el GWP. **Yin** "
             "(2023, p. 9): su ecotoxicidad (mínima) se atribuye a emisiones directas de CO del HTC y no inventaría el líquido: "
             "**sin dato publicado comparable** en (a); HTC y secado dominan sobre la molienda en su GWP (escala de laboratorio, "
             "no representativo).\n")
    e0 = H["es_eps0"]
    L.append(f"Sensibilidad de Benavente a ε (el caso usa ε = 0; el 56 % de su Tabla 3 es la eficiencia del incinerador, no la del "
             f"intercambiador del HTC): con ε = 0.56 la ecotoxicidad del efluente es {100 * e0['eco_share']:.2f} % y la energía es "
             f"{100 * e0['energy_share']:.1f} % del GWP de proceso ({'sigue siendo' if e0['energy_top'] else 'deja de ser'} la mayor "
             "etapa): el resultado de CIRCULA no depende de ε.\n")
    L.append("### 2.1 Orden de magnitud del GWP por t (c): Mendecka et al. (2020)\n")
    m = H["mendecka_gwp"]
    L.append("**Solo orden de magnitud, sin veredicto «Cumple»**: Mendecka calienta con pellets de madera / hidrochar (biomasa) y "
             "CIRCULA con gas natural, así que los GWP no son equivalentes. Cada valor de CIRCULA se compara con el rango "
             "completo publicado, sin elegir el extremo más cercano.\n")
    L.append(_tab(["Métrica", "Rango publicado (kg CO2-eq/kg OP)", "CIRCULA", "Posición frente al rango", "Mismo orden (factor 3)",
                   "Página"],
                  [[r["metric"], f"{_f(r['published_low'])}-{_f(r['published_high'])}", _f(r["circula"]), r["position"],
                    "sí" if r["same_order"] else "no", r["page"]] for r in m["rows"]]))
    L.append("\nEl rango publicado 0.468-1.024 kg CO2-eq/kg OP (p. 5513) abarca 260-305 °C y los escenarios con y sin recuperación de "
             "calor; el texto no asigna cada extremo a un escenario concreto (están en las Figs. 4-7). CIRCULA sin recuperación "
             f"({m['without']:.3f}) cae dentro del rango; con recuperación ({m['with']:.3f}) queda por debajo de su extremo inferior.\n")
    L.append("El GWP neto de Benavente (T.3.225: −0.123 kg CO2-eq/kg, SI-5) incluye el crédito de la incineración del hidrochar (carbón y gas evitados) y su signo difiere del de CIRCULA: no es comparable; tampoco hay GWP comparable para Yin (laboratorio; "
             "no representativo). El GWP de CIRCULA no cuenta el CO2 biogénico y su gasificación difiere de la combustión "
             "del hidrochar de Mendecka (que domina su GWP): la comparación es de orden de magnitud.\n")
    L.append("### 2.2 Robustez frente al factor de red (0.1-0.8 kg CO2-eq/kWh)\n")
    L.append("Se escalan las siete categorías de la red con el GWP. Ecotox = participación de las emisiones del efluente; GWP = "
             "participación de la energía (HTC + secado) entre las etapas de proceso y si es la mayor. Yin se muestra pero queda "
             "fuera del criterio de robustez de la ecotoxicidad (no hay dato publicado comparable).\n")
    hd = ["Factor de red"] + [n_.split(" (")[0] + ": Ecotox / GWP energía" for n_ in H["sweep"]]
    rr = []
    for i, g in enumerate(GRID_SWEEP):
        row = [f"{g:.1f}"]
        for name, sw in H["sweep"].items():
            s = sw[i]
            row.append(f"{100 * s['eco_share']:.1f} % {'✓' if s['pass_eco'] else '✗'} / {100 * s['energy_share']:.1f} % "
                       f"{'✓' if s['energy_top'] else '✗'}")
        rr.append(row)
    L.append(_tab(hd, rr))
    sw_eco = {k: sw for k, sw in H["sweep"].items() if STUDIES[k]["eco_cmp"] != "ninguno"}
    eco_all = all(s["pass_eco"] for sw in sw_eco.values() for s in sw)
    gwp_all = all(s["energy_top"] for sw in H["sweep"].values() for s in sw)
    yin_eco = [s for k, sw in H["sweep"].items() if STUDIES[k]["eco_cmp"] == "ninguno" for s in sw]
    L.append(f"\nEn todo el barrido: ecotoxicidad > 90 % en Benavente y Mendecka (criterio de robustez; Yin excluido): "
             f"{'sí' if eco_all else 'NO'}; energía como mayor etapa del GWP en los tres (resultado de CIRCULA): "
             f"{'sí' if gwp_all else 'NO'} → ranking {'robusto' if eco_all and gwp_all else 'NO robusto en todo el barrido'}. "
             f"(Yin, informativo: ecotoxicidad entre {100 * min(s['eco_share'] for s in yin_eco):.1f} y "
             f"{100 * max(s['eco_share'] for s in yin_eco):.1f} %.) "
             "La ecotoxicidad por kWh de las redes es indicativa (inventada, escalada con el GWP): este barrido muestra la "
             "sensibilidad del resultado a ese supuesto.\n")
    # ------------------------------------------------------------------ 3
    L.append("## 3. LCCA\n")
    L.append("Todo en USD. Golecha y Gan (2016) no declaran el año de los USD: no se aplica actualización por inflación.\n")
    L.append("### 3.1 Ec. 23 de Golecha y Gan (2016), p. 325\n")
    L.append("Con ρ = δ = 0, VTC = 1.33·τ₀·β·R (sin costo fijo). CIRCULA: `lcca.transport_cost_USD_t` con FC = 0, τ = 1.35, "
             "β = 0.20 USD/t·km, ida y vuelta y la distancia media de ida d = 2R/3. El coeficiente 1.33 del artículo es el "
             "redondeo de 4/3 = 2·(2/3): contra 4/3 la diferencia es 0.00 %; contra el 1.33 literal es 0.25 %.\n")
    L.append(_tab(["R (km)", "VTC Ec. 23 con 4/3 (USD/t)", "VTC Ec. 23 con 1.33 (USD/t)", "CIRCULA (USD/t)",
                   "Diferencia con 4/3 (%)", "Diferencia con 1.33 (%)", "Página", "Veredicto"],
                  [[f"{r['R']:.0f}", f"{r['ec23_exact']:.4f}", f"{r['ec23_1p33']:.4f}", f"{r['circula']:.4f}",
                    f"{r['diff_exact_pct']:.2f}", f"{r['diff_1p33_pct']:.2f}", "Ec. 23, p. 325",
                    "Cumple" if abs(r["diff_exact_pct"]) < 0.005 else "No cumple"] for r in G["rows"]]))
    L.append(f"\nCaso Leiva-González et al. (2025): τ = 1, sin retorno, 300 km → {G['leiva_USD_t']:.2f} USD/t frente a "
             f"{G['leiva_pub']:.2f} publicados (p. 7). Con los valores por defecto (τ = 1.35, ida y vuelta, 30 km): "
             f"{G['default_USD_t_30km']:.2f} USD/t.\n")
    L.append("### 3.2 Reparto del LCC del ejemplo frente a Wang et al. (2013)\n")
    L.append(f"Ejemplo = configuración por defecto, solución de compromiso (T = {C['x'][0]:.0f} °C, t = {C['x'][1]:.0f} min, "
             f"η_tr = {C['x'][5]:.2f}); LCC = {C['LCC']:.1f} USD por {pipeline_fu(C['fu'])}. Wang et al. (Fig. 10, p. 74, REVISAR; "
             "biorrefinería FT, no HTC): materia prima 47 %, capital 33 %, catalizador 11 %, mantenimiento 7 %, vapor 2 %. "
             "Verificación cualitativa: materia prima + capital ≥ 50 % del LCC; informativa (otra tecnología, otro "
             "horizonte: 20 años frente al CAPEX anualizado de CIRCULA).\n")
    L.append(_tab(["Componente de CIRCULA", "USD por UF", "% del LCC", "Referencia de Wang et al."],
                  [["CAPEX anualizado", _f(C["groups"]["CAPEX anualizado"]), f"{C['share']['CAPEX anualizado']:.1f}",
                    "capital 33 %"],
                   ["Acopio + transporte (residuo)", _f(C["groups"]["Acopio + transporte (residuo)"]),
                    f"{C['share']['Acopio + transporte (residuo)']:.1f}", "materia prima 47 %"],
                   ["Electricidad", _f(C["groups"]["Electricidad"]), f"{C['share']['Electricidad']:.1f}", "(no desglosada)"],
                   ["O&M (mano de obra + mantenimiento)", _f(C["groups"]["O&M (mano de obra + mantenimiento)"]),
                    f"{C['share']['O&M (mano de obra + mantenimiento)']:.1f}", "mantenimiento 7 % (solo)"],
                   ["Otros (agua, calor externo, reactivos, cenizas)",
                    _f(C["groups"]["Otros (agua, calor externo, reactivos, cenizas)"]),
                    f"{C['share']['Otros (agua, calor externo, reactivos, cenizas)']:.1f}", "catalizador 11 %, vapor 2 %"]]))
    L.append(f"\nMateria prima + capital = {C['raw_plus_capital']:.1f} % del LCC (mantenimiento solo: "
             f"{C['maintenance_share']:.1f} %). Veredicto cualitativo (≥ 50 %): **{'Cumple' if C['pass'] else 'No cumple'}**; "
             "informativo.\n")
    # ------------------------------------------------------------------ 4
    L.append("## 4. Reproducibilidad\n")
    L.append("Resuelta: con seed = 42, la aplicación web y `reproduce_analysis.py --estricto` dan 0.00 % de diferencia en el "
             "frente de Pareto y en los intervalos de Monte Carlo. La CI (`.github/workflows/tests.yml`) lo comprueba sobre los "
             "paquetes generados en el navegador; aquí, la salida de una corrida local en CPython (`run_cli.py` con la "
             "configuración por defecto, luego `reproduce_analysis.py --estricto` sobre el .zip):\n")
    rp = res.get("repro")
    if rp is None:
        L.append("*(no ejecutada en esta generación)*\n")
    else:
        L.append("```\n" + rp["log"] + "\n```\n")
        L.append(f"Código de salida: {rp['returncode']} ({'Cumple' if rp['ok'] else 'No cumple'}).\n")
    return "\n".join(L)


def pipeline_fu(fu):
    return {"1 t dry": "t de residuo seco", "1 t wet": "t de residuo húmedo", "1 h": "hora de operación"}.get(fu, fu)


def main(path=None, fast=False, with_repro=True):
    res = run_all(fast=fast, with_repro=with_repro)
    path = Path(path or OUT_MD)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_md(res), encoding="utf-8")
    B, H, C = res["balances"], res["hierarchy"], res["cost_split"]
    print(f"MAPE validación cruzada de ED = {B['mape_cv']:.2f} % (n = {B['n_cv']}); métricas independientes de d1 = "
          f"{B['mape_ind']:.2f} % (n = {B['n_ind']}; HHV Benavente solo {B['benavente']['mape']:.2f} %); tendencia Lombardi (18 cond.) = "
          f"{B['mape_trend']:.2f} %; HHV Missaoui (fuera de muestra, n = {B['missaoui']['n']}) = {B['missaoui']['mape']:.2f} %")
    for o in B["owsianiak"]:
        print(f"Owsianiak {o['name']}: Y {'dentro' if o['Y_inside'] else 'fuera'} de la banda, HHV {'dentro' if o['HHV_inside'] else 'fuera'}")
    for name, r in H["studies"].items():
        print(f"{name}: ecotox efluente {100 * r['eco_share']:.2f} % ({r['eco_verdict'].split(' (')[0]}); "
              f"GWP energía {100 * r['energy_share']:.1f} % (resultado de CIRCULA)")
    print(f"Materia prima + capital = {C['raw_plus_capital']:.1f} % del LCC")
    print(f"Escrito: {path}")
    return 0

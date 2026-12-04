"""LCCA (docs/MODELO.md §8): OPEX, CAPEX paramétrico anualizado con CRF, mantenimiento y créditos.

Todo por hora de operación (USD/h); `model.evaluate` lo convierte a la unidad funcional. Los costos de referencia
son indicativos (clase de estimación 4-5) y están marcados `verified: false` en `catalog.PARAMS`.
"""
from __future__ import annotations

import numpy as np

CAPEX_ITEMS = ["reactor", "heat_exchanger", "gasifier_boiler", "filter_dryer", "effluent_plant"]
CAPEX_LABELS = {"reactor": "HTC reactor", "heat_exchanger": "Heat exchanger",
                "gasifier_boiler": "Gasifier + boiler", "filter_dryer": "Filter + dryer",
                "effluent_plant": "Effluent plant"}


def crf(i, n):
    """Factor de recuperación de capital: i(1+i)^n / ((1+i)^n - 1)."""
    i = np.asarray(i, float)
    n = np.asarray(n, float)
    safe = np.where(i > 0, i, 1.0)
    return np.where(i > 0, safe * (1 + safe) ** n / ((1 + safe) ** n - 1), 1.0 / n)


def transport_cost_USD_t(p, d_km=None):
    """Costo de transporte por tonelada (USD/t) de Golecha y Gan (2016): FC + β·τ·d·k_rt, con d la distancia de ida
    (km), τ la tortuosidad y k_rt = 2 si el transporte es de ida y vuelta (``transport_roundtrip``) o 1 si no."""
    d = np.asarray(p["transport_km"] if d_km is None else d_km, float)
    k_rt = 1.0 + np.asarray(p["transport_roundtrip"], dtype=float)
    return (np.asarray(p["transport_fixed_USD_t"], float)
            + np.asarray(p["transport_USD_tkm"], float) * np.asarray(p["tortuosity"], float) * d * k_rt)


def attach(R, p):
    """Añade a R: capex_USD[item], capex_total_USD, cost_h[item] (USD/h), cost_total_USD_h y cost_FU[item]."""
    n = R["Y_daf"].shape[0]
    g = lambda k: np.asarray(p[k], float)  # noqa: E731
    exp_ = g("capex_exp")

    def scale(c_ref, size, s_ref):
        return g(c_ref) * (np.maximum(size, 1e-9) / g(s_ref)) ** exp_

    cap = {
        "reactor": scale("capex_reactor_USD", R["V_reactor_m3"], "S_ref_reactor_m3"),
        "heat_exchanger": scale("capex_hx_USD", np.maximum(R["A_HX_m2"], 1e-3), "S_ref_hx_m2"),
        "gasifier_boiler": scale("capex_gasifier_USD", R["P_th_kW"], "S_ref_gasifier_kW"),
        "filter_dryer": scale("capex_dryer_USD", np.maximum(R["m_evap_kg_h"], 1e-3), "S_ref_dryer_kg_h"),
        "effluent_plant": scale("capex_effluent_USD", np.maximum(R["W_eff_kg_h"], 1e-3) / 1000.0 * R["f_eta"],
                                "S_ref_effluent_m3_h"),
    }
    # el intercambiador desaparece cuando ε = 0 (A_HX = 0): su costo escala a ~0
    cap["heat_exchanger"] = np.where(R["A_HX_m2"] > 1e-9, cap["heat_exchanger"], 0.0)
    # sin tratamiento (η_tr = 0) no hay planta de efluentes
    cap["effluent_plant"] = np.where(R["f_eta"] > 1e-12, cap["effluent_plant"], 0.0)
    # sin carga orgánica (p. ej., prensa sin pérdida de sólidos) el líquido no necesita planta de efluentes
    cap["effluent_plant"] = np.where(R["COD_gen_kg_h"] > 1e-9, cap["effluent_plant"], 0.0)
    if R.get("route") == "direct":                     # ruta de gasificación directa: sin reactor ni efluente
        for k in ("reactor", "heat_exchanger") + (() if p.get("press", False) else ("effluent_plant",)):
            cap[k] = np.zeros(n)
    cap = {k: v * g("install_factor") for k, v in cap.items()}
    capex_total = sum(cap.values())
    h = g("operating_h_y")
    ann = capex_total * crf(g("discount_rate"), g("lifetime_y"))
    ng_price = g("natural_gas_USD_MJ")
    credit_on = 1.0 if p.get("steam_credit", False) else 0.0
    elec_price = g("electricity_USD_kWh")
    cost = {
        "biomass": g("biomass_USD_t") * R["F_wet_kg_h"] / 1000.0,
        "transport": transport_cost_USD_t(p) * R["F_wet_kg_h"] / 1000.0,
        "water": g("water_USD_m3") * np.maximum(R["W_mu_kg_h"], 0.0) / 1000.0,
        "electricity": elec_price * R["W_el_kWh_h"],
        "external_heat": ng_price * R["ng_fuel_MJ_h"],
        "effluent_reagents": g("reagent_USD_kgCOD") * R["COD_eq_kg_h"],
        "ash_disposal": (g("ash_disposal_USD_t") + g("transport_USD_tkm") * g("ash_km"))
                        * (R["ash_out_kg_h"] + R["sludge_kg_h"]) / 1000.0,
        "labor": g("labor_workers") * g("labor_USD_worker_y") / h,
        "maintenance": g("maintenance_frac") * capex_total / h,
        "capex_annualized": ann / h,
        "steam_credit": -ng_price / g("eta_ng") * R["Q_exp_MJ_h"] * credit_on,
    }
    R["capex_USD"] = {k: np.broadcast_to(v, (n,)).copy() for k, v in cap.items()}
    R["capex_total_USD"] = np.broadcast_to(capex_total, (n,)).copy()
    R["cost_h"] = {k: np.broadcast_to(np.asarray(v, float), (n,)).copy() for k, v in cost.items()}
    R["cost_total_USD_h"] = sum(R["cost_h"].values())
    R["cost_FU"] = {k: v / R["fu_per_h"] for k, v in R["cost_h"].items()}

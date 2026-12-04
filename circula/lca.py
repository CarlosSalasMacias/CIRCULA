"""ACV con TRACI 2.1 (siete categorías) desglosado por etapa (docs/MODELO.md §7).

Primer plano: emisiones de combustión, del efluente y de cenizas, caracterizadas con `catalog.TRACI`.
Segundo plano: electricidad (`catalog.GRIDS`, vía `grid_<categoría>` en el diccionario de parámetros), camión,
gas natural y disposición de cenizas (`catalog.BACKGROUND`). El CO2 biogénico no se cuenta en el GWP (se informa
aparte como `CO2_bio_kg_h`). Los reactivos del tratamiento de efluentes solo tienen costo (sin inventario).
"""
from __future__ import annotations

import numpy as np

from . import catalog

CATS = catalog.CATEGORIES
STAGES = catalog.STAGES


def ecotox_cf_mix(p):
    """CF de la mezcla de orgánicos residuales (CTUe/kg); acepta fracciones escalares o arrays (Monte Carlo).
    El líquido de la prensa de tornillo (ruta directa con p["press"]) es jugo crudo, sin degradación hidrotermal: no
    lleva furanos; conserva la fracción de fenoles (la cáscara de cacao es rica en polifenoles) y el resto se
    caracteriza como ácidos orgánicos."""
    cf = catalog.TRACI["ECOTOX"]["cf"]
    if p.get("press", False) and p.get("route") == "direct":
        f_ph = np.asarray(p["f_phenolics"], float)
        return (1.0 - f_ph) * cf["acetic_acid"] + f_ph * cf["phenol"]
    return sum(np.asarray(p[f], float) * cf[s] for f, s in catalog.ECOTOX_SPECIES.items())


def _cf(cat, substance, p):
    """Factor de caracterización de primer plano. Para la ecotoxicidad de agua dulce, los orgánicos residuales se
    caracterizan con la mezcla CF_mix = Σ f·CF (ácido acético, furfural, fenol; especiación supuesta)."""
    if cat == "ECOTOX" and substance == "org_water":
        return ecotox_cf_mix(p)
    return catalog.TRACI[cat]["cf"].get(substance, 0.0)


def foreground_flows(R, p):
    """Emisiones de primer plano por hora (kg/h) por sustancia."""
    E_GJ = R["E_char_MJ_h"] / 1000.0                 # PM y CO: por energía del hidrochar alimentado
    E_TJ = R["E_syn_MJ_h"] / 1e6                       # CH4 y N2O: por energía del gas de síntesis quemado
    g = lambda k: np.asarray(p[k], float)  # noqa: E731
    return {
        "CO2_bio": R["CO2_bio_kg_h"],
        "CH4": g("ef_CH4_kg_TJ") * E_TJ, "N2O": g("ef_N2O_kg_TJ") * E_TJ,
        "SO2": R["flue_SO2_kg_h"], "NOx": R["flue_NO2_kg_h"],
        "PM2.5": g("ef_PM_kg_GJ") * E_GJ, "CO": g("ef_CO_kg_GJ") * E_GJ,
        "N_water": R["N_res_kg_h"], "COD_water": R["COD_res_kg_h"], "org_water": R["org_res_kg_h"],
    }


AIR_SUBSTANCES = ("CH4", "N2O", "SO2", "NOx", "PM2.5", "CO")   # el NH3 no se emite en el primer plano
WATER_SUBSTANCES = ("N_water", "COD_water", "org_water")


def attach(R, p):
    """Añade a R: impact_h[cat][etapa] (por hora), impact_total[cat] (por hora), impact_FU[cat][etapa]
    (por unidad funcional) y los flujos de primer plano."""
    n = R["Y_daf"].shape[0]
    g = lambda k: np.asarray(p[k], float)  # noqa: E731
    gm, bm = g("grid_mult"), g("background_mult")
    fl = foreground_flows(R, p)
    fl = {k: np.broadcast_to(np.asarray(v, float), (n,)).copy() for k, v in fl.items()}
    R["foreground_kg_h"] = fl
    # t·km/h (residuo): distancia recorrida de ida = tortuosidad × distancia (los factores por t·km de las bases de
    # datos ya incluyen el retorno vacío; docs/MODELO.md §7)
    tkm = R["F_wet_kg_h"] / 1000.0 * g("transport_km") * g("tortuosity")
    ash_t = (R["ash_out_kg_h"] + R["sludge_kg_h"]) / 1000.0              # t/h de cenizas y lodo
    ash_tkm = ash_t * g("ash_km")
    credit_on = 1.0 if p.get("steam_credit", False) else 0.0
    ng_credit_MJ = R["Q_exp_MJ_h"] / g("eta_ng") * credit_on            # combustible desplazado
    bg = catalog.BACKGROUND
    # ruta directa: la electricidad auxiliar (manejo, molienda, alimentación) se asigna al gasificador, no a un HTC
    aux_htc = np.zeros(n) if R.get("route") == "direct" else R["W_aux_kWh_h"]
    aux_gas = R["W_aux_kWh_h"] - aux_htc
    imp = {}
    for c in CATS:
        grid = g(f"grid_{c}") * gm
        truck = bg["truck"]["factors"][c] * bm
        ng = bg["natural_gas"]["factors"][c] * bm
        ash = bg["ash_disposal"]["factors"][c] * bm

        def fg(subs):
            return sum(fl[s] * _cf(c, s, p) for s in subs)

        st = {
            "transport": truck * tkm,
            "htc": grid * (R["W_pump_kWh_h"] + aux_htc + R["elec_heat_kWh_h"] * R["sh_htc"])
                   + ng * R["ng_fuel_MJ_h"] * R["sh_htc"],
            "drying": grid * R["elec_heat_kWh_h"] * R["sh_dry"] + ng * R["ng_fuel_MJ_h"] * R["sh_dry"],
            "gasification": grid * (R["W_blower_kWh_h"] + aux_gas) + fg(AIR_SUBSTANCES) + ash * ash_t + truck * ash_tkm,
            "effluent_treatment": grid * R["W_tr_kWh_h"],
            "effluent_emissions": fg(WATER_SUBSTANCES),
            "steam_credit": -ng * ng_credit_MJ,
        }
        imp[c] = {k: np.broadcast_to(np.asarray(v, float), (n,)).copy() for k, v in st.items()}
    R["impact_h"] = imp
    R["impact_total"] = {c: sum(imp[c].values()) for c in CATS}
    fu = R["fu_per_h"]
    R["impact_FU"] = {c: {s: imp[c][s] / fu for s in STAGES} for c in CATS}

"""Modelo físico de CIRCULA: HTC + gasificación (docs/MODELO.md), completamente vectorizado.

`evaluate(X, p)` recibe la matriz de decisión X (n, 6) = [T_htc_C, t_htc_min, water_ratio, heat_recovery,
water_recycle, eta_tr] y el diccionario plano de parámetros `p` (ver `build_params`). Cada parámetro puede ser un escalar
o un array de longitud n (Monte Carlo). Devuelve un dict de arrays de longitud n con los flujos (por hora), el
inventario, los impactos TRACI y los costos, ya convertidos a la unidad funcional.

Unidades: kg/h, MJ/h, kWh/h, USD/h dentro del modelo; los resultados finales (LCC, GWP, ...) están por unidad
funcional («1 t dry», «1 t wet» o «1 h»).
"""
from __future__ import annotations

import numpy as np

from . import catalog

DECISION_NAMES = ["T_htc_C", "t_htc_min", "water_ratio", "heat_recovery", "water_recycle", "eta_tr"]
DECISION_LABELS_EN = ["T (°C)", "t (min)", "Water ratio", "ε (heat rec.)", "r (recycle)", "η_tr"]

# --- constantes físicas (no editables) ---------------------------------------------------------------------
_O2_AIR = 0.2315          # fracción másica de O2 en el aire
_N2_AIR = 0.7685          # fracción másica de N2 (+Ar) en el aire
_MJ_PER_KWH = 3.6
_KW_PER_MJ_H = 1.0 / 3.6  # 1 MJ/h = 0.2778 kW

# Wagner y Pruss (2002), ecuación de presión de saturación del agua (IAPWS-95)
_TC, _PC_MPA = 647.096, 22.064
_WP = (-7.85951783, 1.84408259, -11.7866497, 22.6807411, -15.9618719, 1.80122502)


def p_sat(T_C):
    """Presión de saturación del agua (bar) a T en °C, según Wagner y Pruss (2002); válida de 0 a 374 °C."""
    T = np.asarray(T_C, dtype=float) + 273.15
    th = 1.0 - T / _TC
    a1, a2, a3, a4, a5, a6 = _WP
    ln_ratio = (_TC / T) * (a1 * th + a2 * th ** 1.5 + a3 * th ** 3 + a4 * th ** 3.5 + a5 * th ** 4
                            + a6 * th ** 7.5)
    return _PC_MPA * np.exp(ln_ratio) * 10.0  # MPa -> bar


def channiwala(C, H, S, O, N, A):
    """HHV (MJ/kg, base seca) de Channiwala y Parikh (2002); entradas en % base seca."""
    return 0.3491 * C + 1.1783 * H + 0.1005 * S - 0.1034 * O - 0.0151 * N - 0.0211 * A


def _get(p, k, default=None):
    v = p.get(k, default)
    return default if v is None else v


def characterize(p):
    """Caracterización del residuo: fracciones, O por diferencia y HHV (dict de escalares/arrays)."""
    A = np.asarray(p["ash_pct"], float)
    C, H, N, S = (np.asarray(p[k], float) for k in ("C_pct", "H_pct", "N_pct", "S_pct"))
    O_in = p.get("O_pct")
    O = np.asarray(100.0 - C - H - N - S - A if O_in is None else O_in, float)
    hhv_in = p.get("HHV_MJ_kg")
    hhv_est = channiwala(C, H, S, O, N, A)
    hhv_db = hhv_est if hhv_in is None else np.asarray(hhv_in, float)
    one_m_a = 1.0 - A / 100.0
    return {"C": C, "H": H, "N": N, "S": S, "O": O, "ash": A, "HHV_db": hhv_db, "HHV_est": hhv_est,
            "HHV_daf": hhv_db / one_m_a, "HHV_given": hhv_in is not None,
            "C_daf": C / 100.0 / one_m_a, "H_daf": H / 100.0 / one_m_a, "N_daf": N / 100.0 / one_m_a,
            "S_daf": S / 100.0 / one_m_a, "O_daf": O / 100.0 / one_m_a}


def validate_feedstock(props):
    """Validador del residuo (MODELO §2). Devuelve (errores, avisos) en español."""
    errs, warns = [], []
    need = ["moisture_pct", "VM_pct", "FC_pct", "ash_pct", "C_pct", "H_pct", "N_pct", "S_pct"]
    miss = [k for k in need if props.get(k) is None]
    if miss:
        return [f"Faltan propiedades del residuo: {', '.join(miss)}."], warns
    M, VM, FC, A = (float(props[k]) for k in ("moisture_pct", "VM_pct", "FC_pct", "ash_pct"))
    C, H, N, S = (float(props[k]) for k in ("C_pct", "H_pct", "N_pct", "S_pct"))
    yi = props.get("y_inf")
    if yi not in (None, "") and not 0.0 <= float(yi) < 1.0:
        errs.append(f"El rendimiento asintótico del residuo (y∞ = {yi}) debe estar entre 0 y 1 kg/kg daf.")
    O = props.get("O_pct")
    if not (0 <= M < 95):
        errs.append(f"La humedad ({M:g} %) debe estar entre 0 y 95 %. Revise la humedad del residuo.")
    if abs(VM + FC + A - 100) > 1:
        errs.append(f"VM + FC + cenizas = {VM + FC + A:.2f} % (debe ser 100 ± 1). Revise el análisis próximo.")
    if O is None:
        O = 100 - C - H - N - S - A
        warns.append(f"O no informado: se calculó por diferencia ({O:.2f} %).")
        if O < 0:
            errs.append("El oxígeno por diferencia es negativo; revise C, H, N, S y cenizas.")
    tot = C + H + float(O) + N + S + A
    if abs(tot - 100) > 2:
        errs.append(f"C + H + O + N + S + cenizas = {tot:.2f} % (debe ser 100 ± 2). Revise el análisis elemental.")
    if min(C, H, N, S, A, VM, FC) < 0:
        errs.append("Las composiciones no pueden ser negativas.")
    hhv = props.get("HHV_MJ_kg")
    est = channiwala(C, H, S, float(O), N, A)
    if hhv is not None and not (5 <= float(hhv) <= 35):
        errs.append(f"HHV = {float(hhv):g} MJ/kg fuera del rango plausible (5-35 MJ/kg).")
    elif hhv is not None and abs(float(hhv) - est) / est > 0.15:
        warns.append(f"El HHV informado ({float(hhv):.1f} MJ/kg) difiere más de 15 % del estimado con "
                     f"Channiwala y Parikh ({est:.1f} MJ/kg); revise el análisis elemental o el HHV.")
    if hhv is None and not (5 <= est <= 35):
        errs.append(f"El HHV estimado ({est:.1f} MJ/kg) es implausible; revise el análisis elemental.")
    return errs, warns


# ---------------------------------------------------------------------------------------------------------
# Construcción del diccionario de parámetros desde la configuración
# ---------------------------------------------------------------------------------------------------------
def _get_path(cfg, path):
    cur = cfg
    for k in path.split("."):
        if not isinstance(cur, dict) or k not in cur:
            return None
        cur = cur[k]
    return cur


def build_params(cfg):
    """Diccionario plano de parámetros a partir de la configuración completa (ya fusionada).

    Orden de precedencia: catalog.PARAMS < cfg['params'] < secciones de la configuración (process/lca/lcca) <
    propiedades del residuo y de la red (con sus *overrides*).
    """
    p = {k: v["value"] for k, v in catalog.PARAMS.items()}
    p.update({k: v for k, v in (cfg.get("params") or {}).items() if k in catalog.PARAMS})
    for name, path in catalog.CONFIG_PATHS.items():
        v = _get_path(cfg, path)
        if v is not None:
            p[name] = v
    fs = catalog.get_feedstock(cfg["feedstock"]["id"])
    props = dict(fs["props"])
    props.update({k: v for k, v in (cfg["feedstock"].get("overrides") or {}).items()})
    if props.get("y_inf") in (None, ""):      # sin valor propio del residuo: rige el y∞ general
        props.pop("y_inf", None)
    p.update(props)
    grid = dict(catalog.get_grid(cfg["lca"]["grid"])["props"])
    grid.update({k: v for k, v in (cfg["lca"].get("grid_overrides") or {}).items() if v is not None})
    for prop, cat in catalog.GRID_PROP_TO_CAT.items():
        p[f"grid_{cat}"] = float(grid[prop])
    fixed = cfg["process"].get("fixed") or {}
    p["external_heat_source"] = fixed.get("external_heat_source", "electricity")
    p["steam_credit"] = bool(fixed.get("steam_credit", False))
    p["heat_integration"] = fixed.get("heat_integration", "internal")
    p["feed_basis"] = cfg["process"].get("feed_basis", "wet")   # "dry": feed_kg_h son sólidos secos
    p["route"] = "htc"            # ruta de valorización; "direct" la fija pipeline.direct_route (sin HTC)
    p["functional_unit"] = cfg["process"].get("functional_unit", "1 t dry")
    return p


def feed_rates(p):
    """(sólidos secos, tal como se recibe) en kg/h con la humedad nominal del residuo."""
    F, M = float(p["feed_kg_h"]), float(p["moisture_pct"]) / 100.0
    return (F, F / (1.0 - M)) if p.get("feed_basis", "wet") == "dry" else (F * (1.0 - M), F)


# ---------------------------------------------------------------------------------------------------------
# Evaluación vectorizada
# ---------------------------------------------------------------------------------------------------------
def _g(p, k):
    return np.asarray(p[k], dtype=float)


def evaluate(X, p, with_lca_lcca=True):
    """Evalúa el modelo en n puntos. Ver el docstring del módulo."""
    from . import lca, lcca  # importación tardía: lca y lcca importan este módulo

    X = np.atleast_2d(np.asarray(X, dtype=float))
    n = X.shape[0]
    T, t, Rw, eps, r, eta_in = X[:, 0], X[:, 1], X[:, 2], X[:, 3], X[:, 4], X[:, 5]
    g = lambda k: _g(p, k)  # noqa: E731
    R = {}

    # ---------------- alimentación -----------------------------------------------------------------------
    ch = characterize(p)
    M = g("moisture_pct") / 100.0
    A = ch["ash"] / 100.0
    if p.get("feed_basis", "wet") == "dry":  # caudal en sólidos secos: no cambia con la humedad del residuo
        m_ds = g("feed_kg_h") * np.ones_like(M)
        F = m_ds / (1 - M)                  # residuo tal como se recibe (kg/h)
    else:
        F = g("feed_kg_h")
        m_ds = F * (1 - M)                  # sólidos secos (kg/h)
    m_moist = F * M                         # humedad del residuo (kg/h)
    # Residuo húmedo: la suspensión no puede ser más seca que el propio residuo (sin desaguado previo) ni recircular
    # agua que no hace falta. Razón y recirculación efectivas: Rw ≥ M/(1 − M) y r ≤ 1 − M/((1 − M)·Rw). Los puntos en
    # los que el agua del residuo cabe en la suspensión nominal (antes factibles) no cambian; en los demás el residuo
    # se procesa tal cual, sin agua de reposición (Benavente et al., 2015: residuos con 70-86 % sin agua añadida).
    Rw_nom, r_nom = Rw, r
    Mr = M / (1.0 - M)
    Rw = np.maximum(Rw, Mr)
    r = np.clip(np.minimum(r, 1.0 - Mr / Rw), 0.0, None)
    m_ash = m_ds * A
    m_daf = m_ds - m_ash
    HHV_daf = ch["HHV_daf"]
    E_feed = m_daf * HHV_daf                # MJ/h (= m_ds · HHV_db)

    # ---------------- HTC: severidad, rendimiento, gas y orgánicos disueltos --------------------------------
    logR0 = np.log10(t * np.exp((T - 100.0) / 14.75))
    sev = logR0 - 3.0
    Y = g("y_inf") + (g("y0") - g("y_inf")) * np.exp(-g("k_y") * sev) + g("b_r") * r
    Y = np.clip(Y, 1e-6, 0.999)
    gas_f = np.maximum(g("g0") + g("g1") * sev, 0.0)
    L = 1.0 - Y - gas_f                     # orgánicos disueltos (kg/kg daf)
    ED = 1.0 + g("d1") * (1.0 - Y) ** g("d2")
    EY = Y * ED
    dH = g("dH_r_MJ_kg") * m_daf
    E_char_p = Y * m_daf * ED * HHV_daf
    E_liq_tot = E_feed + dH - E_char_p
    L_pos = np.maximum(L, 0.0)
    m_liq_tot = L_pos * m_daf
    HHV_liq = np.where(m_liq_tot > 1e-9, E_liq_tot / np.where(m_liq_tot > 1e-9, m_liq_tot, 1.0), 0.0)

    # ---- partición elemental (por kg daf alimentado). Las retenciones en el hidrochar son fracciones del
    # elemento ALIMENTADO; el gas HTC es CO2; el resto de cada elemento va a los orgánicos disueltos (por
    # diferencia de ese elemento, no del total).
    feed_frac = {"C": ch["C_daf"], "H": ch["H_daf"], "O": ch["O_daf"], "N": ch["N_daf"], "S": ch["S_daf"]}
    C_c = np.minimum(g("C_char_max"), ch["C_daf"] * ED)                 # fracción de C en el hidrochar
    H_c = g("H_char_factor") * ch["H_daf"]
    N_c = g("n_ret") * ch["N_daf"] / Y                                  # N_ret = n_ret (fracción del N alimentado)
    S_c = g("s_ret") * ch["S_daf"] / Y
    O_c = 1.0 - C_c - H_c - N_c - S_c                                   # O del hidrochar por diferencia (debe ser >= 0)
    char_p = {"C": Y * m_daf * C_c, "H": Y * m_daf * H_c, "O": Y * m_daf * O_c, "N": Y * m_daf * N_c,
              "S": Y * m_daf * S_c}
    gas_el = {"C": 12.0 / 44.0 * gas_f * m_daf, "O": 32.0 / 44.0 * gas_f * m_daf}
    liq_tot = {e: m_daf * feed_frac[e] - char_p[e] - gas_el.get(e, 0.0) for e in "CHONS"}
    elem_liq_min = np.minimum.reduce([liq_tot[e] for e in "CHONS"]) / m_daf   # (c): fracciones del líquido >= 0
    # composición del líquido (fracciones másicas) y su DQO teórica y HHV por composición
    x_l = {e: np.where(m_liq_tot > 1e-9, liq_tot[e] / np.where(m_liq_tot > 1e-9, m_liq_tot, 1.0), 0.0) for e in "CHONS"}
    COD_th = 32.0 * (x_l["C"] / 12.0 + x_l["H"] / 4.0 - x_l["O"] / 32.0 - 3.0 * x_l["N"] / 56.0) + 1.5 * x_l["S"]
    HHV_liq_comp = channiwala(100 * x_l["C"], 100 * x_l["H"], 100 * x_l["S"], 100 * x_l["O"], 100 * x_l["N"], 0.0)
    HHV_coh_err = np.abs(HHV_liq_comp - HHV_liq) / np.maximum(np.abs(HHV_liq), 1e-9)

    # ---- ruta de gasificación directa (sin HTC): el residuo seco pasa entero al gasificador (Y = 1, ED = 1), sin
    # gas HTC, sin orgánicos disueltos, sin suspensión, sin reactor ni efluente. Se seca térmicamente toda su humedad
    # hasta la misma humedad final que el hidrochar (dried_moisture) y se gasifica con el mismo modelo (CGE = CGE₀).
    # Las variables de decisión no intervienen: es un punto fijo.
    direct = p.get("route", "htc") == "direct"
    press_on = False
    if direct:
        zero, one = np.zeros(n), np.ones(n)
        Y, gas_f, L, ED, EY = one, zero, zero, one, one
        dH = zero
        E_char_p, E_liq_tot, m_liq_tot, HHV_liq = E_feed * one, zero, zero, zero
        C_c, H_c, N_c, S_c, O_c = (feed_frac[e] * one for e in "CHNSO")
        char_p = {e: m_daf * feed_frac[e] * one for e in "CHONS"}
        gas_el = {}
        liq_tot = {e: zero for e in "CHONS"}
        elem_liq_min = zero
        x_l = {e: zero for e in "CHONS"}
        COD_th, HHV_liq_comp, HHV_coh_err = zero, zero, zero
        r, Rw, eps = zero, Mr * one, zero
        # prensa de tornillo antes del secador (escenario, p["press"]): la torta sale con press_moisture y una fracción
        # f de la materia orgánica seca se va con el líquido prensado, con la composición del residuo; ese líquido es
        # un efluente que se trata como la purga del HTC. Solo actúa si el residuo está más húmedo que la torta.
        press_on = bool(p.get("press", False))
        pr_on = (M > g("press_moisture")) * one > 0 if press_on else zero > 0     # prensa activa en cada punto
        f_pr = np.where(pr_on, g("press_solids_loss"), 0.0) * one
        if press_on:
            Y, L, EY = one - f_pr, f_pr, one - f_pr
            E_char_p = E_feed * Y
            char_p = {e: Y * m_daf * feed_frac[e] for e in "CHONS"}
            liq_tot = {e: f_pr * m_daf * feed_frac[e] for e in "CHONS"}
            x_l = {e: np.where(f_pr > 0, feed_frac[e], 0.0) * one for e in "CHONS"}
            m_liq_tot, E_liq_tot = f_pr * m_daf, f_pr * E_feed
            HHV_liq = np.where(f_pr > 0, HHV_daf, 0.0) * one
            COD_th = 32.0 * (x_l["C"] / 12.0 + x_l["H"] / 4.0 - x_l["O"] / 32.0 - 3.0 * x_l["N"] / 56.0) + 1.5 * x_l["S"]

    # recirculación: la fracción r·k_acc de los orgánicos disueltos se reabsorbe en el hidrochar
    phi = r * g("k_acc")
    m_reabs = phi * m_liq_tot
    E_reabs = m_reabs * HHV_liq
    DOC = m_liq_tot - m_reabs               # orgánicos a la purga (kg/h)
    E_liq_out = E_liq_tot - E_reabs         # energía química de la purga
    m_org = Y * m_daf + m_reabs             # hidrochar orgánico al gasificador (kg/h)
    E_char = E_char_p + E_reabs
    char_el = {e: char_p[e] + phi * liq_tot[e] for e in "CHONS"}        # hidrochar total (incl. reabsorbido)
    a_ret = 1.0 if direct else g("a_ret")      # sin HTC no hay cenizas disueltas: todas van al gasificador
    ash_ret = a_ret * m_ash
    ash_dis = (1 - a_ret) * m_ash
    m_char_dry = m_org + ash_ret
    m_gas_htc = gas_f * m_daf

    # ---------------- agua ---------------------------------------------------------------------------------
    W = Rw * m_ds                           # agua total en la suspensión (incluye la humedad del residuo)
    m_slurry = m_ds + W
    cake_m = g("cake_m_lo") + (g("cake_m_hi") - g("cake_m_lo")) * np.exp(-g("cake_k_f") * sev)
    dry_m = g("dried_moisture")
    W_cake = m_char_dry * cake_m / (1 - cake_m)
    W_rec = r * W
    W_filt = W - W_cake
    W_eff = W_filt - W_rec                  # agua del efluente descargado
    W_mu = W - W_rec - m_moist              # agua de reposición
    W_char = m_char_dry * dry_m / (1 - dry_m)
    if direct:                              # toda la humedad va al secador; si el residuo ya es más seco, no se seca
        W_cake, W_filt, W_eff, W_mu = m_moist * np.ones(n), np.zeros(n), np.zeros(n), np.zeros(n)
        if press_on:                        # la prensa retira agua hasta press_moisture en la torta
            pm_ = g("press_moisture")
            W_cake = np.where(pr_on, np.minimum(m_char_dry * pm_ / (1 - pm_), m_moist), m_moist) * np.ones(n)
            W_eff = m_moist - W_cake
            W_filt = W_eff
        W_char = np.minimum(W_char, W_cake)
    m_evap = W_cake - W_char                # vapor del secado

    # ---------------- presión, calor y electricidad del HTC ------------------------------------------------
    P_bar = g("p_margin") * p_sat(T)
    cp_slurry = W * g("cp_w") + m_ds * g("cp_b")   # kJ/(K·h)
    Q_s = cp_slurry * (T - g("T0_C")) / 1000.0       # MJ/h
    Q_loss = g("f_loss") * Q_s * (t / 30.0)
    Q_htc = (1 - eps) * Q_s + Q_loss + dH
    Q_dry = m_evap * g("latent_MJ_kg") / g("eta_dry")
    D = Q_htc + Q_dry
    eps_c = np.clip(eps, 0.0, 0.995)
    NTU = eps_c / (1 - eps_c)
    C_min_kW = cp_slurry / 3600.0
    A_HX = NTU * C_min_kW / g("U_HX")
    V_reactor = (m_slurry / g("rho_slurry")) * (t / 60.0) / g("fill_factor")
    W_pump = (m_slurry / g("rho_slurry")) * (P_bar - g("p0_bar")) * 1e5 / g("eta_pump") / 3.6e6
    W_aux = g("e_aux_kWh_t") * m_ds / 1000.0          # en la ruta directa: manejo, molienda y alimentación
    if direct and press_on:
        W_aux = W_aux + np.where(pr_on, g("e_press_kWh_tDM") * m_ds / 1000.0, 0.0)
    if direct:
        zero = np.zeros(n)
        P_bar, Q_s, Q_loss, Q_htc, A_HX, V_reactor, W_pump = zero, zero, zero, zero, zero, zero, zero
        D = Q_htc + Q_dry

    # ---------------- gasificación, quemador y vapor -------------------------------------------------------
    mo = np.maximum(m_org, 1e-12)
    Cc, Hc, Nc, Sc = (char_el[e] / mo for e in "CHNS")                  # composición del hidrochar total
    O_raw = char_el["O"] / mo
    Oc = np.maximum(O_raw, 0.0)
    A_st = np.maximum(11.53 * Cc + 34.34 * (Hc - Oc / 8.0) + 4.32 * Sc, 0.0)   # kg aire / kg hidrochar
    air_gas = g("ER") * A_st * m_org
    air_tot = g("lambda_burner") * A_st * m_org
    W_blower = g("blower_kWh_kg") * air_gas
    CGE = np.clip(g("CGE_0") + g("c_ED_CGE") * (ED - 1.0), g("CGE_min"), g("CGE_max"))
    E_syn = CGE * E_char
    Q_steam = g("eta_b") * E_syn
    fNOx, scap = g("f_NOx"), g("s_capt")
    f_CO2 = 44.0 / 12.0 * Cc * m_org
    f_H2O = 9.0 * Hc * m_org + W_char                     # agua de combustión + humedad del hidrochar
    f_SO2 = 2.0 * Sc * (1 - scap) * m_org
    f_NO2 = 46.0 / 14.0 * Nc * fNOx * m_org
    f_N2 = _N2_AIR * air_tot + (1 - fNOx) * Nc * m_org
    O2_cons = (32.0 / 12.0 * Cc + 8.0 * Hc + Sc + 32.0 / 14.0 * Nc * fNOx) * m_org
    f_O2 = _O2_AIR * air_tot - O2_cons + Oc * m_org      # O2 residual en los gases
    flue = f_CO2 + f_H2O + f_SO2 + f_NO2 + f_N2 + f_O2
    ash_out = ash_ret + 2.0 * Sc * scap * m_org

    # ---------------- efluente -----------------------------------------------------------------------------
    COD_gen = COD_th * DOC                  # DQO teórica de la composición del líquido (kg O2/h)
    eta = np.clip(eta_in, 0.0, 0.999999)    # η = 0: efluente sin tratar (sin electricidad, reactivos ni CAPEX)
    eta_ref = g("eta_tr_ref")
    f_eta = np.log(1.0 / (1.0 - eta)) / np.log(1.0 / (1.0 - eta_ref))   # =1 en η = η_ref; crece sin límite
    COD_rem = eta * COD_gen
    COD_res = COD_gen - COD_rem
    COD_eq = eta_ref * f_eta * COD_gen      # base de electricidad y reactivos (kg DQO eq. a η_ref)
    W_tr = g("e_tr_kWh_kgCOD") * COD_eq
    N_purge = liq_tot["N"] * (1 - phi)
    N_res = N_purge * (1 - eta)
    org_res = DOC * (1 - eta)

    # concentraciones de la purga ANTES del tratamiento (mg/L; densidad de la suspensión): para compararlas con medidas
    W_eff_pos = np.maximum(W_eff, 1e-9)
    COD_conc = 1000.0 * COD_gen * g("rho_slurry") / W_eff_pos
    N_conc = 1000.0 * liq_tot["N"] * (1 - phi) * g("rho_slurry") / W_eff_pos
    DOC_C_conc = 1000.0 * DOC * x_l["C"] * g("rho_slurry") / W_eff_pos     # C orgánico disuelto (mg C/L)

    # ---------------- calor externo y electricidad total ---------------------------------------------------
    if p.get("heat_integration", "internal") == "none":
        Q_ext = D.copy() if hasattr(D, "copy") else D            # sin integración: todo el calor es externo
        Q_exp = Q_steam + 0.0 * D                                # y todo el vapor sale como producto
    else:
        Q_ext = np.maximum(D - Q_steam, 0.0)
        Q_exp = np.maximum(Q_steam - D, 0.0)
    if p.get("external_heat_source", "electricity") == "natural_gas":
        eta_ext = g("eta_ng")
        E_ext_in = Q_ext / eta_ext
        elec_heat = np.zeros(n)
        ng_fuel = E_ext_in
    else:
        eta_ext = g("eta_el")
        E_ext_in = Q_ext / eta_ext
        elec_heat = E_ext_in / _MJ_PER_KWH
        ng_fuel = np.zeros(n)
    sh_htc = np.where(D > 0, Q_htc / np.where(D > 0, D, 1.0), 0.0)
    sh_dry = 1.0 - sh_htc
    W_el_other = W_pump + W_aux + W_blower + W_tr
    W_el = W_el_other + elec_heat

    # ---------------- balances (cada término calculado por separado) -----------------------------------------
    mass_in = F + W_mu + air_tot
    sludge = ash_dis                        # cenizas disueltas -> lodo del tratamiento de efluentes
    mass_out = (m_gas_htc + W_eff + DOC + sludge + m_evap + flue + ash_out)
    # Energía (MJ/h): la electricidad se disipa como calor de baja calidad y se excluye de ambos lados; ΔH_r no
    # entra como término (es calor suministrado que queda en los orgánicos: aparece en E_liq_out y en Q_htc).
    en_in = E_feed + E_ext_in
    en_out = (Q_exp + E_liq_out + Q_loss + (1 - eps) * Q_s + Q_dry + (1 - CGE) * E_char
              + (1 - g("eta_b")) * E_syn + E_ext_in * (1 - eta_ext))
    # cierre de cada elemento (C, H, O, N, S): alimentación vs char + gas HTC + líquido, cada corriente desde su
    # composición (fracción x masa de la corriente)
    el_err = []
    for e in "CHONS":
        fin = m_daf * feed_frac[e]
        fout = m_org * (char_el[e] / mo) + gas_el.get(e, 0.0) + DOC * x_l[e]   # hidrochar + gas HTC + purga
        el_err.append(np.abs(fin - fout) / np.maximum(np.abs(fin), 1e-12))
    elem_err = 100.0 * np.maximum.reduce(el_err)
    comp_sum_err = np.maximum(np.abs(Cc + Hc + Nc + Sc + O_raw - 1.0),
                              np.abs(sum(x_l.values()) - np.where(m_liq_tot > 1e-9, 1.0, 0.0)))

    # restricciones g(x) <= 0 (normalizadas)
    cons = {
        "approach": (g("dT_min") - (1 - eps) * (T - g("T0_C"))) / g("dT_min"),
        "HHV_coherence": HHV_coh_err / g("tol_HHV_liq") - 1.0,
        "liq_elements": -elem_liq_min,
        "HHV_liq_low": (5.0 - HHV_liq) / 5.0,
        "HHV_liq_high": (HHV_liq - 30.0) / 30.0,
        "L_nonneg": -L,
        "solids": (1.0 / (1.0 + Rw)) / 0.25 - 1.0,
        "pressure": P_bar / 50.0 - 1.0,
        "water_eff": -W_eff / np.maximum(W, 1e-9),
        "water_makeup": -W_mu / np.maximum(W, 1e-9),
        "char_O": -O_c,
        "air": -f_O2 / np.maximum(_O2_AIR * air_tot, 1e-9),
        "EY": EY - 1.0,
    }

    if direct:                              # restricciones propias del HTC: no aplican
        for k in ("approach", "solids", "HHV_liq_low", "HHV_liq_high", "pressure", "HHV_coherence"):
            cons[k] = -np.ones(n)

    R.update(dict(
        route="direct" if direct else "htc",
        water_ratio_eff=Rw, water_recycle_eff=r, wet_feed_adjusted=(Rw > Rw_nom) | (r < r_nom),
        F_wet_kg_h=F, m_ds_kg_h=m_ds, m_moist_kg_h=m_moist, m_ash_kg_h=m_ash, m_daf_kg_h=m_daf,
        HHV_db_MJ_kg=ch["HHV_db"], HHV_daf_MJ_kg=HHV_daf, E_feed_MJ_h=E_feed,
        logR0=logR0, Y_daf=Y, gas_frac=gas_f, L_frac=L, ED=ED, EY=EY, HHV_liq_MJ_kg=HHV_liq,
        m_org_char_kg_h=m_org, m_char_dry_kg_h=m_char_dry, E_char_MJ_h=E_char, m_reabs_kg_h=m_reabs,
        DOC_kg_h=DOC, E_liq_out_MJ_h=E_liq_out, m_gas_htc_kg_h=m_gas_htc, ash_out_kg_h=ash_out,
        W_kg_h=W, W_mu_kg_h=W_mu, W_eff_kg_h=W_eff, W_cake_kg_h=W_cake, m_evap_kg_h=m_evap,
        P_bar=P_bar, Q_s_MJ_h=Q_s, Q_loss_MJ_h=Q_loss, Q_htc_MJ_h=Q_htc, Q_dry_MJ_h=Q_dry, Q_steam_MJ_h=Q_steam,
        Q_ext_MJ_h=Q_ext, Q_exp_MJ_h=Q_exp, E_ext_in_MJ_h=E_ext_in, ng_fuel_MJ_h=ng_fuel,
        A_HX_m2=A_HX, V_reactor_m3=V_reactor, P_th_kW=E_char * _KW_PER_MJ_H, sh_htc=sh_htc, sh_dry=sh_dry,
        W_pump_kWh_h=W_pump, W_aux_kWh_h=W_aux, W_blower_kWh_h=W_blower, W_tr_kWh_h=W_tr,
        elec_heat_kWh_h=elec_heat, W_el_kWh_h=W_el, W_el_other_kWh_h=W_el_other,
        air_total_kg_h=air_tot, air_gasif_kg_h=air_gas, A_st=A_st, char_C=Cc, char_H=Hc, char_N=Nc,
        char_S=Sc, char_O=Oc, char_O_raw=O_raw,
        flue_CO2_kg_h=f_CO2, flue_H2O_kg_h=f_H2O, flue_SO2_kg_h=f_SO2, flue_NO2_kg_h=f_NO2, flue_N2_kg_h=f_N2,
        flue_O2_kg_h=f_O2, flue_kg_h=flue, COD_gen_kg_h=COD_gen, COD_removed_kg_h=COD_rem,
        COD_res_kg_h=COD_res, COD_eq_kg_h=COD_eq, f_eta=f_eta, CGE=CGE, cake_moisture=cake_m, N_res_kg_h=N_res, org_res_kg_h=org_res,
        CO2_bio_kg_h=f_CO2 + m_gas_htc, sludge_kg_h=sludge, E_syn_MJ_h=E_syn, COD_th=COD_th,
        HHV_liq_comp_MJ_kg=HHV_liq_comp, HHV_coh_err=HHV_coh_err, elem_err_pct=elem_err, comp_sum_err=comp_sum_err,
        liq_C=x_l["C"], liq_H=x_l["H"], liq_O=x_l["O"], liq_N=x_l["N"], liq_S=x_l["S"], elem_liq_min=elem_liq_min,
        Y_db=m_char_dry / np.maximum(m_ds, 1e-12), HHV_char_db_MJ_kg=E_char / np.maximum(m_char_dry, 1e-12),
        ED_db=(E_char / np.maximum(m_char_dry, 1e-12)) / ch["HHV_db"], COD_conc_mg_L=COD_conc, N_conc_mg_L=N_conc, DOC_C_conc_mg_L=DOC_C_conc,
        W_el_htc_kWh_h=W_pump + W_aux,
        mass_in_kg_h=mass_in, mass_out_kg_h=mass_out, energy_in_MJ_h=en_in, energy_out_MJ_h=en_out,
        mass_err_pct=100.0 * (mass_in - mass_out) / np.where(mass_in != 0, mass_in, 1.0),
        energy_err_pct=100.0 * (en_in - en_out) / np.where(en_in != 0, en_in, 1.0),
    ))
    R["cons"] = cons

    fu = p.get("functional_unit", "1 t dry")
    R["fu_per_h"] = {"1 t dry": m_ds / 1000.0, "1 t wet": F / 1000.0, "1 h": np.ones(n)}[fu]

    if with_lca_lcca:
        lca.attach(R, p)
        lcca.attach(R, p)
        R["LCC"] = R["cost_total_USD_h"] / R["fu_per_h"]
        for c in catalog.CATEGORIES:
            R[c] = R["impact_total"][c] / R["fu_per_h"]

    # todos los arrays a longitud n (parámetros escalares)
    for k, v in list(R.items()):
        if isinstance(v, (np.ndarray, np.generic)):
            R[k] = np.broadcast_to(v, (n,)).copy()
    R["cons"] = {k: np.broadcast_to(v, (n,)).copy() for k, v in cons.items()}
    R["functional_unit"] = fu
    return R


def constraints(X, p):
    """Violación total g(x) (>= 0; 0 = factible), suma de los incumplimientos normalizados (MODELO §9)."""
    c = evaluate(X, p, with_lca_lcca=False)["cons"]
    tot = np.zeros(np.atleast_2d(X).shape[0])
    for v in c.values():
        tot += np.maximum(np.nan_to_num(v, nan=1e6, posinf=1e6, neginf=0.0), 0.0)
    return tot


_CONS_MSG = {
    "HHV_coherence": "El HHV del líquido por composición (Channiwala) no coincide con el implícito en el balance "
                     "de energía dentro de la tolerancia: revise d₁, d₂ (densificación energética), C_char_max, "
                     "n_ret, s_ret o H_char_factor.",
    "liq_elements": "Un elemento del líquido disuelto es negativo (el hidrochar retiene más C, H, O, N o S del que "
                    "entra): revise C_char_max, d₁, d₂, n_ret y s_ret.",
    "approach": "La aproximación mínima del intercambiador no se cumple: reduzca la eficacia de recuperación de "
                "calor (ε) o suba la temperatura.",
    "HHV_liq_low": "El HHV implícito de los orgánicos disueltos es < 5 MJ/kg: revise y0, y∞, k_y, d₁, d₂ y el HHV del residuo.",
    "HHV_liq_high": "El HHV implícito de los orgánicos disueltos es > 30 MJ/kg: revise d₁, d₂ y los coeficientes de rendimiento.",
    "L_nonneg": "Los orgánicos disueltos son negativos (Y + gas > 1): revise y0, g₀, g₁ y b_r.",
    "solids": "La suspensión supera 25 % de sólidos: aumente la razón agua/biomasa (≥ 3).",
    "pressure": "La presión supera 50 bar: reduzca la temperatura HTC máxima (≲ 255 °C).",
    "water_eff": "El agua recirculada supera el filtrado disponible: reduzca la fracción recirculada o aumente la razón agua/biomasa.",
    "water_makeup": "El agua de reposición es negativa: la humedad del residuo excede el agua del proceso; aumente la razón agua/biomasa o reduzca la recirculación.",
    "char_O": "La composición del hidrochar es inconsistente (O < 0): revise C, H, N, S del residuo y d₁, d₂.",
    "air": "El aire total no basta para la combustión completa: aumente lambda_burner.",
    "EY": "El rendimiento energético del hidrochar es ≥ 1: revise d₁, d₂ y el rendimiento.",
}


def check_balances(res):
    """Validador físico (MODELO §10) sobre un resultado de `evaluate` (uno o varios puntos).

    Devuelve {closed, mass_error_pct, energy_error_pct, messages}; los errores son el máximo absoluto.
    """
    me = float(np.max(np.abs(res["mass_err_pct"])))
    ee = float(np.max(np.abs(res["energy_err_pct"])))
    msgs = []
    if not np.isfinite(me) or not np.isfinite(ee):
        msgs.append("Hay valores no finitos en los balances; revise los parámetros de entrada.")
        me = ee = float("inf")
    if me >= 0.1:
        msgs.append(f"El balance de masa no cierra (error {me:.3g} % ≥ 0.1 %). Revise la composición del "
                    "hidrochar y los parámetros de agua.")
    if ee >= 1.0:
        msgs.append(f"El balance de energía no cierra (error {ee:.3g} % ≥ 1 %). Revise la energía de los "
                    "orgánicos disueltos y las eficiencias.")
    ee_el = float(np.max(res["elem_err_pct"]))
    if not ee_el < 0.1:
        msgs.append(f"El cierre elemental (C, H, O, N, S) falla: error {ee_el:.3g} % ≥ 0.1 %. Revise la composición "
                    "del hidrochar y los parámetros de retención (C_char_max, n_ret, s_ret).")
    if np.max(res["comp_sum_err"]) > 1e-6:
        msgs.append("Las fracciones elementales de una corriente no suman 1: revise la composición del hidrochar.")
    for k, v in res["cons"].items():
        bad = np.asarray(v) > 1e-9
        if bad.any():
            msgs.append(f"{_CONS_MSG[k]} ({int(bad.sum())} de {bad.size} puntos)")
    Y = res["Y_daf"]
    y_hi = Y > 1 if res.get("route") == "direct" else Y >= 1         # sin HTC, Y = 1 por definición
    if np.any((Y <= 0) | y_hi) or np.any(res["gas_frac"] < 0):
        msgs.append("Hay rendimientos fuera de (0, 1): revise los coeficientes del modelo HTC.")
    neg = [k for k in ("W_mu_kg_h", "W_eff_kg_h", "m_evap_kg_h", "DOC_kg_h", "Q_ext_MJ_h")
           if np.any(res[k] < -1e-9)]
    if neg:
        msgs.append(f"Caudales negativos en: {', '.join(neg)}.")
    closed = me < 0.1 and ee < 1.0 and not msgs
    return {"closed": bool(closed), "mass_error_pct": me, "energy_error_pct": ee, "messages": msgs}


def flow_summary(R, p, i=0):
    """Flujos de energía (MJ) y carbono (kg C) POR UNIDAD FUNCIONAL del punto `i` de un resultado de `evaluate`
    (con LCA/LCCA). Alimenta el diagrama de Sankey (Figure 3); no cambia ningún resultado del modelo.

    Energía: feed + ext_in = steam_export + effluent_organics + pérdidas (HTC, secado, gasificación, caldera,
    calor externo), y process_heat = steam_reused + ext_heat. Carbono: C_feed = C_htc_gas + C_hydrochar +
    C_effluent (cierre elemental). Todos los valores son floats >= 0.
    """
    fu_h = float(R["fu_per_h"][i])

    def v(k):
        return float(np.asarray(R[k])[i]) / fu_h

    def pos(x):
        x = float(x)
        return 0.0 if x < 1e-9 else x          # recorta negativos numéricos

    feed, ext_in, ext_heat = v("E_feed_MJ_h"), v("E_ext_in_MJ_h"), v("Q_ext_MJ_h")
    q_htc_raw, heat_dry = v("Q_htc_MJ_h"), v("Q_dry_MJ_h")
    heat_htc = pos(q_htc_raw)                  # calor de reacción exotérmico: Q_htc < 0 se recorta a 0
    steam, steam_export = v("Q_steam_MJ_h"), v("Q_exp_MJ_h")
    hydrochar, effl, syngas = v("E_char_MJ_h"), v("E_liq_out_MJ_h"), v("E_syn_MJ_h")
    energy = {
        "feed": feed, "ext_in": ext_in, "ext_heat": ext_heat, "ext_loss": ext_in - ext_heat,
        "heat_htc": heat_htc, "heat_dry": heat_dry, "process_heat": heat_htc + heat_dry,
        "steam": steam, "steam_export": steam_export, "steam_reused": steam - steam_export,
        "hydrochar": hydrochar, "effluent_organics": effl,
        "htc_loss": max(feed + heat_htc - hydrochar - effl, 0.0),
        "syngas": syngas, "gasif_loss": hydrochar - syngas, "boiler_loss": syngas - steam, "dry_loss": heat_dry,
        "electricity_other": v("W_el_other_kWh_h") * 3.6,
    }
    energy = {k: pos(x) for k, x in energy.items()}

    # carbono (kg C por UF)
    c_htc_gas = 12.0 / 44.0 * float(R["gas_frac"][i]) * v("m_daf_kg_h")
    c_char = v("m_org_char_kg_h") * float(R["char_C"][i])
    c_eff = v("DOC_kg_h") * float(R["liq_C"][i])
    doc = float(R["DOC_kg_h"][i])
    frac_res = float(R["org_res_kg_h"][i]) / doc if doc > 1e-12 else 0.0
    c_eff_treated = c_eff * (1.0 - frac_res)
    carbon = {
        "C_feed": c_htc_gas + c_char + c_eff, "C_htc_gas": c_htc_gas, "C_hydrochar": c_char,
        "C_effluent": c_eff, "C_effluent_treated": c_eff_treated, "C_effluent_discharged": c_eff - c_eff_treated,
        "C_flue": v("flue_CO2_kg_h") * 12.0 / 44.0,
    }
    carbon = {k: pos(x) for k, x in carbon.items()}
    return {"energy": energy, "carbon": carbon, "unit_energy": "MJ", "unit_carbon": "kg C",
            "fu": R.get("functional_unit", p.get("functional_unit", "1 t dry"))}

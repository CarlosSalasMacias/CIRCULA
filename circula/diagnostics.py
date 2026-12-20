"""Diagnósticos del diseño de compromiso para el informe (results.json → «diagnostics»).

Se calculan DESPUÉS de la optimización, sobre el compromiso ya obtenido y con las mismas muestras de Monte Carlo; no
cambian el modelo, los parámetros ni ninguna clave previa de results.json:

1. ``thermal_threshold``: valor de cada variable de decisión a partir del cual el vapor propio cubre todo el calor
   del HTC y del secado (sin calor externo), con las demás variables del compromiso fijas; si el compromiso queda
   más allá del umbral, si está débilmente dominado por el punto del umbral y si el vapor exportado nace de ese exceso.
2. ``mc_regime``: fracción de simulaciones de Monte Carlo en que la planta pierde la autosuficiencia térmica (calor
   externo > 0) y media de cada objetivo en cada grupo.
3. ``moisture_probabilities``: P(HTC < directa) en una malla de humedades alrededor del caso, con las mismas
   muestras, el número de simulaciones factibles en ambas rutas y su intervalo de Clopper-Pearson.
4. ``background_break_even``: cuando un factor de segundo plano explica más de la mitad de un indicador de una de
   las rutas comparadas, el valor del factor que iguala ambas rutas (el indicador es lineal en el factor).
5. ``probabilities``: toda probabilidad del Monte Carlo del informe con n y su intervalo de Clopper-Pearson, y la
   cota aproximada del error típico de ρ de Spearman.
6. ``active_bound_causes``: supuestos estructurales que empujan el compromiso contra una cota.
"""
from __future__ import annotations

import copy
import math

import numpy as np

from . import catalog, model

Q_TOL = 1e-6          # MJ/h: calor externo nulo
REL_TOL = 1e-6        # igualdad relativa de objetivos para la dominancia débil


# ------------------------------------------------------------------------------------------- probabilidades
def clopper_pearson(k, n, alpha=0.05):
    """Intervalo exacto de Clopper-Pearson (1934) para k éxitos en n ensayos: (lo, hi)."""
    from scipy.stats import beta
    k, n = int(k), int(n)
    if n <= 0:
        return (float("nan"), float("nan"))
    lo = 0.0 if k == 0 else float(beta.ppf(alpha / 2, k, n - k + 1))
    hi = 1.0 if k == n else float(beta.ppf(1 - alpha / 2, k + 1, n - k))
    return (lo, hi)


def prob(k, n, label=""):
    lo, hi = clopper_pearson(k, n)
    return {"label": label, "k": int(k), "n": int(n), "p": float(k / n) if n else float("nan"),
            "ci95": [lo, hi]}


def spearman_se_bound(n):
    """Cota aproximada del error típico de ρ de Spearman: sqrt(1.06/(n − 3)) (Fieller et al., 1957), que es el
    error típico de la transformada z de Fisher y acota por arriba el de ρ, (1 − ρ²)·sqrt(1.06/(n − 3))."""
    return float(math.sqrt(1.06 / (n - 3))) if n > 3 else float("nan")


# ------------------------------------------------------------------------------------------- evaluación
def _ev(X, p):
    return model.evaluate(np.atleast_2d(np.asarray(X, float)), p)


def _feasible(Rv):
    ok = np.ones(np.asarray(Rv["LCC"]).shape[0], bool)
    for v in Rv["cons"].values():
        ok &= np.asarray(v).reshape(-1) <= 1e-9
    return ok


def _keys(obj2):
    return list(dict.fromkeys(("LCC", "GWP", obj2)))


# ------------------------------------------------------------------------------------------- 1. umbral térmico
def thermal_threshold(p, xc, obj2, lo, hi, steam_credit_rows=None):
    """Umbral de autosuficiencia térmica de cada variable de decisión, con las demás del compromiso fijas.

    Se recorre la variable desde el compromiso hacia cada cota (malla de 400 puntos) y, si el calor externo pasa de
    nulo a positivo, se localiza la frontera por bisección. Solo se informa la frontera del lado en que la variable
    ahorra costo al acercarse (p. ej. menos recuperación de calor: menos intercambiador). En la frontera el vapor
    cubre exactamente la demanda."""
    xc = np.asarray(xc, float)
    keys = _keys(obj2)
    base = _ev(xc, p)
    out_c = {k: float(base[k][0]) for k in keys}
    q_ext_c = float(base["Q_ext_MJ_h"][0])
    q_exp_c = float(base["Q_exp_MJ_h"][0])
    fu_h = float(base["fu_per_h"][0])
    rows = []
    if q_ext_c > Q_TOL:
        return {"self_sufficient": False, "Q_ext_MJ_FU": q_ext_c / fu_h, "variables": [], "weakly_dominated": False}
    for j, name in enumerate(model.DECISION_NAMES):
        if hi[j] <= lo[j]:
            continue
        for side, end in (("lower", lo[j]), ("upper", hi[j])):
            if abs(end - xc[j]) < 1e-12:
                continue
            grid = np.linspace(xc[j], end, 401)
            Xg = np.repeat(xc[None, :], len(grid), axis=0)
            Xg[:, j] = grid
            Rg = _ev(Xg, p)
            q = np.asarray(Rg["Q_ext_MJ_h"], float)
            ok = _feasible(Rg)
            bad = np.nonzero(q > Q_TOL)[0]
            if not len(bad):
                continue
            i = int(bad[0])
            a, b = grid[i - 1], grid[i]

            def f(v):
                x = xc.copy()
                x[j] = v
                return float(_ev(x, p)["Q_ext_MJ_h"][0]) - Q_TOL
            for _ in range(60):
                m = 0.5 * (a + b)
                if f(m) > 0:
                    b = m
                else:
                    a = m
            thr = float(a)                     # último valor autosuficiente
            xt = xc.copy()
            xt[j] = thr
            Rt = _ev(xt, p)
            out_t = {k: float(Rt[k][0]) for k in keys}
            if out_t["LCC"] >= out_c["LCC"] - 1e-12 or not bool(_feasible(Rt)[0]) or not ok[: i].all():
                continue                       # acercarse al umbral no ahorra costo: no es un exceso
            weak = all(out_t[k] <= out_c[k] * (1 + REL_TOL) + 1e-12 for k in keys)
            rows.append({"variable": name, "side": side, "threshold": thr, "compromise": float(xc[j]),
                         "out_threshold": out_t, "out_compromise": out_c,
                         "delta": {k: out_t[k] - out_c[k] for k in keys},
                         "Q_exp_MJ_FU_threshold": float(Rt["Q_exp_MJ_h"][0]) / fu_h,
                         "weakly_dominates_compromise": bool(weak)})
    exp_from_excess = bool(q_exp_c / fu_h > 1e-6 and any(
        r["Q_exp_MJ_FU_threshold"] < 1e-3 * max(q_exp_c / fu_h, 1e-12) for r in rows))
    return {"self_sufficient": True, "Q_exp_MJ_FU": q_exp_c / fu_h, "variables": rows,
            "weakly_dominated": any(r["weakly_dominates_compromise"] for r in rows),
            "export_from_excess": exp_from_excess,
            "steam_credit_depends_on_excess": bool(exp_from_excess and steam_credit_rows)}


# ------------------------------------------------------------------------------------------- 2. régimen del MC
def _mc_params(p, samples):
    pp = dict(p)
    pp.update(samples)
    pp["f_acids"] = 1.0 - np.asarray(samples["f_furans"]) - np.asarray(samples["f_phenolics"])
    return pp


def mc_regime(p, xc, obj2, samples, deterministic):
    """Fracción de simulaciones factibles con calor externo > 0 y media de cada objetivo en cada grupo."""
    n = len(next(iter(samples.values())))
    Rv = _ev(np.repeat(np.asarray(xc, float)[None, :], n, axis=0), _mc_params(p, samples))
    ok = _feasible(Rv)
    ext = (np.asarray(Rv["Q_ext_MJ_h"], float) > Q_TOL) & ok
    own = (~ext) & ok
    keys = _keys(obj2)

    def mean(mask):
        return {k: (float(np.mean(np.asarray(Rv[k], float)[mask])) if mask.any() else None) for k in keys}
    return {"n_feasible": int(ok.sum()), "n_external_heat": int(ext.sum()),
            "frac_external_heat": prob(int(ext.sum()), int(ok.sum()), "external heat > 0"),
            "mean_external_heat": mean(ext), "mean_self_sufficient": mean(own), "mean_all": mean(ok),
            "deterministic": {k: float(deterministic[k]) for k in keys}}


# ------------------------------------------------------------------------------------------- 3. humedad
def moisture_grid(case_pct):
    """Malla alrededor de la humedad del caso: ⌊M⌋ − 3, ⌊M⌋ − 1, M, ⌊M⌋ + 2 (p. ej. 80, 82, 83.2, 85)."""
    f = math.floor(case_pct)
    g = sorted({float(f - 3), float(f - 1), float(case_pct), float(f + 2)})
    return [m for m in g if 1.0 <= m < 95.0]


def moisture_probabilities(cfg, xc, obj2, samples, routes):
    """P(HTC < directa) en cada humedad de la malla, con las mismas muestras; el compromiso no se reoptimiza por
    humedad y la ruta directa es un punto fijo no optimizado."""
    base = model.build_params(cfg)
    m_ds = model.feed_rates(base)[0]
    n = len(next(iter(samples.values())))
    Xn = np.repeat(np.asarray(xc, float)[None, :], n, axis=0)
    keys = list(routes["keys"])
    rows = []
    for M in moisture_grid(float(base["moisture_pct"])):
        q = dict(_mc_params(base, samples), moisture_pct=M, feed_kg_h=m_ds, feed_basis="dry")
        Rh, Rd = _ev(Xn, dict(q, route="htc")), _ev(Xn, dict(q, route="direct"))
        both = _feasible(Rh) & _feasible(Rd)
        nb = int(both.sum())
        row = {"moisture_pct": float(M), "n": nb, "p_htc_lower": {}}
        for k in keys:
            kk = int(np.sum((np.asarray(Rh[k], float) < np.asarray(Rd[k], float)) & both))
            row["p_htc_lower"][k] = prob(kk, nb, f"P(HTC lower {k}) at {M:g}%")
        rows.append(row)
    mo = routes["moisture"]
    thr = {k: {"deterministic": mo["crossover_pct"].get(k),
               "mc_median": ((mo.get("mc") or {}).get(k) or {}).get("median"),
               "mc_frac_with_crossover": ((mo.get("mc") or {}).get(k) or {}).get("frac_with_crossover")}
           for k in keys}
    return {"rows": rows, "thresholds": thr, "reoptimized": False, "reference_fixed": True}


# ------------------------------------------------------------------------------------------- 4. segundo plano
def _background_factors(p, cat):
    """Factores de segundo plano de la categoría: (clave, etiqueta, unidad, valor)."""
    out = [(f"grid_{cat}", "grid electricity", "kWh", float(p[f"grid_{cat}"]))]
    for b, bg in catalog.BACKGROUND.items():
        out.append((f"bg:{b}", bg.get("label_en", bg["label"]), catalog.unit_en(bg["unit"]),
                    float(bg["factors"][cat])))
    return out


def _eval_with_factor(X, p, key, cat, value):
    if key.startswith("bg:"):
        b = key[3:]
        old = catalog.BACKGROUND[b]["factors"][cat]
        try:
            catalog.BACKGROUND[b]["factors"][cat] = value
            return _ev(X, p)
        finally:
            catalog.BACKGROUND[b]["factors"][cat] = old
    return _ev(X, dict(p, **{key: value}))


def background_break_even(p, xc, routes, share_min=0.5):
    """Para cada indicador de impacto de la comparación entre rutas y cada factor de segundo plano que explique más
    de ``share_min`` del indicador en alguna ruta: valor del factor que iguala ambas rutas y su cociente con el
    usado. El indicador es lineal en el factor: I_r(f) = a_r + s_r·f."""
    X = np.asarray(xc, float)[None, :]
    out = []
    for cat in [k for k in routes["keys"] if k != "LCC"]:
        for key, label, unit, f0 in _background_factors(p, cat):
            if f0 == 0:
                continue
            I = {}
            for r in ("htc", "direct"):
                pr = dict(p, route=r)
                I1 = float(_eval_with_factor(X, pr, key, cat, f0)[cat][0])
                I0 = float(_eval_with_factor(X, pr, key, cat, 0.0)[cat][0])
                I[r] = (I0, (I1 - I0) / f0, I1)
            shares = {r: (I[r][2] - I[r][0]) / I[r][2] if I[r][2] else 0.0 for r in I}
            if max(shares.values()) <= share_min:
                continue
            dslope = I["htc"][1] - I["direct"][1]
            f_eq = (I["direct"][0] - I["htc"][0]) / dslope if dslope else None
            out.append({"category": cat, "factor": key, "label": label, "unit": f"{catalog.CATEGORY_INFO[cat]['unit']}/{unit}",
                        "value": f0, "share": shares, "break_even": f_eq,
                        "ratio": (f_eq / f0) if (f_eq is not None and f_eq > 0) else None})
    return out


# ------------------------------------------------------------------------------------------- 6. cotas activas
def active_bound_causes(p, abnd, comp_x, lo, hi):
    """Causas estructurales de las cotas activas del compromiso (códigos que el informe redacta)."""
    out = []
    names = model.DECISION_NAMES
    for j, name in enumerate(names):
        span = hi[j] - lo[j]
        if span <= 0:
            continue
        side = ("lower" if comp_x[j] <= lo[j] + 0.01 * span else
                "upper" if comp_x[j] >= hi[j] - 0.01 * span else None)
        if side is None:
            continue
        causes = []
        if name in ("T_htc_C", "t_htc_min") and side == "lower":
            if float(p.get("c_ED_CGE", 0.0)) == 0.0:
                causes.append("no_cge_gain")
            causes += ["cake_moisture_form", "yield_from_logR0_3"]
        if name == "water_ratio" and side == "upper":
            causes += ["k_acc_no_saturation", "cheap_water_heating"]
        if name == "water_recycle" and side == "upper":
            causes += ["k_acc_no_saturation"]
        out.append({"variable": name, "side": side, "bound": float(lo[j] if side == "lower" else hi[j]),
                    "in_front": any(d["variable"] == name for d in abnd), "causes": causes})
    return out


# ------------------------------------------------------------------------------------------- ensamblado
def compute(cfg, p, R, samples, obj2):
    """Diagnósticos del compromiso (ver el docstring del módulo)."""
    xc = np.asarray(R["comp"]["x"], float)
    lo, hi = np.asarray(R["lo"], float), np.asarray(R["hi"], float)
    rt = R.get("routes")
    d = {"thermal_threshold": thermal_threshold(p, xc, obj2, lo, hi, (R.get("steam") or {}).get("rows")),
         "mc_regime": mc_regime(p, xc, obj2, samples, R["comp"]["out"])}
    probs = []
    pr = R["mc"]["paired"]
    n_ref = pr.get("n_paired") if pr.get("available") else None
    if n_ref:
        for k, v in pr["p_better"].items():
            if v == v:
                probs.append(prob(round(v * n_ref), n_ref, f"P(compromise lower {k} than reference design)"))
    if rt:
        d["moisture_probabilities"] = moisture_probabilities(cfg, xc, obj2, samples, rt)
        d["background_break_even"] = background_break_even(p, xc, rt)
        for k, v in rt["p_htc_better"].items():
            if v == v:
                probs.append(prob(round(v * rt["n_paired"]), rt["n_paired"], f"P(HTC lower {k} than direct)"))
    d["probabilities"] = probs
    d["spearman_se_bound"] = spearman_se_bound(int(R["mc"]["n_used"]))
    d["active_bound_causes"] = active_bound_causes(p, R["active_bounds"], xc, lo, hi)
    return copy.deepcopy(d)

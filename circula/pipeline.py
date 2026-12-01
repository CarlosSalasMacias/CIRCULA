"""Pipeline de CIRCULA: `Session` es la API única para el worker (Pyodide), la CLI y reproduce_analysis.py.

Flujo de `run()`: caso base (punto medio de los rangos) -> validador físico -> NSGA-II con restricciones ->
validador sobre todo el frente -> TOPSIS -> Monte Carlo en el compromiso -> Spearman -> figuras -> resumen JSON.
Toda la aleatoriedad usa numpy.random.default_rng(semilla): misma configuración, mismos números.
"""
from __future__ import annotations

import copy
import json

import numpy as np

from . import __version__, catalog, model, optimizer, plotting, uncertainty

OUT_KEYS = (["LCC"] + catalog.CATEGORIES +
            ["Y_daf", "EY", "ED", "HHV_liq_MJ_kg", "logR0", "P_bar", "W_el_kWh_h", "Q_steam_MJ_h", "Q_ext_MJ_h",
             "Q_exp_MJ_h", "CO2_bio_kg_h", "capex_total_USD", "cost_total_USD_h", "m_ds_kg_h", "W_mu_kg_h",
             "A_HX_m2", "V_reactor_m3", "CGE", "cake_moisture", "f_eta", "mass_err_pct", "energy_err_pct", "DOC_kg_h"])


# ---------------------------------------------------------------------------------------------------------
# Configuración
# ---------------------------------------------------------------------------------------------------------
def _deep_merge(base, over):
    if not isinstance(over, dict) or not isinstance(base, dict):
        return copy.deepcopy(over)
    out = copy.deepcopy(base)
    for k, v in over.items():
        out[k] = _deep_merge(out[k], v) if k in out and isinstance(out[k], dict) and isinstance(v, dict) \
            else copy.deepcopy(v)
    return out


def merge_config(user_cfg=None):
    """Completa la configuración del usuario con `catalog.DEFAULTS` y deriva los pesos de TOPSIS."""
    user_cfg = user_cfg or {}
    cfg = _deep_merge(catalog.DEFAULTS, user_cfg)
    opt = cfg["optimization"]
    w = opt.get("topsis_w_lcc")
    if "topsis_w_lcc" not in (user_cfg.get("optimization") or {}) and (user_cfg.get("optimization") or {}).get(
            "topsis_weights"):
        tw = np.asarray(user_cfg["optimization"]["topsis_weights"], float)
        w = float(tw[0] / tw.sum())
    w = float(0.5 if w is None else w)
    opt["topsis_w_lcc"] = w
    opt["topsis_weights"] = [w, 1.0 - w]
    # los overrides vacíos (null) no pisan el catálogo
    for key in ("overrides",):
        cfg["feedstock"][key] = {k: v for k, v in (cfg["feedstock"].get(key) or {}).items() if v is not None}
    cfg["lca"]["grid_overrides"] = {k: v for k, v in (cfg["lca"].get("grid_overrides") or {}).items()
                                    if v is not None}
    cfg["circula_version"] = __version__
    return cfg


def decision_bounds(cfg):
    b = cfg["process"]["bounds"]
    lo = np.array([float(b[k][0]) for k in model.DECISION_NAMES])
    hi = np.array([float(b[k][1]) for k in model.DECISION_NAMES])
    return lo, hi


def effective_feedstock_props(cfg):
    props = dict(catalog.get_feedstock(cfg["feedstock"]["id"])["props"])
    props.update(cfg["feedstock"].get("overrides") or {})
    return props


def unverified_items(cfg):
    """Lista de (tipo, clave, etiqueta, fuente) de todo lo que el análisis usa con verified = false."""
    items = []
    fs = catalog.get_feedstock(cfg["feedstock"]["id"])
    if not fs.get("verified", False):
        items.append(("residuo", cfg["feedstock"]["id"], fs["name"], fs["source"]))
    gid = cfg["lca"]["grid"]
    gr = catalog.get_grid(gid)
    verified_props = catalog.GRID_VERIFIED_PROPS.get(gid, [])
    for prop in gr["props"]:
        if prop not in verified_props and not gr.get("verified", False):
            items.append(("red", f"{gid}.{prop}", f"{gr['name']}: {prop}", gr["source"]))
    for cat, info in catalog.TRACI.items():
        for sub, ok in info["verified"].items():
            if not ok:
                items.append(("TRACI", f"{cat}.{sub}", f"TRACI {cat}: {sub}", info["source"]))
    for k, b in catalog.BACKGROUND.items():
        if not b["verified"]:
            items.append(("segundo plano", k, b["label"], b["source"]))
    for k, pr in catalog.PARAMS.items():
        if not pr["verified"]:
            items.append(("parámetro", k, pr["label"], pr["source"]))
    return items


def validate_config(cfg):
    """Validador físico y de coherencia. Devuelve (errores, avisos) en español."""
    errs, warns = [], []
    try:
        props = effective_feedstock_props(cfg)
        e, w = model.validate_feedstock(props)
        errs += e
        warns += w
        catalog.get_grid(cfg["lca"]["grid"])
    except KeyError as ex:
        return [str(ex.args[0])], warns
    pr = cfg["process"]
    if cfg["process"].get("functional_unit") not in catalog.FUNCTIONAL_UNITS:
        errs.append("Unidad funcional no válida (use «1 t dry», «1 t wet» o «1 h»).")
    if not float(pr.get("feed_kg_h", 0)) > 0:
        errs.append("La alimentación debe ser positiva.")
    if not 0 < float(pr.get("operating_h_y", 0)) <= 8760:
        errs.append("Las horas de operación deben estar entre 0 y 8760 h/año.")
    try:
        lo, hi = decision_bounds(cfg)
    except (KeyError, TypeError, ValueError, IndexError):
        return errs + ["Los rangos de las variables de decisión están incompletos."], warns
    for name, a, b in zip(model.DECISION_NAMES, lo, hi):
        if a > b:
            errs.append(f"Rango invertido en {name}: mínimo {a:g} > máximo {b:g}.")
    if lo[0] < 100 or hi[0] > 300:
        errs.append("La temperatura HTC debe estar entre 100 y 300 °C.")
    if float(cfg["lca"].get("transport_km", 0)) < 0:
        errs.append("La distancia de transporte no puede ser negativa.")
    if not errs:
        p_margin = float((cfg.get('params') or {}).get('p_margin', catalog.PARAMS['p_margin']['value']))
        p_hi = p_margin * float(model.p_sat(hi[0]))
        if p_hi > 50:
            errs.append(f"A {hi[0]:g} °C la presión es {p_hi:.1f} bar (> 50 bar). Reduzca la temperatura máxima "
                        "(≲ 255 °C).")
        if lo[2] < 3:
            warns.append("Con razón agua/biomasa < 3 la suspensión supera 25 % de sólidos (restricción activa).")
        if lo[3] < 0 or hi[3] >= 1 or lo[4] < 0 or hi[4] > 0.95:
            errs.append("ε debe estar en [0, 1) y la recirculación en [0, 0.95].")
        if lo[5] <= 0 or hi[5] > 0.99:
            errs.append("La eficiencia de tratamiento del efluente debe estar en (0, 0.99].")
        if lo[1] <= 0:
            errs.append("El tiempo de residencia debe ser positivo.")
    if not errs:
        pe = model.build_params(cfg)
        fr = [float(pe[k]) for k in ("f_acids", "f_furans", "f_phenolics")]
        if min(fr) < 0 or abs(sum(fr) - 1.0) > 1e-6:
            errs.append(f"La especiación de los orgánicos residuales debe sumar 1 (f_acids + f_furans + f_phenolics = "
                        f"{sum(fr):.4g}) y ser no negativa.")
    op = cfg["optimization"]
    if op.get("objective2") not in ("GWP", "ECOTOX"):
        errs.append("El segundo objetivo debe ser GWP o ECOTOX.")
    if int(op.get("pop", 0)) < 8 or int(op.get("gens", 0)) < 1:
        errs.append("Use una población ≥ 8 y al menos 1 generación.")
    if not 0 <= float(op.get("topsis_w_lcc", 0.5)) <= 1:
        errs.append("El peso del LCC en TOPSIS debe estar entre 0 y 1.")
    if int(cfg["uncertainty"].get("n_mc", 0)) < 50:
        errs.append("Use al menos 50 simulaciones Monte Carlo.")
    if not errs:
        p = model.build_params(cfg)
        xmid = ((lo + hi) / 2.0)[None, :]
        res = model.evaluate(xmid, p)
        bal = model.check_balances(res)
        if not bal["closed"]:
            warns.append("Caso base (punto medio de los rangos) con balances o restricciones incumplidos: "
                         + " ".join(bal["messages"]))
    return errs, warns


def _unverified_warnings(cfg):
    items = unverified_items(cfg)
    out = []
    by = {}
    for kind, key, label, src in items:
        by.setdefault(kind, []).append((key, label, src))
    names = {"residuo": "el residuo", "red": "la matriz eléctrica", "TRACI": "factores TRACI de primer plano",
             "segundo plano": "factores de segundo plano", "parámetro": "coeficientes del modelo"}
    for kind, lst in by.items():
        keys = ", ".join(k for k, _, _ in lst)
        out.append(f"Se usan {len(lst)} valores con verified = false en {names[kind]} (indicativos; verifique "
                   f"antes de publicar): {keys}.")
    return out, items


# ---------------------------------------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------------------------------------
def active_bounds(X, lo, hi, frac=0.9, tol=0.01):
    """Variables con > 90 % de las soluciones del frente a < 1 % del rango de un límite."""
    out = []
    for j, name in enumerate(model.DECISION_NAMES):
        span = hi[j] - lo[j]
        if span <= 0:
            continue
        f_lo = float(np.mean(X[:, j] <= lo[j] + tol * span))
        f_hi = float(np.mean(X[:, j] >= hi[j] - tol * span))
        if f_lo > frac:
            out.append({"variable": name, "side": "lower", "bound": float(lo[j]), "fraction": f_lo})
        elif f_hi > frac:
            out.append({"variable": name, "side": "upper", "bound": float(hi[j]), "fraction": f_hi})
    return out


def degeneracy(F, rho_min_pts=5, rel_tol=0.02, F_space=None):
    """Detecta un frente degenerado: < 5 soluciones distintas o rango relativo de f1 o f2 < 2 %.

    El ρ de Spearman entre f1 y f2 se calcula sobre ``F_space`` (una muestra de diseños factibles del espacio de
    decisión), no sobre el frente: en un frente de Pareto de dos objetivos ρ = −1 por construcción y no informa
    del grado de conflicto. ρ > 0 en el espacio de diseño indica objetivos alineados (sin conflicto)."""
    from scipy.stats import spearmanr
    F = np.asarray(F, float)
    sc = np.maximum(np.abs(F).max(axis=0), 1e-300)
    n_distinct = len({tuple(np.round(r / sc, 9)) for r in F})
    rng_rel = [float((F[:, k].max() - F[:, k].min()) / sc[k]) for k in range(2)]
    rho = None
    S = np.asarray(F_space, float) if F_space is not None else F
    if len(S) > 2 and np.ptp(S[:, 0]) > 0 and np.ptp(S[:, 1]) > 0:
        rho = float(spearmanr(S[:, 0], S[:, 1])[0])
    flag = bool(n_distinct < rho_min_pts or min(rng_rel) < rel_tol)
    return {"degenerate": flag, "n_distinct": int(n_distinct), "range_rel_f1": rng_rel[0],
            "range_rel_f2": rng_rel[1], "spearman_f1_f2": rho}


def monte_carlo_at(cfg, p, xc, obj2):
    """Monte Carlo (triangulares) en el punto de decisión `xc` y sensibilidad de Spearman. Determinista:
    la semilla es optimization.seed + 1 (PCG64 de numpy, independiente de la plataforma)."""
    unc = cfg["uncertainty"]
    n_mc = int(unc["n_mc"])
    seed = int(cfg["optimization"]["seed"])
    unc_names = [k for k, v in catalog.PARAMS.items() if v["uncertain"]]
    user_pm = unc.get("pm") or {}
    dpm = float(unc.get("default_pm", 0.15))
    pm = {k: float(user_pm.get(k, catalog.PARAMS[k]["pm"] if catalog.PARAMS[k]["pm"] is not None else dpm))
          for k in unc_names}
    base = {k: float(p[k]) for k in unc_names}
    samples = uncertainty.sample_triangular(base, pm, n_mc, seed=seed + 1)
    # especiación: se muestrean f_furans y f_phenolics; f_acids = 1 − el resto (debe ser >= 0)
    if np.any(1.0 - samples["f_furans"] - samples["f_phenolics"] < 0):
        raise ValueError("La especiación muestreada da f_acids < 0; reduzca f_furans o f_phenolics.")
    Xrep = np.repeat(np.asarray(xc, float)[None, :], n_mc, axis=0)
    last = {}

    def mc_func(s):
        pp = dict(p)
        pp.update(s)
        pp["f_acids"] = 1.0 - s["f_furans"] - s["f_phenolics"]
        Rv = model.evaluate(Xrep, pp)
        last["R"] = Rv
        return {k: Rv[k] for k in ["LCC"] + catalog.CATEGORIES + ["Y_daf", "EY"]}

    stats, outputs = uncertainty.monte_carlo(mc_func, samples, n_mc, return_samples=True)
    infeas = np.zeros(n_mc, bool)
    for v in last["R"]["cons"].values():
        infeas |= v > 1e-9
    sens = uncertainty.spearman_sensitivity(samples, {"LCC": outputs["LCC"], obj2: outputs[obj2]})
    return {"stats": stats, "outputs": outputs, "samples": samples, "unc_names": unc_names, "pm": pm,
            "infeasible_frac": float(infeas.mean()), "sens": sens, "seed": seed + 1}


def _pt(Rv, i):
    """Escalares de un punto i de un resultado de evaluate."""
    out = {k: float(Rv[k][i]) for k in OUT_KEYS if k in Rv}
    out["LCC_h"] = float(Rv["cost_total_USD_h"][i])
    out["GWP_h"] = float(Rv["impact_total"]["GWP"][i])
    return out


def _stage(Rv, i):
    return {c: {s: float(Rv["impact_FU"][c][s][i]) for s in catalog.STAGES} for c in catalog.CATEGORIES}


def _cost(Rv, i):
    return {k: float(v[i]) for k, v in Rv["cost_FU"].items()}


def _jsonable(o):
    if isinstance(o, dict):
        return {str(k): _jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_jsonable(v) for v in o]
    if isinstance(o, np.ndarray):
        return _jsonable(o.tolist())
    if isinstance(o, (np.floating, float)):
        return float(o) if np.isfinite(o) else None
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, np.bool_):
        return bool(o)
    return o


# ---------------------------------------------------------------------------------------------------------
class Session:
    """Sesión de análisis: mantiene el último resultado para figuras, borrador y paquete."""

    def __init__(self):
        self.R = None
        self.summary = None

    # -------------------------------------------------------------------------------------------- catálogo
    def catalog(self):
        return catalog.catalog_json(__version__)

    # -------------------------------------------------------------------------------------------- validar
    def validate(self, cfg):
        try:
            cfg = merge_config(cfg)
            errs, warns = validate_config(cfg)
            uw, _ = _unverified_warnings(cfg)
            warns = warns + uw
        except Exception as ex:  # noqa: BLE001 - se devuelve al usuario, no se propaga
            return {"ok": False, "errors": [f"Configuración no válida: {ex}"], "warnings": []}
        return {"ok": not errs, "errors": errs, "warnings": warns}

    # -------------------------------------------------------------------------------------------- análisis
    def run(self, cfg, progress=None):
        prog = progress or (lambda p, m: None)
        cfg = merge_config(cfg)
        errs, warns = validate_config(cfg)
        if errs:
            raise ValueError("La configuración no es válida: " + " ".join(errs))
        uw, unverified = _unverified_warnings(cfg)
        warnings = list(warns) + uw
        p = model.build_params(cfg)
        lo, hi = decision_bounds(cfg)
        obj2 = cfg["optimization"]["objective2"]
        fu = cfg["process"]["functional_unit"]
        opt, unc = cfg["optimization"], cfg["uncertainty"]
        seed = int(opt["seed"])

        # 1. caso base y validador
        prog(0.02, "Caso base y validador físico…")
        x_base = (lo + hi) / 2.0
        Rb = model.evaluate(x_base[None, :], p)
        bal_base = model.check_balances(Rb)

        # 2. NSGA-II
        def func(X):
            Rv = model.evaluate(X, p)
            return np.column_stack([Rv["LCC"], Rv[obj2]])

        def cons(X):
            return model.constraints(X, p)

        n_seeds = int(opt.get("convergence_seeds", 3))
        span_prog = 0.60 / (1 + n_seeds)
        ns = optimizer.nsga2(func, lo, hi, pop=int(opt["pop"]), gens=int(opt["gens"]), seed=seed,
                             constraints=cons, progress=lambda f, m: prog(0.05 + span_prog * f, m))
        if ns["n_feasible_front"] == 0:
            raise ValueError("NSGA-II no encontró soluciones factibles. " + " ".join(bal_base["messages"])
                             + " Amplíe los rangos o revise los parámetros del residuo.")
        Xf, Ff = ns["X"], ns["F"]

        # 3. validador sobre todo el frente
        prog(0.66, "Validando balances en el frente de Pareto…")
        Rf = model.evaluate(Xf, p)
        bal_front = model.check_balances(Rf)
        if not bal_front["closed"]:
            warnings.append("El frente de Pareto incumple el validador físico: " + " ".join(bal_front["messages"]))

        # convergencia: semillas adicionales (seed+1..seed+k); HV con una referencia común a todas las corridas
        fronts = [Ff]
        for k in range(1, n_seeds + 1):
            nk = optimizer.nsga2(func, lo, hi, pop=int(opt["pop"]), gens=int(opt["gens"]), seed=seed + k,
                                 constraints=cons,
                                 progress=lambda f, m, k=k: prog(0.05 + span_prog * (k + f), f"Semilla extra {k}: {m}"))
            fronts.append(nk["F"])
        allF = np.vstack(fronts)
        ref_c = allF.max(axis=0) + 0.1 * (allF.max(axis=0) - allF.min(axis=0)) + 1e-12
        hvs = [optimizer.hypervolume_2d(f_, ref_c) for f_ in fronts]
        conv = {"seeds": [seed + k for k in range(n_seeds + 1)], "hv": hvs, "hv_ref": ref_c,
                "hv_rel_variation": float((max(hvs) - min(hvs)) / np.mean(hvs)) if np.mean(hvs) > 0 else None}
        abnd = active_bounds(Xf, lo, hi)
        # muestra uniforme del espacio de decisión (semilla derivada) para medir el conflicto entre objetivos
        Xs = lo + (hi - lo) * np.random.default_rng(seed + 1).random((2000, len(lo)))
        feas = cons(Xs) <= 0
        deg = degeneracy(Ff, F_space=func(Xs[feas]) if feas.sum() > 2 else None)
        deg["n_space_samples"] = int(feas.sum())
        if deg["degenerate"]:
            warnings.append(
                f"Frente de Pareto degenerado: {deg['n_distinct']} soluciones distintas y rango relativo de "
                f"{100 * deg['range_rel_f1']:.2g} % en LCC y {100 * deg['range_rel_f2']:.2g} % en {obj2}. En el "
                "dominio explorado los objetivos no están en conflicto significativo; el compromiso TOPSIS no "
                "representa un intercambio real.")
        # 4. TOPSIS
        w = opt["topsis_weights"]
        idx, closeness = optimizer.topsis(Ff, w)
        i1, i2 = int(np.argmin(Ff[:, 0])), int(np.argmin(Ff[:, 1]))
        xc = Xf[idx]
        Rc = model.evaluate(xc[None, :], p)
        bal_c = model.check_balances(Rc)
        ref = Ff.max(axis=0) + 0.1 * (Ff.max(axis=0) - Ff.min(axis=0)) + 1e-12
        hv = optimizer.hypervolume_2d(Ff, ref)

        # 5. Monte Carlo en el compromiso
        prog(0.70, "Monte Carlo en la solución de compromiso…")
        n_mc = int(unc["n_mc"])
        mcr = monte_carlo_at(cfg, p, xc, obj2)
        mc_stats, mc_out, samples = mcr["stats"], mcr["outputs"], mcr["samples"]
        unc_names, pm, infeas_frac = mcr["unc_names"], mcr["pm"], mcr["infeasible_frac"]
        if infeas_frac > 0.05:
            warnings.append(f"{100 * infeas_frac:.1f} % de las simulaciones Monte Carlo incumplen restricciones "
                            "físicas en el compromiso; interprete el intervalo de incertidumbre con cautela.")
        prog(0.88, "Sensibilidad de Spearman…")
        sens = mcr["sens"]

        # 6. ensamblado
        prog(0.92, "Ensamblando resultados…")
        R = {
            "version": __version__, "cfg": cfg, "p": p, "fu": fu, "obj2": obj2,
            "feedstock": {"id": cfg["feedstock"]["id"], **{k: v for k, v in catalog.get_feedstock(
                cfg["feedstock"]["id"]).items() if k in ("name", "name_en", "source")},
                "props": effective_feedstock_props(cfg),
                "HHV_used_MJ_kg": float(np.asarray(model.characterize(p)["HHV_db"])),
                "HHV_given": bool(model.characterize(p)["HHV_given"])},
            "grid": {"id": cfg["lca"]["grid"], "name": catalog.get_grid(cfg["lca"]["grid"])["name"],
                     "source": catalog.get_grid(cfg["lca"]["grid"])["source"]},
            "lo": lo, "hi": hi,
            "base": {"x": x_base, "out": _pt(Rb, 0), "stage_FU": _stage(Rb, 0), "cost_FU": _cost(Rb, 0)},
            "balance": {"base": bal_base, "front": bal_front, "compromise": bal_c},
            "front": {"X": Xf, "F": Ff, "closeness": closeness, "idx": int(idx), "idx_min_f1": i1,
                      "idx_min_f2": i2, "out": {k: Rf[k] for k in OUT_KEYS if k in Rf}},
            "comp": {"x": xc, "out": _pt(Rc, 0), "stage_FU": _stage(Rc, 0), "cost_FU": _cost(Rc, 0),
                     "capex_USD": {k: float(v[0]) for k, v in Rc["capex_USD"].items()},
                     "foreground_kg_h": {k: float(np.asarray(v)[0]) for k, v in Rc["foreground_kg_h"].items()},
                     "streams": {k: float(Rc[k][0]) for k in (
                         "F_wet_kg_h", "m_ds_kg_h", "W_kg_h", "W_mu_kg_h", "W_eff_kg_h", "m_evap_kg_h",
                         "m_org_char_kg_h", "E_char_MJ_h", "Q_htc_MJ_h", "Q_dry_MJ_h", "Q_steam_MJ_h",
                         "Q_ext_MJ_h", "Q_exp_MJ_h", "W_el_kWh_h", "DOC_kg_h", "COD_gen_kg_h", "ash_out_kg_h",
                         "mass_in_kg_h", "mass_out_kg_h", "energy_in_MJ_h", "energy_out_MJ_h")}},
            "nsga": {"evaluations": ns["evaluations"], "pop": int(opt["pop"]) + int(opt["pop"]) % 2,
                     "gens": int(opt["gens"]), "n_feasible_front": ns["n_feasible_front"], "hv": hv,
                     "hv_ref": ref, "history": ns["history"]},
            "mc": {"n": n_mc, "stats": mc_stats, "unc_names": unc_names, "pm": pm, "infeasible_frac": infeas_frac,
                   "seed": seed + 1},
            "sens": sens, "unverified": unverified, "degeneracy": deg, "convergence": conv,
            "active_bounds": abnd,
        }
        sens_unv = []        # dependencia del resultado de parámetros no verificados (|ρ| alto)
        for out_ in ("LCC", obj2):
            s_ = sens[out_]
            for k_ in s_.abs().sort_values(ascending=False).index[:3]:
                if k_ in catalog.PARAMS and not catalog.PARAMS[k_]["verified"] and abs(s_[k_]) >= 0.3:
                    sens_unv.append({"parameter": k_, "output": out_, "rho": float(s_[k_])})
        R["sens_unverified"] = sens_unv
        if sens_unv:
            warnings.append("Resultados sensibles a parámetros con verified = false (|ρ| ≥ 0.3 entre los 3 "
                            "primeros): " + "; ".join(f"{d['parameter']} → {d['output']} (ρ = {d['rho']:.2f})"
                                                      for d in sens_unv) + ". Verifique estas fuentes primero.")
        if abnd:
            warnings.append("Variables en el límite de su rango en > 90 % del frente: " + ", ".join(
                f"{d['variable']} ({'mínimo' if d['side'] == 'lower' else 'máximo'} {d['bound']:g})"
                for d in abnd) + ". El óptimo puede depender del rango elegido; amplíelo para comprobarlo.")
        if conv["hv_rel_variation"] is not None and conv["hv_rel_variation"] > 0.02:
            warnings.append(f"El hipervolumen varía {100 * conv['hv_rel_variation']:.2g} % entre semillas (> 2 %): "
                            "el frente aproximado puede no haber convergido; aumente población o generaciones.")
        R["plot"] = {"F": Ff, "idx": int(idx), "mc": mc_stats, "obj2": obj2, "fu": fu,
                     "stage_FU": R["comp"]["stage_FU"], "sens": sens}
        R["warnings"] = warnings
        self.R = R
        prog(0.95, "Resumen…")
        from . import report  # importación tardía: report importa pipeline.unverified_items
        R["tables"] = report.make_tables(R)
        R["text"] = report.narrative_text(R)
        self.summary = self._summary(R)
        prog(1.0, "Análisis terminado")
        return self.summary

    # -------------------------------------------------------------------------------------------- resumen
    def _summary(self, R):
        fu_s = plotting.fu_label(R["fu"])
        mc, c, obj2 = R["mc"]["stats"], R["comp"]["out"], R["obj2"]
        info = catalog.CATEGORY_INFO[obj2]

        def kpi(label, val, unit, key=None):
            d = {"label": label, "value": val, "unit": unit}
            if key and key in mc:
                d["ci95"] = [mc[key]["p2_5"], mc[key]["p97_5"]]
            return d
        kpis = [
            kpi("LCC del compromiso (TOPSIS)", c["LCC"], f"USD/{fu_s}", "LCC"),
            kpi(f"{info['label']} del compromiso", c[obj2], f"{info['unit']}/{fu_s}", obj2),
            kpi("Rendimiento de hidrochar (daf)", c["Y_daf"], "kg/kg", "Y_daf"),
            kpi("Rendimiento energético", c["EY"], "-", "EY"),
            kpi("Soluciones en el frente de Pareto", len(R["front"]["F"]), "-"),
            kpi("Hipervolumen (ref. = máx + 0.1·rango)", R["nsga"]["hv"], "-"),
            kpi("Temperatura HTC del compromiso", float(R["comp"]["x"][0]), "°C"),
            kpi("Costo horario del compromiso", c["LCC_h"], "USD/h"),
            kpi("GWP horario del compromiso", c["GWP_h"], "kg CO2-eq/h"),
        ]
        bal = R["balance"]["front"]
        return _jsonable({
            "kpis": kpis,
            "balance": {"closed": bal["closed"] and R["balance"]["base"]["closed"],
                        "mass_error_pct": max(bal["mass_error_pct"], R["balance"]["base"]["mass_error_pct"]),
                        "energy_error_pct": max(bal["energy_error_pct"], R["balance"]["base"]["energy_error_pct"]),
                        "messages": bal["messages"] + R["balance"]["base"]["messages"]},
            "tables": R["tables"], "text": R["text"], "warnings": R["warnings"],
        })

    # -------------------------------------------------------------------------------------------- salidas
    def _need(self):
        if self.R is None:
            raise RuntimeError("Ejecute primero el análisis (run).")

    def figures(self, dpi=None):
        """{nombre: bytes PNG}."""
        self._need()
        dpi = int(dpi or self.R["cfg"]["meta"].get("dpi", 300))
        return plotting.render_all(self.R["plot"], dpi=dpi, fmt="png")

    def figures_svg(self):
        self._need()
        return plotting.render_all(self.R["plot"], fmt="svg")

    def report_docx(self):
        self._need()
        from . import report
        return report.build_docx(self.R)

    def zip_package(self):
        self._need()
        from . import export
        return export.build_zip(self.R)

    def results(self):
        """Resultados numéricos serializables (results.json): lo que reproduce_analysis.py verifica."""
        self._need()
        R = self.R
        sens = R["sens"]
        return _jsonable({
            "circula_version": R["version"],
            "functional_unit": R["fu"], "objective2": R["obj2"],
            "base_case": {"x": R["base"]["x"], "out": R["base"]["out"], "stage_FU": R["base"]["stage_FU"],
                          "cost_FU": R["base"]["cost_FU"]},
            "balance": R["balance"],
            "pareto": {"X": R["front"]["X"], "F": R["front"]["F"], "closeness": R["front"]["closeness"],
                       "idx_compromise": R["front"]["idx"], "idx_min_f1": R["front"]["idx_min_f1"],
                       "idx_min_f2": R["front"]["idx_min_f2"]},
            "compromise": {"x": R["comp"]["x"], "out": R["comp"]["out"], "stage_FU": R["comp"]["stage_FU"],
                           "cost_FU": R["comp"]["cost_FU"], "capex_USD": R["comp"]["capex_USD"]},
            "degeneracy": R["degeneracy"], "convergence": R["convergence"], "active_bounds": R["active_bounds"],
            "nsga2": {k: R["nsga"][k] for k in ("evaluations", "pop", "gens", "n_feasible_front", "hv")},
            "monte_carlo": {"n": R["mc"]["n"], "infeasible_frac": R["mc"]["infeasible_frac"],
                            "stats": R["mc"]["stats"]},
            "spearman": {"parameters": list(sens.index), "outputs": list(sens.columns),
                         "rho": sens.values},
        })

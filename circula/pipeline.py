"""Pipeline de CIRCULA: `Session` es la API única para el worker (Pyodide), la CLI y reproduce_analysis.py.

Flujo de `run()`: caso base (punto medio de los rangos) -> validador físico -> NSGA-II con restricciones ->
validador sobre todo el frente -> TOPSIS -> Monte Carlo en el compromiso -> Spearman -> figuras -> resumen JSON.
Toda la aleatoriedad usa numpy.random.default_rng(semilla): misma configuración, mismos números.
"""
from __future__ import annotations

import copy
import json

import numpy as np

from . import __version__, cases, catalog, diagnostics, model, optimizer, plotting, uncertainty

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


def _migrate_labor(user_cfg):
    """Configuraciones anteriores a la 0.4: `lcca.labor_USD_y` (total) pasa a trabajadores × costo por trabajador,
    con el número de trabajadores por defecto, de modo que el total no cambia."""
    lc = user_cfg.get("lcca") or {}
    if "labor_USD_y" not in lc:
        return user_cfg
    user_cfg = copy.deepcopy(user_cfg)
    lc = user_cfg["lcca"]
    total = lc.pop("labor_USD_y")
    if total is not None and "labor_USD_worker_y" not in lc:
        n = float(lc.get("labor_workers") or catalog.PARAMS["labor_workers"]["value"])
        lc.setdefault("labor_workers", n)
        lc["labor_USD_worker_y"] = float(total) / n
    return user_cfg


def _migrate_feed_basis(user_cfg):
    """Configuraciones guardadas con config_version 1: su caudal era siempre tal como se recibe (base húmeda). Sin
    config_version (uso directo desde Python) rige el valor por defecto de catalog.DEFAULTS."""
    pr = user_cfg.get("process") or {}
    v = user_cfg.get("config_version")
    if v is not None and int(v) < 2 and "feed_basis" not in pr:
        user_cfg = copy.deepcopy(user_cfg)
        user_cfg.setdefault("process", {})["feed_basis"] = "wet"
    return user_cfg


def merge_config(user_cfg=None):
    """Completa la configuración del usuario con `catalog.DEFAULTS` y deriva los pesos de TOPSIS."""
    user_cfg = user_cfg or {}
    user_cfg = _migrate_labor(user_cfg)
    user_cfg = _migrate_feed_basis(user_cfg)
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
    # ubicación: su red y sus precios con fuente, salvo que el usuario los haya fijado
    loc = catalog.LOCATIONS.get(cfg.get("location") or "")
    if loc:
        if loc["grid"] and "grid" not in (user_cfg.get("lca") or {}):
            cfg["lca"]["grid"] = loc["grid"]
        for name, pr in loc["prices"].items():
            sec, key = catalog.CONFIG_PATHS[name].split(".", 1)
            if key not in (user_cfg.get(sec) or {}):
                cfg[sec][key] = pr["value"]
    # los overrides vacíos (null) no pisan el catálogo
    for key in ("overrides",):
        cfg["feedstock"][key] = {k: v for k, v in (cfg["feedstock"].get(key) or {}).items() if v is not None}
    cfg["lca"]["grid_overrides"] = {k: v for k, v in (cfg["lca"].get("grid_overrides") or {}).items()
                                    if v is not None}
    if cfg.get("case_id"):
        cfg["case_modified"] = bool(cfg.get("case_modified", False))
    else:
        cfg.pop("case_id", None)
        cfg.pop("case_modified", None)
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
        if "verified_props" in fs:     # verificación por propiedad: solo se señalan las pendientes
            for prop in fs["props"]:
                if prop in fs["verified_props"]:
                    continue
                if fs["props"][prop] is not None:
                    items.append(("residuo", f"{cfg['feedstock']['id']}.{prop}", f"{fs['name']}: {prop}",
                                  fs["source"]))
                elif prop == "HHV_MJ_kg":    # HHV estimado con Channiwala y Parikh: también se señala
                    items.append(("residuo", f"{cfg['feedstock']['id']}.{prop}",
                                  f"{fs['name']}: {prop} (estimado con Channiwala y Parikh)", fs["source"]))
        else:
            items.append(("residuo", cfg["feedstock"]["id"], fs["name"], fs["source"]))
    gid = cfg["lca"]["grid"]
    gr = catalog.get_grid(gid)
    verified_props = (catalog.GRID_VERIFIED_PROPS.get(gid, []) +
                      catalog.GRID_CALCULATED_PROPS.get(gid, []))   # las calculadas con datos publicados no son pendientes
    for prop in gr["props"]:
        if prop not in verified_props and not gr.get("verified", False):
            items.append(("red", f"{gid}.{prop}", f"{gr['name']}: {prop}", gr["source"]))
    for cat, info in catalog.TRACI.items():
        for sub, ok in info["verified"].items():
            if not ok:
                items.append(("TRACI", f"{cat}.{sub}", f"TRACI {cat}: {sub}", info["source"]))
    for k, b in catalog.BACKGROUND.items():
        if not b["verified"] and set(catalog.CATEGORIES) - set(b.get("calculated_cats") or []):
            lit = b.get("literature_cats") or []
            calc = b.get("calculated_cats") or []
            lab = b["label"] + (f" (sin {', '.join(lit)}, de literatura)" if lit else "") + (
                f" (sin {', '.join(calc)}, calculados con datos publicados)" if calc else "")
            items.append(("segundo plano", k, lab, b["source"]))
    fs_own = {k for k, v in effective_feedstock_props(cfg).items() if k in catalog.PARAMS and v not in (None, "")}
    for k, pr in catalog.PARAMS.items():
        if k in fs_own:            # el residuo trae su propio valor (con fuente): el general no se usa
            continue
        path = catalog.CONFIG_PATHS.get(k, f"params.{k}")
        src, st = catalog.param_origin(k, effective_value(cfg, path) if "." in path else None, cfg.get("location"))
        if st == "indicative":     # los calibrados o de literatura tienen respaldo y no se señalan aquí
            items.append(("parámetro", k, pr["label"], src))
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
    if (cfg.get("location") or "") not in ("", *catalog.LOCATIONS):
        errs.append(f"Ubicación desconocida: «{cfg['location']}». Opciones: {', '.join(catalog.LOCATIONS)}.")
    if cfg.get("case_id") and cfg["case_id"] not in cases.CASES:
        errs.append(f"Caso de validación desconocido: «{cfg['case_id']}». Opciones: {', '.join(cases.CASES)}.")
    pr = cfg["process"]
    if cfg["process"].get("functional_unit") not in catalog.FUNCTIONAL_UNITS:
        errs.append("Unidad funcional no válida (use «1 t dry», «1 t wet» o «1 h»).")
    if (cfg["process"].get("fixed") or {}).get("heat_integration", "internal") not in ("internal", "none"):
        errs.append("La integración del calor debe ser «internal» o «none».")
    if not float(pr.get("feed_kg_h", 0)) > 0:
        errs.append("La alimentación debe ser positiva.")
    if pr.get("feed_basis", "wet") not in ("dry", "wet"):
        errs.append("La base del caudal debe ser «dry» (sólidos secos) o «wet» (tal como se recibe).")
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
    if float(cfg["lca"].get("tortuosity", 1.0)) < 1.0:
        errs.append("La tortuosidad de la red vial debe ser ≥ 1.")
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
        if lo[5] < 0 or hi[5] > 0.99:
            errs.append("La eficiencia de tratamiento del efluente debe estar en [0, 0.99] (0 = efluente sin tratar).")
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
# Casos de validación (circula/cases.py)
# ---------------------------------------------------------------------------------------------------------
_OPEX_ITEMS = ("transport", "water", "electricity", "external_heat")   # lo que el artículo de referencia costea


# salidas escalares adicionales (por hora o intensivas) que los casos pueden comparar (circula/cases.py)
_EXTRA_OUTPUTS = ("F_wet_kg_h", "Y_db", "ED", "ED_db", "HHV_char_db_MJ_kg", "COD_conc_mg_L", "N_conc_mg_L", "DOC_C_conc_mg_L",
                  "Q_htc_MJ_h", "Q_dry_MJ_h", "Q_ext_MJ_h", "W_el_htc_kWh_h", "W_el_kWh_h")
_DERIVED_OUTPUTS = ("cake_moisture_pct", "Q_htcdry_MJ_h")


def point_outputs(Rv, i=0):
    """Métricas por hora de un punto de un resultado de `model.evaluate`, con el vocabulario de
    ``reported[].circula_output`` (circula/cases.py). Salen de las mismas variables que el resto de resultados."""
    out = {"LCC_h": float(Rv["cost_total_USD_h"][i]),
           "OPEX_equiv_h": float(sum(Rv["cost_h"][k][i] for k in _OPEX_ITEMS))}
    for k in _EXTRA_OUTPUTS:
        out[k] = float(Rv[k][i])
    out["cake_moisture_pct"] = 100.0 * float(Rv["cake_moisture"][i])
    out["Q_htcdry_MJ_h"] = float(Rv["Q_htc_MJ_h"][i] + Rv["Q_dry_MJ_h"][i])
    for c in catalog.CATEGORIES:
        out[f"{c}_h"] = float(Rv["impact_total"][c][i])
        for s in catalog.STAGES:
            out[f"{c}_h@{s}"] = float(Rv["impact_h"][c][s][i])
    return out


def point_outputs_keys():
    """Todas las claves válidas de ``circula_output``."""
    keys = ["LCC_h", "OPEX_equiv_h"] + list(_EXTRA_OUTPUTS) + list(_DERIVED_OUTPUTS)
    for c in catalog.CATEGORIES:
        keys += [f"{c}_h"] + [f"{c}_h@{s}" for s in catalog.STAGES]
    return keys


def effective_value(cfg, key):
    """Valor efectivo de una clave de configuración (con el residuo, la red y los parámetros completados)."""
    v = cfg
    for k in key.split("."):
        v = v.get(k) if isinstance(v, dict) else None
        if v is None:
            break
    if v is None and key.startswith("feedstock.overrides."):
        v = effective_feedstock_props(cfg).get(key.split(".", 2)[2])
    if v is None and key.startswith("lca.grid_overrides."):
        g = dict(catalog.get_grid(cfg["lca"]["grid"])["props"])
        g.update(cfg["lca"].get("grid_overrides") or {})
        v = g.get(key.split(".", 2)[2])
    if v is None and key.startswith("params."):
        v = (catalog.PARAMS.get(key.split(".", 1)[1]) or {}).get("value")
    return v


def case_public(case_id):
    """Caso en el formato de ``catalog()['cases']``: con su configuración y el valor efectivo de cada parámetro."""
    case = copy.deepcopy(cases.get_case(case_id))
    eff = merge_config(case["config"])
    inv = {v: k for k, v in catalog.CONFIG_PATHS.items()}
    for pv in case["provenance"]:
        pv["value"] = _jsonable(effective_value(eff, pv["key"]))
        name = inv.get(pv["key"]) or (pv["key"].split(".", 1)[1] if pv["key"].startswith("params.") else None)
        if name in catalog.PARAMS and catalog.PARAMS[name]["status"] in ("calibrated", "literature"):
            pv["param_status"] = catalog.PARAMS[name]["status"]
    case["id"] = case_id
    return case


def check_case(case_id):
    """Errores de un caso (lista vacía si es válido): campos obligatorios, configuración y claves de salida."""
    errs = []
    case = cases.CASES.get(case_id)
    if case is None:
        return [f"Caso desconocido: {case_id}"]
    for f in cases.REQUIRED_FIELDS:
        if f not in case or case[f] in (None, "", [], {}):
            errs.append(f"{case_id}: falta el campo obligatorio «{f}».")
    if errs:
        return errs
    if not isinstance(case["tolerance"], (int, float)) or case["tolerance"] <= 1:
        errs.append(f"{case_id}: tolerance debe ser un factor > 1.")
    if not isinstance(case["verified"], bool):
        errs.append(f"{case_id}: verified debe ser booleano.")
    if not 20 <= len(case["description"]) <= 900:
        errs.append(f"{case_id}: description debe tener 2-3 frases.")
    keys = set(point_outputs_keys())
    seen = set()
    for r in case["reported"]:
        miss = [f for f in cases.REQUIRED_REPORTED if f not in r or r[f] in (None, "")]
        if miss:
            errs.append(f"{case_id}: reported {r.get('key')} sin {', '.join(miss)}.")
            continue
        if r["key"] in seen:
            errs.append(f"{case_id}: reported.key repetido: {r['key']}.")
        seen.add(r["key"])
        if r["circula_output"] not in keys:
            errs.append(f"{case_id}: circula_output desconocido en {r['key']}: {r['circula_output']}.")
        if r["point"] not in cases.POINTS:
            errs.append(f"{case_id}: point desconocido en {r['key']}: {r['point']}.")
        if not isinstance(r["value"], (int, float)) or isinstance(r["value"], bool):
            errs.append(f"{case_id}: value no numérico en {r['key']}.")
        kind = r.get("kind", "ratio")
        if kind not in cases.KINDS:
            errs.append(f"{case_id}: kind desconocido en {r['key']}: {kind}.")
        elif kind == "min_share":
            if r.get("denominator") not in keys:
                errs.append(f"{case_id}: min_share sin denominator válido en {r['key']}.")
            if not 0 < float(r["value"]) <= 1:
                errs.append(f"{case_id}: el umbral de min_share debe estar en (0, 1] en {r['key']}.")
        elif kind == "top_stage":
            st, am = r.get("stages") or [], r.get("among") or []
            if r.get("category") not in catalog.CATEGORIES or not st or not set(st) <= set(am) \
                    or not set(am) <= set(catalog.STAGES):
                errs.append(f"{case_id}: top_stage con category, stages o among no válidos en {r['key']}.")
        if r.get("per") not in (None, "kg_wet"):
            errs.append(f"{case_id}: per desconocido en {r['key']}: {r['per']}.")
    for pv in case["provenance"]:
        miss = [f for f in cases.REQUIRED_PROVENANCE if f not in pv]
        if miss:
            errs.append(f"{case_id}: provenance {pv.get('key')} sin {', '.join(miss)}.")
        elif pv["origin"] not in ("article", "assumption"):
            errs.append(f"{case_id}: provenance.origin no válido en {pv['key']}.")
        elif pv["origin"] == "article" and not pv.get("source"):
            errs.append(f"{case_id}: provenance {pv['key']} del artículo sin página o tabla (source).")
        elif pv["origin"] == "assumption" and not pv.get("note"):
            errs.append(f"{case_id}: provenance {pv['key']} es un supuesto sin note.")
    try:
        cfg = merge_config(cases.config_for(case_id))
        e, _ = validate_config(cfg)
        errs += [f"{case_id}: {x}" for x in e]
        for pv in case["provenance"]:
            if effective_value(cfg, pv["key"]) is None and pv["key"] != "feedstock.overrides.HHV_MJ_kg":
                errs.append(f"{case_id}: provenance.key sin valor en la configuración: {pv['key']}.")
    except Exception as ex:  # noqa: BLE001
        errs.append(f"{case_id}: la configuración no se puede evaluar ({ex}).")
    return errs


def _same(a, b, tol=1e-9):
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_same(a[k], b[k], tol) for k in a)
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(_same(x, y, tol) for x, y in zip(a, b))
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool) \
            and not isinstance(b, bool):
        return abs(a - b) <= tol * max(1.0, abs(a), abs(b))
    return a == b


def _model_view(cfg):
    """Parte de la configuración que cambia el modelo (sin semilla, tamaño de búsqueda, Monte Carlo ni metadatos)."""
    return {"feedstock": {"id": cfg["feedstock"]["id"], "props": effective_feedstock_props(cfg)},
            "process": cfg["process"],
            "lca": {"grid": cfg["lca"]["grid"], "transport_km": cfg["lca"]["transport_km"],
                    "tortuosity": cfg["lca"]["tortuosity"], "transport_roundtrip": cfg["lca"]["transport_roundtrip"],
                    "grid_props": {**catalog.get_grid(cfg["lca"]["grid"])["props"],
                                   **(cfg["lca"].get("grid_overrides") or {})}},
            "lcca": cfg["lcca"], "params": cfg.get("params") or {},
            "objective2": cfg["optimization"]["objective2"], "topsis_w_lcc": cfg["optimization"]["topsis_w_lcc"]}


def case_differs(cfg):
    """True si el modelo de `cfg` difiere del de su caso (red de seguridad frente a un `case_modified` omitido)."""
    case_cfg = merge_config(cases.config_for(cfg["case_id"]))
    return not _same(_model_view(cfg), _model_view(case_cfg))


def build_validation(cfg, points):
    """Tabla «CIRCULA frente al estudio publicado». `points`: {punto: point_outputs}."""
    case = cases.get_case(cfg["case_id"])
    tol = float(case["tolerance"])
    flagged = bool(cfg.get("case_modified"))
    auto = (not flagged) and case_differs(cfg)
    modified = flagged or auto
    rows = []
    for r in case["reported"]:
        kind = r.get("kind", "ratio")
        pt = points[r["point"]]
        pub = float(r["value"])
        rtol = float(r.get("tolerance", tol))
        detail = ""
        if kind == "min_share":              # la participación de una etapa debe superar el umbral publicado
            den = pt[r["denominator"]]
            circ = pt[r["circula_output"]] / den if den else None
            ratio = None
            ok = None if circ is None else bool(circ >= pub)
            detail = f"participación {circ:.4g} frente al umbral {pub:g}" if circ is not None else ""
        elif kind == "top_stage":            # cierta etapa (o grupo de etapas) debe ser la mayor
            cat = r["category"]
            vals = {s_: pt[f"{cat}_h@{s_}"] for s_ in r["among"]}
            grp = sum(vals[s_] for s_ in r["stages"])
            others = {s_: v for s_, v in vals.items() if s_ not in r["stages"]}
            circ = float(1 + sum(1 for v in others.values() if v > grp))
            tot = sum(max(v, 0.0) for v in vals.values())
            ratio = None
            ok = bool(circ == 1)
            top = max(others, key=others.get) if others else None
            detail = (f"{'+'.join(r['stages'])}: {100 * grp / tot:.1f} % de las etapas de proceso"
                      + (f"; la siguiente es {top} ({100 * others[top] / tot:.1f} %)" if top else "")) if tot > 0 else ""
        else:
            circ = pt[r["circula_output"]]
            if r.get("per") == "kg_wet":     # publicado por kg de residuo fresco; CIRCULA calcula por hora
                circ = circ / pt["F_wet_kg_h"]
            ratio = circ / pub if pub else None
            ok = None if ratio is None else bool(1.0 / rtol <= ratio <= rtol)
        within = None if (modified or ok is None) else ok
        rows.append({"key": r["key"], "label": r["label"], "circula": circ, "published": pub, "unit": r["unit"],
                     "basis": r["basis"], "ratio": ratio, "within": within, "equivalence": r["equivalence"],
                     "page": r["page"], "point": r["point"], "output": r["circula_output"], "kind": kind,
                     "detail": detail, "tolerance": rtol if kind == "ratio" else None,
                     "like_for_like": bool(r.get("like_for_like", True))})
    judged = [x for x in rows if x["within"] is not None]
    strict = [x for x in judged if x["like_for_like"]]
    if modified:
        msg = (f"Configuración basada en el caso {case['short']}, modificada por el usuario"
               + (" (la configuración difiere de la del caso)" if auto else "")
               + ": la comparación es solo informativa y no constituye una validación.")
    else:
        hier = any(x["kind"] != "ratio" for x in rows)
        msg = (f"CIRCULA cumple el criterio en {sum(x['within'] for x in strict)} de {len(strict)} "
               f"métricas comparables (y en {sum(x['within'] for x in judged)} de {len(judged)} contando las no "
               f"equivalentes) respecto de {case['short']}"
               + (f"; criterio: razón CIRCULA/publicado dentro de un factor {tol:g} en las métricas de magnitud y "
                  "cumplimiento del umbral o del orden de etapas en las de jerarquía." if hier else
                  f"; criterio: razón CIRCULA/publicado dentro de un factor {tol:g}."))
    return {"case_id": cfg["case_id"], "short": case["short"], "title": case["title"],
            "citation": case["citation"], "doi": case["doi"], "modified": modified,
            "status": "modified" if modified else "validation", "message": msg, "tolerance": tol,
            "verified": bool(case["verified"]), "rows": rows, "scope_notes": list(case["scope_notes"]),
            "n_within": sum(x["within"] for x in strict), "n_total": len(strict),
            "n_within_all": sum(x["within"] for x in judged), "n_total_all": len(judged)}


# ---------------------------------------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------------------------------------
def effective_decisions(X, R_eval):
    """Sustituye la razón agua/biomasa y la recirculación nominales por las efectivas del modelo."""
    X = np.array(X, dtype=float, copy=True)
    if "water_ratio_eff" in R_eval:
        X[:, 2] = np.asarray(R_eval["water_ratio_eff"], dtype=float)
        X[:, 4] = np.asarray(R_eval["water_recycle_eff"], dtype=float)
    return X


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
    F = np.asarray(F, float)
    sc = np.maximum(np.abs(F).max(axis=0), 1e-300)
    n_distinct = len({tuple(np.round(r / sc, 9)) for r in F})
    rng_rel = [float((F[:, k].max() - F[:, k].min()) / sc[k]) for k in range(2)]
    rho = None
    S = np.asarray(F_space, float) if F_space is not None else F
    if len(S) > 2 and np.ptp(S[:, 0]) > 0 and np.ptp(S[:, 1]) > 0:
        rho = uncertainty.spearman_rho(S[:, 0], S[:, 1])
    flag = bool(n_distinct < rho_min_pts or min(rng_rel) < rel_tol)
    return {"degenerate": flag, "n_distinct": int(n_distinct), "range_rel_f1": rng_rel[0],
            "range_rel_f2": rng_rel[1], "spearman_f1_f2": rho}


def objective_conflict(R_space, keys=("GWP", "ECOTOX")):
    """Conflicto de cada candidato a segundo objetivo con el LCC en una muestra de diseños factibles.

    Para cada clave: ρ de Spearman con el LCC en la muestra y ``degeneracy`` del conjunto no dominado
    (LCC, clave) de esa misma muestra. ρ > 0 y un frente degenerado indican que el candidato está alineado
    con el costo y no aporta un intercambio que optimizar."""
    lcc = np.asarray(R_space["LCC"], float)
    out = {}
    if len(lcc) < 3:
        return out
    for k in keys:
        F = np.column_stack([lcc, np.asarray(R_space[k], float)])
        o = np.lexsort((F[:, 1], F[:, 0]))
        best, idx = np.inf, []
        for i in o:
            if F[i, 1] < best:
                best = F[i, 1]
                idx.append(i)
        d = degeneracy(F[idx], F_space=F)
        out[k] = {"spearman_lcc": d["spearman_f1_f2"], "n_nondominated": d["n_distinct"],
                  "range_rel_lcc": d["range_rel_f1"], "range_rel_obj": d["range_rel_f2"],
                  "degenerate": d["degenerate"], "n_samples": int(len(lcc))}
    return out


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
    # amplitud propia del residuo (p. ej. el y∞ del cacao, 0.47-0.67 según la retención de cenizas) mientras el
    # valor sea el suyo y el usuario no haya fijado otra
    fsd = catalog.FEEDSTOCKS.get((cfg.get("feedstock") or {}).get("id")) or {}
    for k, v in (fsd.get("mc_pm") or {}).items():
        own = (fsd.get("props") or {}).get(k)
        if k in pm and k not in user_pm and own is not None and abs(float(p[k]) - float(own)) < 1e-12:
            pm[k] = float(v)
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

    _, outputs = uncertainty.monte_carlo(mc_func, samples, n_mc, return_samples=True)
    infeas = np.zeros(n_mc, bool)
    for v in last["R"]["cons"].values():
        infeas |= np.asarray(v).reshape(-1) > 1e-9
    # Las simulaciones que incumplen una restricción física no describen una planta posible: se excluyen de
    # los estadísticos y de la sensibilidad, y se informa su fracción. Si menos de dos fueran factibles se
    # conservan todas para no dejar el resultado vacío (n_used = n y la advertencia lo señala).
    ok = ~infeas if (~infeas).sum() >= 2 else np.ones(n_mc, bool)
    out_ok = {k: v[ok] for k, v in outputs.items()}
    samp_ok = {k: np.asarray(v)[ok] for k, v in samples.items()}
    stats = uncertainty.monte_carlo(lambda _s: out_ok, samp_ok, int(ok.sum()))
    sens = uncertainty.spearman_sensitivity(samp_ok, {"LCC": out_ok["LCC"], obj2: out_ok[obj2]})
    return {"stats": stats, "outputs": outputs, "feasible": ok, "samples": samples, "unc_names": unc_names,
            "pm": pm, "infeasible_frac": float(infeas.mean()), "n_used": int(ok.sum()), "sens": sens,
            "seed": seed + 1}


def _paired_mc(cfg, p, x_base, obj2, comp_out, fixed_point, comp_stats, comp_ok=None):
    """MC del diseño de referencia con las mismas muestras y comparación pareada con el compromiso.

    Devuelve (paired, salidas_ref, pares_factibles). Sin comparación (punto fijo) available = False y el resto
    None."""
    none = {"available": False, "p_better": None, "median_diff_pct": None, "ref_stats": None}
    if fixed_point:
        return none, None, None
    ref = monte_carlo_at(cfg, p, x_base, obj2)
    both = ref["feasible"] if comp_ok is None else (ref["feasible"] & comp_ok)   # pares factibles en ambos
    pb, md = _paired_stats(comp_out, ref["outputs"], both, ("LCC", obj2))
    return ({"available": True, "p_better": pb, "median_diff_pct": md, "n_paired": int(both.sum()),
             "ref_stats": {k: ref["stats"][k] for k in ("LCC", obj2)}}, ref["outputs"], both)


def _paired_stats(a_out, b_out, both, keys):
    """P(a < b) y mediana de (a − b)/b en % sobre los pares factibles en ambos; NaN si no hay ninguno."""
    pb, md = {}, {}
    for k in keys:
        if not both.any():
            pb[k] = md[k] = float("nan")
            continue
        a, b = np.asarray(a_out[k], float)[both], np.asarray(b_out[k], float)[both]
        pb[k] = float(np.mean(a < b))
        with np.errstate(divide="ignore", invalid="ignore"):
            md[k] = float(100.0 * np.nanmedian((a - b) / b))
    return pb, md


def scale_scenarios(cfg, xc, obj2):
    """LCC, GWP y segundo objetivo en el diseño de compromiso xc con otro caudal u otras horas de operación
    (catalog.SCALE_SCENARIOS). Las variables de decisión quedan fijas; el CAPEX se reescala con su exponente y la
    mano de obra (número de trabajadores) no cambia."""
    rows = []
    f0, h0 = float(cfg["process"]["feed_kg_h"]), float(cfg["process"]["operating_h_y"])

    def _row(label, c2, **extra):
        p2 = model.build_params(c2)
        Rv = model.evaluate(np.asarray(xc, float)[None, :], p2)
        dry, wet = model.feed_rates(p2)
        h = float(c2["process"]["operating_h_y"])
        row = {"label": label, "feed_kg_h": float(c2["process"]["feed_kg_h"]), "feed_dry_kg_h": dry,
               "feed_wet_kg_h": wet, "operating_h_y": h, "t_y": wet * h / 1000.0, "t_y_dry": dry * h / 1000.0,
               **extra}
        for k in dict.fromkeys(("LCC", "GWP", obj2)):
            row[k] = float(np.asarray(Rv[k])[0])
        return row

    for label, ff, hh in catalog.SCALE_SCENARIOS:
        c2 = copy.deepcopy(cfg)
        c2["process"]["feed_kg_h"], c2["process"]["operating_h_y"] = f0 * ff, (hh if hh is not None else h0)
        rows.append(_row(label, c2))
    reg = catalog.regional_supply(cfg)
    if reg:                                 # caudal acotado por el residuo disponible (oferta tal como se recibe)
        c2 = copy.deepcopy(cfg)
        wet = reg["t_y"] * 1000.0 / h0
        dry_frac = 1.0 - float(model.build_params(cfg)["moisture_pct"]) / 100.0
        c2["process"]["feed_kg_h"] = wet * dry_frac if cfg["process"].get("feed_basis", "wet") == "dry" else wet
        rows.append(_row(reg["label"], c2, regional=True))
    return rows


ROUTE_KEYS = ("LCC", "GWP")


def bound_effects(p, xc, obj2, abnd, lo, hi):
    """Explicación de los límites activos: para cada variable en un límite, evalúa el compromiso con esa variable en
    el límite opuesto y el resto fijo (un factor a la vez). Devuelve una fila por variable con los valores en el
    compromiso («at») y en el límite opuesto («other»): LCC, segundo objetivo, rendimientos de hidrochar, calor del
    reactor y del secado por unidad funcional, y si el diseño desplazado es factible."""
    rows = []
    names = list(model.DECISION_NAMES)
    keys = tuple(dict.fromkeys(("LCC", obj2, "Y_daf", "EY")))

    def point(x):
        Rv = model.evaluate(np.asarray(x, float)[None, :], dict(p))
        fu = float(np.asarray(Rv["fu_per_h"])[0])
        d = {k: float(np.asarray(Rv[k])[0]) for k in keys}
        d["Q_htc_MJ_FU"] = float(np.asarray(Rv["Q_htc_MJ_h"])[0]) / fu
        d["Q_dry_MJ_FU"] = float(np.asarray(Rv["Q_dry_MJ_h"])[0]) / fu
        d["feasible"] = all(float(np.asarray(v).reshape(-1)[0]) <= 1e-9 for v in Rv["cons"].values())
        return d
    at = point(xc)
    for b in abnd:
        j = names.index(b["variable"])
        x2 = np.array(xc, float)
        x2[j] = float(hi[j] if b["side"] == "lower" else lo[j])
        rows.append({"variable": b["variable"], "side": b["side"], "bound": float(b["bound"]),
                     "other_bound": float(x2[j]), "at": at, "other": point(x2)})
    return rows


def min_lcc_temperature(p, x1, obj2, lo):
    """El extremo de menor LCC del frente con la temperatura interior: lo compara con el mismo diseño a la temperatura
    mínima del dominio, para que 3.3 no generalice la dirección «menor severidad» del compromiso. None si en ese
    extremo la temperatura ya está en su límite inferior (a menos de 1 °C)."""
    j = list(model.DECISION_NAMES).index("T_htc_C")
    if float(x1[j]) - float(lo[j]) < 1.0:
        return None
    x2 = np.array(x1, float)
    x2[j] = float(lo[j])
    Rv = model.evaluate(np.vstack([np.asarray(x1, float), x2]), dict(p))
    fu = np.asarray(Rv["fu_per_h"], float)

    def row(i):
        return {"T": float((x1 if i == 0 else x2)[j]), "LCC": float(Rv["LCC"][i]), obj2: float(Rv[obj2][i]),
                "cake_moisture": float(Rv["cake_moisture"][i]), "Q_dry_MJ_FU": float(Rv["Q_dry_MJ_h"][i] / fu[i])}
    return {"x": [float(v) for v in x1], "at": row(0), "lower": row(1)}


TOPSIS_SENS_WEIGHTS = ((0.5, 0.5), (0.75, 0.25), (0.25, 0.75))


def _dry_yield(p, T, ts, A):
    """Rendimiento seco medio del hidrochar (kg/kg seco) a la temperatura T (°C) y los tiempos ts (min), con la
    curva del modelo y la retención de cenizas a_ret: (1 − A)·Y_daf + a_ret·A."""
    ys = []
    for t in ts:
        sev = np.log10(t * np.exp((T - 100.0) / 14.75)) - 3.0
        Y = float(np.clip(p["y_inf"] + (p["y0"] - p["y_inf"]) * np.exp(-p["k_y"] * sev), 1e-6, 0.999))
        ys.append((1.0 - A) * Y + p["a_ret"] * A)
    return float(np.mean(ys))


def yield_scenario(cfg, p, xc, obj2):
    """Escenario de rendimiento alto cuando el residuo del catálogo trae un dato medido que la curva del caso base no
    reproduce (cáscara de cacao: 92.74 % a 150 °C y 2-6 h, Landázuri et al., 2023). Evalúa el diseño de compromiso
    sin reoptimizar con y₀ e y∞ del escenario y compara el rendimiento seco modelado con el medido. None si el residuo
    no trae escenario o el usuario cambió su y∞ o y₀."""
    fsd = catalog.FEEDSTOCKS.get((cfg.get("feedstock") or {}).get("id")) or {}
    sc = fsd.get("yield_scenario")
    own = (fsd.get("props") or {}).get("y_inf")
    if not sc or own is None or abs(float(p["y_inf"]) - float(own)) > 1e-12 \
            or abs(float(p["y0"]) - float(catalog.PARAMS["y0"]["value"])) > 1e-12:
        return None
    keys = tuple(dict.fromkeys(ROUTE_KEYS + (obj2, "Y_daf", "EY")))
    X = np.asarray(xc, float)[None, :]
    ph = dict(p, y0=float(sc["y0"]), y_inf=float(sc["y_inf"]))
    Rb, Rh = model.evaluate(X, p), model.evaluate(X, ph)
    A = float(sc["ash_pct"]) / 100.0
    lr = [float(np.log10(t * np.exp((sc["T_C"] - 100.0) / 14.75))) for t in sc["t_min"]]
    return {"y0": float(sc["y0"]), "y_inf": float(sc["y_inf"]), "keys": list(keys),
            "base": {k: float(np.asarray(Rb[k])[0]) for k in keys},
            "high": {k: float(np.asarray(Rh[k])[0]) for k in keys},
            "feasible": bool(all(float(np.asarray(v).reshape(-1)[0]) <= 1e-9 for v in Rh["cons"].values())),
            "point": {"T_C": float(sc["T_C"]), "t_min": [float(t) for t in sc["t_min"]],
                      "logR0": [min(lr), max(lr)], "Y_meas": float(sc["Y_meas"]),
                      "Y_base": _dry_yield(p, sc["T_C"], sc["t_min"], A),
                      "Y_high": _dry_yield(ph, sc["T_C"], sc["t_min"], A)},
            "logR0_comp": float(np.log10(xc[1] * np.exp((xc[0] - 100.0) / 14.75)))}


def topsis_sensitivity(F, X, weights):
    """Compromiso del frente con ambas normalizaciones de TOPSIS (vectorial, la del caso, y min-max) y tres juegos de
    pesos (los del caso y 0.75/0.25, 0.25/0.75). Solo reelige un punto del frente: no reoptimiza."""
    F, X = np.asarray(F, float), np.asarray(X, float)
    w0 = tuple(float(v) for v in np.asarray(weights, float) / np.sum(weights))
    rows = []
    for norm in ("vector", "minmax"):
        for w in dict.fromkeys((w0,) + TOPSIS_SENS_WEIGHTS):
            i, _ = optimizer.topsis(F, w, normalization=norm)
            rows.append({"normalization": norm, "weights": [float(w[0]), float(w[1])], "idx": int(i),
                         "f1": float(F[i, 0]), "f2": float(F[i, 1]), "x": [float(v) for v in X[i]],
                         "base": norm == "vector" and w == w0})
    rel = (F.max(axis=0) - F.min(axis=0)) / np.where(F.min(axis=0) != 0, np.abs(F.min(axis=0)), 1.0)
    return {"rows": rows, "range_ratio": [float(F.max(axis=0)[j] / F.min(axis=0)[j]) if F.min(axis=0)[j] > 0
                                          else None for j in range(F.shape[1])], "range_rel": [float(v) for v in rel]}


def steam_credit_scenario(p, xc, obj2, with_direct):
    """Escenario de expansión del sistema: LCC, GWP, segundo objetivo y vapor exportado de cada ruta en el diseño de
    compromiso, sin crédito y con crédito por el vapor exportado (sustituye vapor de una caldera de gas natural,
    lca.py y lcca.py). Solo cambia el crédito; las variables de decisión y el resto de la configuración son las del
    caso. Devuelve una fila por (ruta, crédito)."""
    keys = tuple(dict.fromkeys(ROUTE_KEYS + (obj2,)))
    rows = []
    for route in ("htc", "direct") if with_direct else ("htc",):
        for credit in (False, True):
            Rv = model.evaluate(np.asarray(xc, float)[None, :], dict(p, route=route, steam_credit=credit))
            row = {"route": route, "credit": credit,
                   "Q_exp_MJ_FU": float(np.asarray(Rv["Q_exp_MJ_h"])[0] / np.asarray(Rv["fu_per_h"])[0])}
            for k in keys:
                row[k] = float(np.asarray(Rv[k])[0])
            rows.append(row)
    return {"keys": list(keys), "rows": rows, "base_credit": bool(p.get("steam_credit", False))}


def direct_route(cfg, p, xc, obj2, comp_out, comp_ok):
    """Ruta de gasificación directa (sin HTC) frente al compromiso HTC + gasificación.

    Mismo residuo, ubicación, precios, gasificador, caldera, red y supuestos de planta; el residuo se seca
    térmicamente hasta la humedad de alimentación del gasificador. La ruta directa no tiene variables de decisión
    (punto fijo). La incertidumbre se compara con las MISMAS muestras de Monte Carlo (números aleatorios comunes):
    p_htc_better[k] es la fracción de simulaciones factibles en ambas rutas en que el HTC da menos que la directa;
    los intervalos de la comparación se calculan sobre esos mismos pares.
    """
    pd_ = dict(p, route="direct")
    Rd = model.evaluate(np.asarray(xc, float)[None, :], pd_)
    bal = model.check_balances(Rd)
    mc = monte_carlo_at(cfg, pd_, xc, obj2)
    both = mc["feasible"] & comp_ok
    keys = tuple(dict.fromkeys(ROUTE_KEYS + (obj2,)))
    pb, md = _paired_stats(comp_out, mc["outputs"], both, keys)

    def _iv(out):
        return {k: ({"p2_5": float(np.percentile(np.asarray(out[k], float)[both], 2.5)),
                     "p97_5": float(np.percentile(np.asarray(out[k], float)[both], 97.5))}
                    if both.any() else {"p2_5": float("nan"), "p97_5": float("nan")}) for k in keys}
    return {"out": _pt(Rd, 0), "stage_FU": _stage(Rd, 0), "cost_FU": _cost(Rd, 0),
            "capex_USD": {k: float(v[0]) for k, v in Rd["capex_USD"].items()},
            "streams": {k: float(Rd[k][0]) for k in ("m_evap_kg_h", "Q_dry_MJ_h", "Q_steam_MJ_h", "Q_ext_MJ_h",
                                                      "Q_exp_MJ_h", "E_char_MJ_h", "W_el_kWh_h")},
            "balance": bal, "keys": list(keys), "p_htc_better": pb, "median_diff_pct": md,
            "n_paired": int(both.sum()), "paired_iv": {"htc": _iv(comp_out), "direct": _iv(mc["outputs"])},
            "samples": mc["samples"]}


def press_scenario(p, xc, obj2, comp_out):
    """Escenario con prensa de tornillo antes del secador de la ruta directa, en el diseño de compromiso y con la fuente
    de calor del caso. La torta sale con press_moisture y una fracción press_solids_loss de la materia orgánica seca va
    al líquido prensado, que se trata como efluente con el η_tr del compromiso. Como no hay datos de esa pérdida para el
    residuo, se evalúa también sin pérdida y se busca, para cada indicador, la pérdida a la que la ruta directa con
    prensa iguala al HTC (None si no se cruzan en 0-0.5). Determinista."""
    keys = tuple(dict.fromkeys(ROUTE_KEYS + (obj2,)))
    X = np.asarray(xc, float)[None, :]
    if float(p["moisture_pct"]) / 100.0 <= float(p["press_moisture"]):
        return None

    def ev(f):
        return model.evaluate(X, dict(p, route="direct", press=True, press_solids_loss=f))
    rows = {}
    for lab, f in (("base", float(p["press_solids_loss"])), ("no_loss", 0.0)):
        Rv = ev(f)
        rows[lab] = {"f": f, **{k: float(np.asarray(Rv[k])[0]) for k in keys},
                     **{k: float(np.asarray(Rv[k])[0]) for k in ("m_evap_kg_h", "Q_ext_MJ_h", "Q_exp_MJ_h", "W_eff_kg_h",
                                                                 "COD_gen_kg_h")}}
    f_eq = {}
    for k in keys:
        d = lambda f: float(np.asarray(ev(f)[k])[0]) - float(comp_out[k])   # noqa: E731
        f_eq[k] = float(_bisect(d, 0.0, 0.5)) if d(0.0) * d(0.5) < 0 else None
    # sin costo de compra publicado para la prensa: CAPEX instalado máximo con el que la ruta directa con prensa sigue
    # dando menos LCC que el HTC (anualizado con el CRF y el mantenimiento del caso); None si ya da más LCC sin prensa
    from . import lcca
    k_ann = float(lcca.crf(p["discount_rate"], p["lifetime_y"])) + float(p["maintenance_frac"])
    for lab, f in (("base", float(p["press_solids_loss"])), ("no_loss", 0.0)):
        Rv = ev(f)
        fu_h = float(Rv["cost_total_USD_h"][0]) / float(Rv["LCC"][0])        # unidades funcionales por hora
        gap = float(comp_out["LCC"]) - rows[lab]["LCC"]
        rows[lab]["capex_max_USD"] = gap * fu_h * float(p["operating_h_y"]) / k_ann if gap > 0 else None
    return {"keys": list(keys), "rows": rows, "f_eq": f_eq, "moisture": float(p["press_moisture"]),
            "e_kWh_tDM": float(p["e_press_kWh_tDM"])}


def heat_source_scenario(cfg, p, xc, obj2):
    """Escenario con la otra fuente de calor externo (electricidad ↔ gas natural): ambas rutas en el diseño de
    compromiso (sin reoptimizar) a la humedad del caso y la curva de humedad con sus cruces. El calor externo
    solo lo necesita la ruta que no cubre su secado y su HTC con el vapor propio, de modo que la fuente puede
    decidir qué ruta es más barata. Determinista (sin Monte Carlo)."""
    base_src = p.get("external_heat_source", "electricity")
    alt = "natural_gas" if base_src == "electricity" else "electricity"
    keys = tuple(dict.fromkeys(ROUTE_KEYS + (obj2,)))
    X = np.asarray(xc, float)[None, :]
    p2 = dict(p, external_heat_source=alt)
    Rh, Rd = model.evaluate(X, dict(p2, route="htc")), model.evaluate(X, dict(p2, route="direct"))
    cfg2 = copy.deepcopy(cfg)
    cfg2["process"].setdefault("fixed", {})["external_heat_source"] = alt
    mo = moisture_curve(cfg2, xc, obj2)
    return {"source": alt, "base_source": base_src, "keys": list(keys),
            "htc": {k: float(Rh[k][0]) for k in keys}, "direct": {k: float(Rd[k][0]) for k in keys},
            "Q_ext_MJ_h": {"htc": float(Rh["Q_ext_MJ_h"][0]), "direct": float(Rd["Q_ext_MJ_h"][0])},
            "moisture": {k: mo[k] for k in ("rows", "crossover_pct", "htc_better_above", "crossings")}}


MOISTURE_GRID = tuple(range(10, 91, 5))     # % (base húmeda): filas de la curva (Figura 6)
_M_FINE = np.arange(10.0, 90.001, 1.0)      # malla fina para localizar los cruces y su incertidumbre


def _at_moisture(base, M, m_ds, extra=None):
    q = dict(base, moisture_pct=M, feed_kg_h=m_ds, feed_basis="dry")
    q.update(extra or {})
    return q


def _sign_changes(Mg, d):
    """Cruces de d(M) = HTC − directa en la malla: lista de (M0, M1, dirección), con dirección True si el HTC da
    menos a la derecha del cruce (más humedad)."""
    out = []
    for i in range(1, len(d)):
        if d[i - 1] != 0 and (d[i] == 0 or d[i - 1] * d[i] < 0):
            right = d[i + 1] if d[i] == 0 and i + 1 < len(d) else d[i]
            out.append((float(Mg[i - 1]), float(Mg[i]), bool(right < 0)))
    return out


def _bisect(f, a, b, it=30):
    fa = f(a)
    for _ in range(it):
        m = 0.5 * (a + b)
        fm = f(m)
        if fa * fm <= 0:
            b = m
        else:
            a, fa = m, fm
    return 0.5 * (a + b)


def moisture_curve(cfg, xc, obj2, samples=None):
    """LCC, GWP y segundo objetivo de ambas rutas según la humedad del residuo (misma composición seca y mismo caudal
    de sólidos secos que el caso). El HTC se evalúa en las variables de decisión del compromiso, sin reoptimizar.

    Cruces: cambios de signo de HTC − directa en una malla de 1 %, refinados por bisección sobre el modelo (función
    continua de la humedad); se guardan todos con su dirección. Con `samples` (las del Monte Carlo), cada simulación
    da su propio primer cruce (interpolación lineal en la malla de 1 %), del que se informan mediana e intervalo del
    95 % y la fracción de simulaciones con cruce. También se da la humedad desde la que la ruta directa necesita
    calor externo (el gas de síntesis deja de cubrir el secado)."""
    base = model.build_params(cfg)
    m_ds = model.feed_rates(base)[0]
    keys = tuple(dict.fromkeys(ROUTE_KEYS + (obj2,)))
    X = np.asarray(xc, float)[None, :]

    def ev(M, route="htc", extra=None):
        return model.evaluate(X, _at_moisture(base, float(M), m_ds, dict(extra or {}, route=route)))

    rows = []
    for M in MOISTURE_GRID:
        Rh, Rd = ev(M), ev(M, "direct")
        rows.append({"moisture_pct": float(M), **{f"htc_{k}": float(Rh[k][0]) for k in keys},
                     **{f"direct_{k}": float(Rd[k][0]) for k in keys}})
    fine = {M: (ev(M), ev(M, "direct")) for M in _M_FINE}
    crossings, cross, above = {}, {}, {}
    for k in keys:
        d = np.array([fine[M][0][k][0] - fine[M][1][k][0] for M in _M_FINE])
        lst = []
        for a, b, right in _sign_changes(_M_FINE, d):
            f = lambda M, k=k: float(ev(M)[k][0] - ev(M, "direct")[k][0])  # noqa: E731
            lst.append({"moisture_pct": float(_bisect(f, a, b)), "htc_better_above": right})
        crossings[k] = lst
        cross[k] = lst[0]["moisture_pct"] if lst else None
        above[k] = lst[0]["htc_better_above"] if lst else bool(d[-1] < 0)
    # humedad desde la que la ruta directa necesita calor externo
    qx = np.array([fine[M][1]["Q_ext_MJ_h"][0] for M in _M_FINE])
    self_suff = None
    if qx[0] <= 1e-9 < qx[-1]:
        i = int(np.argmax(qx > 1e-9))
        self_suff = float(_bisect(lambda M: float(ev(M, "direct")["Q_ext_MJ_h"][0]) - 1e-6, _M_FINE[i - 1], _M_FINE[i]))
    out = {"rows": rows, "crossover_pct": cross, "htc_better_above": above, "crossings": crossings,
           "keys": list(keys), "m_ds_kg_h": m_ds, "direct_ext_heat_from_pct": self_suff, "mc": None}
    if samples is not None:
        n = len(next(iter(samples.values())))
        smp = dict(samples)
        smp["f_acids"] = 1.0 - smp["f_furans"] - smp["f_phenolics"]
        Xn = np.repeat(X, n, axis=0)
        D = {k: [] for k in keys}
        for M in _M_FINE:
            q = _at_moisture(base, float(M), m_ds, smp)
            Rh, Rd = model.evaluate(Xn, q), model.evaluate(Xn, dict(q, route="direct"))
            for k in keys:
                D[k].append(np.asarray(Rh[k], float) - np.asarray(Rd[k], float))
        mcx = {}
        for k in keys:
            Dk = np.array(D[k])                               # (malla, n)
            vals = []
            for j in range(n):
                ch = _sign_changes(_M_FINE, Dk[:, j])
                if ch:
                    a, b, _ = ch[0]
                    ia = int(round(a - _M_FINE[0]))
                    da, db = Dk[ia, j], Dk[ia + 1, j]
                    vals.append(a + (b - a) * da / (da - db) if da != db else a)
            v = np.array(vals)
            mcx[k] = {"frac_with_crossover": float(len(v) / n),
                      "median": float(np.median(v)) if len(v) else None,
                      "p2_5": float(np.percentile(v, 2.5)) if len(v) else None,
                      "p97_5": float(np.percentile(v, 97.5)) if len(v) else None}
        out["mc"] = mcx
    return out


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
        cat = catalog.catalog_json(__version__)
        cat["cases"] = {cid: case_public(cid) for cid in cases.CASES}
        return cat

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
        x_base = effective_decisions(x_base[None, :], Rb)[0]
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
        # con residuo húmedo el modelo usa la razón de agua y la recirculación efectivas (Rw ≥ M/(1 − M),
        # r ≤ 1 − M/((1 − M)·Rw)); se informan esas, no las nominales del optimizador (evaluar en ellas da lo mismo)
        Xf = effective_decisions(Xf, Rf)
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
                "ext": [[float(f_[:, 0].min()), float(f_[:, 1].min())] for f_ in fronts],   # extremos por semilla
                "hv_rel_variation": float((max(hvs) - min(hvs)) / np.mean(hvs)) if np.mean(hvs) > 0 else None}
        abnd = active_bounds(Xf, lo, hi)
        # agua de reposición en el frente: si es nula, r está en su límite físico (agua del circuito = humedad del
        # residuo + agua recirculada) y subir R_w es lo que abre margen para recircular más licor
        mu = np.asarray(Rf["W_mu_kg_h"], float) / np.maximum(np.asarray(Rf["W_kg_h"], float), 1e-12)
        jw, jr = model.DECISION_NAMES.index("water_ratio"), model.DECISION_NAMES.index("water_recycle")
        front_water = {"n": int(len(Xf)), "n_zero_makeup": int(np.sum(mu < 1e-3)),
                       "Rw": [float(Xf[:, jw].min()), float(Xf[:, jw].max())],
                       "r": [float(Xf[:, jr].min()), float(Xf[:, jr].max())]}
        # muestra uniforme del espacio de decisión (semilla derivada) para medir el conflicto entre objetivos
        Xs = lo + (hi - lo) * np.random.default_rng(seed + 1).random((2000, len(lo)))
        feas = cons(Xs) <= 0
        R_space = model.evaluate(Xs[feas], p) if feas.sum() > 2 else None
        deg = degeneracy(Ff, F_space=np.column_stack([R_space["LCC"], R_space[obj2]]) if R_space is not None else None)
        obj_conf = objective_conflict(R_space) if R_space is not None else {}
        deg["n_space_samples"] = int(feas.sum())
        deg["fixed_point"] = bool(np.all(hi == lo))
        if deg["fixed_point"]:
            warnings.append("Punto de operación único (todos los rangos de decisión están fijos): no hay optimización; "
                            "el frente tiene una solución y el «compromiso» es ese punto.")
        elif deg["degenerate"]:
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
        topsis_sens = topsis_sensitivity(Ff, Xf, w)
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
                            "físicas en el compromiso y se excluyen de los estadísticos; interprete el intervalo "
                            "con cautela.")
        prog(0.88, "Sensibilidad de Spearman…")
        sens = mcr["sens"]
        # 5a. Monte Carlo pareado frente al diseño de referencia (centro de los rangos): misma semilla, es decir
        # mismas muestras (números aleatorios comunes). Con un punto fijo (hi == lo) no hay diseño distinto.
        paired, mc_ref, both_ref = _paired_mc(cfg, p, x_base, obj2, mc_out, deg["fixed_point"], mc_stats,
                                              mcr["feasible"])
        fig_mask = mcr["feasible"] if both_ref is None else both_ref     # Figura 4: los mismos pares que P

        # 5a'. ruta de gasificación directa (sin HTC) y curva por humedad; no en los casos de validación, que
        # reproducen un artículo con HTC
        routes = None
        if not cfg.get("case_id"):
            prog(0.89, "Ruta de gasificación directa…")
            routes = direct_route(cfg, p, xc, obj2, mc_out, mcr["feasible"])
            routes["moisture"] = moisture_curve(cfg, xc, obj2, samples=routes.pop("samples"))
            routes["case_moisture_pct"] = float(p["moisture_pct"])
            routes["heat_alt"] = heat_source_scenario(cfg, p, xc, obj2)
            routes["press"] = press_scenario(p, xc, obj2, _pt(Rc, 0))
            if not routes["balance"]["closed"]:
                warnings.append("La ruta de gasificación directa incumple el validador físico: "
                                + " ".join(routes["balance"]["messages"]))

        # 5b. caso de validación: métricas por hora en los puntos que cita el estudio publicado
        validation = None
        if cfg.get("case_id"):
            validation = build_validation(cfg, {
                "compromise": point_outputs(Rc, 0), "base": point_outputs(Rb, 0),
                "min_f1": point_outputs(Rf, i1), "min_f2": point_outputs(Rf, i2)})
            cfg["case_modified"] = validation["modified"]      # config.json refleja la comparación efectiva
            if validation["modified"]:
                warnings.append(validation["message"])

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
                     "flows": model.flow_summary(Rc, p, 0),
                     "foreground_kg_h": {k: float(np.asarray(v)[0]) for k, v in Rc["foreground_kg_h"].items()},
                     "streams": {k: float(Rc[k][0]) for k in (
                         "F_wet_kg_h", "m_ds_kg_h", "W_kg_h", "W_mu_kg_h", "W_eff_kg_h", "m_evap_kg_h",
                         "m_org_char_kg_h", "E_char_MJ_h", "Q_htc_MJ_h", "Q_dry_MJ_h", "Q_steam_MJ_h",
                         "Q_ext_MJ_h", "Q_exp_MJ_h", "W_el_kWh_h", "DOC_kg_h", "COD_gen_kg_h", "ash_out_kg_h",
                         "mass_in_kg_h", "mass_out_kg_h", "energy_in_MJ_h", "energy_out_MJ_h", "HHV_liq_MJ_kg",
                         "HHV_liq_comp_MJ_kg", "HHV_coh_err")}},
            "nsga": {"evaluations": ns["evaluations"], "pop": int(opt["pop"]) + int(opt["pop"]) % 2,
                     "gens": int(opt["gens"]), "n_feasible_front": ns["n_feasible_front"], "hv": hv,
                     "hv_ref": ref, "history": ns["history"]},
            "mc": {"n": n_mc, "stats": mc_stats, "unc_names": unc_names, "pm": pm, "infeasible_frac": infeas_frac,
                   "n_used": mcr["n_used"], "seed": seed + 1, "paired": paired},
            "sens": sens, "unverified": unverified, "degeneracy": deg, "convergence": conv,
            "active_bounds": abnd, "objective_conflict": obj_conf, "bound_effects": bound_effects(p, xc, obj2, abnd, lo, hi),
            "min_lcc_T": min_lcc_temperature(p, Xf[i1], obj2, lo), "front_water": front_water,
            "yield_scen": yield_scenario(cfg, p, xc, obj2),
            "validation": validation,
            "scale": scale_scenarios(cfg, xc, obj2), "routes": routes, "topsis_sens": topsis_sens,
            "steam": None if cfg.get("case_id") else steam_credit_scenario(p, xc, obj2, routes is not None),
        }
        sens_unv = []        # dependencia del resultado de parámetros no verificados (|ρ| alto)
        for out_ in ("LCC", obj2):
            s_ = sens[out_]
            for k_ in s_.abs().sort_values(ascending=False).index[:3]:
                if k_ in catalog.PARAMS and catalog.PARAMS[k_]["status"] == "indicative" and abs(s_[k_]) >= 0.3:
                    sens_unv.append({"parameter": k_, "output": out_, "rho": float(s_[k_])})
        R["sens_unverified"] = sens_unv
        prog(0.93, "Diagnósticos del compromiso…")
        R["diag"] = diagnostics.compute(cfg, p, R, samples, obj2)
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
                     "stage_FU": R["comp"]["stage_FU"], "sens": sens, "flows": R["comp"]["flows"],
                     "paired": paired, "routes": routes,
                     "mc_samples": {"comp": {k: mc_out[k][fig_mask] for k in ("LCC", obj2)},
                                    "ref": ({k: np.asarray(mc_ref[k])[fig_mask] for k in ("LCC", obj2)}
                                            if mc_ref else None)}}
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
        rt = R.get("routes")
        if rt:                                     # ruta de gasificación directa (sin HTC), mismas muestras MC
            for k in rt["keys"]:
                unit = f"USD/{fu_s}" if k == "LCC" else f"{catalog.CATEGORY_INFO[k]['unit']}/{fu_s}"
                lab = "LCC" if k == "LCC" else catalog.CATEGORY_INFO[k]["label"]
                d = {"label": f"{lab} con gasificación directa (sin HTC)", "value": rt["out"][k], "unit": unit,
                     "ci95": [rt["paired_iv"]["direct"][k]["p2_5"], rt["paired_iv"]["direct"][k]["p97_5"]]}
                kpis.append(d)
            mo = rt["moisture"]
            cr, mcx = mo["crossover_pct"].get("LCC"), (mo["mc"] or {}).get("LCC") or {}
            side = "encima" if mo["htc_better_above"].get("LCC") else "debajo"
            d = {"label": f"Humedad de cruce del LCC (el HTC abarata por {side})",
                 "value": cr if cr is not None else "sin cruce (10–90 %)", "unit": "%" if cr is not None else ""}
            if cr is not None and mcx.get("p2_5") is not None:
                d["ci95"] = [mcx["p2_5"], mcx["p97_5"]]
            kpis.append(d)
        bal = R["balance"]["front"]
        return _jsonable({
            "kpis": kpis,
            "balance": {"closed": bal["closed"] and R["balance"]["base"]["closed"],
                        "mass_error_pct": max(bal["mass_error_pct"], R["balance"]["base"]["mass_error_pct"]),
                        "energy_error_pct": max(bal["energy_error_pct"], R["balance"]["base"]["energy_error_pct"]),
                        "messages": bal["messages"] + R["balance"]["base"]["messages"]},
            "tables": R["tables"], "text": R["text"], "warnings": R["warnings"],
            "case_id": R["cfg"].get("case_id"), "case_modified": bool(R["validation"]["modified"])
            if R["validation"] else False,
            "validation": R["validation"],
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

    def supplementary_docx(self):
        self._need()
        from . import report
        return report.build_supplementary_docx(self.R)

    def zip_package(self):
        self._need()
        from . import export
        return export.build_zip(self.R)

    def internal_registry_docx(self):
        """Registro interno de los autores (no publicable), aparte del paquete .zip."""
        self._need()
        from . import export
        return export.build_internal_registry(self.R)

    def results(self):
        """Resultados numéricos serializables (results.json): lo que reproduce_analysis.py verifica."""
        self._need()
        R = self.R
        sens = R["sens"]
        return _jsonable({
            "circula_version": R["version"],
            "case_id": R["cfg"].get("case_id"),
            "case_modified": bool(R["validation"]["modified"]) if R["validation"] else False,
            "validation": R["validation"],
            "topsis_sensitivity": R.get("topsis_sens"),
            "direct_route": R.get("routes"),
            "steam_credit_scenario": R.get("steam"),
            "functional_unit": R["fu"], "objective2": R["obj2"],
            "base_case": {"x": R["base"]["x"], "out": R["base"]["out"], "stage_FU": R["base"]["stage_FU"],
                          "cost_FU": R["base"]["cost_FU"]},
            "balance": R["balance"],
            "pareto": {"X": R["front"]["X"], "F": R["front"]["F"], "closeness": R["front"]["closeness"],
                       "idx_compromise": R["front"]["idx"], "idx_min_f1": R["front"]["idx_min_f1"],
                       "idx_min_f2": R["front"]["idx_min_f2"]},
            "compromise": {"x": R["comp"]["x"], "out": R["comp"]["out"], "stage_FU": R["comp"]["stage_FU"],
                           "cost_FU": R["comp"]["cost_FU"], "capex_USD": R["comp"]["capex_USD"],
                           "flows": R["comp"]["flows"]},
            "degeneracy": R["degeneracy"], "convergence": R["convergence"], "active_bounds": R["active_bounds"], "objective_conflict": R.get("objective_conflict"), "bound_effects": R.get("bound_effects"),
            "min_lcc_temperature": R.get("min_lcc_T"), "front_water": R.get("front_water"),
            "yield_scenario": R.get("yield_scen"),
            "nsga2": {k: R["nsga"][k] for k in ("evaluations", "pop", "gens", "n_feasible_front", "hv")},
            "monte_carlo": {"n": R["mc"]["n"], "infeasible_frac": R["mc"]["infeasible_frac"],
                            "stats": R["mc"]["stats"], "paired": R["mc"]["paired"]},
            "spearman": {"parameters": list(sens.index), "outputs": list(sens.columns),
                         "rho": sens.values},
            "diagnostics": R.get("diag"),
        })

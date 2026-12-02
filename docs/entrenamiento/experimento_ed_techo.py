"""Experimento: densificación energética con techo (HHV límite tipo carbón) frente al modelo actual.

Uso (desde la raíz del repositorio):  python docs/entrenamiento/experimento_ed_techo.py [salida.json]

NO modifica el modelo: sustituye `model.evaluate` en memoria por una copia con la línea de ED cambiada. Formulación probada
(ED_K = 1; la variante con el exponente d₂ = 1.2 se imprime aparte):

    HHV_char,daf = HHV_feed,daf + (HHV_max,daf − HHV_feed,daf) · (1 − exp(−a·(1 − Y_daf)^k)),   ED = HHV_char,daf / HHV_feed,daf

HHV_max,daf = 32.6 MJ/kg (14 000 Btu/lb, ASTM D388: límite de carbón bituminoso alto en volátiles A, base húmeda libre de materia
mineral; fijado a priori, NO ajustado a los datos de validación). `a` se calibra SOLO con Urbanowska (2020) y Mendecka (2020)
(promedio de los `a` que reproducen cada estudio). Validación cruzada dejando uno fuera; después se evalúan las métricas
independientes SIN reajustar. Determinista (sin azar salvo la semilla del optimizador del pipeline, fija en la configuración).
"""
import json
import math
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import numpy as np  # noqa: E402

from circula import catalog, cases, model, pipeline, verificacion as V  # noqa: E402

HMAX = 32.6
_ORIG_EVAL = model.evaluate
_SRC = (ROOT / "circula" / "model.py").read_text(encoding="utf-8")
_OLD = '    ED = 1.0 + g("d1") * (1.0 - Y) ** g("d2")\n'
_NEW = ('    _hmax = np.maximum(g("hhv_max_daf"), HHV_daf)\n'
        '    ED = (HHV_daf + (_hmax - HHV_daf) * (1.0 - np.exp(-g("a_ed") * (1.0 - Y) ** ED_K))) / HHV_daf\n')
assert _OLD in _SRC, "La línea de ED de model.py cambió: actualice el experimento"


def _patched(k):
    mod = types.ModuleType("circula._model_techo")
    mod.__package__ = "circula"
    mod.__dict__["ED_K"] = k
    exec(compile(_SRC.replace(_OLD, _NEW), "model_techo", "exec"), mod.__dict__)
    return mod


def usar(k, a, hmax=HMAX):
    """Activa la formulación con techo (k = exponente, a, HHV_max); k = None restaura el modelo actual."""
    if k is None:
        model.evaluate = _ORIG_EVAL
        return
    mod = _patched(k)

    def ev(X, p, with_lca_lcca=True):
        return mod.evaluate(X, {**p, "a_ed": a, "hhv_max_daf": hmax}, with_lca_lcca)
    model.evaluate = ev


def _a_por_estudio(k, hmax=HMAX, con_missaoui=True):
    usar(None, 0)
    out = {}
    for name, (R, ed) in {"Urbanowska": (V._urbanowska()[0], V.URB["ED"]),
                          "Mendecka": (V._mendecka_point()[0], V.MEND["ED"]),
                          "Missaoui": (V._missaoui_point()[0], V.MISS["ED"])}.items():
        hf, y = float(R["HHV_daf_MJ_kg"][0]), float(R["Y_daf"][0])
        out[name] = -math.log(1 - (ed - 1) * hf / (hmax - hf)) / (1 - y) ** k
    if not con_missaoui:        # el techo se calibró SOLO con Urbanowska y Mendecka (resultados previos); Missaoui solo valida
        out.pop("Missaoui")
    return out


def cv3(k, hmax=HMAX):
    """Validación cruzada dejando uno fuera con n = 3 (Urbanowska, Mendecka, Missaoui) sobre la ED daf con la que se determina
    cada parámetro. k = None: modelo actual (d₁, d₂ = 1.2); k numérico: techo con `a`. Devuelve (parámetro por estudio, errores %)."""
    usar(None, 0)
    P = {n: (float(R["HHV_daf_MJ_kg"][0]), float(R["Y_daf"][0]), ed) for n, (R, ed) in {
        "Urbanowska": (V._urbanowska()[0], V.URB["ED"]), "Mendecka": (V._mendecka_point()[0], V.MEND["ED"]),
        "Missaoui": (V._missaoui_point()[0], V.MISS["ED"])}.items()}
    d2 = 1.2
    if k is None:
        par = {n: (ed - 1) / (1 - y) ** d2 for n, (hf, y, ed) in P.items()}
    else:
        par = {n: -math.log(1 - (ed - 1) * hf / (hmax - hf)) / (1 - y) ** k for n, (hf, y, ed) in P.items()}
    errs = {}
    for n, (hf, y, ed) in P.items():
        v = float(np.mean([x for kk, x in par.items() if kk != n]))
        edp = 1 + v * (1 - y) ** d2 if k is None else (hf + (hmax - hf) * (1 - math.exp(-v * (1 - y) ** k))) / hf
        errs[n] = V._pe(edp, ed)
    return par, errs, V._mape(list(errs.values()))


def _ed_db(a, k, hmax=HMAX):
    """ED_db de Urbanowska y de Mendecka con un valor de a (cf. verificacion.balances)."""
    usar(k, a, hmax)
    cfg = pipeline.merge_config(cases.config_for("urbanowska2020"))
    p = model.build_params(cfg)
    lo, hi = pipeline.decision_bounds(cfg)
    u = float(model.evaluate(((lo + hi) / 2)[None, :], p)["ED_db"][0])
    m = float(V._mendecka_point()[0]["ED_db"][0])
    return u, m


def metricas(k, hmax=HMAX):
    ab = _a_por_estudio(k, hmax, con_missaoui=False)
    a = float(np.mean(list(ab.values())))
    cv = [V._pe(_ed_db(ab["Mendecka"], k, hmax)[0], V.URB["ED"]), V._pe(_ed_db(ab["Urbanowska"], k, hmax)[1], V.MEND["ED"])]
    fit = [V._pe(_ed_db(a, k, hmax)[0], V.URB["ED"]), V._pe(_ed_db(a, k, hmax)[1], V.MEND["ED"])]
    usar(k, a, hmax)
    B = V.balances()           # con el modelo parcheado; mape_cv de balances() usa d₁ y se ignora aquí
    ind = [r["error_pct"] for r in B["rows_ind"]]
    res = {"k": k, "hmax": hmax, "a_por_estudio": ab, "a": a, "cv_ED_db_pct": cv, "mape_cv": V._mape(cv),
           "fit_ED_db_pct": fit, "mape_ind": V._mape(ind), "mape_ind_sin_benavente": V._mape(ind[:2]),
           "mape_benavente": B["benavente"]["mape"], "benavente_err_pct": [r["error_pct"] for r in B["benavente"]["rows"]],
           "benavente_hhv_conv": [r["circula"] for r in B["benavente"]["rows"]],
           "benavente_directo": B["benavente"]["direct"], "benavente_directo_err_pct": B["benavente"]["err_direct"],
           "mape_benavente_directo": B["benavente"]["mape_direct"], "mape_lombardi": B["mape_trend"],
           "ows": [{kk: o[kk] for kk in ("name", "Y_inside", "HHV_pub", "HHV_band", "HHV_inside", "HHV_dist_pct",
                                          "HHV_band_H", "HHV_inside_H", "HHV_dist_H_pct", "balance_ok")}
                   for o in B["owsianiak"]],
           "info": [(r["metric"], r["published"], r["circula"], r["error_pct"]) for r in B["info"]]}
    usar(None, 0)
    return res


def coherencia(k, a, hmax=HMAX):
    """Balances, coherencia del HHV del líquido, C_char <= C_char_max y O >= 0 en todo el dominio y todos los residuos."""
    import itertools
    rng = np.random.default_rng(0)
    lo, hi = np.array([180, 30, 5, 0, 0, 0.5]), np.array([250, 60, 10, 0.85, 0.7, 0.95])
    X = np.vstack([lo + (hi - lo) * rng.random((500, 6)), np.array(list(itertools.product(*zip(lo, hi))))])
    usar(k, a, hmax)
    out = {}
    for fid in catalog.FEEDSTOCKS:
        p = model.build_params(pipeline.merge_config({"feedstock": {"id": fid}}))
        R = model.evaluate(X, p, with_lca_lcca=False)
        c = R["cons"]
        out[fid] = {"HHV_coherence_viol": int((c["HHV_coherence"] > 1e-9).sum()), "liq_elements": int((c["liq_elements"] > 1e-9).sum()),
                    "HHV_liq_low": int((c["HHV_liq_low"] > 1e-9).sum()), "HHV_liq_high": int((c["HHV_liq_high"] > 1e-9).sum()),
                    "EY": int((c["EY"] > 1e-9).sum()), "elem_err_max": float(R["elem_err_pct"].max()),
                    "ED_min": float(R["ED"].min()), "ED_max": float(R["ED"].max()),
                    "HHV_char_daf_max": float((R["ED"] * R["HHV_daf_MJ_kg"]).max()), "n": int(len(X))}
    usar(None, 0)
    return out


def corridas(k, a, hmax=HMAX):
    """Ejemplo por defecto (config_ejemplo.json) y los tres casos del selector."""
    usar(k, a, hmax) if k is not None else usar(None, 0)
    out = {}
    cfgs = {"ejemplo": json.loads((ROOT / "config_ejemplo.json").read_text(encoding="utf-8"))}
    cfgs.update({c: cases.config_for(c) for c in cases.CASES})
    for name, cfg in cfgs.items():
        r = pipeline.Session().run(cfg, lambda p, m: None)
        d = {"kpis": {x["label"]: (x["value"], x.get("ci95")) for x in r["kpis"]}, "balance_closed": r["balance"]["closed"]}
        if r.get("validation"):
            d["validation"] = [(x["label"], x["circula"], x["published"], x["ratio"], x["within"]) for x in r["validation"]["rows"]]
        out[name] = d
    usar(None, 0)
    return out


if __name__ == "__main__":
    res = {"actual": {}, "techo_k1": metricas(1.0), "techo_k1.2": metricas(1.2)}
    usar(None, 0)
    B = V.balances()
    res["actual"] = {"mape_cv": B["mape_cv"], "mape_ind": B["mape_ind"], "mape_ind_sin_benavente": B["mape_ind_prev"],
                     "mape_benavente": B["benavente"]["mape"], "benavente_err_pct": [r["error_pct"] for r in B["benavente"]["rows"]],
                     "benavente_directo": B["benavente"]["direct"], "mape_benavente_directo": B["benavente"]["mape_direct"],
                     "mape_lombardi": B["mape_trend"], "cv_ED_db_pct": [r["error_pct"] for r in B["rows_cv"]],
                     "ows": [{kk: o[kk] for kk in ("name", "Y_inside", "HHV_pub", "HHV_band", "HHV_inside", "HHV_dist_pct",
                                                    "HHV_band_H", "HHV_inside_H", "HHV_dist_H_pct", "balance_ok")} for o in B["owsianiak"]],
                     "info": [(r["metric"], r["published"], r["circula"], r["error_pct"]) for r in B["info"]]}
    res["sensibilidad_hmax_k1"] = {str(h): {kk: metricas(1.0, h)[kk] for kk in ("a", "mape_cv", "mape_ind", "mape_benavente")}
                                    for h in (30.0, 35.0)}
    a1 = res["techo_k1"]["a"]
    res["coherencia_k1"] = coherencia(1.0, a1)
    res["corridas_actual"] = corridas(None, 0)
    res["corridas_techo_k1"] = corridas(1.0, a1)
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    if out:
        out.write_text(json.dumps(res, indent=1, default=float, ensure_ascii=False), encoding="utf-8")
    for key in ("actual", "techo_k1", "techo_k1.2"):
        r = res[key]
        print(key, {kk: (round(v, 3) if isinstance(v, float) else v) for kk, v in r.items() if kk in ("a", "mape_cv", "mape_ind", "mape_benavente", "mape_lombardi", "cv_ED_db_pct")})
    print("--- Tercer punto en el dominio: Missaoui et al. (2017; 215 °C, 30 min) ---")
    for k, etiqueta in ((None, "actual (d1)"), (1.0, "techo k = 1 (a)")):
        par, errs, mape = cv3(k)
        print("VC n = 3 (ED daf), modelo", etiqueta, "| parametro por estudio", {n: round(v, 3) for n, v in par.items()},
              "| media", round(float(np.mean(list(par.values()))), 3), "| errores %", {n: round(e, 2) for n, e in errs.items()},
              "| MAPE", round(mape, 2))

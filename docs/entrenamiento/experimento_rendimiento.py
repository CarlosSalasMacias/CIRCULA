"""Experimento: recalibración del rendimiento HTC (y0, y_inf) con recalibración de d₁, frente al modelo actual.

Uso (desde la raíz del repositorio):  python docs/entrenamiento/experimento_rendimiento.py [salida.json]

NO modifica el modelo ni el catálogo en disco: cambia en memoria catalog.PARAMS (y0, y_inf, d1) y lo restaura.

Motivación: Vallejo et al. (2020; regresión sobre 500 corridas) y Missaoui et al. (2017; orujo de oliva, 10 condiciones en el
dominio) dan rendimientos secos ~12 puntos mayores que CIRCULA con la misma pendiente frente a logR0
(docs/entrenamiento/20_regresiones_htc.md). k_y no se toca (la pendiente coincide).

Candidatos (cada uno se valida con lo que NO usó para ajustarse):
  A. y0, y_inf por mínimos cuadrados sobre Y_db de Missaoui (10 condiciones del dominio) + Mendecka (260 °C, ancla).
  B. y0, y_inf por mínimos cuadrados sobre la regresión de Vallejo (Tabla 4) en los 8 residuos del catálogo y 5 condiciones.
Tras fijar y0, y_inf: d₁ = media de los d₁ que reproducen Urbanowska y Mendecka (el mismo procedimiento que el actual);
Missaoui queda fuera de muestra para la ED.

REGLA DE DECISIÓN (fijada antes de medir). Se adopta un candidato solo si cumple TODO:
  R1 rendimiento: mejora el error medio absoluto frente a la fuente de rendimiento que NO usó (A: Vallejo; B: MAPE de MY de
     Missaoui en el dominio) y también la que usó; |error| de Y_db de Mendecka ≤ 10 %; MAPE de la tendencia de Lombardi
     ≤ actual + 2 puntos; residuos de Owsianiak con el rendimiento dentro de la banda ≥ actual.
  R2 energía: VC n = 3 de ED (dejando uno fuera) ≤ actual + 2 puntos; MAPE del HHV de Missaoui (n = 10) ≤ actual + 2;
     MAPE de las métricas independientes ≤ actual + 2.
  R3 coherencia: en los residuos del catálogo y todo el dominio (500 puntos + 64 vértices), ninguna violación nueva de
     HHV_coherence, liq_elements, HHV_liq_low, HHV_liq_high, EY o char_O, y la fracción factible de cada residuo no baja
     más de 5 puntos.
Si cumplen los dos, se prefiere B (su validación en rendimiento es un dato primario no usado: Missaoui).
"""
import contextlib
import itertools
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "docs" / "entrenamiento"))
import numpy as np  # noqa: E402

from circula import catalog, model, pipeline, verificacion as V  # noqa: E402
import contraste_regresiones_htc as CR  # noqa: E402

KEYS = ("y0", "y_inf", "d1")


@contextlib.contextmanager
def params(**kw):
    """Cambia en memoria el valor por defecto de los parámetros (catalog.PARAMS y la copia de catalog.DEFAULTS["params"])."""
    dp = catalog.DEFAULTS.setdefault("params", {})
    old = {k: (catalog.PARAMS[k]["value"], dp.get(k, None), k in dp) for k in kw}
    try:
        for k, v in kw.items():
            catalog.PARAMS[k]["value"] = float(v)
            dp[k] = float(v)
        yield
    finally:
        for k, (v, d, had) in old.items():
            catalog.PARAMS[k]["value"] = v
            if had:
                dp[k] = d
            else:
                dp.pop(k, None)


def _miss_dom():
    return [r for r in V.MISS["rows"] if 30 <= r[0] <= 60]


def _feeds():
    out = {}
    for fid in CR.FEEDS:
        p = model.build_params(pipeline.merge_config({"feedstock": {"id": fid}}))
        ch = model.characterize(p)
        fs = catalog.FEEDSTOCKS[fid]["props"]
        f = dict(C=fs["C_pct"], H=fs["H_pct"], O=fs["O_pct"], N=fs["N_pct"], S=fs["S_pct"], HHV0=float(ch["HHV_db"]))
        X = np.array([[T, t, 7.0, 0.0, 0.0, 0.8] for T, t in CR.COND])
        my = np.array([CR.vallejo(f, T, t)[0] for T, t in CR.COND])
        hv = np.array([CR.vallejo(f, T, t)[1] for T, t in CR.COND])
        out[fid] = (p, X, my, hv)
    return out


FE = None


def _ydb_vallejo(y0, yi):
    """Y_db (%) de CIRCULA y MY de Vallejo en los 8 residuos × 5 condiciones."""
    a, b, h, hv = [], [], [], []
    for fid, (p, X, my, hvv) in FE.items():
        R = model.evaluate(X, {**p, "y0": y0, "y_inf": yi, "d1": catalog.PARAMS["d1"]["value"]}, with_lca_lcca=False)
        a.append(100 * R["Y_db"]); b.append(my); h.append(R["HHV_char_db_MJ_kg"]); hv.append(hvv)
    return np.concatenate(a), np.concatenate(b), np.concatenate(h), np.concatenate(hv)


def _ydb_miss_mend(y0, yi):
    c, pub = [], []
    for (t, T, r, my, _h) in _miss_dom():
        R = V._missaoui_point(t, T, r, params={"y0": y0, "y_inf": yi})[0]
        c.append(100 * float(R["Y_db"][0])); pub.append(my)
    R = V._mendecka_point(params={"y0": y0, "y_inf": yi})[0]
    c.append(100 * float(R["Y_db"][0])); pub.append(100 * V.MEND["Y_db"])
    return np.array(c), np.array(pub)


def ajustar(objetivo):
    best = None
    for y0 in np.arange(0.80, 0.9951, 0.005):
        for yi in np.arange(0.25, 0.7001, 0.005):
            if yi >= y0:
                continue
            if objetivo == "A":
                c, pub = _ydb_miss_mend(y0, yi)
            else:
                c, pub = _ydb_vallejo(y0, yi)[:2]
            sse = float(((c - pub) ** 2).sum())
            if best is None or sse < best[0]:
                best = (sse, float(y0), float(yi))
    return best[1], best[2]


def d1_recalibrado():
    d = V.d1_by_study()
    return float(np.mean([d["Urbanowska et al. (2020)"], d["Mendecka et al. (2020)"]])), d


def metricas():
    y0, yi = catalog.PARAMS["y0"]["value"], catalog.PARAMS["y_inf"]["value"]
    a, b, h, hv = _ydb_vallejo(y0, yi)
    c, pub = _ydb_miss_mend(y0, yi)
    B = V.balances()
    M = V.missaoui()
    return {
        "y0": y0, "y_inf": yi, "d1": catalog.PARAMS["d1"]["value"],
        "vallejo_MY_mae": float(np.mean(np.abs(a - b))), "vallejo_MY_bias": float(np.mean(a - b)),
        "vallejo_MY_dentro_2rmse": float(np.mean(np.abs(a - b) <= 2 * 5.93)),
        "vallejo_HHV_mae": float(np.mean(np.abs(h - hv))), "vallejo_HHV_dentro_2rmse": float(np.mean(np.abs(h - hv) <= 2 * 1.91)),
        "missaoui_MY_mape_dom": float(np.mean(np.abs(c[:-1] - pub[:-1]) / pub[:-1]) * 100),
        "missaoui_MY_bias_dom": float(np.mean((c[:-1] - pub[:-1]) / pub[:-1]) * 100),
        "mendecka_Ydb_err_pct": float((c[-1] - pub[-1]) / pub[-1] * 100),
        "lombardi_mape": B["mape_trend"],
        "owsianiak_Y_dentro": int(sum(bool(o["Y_inside"]) for o in B["owsianiak"])),
        "cv3_mape": M["mape_cv3"], "missaoui_HHV_mape": M["mape"], "mape_ind": B["mape_ind"], "mape_cv2": B["mape_cv"],
        "mape_benavente": B["benavente"]["mape"], "d1_por_estudio": M["d1"],
    }


def coherencia():
    rng = np.random.default_rng(0)
    lo, hi = np.array([180, 30, 5, 0, 0, 0.5]), np.array([250, 60, 10, 0.85, 0.7, 0.95])
    X = np.vstack([lo + (hi - lo) * rng.random((500, 6)), np.array(list(itertools.product(*zip(lo, hi))))])
    out = {}
    for fid in catalog.FEEDSTOCKS:
        p = model.build_params(pipeline.merge_config({"feedstock": {"id": fid}}))
        R = model.evaluate(X, p, with_lca_lcca=False)
        c = R["cons"]
        d = {k: int((c[k] > 1e-9).sum()) for k in ("HHV_coherence", "liq_elements", "HHV_liq_low", "HHV_liq_high", "EY", "char_O")
             if k in c}
        d["factible"] = float(np.mean(np.all(np.vstack([np.asarray(v) <= 1e-9 for v in c.values()]), axis=0)))
        out[fid] = d
    return out


def main():
    global FE
    FE = _feeds()
    res = {"actual": {**metricas(), "coherencia": coherencia()}}
    for cand in ("A", "B"):
        y0, yi = ajustar(cand)
        with params(y0=y0, y_inf=yi):
            d1, _ = d1_recalibrado()
            with params(d1=d1):
                res[cand] = {**metricas(), "coherencia": coherencia()}
    # aplicación de la regla
    act = res["actual"]
    for cand, no_usado, usado in (("A", "vallejo_MY_mae", "missaoui_MY_mape_dom"), ("B", "missaoui_MY_mape_dom", "vallejo_MY_mae")):
        r = res[cand]
        r1 = (r[no_usado] < act[no_usado] and r[usado] < act[usado] and abs(r["mendecka_Ydb_err_pct"]) <= 10
              and r["lombardi_mape"] <= act["lombardi_mape"] + 2 and r["owsianiak_Y_dentro"] >= act["owsianiak_Y_dentro"])
        r2 = (r["cv3_mape"] <= act["cv3_mape"] + 2 and r["missaoui_HHV_mape"] <= act["missaoui_HHV_mape"] + 2
              and r["mape_ind"] <= act["mape_ind"] + 2)
        viol = {f: {k: (act["coherencia"][f][k], v) for k, v in d.items()
                    if (k != "factible" and v > act["coherencia"][f][k])
                    or (k == "factible" and v < act["coherencia"][f][k] - 0.05)}
                for f, d in r["coherencia"].items()}
        viol = {f: v for f, v in viol.items() if v}
        r["regla"] = {"R1": bool(r1), "R2": bool(r2), "R3": not viol, "R3_detalle": viol, "adoptable": bool(r1 and r2 and not viol)}
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    if out:
        out.write_text(json.dumps(res, indent=1, default=float, ensure_ascii=False), encoding="utf-8")
    keys = ("y0", "y_inf", "d1", "vallejo_MY_mae", "vallejo_MY_bias", "vallejo_MY_dentro_2rmse", "vallejo_HHV_mae",
            "vallejo_HHV_dentro_2rmse", "missaoui_MY_mape_dom", "missaoui_MY_bias_dom", "mendecka_Ydb_err_pct",
            "lombardi_mape", "owsianiak_Y_dentro", "cv3_mape", "missaoui_HHV_mape", "mape_ind", "mape_cv2", "mape_benavente")
    print(f"{'métrica':26s} {'actual':>9s} {'A':>9s} {'B':>9s}")
    for k in keys:
        print(f"{k:26s} " + " ".join(f"{res[c][k]:9.3f}" for c in ("actual", "A", "B")))
    for c in ("A", "B"):
        print(c, res[c]["regla"])
    print("factible actual:", {f: round(d["factible"], 3) for f, d in res["actual"]["coherencia"].items()})


if __name__ == "__main__":
    main()

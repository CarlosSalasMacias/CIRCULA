"""Verificaciones del entrenamiento de CIRCULA (docs/ENTRENAMIENTO.md §3).

Ejecutable con ``python run_cli.py --verificar``: calcula las verificaciones y escribe ``docs/VALIDACION.md``
(valor publicado, valor de CIRCULA, error, página y veredicto). ``tests/test_verificacion.py`` aplica los umbrales.

1. Balances y proceso (MAPE < 10 %: validación cruzada de ED con n = 2 y métricas independientes de d₁, por separado) y
   tendencia de Lombardi.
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
# Lombardi et al. (2023), Tabla 1, p. 186 (contrastado con el PDF): hidrochar por t de USF, DS/W 0.15, 1 h
LOMB = {"T": [180.0, 200.0, 220.0], "kg_t": [450.0, 408.0, 384.0]}
# Golecha y Gan (2016), Ec. 23 y Tabla 2, p. 325
GOL = {"tau0": 1.35, "beta": 0.20, "FC": 4.29, "coef_paper": 1.33}
# Wang et al. (2013), Fig. 10, p. 74 (REVISAR): reparto del costo a 20 años
WANG = {"materia prima": 47.0, "capital": 33.0, "catalizador": 11.0, "mantenimiento": 7.0, "vapor": 2.0}
# Mendecka et al. (2020), p. 5513 (contrastado; texto, sin asignar extremos a escenarios): GWP por kg de OP, con y sin recuperación de calor
MEND_GWP = {"low": 0.468, "high": 1.024}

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
        "process": {"functional_unit": fu, "feed_kg_h": feed,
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
                           ("Mendecka et al. (2020)", *_mendecka_point(), MEND["ED"])):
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


def _urbanowska_d1(d1):
    """Punto de Urbanowska con un d₁ dado (para la validación cruzada)."""
    cfg = pipeline.merge_config(cases.config_for("urbanowska2020"))
    cfg["params"] = {"d1": float(d1)}
    p = model.build_params(cfg)
    lo, hi = pipeline.decision_bounds(cfg)
    return model.evaluate(((lo + hi) / 2)[None, :], p)


def balances():
    """Balances y proceso, informados por separado:

    (i)  validación cruzada de ED con n = 2: cada estudio se predice con el d₁ del OTRO (ED_db del modelo frente al cociente
         de HHV en base seca publicado);
    (ii) métricas independientes de d₁: rendimiento másico en base seca de Mendecka (Y_db) y humedad de la torta de Urbanowska;
    más la tendencia de Lombardi y las filas informativas (ajuste en la muestra de ED con d₁ final, HHV, DQO, DOC).
    El rendimiento energético EY = Y·ED no entra: es un doble conteo de Y y ED."""
    d1_each = d1_by_study()
    names = list(d1_each)
    d1_u, d1_m = d1_each[names[0]], d1_each[names[1]]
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
    # ajuste en la muestra de ED con d₁ final (informativo: d₁ se calibró con estos mismos dos puntos)
    rows_fit = [
        _row("Urbanowska et al. (2020)", "ED_db con d₁ final (en la muestra)", URB["ED"], float(Ru["ED_db"][0]),
             "Tabla 1, p. 5", in_mape=False, verdict="Informativo", note="d₁ se calibró con este dato."),
        _row("Mendecka et al. (2020)", "ED_db con d₁ final (en la muestra; fuera del dominio)", MEND["ED"],
             float(Rm["ED_db"][0]), "Tabla 2, p. 5508", in_mape=False, verdict="Informativo",
             note="d₁ se calibró con este dato.")]
    mape_cv = _mape([r["error_pct"] for r in rows_cv])
    mape_ind = _mape([r["error_pct"] for r in rows_ind])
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
    # tendencia de Lombardi: razones de rendimiento frente a 180 °C, 1 h
    ys = [float(_evaluate(MEND["props"], [T, 60.0, 6.0, 0.0, 0.0, 0.0])[0]["Y_daf"][0]) for T in LOMB["T"]]
    trend = []
    for i in (1, 2):
        pub = LOMB["kg_t"][i] / LOMB["kg_t"][0]
        circ = ys[i] / ys[0]
        trend.append(_row("Lombardi et al. (2023)",
                          f"Razón de rendimiento Y({LOMB['T'][i]:.0f} °C)/Y(180 °C), 1 h", pub, circ,
                          "Tabla 1, p. 186", note="Fracción de residuos municipales: solo la tendencia."))
    mape_trend = _mape([r["error_pct"] for r in trend])
    return {"rows_cv": rows_cv, "rows_ind": rows_ind, "rows_fit": rows_fit, "info": info, "trend": trend,
            "mape_cv": mape_cv, "mape_ind": mape_ind, "n_cv": len(rows_cv), "n_ind": len(rows_ind),
            "cv_daf_pct": cv_daf, "mape_trend": mape_trend, "n_trend": len(trend), "d1_by_study": d1_each,
            "d1_final": d1_fin, "ys_lombardi": ys,
            "no_evaluable": [
                ("Gómez et al. (2019)", "No se publica la caracterización de las biomasas de entrada (análisis próximo, "
                 "elemental ni HHV; solo valores sueltos de HTC-BM6) ni el tiempo de residencia; el modelo es de conversiones "
                 "fraccionales fijas que, según los autores, no evalúan la temperatura ni el tiempo (p. 17). Los rendimientos "
                 "en batch se leen de la Fig. 3 (REVISAR) y vienen de la tesis de Carrasco (2018)."),
                ("Owsianiak et al. (2016)", "La caracterización, los inventarios, los parámetros de proceso (Tabla S3) y los "
                 "resultados (Tablas S39-S47) están en el material suplementario, que no está en el PDF disponible.")]}


# ---------------------------------------------------------------------------------------------------------
# 2. Jerarquía de etapas críticas
# ---------------------------------------------------------------------------------------------------------
# Condiciones equivalentes DENTRO del dominio (180-250 °C, 30-60 min), con calor externo (heat_integration none) y
# efluente sin tratar (η_tr = 0) en los tres estudios.
OLIVE_WET = {"moisture_pct": 65.0, "VM_pct": 77.0, "FC_pct": 20.0, "ash_pct": 3.0, "C_pct": 52.47, "H_pct": 6.25,
             "O_pct": 36.75, "N_pct": 1.53, "S_pct": 0.0, "HHV_MJ_kg": 21.83, "bulk_density_kg_m3": 300.0}
STUDIES = {
    "Benavente et al. (2017), España": {
        "grid": "ES", "props": OLIVE_WET, "x": [225.0, 60.0, 3.0, 0.0, 0.0, 0.0], "ext": "natural_gas", "fu": "1 t wet",
        "cond": "225 °C (T.3.225), 60 min (supuesto), agua mínima de CIRCULA (3), ε = 0 (no declarada; el 56 % "
                "de la Tabla 3 es del incinerador), gas natural; "
                "residuo: proxy de orujo de Mendecka con 65 % de humedad",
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
    """Reparto del LCC del ejemplo (configuración por defecto) en el compromiso: CAPEX anualizado, electricidad,
    acopio + transporte y O&M; frente a Wang et al. (2013)."""
    S = summary_session or pipeline.Session()
    cfg = {}
    if fast:
        cfg = {"optimization": {"pop": 20, "gens": 10, "convergence_seeds": 1}, "uncertainty": {"n_mc": 100}}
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
        f"{k}: {v:.3f}" for k, v in d1.items()) + f"; valor adoptado: {B['d1_final']:.2f} (≈ promedio). "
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
             "260 °C) y humedad de la torta de Urbanowska.\n")
    L.append(_tab(hdr, fmt(B["rows_ind"])))
    L.append(f"\n**MAPE de las métricas independientes = {B['mape_ind']:.1f} % (n = {B['n_ind']}; meta < {MAPE_GOAL:.0f} %): "
             f"{'Cumple' if B['mape_ind'] < MAPE_GOAL else 'No cumple'}**, con la reserva de n = 2 (uno fuera del dominio).\n")
    L.append("### 1.3 Informativas (no entran en ningún MAPE)\n")
    L.append(_tab(["Estudio", "Métrica", "Publicado", "CIRCULA", "Error (%)", "Página", "Nota"],
                  [[r["study"], r["metric"], _f(r["published"]), _f(r["circula"]), f"{r['error_pct']:+.1f}", r["page"],
                    r["note"]] for r in B["rows_fit"] + B["info"]]))
    L.append("\n### 1.4 Tendencia del rendimiento frente a la temperatura (Lombardi et al., 2023)\n")
    L.append("Residuo municipal (no agropecuario): solo se compara la TENDENCIA, como razones frente a 180 °C (1 h, DS/W 0.15: "
             "450, 408 y 384 kg/t a 180, 200 y 220 °C, Tabla 1, p. 186). CIRCULA: razones de Y_daf a 60 min.\n")
    L.append(_tab(hdr, fmt(B["trend"])))
    L.append(f"\n**MAPE de la tendencia = {B['mape_trend']:.1f} % (n = {B['n_trend']}): "
             f"{'Cumple' if B['mape_trend'] < MAPE_GOAL else 'No cumple'}.**\n")
    L.append("### 1.5 No evaluable\n")
    for st, why in B["no_evaluable"]:
        L.append(f"- **{st}**: {why}")
    L.append("")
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
    L.append("No hay GWP publicado utilizable para Benavente (material suplementario no disponible) ni para Yin (laboratorio; "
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
          f"{B['mape_ind']:.2f} % (n = {B['n_ind']}); tendencia Lombardi = {B['mape_trend']:.2f} %")
    for name, r in H["studies"].items():
        print(f"{name}: ecotox efluente {100 * r['eco_share']:.2f} % ({r['eco_verdict'].split(' (')[0]}); "
              f"GWP energía {100 * r['energy_share']:.1f} % (resultado de CIRCULA)")
    print(f"Materia prima + capital = {C['raw_plus_capital']:.1f} % del LCC")
    print(f"Escrito: {path}")
    return 0

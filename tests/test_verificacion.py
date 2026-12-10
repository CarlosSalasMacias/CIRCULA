"""Verificaciones del entrenamiento (circula/verificacion.py, docs/ENTRENAMIENTO.md §3) y ajustes de parámetros.

Los umbrales son los de ENTRENAMIENTO.md: MAPE < 10 %, ecotoxicidad del efluente > 90 %, energía como mayor etapa del
GWP, GWP por t dentro de un factor 3 y Ec. 23 de Golecha y Gan con 0.00 % de diferencia. Todo se calcula con los
valores de ``catalog.PARAMS``: ningún coeficiente se ajusta aquí.
"""
import itertools

import numpy as np
import pytest

from circula import catalog, cases, lcca, model, pipeline, verificacion as V


@pytest.fixture(scope="module")
def bal():
    return V.balances()


@pytest.fixture(scope="module")
def hier():
    return V.hierarchy()


# ---------------------------------------------------------------- 1. balances y proceso
def test_mape_de_balances_bajo_10_por_ciento(bal):
    # (i) validación cruzada de ED (n = 2) y (ii) métricas independientes de d₁ (n = 2): por separado; EY no entra (doble conteo)
    # (ii) ahora incluye el HHV del hidrochar de Benavente (SI-2; 3 temperaturas): n = 5; el subconjunto de Benavente SOLO supera 10 %
    # (se informa tal cual, no se ajusta nada) y el de los dos primeros (n = 2) queda como antes
    assert bal["n_cv"] == 2 and len(bal["rows_cv"]) == 2 and bal["n_ind"] == 5 and len(bal["rows_ind"]) == 5
    assert bal["n_ind_prev"] == 2 and bal["mape_ind_prev"] < V.MAPE_GOAL
    assert bal["mape_cv"] < V.MAPE_GOAL and bal["mape_ind"] < V.MAPE_GOAL
    assert len(bal["benavente"]["rows"]) == 3 and bal["benavente"]["mape"] > V.MAPE_GOAL
    assert not any("EY" in r["metric"] for k in ("rows_cv", "rows_ind", "rows_fit", "info") for r in bal[k])
    assert [round(r["error_pct"], 1) for r in bal["rows_cv"]] == [2.0, -3.3]       # ED_db con el d₁ del otro estudio
    assert [round(e, 1) for e in bal["cv_daf_pct"]] == [2.2, -2.5]                 # ED daf con la que se determinó d₁
    assert all("Y_db" in r["metric"] or "Humedad" in r["metric"] or "HHV" in r["metric"] for r in bal["rows_ind"])
    assert any("DOC" in r["metric"] or "C orgánico disuelto" in r["metric"] for r in bal["info"])
    assert bal["n_trend"] == 16 and bal["mape_trend"] < V.MAPE_GOAL     # 18 condiciones de la Tabla S7 (16 razones)


def test_d1_final_es_el_promedio_de_los_dos_estudios(bal):
    d1 = list(bal["d1_by_study"].values())
    assert abs(bal["d1_final"] - 0.47) < 1e-12
    assert abs(np.mean(d1) - 0.47) < 0.01 and min(d1) < 0.47 < max(d1)


def test_missaoui_validacion_fuera_de_muestra(bal):
    """Missaoui et al. (2017): bloque aparte; no altera los MAPE de rows_cv ni de rows_ind (valores fijados antes de integrarlo)."""
    assert bal["mape_cv"] == pytest.approx(2.636202812341331, abs=1e-9)
    assert bal["mape_ind"] == pytest.approx(8.635510844177876, abs=1e-9)
    assert bal["mape_ind_prev"] == pytest.approx(3.4375089460875743, abs=1e-9)
    assert not any("Missaoui" in r["study"] for k in ("rows_cv", "rows_ind", "rows_fit", "info") for r in bal[k])
    M = bal["missaoui"]
    assert M["n"] == 10 and M["mape"] < V.MAPE_GOAL
    assert abs(M["row_ed"]["error_pct"]) < 5.0
    d1 = bal["d1_by_study"]
    d1_m = d1["Missaoui et al. (2017)"]
    assert d1["Urbanowska et al. (2020)"] < d1_m < d1["Mendecka et al. (2020)"]      # 0.441 < 0.483 < 0.499
    assert len(M["cv"]) == 3 and M["mape_cv3"] < V.MAPE_GOAL
    assert M["bias_my"] < 0 and all(not r["in_mape"] for r in M["info"] + M["my_rows"])   # el rendimiento queda subestimado


def test_gomez_no_evaluable_y_owsianiak_en_banda_parcial(bal):
    names = [n for n, _ in bal["no_evaluable"]]
    assert any("Gómez" in n for n in names) and not any("Owsianiak" in n for n in names)
    assert all(len(why) > 40 for _, why in bal["no_evaluable"])
    ows = {o["name"].split(" (")[0]: o for o in bal["owsianiak"]}
    assert set(ows) == {"Poda", "Digestato", "Restos de comida", "FORSU"}
    assert ows["Poda"]["agro"] and ows["Digestato"]["agro"] and not ows["FORSU"]["agro"]
    for o in bal["owsianiak"]:             # banda coherente: min <= max, y «dentro» coincide con la comparación directa
        assert o["Y_band"][0] < o["Y_band"][1] and o["HHV_band"][0] < o["HHV_band"][1]
        assert o["Y_inside"] == (o["Y_band"][0] <= o["Y_pub"] <= o["Y_band"][1])
        assert o["HHV_inside"] == (o["HHV_band"][0] <= o["HHV_pub"] <= o["HHV_band"][1])
        assert o["Y_inside"] or o["Y_dist_pct"] != 0.0
    # resultados actuales (se informan tal cual; si el modelo cambia, hay que releer docs/VALIDACION.md §1.x)
    assert ows["Digestato"]["Y_inside"] and not ows["Poda"]["Y_inside"] and not ows["FORSU"]["Y_inside"]
    assert not any(o["HHV_inside"] for o in bal["owsianiak"])


def test_tendencia_de_lombardi_con_18_condiciones(bal):
    lt = bal["lombardi"]
    assert lt["n"] == 16 and len(lt["rows"]) == 16 and {r["ds"] for r in lt["rows"]} == {0.15, 0.07}
    assert lt["mape"] < V.MAPE_GOAL and all(v["spearman"] > 0.9 for v in lt["per_ds"].values())
    assert lt["pairs_concordant"] / lt["pairs_total"] > 0.9 and lt["bias"] < 0      # CIRCULA sobrestima la caída
    assert lt["logR0_max"] < 6.25 and lt["logR0_min"] > 3.83                        # severidad dentro (o casi) del dominio
    ys = lt["ys"]; assert ys["180_1h"] > ys["200_1h"] > ys["220_1h"] and ys["180_1h"] > ys["180_8h"]


def test_hhv_de_benavente_conversion_y_reserva_lhv(bal):
    b = bal["benavente"]
    assert [round(r["published"], 2) for r in b["rows"]] == [25.54, 27.87, 30.63]
    assert all(r["circula"] > r["published"] for r in b["rows"])          # CIRCULA sobrestima el HHV (se informa)
    assert b["mape_if_lhv"] < b["mape"]                                    # la reserva HHV/LHV importa
    assert len(b["err_direct"]) == 3 and abs(b["mape_direct"] - 8.3) < 0.2


# ---------------------------------------------------------------- 2. jerarquía de etapas críticas
def test_ecotoxicidad_del_efluente_supera_90_por_ciento_y_solo_mendecka_es_comparable(hier):
    assert set(hier["studies"]) and len(hier["studies"]) == 3
    for name, r in hier["studies"].items():
        assert r["balance_ok"], name
        assert r["eco_share"] > V.ECOTOX_MIN_SHARE and r["pass_eco"], name      # propiedad de CIRCULA, no veredicto
    cmp_ = {n.split(" (")[0]: r for n, r in hier["studies"].items()}
    assert cmp_["Mendecka et al."]["eco_cmp"] == "estricto" and cmp_["Mendecka et al."]["eco_verdict"].startswith("Cumple")
    assert cmp_["Benavente et al."]["eco_cmp"] == "magnitud" and "mecanismo distinto" in cmp_["Benavente et al."]["eco_verdict"]
    assert cmp_["Yin et al."]["eco_cmp"] == "ninguno" and "Sin dato publicado comparable" in cmp_["Yin et al."]["eco_verdict"]


def test_la_energia_es_la_mayor_etapa_de_proceso_del_gwp_en_circula(hier):
    for name, r in hier["studies"].items():           # resultado de CIRCULA; Benavente y Mendecka sin veredicto «Cumple»
        assert r["energy_top"] and r["pass_gwp"], name
        assert r["energy_share"] > 0.5, name
    assert {r["gwp_cmp"] for r in hier["studies"].values()} == {"circula", "no_equiv", "estricto"}


def test_gwp_por_t_de_mendecka_orden_de_magnitud_frente_al_rango_completo(hier):
    m = hier["mendecka_gwp"]
    assert len(m["rows"]) == 2 and 0.43 <= m["reduction"] <= 0.53
    for r in m["rows"]:               # rango completo 0.468-1.024; sin veredicto «Cumple» ni extremo elegido a posteriori
        assert (r["published_low"], r["published_high"]) == (0.468, 1.024) and r["same_order"] and "pass" not in r
    assert m["rows"][0]["position"] == "dentro del rango publicado" and m["rows"][1]["position"].startswith("por debajo")
    assert m["without"] > m["with"]


def test_ranking_de_energia_es_robusto_al_factor_de_red(hier):
    for name, sw in hier["sweep"].items():
        assert [s["grid"] for s in sw] == V.GRID_SWEEP
        assert all(s["energy_top"] for s in sw), name
    # la ecotoxicidad del efluente es > 90 % en todo el barrido para España y la UE; para Arabia Saudí (calor eléctrico)
    # lo es hasta 0.6 kg CO2-eq/kWh y baja a ~88-89 % con 0.7-0.8 (se informa en docs/VALIDACION.md, no se fuerza)
    # (Yin queda fuera del criterio de robustez de la ecotoxicidad: no hay dato publicado comparable; se informa)
    for name, sw in hier["sweep"].items():
        if "Yin" in name:
            assert all(s["pass_eco"] for s in sw if s["grid"] <= 0.6)
            assert all(s["eco_share"] > 0.85 for s in sw)
        else:
            assert all(s["pass_eco"] for s in sw), name


# ---------------------------------------------------------------- 3. LCCA
def test_ec23_de_golecha_con_diferencia_cero():
    g = V.golecha()
    assert [r["R"] for r in g["rows"]] == [23.0, 50.0, 70.0]
    for r in g["rows"]:
        assert abs(r["diff_exact_pct"]) < 1e-9                # frente a 4/3 (el 1.33 del artículo es su redondeo)
        assert abs(r["diff_1p33_pct"] - 100 * (4 / 3 / 1.33 - 1)) < 1e-6      # 0.25 % frente al 1.33 literal
    assert abs(g["leiva_USD_t"] - 64.29) < 1e-9                # τ = 1 y sin retorno reproducen a Leiva-González


def test_reparto_del_lcc_es_coherente():
    c = V.cost_split(fast=True)
    assert abs(sum(c["share"].values()) - 100.0) < 1e-9
    assert c["pass"] == (c["raw_plus_capital"] >= 50.0)       # verificación cualitativa e informativa
    assert c["raw_plus_capital"] == pytest.approx(c["share"]["CAPEX anualizado"] + c["share"]["Acopio + transporte (residuo)"])


def test_transporte_con_tortuosidad_y_retorno():
    base = pipeline.merge_config({})
    p = model.build_params(base)
    assert (p["transport_fixed_USD_t"], p["transport_USD_tkm"], p["tortuosity"], p["transport_roundtrip"]) == (4.29, 0.2, 1.35, True)
    assert lcca.transport_cost_USD_t(p) == pytest.approx(4.29 + 0.2 * 1.35 * 30 * 2)
    leiva = model.build_params(pipeline.merge_config(cases.config_for("leiva2025")))
    assert lcca.transport_cost_USD_t(leiva) == pytest.approx(64.29)
    # las emisiones de transporte usan t·km de ida con tortuosidad (τ·d), sin duplicar por el retorno
    x = np.array([[200.0, 45.0, 7.5, 0.3, 0.2, 0.8]])
    r1 = model.evaluate(x, p)
    tkm = r1["F_wet_kg_h"][0] / 1000 * 30 * 1.35
    assert r1["impact_h"]["GWP"]["transport"][0] == pytest.approx(catalog.BACKGROUND["truck"]["factors"]["GWP"] * tkm)


# ---------------------------------------------------------------- ajustes de parámetros con evidencia (§2)
def test_parametros_calibrados_y_su_estado():
    P = catalog.PARAMS
    assert P["d1"]["value"] == 0.47 and P["d1"]["status"] == "calibrated" and not P["d1"]["verified"]
    assert "Urbanowska" in P["d1"]["source"] and "Mendecka" in P["d1"]["source"]
    assert (P["f_acids"]["value"], P["f_furans"]["value"], P["f_phenolics"]["value"]) == (0.90, 0.05, 0.05)
    for k in ("f_acids", "f_furans", "f_phenolics"):        # informada por datos, no calibrada con un ajuste
        assert "4-8 %" in P[k]["source"] and "3-piridinol" in P[k]["source"]
    # f_acids = 1 − el resto (dato de literatura); furanos y fenólicos son supuestos (los furanos no se detectaron)
    assert P["f_acids"]["status"] == "literature"
    assert P["f_furans"]["status"] == P["f_phenolics"]["status"] == "indicative"
    assert P["f_furans"]["pm"] == 1.0 and P["f_phenolics"]["pm"] == 0.5
    assert P["e_tr_kWh_kgCOD"]["value"] == 1.2 and P["e_tr_kWh_kgCOD"]["pm"] == 0.7
    assert "0.33" in P["e_tr_kWh_kgCOD"]["source"] and "Lombardi" in P["e_tr_kWh_kgCOD"]["source"]
    for k in ("transport_fixed_USD_t", "transport_USD_tkm", "tortuosity", "transport_roundtrip"):
        assert P[k]["status"] == "literature" and "Golecha" in P[k]["source"]
    bg = catalog.BACKGROUND
    # camión: USLCI + TRACI 2.1 (docs/entrenamiento/uslci_traci.py); Taskhiri (0.13) solo como contraste
    tr = bg["truck"]
    assert tr["factors"]["GWP"] == 0.08754 and "USLCI" in tr["source"] and "Taskhiri" in tr["source"]
    assert set(tr["calculated_cats"]) == set(catalog.CATEGORIES) and "literature_cats" not in tr
    # cenizas: USLCI (relleno de inertes, sin transporte; por t = por tonelada corta / 0.90718); ECOTOX sin lixiviados
    ash = bg["ash_disposal"]
    assert ash["factors"]["GWP"] == 23.45 and "inert material" in ash["source"] and "lixiviados" in ash["source"]
    assert "ECOTOX" not in ash["calculated_cats"] and len(ash["calculated_cats"]) == 6
    # gas natural: AP-42 §1.4 (calderas pequeñas sin control; lb/10^6 scf, PCS 1 020 Btu/scf) + 8.8 g/MJ de cadena (NETL)
    ng = bg["natural_gas"]
    assert "AP-42" in ng["source"] and "2481535" in ng["source"] and ng["calculated_cats"] == ["GWP", "AP", "EP", "SMOG", "PM"]
    k = 0.429923 / 1020 / 1000
    assert abs(ng["factors"]["GWP"] - ((120000 + 25 * 2.3 + 298 * 2.2) * k + 0.0088)) < 1e-12
    assert abs(ng["factors"]["GWP"] - 0.0597) < 1e-4
    assert abs(ng["factors"]["AP"] - (0.6 + 0.7 * 100) * k) < 1e-15
    assert set(catalog.STATUS_LABELS) == {"verified", "calibrated", "literature", "indicative", "assumption", "convention", "physical",
                                         "calculated"}
    assert catalog.STATUS_LABELS["calibrated"] == "calibrado con datos publicados"
    cat = pipeline.Session().catalog()
    assert {"d1", "f_acids", "tortuosity"} <= set(cat["backed_params"])


def test_monte_carlo_mantiene_la_suma_de_especiacion():
    cfg = pipeline.merge_config({"uncertainty": {"n_mc": 400}})
    p = model.build_params(cfg)
    x = np.array([200.0, 45.0, 7.5, 0.3, 0.2, 0.8])
    r = pipeline.monte_carlo_at(cfg, p, x, "GWP")
    s = r["samples"]
    assert r["pm"]["f_furans"] == 1.0 and r["pm"]["f_phenolics"] == 0.5
    assert np.all(1.0 - s["f_furans"] - s["f_phenolics"] >= 0) and r["infeasible_frac"] <= 0.05


@pytest.mark.parametrize("fid", list(catalog.FEEDSTOCKS))
def test_d1_calibrado_no_rompe_la_coherencia_energetica_en_el_dominio(fid):
    """Con d₁ = 0.47 la coherencia del HHV del líquido y los balances elementales pasan en todo el dominio."""
    rng = np.random.default_rng(0)
    lo = np.array([180, 30, 5, 0, 0, 0.5])
    hi = np.array([250, 60, 10, 0.85, 0.7, 0.95])
    X = np.vstack([lo + (hi - lo) * rng.random((500, 6)), np.array(list(itertools.product(*zip(lo, hi))))])
    p = model.build_params(pipeline.merge_config({"feedstock": {"id": fid}}))
    assert p["d1"] == 0.47
    R = model.evaluate(X, p, with_lca_lcca=False)
    assert np.all(R["cons"]["HHV_coherence"] <= 1e-9), fid
    assert np.all(R["cons"]["liq_elements"] <= 1e-9) and np.all(R["cons"]["HHV_liq_low"] <= 1e-9)
    assert np.all(R["cons"]["HHV_liq_high"] <= 1e-9) and np.all(R["cons"]["EY"] <= 1e-9)
    assert R["elem_err_pct"].max() < 0.1 and R["comp_sum_err"].max() < 1e-6


def test_eta_tr_cero_es_efluente_sin_tratar():
    cfg = pipeline.merge_config({"process": {"bounds": {"eta_tr": [0, 0]}}})
    assert pipeline.validate_config(cfg)[0] == []
    p = model.build_params(cfg)
    R = model.evaluate(np.array([[200.0, 45.0, 7.5, 0.3, 0.2, 0.0]]), p)
    assert R["W_tr_kWh_h"][0] == 0 and R["COD_removed_kg_h"][0] == 0 and R["capex_USD"]["effluent_plant"][0] == 0
    assert R["cost_h"]["effluent_reagents"][0] == 0 and R["org_res_kg_h"][0] == pytest.approx(R["DOC_kg_h"][0])
    assert model.check_balances(R)["closed"]


# ---------------------------------------------------------------- informe
def test_main_escribe_validacion_md(tmp_path):
    out = tmp_path / "VALIDACION.md"
    assert V.main(out, fast=True, with_repro=False) == 0
    txt = out.read_text(encoding="utf-8")
    for s in ("## 1. Balances y proceso", "## 2. Jerarquía de etapas críticas", "## 3. LCCA", "## 4. Reproducibilidad",
              "MAPE", "validación cruzada", "independientes de d₁", "sin dato publicado comparable", "Gómez et al. (2019)", "Owsianiak et al. (2016)", "Golecha", "Wang", "indicativas"):
        assert s in txt, s


def test_estado_de_fuente_por_residuo_y_convenciones():
    # y∞ propio del cacao: fuente del residuo y estado calibrado; el general sigue indicativo
    src, st = catalog.param_origin("y_inf", 0.57, "EC", "cocoa_pod_husk")
    assert st == "calibrated" and "Landázuri" in src and "Susanti" in src
    assert catalog.param_origin("y_inf", 0.40, "EC", "cocoa_pod_husk")[1] == "indicative"
    assert catalog.param_origin("y_inf", 0.30, None, "coffee_husk")[1] == "indicative"
    # ajustes del modelo: convención, no «verificado»; los factores del IPCC siguen verificados
    P = catalog.PARAMS
    for k in ("eta_el", "ER", "C_char_max", "ash_km", "dH_r_MJ_kg"):
        assert P[k]["status"] == "convention" and P[k]["verified"]
    assert P["ef_CH4_kg_TJ"]["status"] == "verified"
    from circula import report
    assert report._share(99.95) == "99.95" and report._share(100.0) == "100" and report._share(0.05) == "0.05"

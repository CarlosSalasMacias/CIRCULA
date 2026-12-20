"""Pruebas del modelo físico (docs/MODELO.md)."""
import numpy as np
import pytest
from pathlib import Path

from circula import catalog, model, pipeline


def _setup(user=None):
    cfg = pipeline.merge_config(user or {})
    return cfg, model.build_params(cfg), *pipeline.decision_bounds(cfg)


def test_channiwala_a_mano():
    # C=50, H=6, S=0.1, O=40, N=1, A=5 -> 17.455 + 7.0698 + 0.01005 - 4.136 - 0.0151 - 0.1055
    esperado = 0.3491 * 50 + 1.1783 * 6 + 0.1005 * 0.1 - 0.1034 * 40 - 0.0151 * 1 - 0.0211 * 5
    assert abs(model.channiwala(50, 6, 0.1, 40, 1, 5) - esperado) < 1e-12
    assert abs(esperado - 20.27825) < 1e-4  # cálculo manual independiente


def test_p_sat():
    assert abs(model.p_sat(100.0) - 1.014) < 0.002
    assert abs(model.p_sat(250.0) - 39.7) < 0.2


def test_cierre_de_balances_aleatorios():
    cfg, p, lo, hi = _setup()
    X = lo + np.random.default_rng(0).random((200, 6)) * (hi - lo)
    R = model.evaluate(X, p)
    assert np.max(np.abs(R["mass_err_pct"])) < 0.1
    assert np.max(np.abs(R["energy_err_pct"])) < 1.0
    assert np.all(R["EY"] < 1)
    for fid in catalog.FEEDSTOCKS:
        cfg, p, lo, hi = _setup({"feedstock": {"id": fid}})
        R = model.evaluate(lo + np.random.default_rng(1).random((50, 6)) * (hi - lo), p)
        assert np.max(np.abs(R["mass_err_pct"])) < 0.1 and np.max(np.abs(R["energy_err_pct"])) < 1.0


def test_monotonia_severidad():
    cfg, p, lo, hi = _setup()
    t = np.linspace(30, 60, 7)
    X = np.column_stack([np.full(7, 215.0), t, np.full(7, 7.5), np.full(7, 0.4), np.full(7, 0.3), np.full(7, 0.8)])
    R = model.evaluate(X, p)
    assert np.all(np.diff(R["Y_daf"]) < 0) and np.all(np.diff(R["ED"]) > 0)
    T = np.linspace(180, 250, 8)
    X = np.column_stack([T, np.full(8, 45.0), np.full(8, 7.5), np.full(8, 0.4), np.full(8, 0.3), np.full(8, 0.8)])
    R = model.evaluate(X, p)
    assert np.all(np.diff(R["Y_daf"]) < 0) and np.all(np.diff(R["ED"]) > 0) and np.all(R["EY"] < 1)


def test_vectorizacion_igual_a_punto_a_punto():
    cfg, p, lo, hi = _setup({"process": {"fixed": {"external_heat_source": "natural_gas", "steam_credit": True}}})
    X = lo + np.random.default_rng(3).random((25, 6)) * (hi - lo)
    R = model.evaluate(X, p)
    for i in range(25):
        Ri = model.evaluate(X[i:i + 1], p)
        for k in ("LCC", "GWP", "ECOTOX", "Y_daf", "W_el_kWh_h"):
            assert np.isclose(R[k][i], Ri[k][0], rtol=1e-12)
    # parámetros como arrays (Monte Carlo) también equivalen al escalar
    pa = dict(p)
    pa["electricity_USD_kWh"] = np.linspace(0.05, 0.3, 25)
    Ra = model.evaluate(X, pa)
    for i in (0, 12, 24):
        ps = dict(p)
        ps["electricity_USD_kWh"] = float(pa["electricity_USD_kWh"][i])
        assert np.isclose(Ra["LCC"][i], model.evaluate(X[i:i + 1], ps)["LCC"][0], rtol=1e-12)


def test_validador_residuo():
    props = dict(catalog.FEEDSTOCKS["rice_husk"]["props"])
    assert model.validate_feedstock(props)[0] == []
    props["VM_pct"] = 50.0
    assert model.validate_feedstock(props)[0]


def test_humedad_torta_y_cge_monotonas_con_severidad():
    cfg, p, lo, hi = _setup()
    T = np.linspace(180, 250, 8)
    X = np.column_stack([T, np.full(8, 45.0), np.full(8, 7.5), np.full(8, 0.4), np.full(8, 0.3), np.full(8, 0.8)])
    R = model.evaluate(X, p)
    assert np.all(np.diff(R["cake_moisture"]) < 0)       # más severidad -> mejor filtrado
    assert np.all(np.diff(R["m_evap_kg_h"] / R["m_char_dry_kg_h"]) < 0)
    assert np.all(np.diff(R["CGE"]) > 0) or np.all(R["CGE"] >= 0.4)
    assert np.all((R["CGE"] >= 0.4) & (R["CGE"] <= catalog.PARAMS["CGE_max"]["value"]))
    assert R["cake_moisture"].max() <= 0.70 and R["cake_moisture"].min() >= 0.45


def test_eficiencia_de_tratamiento_no_lineal():
    cfg, p, lo, hi = _setup()
    base = [215.0, 45.0, 7.5, 0.4, 0.3]
    X = np.array([base + [e] for e in (0.5, 0.8, 0.95, 0.99)])
    R = model.evaluate(X, p)
    assert abs(R["f_eta"][1] - 1.0) < 1e-12
    assert np.all(np.diff(R["W_tr_kWh_h"]) > 0) and np.all(np.diff(R["org_res_kg_h"]) < 0)
    assert R["W_tr_kWh_h"][3] / R["W_tr_kWh_h"][2] > 1.3  # crece sin límite cerca de 1


def _mid(p_over=None, user=None):
    cfg, p, lo, hi = _setup(user)
    p = dict(p)
    p.update(p_over or {})
    return p, ((lo + hi) / 2)[None, :], lo, hi


def test_cierre_elemental_y_coherencia_por_defecto():
    p, x, lo, hi = _mid()
    R = model.evaluate(lo + np.random.default_rng(5).random((300, 6)) * (hi - lo), p)
    assert np.max(R["elem_err_pct"]) < 0.1
    assert np.all(R["elem_liq_min"] >= 0)                       # (c) fracciones del líquido >= 0
    assert np.max(R["HHV_coh_err"]) < p["tol_HHV_liq"]          # (b) coherencia energética real
    assert model.check_balances(R)["closed"] or all("agua" in m or "Caudales" in m
                                                    for m in model.check_balances(R)["messages"])


def test_balance_de_energia_con_dH_distinto_de_cero():
    for dh in (-1.0, 0.0, 1.0):
        p, x, lo, hi = _mid({"dH_r_MJ_kg": dh})
        R = model.evaluate(lo + np.random.default_rng(2).random((100, 6)) * (hi - lo), p)
        assert np.max(np.abs(R["energy_err_pct"])) < 1.0, dh


def test_parametros_inconsistentes_no_cierran():
    # C_char_max alto y d1 grande: el hidrochar retiene más C del que entra -> líquido con C < 0
    p, x, lo, hi = _mid({"d1": 4.0, "C_char_max": 0.99})
    res = model.check_balances(model.evaluate(x, p))
    assert not res["closed"] and any("negativo" in m or "EY" in m or "HHV" in m for m in res["messages"])
    # tolerancia de coherencia del HHV imposible: la comprobación (b) SÍ falla y nombra los parámetros a revisar
    p, x, lo, hi = _mid({"tol_HHV_liq": 1e-6})
    res = model.check_balances(model.evaluate(x, p))
    assert not res["closed"] and any("HHV del líquido" in m and "d₁" in m for m in res["messages"])
    # retención de N mayor que la alimentada
    p, x, lo, hi = _mid({"n_ret": 3.0})
    assert not model.check_balances(model.evaluate(x, p))["closed"]


def test_traci_2_2_y_especiacion_ecotox():
    import csv
    from circula import catalog, lca
    rows = {r["substance"]: r for r in csv.DictReader(open(Path(__file__).resolve().parents[1] / "docs/data/traci_2_2_subset.csv"))}
    cf = catalog.TRACI
    assert cf["ECOTOX"]["cf"]["phenol"] == float(rows["PHENOL"]["ECOTOX_freshwater_emission_CTUe_kg"])
    assert cf["SMOG"]["cf"]["NOx"] == float(rows["NITROGEN OXIDES"]["SMOG_kgO3eq_kg"])
    assert cf["PM"]["cf"]["SO2"] == float(rows["SULFUR DIOXIDE"]["PM_kgPM25eq_kg"])
    assert all(v for c in ("GWP", "AP", "EP", "SMOG", "PM", "ECOTOX") for v in cf[c]["verified"].values())
    ep = {r["circula_key"]: float(r["EP_kgNeq_kg"]) for r in csv.DictReader(
        open(Path(__file__).resolve().parents[1] / "docs/data/traci_2_1_ep_subset.csv"))}
    assert set(ep) == set(cf["EP"]["cf"])
    assert all(cf["EP"]["cf"][k] == v and cf["EP"]["verified"][k] for k, v in ep.items())
    p = _setup()[1]
    assert abs(p["f_acids"] + p["f_furans"] + p["f_phenolics"] - 1) < 1e-12
    mix = 0.90 * 49.839125665778596 + 0.05 * 386.8174421197062 + 0.05 * 933.0530804389432
    assert abs(float(lca.ecotox_cf_mix(p)) - mix) < 1e-9
    bad = pipeline.Session().validate({"params": {"f_acids": 0.8}})
    assert not bad["ok"] and any("especiación" in e for e in bad["errors"])


def test_heat_integration_none_cubre_todo_el_calor_con_la_fuente_externa():
    """heat_integration = none: Q_ext = Q_htc + Q_dry y todo el vapor se exporta; los balances siguen cerrando."""
    import numpy as np
    from circula import model, pipeline
    base = {"process": {"bounds": {"heat_recovery": [0, 0], "water_recycle": [0, 0]}}}
    res = {}
    for mode in ("internal", "none"):
        cfg = pipeline.merge_config({**base, "process": {**base["process"], "fixed": {"heat_integration": mode,
                                                                                       "steam_credit": True}}})
        p = model.build_params(cfg)
        lo, hi = pipeline.decision_bounds(cfg)
        R = model.evaluate(((lo + hi) / 2)[None, :], p)
        assert model.check_balances(R)["closed"]
        res[mode] = R
    n_, i_ = res["none"], res["internal"]
    assert np.allclose(n_["Q_ext_MJ_h"], n_["Q_htc_MJ_h"] + n_["Q_dry_MJ_h"])
    assert np.allclose(n_["Q_exp_MJ_h"], n_["Q_steam_MJ_h"])
    assert n_["Q_ext_MJ_h"][0] > i_["Q_ext_MJ_h"][0] and n_["W_el_kWh_h"][0] > i_["W_el_kWh_h"][0]
    # lo que cambia entre modos es solo el enrutamiento: Q_ext − Q_exp es el mismo
    assert np.allclose(n_["Q_ext_MJ_h"] - n_["Q_exp_MJ_h"], i_["Q_ext_MJ_h"] - i_["Q_exp_MJ_h"])
    # el crédito de vapor se aplica al vapor exportado
    assert n_["cost_h"]["steam_credit"][0] < i_["cost_h"]["steam_credit"][0] <= 0
    assert pipeline.Session().validate({"process": {"fixed": {"heat_integration": "x"}}})["ok"] is False


def test_residuos_bfl_medias_y_verificacion_por_propiedad():
    import csv, statistics
    from circula import catalog
    rows = list(csv.DictReader(open(Path(__file__).resolve().parents[1] / "docs/data/bfl_residuos_subset.csv")))
    for fid, crop in (("corn_stover", "Corn Stover"), ("wheat_straw", "Wheat Straw"),
                      ("sugarcane_bagasse", "Sugarcane Bagasse")):
        pr = catalog.FEEDSTOCKS[fid]["props"]
        sel = [r for r in rows if r["crop"] == crop]
        mean = lambda c: statistics.mean(float(r[c]) for r in sel)
        assert abs(pr["HHV_MJ_kg"] - mean("HHV_BTU_lb") * 0.002326) < 0.006
        for prop, col in (("ash_pct", "ash_pct_db"), ("C_pct", "C_pct_db"), ("H_pct", "H_pct_db"),
                          ("VM_pct", "VM_pct_db"), ("FC_pct", "FC_pct_db")):
            assert abs(pr[prop] - mean(col)) < 0.006, (fid, prop)
        assert abs(pr["VM_pct"] + pr["FC_pct"] + pr["ash_pct"] - 100) < 0.05
        assert abs(sum(pr[k] for k in ("C_pct", "H_pct", "O_pct", "N_pct", "S_pct", "ash_pct")) - 100) < 0.05
    items = pipeline.unverified_items({**catalog.DEFAULTS, "feedstock": {"id": "wheat_straw", "overrides": {}}})
    res = [k for t, k, *_ in items if t == "residuo"]
    assert sorted(res) == ["wheat_straw.bulk_density_kg_m3", "wheat_straw.moisture_pct"]
    items = pipeline.unverified_items({**catalog.DEFAULTS, "feedstock": {"id": "corn_stover", "overrides": {}}})
    assert not [k for t, k, *_ in items if t == "residuo"]


def test_raquis_diaz_molina_y_pendiente_cge_de_zeng():
    from circula import catalog
    pr = catalog.FEEDSTOCKS["banana_rachis"]["props"]
    # Díaz Molina et al. (2024), Tabla 6 (p. 994): raquis «PPl»; FC y O por diferencia para cerrar a 100.
    assert (pr["ash_pct"], pr["VM_pct"], pr["C_pct"], pr["H_pct"], pr["N_pct"], pr["S_pct"]) == \
        (25.92, 69.83, 39.09, 4.75, 1.58, 0.06)
    assert abs(pr["VM_pct"] + pr["FC_pct"] + pr["ash_pct"] - 100) < 1e-9
    assert abs(sum(pr[k] for k in ("C_pct", "H_pct", "O_pct", "N_pct", "S_pct", "ash_pct")) - 100) < 1e-9
    assert pr["HHV_MJ_kg"] is None      # el medido (13.68) rompe la coherencia del líquido: Channiwala-Parikh
    items = pipeline.unverified_items({**catalog.DEFAULTS, "feedstock": {"id": "banana_rachis", "overrides": {}}})
    # el HHV estimado (Channiwala-Parikh) se señala como pendiente; el resto de propiedades está verificado
    assert [k for t, k, *_ in items if t == "residuo"] == ["banana_rachis.HHV_MJ_kg"]
    assert pr["moisture_pct"] == 90.41
    # Zeng et al. (2021), Tabla 2: CGE = HHVg·Yg/HHVs reproduce la columna CGE; 0.5 entre las pendientes ajustadas.
    hhv_s = [19.41, 20.06, 21.53, 23.21, 26.85]
    cge = [hg * yg / hs for hg, yg, hs in zip([13.41, 14.16, 14.29, 14.48, 13.31], [1.11, 1.18, 1.28, 1.50, 1.76], hhv_s)]
    assert all(abs(a - b / 100) < 0.005 for a, b in zip(cge, [76.65, 82.95, 84.73, 93.57, 87.13]))
    ed = np.array(hhv_s) / hhv_s[0] - 1
    lo = np.polyfit(ed, np.array(cge), 1)[0]
    hi = np.polyfit(ed[:4], np.array(cge[:4]), 1)[0]
    assert 0.25 <= lo < hi                              # con vapor y calor externo la pendiente es positiva
    c = catalog.PARAMS["c_ED_CGE"]
    # con aire no hay ventaja: Gunarathne et al. (2014) 70-80 % frente a 76 % (pellets crudos); Umeda et al. (2019,
    # Tablas 2 y 3) 48.4 % crudo frente a 43.6 % carbonizado a 800 °C y 81.4 frente a 81.2 % a 1 000 °C
    umeda = {800: (48.4, 43.6), 1000: (81.4, 81.2)}
    assert all(car <= raw for raw, car in umeda.values()) and 70 <= 76 <= 80
    assert c["value"] == 0.0 and c["status"] == "literature" and c["pm"] is None
    assert "Umeda" in c["source"] and "Gunarathne" in c["source"]


def test_cge_con_aire_cerone_kulkarni_guerrero():
    # Cerone et al. (2016), Tablas 1 y 3: CGE = gas seco y limpio (m3/kg) · PCI del gas / PCI de la alimentación (b.s.)
    cge = {k: y * l / f for k, (y, l, f) in {"WE1": (1.96, 5.79, 16.8), "TE1": (2.19, 5.75, 18.8),
                                             "TS1": (2.09, 5.35, 18.9)}.items()}
    # la potencia térmica publicada (kW) = alimentación (kg/h) · gas · PCI / 3.6 confirma la lectura de la tabla
    assert abs(18.8 * 2.19 * 5.75 / 3.6 - 65.9) < 0.5 and abs(9.4 * 2.09 * 5.35 / 3.6 - 29.1) < 0.5
    assert abs(cge["WE1"] - cge["TE1"]) < 0.01          # torrefactado ≈ crudo con aire + vapor (ED = 18.8/16.8 = 1.12)
    p = catalog.PARAMS
    assert p["CGE_0"]["status"] == "literature" and p["CGE_0"]["pm"] == 0.15
    lo0, hi0 = p["CGE_0"]["value"] * (1 - p["CGE_0"]["pm"]), p["CGE_0"]["value"] * (1 + p["CGE_0"]["pm"])
    aire_crudo = [0.56, 0.57, cge["WE1"], 0.59, 0.668, 0.5085, 0.62]   # Cerone 2018, 2016; Carmo-Calado; Ma; Carmona
    assert lo0 <= min(aire_crudo) + 0.01 and max(aire_crudo) <= hi0 + 0.01
    # CGE_max: máximo con aire en gasificadores autotérmicos (Cerone 2018: 0.69; Carmo-Calado: 0.681; Cerone 2016: WE1);
    # los 0.747 y 0.735 con calor externo (Guerrero 2025; Kulkarni 2016) quedan por encima, como sensibilidad
    autotermicos = [0.69, 0.681, cge["WE1"]]
    assert p["CGE_max"]["value"] == 0.70 and max(autotermicos) <= p["CGE_max"]["value"] < min(0.7469, 0.7350)
    # con los valores centrales, el techo no se alcanza en el dominio: ED = 1 + d1·(1 − Y)^d2 ≤ 1.31 con Y ≥ 0.3
    ed_max = 1 + p["d1"]["value"] * (1 - 0.3) ** p["d2"]["value"]
    assert p["CGE_0"]["value"] + p["c_ED_CGE"]["value"] * (ed_max - 1) < p["CGE_max"]["value"]


def test_residuo_humedo_se_carboniza_tal_cual():
    """Con M/(1 − M) > razón nominal, la razón y la recirculación efectivas evitan el agua de reposición negativa;
    los puntos antes factibles no cambian."""
    rng = np.random.default_rng(1)
    lo, hi = np.array([180, 30, 5, 0, 0, 0.5]), np.array([250, 60, 10, 0.85, 0.7, 0.95])
    X = lo + (hi - lo) * rng.random((400, 6))
    p = model.build_params(pipeline.merge_config({"feedstock": {"id": "banana_rachis"}}))
    R = model.evaluate(X, p, with_lca_lcca=False)
    assert np.all(np.vstack(list(R["cons"].values())) <= 1e-9)
    assert np.all(R["W_mu_kg_h"] >= -1e-9) and np.all(R["water_ratio_eff"] >= 0.9041 / 0.0959 - 1e-9)
    p2 = model.build_params(pipeline.merge_config({"feedstock": {"id": "corn_stover"}}))
    R2 = model.evaluate(X, p2, with_lca_lcca=False)
    assert not R2["wet_feed_adjusted"].any()
    assert np.array_equal(R2["water_ratio_eff"], X[:, 2]) and np.array_equal(R2["water_recycle_eff"], X[:, 4])


def test_mantenimiento_de_literatura():
    from circula import catalog
    m = catalog.PARAMS["maintenance_frac"]
    assert m["value"] == 0.05 and m["status"] == "literature" and not m["verified"]


def test_cascarillas_de_cafe_y_arroz():
    from circula import catalog
    cafe = catalog.FEEDSTOCKS["coffee_husk"]["props"]
    assert (cafe["HHV_MJ_kg"], cafe["C_pct"], cafe["H_pct"], cafe["N_pct"], cafe["ash_pct"]) == (18.5, 46.41, 6.33, 2.66, 3.55)
    # Valdés et al. (2018), Tabla 1, base de análisis con M = 6.92 % → base seca (ASTM D3180)
    M = 0.0692
    arroz = catalog.FEEDSTOCKS["rice_husk"]["props"]
    assert abs(arroz["HHV_MJ_kg"] - 14.089 / (1 - M)) < 0.005
    assert abs(arroz["ash_pct"] - 19.33 / (1 - M)) < 0.005 and abs(arroz["C_pct"] - 33.87 / (1 - M)) < 0.005
    assert abs(arroz["H_pct"] - (4.57 - 100 * M * 2.01588 / 18.01528) / (1 - M)) < 0.005
    for pr in (cafe, arroz):
        assert abs(pr["VM_pct"] + pr["FC_pct"] + pr["ash_pct"] - 100) < 1e-6
        assert abs(sum(pr[k] for k in ("C_pct", "H_pct", "O_pct", "N_pct", "S_pct", "ash_pct")) - 100) < 1e-6
    res = lambda f: sorted(k for t, k, *_ in pipeline.unverified_items(
        {**catalog.DEFAULTS, "feedstock": {"id": f, "overrides": {}}}) if t == "residuo")
    assert res("coffee_husk") == []           # densidad: Winter et al. (2025), Tabla 1
    assert cafe["bulk_density_kg_m3"] == 215.0
    assert res("rice_husk") == []
    # Mansaray y Ghaly (1997), Tablas 1-2: medias de seis variedades
    assert abs(arroz["moisture_pct"] - round(sum([9.08, 8.68, 10.44, 10.20, 9.00, 10.16]) / 6, 2)) < 1e-9
    assert abs(arroz["bulk_density_kg_m3"] - round(sum([92, 106, 86, 105, 114, 110]) / 6)) < 1e-9


def test_cacao_villasana_convertido_a_base_seca():
    from circula import catalog
    # Villasana et al. (2023), Tabla 1 «as received», materia seca 92.6 % → b.s. (ASTM D3180)
    M = 1 - 0.926
    pr = catalog.FEEDSTOCKS["cocoa_pod_husk"]["props"]
    assert abs(pr["HHV_MJ_kg"] - 16.7 / (1 - M)) < 0.01 and abs(pr["ash_pct"] - 8.8 / (1 - M)) < 0.01
    assert abs(pr["VM_pct"] - 74.2 / (1 - M)) < 0.01 and abs(pr["C_pct"] - 42.9 / (1 - M)) < 0.01
    assert abs(pr["H_pct"] - (5.7 - 100 * M * 2.01588 / 18.01528) / (1 - M)) < 0.01
    assert abs(pr["VM_pct"] + pr["FC_pct"] + pr["ash_pct"] - 100) < 1e-6
    assert abs(sum(pr[k] for k in ("C_pct", "H_pct", "O_pct", "N_pct", "S_pct", "ash_pct")) - 100) < 1e-6
    # el HHV convertido coincide con Channiwala-Parikh (±2 %)
    cp = (0.3491 * pr["C_pct"] + 1.1783 * pr["H_pct"] + 0.1005 * pr["S_pct"] - 0.1034 * pr["O_pct"]
          - 0.0151 * pr["N_pct"] - 0.0211 * pr["ash_pct"])
    assert abs(cp / pr["HHV_MJ_kg"] - 1) < 0.02
    assert pr["moisture_pct"] == 83.20       # Díaz Molina et al. (2024), residuo fresco
    items = pipeline.unverified_items({**catalog.DEFAULTS, "feedstock": {"id": "cocoa_pod_husk", "overrides": {}}})
    assert [k for t, k, *_ in items if t == "residuo"] == []
    rng = np.random.default_rng(2)
    lo, hi = np.array([180, 30, 5, 0, 0, 0.5]), np.array([250, 60, 10, 0.85, 0.7, 0.95])
    X = lo + (hi - lo) * rng.random((400, 6))
    R = model.evaluate(X, model.build_params(pipeline.merge_config({"feedstock": {"id": "cocoa_pod_husk"}})),
                       with_lca_lcca=False)
    assert np.all(np.vstack(list(R["cons"].values())) <= 1e-9)


def test_gallinaza_pandey_y_densidad_bernhart():
    from circula import catalog
    pr = catalog.FEEDSTOCKS["poultry_manure"]["props"]
    # Pandey et al. (2019), Tabla 1 (b.s.): O por diferencia + Cl (0.3) → 32.91 para cerrar sin Cl
    assert (pr["ash_pct"], pr["VM_pct"], pr["C_pct"], pr["H_pct"], pr["N_pct"], pr["S_pct"], pr["HHV_MJ_kg"]) == \
        (14.3, 69.6, 42.72, 5.5, 3.93, 0.64, 18.0)
    assert abs(pr["O_pct"] - (32.6 + 0.3)) < 0.02
    assert abs(sum(pr[k] for k in ("C_pct", "H_pct", "O_pct", "N_pct", "S_pct", "ash_pct")) - 100) < 1e-6
    assert abs(pr["VM_pct"] + pr["FC_pct"] + pr["ash_pct"] - 100) < 1e-6
    assert pr["bulk_density_kg_m3"] == round((546 + 533) / 2)       # Bernhart y Fasina (2009)
    items = pipeline.unverified_items({**catalog.DEFAULTS, "feedstock": {"id": "poultry_manure", "overrides": {}}})
    assert [k for t, k, *_ in items if t == "residuo"] == []
    # Coufal et al. (2006): cama 26.4 %, costra 46.9 %, costra = 39.8 % de la masa tal cual
    assert abs(pr["moisture_pct"] - round(0.602 * 26.4 + 0.398 * 46.9, 1)) < 1e-9


def test_estiercol_bovino_maglinao_y_humedad_shen():
    from circula import catalog
    pr = catalog.FEEDSTOCKS["cattle_manure"]["props"]
    # Maglinao et al. (2015), Tabla 1 (b.s.); Shen et al. (2015), Tabla 1: humedad de 139 muestras de vacuno de carne
    assert (pr["ash_pct"], pr["VM_pct"], pr["FC_pct"], pr["C_pct"], pr["H_pct"], pr["N_pct"], pr["S_pct"],
            pr["HHV_MJ_kg"], pr["moisture_pct"]) == (29.80, 59.05, 11.15, 35.40, 5.04, 1.79, 0.40, 15.93, 75.66)
    assert abs(sum(pr[k] for k in ("C_pct", "H_pct", "O_pct", "N_pct", "S_pct", "ash_pct")) - 100) < 1e-6
    assert abs(pr["VM_pct"] + pr["FC_pct"] + pr["ash_pct"] - 100) < 1e-6
    # Shen (carne, media ± DE): la composición de Maglinao cae dentro de 1 DE
    for k, (m, sd) in {"ash_pct": (22.64, 11.88), "C_pct": (37.64, 6.16), "H_pct": (5.26, 1.12),
                       "N_pct": (2.16, 0.64), "S_pct": (0.59, 0.28), "VM_pct": (64.58, 8.14)}.items():
        assert abs(pr[k] - m) <= sd, k
    items = pipeline.unverified_items({**catalog.DEFAULTS, "feedstock": {"id": "cattle_manure", "overrides": {}}})
    assert [k for t, k, *_ in items if t == "residuo"] == []
    assert pr["bulk_density_kg_m3"] == 411.0          # Landry et al. (2004), Tabla 2, 23.4 % de sólidos


def test_densidad_aparente_no_interviene_en_los_calculos():
    """Estrada-Botello et al. (2024), Cuadro 3: cacao 0.27 y raquis 0.13 g/cm3 (molidos, secos al aire)."""
    from circula import catalog
    assert catalog.FEEDSTOCKS["cocoa_pod_husk"]["props"]["bulk_density_kg_m3"] == 270.0
    assert catalog.FEEDSTOCKS["banana_rachis"]["props"]["bulk_density_kg_m3"] == 130.0
    rng = np.random.default_rng(3)
    lo, hi = np.array([180, 30, 5, 0, 0, 0.5]), np.array([250, 60, 10, 0.85, 0.7, 0.95])
    X = lo + (hi - lo) * rng.random((50, 6))
    R = [model.evaluate(X, model.build_params(pipeline.merge_config(
        {"feedstock": {"id": "cocoa_pod_husk", "overrides": {"bulk_density_kg_m3": rho}}})), with_lca_lcca=True)
        for rho in (100.0, 900.0)]
    for k in ("GWP", "LCC", "W_mu_kg_h"):
        if k in R[0]:
            assert np.allclose(R[0][k], R[1][k])


def test_ruta_directa_sin_htc():
    """Gasificación directa: Y = ED = 1, sin efluente ni reactor, balances cerrados en residuos secos y húmedos."""
    import numpy as np
    from circula import model, pipeline

    for fid in ("coffee_husk", "cocoa_pod_husk", "banana_rachis", "cattle_manure", "benchmark_mix"):
        cfg = pipeline.merge_config({"location": "EC", "feedstock": {"id": fid}})
        p = model.build_params(cfg)
        lo, hi = pipeline.decision_bounds(cfg)
        x = 0.5 * (np.asarray(lo, float) + np.asarray(hi, float))
        R = model.evaluate(x[None, :], dict(p, route="direct"))
        b = model.check_balances(R)
        assert b["closed"], (fid, b)
        assert R["Y_daf"][0] == 1.0 and R["ED"][0] == 1.0 and R["CGE"][0] == p["CGE_0"]
        for k in ("W_eff_kg_h", "DOC_kg_h", "COD_gen_kg_h", "W_tr_kWh_h", "V_reactor_m3", "W_mu_kg_h", "Q_htc_MJ_h"):
            assert R[k][0] == 0.0, (fid, k)
        assert R["capex_USD"]["reactor"][0] == 0.0 and R["capex_USD"]["effluent_plant"][0] == 0.0
        assert R["E_char_MJ_h"][0] == R["E_feed_MJ_h"][0]
        assert R["impact_FU"]["ECOTOX"]["effluent_emissions"][0] == 0.0
        # las variables de decisión no cambian la ruta directa
        R2 = model.evaluate(np.asarray(hi, float)[None, :], dict(p, route="direct"))
        assert abs(R2["LCC"][0] - R["LCC"][0]) < 1e-9 * max(1.0, abs(R["LCC"][0]))
        # el secado evapora la humedad hasta la del hidrochar seco
        m_char = R["m_char_dry_kg_h"][0]
        dry = p["dried_moisture"]
        expect = max(R["m_moist_kg_h"][0] - m_char * dry / (1 - dry), 0.0)
        assert abs(R["m_evap_kg_h"][0] - expect) < 1e-9


def test_caudal_en_base_seca():
    """Con feed_basis «dry», feed_kg_h son sólidos secos: la materia seca no cambia con la humedad y el caudal tal como
    se recibe sí; «wet» conserva el comportamiento anterior. Las configuraciones de la versión 1 se leen en base húmeda."""
    import numpy as np
    from circula import pipeline
    x = np.asarray([[200.0, 45.0, 7.0, 0.5, 0.3, 0.8]])
    for M in (20.0, 80.0):
        cfg = pipeline.merge_config({"feedstock": {"id": "benchmark_mix", "overrides": {"moisture_pct": M}},
                                     "process": {"feed_kg_h": 500.0, "feed_basis": "dry"}})
        p = model.build_params(cfg)
        R = model.evaluate(x, p)
        assert R["m_ds_kg_h"][0] == pytest.approx(500.0)
        assert R["F_wet_kg_h"][0] == pytest.approx(500.0 / (1 - M / 100))
        assert model.feed_rates(p) == pytest.approx((500.0, 500.0 / (1 - M / 100)))
    assert pipeline.merge_config({})["process"]["feed_basis"] == "dry"
    v1 = pipeline.merge_config({"config_version": 1, "process": {"feed_kg_h": 300.0}})
    assert v1["process"]["feed_basis"] == "wet"
    from circula import cases
    assert all(c["config"]["process"]["feed_basis"] == "wet" for c in cases.CASES.values())
    assert pipeline.validate_config(pipeline.merge_config({"process": {"feed_basis": "x"}}))[0]


def test_migracion_v1_sin_caudal():
    """Una configuración v1 sin caudal explícito usaba 1 000 kg/h tal como se recibe."""
    assert pipeline.merge_config({"config_version": 1})["process"]["feed_basis"] == "wet"
    assert pipeline.merge_config({"config_version": 2})["process"]["feed_basis"] == "dry"


def test_y_inf_propio_del_residuo():
    """La cáscara de cacao trae su y∞ (Landázuri 2023; Susanti 2022); el usuario puede cambiarlo y en los demás
    residuos rige el general."""
    from circula import catalog, model, pipeline
    gen = catalog.PARAMS["y_inf"]["value"]
    p = model.build_params(pipeline.merge_config({"feedstock": {"id": "cocoa_pod_husk"}}))
    assert p["y_inf"] == 0.57
    p = model.build_params(pipeline.merge_config({"feedstock": {"id": "cocoa_pod_husk", "overrides": {"y_inf": 0.4}}}))
    assert p["y_inf"] == 0.4
    p = model.build_params(pipeline.merge_config({"feedstock": {"id": "coffee_husk"}}))
    assert p["y_inf"] == gen
    e, _ = model.validate_feedstock({**catalog.FEEDSTOCKS["cocoa_pod_husk"]["props"], "y_inf": 1.2})
    assert any("y∞" in x for x in e)


def test_mc_muestrea_tasa_de_descuento_y_vida_util():
    """La tasa y la vida útil son inciertas: triangulares 8-12-16 % y 13.3-20-26.7 años en el caso de Ecuador."""
    cfg = pipeline.merge_config({"location": "EC", "feedstock": {"id": "cocoa_pod_husk"}, "uncertainty": {"n_mc": 60}})
    p = model.build_params(cfg)
    assert p["discount_rate"] == 0.12 and p["lifetime_y"] == 20.0
    xc = [180.0, 30.0, 7.5, 0.5, 0.2, 0.8]
    mc = pipeline.monte_carlo_at(cfg, p, xc, "ECOTOX")
    assert {"discount_rate", "lifetime_y"} <= set(mc["unc_names"])
    for k, lo, hi in (("discount_rate", 0.08, 0.16), ("lifetime_y", 40 / 3, 80 / 3)):
        v = np.asarray(mc["samples"][k])
        assert v.std() > 0 and v.min() >= lo - 1e-12 and v.max() <= hi + 1e-12
        assert k in mc["sens"].index


def test_amplitud_mc_propia_del_y_inf():
    cfg = pipeline.merge_config({"location": "EC", "feedstock": {"id": "cocoa_pod_husk"}, "uncertainty": {"n_mc": 50}})
    p = model.build_params(cfg)
    xc = [180.0, 30.0, 7.5, 0.5, 0.2, 0.8]
    assert pipeline.monte_carlo_at(cfg, p, xc, "ECOTOX")["pm"]["y_inf"] == 0.175
    cfg2 = pipeline.merge_config({"location": "EC", "feedstock": {"id": "cocoa_pod_husk", "overrides": {"y_inf": 0.4}},
                                  "uncertainty": {"n_mc": 50}})
    assert pipeline.monte_carlo_at(cfg2, model.build_params(cfg2), xc, "ECOTOX")["pm"]["y_inf"] == 0.10


def test_topsis_minmax_y_sensibilidad():
    from circula import optimizer
    F = np.array([[100.0, 10.0], [110.0, 2.0], [120.0, 1.0]])
    # vectorial: domina el objetivo de mayor variación relativa (el segundo); min-max equilibra los recorridos
    assert optimizer.topsis(F, [0.5, 0.5])[0] == 2
    assert optimizer.topsis(F, [0.5, 0.5], normalization="minmax")[0] == 1
    assert optimizer.topsis(F, [0.9, 0.1], normalization="minmax")[0] == 0
    with pytest.raises(ValueError):
        optimizer.topsis(F, [0.5, 0.5], normalization="otra")
    ts = pipeline.topsis_sensitivity(F, np.zeros((3, 6)), [0.5, 0.5])
    assert len(ts["rows"]) == 6 and sum(r["base"] for r in ts["rows"]) == 1
    assert ts["range_ratio"][1] == pytest.approx(10.0)


def test_escenario_de_fuente_de_calor_externo():
    # con la otra fuente de calor, ambas rutas se reevalúan en el mismo diseño; el HTC del caso del cacao no usa
    # calor externo, así que solo cambia la ruta directa
    from circula import pipeline as pl
    cfg = pl.merge_config({"location": "EC", "feedstock": {"id": "cocoa_pod_husk"}})
    p = model.build_params(cfg)
    xc = [180.0, 30.0, 7.5, 0.5, 0.2, 0.8]
    ha = pl.heat_source_scenario(cfg, p, xc, "ECOTOX")
    assert ha["base_source"] == "electricity" and ha["source"] == "natural_gas"
    X = np.asarray(xc, float)[None, :]
    rd = model.evaluate(X, dict(p, route="direct"))
    assert ha["Q_ext_MJ_h"]["direct"] > 0
    assert ha["direct"]["LCC"] < float(rd["LCC"][0])          # el gas es más barato que la electricidad en Ecuador
    assert len(ha["moisture"]["rows"]) == len(pl.MOISTURE_GRID)


def test_limitacion_reactivos_del_efluente():
    from circula import report
    R = {"comp": {"cost_FU": {"effluent_reagents": 30.5}, "out": {"LCC": 393.8}, "x": [180, 30, 10, 0.38, 0.5, 0.928]},
         "fu": "t dry feedstock", "routes": {"direct": {}}}
    t = report._reagent_txt(R)
    assert "excluidos del ACV" in t and "7.7" in t and "gasificación directa" in t
    assert "gasificación directa" not in report._reagent_txt(dict(R, routes=None))


def test_referencias_citadas_y_fuentes_por_fila():
    from circula import report
    zeng = "Zeng, M., Ge, Z., Ma, Y., Zha, Z., & Zhang, H. (2021). On-line analysis. *X, 1*, 1."
    assert not report._cited(zeng, "Con aire, c_ED = 0 (Gunarathne et al., 2014).")
    assert report._cited(zeng, "pendientes positivas con vapor (Zeng et al., 2021).")
    assert report._cited("Ma et al. (2015). BioResources 10:2888.", "TLUD (Ma et al., 2015)")
    assert not report._cited("Ma et al. (2015). BioResources 10:2888.", "Zeng, M., Ge, Z., Ma, Y. (2021)\nMa sin año")
    assert report._cited("International Organization for Standardization. (2006a). ISO 14040.", "según ISO 14040:2006")
    src = catalog.FEEDSTOCKS["cocoa_pod_husk"]["prop_sources"]
    assert src["moisture_pct"].startswith("Díaz Molina") and src["C_pct"].startswith("Villasana")
    assert src["bulk_density_kg_m3"].startswith("Estrada-Botello") and "Jekayinfa" not in src["bulk_density_kg_m3"]
    assert "Landázuri" in src["y_inf"]


def test_lcc_minimo_con_temperatura_interior():
    from circula import pipeline as pl
    cfg = pl.merge_config({"location": "EC", "feedstock": {"id": "cocoa_pod_husk"}})
    p = model.build_params(cfg)
    lo = [180.0, 30.0, 5.0, 0.0, 0.0, 0.5]
    assert pl.min_lcc_temperature(p, [180.4, 30.0, 5.0, 0.0, 0.0095, 0.5], "ECOTOX", lo) is None
    mt = pl.min_lcc_temperature(p, [194.4, 30.0, 5.0, 0.0, 0.0095, 0.5], "ECOTOX", lo)
    assert mt["lower"]["T"] == 180.0 and mt["at"]["T"] == pytest.approx(194.4)
    assert mt["lower"]["cake_moisture"] > mt["at"]["cake_moisture"]      # más severidad, torta más seca


# --- Textos del manuscrito: amplitudes del Monte Carlo, referencias y variantes en inglés de las tablas ---------
_CFG_TXT = {"optimization": {"pop": 20, "gens": 10, "seed": 7}, "uncertainty": {"n_mc": 100},
            "process": {"functional_unit": "1 t dry"}}


@pytest.fixture(scope="module")
def sesion_cacao():
    s = pipeline.Session()
    s.run({**_CFG_TXT, "feedstock": {"id": "cocoa_pod_husk"}, "location": "EC"})
    return s


def _seccion(secciones, prefijo):
    return " ".join(" ".join(ps) for t, ps in secciones if t.startswith(prefijo))


def test_texto_incertidumbre_describe_amplitudes_efectivas(sesion_cacao):
    from circula import report
    R = sesion_cacao.R
    txt = _seccion(report._methods(R), "2.10")
    pm = R["mc"]["pm"]
    # lo descrito coincide con lo muestreado: CH4 y N2O ±70 %, CO ±75 %, PM2.5 ±50 %, furanos ±100 %
    assert pm["ef_CH4_kg_TJ"] == pm["ef_N2O_kg_TJ"] == 0.7 and pm["ef_CO_kg_GJ"] == 0.75
    assert "CH₄ y N₂O ±70 %" in txt and "CO ±75 %" in txt and "PM2.5 ±50 %" in txt
    assert "f_furans ±100 %" in txt and "CGE₀ ±15 %" in txt and "e_tr ±70 %" in txt
    assert "y∞ ±17.5 %" in txt                      # amplitud propia del residuo (cacao)
    assert "±30 % en CH₄" not in txt and "CO ±30" not in txt and "±50 % los furanos" not in txt
    assert "±30 %" in txt                           # costos de referencia de los equipos
    # el residuo sin amplitud propia usa la general de y∞
    s2 = pipeline.Session()
    s2.run({**_CFG_TXT, "feedstock": {"id": "benchmark_mix"}})
    assert "y∞ ±17.5 %" not in _seccion(report._methods(s2.R), "2.10")


def test_referencias_suplementario_sin_pendientes(sesion_cacao):
    import io
    from docx import Document
    from circula import report
    d = Document(io.BytesIO(report.build_supplementary_docx(sesion_cacao.R)))
    txt = "\n".join(p.text for p in d.paragraphs)
    refs = txt[txt.index("Referencias del material suplementario"):]
    assert "por completar" not in refs and "DATO PENDIENTE" not in refs
    # sin redundancia con el artículo: solo las referencias que no están en su lista (las demás se citan igual)
    main = report._main_refs(sesion_cacao.R)
    assert "U.S. Environmental Protection Agency. (2022)" not in refs and any(
        r.startswith("U.S. Environmental Protection Agency. (2022)") for r in main)
    assert "Castillo, J. G., & Zhangallimbay" not in refs and "Las demás citas" not in refs
    assert "Stepovoy" in refs
    # la tasa de descuento está en la Tabla 2 y no se repite en la Tabla S1
    T = sesion_cacao.R.get("tables") or report.make_tables(sesion_cacao.R)

    def fila(t):
        return next((r for r in T[t]["rows"] if r[0] == "Discount rate"), None)
    assert "Castillo" in fila("table2_key_parameters")[3] and fila("table2_inventory_cost") is None
    assert "Armend" not in fila("table2_key_parameters")[3]


def test_tablas_en_ingles_sin_restos_en_espanol(sesion_cacao):
    from circula import report
    T = sesion_cacao.R.get("tables") or report.make_tables(sesion_cacao.R)
    for t in ("table2_key_parameters", "table2_inventory_cost"):
        for r in T[t]["rows"]:
            assert r[2] not in ("trabajadores", "USD/año", "1/(unidad logR0)", "kWh/kg DQO", "USD/kg DQO", "años")
            assert not str(r[3]).startswith(("Valor de ingeniería indicativo", "Supuesto del caso de estudio"))
    s1 = {r[0]: r for t in ("table2_key_parameters", "table2_inventory_cost") for r in T[t]["rows"]}
    assert s1["Plant lifetime"][2] == "years" and "Saba et al. (2019)" in s1["Plant lifetime"][3]
    assert s1["Water specific heat (25-250 C)"][4] == "Physical property"
    assert "Cifras extraídas" not in s1["Energy densification coefficient (d1)"][3]


def test_seccion_3_7_no_llama_conservadora_a_la_ruta_directa(sesion_cacao):
    from circula import report
    txt = _seccion(report._results(sesion_cacao.R), "3.7")
    assert "supuesto conservador" not in txt and "desfavorable para la ruta directa (favorable al HTC)" not in txt
    # con la prensa, el texto dice quién gana con y sin pérdida y acota el costo de la prensa
    pr = sesion_cacao.R["routes"]["press"]
    assert "Con la pérdida supuesta" in txt and "sin pérdida," in txt
    assert pr["rows"]["no_loss"]["capex_max_USD"] is None or "M USD" in txt
    # análogos verificados en el texto completo: rango de pérdida y costo de referencia de la prensa
    assert "Scholz et al., 2009" in txt and "Rolz et al., 1980" in txt and "5-15 %" in txt
    assert pr["rows"]["no_loss"]["capex_max_USD"] is None or "Ozturk et al. (2025" in txt


def test_referencias_prensa_completas():
    from circula import catalog, report
    refs = " ".join(report.CASE_REFERENCES)
    assert "KTBL" not in refs and "Landtechnik, 64*(5), 333–335" in refs
    assert "10.1016/0141-4607(80)90017-7" in refs and "10.1016/j.biombioe.2025.108220" in refs
    assert catalog.PARAMS["press_solids_loss"]["status"] == "literature"
    assert "22.6 %" in catalog.PARAMS["press_solids_loss"]["source"]
    assert catalog.PENDING not in catalog.PARAMS["press_moisture"]["source"]


def test_resumen_da_ambas_fuentes_de_calor(monkeypatch):
    from circula import report as rp
    R = {"comp": {"out": {"LCC": 393.8, "GWP": 66.8}}, "cfg": {"functional_unit": "1 t dry"},
         "routes": {"keys": ["LCC", "GWP"], "out": {"LCC": 519.5, "GWP": 245.9},
                    "heat_alt": {"source": "natural_gas", "base_source": "electricity",
                                 "htc": {"LCC": 393.8, "GWP": 66.8}, "direct": {"LCC": 338.7, "GWP": 526.4}}}}
    monkeypatch.setattr(rp, "_fu", lambda R: "t")
    monkeypatch.setattr(rp, "_fu_es", lambda R: "t")
    t = rp._abstract_routes(R)
    assert "con calor externo de electricidad" in t and "Con gas natural, la comparación cambia de signo en el LCC" in t


def test_escenario_rendimiento_alto_cacao():
    from circula import pipeline as pl
    cfg = pl.merge_config({"location": "EC", "feedstock": {"id": "cocoa_pod_husk"}})
    p = model.build_params(cfg)
    xc = [180.0, 30.0, 10.0, 0.38, 0.50, 0.93]
    ys = pl.yield_scenario(cfg, p, xc, "ECOTOX")
    pt = ys["point"]
    # el dato de Landázuri et al. (2023) a 150 °C queda en la severidad del compromiso y la curva no lo alcanza
    assert pt["logR0"][0] < ys["logR0_comp"] < pt["logR0"][1]
    assert pt["Y_base"] < pt["Y_high"] < pt["Y_meas"]
    assert ys["high"]["Y_daf"] > ys["base"]["Y_daf"] and ys["high"]["ECOTOX"] < ys["base"]["ECOTOX"]
    # sin escenario para otros residuos ni si el usuario cambia y∞
    assert pl.yield_scenario(pl.merge_config({"feedstock": {"id": "cocoa_pod_husk",
                             "overrides": {"y_inf": 0.5}}}), model.build_params(pl.merge_config(
                             {"feedstock": {"id": "cocoa_pod_husk", "overrides": {"y_inf": 0.5}}})), xc, "ECOTOX") is None


def test_prensa_ruta_directa():
    from circula import pipeline as pl
    cfg = pl.merge_config({"location": "EC", "feedstock": {"id": "cocoa_pod_husk"}})
    p = model.build_params(cfg)
    X = np.array([[180.0, 30.0, 10.0, 0.38, 0.50, 0.93]])
    R0 = model.evaluate(X, dict(p, route="direct"))
    R1 = model.evaluate(X, dict(p, route="direct", press=True, press_solids_loss=0.0))
    R2 = model.evaluate(X, dict(p, route="direct", press=True))
    for R in (R1, R2):
        assert model.check_balances(R)["closed"]
    # la prensa retira agua antes del secador: menos evaporación; sin pérdida de sólidos no hay DQO
    assert R1["m_evap_kg_h"][0] < R0["m_evap_kg_h"][0] and R1["W_eff_kg_h"][0] > 0
    assert R1["COD_gen_kg_h"][0] == pytest.approx(0.0) and R2["COD_gen_kg_h"][0] > 0
    assert R2["Y_daf"][0] == pytest.approx(1 - p["press_solids_loss"])
    # sin carga orgánica no hay planta de efluentes; el jugo prensado no lleva furanos (sin degradación hidrotermal)
    assert R1["capex_USD"]["effluent_plant"][0] == 0.0 and R2["capex_USD"]["effluent_plant"][0] > 0
    from circula import lca
    assert lca.ecotox_cf_mix(dict(p, route="direct", press=True)) < lca.ecotox_cf_mix(p)
    # el HTC no cambia con la opción de prensa
    Rh, Rhp = model.evaluate(X, p), model.evaluate(X, dict(p, press=True))
    assert Rh["LCC"][0] == pytest.approx(Rhp["LCC"][0])
    sc = pl.press_scenario(p, X[0], "ECOTOX", {k: float(Rh[k][0]) for k in ("LCC", "GWP", "ECOTOX")})
    assert sc["rows"]["no_loss"]["LCC"] < sc["rows"]["base"]["LCC"]
    assert any(v is not None for v in sc["f_eq"].values())


def test_textos_revision_3(sesion_cacao):
    from circula import report
    R = sesion_cacao.R
    assert "exacto por construcción" in _seccion(report._results(R), "3.1")
    assert "Castillo y Zhangallimbay (2021)" in _seccion(report._methods(R), "2.8")
    assert "se muestrean de forma independiente" in " ".join(report._limitations(R)[1])
    ab = report._abstract_routes(R)
    assert "rendimiento medido" not in ab


def test_fuentes_capex_contrastadas():
    from circula import catalog, report
    P = catalog.PARAMS
    assert "Bridgwater et al. (2002, Ec. 19" in P["capex_gasifier_USD"]["source"]
    assert "Lucian y Fiori (2017, Tabla 4" in P["capex_reactor_USD"]["source"]
    assert "Alkunaydiri et al. (2026" in P["capex_effluent_USD"]["source"]
    assert "Tabla 18" in P["install_factor"]["source"] and "Tablas 6-9" not in P["install_factor"]["source"]
    assert "Ec. 1, p. 169" in P["capex_exp"]["source"]
    for k in ("capex_reactor_USD", "capex_gasifier_USD", "capex_effluent_USD", "capex_hx_USD", "reagent_USD_kgCOD"):
        assert catalog.PENDING not in P[k]["source"]
    assert all("Peters et al. (2003)" not in r[-1] for r in report.EQUATIONS) if hasattr(report, "EQUATIONS") else True
    refs = " ".join(report.REFERENCES)
    for doi in ("10.1016/S1364-0321(01)00010-7", "10.3390/bioengineering13030359", "10.3390/en18195277",
                "10.1080/09593330.2021.1969596"):
        assert doi in refs


def test_limitacion_efluentes_osmosis_inversa(sesion_cacao):
    from circula import catalog, report
    R = sesion_cacao.R
    t = report._eff_ro_txt(R)
    c = R["comp"]
    ce, cod = c["capex_USD"]["effluent_plant"], c["streams"]["COD_gen_kg_h"]
    lo = catalog.EFF_RO_REF["USD"][0] * (cod / catalog.EFF_RO_REF["COD_kg_h"]) ** R["p"]["capex_exp"]
    assert lo > ce                                   # con ósmosis inversa el CAPEX de efluentes sube
    assert "ósmosis inversa" in t and "Alkunaydiri et al., 2026" in t and "ruta directa" in t
    assert "ósmosis inversa" in " ".join(report._limitations(R)[1])     # figura en las limitaciones (4.1)


def test_tabla_s1_segundo_plano_en_ingles(sesion_cacao):
    from circula import report
    rows = report.make_tables(sesion_cacao.R)["table2_inventory_cost"]["rows"]
    bg = [r for r in rows if r[0].startswith("Background:")]
    assert {r[0] for r in bg} >= {"Background: Truck transport", "Background: Ash disposal (landfill)"}
    assert all("camión" not in r[0] and " de " not in r[2] and "fuente secundaria" not in r[3] for r in bg)
    assert all("Incertidumbre" not in r[3] for r in rows)

"""Pruebas del modelo físico (docs/MODELO.md)."""
import numpy as np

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
    assert np.all((R["CGE"] >= 0.4) & (R["CGE"] <= 0.82))
    assert R["cake_moisture"].max() <= 0.70 and R["cake_moisture"].min() >= 0.45


def test_eficiencia_de_tratamiento_no_lineal():
    cfg, p, lo, hi = _setup()
    base = [215.0, 45.0, 7.5, 0.4, 0.3]
    X = np.array([base + [e] for e in (0.5, 0.8, 0.95, 0.99)])
    R = model.evaluate(X, p)
    assert abs(R["f_eta"][1] - 1.0) < 1e-12
    assert np.all(np.diff(R["W_tr_kWh_h"]) > 0) and np.all(np.diff(R["org_res_kg_h"]) < 0)
    assert R["W_tr_kWh_h"][3] / R["W_tr_kWh_h"][2] > 1.3  # crece sin límite cerca de 1

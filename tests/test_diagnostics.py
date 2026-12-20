"""Diagnósticos del compromiso (results.json → «diagnostics») con el caso cacao de Portoviejo."""
import pytest

from circula import diagnostics, pipeline

CACAO = {"config_version": 2, "location": "EC_MAN_PVJ", "feedstock": {"id": "cocoa_pod_husk", "overrides": {}}}


@pytest.fixture(scope="module")
def cacao():
    s = pipeline.Session()
    s.run(CACAO)
    return s


def test_clopper_pearson():
    lo, hi = diagnostics.clopper_pearson(0, 2000)
    assert lo == 0.0 and hi == pytest.approx(0.00184, abs=1e-5)       # 0 de 2000: cota superior 0.18 %
    lo, hi = diagnostics.clopper_pearson(2000, 2000)
    assert hi == 1.0 and lo == pytest.approx(1 - 0.00184, abs=1e-5)
    assert diagnostics.spearman_se_bound(2000) == pytest.approx(0.0230, abs=1e-4)


def test_diagnosticos_cacao(cacao):
    d = cacao.results()["diagnostics"]
    tt = d["thermal_threshold"]
    eps = next(r for r in tt["variables"] if r["variable"] == "heat_recovery")
    assert eps["compromise"] == pytest.approx(0.440, abs=1e-3)
    assert 0.375 < eps["threshold"] < 0.39 and eps["delta"]["LCC"] < -0.2
    assert abs(eps["delta"]["GWP"]) < 1e-6 and abs(eps["delta"]["ECOTOX"]) < 1e-6
    assert tt["weakly_dominated"] and tt["export_from_excess"]
    rg = d["mc_regime"]
    assert rg["frac_external_heat"]["p"] == pytest.approx(0.286, abs=1e-3)
    assert rg["mean_external_heat"]["GWP"] == pytest.approx(70.9, abs=0.05)
    r80 = next(r for r in d["moisture_probabilities"]["rows"] if r["moisture_pct"] == 80.0)
    assert r80["p_htc_lower"]["LCC"]["p"] == pytest.approx(0.698, abs=1e-3)
    be = next(b for b in d["background_break_even"] if b["category"] == "ECOTOX" and b["factor"] == "grid_ECOTOX")
    assert be["break_even"] == pytest.approx(0.68, abs=0.005) and be["ratio"] == pytest.approx(65, abs=1)
    causes = {c["variable"]: c["causes"] for c in d["active_bound_causes"]}
    assert "no_cge_gain" in causes["T_htc_C"] and "k_acc_no_saturation" in causes["water_ratio"]

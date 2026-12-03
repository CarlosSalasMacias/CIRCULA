import numpy as np
import pytest

from circula.uncertainty import monte_carlo, sample_triangular, spearman_sensitivity


def test_triangular_media_y_limites():
    base = {"a": 10.0, "b": -4.0, "c": 0.0}
    s = sample_triangular(base, 0.2, 200000, seed=1)
    # a: (8 + 10 + 12)/3 = 10 ; b: (-4.8 - 4 - 3.2)/3 = -4
    assert s["a"].mean() == pytest.approx(10.0, abs=0.02)
    assert s["b"].mean() == pytest.approx(-4.0, abs=0.01)
    assert s["a"].min() >= 8 and s["a"].max() <= 12
    assert s["b"].min() >= -4.8 and s["b"].max() <= -3.2
    assert np.all(s["c"] == 0.0)


def test_pm_dict_y_asimetria():
    s = sample_triangular({"a": 1.0, "b": 2.0}, {"a": 0.5}, 1000, seed=2, default_pm=0.0)
    assert np.ptp(s["a"]) > 0 and np.all(s["b"] == 2.0)


def test_determinismo():
    a = sample_triangular({"x": 1.0, "y": 2.0}, 0.1, 50, seed=5)
    b = sample_triangular({"x": 1.0, "y": 2.0}, 0.1, 50, seed=5)
    c = sample_triangular({"x": 1.0, "y": 2.0}, 0.1, 50, seed=6)
    assert all(np.array_equal(a[k], b[k]) for k in a)
    assert not np.array_equal(a["x"], c["x"])


def test_monte_carlo_resumen():
    s = sample_triangular({"x": 10.0}, 0.1, 5000, seed=3)
    stats, out = monte_carlo(lambda p: {"y": 2 * p["x"]}, s, 5000, return_samples=True)
    assert stats["y"]["mean"] == pytest.approx(20.0, abs=0.1)
    assert stats["y"]["p2_5"] < stats["y"]["median"] < stats["y"]["p97_5"]
    assert out["y"].size == 5000
    with pytest.raises(ValueError):
        monte_carlo(lambda p: {"y": p["x"][:10]}, s, 5000)


def test_spearman():
    n = 5000
    s = sample_triangular({"a": 1.0, "b": 1.0, "c": 1.0, "k": 3.0}, {"a": 0.3, "b": 0.3, "c": 0.3, "k": 0.0}, n, seed=4)
    out = {"y": np.exp(s["a"]) - 2 * s["b"], "z": -s["c"] ** 3}
    t = spearman_sensitivity(s, out)
    assert t.loc["a", "y"] > 0.7            # monótona creciente
    assert t.loc["b", "y"] < -0.3           # efecto negativo menor
    assert t.loc["c", "z"] < -0.99          # monótona decreciente
    assert abs(t.loc["a", "z"]) < 0.06      # independiente
    assert t.loc["k"].abs().max() == 0.0    # constante
    assert list(t.index)[0] in ("a", "c")   # ordenado por |rho|
    assert list(t.index)[-1] == "k"


def test_mc_excluye_corridas_no_factibles(monkeypatch):
    """Las simulaciones que incumplen una restricción se excluyen de los estadísticos y se informa su fracción."""
    import numpy as np
    from circula import model, pipeline

    cfg = pipeline.merge_config({"optimization": {"seed": 7}, "uncertainty": {"n_mc": 200}})
    p = model.build_params(cfg)
    lo, hi = pipeline.decision_bounds(cfg)
    xc = 0.5 * (np.asarray(lo, float) + np.asarray(hi, float))
    base = pipeline.monte_carlo_at(cfg, p, xc, "ECOTOX")
    assert base["infeasible_frac"] == 0.0 and base["n_used"] == 200

    real = model.evaluate

    def falso(X, pp):
        R = real(X, pp)
        lcc = np.asarray(R["LCC"], float)
        R["cons"] = dict(R["cons"])
        R["cons"]["prueba"] = (lcc > np.median(lcc)).astype(float)   # la mitad cara, no factible
        return R

    monkeypatch.setattr(model, "evaluate", falso)
    r = pipeline.monte_carlo_at(cfg, p, xc, "ECOTOX")
    assert r["infeasible_frac"] == 0.5 and r["n_used"] == 100
    assert r["stats"]["LCC"]["p97_5"] <= np.median(base["outputs"]["LCC"]) + 1e-9
    assert r["outputs"]["LCC"].size == 200          # las salidas crudas se conservan para el pareado

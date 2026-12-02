import numpy as np
import pytest

from circula.optimizer import hypervolume_2d, nsga2, quantize_f, quantize_x, topsis


def zdt1(X):
    f1 = X[:, 0]
    g = 1 + 9 * X[:, 1:].mean(axis=1)
    return np.column_stack([f1, g * (1 - np.sqrt(f1 / g))])


def _igd(F, n=200):
    f1 = np.linspace(0, 1, n)
    ref = np.column_stack([f1, 1 - np.sqrt(f1)])
    d = np.sqrt(((ref[:, None, :] - F[None, :, :]) ** 2).sum(axis=2)).min(axis=1)
    return d.mean()


def test_zdt1_converge():
    # ZDT1 con 30 variables es lento de converger con eta_c=15 (por defecto necesita ~500 generaciones);
    # con eta_c=5 se alcanza IGD < 0.05 en 250 generaciones con varias semillas.
    for seed in (1, 2):
        r = nsga2(zdt1, np.zeros(30), np.ones(30), pop=100, gens=250, seed=seed, eta_c=5)
        assert _igd(r["F"]) < 0.05
    assert r["evaluations"] == 100 * 251  # población inicial + 250 generaciones
    assert np.all(np.diff(r["F"][:, 0]) >= 0)  # ordenado por el primer objetivo
    assert len(r["history"]) == 251 and r["history"][-1]["hv"] > r["history"][0]["hv"]


def test_determinismo():
    kw = dict(pop=40, gens=30)
    a = nsga2(zdt1, np.zeros(10), np.ones(10), seed=7, **kw)
    b = nsga2(zdt1, np.zeros(10), np.ones(10), seed=7, **kw)
    c = nsga2(zdt1, np.zeros(10), np.ones(10), seed=8, **kw)
    assert np.array_equal(a["X"], b["X"]) and np.array_equal(a["F"], b["F"])
    assert not np.array_equal(a["F"], c["F"]) or a["F"].shape != c["F"].shape


def test_restricciones():
    # min (x, y) con x + y >= 1: el frente factible cumple la restricción
    f = lambda X: X.copy()
    cons = lambda X: np.maximum(0, 1 - X.sum(axis=1))
    r = nsga2(f, [0, 0], [1, 1], pop=60, gens=80, seed=3, constraints=cons)
    assert np.all(r["X"].sum(axis=1) >= 1 - 1e-9)
    assert r["F"].sum(axis=1).max() < 1.05  # cerca de la frontera x + y = 1


def test_progreso_y_limites():
    calls = []
    r = nsga2(zdt1, np.zeros(5), np.ones(5), pop=20, gens=5, seed=0, progress=lambda p, m: calls.append(p))
    assert len(calls) == 5 and calls[-1] == 1.0
    assert r["X"].min() >= 0 and r["X"].max() <= 1
    with pytest.raises(ValueError):
        nsga2(zdt1, [1], [0])


def test_topsis_a_mano():
    F = np.array([[1.0, 4.0], [2.0, 2.0], [4.0, 1.0]])
    # norma columna 1: sqrt(21); columna 2: sqrt(21). Pesos 0.5/0.5, costos.
    # V = F/sqrt(21)*0.5; ideal = (1,1)/sqrt(21)*0.5, anti = (4,4)/sqrt(21)*0.5
    idx, c = topsis(F, [0.5, 0.5])
    s = 0.5 / np.sqrt(21)
    ideal, anti = np.array([1, 1]) * s, np.array([4, 4]) * s
    esperado = []
    for row in F:
        v = row * s
        dp, dn = np.linalg.norm(v - ideal), np.linalg.norm(v - anti)
        esperado.append(dn / (dp + dn))
    assert np.allclose(c, esperado)
    assert idx == 1 and c[0] == pytest.approx(c[2])  # simetría; el equilibrado gana
    # con peso mayor en el criterio 1 gana la alternativa con menor f1
    assert topsis(F, [0.9, 0.1])[0] == 0
    # criterio de beneficio invierte la preferencia
    assert topsis(np.array([[1.0], [3.0]]), [1.0], benefit=[True])[0] == 1


def test_hipervolumen():
    assert hypervolume_2d(np.array([[1.0, 1.0]]), [2, 2]) == pytest.approx(1.0)
    F = np.array([[1.0, 3.0], [2.0, 2.0], [3.0, 1.0]])
    assert hypervolume_2d(F, [4, 4]) == pytest.approx(6.0)
    # puntos dominados o fuera de la referencia no suman
    assert hypervolume_2d(np.vstack([F, [3.0, 3.0], [5.0, 0.0]]), [4, 4]) == pytest.approx(6.0)
    assert hypervolume_2d(np.empty((0, 2)), [1, 1]) == 0.0


def test_cuantizacion_robusta_al_ultimo_bit():
    lo, hi = np.array([0.0, 100.0]), np.array([1.0, 300.0])
    rng = np.random.default_rng(0)
    X = lo + rng.random((500, 2)) * (hi - lo)
    Q = quantize_x(X, lo, hi)
    assert np.all(Q >= lo) and np.all(Q <= hi)
    assert np.array_equal(quantize_x(Q, lo, hi), Q)                       # idempotente
    assert np.array_equal(quantize_x(np.nextafter(X, np.inf), lo, hi), Q)  # un ulp de ruido no cambia la rejilla
    F = rng.random((500, 2)) * 1e5 + 1.0
    QF = quantize_f(F)
    assert np.array_equal(quantize_f(QF), QF)
    assert np.all(np.abs(QF - F) <= 2.0 ** -40 * np.abs(F) * 2)
    assert np.array_equal(quantize_x(np.array([[3.0, 5.0]]), np.array([3.0, 0.0]), np.array([3.0, 10.0]))[0, :1], [3.0])

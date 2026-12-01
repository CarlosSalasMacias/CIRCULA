"""Optimización multiobjetivo genérica: NSGA-II (Deb et al., 2002), TOPSIS e hipervolumen 2D.

Todo está vectorizado con numpy y es determinista dado `seed` (se usa `numpy.random.default_rng`).
Convención: se MINIMIZA. `func(X)` recibe una matriz (n, d) y devuelve (n, m); se llama una sola vez por
generación con toda la población descendiente.
"""
from __future__ import annotations

import numpy as np


# ------------------------------------------------------------------ dominancia
def _dominance_matrix(F, cv):
    """D[i, j] = True si i domina a j (dominancia restringida de Deb: factibles > infeasibles, menor cv gana)."""
    le = np.all(F[:, None, :] <= F[None, :, :], axis=2)
    lt = np.any(F[:, None, :] < F[None, :, :], axis=2)
    pareto = le & lt
    feas = cv <= 0
    both_feas = feas[:, None] & feas[None, :]
    i_feas_only = feas[:, None] & ~feas[None, :]
    both_inf = ~feas[:, None] & ~feas[None, :]
    cv_better = cv[:, None] < cv[None, :]
    return (both_feas & pareto) | i_feas_only | (both_inf & cv_better)


def fast_non_dominated_sort(F, cv=None):
    """Devuelve (rank (n,), lista de frentes como arrays de índices)."""
    F = np.asarray(F, dtype=float)
    n = F.shape[0]
    cv = np.zeros(n) if cv is None else np.asarray(cv, dtype=float)
    D = _dominance_matrix(F, cv)
    dom_count = D.sum(axis=0).astype(int)  # cuántos dominan a j
    rank = np.full(n, -1, dtype=int)
    fronts = []
    current = np.where(dom_count == 0)[0]
    r = 0
    while current.size:
        rank[current] = r
        fronts.append(current)
        dom_count = dom_count - D[current].sum(axis=0)
        dom_count[rank >= 0] = -1
        current = np.where(dom_count == 0)[0]
        r += 1
    return rank, fronts


def crowding_distance(F):
    """Distancia de hacinamiento de un único frente (n, m)."""
    F = np.asarray(F, dtype=float)
    n, m = F.shape
    dist = np.zeros(n)
    if n <= 2:
        dist[:] = np.inf
        return dist
    for k in range(m):
        order = np.argsort(F[:, k], kind="stable")
        fk = F[order, k]
        span = fk[-1] - fk[0]
        dist[order[0]] = dist[order[-1]] = np.inf
        if span > 0:
            dist[order[1:-1]] += (fk[2:] - fk[:-2]) / span
    return dist


def _rank_and_crowding(F, cv):
    rank, fronts = fast_non_dominated_sort(F, cv)
    crowd = np.zeros(F.shape[0])
    for fr in fronts:
        crowd[fr] = crowding_distance(F[fr])
    return rank, crowd, fronts


# ------------------------------------------------------------------ operadores
def _tournament(rank, crowd, n_select, rng):
    """Torneo binario por (rango, hacinamiento); devuelve índices de n_select padres."""
    n = rank.size
    a = rng.integers(0, n, n_select)
    b = rng.integers(0, n, n_select)
    a_wins = (rank[a] < rank[b]) | ((rank[a] == rank[b]) & (crowd[a] >= crowd[b]))
    return np.where(a_wins, a, b)


def _sbx(p1, p2, lower, upper, eta, pc, rng):
    """Cruce binario simulado acotado (SBX). p1, p2: (n, d). Devuelve dos hijos."""
    n, d = p1.shape
    u = rng.random((n, d))
    beta = np.where(u <= 0.5, (2 * u) ** (1 / (eta + 1)), (1 / (2 * (1 - u))) ** (1 / (eta + 1)))
    c1 = 0.5 * ((1 + beta) * p1 + (1 - beta) * p2)
    c2 = 0.5 * ((1 - beta) * p1 + (1 + beta) * p2)
    do_pair = rng.random((n, 1)) < pc
    do_var = rng.random((n, d)) < 0.5
    swap = do_pair & do_var
    c1 = np.where(swap, c1, p1)
    c2 = np.where(swap, c2, p2)
    return np.clip(c1, lower, upper), np.clip(c2, lower, upper)


def _poly_mutation(X, lower, upper, eta, pm, rng):
    """Mutación polinomial acotada."""
    n, d = X.shape
    span = upper - lower
    mask = rng.random((n, d)) < pm
    u = rng.random((n, d))
    delta = np.where(
        u < 0.5,
        (2 * u) ** (1 / (eta + 1)) - 1,
        1 - (2 * (1 - u)) ** (1 / (eta + 1)),
    )
    Y = np.where(mask, X + delta * span, X)
    return np.clip(Y, lower, upper)


def _eval(func, constraints, X):
    F = np.asarray(func(X), dtype=float)
    if F.ndim == 1:
        F = F[:, None]
    if constraints is None:
        cv = np.zeros(X.shape[0])
    else:
        cv = np.maximum(np.asarray(constraints(X), dtype=float).reshape(X.shape[0]), 0.0)
    # valores no finitos se penalizan como infactibles muy malos para no romper la ordenación
    bad = ~np.all(np.isfinite(F), axis=1)
    if bad.any():
        F = np.where(np.isfinite(F), F, 1e300)
        cv = np.where(bad, cv + 1e300, cv)
    return F, cv


# ------------------------------------------------------------------ NSGA-II
def nsga2(func, lower, upper, pop=80, gens=120, seed=42, constraints=None, progress=None,
          eta_c=15, eta_m=20, pc=0.9, pm=None):
    """NSGA-II.

    Parámetros
    ----------
    func : callable (n, d) -> (n, m), minimización; una llamada por generación.
    lower, upper : límites de las variables de decisión (d,).
    constraints : callable (n, d) -> (n,) violación >= 0 (0 = factible), opcional.
    progress : callable (p, msg) opcional, una vez por generación.

    Devuelve dict con X, F (frente no dominado final, ordenado por el primer objetivo), history (lista de
    dicts por generación: gen, front_size, hv), evaluations, n_feasible_front.
    """
    lower = np.atleast_1d(np.asarray(lower, dtype=float))
    upper = np.atleast_1d(np.asarray(upper, dtype=float))
    if lower.shape != upper.shape or np.any(upper < lower):
        raise ValueError("lower y upper deben tener la misma forma y lower <= upper")
    d = lower.size
    pop = int(pop)
    pop += pop % 2  # tamaño par para emparejar padres
    pm = 1.0 / d if pm is None else float(pm)
    rng = np.random.default_rng(seed)

    X = lower + rng.random((pop, d)) * (upper - lower)
    F, cv = _eval(func, constraints, X)
    evals = pop
    rank, crowd, _ = _rank_and_crowding(F, cv)

    # punto de referencia fijo para el hipervolumen (solo con 2 objetivos): nadir inicial ampliado 10 %
    ref = None
    if F.shape[1] == 2:
        fin = F[cv <= 0] if np.any(cv <= 0) else F
        mx, mn = fin.max(axis=0), fin.min(axis=0)
        ref = mx + 0.1 * np.maximum(mx - mn, 1e-12)

    history = []

    def _record(g):
        front = np.where(rank == 0)[0]
        feas = front[cv[front] <= 0]
        hv = None
        if ref is not None and feas.size:
            hv = hypervolume_2d(F[feas], ref)
        history.append({"gen": g, "front_size": int(front.size), "hv": hv})

    _record(0)
    for g in range(1, int(gens) + 1):
        parents = _tournament(rank, crowd, pop, rng)
        P = X[parents]
        c1, c2 = _sbx(P[0::2], P[1::2], lower, upper, eta_c, pc, rng)
        C = _poly_mutation(np.vstack([c1, c2]), lower, upper, eta_m, pm, rng)
        Fc, cvc = _eval(func, constraints, C)
        evals += C.shape[0]

        XA, FA, cvA = np.vstack([X, C]), np.vstack([F, Fc]), np.concatenate([cv, cvc])
        rA, cA, fronts = _rank_and_crowding(FA, cvA)
        chosen = []
        for fr in fronts:
            if len(chosen) + fr.size <= pop:
                chosen.extend(fr.tolist())
            else:
                need = pop - len(chosen)
                order = np.argsort(-cA[fr], kind="stable")
                chosen.extend(fr[order[:need]].tolist())
                break
        idx = np.array(chosen, dtype=int)
        X, F, cv = XA[idx], FA[idx], cvA[idx]
        rank, crowd, _ = _rank_and_crowding(F, cv)  # hacinamiento recalculado sobre la población elegida
        _record(g)
        if progress is not None:
            progress(g / gens, f"NSGA-II generación {g}/{int(gens)} · frente {history[-1]['front_size']}")

    front = np.where(rank == 0)[0]
    feas = front[cv[front] <= 0]
    if feas.size:
        front = feas
    order = np.argsort(F[front, 0], kind="stable")
    front = front[order]
    return {"X": X[front], "F": F[front], "history": history, "evaluations": int(evals),
            "n_feasible_front": int(feas.size)}


# ------------------------------------------------------------------ TOPSIS
def topsis(F, weights, benefit=None):
    """TOPSIS con normalización vectorial.

    F : (n, m) matriz de alternativas x criterios. weights : (m,) (se normalizan a suma 1).
    benefit : lista de bool (True = criterio de beneficio, mayor es mejor); por defecto todos de costo.
    Devuelve (indice_mejor, cercania (n,)).
    """
    F = np.asarray(F, dtype=float)
    n, m = F.shape
    w = np.asarray(weights, dtype=float)
    if w.size != m:
        raise ValueError("weights debe tener un elemento por criterio")
    if np.any(w < 0) or w.sum() <= 0:
        raise ValueError("los pesos deben ser no negativos y sumar > 0")
    w = w / w.sum()
    ben = np.zeros(m, dtype=bool) if benefit is None else np.asarray(benefit, dtype=bool)
    norm = np.sqrt((F ** 2).sum(axis=0))
    norm[norm == 0] = 1.0
    V = F / norm * w
    ideal = np.where(ben, V.max(axis=0), V.min(axis=0))
    anti = np.where(ben, V.min(axis=0), V.max(axis=0))
    d_pos = np.sqrt(((V - ideal) ** 2).sum(axis=1))
    d_neg = np.sqrt(((V - anti) ** 2).sum(axis=1))
    denom = d_pos + d_neg
    closeness = np.where(denom > 0, d_neg / np.where(denom > 0, denom, 1.0), 1.0)
    return int(np.argmax(closeness)), closeness


# ------------------------------------------------------------------ hipervolumen
def hypervolume_2d(F, ref):
    """Hipervolumen de un conjunto de puntos 2D (minimización) respecto al punto de referencia `ref`."""
    F = np.asarray(F, dtype=float).reshape(-1, 2)
    ref = np.asarray(ref, dtype=float)
    F = F[np.all(F < ref, axis=1)]
    if F.size == 0:
        return 0.0
    F = F[np.argsort(F[:, 0], kind="stable")]
    hv, best_f2 = 0.0, ref[1]
    for f1, f2 in F:
        if f2 < best_f2:
            hv += (ref[0] - f1) * (best_f2 - f2)
            best_f2 = f2
    return float(hv)

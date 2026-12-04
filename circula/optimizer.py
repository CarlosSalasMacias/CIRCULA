"""Optimización multiobjetivo genérica: NSGA-II (Deb et al., 2002), TOPSIS e hipervolumen 2D.

Todo está vectorizado con numpy y es determinista dado `seed` (se usa `numpy.random.default_rng`).
Convención: se MINIMIZA. `func(X)` recibe una matriz (n, d) y devuelve (n, m); se llama una sola vez por
generación con toda la población descendiente.
"""
from __future__ import annotations

import math

import numpy as np

# ------------------------------------------------------------------ cuantización (reproducibilidad entre plataformas)
# La libm de WebAssembly (Pyodide) y la de glibc (CPython nativo) pueden diferir en el último bit de pow/exp/log.
# Para que NSGA-II recorra la MISMA trayectoria en ambas plataformas, las variables de decisión se proyectan a una
# rejilla diádica del rango y los objetivos a una mantisa de 40 bits tras cada operador; ambas proyecciones usan solo
# operaciones IEEE con redondeo correcto (+, -, *, /, redondeo, frexp/ldexp), idénticas en toda plataforma.
GRID_BITS = 30      # rejilla de las variables de decisión: 2^30 divisiones del rango
MANT_BITS = 40      # mantisa de los objetivos y de la violación de restricciones


def quantize_x(X, lower, upper):
    """X = lo + round((X - lo)/(hi - lo) * 2^30) / 2^30 * (hi - lo), recortado a [lo, hi]. Rango nulo: X = lo."""
    X = np.asarray(X, dtype=float)
    span = upper - lower
    safe = np.where(span > 0, span, 1.0)
    q = lower + np.rint((X - lower) / safe * float(2 ** GRID_BITS)) / float(2 ** GRID_BITS) * safe
    q = np.where(span > 0, q, lower)
    return np.minimum(np.maximum(q, lower), upper)


def quantize_f(F, bits=MANT_BITS):
    """Redondea la mantisa a `bits` bits con frexp/ldexp (exactas). Los valores no finitos se conservan."""
    F = np.asarray(F, dtype=float)
    m, e = np.frexp(F)
    scale = float(2 ** bits)
    return np.ldexp(np.rint(m * scale) / scale, e)


def _stable_sum(a, axis=0):
    """Suma exacta (math.fsum) por columnas: no depende del orden ni de la vectorización de numpy."""
    a = np.asarray(a, dtype=float)
    if axis == 0:
        return np.array([math.fsum(c) for c in a.T])
    return np.array([math.fsum(r) for r in a])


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
    """Cruce binario simulado (SBX), versión estándar con recorte a los límites. p1, p2: (n, d). Devuelve dos hijos."""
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
    return (quantize_x(np.clip(c1, lower, upper), lower, upper),
            quantize_x(np.clip(c2, lower, upper), lower, upper))


def _poly_mutation(X, lower, upper, eta, pm, rng):
    """Mutación polinomial, versión estándar con recorte a los límites."""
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
    return quantize_x(np.clip(Y, lower, upper), lower, upper)


def _eval(func, constraints, X):
    F = np.asarray(func(X), dtype=float)
    if F.ndim == 1:
        F = F[:, None]
    F = quantize_f(F)
    if constraints is None:
        cv = np.zeros(X.shape[0])
    else:
        cv = quantize_f(np.maximum(np.asarray(constraints(X), dtype=float).reshape(X.shape[0]), 0.0))
    # valores no finitos se penalizan como infactibles muy malos para no romper la ordenación
    bad = ~np.all(np.isfinite(F), axis=1)
    if bad.any():
        F = np.where(np.isfinite(F), F, 1e300)
        cv = np.where(bad, cv + 1e300, cv)
    return F, cv


# ------------------------------------------------------------------ archivo externo y pulido
def _archive_update(AX, AF, X, F, cv, cap):
    """Añade las soluciones factibles al archivo y deja solo el conjunto no dominado (sin duplicados)."""
    ok = cv <= 0
    if not ok.any():
        return AX, AF
    X2 = X[ok] if AX is None else np.vstack([AX, X[ok]])
    F2 = F[ok] if AF is None else np.vstack([AF, F[ok]])
    _, i1 = np.unique(F2, axis=0, return_index=True)
    X2, F2 = X2[np.sort(i1)], F2[np.sort(i1)]
    _, i2 = np.unique(X2, axis=0, return_index=True)
    X2, F2 = X2[np.sort(i2)], F2[np.sort(i2)]
    _, fronts = fast_non_dominated_sort(F2)
    X2, F2 = X2[fronts[0]], F2[fronts[0]]
    if len(F2) > cap:   # adelgaza por hacinamiento para acotar el costo
        keep = np.argsort(-crowding_distance(F2), kind="stable")[:cap]
        X2, F2 = X2[keep], F2[keep]
    return X2, F2


def _polish(func, constraints, X, F, lower, upper, step=0.01):
    """Pulido local barato: perturba cada coordenada (±step·rango) de cada solución, en UNA evaluación
    vectorizada, y sustituye la solución por el candidato factible que la domina (el mejor por suma de
    objetivos normalizados). Devuelve (X, F, n_evaluaciones, n_mejoradas)."""
    m, d = X.shape
    span = upper - lower
    cands = []
    for j in range(d):
        for s in (-1.0, 1.0):
            C = X.copy()
            C[:, j] = np.clip(C[:, j] + s * step * span[j], lower[j], upper[j])
            cands.append(quantize_x(C, lower, upper))
    C = np.vstack(cands)
    Fc, cvc = _eval(func, constraints, C)
    parent = np.tile(np.arange(m), 2 * d)
    Fp = F[parent]
    dom = np.all(Fc <= Fp, axis=1) & np.any(Fc < Fp, axis=1) & (cvc <= 0)
    X2, F2 = X.copy(), F.copy()
    improved = 0
    if dom.any():
        scale = np.maximum(F.max(axis=0) - F.min(axis=0), 1e-12)
        score = ((Fc - F.min(axis=0)) / scale).sum(axis=1)
        score = np.where(dom, score, np.inf)
        for i in np.unique(parent[dom]):
            cand = np.where(parent == i)[0]
            b = cand[np.argmin(score[cand])]
            X2[i], F2[i] = C[b], Fc[b]
            improved += 1
    return X2, F2, int(C.shape[0]), improved


def _order_front(F, X):
    """Orden por el primer objetivo con desempates deterministas (resto de objetivos, luego variables, luego índice)."""
    keys = [X[:, j] for j in range(X.shape[1] - 1, -1, -1)] + [F[:, k] for k in range(F.shape[1] - 1, -1, -1)]
    return np.lexsort(keys)    # lexsort es estable: el último criterio (F[:, 0]) es el principal


# ------------------------------------------------------------------ NSGA-II
def nsga2(func, lower, upper, pop=80, gens=120, seed=42, constraints=None, progress=None,
          eta_c=15, eta_m=20, pc=0.9, pm=None, polish=True, archive_cap=None):
    """NSGA-II.

    Parámetros
    ----------
    func : callable (n, d) -> (n, m), minimización; una llamada por generación.
    lower, upper : límites de las variables de decisión (d,).
    constraints : callable (n, d) -> (n,) violación >= 0 (0 = factible), opcional.
    progress : callable (p, msg) opcional, una vez por generación.

    Mantiene un archivo externo con todas las soluciones factibles evaluadas (solo su conjunto no dominado, sin
    duplicados) y al final aplica un pulido local barato. Devuelve dict con X, F (frente no dominado
    aproximado, ordenado por el primer objetivo), history (por generación: gen, front_size, hv),
    evaluations (del bucle evolutivo), polish_evaluations, polish_improved, archive_size, n_feasible_front.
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

    X = quantize_x(lower + rng.random((pop, d)) * (upper - lower), lower, upper)
    F, cv = _eval(func, constraints, X)
    evals = pop
    rank, crowd, _ = _rank_and_crowding(F, cv)
    cap = int(archive_cap or 10 * pop)
    AX, AF = _archive_update(None, None, X, F, cv, cap)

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
        AX, AF = _archive_update(AX, AF, C, Fc, cvc, cap)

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

    if AX is not None:
        pe, pi = 0, 0
        if polish:
            PX, PF, pe, pi = _polish(func, constraints, AX, AF, lower, upper)
            AX, AF = _archive_update(None, None, np.vstack([AX, PX]), np.vstack([AF, PF]),
                                     np.zeros(2 * len(AF)), cap)
        order = _order_front(AF, AX)
        return {"X": AX[order], "F": AF[order], "history": history, "evaluations": int(evals),
                "polish_evaluations": int(pe), "polish_improved": int(pi), "archive_size": int(len(AF)),
                "n_feasible_front": int(len(AF))}
    front = np.where(rank == 0)[0]
    front = front[_order_front(F[front], X[front])]
    return {"X": X[front], "F": F[front], "history": history, "evaluations": int(evals),
            "polish_evaluations": 0, "polish_improved": 0, "archive_size": 0, "n_feasible_front": 0}


# ------------------------------------------------------------------ TOPSIS
def topsis(F, weights, benefit=None, normalization="vector"):
    """TOPSIS con normalización vectorial (Hwang y Yoon, 1981) o, con normalization="minmax", lineal entre el mínimo
    y el máximo de cada criterio (solo para el análisis de sensibilidad del compromiso).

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
    if normalization == "minmax":
        rng = F.max(axis=0) - F.min(axis=0)
        rng[rng == 0] = 1.0
        V = (F - F.min(axis=0)) / rng * w
    elif normalization == "vector":
        norm = np.sqrt(_stable_sum(F ** 2, axis=0))
        norm[norm == 0] = 1.0
        V = F / norm * w
    else:
        raise ValueError("normalization debe ser 'vector' o 'minmax'")
    ideal = np.where(ben, V.max(axis=0), V.min(axis=0))
    anti = np.where(ben, V.min(axis=0), V.max(axis=0))
    d_pos = np.sqrt(((V - ideal) ** 2).sum(axis=1))
    d_neg = np.sqrt(((V - anti) ** 2).sum(axis=1))
    denom = d_pos + d_neg
    closeness = np.where(denom > 0, d_neg / np.where(denom > 0, denom, 1.0), 1.0)
    closeness = quantize_f(closeness)     # el argmax no depende del último bit (empates: primer índice)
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

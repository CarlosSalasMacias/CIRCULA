"""Incertidumbre: muestreo triangular, Monte Carlo vectorizado y sensibilidad de Spearman."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import rankdata


def sample_triangular(base, pm, n, seed=42, default_pm=0.0):
    """Muestras triangulares independientes alrededor de los valores base.

    base : dict nombre -> valor base (la moda). pm : fracción de variación (float para todos, o dict
    nombre -> fracción; los nombres ausentes usan `default_pm`). Mínimo y máximo = base - |base|*pm y
    base + |base|*pm, de modo que funciona con base negativa; con base 0 o pm 0 el parámetro es constante.
    Devuelve dict nombre -> array (n,). Determinista dado `seed`.
    """
    rng = np.random.default_rng(seed)
    out = {}
    for name, b in base.items():
        frac = float(pm) if not isinstance(pm, dict) else float(pm.get(name, default_pm))
        b = float(b)
        half = abs(b) * frac
        if half == 0.0:
            rng.random(int(n))  # consume el flujo para que añadir parámetros no altere los demás
            out[name] = np.full(int(n), b)
        else:
            out[name] = rng.triangular(b - half, b, b + half, int(n))
    return out


def monte_carlo(func, samples, n, return_samples=False):
    """Evalúa `func(samples) -> dict salida -> array (n,)` y resume cada salida.

    Devuelve dict salida -> {mean, sd, median, p2_5, p97_5}; con `return_samples=True`, la tupla
    (resumen, salidas crudas).
    """
    outputs = {k: np.asarray(v, dtype=float).reshape(-1) for k, v in func(samples).items()}
    for k, v in outputs.items():
        if v.size != int(n):
            raise ValueError(f"la salida «{k}» tiene {v.size} valores y se esperaban {int(n)}")
    stats = {}
    for k, v in outputs.items():
        stats[k] = {
            "mean": float(np.mean(v)),
            "sd": float(np.std(v, ddof=1)) if v.size > 1 else 0.0,
            "median": float(np.median(v)),
            "p2_5": float(np.percentile(v, 2.5)),
            "p97_5": float(np.percentile(v, 97.5)),
        }
    return (stats, outputs) if return_samples else stats


def spearman_sensitivity(samples, outputs):
    """Coeficientes de Spearman entre cada parámetro y cada salida.

    Devuelve DataFrame (parámetros x salidas) ordenado por el máximo |rho| de cada parámetro (descendente).
    Parámetros constantes producen rho = 0.
    """
    params = list(samples.keys())
    outs = list(outputs.keys())
    R = np.zeros((len(params), len(outs)))
    out_ranks = [rankdata(np.asarray(outputs[o], dtype=float)) for o in outs]
    for i, p in enumerate(params):
        x = np.asarray(samples[p], dtype=float)
        if np.ptp(x) == 0:
            continue
        rx = rankdata(x) - rankdata(x).mean()
        for j, ry in enumerate(out_ranks):
            ryc = ry - ry.mean()
            den = np.sqrt((rx ** 2).sum() * (ryc ** 2).sum())
            R[i, j] = float((rx * ryc).sum() / den) if den > 0 else 0.0
    df = pd.DataFrame(R, index=params, columns=outs)
    order = np.argsort(-np.abs(R).max(axis=1), kind="stable") if len(params) else []
    return df.iloc[order]

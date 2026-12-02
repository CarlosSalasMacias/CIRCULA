"""Incertidumbre: muestreo triangular, Monte Carlo vectorizado y sensibilidad de Spearman."""
from __future__ import annotations

import math

import numpy as np
import pandas as pd
from scipy.stats import rankdata

# Reproducibilidad entre plataformas (WebAssembly frente a CPython nativo): todas las sumas del resumen usan
# math.fsum (suma exacta, independiente del orden y de la vectorización de numpy) y los percentiles fijan el método.


def _mean(v):
    return math.fsum(v) / len(v)


def _sd(v):
    m = _mean(v)
    return math.sqrt(math.fsum((x - m) ** 2 for x in v.tolist()) / (len(v) - 1))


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
            "mean": float(_mean(v)),
            "sd": float(_sd(v)) if v.size > 1 else 0.0,
            "median": float(np.percentile(v, 50, method="linear")),
            "p2_5": float(np.percentile(v, 2.5, method="linear")),
            "p97_5": float(np.percentile(v, 97.5, method="linear")),
        }
    return (stats, outputs) if return_samples else stats


def spearman_rho(x, y):
    """ρ de Spearman (rangos promedio en empates) con sumas exactas; 0 si alguna variable es constante."""
    rx, ry = rankdata(np.asarray(x, dtype=float)), rankdata(np.asarray(y, dtype=float))
    rx, ry = rx - _mean(rx), ry - _mean(ry)
    den = math.sqrt(math.fsum((rx * rx).tolist()) * math.fsum((ry * ry).tolist()))
    return float(math.fsum((rx * ry).tolist()) / den) if den > 0 else 0.0


def spearman_sensitivity(samples, outputs):
    """Coeficientes de Spearman entre cada parámetro y cada salida.

    Devuelve DataFrame (parámetros x salidas) ordenado por el máximo |rho| de cada parámetro (descendente).
    Parámetros constantes producen rho = 0.
    """
    params = list(samples.keys())
    outs = list(outputs.keys())
    R = np.zeros((len(params), len(outs)))
    for i, p in enumerate(params):
        x = np.asarray(samples[p], dtype=float)
        if np.ptp(x) == 0:
            continue
        for j, o in enumerate(outs):
            R[i, j] = spearman_rho(x, outputs[o])
    df = pd.DataFrame(R, index=params, columns=outs)
    order = np.argsort(-np.abs(R).max(axis=1), kind="stable") if len(params) else []   # empates: orden original
    return df.iloc[order]

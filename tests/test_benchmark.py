"""Caso equivalente a Leiva-González et al. (2025): solo orden de magnitud (factor 2), sin ajustar coeficientes."""
import json
from pathlib import Path

import numpy as np

from circula import model, pipeline

ROOT = Path(__file__).resolve().parents[1]


def test_benchmark_orden_de_magnitud():
    cfg = pipeline.merge_config(json.loads((ROOT / "config_benchmark.json").read_text(encoding="utf-8")))
    p = model.build_params(cfg)
    lo, hi = pipeline.decision_bounds(cfg)
    x = ((lo + hi) / 2)[None, :]
    assert x[0, 3] == 0.0  # ε = 0
    R = model.evaluate(x, p)
    gwp, lcc = float(R["GWP"][0]), float(R["LCC"][0])
    print("\nGWP kg/h", gwp, "LCC USD/h", lcc)
    print({k: float(v[0]) for k, v in R["impact_FU"]["GWP"].items()})
    print({k: float(v[0]) for k, v in R["cost_FU"].items()})
    assert 179 / 2 <= gwp <= 179 * 2
    assert 167.05 / 2 <= lcc <= 167.05 * 2

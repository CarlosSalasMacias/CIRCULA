"""Prueba de humo de orden de magnitud frente a Leiva-González et al. (2025). No se ajustan coeficientes.

Se compara el LCC total y el subtotal equivalente al del artículo (solo OPEX: transporte + agua + energía). Coincidir
en el total no implica coincidir en los contribuyentes.
"""
import json
from pathlib import Path

from circula import model, pipeline

ROOT = Path(__file__).resolve().parents[1]
REF_COST, REF_GWP = 167.05, 179.0


def test_benchmark_prueba_de_humo_orden_de_magnitud():
    cfg = pipeline.merge_config(json.loads((ROOT / "config_benchmark.json").read_text(encoding="utf-8")))
    p = model.build_params(cfg)
    lo, hi = pipeline.decision_bounds(cfg)
    x = ((lo + hi) / 2)[None, :]
    assert x[0, 3] == 0.0 and x[0, 4] == 0.0  # ε = 0, sin recirculación
    R = model.evaluate(x, p)
    gwp, lcc = float(R["GWP"][0]), float(R["LCC"][0])
    c = {k: float(v[0]) for k, v in R["cost_h"].items()}
    sub = c["transport"] + c["water"] + c["electricity"] + c["external_heat"]
    print(f"\nGWP {gwp:.1f} kg/h ({gwp / REF_GWP:.2f}x), LCC {lcc:.1f} USD/h ({lcc / REF_COST:.2f}x), "
          f"subtotal OPEX equivalente {sub:.1f} USD/h ({sub / REF_COST:.2f}x)")
    print({k: float(v[0]) for k, v in R["impact_FU"]["GWP"].items()})
    print(c)
    # humo: mismo orden de magnitud (factor 3); el factor 2 se reporta pero no se fuerza
    assert REF_GWP / 3 <= gwp <= REF_GWP * 3
    assert REF_COST / 3 <= lcc <= REF_COST * 3
    assert sub > 0

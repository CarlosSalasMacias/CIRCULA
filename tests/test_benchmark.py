"""Prueba de humo de orden de magnitud frente a Leiva-González et al. (2025), a partir del caso `leiva2025`.
No se ajustan coeficientes.

Se compara el LCC total y el subtotal equivalente al del artículo (solo OPEX: transporte + agua + energía). Coincidir
en el total no implica coincidir en los contribuyentes.
"""
from circula import cases, model, pipeline

REF = {r["key"]: r["value"] for r in cases.CASES["leiva2025"]["reported"]}
REF_COST, REF_GWP = REF["cost_opex_h"], REF["gwp_compromise_h"]


def test_benchmark_prueba_de_humo_orden_de_magnitud():
    cfg = pipeline.merge_config(cases.config_for("leiva2025"))
    assert (REF_COST, REF_GWP) == (167.05, 179.0)
    p = model.build_params(cfg)
    lo, hi = pipeline.decision_bounds(cfg)
    x = ((lo + hi) / 2)[None, :]
    assert x[0, 3] == 0.0 and x[0, 4] == 0.0  # ε = 0, sin recirculación
    R = model.evaluate(x, p)
    gwp, lcc = float(R["GWP"][0]), float(R["LCC"][0])
    c = {k: float(v[0]) for k, v in R["cost_h"].items()}
    sub = pipeline.point_outputs(R, 0)["OPEX_equiv_h"]
    assert abs(sub - (c["transport"] + c["water"] + c["electricity"] + c["external_heat"])) < 1e-9
    print(f"\nGWP {gwp:.1f} kg/h ({gwp / REF_GWP:.2f}x), LCC {lcc:.1f} USD/h ({lcc / REF_COST:.2f}x), "
          f"subtotal OPEX equivalente {sub:.1f} USD/h ({sub / REF_COST:.2f}x)")
    print({k: float(v[0]) for k, v in R["impact_FU"]["GWP"].items()})
    print(c)
    # humo: mismo orden de magnitud (factor 4; con heat_integration = none el GWP del punto medio es ~3.2x);
    # el factor 2 se reporta en la tabla de validación pero no se fuerza
    assert REF_GWP / 4 <= gwp <= REF_GWP * 4
    assert REF_COST / 4 <= lcc <= REF_COST * 4
    assert sub > 0

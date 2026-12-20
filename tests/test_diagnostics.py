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


# Cadenas de lenguaje de auditoría que no pueden llegar al borrador ni al material suplementario (van al registro
# interno del paquete: pendientes_autor.md y verificacion_fuentes.csv)
PROHIBIDAS = ("Source status", "Indicative", "to be checked", "Calibration assumption", "PENDIENTE", "verificar",
              "Verified", "cálculo propio", "Contraste", "model documentation", "secondary source", "docs/",
              "debe verificarse", "informado por el usuario", "el validador", "CIRCULA exige", "Esquema CARS")


def _texto(blob):
    import io
    import re
    from docx import Document
    d = Document(io.BytesIO(blob))
    t = "\n".join([p.text for p in d.paragraphs] + [c.text for tb in d.tables for r in tb.rows for c in r.cells])
    return re.sub(r"\[DATO PENDIENTE: [^\]]*\]", "", t)


def test_informe_cacao_sin_lenguaje_de_auditoria(cacao):
    for blob in (cacao.report_docx(), cacao.supplementary_docx()):
        t = _texto(blob)
        for s in PROHIBIDAS:
            assert s not in t, s


def test_informe_cacao_diagnosticos_y_supuestos(cacao):
    from circula import report
    t = _texto(cacao.report_docx())
    # diagnósticos en Resultados, con n e intervalo de Clopper-Pearson
    assert "umbral de autosuficiencia térmica" in t and "débilmente dominado" in t
    assert "28.6 % (572 de 2 000; IC 95 %: 26.6–30.6 %)" in t
    assert "69.8 % (1 397 de 2 000; IC 95 %: 67.8–71.9 %) con 80 %" in t
    assert "0 % (0 de 2 000; IC 95 %: 0–0.18 %)" in t and "0.68 CTUe/kWh, 65 veces" in t
    assert "intervalo de incertidumbre paramétrica del 95 %" in t and "ECOTOX exploratorio" in t
    assert "verificación de consistencia" in t
    # supuestos del §6, una vez cada uno, en las limitaciones
    lim = " ".join(report._limitations(cacao.R)[1])
    for frase in ("procede del NOx", "El fósforo", "lodo biológico", "furanos reasignados",
                  "no tienen los mismos límites", "ósmosis inversa", "solo de generación",
                  "precios constantes"):
        assert lim.count(frase) == 1 and t.count(frase) == 1, frase
    assert "outputs add up to 100%" in t                      # nota del Sankey: el calor latente sale del sistema
    # unidad funcional abreviada en el texto en español
    i, j = t.index("2. Materiales y Métodos"), t.index("Material suplementario")
    assert "t MS" in t[i:j] and "t dry feedstock" not in "\n".join(
        x for x in t[i:j].split("\n") if not x.startswith(("Table", "Figure")) and " | " not in x and len(x) > 200
        and x[:1].isupper() and "the " not in x)

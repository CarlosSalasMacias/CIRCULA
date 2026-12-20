"""Casos de validación frente a estudios publicados (circula/cases.py): esquema, configuración, ejecución y borrador.

El test de ejecución recorre TODOS los casos de CASES: un caso futuro entra en estas pruebas sin tocarlas.
"""
import copy
import csv
import io
import json
import zipfile

import pytest

from circula import cases, catalog, pipeline

IDS = list(cases.CASES)
FAST = {"optimization": {"pop": 20, "gens": 10}, "uncertainty": {"n_mc": 100}}


def _fast_cfg(cid, **extra):
    cfg = cases.config_for(cid)
    for k, v in FAST.items():
        cfg[k].update(v)
    cfg.update(extra)
    return cfg


# ---------------------------------------------------------------- esquema
@pytest.mark.parametrize("cid", IDS)
def test_esquema_de_cada_caso(cid):
    case = cases.CASES[cid]
    for f in cases.REQUIRED_FIELDS:
        assert case.get(f) not in (None, "", [], {}), f"{cid}: falta {f}"
    assert case["citation"].startswith(case["short"].split(" ")[0])      # APA: el primer apellido abre la cita
    assert case["doi"] in case["citation"], "la cita APA debe incluir el DOI"
    assert case["tolerance"] > 1 and isinstance(case["verified"], bool)
    assert {"title", "citation", "description", "short"} <= set(case) and isinstance(case["scope_notes"], list)
    for r in case["reported"]:
        for f in cases.REQUIRED_REPORTED:
            assert r.get(f) not in (None, ""), f"{cid}.{r.get('key')}: falta {f}"
        assert r["point"] in cases.POINTS
        assert r["circula_output"] in pipeline.point_outputs_keys()
    for pv in case["provenance"]:
        assert pv["origin"] in ("article", "assumption")
        assert (pv.get("source") if pv["origin"] == "article" else pv.get("note")), pv["key"]
    assert pipeline.check_case(cid) == []


def test_el_esquema_detecta_casos_rotos(monkeypatch):
    rotos = {}
    base = cases.CASES["leiva2025"]
    sin = copy.deepcopy(base); del sin["scope_notes"]; rotos["sin_scope"] = sin
    mal = copy.deepcopy(base); mal["reported"][0]["circula_output"] = "NO_EXISTE"; rotos["mal_output"] = mal
    pt = copy.deepcopy(base); pt["reported"][0]["point"] = "otro"; rotos["mal_punto"] = pt
    sup = copy.deepcopy(base)
    sup["provenance"].append({"key": "process.feed_kg_h", "label": "x", "origin": "assumption"}); rotos["sin_nota"] = sup
    cfg = copy.deepcopy(base); cfg["config"]["process"]["bounds"]["T_htc_C"] = [180, 400]; rotos["config_mala"] = cfg
    monkeypatch.setitem(cases.CASES, "x", {})
    for nombre, c in rotos.items():
        monkeypatch.setitem(cases.CASES, "x", c)
        assert pipeline.check_case("x"), nombre


@pytest.mark.parametrize("cid", IDS)
def test_la_configuracion_del_caso_pasa_la_validacion(cid):
    S = pipeline.Session()
    r = S.validate(cases.config_for(cid))
    assert r["ok"], r["errors"]
    assert pipeline.validate_config(pipeline.merge_config(cases.config_for(cid)))[0] == []


def test_catalogo_expone_los_casos():
    cat = pipeline.Session().catalog()
    assert set(cat["cases"]) == set(cases.CASES)
    json.dumps(cat["cases"])                                   # serializable para el worker
    for cid, c in cat["cases"].items():
        assert c["id"] == cid and c["config"] and c["reported"]
        assert all("value" in pv for pv in c["provenance"])
        assert c["config"]["feedstock"]["id"] in cat["feedstocks"] and c["config"]["lca"]["grid"] in cat["grids"]


def test_leiva_carga_lo_del_antiguo_config_benchmark():
    c = cases.CASES["leiva2025"]
    cfg = pipeline.merge_config(cases.config_for("leiva2025"))
    assert cfg["process"]["feed_kg_h"] == 300 and cfg["lca"]["transport_km"] == 300
    assert (cfg["lcca"]["transport_fixed_USD_t"], cfg["lcca"]["transport_USD_tkm"]) == (4.29, 0.2)
    assert (cfg["lcca"]["water_USD_m3"], cfg["lcca"]["electricity_USD_kWh"]) == (1.45, 0.21)
    assert cfg["process"]["bounds"]["T_htc_C"] == [180, 250] and cfg["process"]["bounds"]["t_htc_min"] == [30, 60]
    props = pipeline.effective_feedstock_props(cfg)
    assert props["moisture_pct"] == 6.06 and abs(props["ash_pct"] - 5.32 / (1 - 0.0606)) < 0.01
    assert abs(catalog.GRIDS["benchmark"]["props"]["GWP_kgCO2eq_kWh"] - 2.05e-4 * 3600) < 1e-3
    assert c["verified"] is True and c["tolerance"] == 2
    assert {r["page"].split(",")[0] for r in c["reported"]} <= {"p. 10", "p. 11", "p. 12", "p. 15"}


# ---------------------------------------------------------------- ejecución de TODOS los casos
@pytest.mark.parametrize("cid", IDS)
def test_cada_caso_corre_y_produce_la_tabla_de_validacion(cid, tmp_path):
    from docx import Document
    case = cases.CASES[cid]
    S = pipeline.Session()
    out = S.run(_fast_cfg(cid))
    v = out["validation"]
    assert v["case_id"] == cid and not v["modified"] and v["status"] == "validation"
    assert [r["key"] for r in v["rows"]] == [r["key"] for r in case["reported"]]
    for r in v["rows"]:
        assert r["circula"] is not None and r["published"] > 0 and r["within"] in (True, False)
        assert r["equivalence"] and r["page"] and r["unit"]
    assert v["scope_notes"] == case["scope_notes"]
    # consistencia: el valor de CIRCULA sale de las mismas variables que el resto de resultados
    comp = S.R["comp"]["out"]
    for r in v["rows"]:
        if r["output"] == "LCC_h":
            assert r["circula"] == pytest.approx(comp["LCC_h"])
        if r["output"] == "GWP_h" and r["point"] == "compromise":
            assert r["circula"] == pytest.approx(comp["GWP_h"])
    assert "table5_validation" in out["tables"] and len(out["tables"]["table5_validation"]["rows"]) == len(v["rows"])
    assert out["case_id"] == cid and out["case_modified"] is False
    # borrador: la comparación con el estudio publicado va en una tabla del material suplementario, numerada por
    # orden de primera cita, no en el texto principal
    from circula import report
    d = Document(io.BytesIO(S.report_docx()))
    parrafos = [p.text for p in d.paragraphs]
    assert not any(t.strip().startswith(("2.12 Reproducibilidad", "Anexo A")) for t in parrafos)
    k = report.numbering(S.R)[("S", "validation")]
    assert f"Tabla S{k}" in "\n".join(parrafos)
    sup = Document(io.BytesIO(S.supplementary_docx()))
    sp = [p.text for p in sup.paragraphs]
    assert f"Table S{k}. Comparison with published results" in "\n".join(sp)
    assert f"Comparación del modelo con {case['short']}" in sp and len(sup.tables) >= 3
    texto = "\n".join(parrafos + sp)
    assert case["citation"].split("*")[0] in texto.replace("*", "") or case["doi"] in texto
    assert all(report._neutral(note)[:40] in texto for note in case["scope_notes"])
    assert "Procedencia de los parámetros" in texto
    assert not any(t.rows[0].cells[0].text == "Metric" for t in d.tables)   # la validación va en el suplementario
    # paquete: results.json y config.json con el caso, y la tabla en CSV
    z = zipfile.ZipFile(io.BytesIO(S.zip_package()))
    res, conf = json.loads(z.read("results.json")), json.loads(z.read("config.json"))
    assert res["case_id"] == conf["case_id"] == cid and res["case_modified"] is False and conf["case_modified"] is False
    assert res["validation"]["rows"][0]["key"] == case["reported"][0]["key"]
    rows = list(csv.reader(io.StringIO(z.read("tables/validation_vs_published.csv").decode())))
    assert len(rows) == 1 + len(case["reported"]) and "tables/table5_validation.csv" in z.namelist()


def test_reproduce_analysis_funciona_con_caso(tmp_path):
    import subprocess
    import sys
    S = pipeline.Session()
    S.run(_fast_cfg(IDS[0]))
    zipfile.ZipFile(io.BytesIO(S.zip_package())).extractall(tmp_path)
    r = subprocess.run([sys.executable, "reproduce_analysis.py"], cwd=tmp_path, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


# ---------------------------------------------------------------- caso modificado
def test_case_modified_no_se_presenta_como_validacion():
    from docx import Document
    cid = IDS[0]
    short = cases.CASES[cid]["short"]
    S = pipeline.Session()
    out = S.run(_fast_cfg(cid, case_modified=True))
    v = out["validation"]
    assert v["modified"] and v["status"] == "modified" and out["case_modified"] is True
    assert all(r["within"] is None for r in v["rows"]) and v["rows"][0]["ratio"] is not None
    assert f"Configuración basada en el caso {short}, modificada por el usuario" in v["message"]
    assert any("modificada por el usuario" in w for w in out["warnings"])
    assert "n/a (modified)" in json.dumps(out["tables"]["table5_validation"]["rows"])
    assert "informative only" in out["tables"]["table5_validation"]["title"]
    # el aviso va en el texto de la Tabla S3 del material suplementario (los avisos de la corrida no van al manuscrito)
    texto = "\n".join(p.text for p in Document(io.BytesIO(S.supplementary_docx())).paragraphs)
    assert "modificada por el usuario" in texto and "no constituye una validación" in texto
    z = zipfile.ZipFile(io.BytesIO(S.zip_package()))
    assert json.loads(z.read("config.json"))["case_modified"] is True
    assert json.loads(z.read("results.json"))["case_modified"] is True


def test_diferencias_de_modelo_se_detectan_aunque_la_app_no_envie_la_marca():
    cid = IDS[0]
    cfg = _fast_cfg(cid)
    cfg["process"]["feed_kg_h"] = cfg["process"]["feed_kg_h"] * 2
    S = pipeline.Session()
    out = S.run(cfg)
    assert out["validation"]["modified"] and out["case_modified"]
    assert "difiere" in out["validation"]["message"]
    # cambiar solo la semilla, el tamaño de búsqueda o los metadatos no es modificar el modelo
    cfg2 = _fast_cfg(cid)
    cfg2["optimization"]["seed"] = 1
    cfg2["meta"]["title"] = "otro"
    assert not pipeline.Session().run(cfg2)["validation"]["modified"]


def test_sin_caso_no_hay_validacion_ni_table5():
    from docx import Document
    S = pipeline.Session()
    out = S.run({"optimization": {"pop": 20, "gens": 10}, "uncertainty": {"n_mc": 100}})
    assert out["validation"] is None and out["case_id"] is None and "table5_validation" not in out["tables"]
    parrafos = [p.text for p in Document(io.BytesIO(S.report_docx())).paragraphs]
    texto = "\n".join(parrafos)
    # sin caso no hay tabla de validación; sí la de parámetros y la de ecuaciones
    from circula import report
    sup = Document(io.BytesIO(S.supplementary_docx()))
    assert ("S", "validation") not in report.numbering(S.R) and len(sup.tables) >= 2
    assert not any("Comparación del modelo con" in p.text for p in sup.paragraphs)
    assert S.results()["case_id"] is None and S.results()["case_modified"] is False


def test_caso_desconocido_da_error():
    r = pipeline.Session().validate({"case_id": "no_existe"})
    assert not r["ok"] and any("Caso de validación desconocido" in e for e in r["errors"])


# ---------------------------------------------------------------- entrenamiento: los tres casos del selector
def test_el_selector_tiene_exactamente_tres_casos():
    assert IDS == ["leiva2025", "urbanowska2020", "benavente2017"]
    assert set(pipeline.Session().catalog()["cases"]) == set(IDS)


def test_leiva_fija_transporte_sin_tortuosidad_ni_retorno_y_lo_dice():
    c = cases.CASES["leiva2025"]
    cfg = pipeline.merge_config(cases.config_for("leiva2025"))
    assert cfg["lca"]["tortuosity"] == 1.0 and cfg["lca"]["transport_roundtrip"] is False
    pv = {p["key"]: p for p in c["provenance"]}
    assert "64.29" in pv["lca.tortuosity"]["note"] and "Golecha" in pv["lca.tortuosity"]["note"]
    assert any("Golecha" in t and "64.29" in t for t in c["scope_notes"])
    assert pipeline.Session().catalog()["cases"]["leiva2025"]["provenance"][0]["key"]


def test_urbanowska_punto_unico_y_datos_del_articulo():
    c = cases.CASES["urbanowska2020"]
    cfg = pipeline.merge_config(cases.config_for("urbanowska2020"))
    b = cfg["process"]["bounds"]
    assert all(v[0] == v[1] for v in b.values())
    assert (b["T_htc_C"][0], b["t_htc_min"][0], b["water_ratio"][0], b["eta_tr"][0]) == (200, 270, 12, 0)
    props = pipeline.effective_feedstock_props(cfg)
    assert props["moisture_pct"] == 91.34 and props["VM_pct"] == 63.6 and props["ash_pct"] == 8.1
    assert abs(props["FC_pct"] - 28.3) < 1e-9 and props["HHV_MJ_kg"] == 19.74
    daf = 1 - 0.081
    assert abs(props["C_pct"] - 44.63 * daf) < 1e-6 and abs(props["N_pct"] + props["S_pct"] - 3.86 * daf) < 1e-6
    assert not c["verified"] and c["tolerance"] > 1
    notes = " ".join(c["scope_notes"])
    for s in ("270 min (p. 3 y p. 7)", "150 min de la p. 5 son de otro estudio", "log R₀ = 5.38", "30 % de la DQO", "en base seca"):
        assert s in notes, s
    assert "DISCREPANCIA" not in str(c["provenance"]) and "5.14" not in str(c)
    tm = {r["key"]: r for r in c["reported"]}
    assert (tm["hhv_char"]["value"], tm["cake_moisture"]["value"], tm["cod_purge"]["value"]) == (23.63, 51.32, 31650.0)
    assert tm["nh4_purge"]["like_for_like"] is False and tm["doc_purge"]["like_for_like"] is False
    assert tm["doc_purge"]["value"] == 15281.0
    out = pipeline.Session().run(_fast_cfg("urbanowska2020"))
    assert any("Punto de operación único" in w for w in out["warnings"])
    assert not any("degenerado" in w for w in out["warnings"])


def test_benavente_metricas_de_jerarquia_y_veredicto():
    c = cases.CASES["benavente2017"]
    kinds = {r["key"]: r.get("kind", "ratio") for r in c["reported"]}
    assert kinds["ecotox_effluent_share"] == "min_share" and kinds["gwp_top_stage"] == "top_stage"
    S = pipeline.Session()
    out = S.run(_fast_cfg("benavente2017"))
    rows = {r["key"]: r for r in out["validation"]["rows"]}
    assert rows["ecotox_effluent_share"]["within"] is True and rows["ecotox_effluent_share"]["circula"] >= 0.99
    assert rows["gwp_top_stage"]["within"] is True and rows["gwp_top_stage"]["circula"] == 1.0
    assert rows["gwp_top_stage"]["detail"] and rows["ecotox_effluent_share"]["ratio"] is None
    # las dos métricas de jerarquía son informativas (no equivalentes): el 99 % es por metales y T.3 no dice que domine la energía
    assert rows["gwp_top_stage"]["like_for_like"] is False and rows["ecotox_effluent_share"]["like_for_like"] is False
    assert c["tolerance"] == 2.5 and rows["elec_consumed"]["tolerance"] == 3 and rows["hhv_char"]["tolerance"] == 1.15
    # electricidad: CIRCULA/publicado = 0.30 queda fuera (se informa tal cual); HHV del hidrochar dentro de 1.15
    assert rows["elec_consumed"]["within"] is False and rows["hhv_char"]["within"] is True
    assert out["validation"]["n_total"] == 3 and out["validation"]["n_total_all"] == 10
    assert rows["cod_liquid"]["like_for_like"] is False and rows["toc_liquid"]["like_for_like"] is False
    assert rows["et_net"]["like_for_like"] is False and rows["hydrochar_moisture"]["like_for_like"] is False
    assert "mecanismo distinto" in rows["ecotox_effluent_share"]["equivalence"]
    assert rows["heat_consumed"]["unit"] == "MJ/kg" and rows["elec_consumed"]["unit"] == "kWh/kg"
    t5 = out["tables"]["table5_validation"]
    assert "Comparison" in t5["columns"] and any("stage ranked first" in str(r) for r in t5["rows"])
    # residuo real del SI-1 (ya no es el proxy de Mendecka), 2 h y cierre de composición con O por diferencia
    p = S.R["p"]
    assert p["moisture_pct"] == 70.0 and p["ash_pct"] == 5.51 and p["HHV_MJ_kg"] == 24.81
    assert abs(p["C_pct"] + p["H_pct"] + p["N_pct"] + p["O_pct"] + p["S_pct"] + p["ash_pct"] - 100.0) < 1e-3
    assert S.R["cfg"]["process"]["bounds"]["t_htc_min"] == [120, 120]
    assert "Mendecka" not in c["feedstock_def"]["name"] and c["feedstock_def"]["id"] == "tpomw_benavente"
    # severidad dentro del dominio de calibración (log R0 de 180 °C/30 min a 250 °C/60 min)
    import math
    assert 3.83 <= math.log10(120 * math.exp((225 - 100) / 14.75)) <= 6.19
    assert abs(model_channiwala_check() - 24.81) < 0.1
    assert S.R["cfg"]["process"]["bounds"]["eta_tr"] == [0, 0] and S.R["cfg"]["process"]["bounds"]["heat_recovery"] == [0, 0]


def test_el_esquema_valida_los_tipos_de_comparacion(monkeypatch):
    base = copy.deepcopy(cases.CASES["benavente2017"])
    bad = copy.deepcopy(base)
    next(r for r in bad["reported"] if r["key"] == "ecotox_effluent_share")["denominator"] = "NO_EXISTE"
    next(r for r in bad["reported"] if r["key"] == "gwp_top_stage")["stages"] = ["transport"]
    bad["reported"][0]["kind"] = "otro"
    monkeypatch.setitem(cases.CASES, "x", bad)
    errs = pipeline.check_case("x")
    assert any("denominator" in e for e in errs) and any("top_stage" in e for e in errs) and any("kind" in e for e in errs)


def model_channiwala_check():
    """Channiwala y Parikh con la composición publicada del SI-1 (O publicado = 32.2552): debe dar ~24.81 MJ/kg."""
    from circula import model
    return float(model.channiwala(56.11, 7.39, 0.0243, 32.2552, 0.7506, 5.51))

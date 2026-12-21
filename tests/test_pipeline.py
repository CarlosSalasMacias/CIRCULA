"""Pipeline completo: determinismo, borrador, paquete y reproducción."""
import io
import re
import json
import subprocess
import sys
import zipfile
from pathlib import Path

import numpy as np
import pytest

from circula import pipeline

ROOT = Path(__file__).resolve().parents[1]
CFG = {"optimization": {"pop": 20, "gens": 10, "seed": 7}, "uncertainty": {"n_mc": 200},
       "process": {"functional_unit": "1 t dry"}}


@pytest.fixture(scope="module")
def sess():
    s = pipeline.Session()
    s.run(CFG)
    return s


def test_determinismo(sess):
    s2 = pipeline.Session()
    s2.run(CFG)
    assert json.dumps(sess.results()) == json.dumps(s2.results())
    assert sess.summary["balance"]["closed"]


def _todo_el_texto(d):
    celdas = [c.text for t in d.tables for r in t.rows for c in r.cells]
    return "\n".join([p.text for p in d.paragraphs] + celdas)


def test_nombre_del_software_solo_donde_corresponde(sess):
    """El manuscrito describe el modelo, no la herramienta: «CIRCULA» solo aparece con su versión (Métodos,
    disponibilidad de código, declaración de herramientas y nota del borrador), en el enlace y en el nombre del
    archivo suplementario."""
    import re
    from docx import Document
    from circula import report
    permitido = re.compile(r"CIRCULA v\d+\.\d+\.\d+|github\.com/\S*CIRCULA|CIRCULA_material")
    for blob in (sess.report_docx(), report.build_supplementary_docx(sess.R)):
        texto = _todo_el_texto(Document(io.BytesIO(blob)))
        assert "CIRCULA" not in permitido.sub("", texto)
    texto = _todo_el_texto(Document(io.BytesIO(sess.report_docx())))
    metodos = texto[texto.index("2. Materiales y Métodos"):texto.index("3. Resultados")]
    assert len(re.findall(r"CIRCULA v\d", metodos)) == 1


def test_docx(sess):
    from docx import Document
    d = Document(io.BytesIO(sess.report_docx()))
    texto = "\n".join(p.text for p in d.paragraphs)
    for k in ("Table 1.", "Table 2.", "Table 3.", "Table 4.", "Table 5.", "Table 6.", "Figure 1.", "Figure 2.",
              "Figure 3.", "Figure 4.", "Figure 5.", "Figure 6.", "2.12 Ruta alternativa", "3.7 HTC + gasificación",
              "4.1 Limitaciones del estudio"):
        assert k in texto
    # los escenarios secundarios (escala, crédito de vapor, TOPSIS) van al material suplementario
    assert "Table 7." not in texto and "3.8 " not in texto and "3.9 " not in texto
    assert len(d.tables) == 6 and len(d.inline_shapes) == 6
    # tablas y figuras numeradas por orden de primera cita en el texto
    cuerpo = texto[texto.index("2. Materiales y Métodos"):texto.index("Material suplementario")]
    for pal, cap in (("Tabla", "Table"), ("Figura", "Figure")):
        citas = [int(m) for m in re.findall(rf"{pal} (\d+)", cuerpo)]
        primeras = list(dict.fromkeys(citas))
        assert primeras == sorted(primeras) == list(range(1, len(primeras) + 1)), (pal, primeras)
        assert all(f"{cap} {k}." in texto for k in primeras)
    # los análogos citados en los supuestos del caso de estudio figuran en Referencias
    for cita, ref in (("Lucian y Fiori, 2017", "Lucian, M., & Fiori, L. (2017)"),
                      ("González-Arias et al., 2021", "González-Arias, J., Baena-Moreno"),
                      ("Kamaruzaman et al., 2024", "Kamaruzaman, N., Kansha")):
        assert cita in texto and ref in texto
    # portada: título propuesto, autores marcadores y fijos (penúltima y último), afiliaciones y correspondencia
    from circula import report
    assert d.paragraphs[0].text == report.proposed_title(sess.R) == sess.R["text"]["title"]
    autores = d.paragraphs[1].text
    assert autores.startswith("[DATO PENDIENTE: autor 1]") and "Karime Montes-Escobar2,3, Carlos Salas-Macías4,2*" in autores
    # el título propuesto va en inglés; la UBO es la segunda afiliación de Carlos Salas-Macías (comparte el n.º 2)
    # sin crédito por el vapor exportado el sistema se describe como tratamiento, no como valorización
    cabeza = "Valorization of " if sess.R["p"]["steam_credit"] else "Treatment of "
    assert d.paragraphs[0].text.startswith(cabeza) and "hydrothermal carbonization" in d.paragraphs[0].text
    _, affs = report.title_page_data()
    assert len(affs) == 4 and affs[1].startswith("Centro de Investigación y Desarrollo en Ciencias de la Ingeniería-CIDCI")
    assert "Universidad Bernardo O’Higgins" in texto and "carlos.salas@utm.edu.ec" in texto
    assert "* Autor de correspondencia" in texto and "Carlos Alfredo Salas-Macías" in texto
    assert "[Autores]" not in texto and "[Afiliación]" not in texto
    # caso de estudio: supuestos declarados en 2.1 y escenarios de escala en el material suplementario
    sup_txt = "\n".join(p.text for p in Document(io.BytesIO(sess.supplementary_docx())).paragraphs)
    assert "planta hipotética de referencia" in texto and "Escala y régimen de operación" in sup_txt
    assert "radio de acopio y el personal se mantienen fijos" in sup_txt
    esc = {r["label"]: r for r in sess.R["scale"]}
    assert esc["Mitad del caudal"]["LCC"] > esc["Caso base"]["LCC"] > esc["Doble del caudal"]["LCC"]
    assert esc["Estacional (4 000 h/año)"]["LCC"] > esc["Caso base"]["LCC"]
    assert esc["Doble del caudal"]["GWP"] == pytest.approx(esc["Caso base"]["GWP"])
    # palabras clave e indicaciones generadas con el residuo de la corrida
    kw = next(p.text for p in d.paragraphs if p.text.startswith("Palabras clave:"))
    assert "completar" not in kw and "carbonización hidrotermal" in kw
    # sin indicaciones para los autores en el manuscrito (van al registro interno, que se exporta aparte)
    assert "[Escriba" not in texto and "Esquema CARS" not in texto and "Indicaciones:" not in texto
    assert "BORRADOR GENERADO" not in texto
    # todo el texto en negro, cuerpo justificado, sin la sección 2.12 de reproducibilidad
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import RGBColor
    for st in ("Normal", "Title", "Heading 1", "Heading 2"):
        assert d.styles[st].font.color.rgb == RGBColor(0, 0, 0)
    assert d.styles["Normal"].paragraph_format.alignment == WD_ALIGN_PARAGRAPH.JUSTIFY
    assert "2.12 Reproducibilidad" not in texto and "Disponibilidad de datos y código" in texto
    # tablas 1-3 en páginas horizontales; columna de estado de la fuente sin marcas ✓/✗
    from docx.enum.section import WD_ORIENT
    assert sum(sc.orientation == WD_ORIENT.LANDSCAPE for sc in d.sections) == 2      # Tablas 2 y 3 (la Tabla 1, con citas cortas, cabe en vertical)
    cab = [c.text for c in d.tables[1].rows[0].cells]
    assert cab[3] == "Source" and "Source status" not in cab and len(d.tables[1].rows) <= 25   # Tabla 2 corta
    assert "Table 2. Most influential parameters" in texto and "Material suplementario" in texto
    sup = Document(io.BytesIO(sess.supplementary_docx()))
    st = "\n".join(p.text for p in sup.paragraphs)
    assert "Table S1." in st and len(sup.tables) >= 2 and len(sup.tables[0].rows) > 80
    assert sup.tables[0].rows[0].cells[4].text == "Data basis"
    assert not any("✗" in c.text or "User input" in c.text for t in d.tables for r in t.rows for c in r.cells)
    # solo los [DATO PENDIENTE: …] se resaltan en amarillo, y solo en portada, disponibilidad y declaraciones
    from docx.enum.text import WD_COLOR_INDEX
    en_tablas = [r.text for t in d.tables for row in t.rows for c in row.cells for par in c.paragraphs for r in par.runs
                 if r.font.highlight_color == WD_COLOR_INDEX.YELLOW]
    marcados = [r.text for p in d.paragraphs for r in p.runs if r.font.highlight_color == WD_COLOR_INDEX.YELLOW]
    assert not en_tablas and marcados and all(m.startswith("[DATO PENDIENTE: ") for m in marcados)
    i_res, i_disp = texto.index("Resumen"), texto.index("Disponibilidad de datos y código")
    assert "DATO PENDIENTE" not in texto[i_res:i_disp]


def test_etiquetas_de_fuente_del_manuscrito(sess):
    """Sin datos cambiados no hay «Set by the user»; las marcas internas no llegan al manuscrito."""
    from docx import Document
    from circula import report
    tab = lambda s: {r[0]: r[3] for r in report.make_tables(s.R)["table1_feedstock_process"]["rows"]}
    t1 = tab(sess)
    assert not any(v.startswith(report.USER) for v in t1.values())
    assert t1["Feed rate (dry solids)"] == t1["Operating time"] == t1["Feedstock transport distance"] == report.ASSUMED
    assert t1["External heat source"] == t1["Heat integration"] == report.DEFAULT_SETTING
    assert t1["HTC temperature (bounds)"] == report.DEFAULT_RANGE
    for name, b in (("main", sess.report_docx()), ("sup", sess.supplementary_docx())):
        d = Document(io.BytesIO(b))
        txt = "\n".join(p.text for p in d.paragraphs) + "\n".join(c.text for t in d.tables for r in t.rows for c in r.cells)
        txt = re.sub(r"\[DATO PENDIENTE: [^\]]*\]", "", txt)      # campos que completan los autores
        for mark in ("PENDIENTE", "pendiente de verificar", "Pending verification", "Avisos de la corrida",
                     report.USER):
            assert mark not in txt, (name, mark)
    # un dato cambiado sí se declara como del usuario, y solo ese
    s2 = pipeline.Session()
    s2.run({**CFG, "process": {**CFG["process"], "feed_kg_h": 500.0}})
    t2 = tab(s2)
    assert t2["Feed rate (dry solids)"] == report.USER
    assert t2["Operating time"] == report.ASSUMED


def test_zip_y_reproduccion(sess, tmp_path):
    z = zipfile.ZipFile(io.BytesIO(sess.zip_package()))
    nombres = set(z.namelist())
    for n in ("results.json", "config.json", "reproduce_analysis.py", "requirements.txt", "LEEME.md",
              "borrador_circula.docx", "circula/pipeline.py", "figures/Figure_1_Hotspots_300dpi.png",
              "figures/Figure_2_Pareto.svg", "figures/Figure_3_Flows_300dpi.png", "figures/Figure_4_Uncertainty.svg",
              "figures/Figure_5_Tornado_600dpi.png",
              "tables/table3_pareto.csv", "tables/pareto_front_full.csv"):
        assert n in nombres, n
    # el paquete es publicable: sin registro interno ni estado de verificación de las fuentes
    assert not any(n.startswith("registro_interno") or "unverified" in n for n in nombres)
    cab = z.read("tables/parameters.csv").decode().splitlines()[0].split(",")
    assert "data_basis" in cab and "verified" not in cab and "status" not in cab
    assert "Registro interno" not in z.read("LEEME.md").decode()
    for n in nombres:
        if n.endswith((".csv", ".md", ".json")):
            assert "PENDIENTE" not in z.read(n).decode("utf-8", "ignore"), n
    z.extractall(tmp_path)
    r = subprocess.run([sys.executable, "reproduce_analysis.py"], cwd=tmp_path, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    # modo estricto: misma plataforma -> identidad (frente, compromiso e intervalos de Monte Carlo)
    r = subprocess.run([sys.executable, "reproduce_analysis.py", "--estricto"], cwd=tmp_path, capture_output=True,
                       text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "Frente de Pareto: diferencia máxima 0.00 %" in r.stdout
    assert "Intervalos de Monte Carlo: diferencia máxima 0.00 %" in r.stdout


def test_ecotox_da_frente_con_conflicto():
    cfg = json.loads((ROOT / "config_ejemplo.json").read_text(encoding="utf-8"))
    cfg["optimization"].update({"objective2": "ECOTOX", "pop": 40, "gens": 40})
    cfg["uncertainty"]["n_mc"] = 100
    s = pipeline.Session()
    s.run(cfg)
    F = s.R["front"]["F"]
    distintas = {tuple(r.round(9)) for r in F}
    assert len(distintas) >= 10
    assert (F[:, 0].max() - F[:, 0].min()) / F[:, 0].max() >= 0.05
    assert not s.R["degeneracy"]["degenerate"]


def test_deteccion_de_frente_degenerado():
    import numpy as np
    assert pipeline.degeneracy(np.tile([[10.0, 5.0]], (30, 1)))["degenerate"]            # puntos idénticos
    F = np.column_stack([np.linspace(10, 10.05, 30), np.linspace(5, 4.99, 30)])         # rango < 2 %
    assert pipeline.degeneracy(F)["degenerate"]
    F = np.column_stack([np.linspace(10, 14, 30), np.linspace(5, 3, 30)])
    d = pipeline.degeneracy(F)
    assert not d["degenerate"] and d["spearman_f1_f2"] < -0.99
    # con una muestra del espacio de diseño alineada, ρ refleja la muestra y no el frente
    S = np.column_stack([np.linspace(1, 2, 50), np.linspace(3, 4, 50)])
    assert pipeline.degeneracy(F, F_space=S)["spearman_f1_f2"] > 0.99
    # caso real: GWP sin crédito de vapor da un frente degenerado y el borrador lo dice
    cfg = json.loads((ROOT / "config_ejemplo.json").read_text(encoding="utf-8"))
    cfg["optimization"].update({"objective2": "GWP", "pop": 20, "gens": 10})
    cfg["uncertainty"]["n_mc"] = 100
    s = pipeline.Session()
    out = s.run(cfg)
    assert s.R["degeneracy"]["degenerate"]
    if s.R["degeneracy"]["degenerate"]:
        assert any("degenerado" in w for w in out["warnings"])
        assert "no están en conflicto significativo" in out["text"]["results"]


def test_csv_con_filas_del_mismo_largo_y_cabecera_de_decision(sess):
    import csv
    from circula import export, model
    for name, data in export.tables_csv(sess.R).items():
        rows = list(csv.reader(io.StringIO(data.decode("utf-8"))))
        assert all(len(r) == len(rows[0]) for r in rows), name
    head = next(csv.reader(io.StringIO(export.tables_csv(sess.R)["pareto_front_full.csv"].decode())))
    assert head[:6] == model.DECISION_NAMES


def test_frente_sin_dominadas_ni_duplicados(sess):
    import numpy as np
    F = sess.R["front"]["F"]
    X = sess.R["front"]["X"]
    le = np.all(F[:, None, :] <= F[None, :, :], axis=2) & np.any(F[:, None, :] < F[None, :, :], axis=2)
    assert not le.any()                                   # ninguna solución dominada por otra del frente
    assert len({tuple(r) for r in X}) == len(X) and len({tuple(r) for r in F}) == len(F)
    cv = sess.R["convergence"]
    assert len(cv["hv"]) == 4 and cv["hv_rel_variation"] is not None
    assert "convergence" in sess.results() and "active_bounds" in sess.results()


def test_pulido_no_deja_dominadas():
    import numpy as np
    from circula import optimizer
    f = lambda X: np.column_stack([X[:, 0], 1 + X[:, 1] ** 2 + (1 - X[:, 0]) ** 2])  # noqa: E731
    r = optimizer.nsga2(f, [0, 0], [1, 1], pop=20, gens=5, seed=1)
    assert r["polish_evaluations"] > 0
    F = r["F"]
    assert not (np.all(F[:, None, :] <= F[None, :, :], axis=2) & np.any(F[:, None, :] < F[None, :, :], axis=2)).any()


def test_registro_interno_aparte(sess):
    """El registro interno se exporta como documento propio, fuera del paquete publicable."""
    from docx import Document
    d = Document(io.BytesIO(sess.internal_registry_docx()))
    texto = "\n".join(p.text for p in d.paragraphs)
    for h in ("Pendientes de los autores", "Versión y cambios de la configuración",
              "Valores sin verificar que usa el análisis", "Verificación de fuentes", "no se publica"):
        assert h in texto, h
    assert any(t.rows[0].cells[0].text == "Tabla" for t in d.tables)


def test_reproduccion_tres_niveles_con_divergencia(sess, tmp_path):
    """Alterar ligeramente las X del frente: niveles 1-2 siguen (reevalúan X guardadas) y el 3 es equivalente."""
    z = zipfile.ZipFile(io.BytesIO(sess.zip_package()))
    z.extractall(tmp_path)
    res = json.loads((tmp_path / "results.json").read_text(encoding="utf-8"))
    import numpy as np
    from circula import model
    cfg = pipeline.merge_config(json.loads((tmp_path / "config.json").read_text(encoding="utf-8")))
    p = model.build_params(cfg)

    def alterar(eps):
        X = np.array(res["pareto"]["X"])
        lo, hi = pipeline.decision_bounds(cfg)
        X2 = np.clip(X * (1 + eps), lo, hi)
        R = model.evaluate(X2, p)
        r2 = json.loads(json.dumps(res))
        r2["pareto"]["X"] = X2.tolist()
        r2["pareto"]["F"] = np.column_stack([R["LCC"], R[res["objective2"]]]).tolist()
        (tmp_path / "results.json").write_text(json.dumps(r2), encoding="utf-8")

    # divergencia leve en X (el nivel 3 se compara con la reejecución real, que es idéntica en X)
    alterar(1e-4)
    r = subprocess.run([sys.executable, "reproduce_analysis.py"], cwd=tmp_path, capture_output=True, text=True)
    assert "Nivel 1" in r.stdout and "Nivel 1 (reevaluación determinista de las X guardadas, tol. 1e-9): OK" in r.stdout
    assert "Nivel 2" in r.stdout and "tol. 1e-6): OK" in r.stdout
    assert "equivalente dentro de la tolerancia del algoritmo estocástico" in r.stdout and r.returncode == 0, r.stdout
    # divergencia grande: el frente guardado es otro (compromiso 30 % distinto) -> el nivel 3 falla
    res2 = json.loads((tmp_path / "results.json").read_text(encoding="utf-8"))
    res2["compromise"]["out"]["LCC"] *= 1.3
    res2["pareto"]["F"] = (np.array(res2["pareto"]["F"]) * 1.3).tolist()
    (tmp_path / "results.json").write_text(json.dumps(res2), encoding="utf-8")
    r = subprocess.run([sys.executable, "reproduce_analysis.py"], cwd=tmp_path, capture_output=True, text=True)
    assert r.returncode == 1 and "SUPERA la tolerancia" in r.stdout


def test_difmax_del_script_de_reproduccion_ignora_ruido_de_balance_pero_no_otras_diferencias():
    """Los residuos de balance (valor exacto 0) pueden diferir en ~1e-14 entre CPython y el navegador: no deben hacer fallar
    el modo estricto; cualquier otra magnitud sigue exigiendo identidad relativa."""
    from circula import export
    ns = {}
    src = next(v for v in vars(export).values() if isinstance(v, str) and "def difmax(" in v)
    start = src.index("RUIDO_ABS")
    exec(src[start:src.index("def nivel(")], ns)
    d = ns["difmax"]
    assert d({"mass_err_pct": -1.6e-14}, {"mass_err_pct": 0.0}) == 0.0
    assert d({"GWP": 1.0 + 1e-10}, {"GWP": 1.0}) > 1e-12
    assert d({"mass_err_pct": 1e-3}, {"mass_err_pct": 0.0}) == 1.0


def test_ubicacion_red_precios_y_etiquetas(monkeypatch):
    """La ubicación fija la red y los precios con fuente, salvo que el usuario los dé; cada campo lleva su tipo."""
    from circula import catalog
    kinds = {f["key"]: f["kind"] for f in catalog.FIELDS}
    assert kinds["location"] == kinds["feedstock.id"] == "project" and kinds["meta.location"] == "optional"
    assert {kinds[catalog.CONFIG_PATHS[k]] for k in catalog.CASE_ASSUMPTIONS} == {"assumption"}
    assert all(catalog.PARAMS[k]["status"] == "assumption" for k in catalog.CASE_ASSUMPTIONS)
    assert not {"meta.title", "meta.authors", "meta.affiliation", "meta.dpi"} & set(kinds)
    assert "meta" not in {g["key"] for g in catalog.GROUPS}
    assert kinds["lcca.electricity_USD_kWh"] == kinds["lca.grid"] == "local"
    assert kinds["feedstock.overrides.C_pct"] == "feedstock" and kinds["params.y0"] == "model"
    assert all(g is None or g in catalog.GRIDS for g in (v["grid"] for v in catalog.LOCATIONS.values()))
    assert pipeline.merge_config({"location": "MX"})["lca"]["grid"] == "MX"
    assert pipeline.merge_config({"location": "MX", "lca": {"grid": "EC"}})["lca"]["grid"] == "EC"
    monkeypatch.setitem(catalog.LOCATIONS["MX"], "prices",
                        {"electricity_USD_kWh": {"value": 0.123, "source": "prueba", "verified": True}})
    assert pipeline.merge_config({"location": "MX"})["lcca"]["electricity_USD_kWh"] == 0.123
    assert pipeline.merge_config({"location": "MX", "lcca": {"electricity_USD_kWh": 0.2}})["lcca"][
        "electricity_USD_kWh"] == 0.2
    assert catalog.param_origin("electricity_USD_kWh", 0.123, "MX") == ("prueba", "verified")
    assert catalog.param_origin("electricity_USD_kWh", 0.2, "MX")[1] == "indicative"
    cfg = pipeline.merge_config({"location": "MX"})
    assert not any(k == "electricity_USD_kWh" for _, k, _, _ in pipeline.unverified_items(cfg))
    assert pipeline.validate_config(pipeline.merge_config({"location": "XX"}))[0]


def test_precios_ecuador():
    """Ecuador: electricidad industrial en media tensión (ARCONEL 2026) y gas natural en terminal (Petroecuador)."""
    from circula import catalog
    ec = pipeline.merge_config({"location": "EC"})["lcca"]
    assert ec["electricity_USD_kWh"] == 0.1169 and ec["natural_gas_USD_MJ"] == 0.00493
    gal = pipeline.merge_config({"location": "EC_GAL_SCZ"})["lcca"]
    assert gal["electricity_USD_kWh"] == 0.1169            # Galápagos está en el grupo 2 de distribuidoras
    assert gal["natural_gas_USD_MJ"] == catalog.PARAMS["natural_gas_USD_MJ"]["value"]   # sin gas natural
    # la cifra del catálogo se reconstruye con los cargos del pliego (franjas por horas + demanda en 7920 h/año)
    e = (50 * 0.1178 + 20 * 0.1318 + 90 * 0.1001 + 8 * 0.1178) / 168 + 12 * 4.576 / 7920
    assert round(e, 4) == 0.1169
    assert round(5.981393 / 1.15 / 1055.05585, 5) == 0.00493
    assert catalog.param_origin("electricity_USD_kWh", 0.1169, "EC")[1] == "verified"
    assert pipeline.merge_config({"location": "MX"})["lcca"]["discount_rate"] == 0.10   # TSD de la SHCP
    # Ecuador: tasa administrativa de 12 % documentada por la Revista de la CEPAL; dato indicativo (sin norma oficial)
    assert pipeline.merge_config({"location": "EC"})["lcca"]["discount_rate"] == 0.12
    assert catalog.param_origin("discount_rate", 0.12, "EC")[1] == "literature"   # Castillo y Zhangallimbay (2021)
    # mano de obra de Ecuador: costo mínimo legal por trabajador (SBU 2026)
    W = 12 * 482
    assert round(W + W / 12 + 482 + 0.0833 * W + 0.1115 * W, 2) == 7874.72
    lc = pipeline.merge_config({"location": "EC"})["lcca"]
    assert lc["labor_USD_worker_y"] == 7874.72 and lc["labor_workers"] == 4.0
    assert catalog.param_origin("labor_USD_worker_y", 7874.72, "EC")[1] == "calculated"
    # Galápagos: remuneración × IPCEG 2025-2026 (1.8777; LOREG, Disposición General Cuarta), décima cuarta sin ajuste
    Wg = 12 * 482 * 1.8777
    assert round(Wg + Wg / 12 + 482 + 0.0833 * Wg + 0.1115 * Wg, 2) == 14363.32
    galab = pipeline.merge_config({"location": "EC_GAL_SCZ"})["lcca"]["labor_USD_worker_y"]
    assert galab == 14363.32
    assert catalog.param_origin("labor_USD_worker_y", galab, "EC_GAL_SCZ")[1] == "calculated"
    # agua (Portoviejo, industrial) y cenizas (relleno sanitario de Quito): indicativos, solo en el continente
    assert lc["water_USD_m3"] == 1.50 and lc["ash_disposal_USD_t"] == 30.08
    assert catalog.param_origin("water_USD_m3", 1.50, "EC")[1] == "indicative"
    gal = pipeline.merge_config({"location": "EC_GAL_SCZ"})["lcca"]
    # agua de Santa Cruz: ordenanza 92-CC-GADMSC-2020, Puerto Ayora, industrial > 50 m³/mes, sin alcantarillado
    assert gal["water_USD_m3"] == 1.55
    assert catalog.param_origin("water_USD_m3", 1.55, "EC_GAL_SCZ")[1] == "verified"
    # agua de Isabela: ordenanza de 2018 (RO 370), productiva, 150 m³/mes o más, tarifa nominal (sin la rebaja del 50 %)
    isa = pipeline.merge_config({"location": "EC_GAL_ISA"})["lcca"]
    assert isa["water_USD_m3"] == 2.60
    assert catalog.param_origin("water_USD_m3", 2.60, "EC_GAL_ISA")[1] == "verified"
    # cenizas en Galápagos: relleno del continente + flete SPTMF 009/11 + operador portuario (CGREG 010-2023), sin IVA
    assert gal["ash_disposal_USD_t"] == round(30.08 + 64.68 * 1.40, 2) == 120.63
    assert pipeline.merge_config({"location": "EC_GAL_SCR"})["lcca"]["ash_disposal_USD_t"] == 112.61
    # agua de San Cristóbal: ordenanza ORD-004-GADCSC-2016, industrial > 50 m³/mes, sin alcantarillado (verificada)
    assert pipeline.merge_config({"location": "EC_GAL_SCR"})["lcca"]["water_USD_m3"] == 1.92
    assert catalog.param_origin("water_USD_m3", 1.92, "EC_GAL_SCR")[1] == "verified"
    assert pipeline.merge_config({"location": "EC_GAL_ISA"})["lcca"]["ash_disposal_USD_t"] == round(30.08 + 71.48 * 1.20, 2)
    assert catalog.param_origin("ash_disposal_USD_t", 120.63, "EC_GAL_SCZ")[1] == "indicative"
    # Manabí (Portoviejo): el agua es la del cantón (verificada); las cenizas siguen con la tasa de Quito (indicativa)
    pvj = pipeline.merge_config({"location": "EC_MAN_PVJ"})["lcca"]
    assert pvj["water_USD_m3"] == 1.50 and pvj["ash_disposal_USD_t"] == 30.08
    assert catalog.param_origin("water_USD_m3", 1.50, "EC_MAN_PVJ")[1] == "verified"
    assert catalog.param_origin("ash_disposal_USD_t", 30.08, "EC_MAN_PVJ")[1] == "indicative"
    assert catalog.LOCATIONS["EC_MAN_PVJ"]["grid"] == "EC"
    # red de Ecuador: GWP oficial; AP, EP, smog y PM calculados con datos publicados (docs/entrenamiento/26_red_ecuador_traci.md);
    # ODP y ECOTOX: USLCI por tecnología × mix de 2025 (docs/entrenamiento/31_red_ecuador_odp_ecotox.md)
    g = catalog.GRIDS["EC"]["props"]
    assert (g["ODP_kgCFC11eq_kWh"], g["ECOTOX_CTUe_kWh"]) == (1.354e-8, 1.044e-2)
    assert g["GWP_kgCO2eq_kWh"] == 0.1113
    import importlib.util
    spec = importlib.util.spec_from_file_location("red_ecuador_traci", ROOT / "docs" / "entrenamiento" / "red_ecuador_traci.py")
    rec = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rec)
    total = rec.compute()["total"]
    # los factores TRACI copiados en el script son los del catálogo
    tc = catalog.TRACI
    assert rec.TRACI["AP"] == {k: tc["AP"]["cf"][k] for k in ("SO2", "NOx")}
    assert rec.TRACI["EP"]["NOx"] == tc["EP"]["cf"]["NOx"]
    assert abs(rec.TRACI["EP"]["PO4_water"] - tc["EP"]["cf"]["P_water"] * rec.P_IN_PO4) < 1e-12
    assert rec.TRACI["SMOG"] == {k: tc["SMOG"]["cf"][k] for k in ("NOx", "CO")}
    assert rec.TRACI["PM"] == {"PM": tc["PM"]["cf"]["PM2.5"], **{k: tc["PM"]["cf"][k] for k in ("SO2", "NOx", "CO")}}
    for prop, cat in rec.EC_CALCULATED.items():
        assert g[prop] == float(f"{total[cat]:.4g}"), prop
    assert (g["AP_kgSO2eq_kWh"], g["EP_kgNeq_kWh"], g["SMOG_kgO3eq_kWh"], g["PM_kgPM25eq_kWh"]) == (
        1.378e-3, 4.402e-5, 2.104e-2, 1.199e-4)
    calc = catalog.GRID_CALCULATED_PROPS["EC"]
    assert set(calc) == set(rec.EC_CALCULATED) | {"ODP_kgCFC11eq_kWh", "ECOTOX_CTUe_kWh"} and len(calc) == 6
    assert not set(calc) & set(catalog.GRID_VERIFIED_PROPS["EC"])
    assert catalog.catalog_json("x")["grid_calculated_props"]["EC"] == calc
    # pendientes del pipeline: ninguna propiedad de la red de Ecuador continental
    pend = {k for t, k, _, _ in pipeline.unverified_items(pipeline.merge_config({"location": "EC"})) if t == "red"}
    assert pend == set()
    # Tabla S1: base de los datos de cada propiedad de la red
    from circula import report
    ses = pipeline.Session()
    ses.run({**CFG, "location": "EC"})
    rows = [r for r in report.make_tables(ses.R)["table2_inventory_cost"]["rows"] if r[0].startswith("Grid (")]
    status = {r[0].split(": ", 1)[1]: r[4] for r in rows}
    assert len(rows) == 7
    assert sum(v == "Derived from published data" for v in status.values()) == 6
    assert sum(v == "Primary published data" for v in status.values()) == 1
    assert sum(v == report.PENDING for v in status.values()) == 0
    assert "Derived from published data" in report.BASIS_NOTE
    # Galápagos (motores diésel): AP, EP y smog con el NOx directo de los motores ecuatorianos (Ramirez et al., 2019)
    # caracterizado con los factores TRACI del propio catálogo; ODP con la razón de ciclo de vida de esos motores
    tc = catalog.TRACI
    for gid in ("EC_GAL_SCZ", "EC_GAL_SCR", "EC_GAL_ISA"):
        gp = catalog.GRIDS[gid]["props"]
        nox = 6.97e-3 / 0.672 * gp["GWP_kgCO2eq_kWh"]
        assert abs(gp["AP_kgSO2eq_kWh"] - tc["AP"]["cf"]["NOx"] * nox) < 1e-15
        assert abs(gp["EP_kgNeq_kWh"] - tc["EP"]["cf"]["NOx"] * nox) < 1e-15
        assert abs(gp["SMOG_kgO3eq_kWh"] - tc["SMOG"]["cf"]["NOx"] * nox) < 1e-12
        assert abs(gp["ODP_kgCFC11eq_kWh"] / gp["GWP_kgCO2eq_kWh"] - 1.02e-7 / 0.776) < 1e-15
        # ecotoxicidad: razón ecotoxicidad/GWP de «Electricity - OIL - US average» (USLCI) por el GWP oficial
        assert abs(gp["ECOTOX_CTUe_kWh"] / gp["GWP_kgCO2eq_kWh"] - 74.88 / 1747) < 1e-15
        assert catalog.GRID_CALCULATED_PROPS[gid] == ["ODP_kgCFC11eq_kWh", "ECOTOX_CTUe_kWh"]
        assert catalog.GRID_VERIFIED_PROPS[gid] == ["GWP_kgCO2eq_kWh"]

    # GDMTH, mediana del SIN: horas por franja de la Tabla 5 y FIX de octubre de 2026
    w = [(203 * a + 162 * b) / 365 / 168 for a, b in ((56, 56), (102, 90), (10, 22))]
    e = 0.1801 + 0.0076 + 0.0069 + w[0] * 0.8870 + w[1] * 1.5841 + w[2] * 1.8842
    assert round((e + 12 * (67.68 + 386.39) / 7920) / 18.434, 4) == 0.1227
    assert pipeline.merge_config({"location": "MX"})["lcca"]["electricity_USD_kWh"] == 0.1227
    assert catalog.param_origin("electricity_USD_kWh", 0.1227, "MX")[1] == "verified"


# ---------------------------------------------------------------------------------------------------------
# Flujos (Sankey) y Monte Carlo pareado
# ---------------------------------------------------------------------------------------------------------
def test_flow_summary_cierra_energia_y_carbono():
    import numpy as np
    from circula import model
    p = model.build_params(pipeline.merge_config(CFG))
    lo, hi = pipeline.decision_bounds(pipeline.merge_config(CFG))
    for ni in ("internal", "none"):
        p["heat_integration"] = ni
        for frac in (0.2, 0.5, 0.8):
            Rv = model.evaluate((lo + (hi - lo) * frac)[None, :], p)
            fl = model.flow_summary(Rv, p, 0)
            E, C = fl["energy"], fl["carbon"]
            assert all(isinstance(v, float) and v >= 0 for v in list(E.values()) + list(C.values()))
            sumideros = (E["steam_export"] + E["effluent_organics"] + E["htc_loss"] + E["dry_loss"] + E["gasif_loss"]
                         + E["boiler_loss"] + E["ext_loss"])
            assert sumideros == pytest.approx(E["feed"] + E["ext_in"], rel=1e-6)
            assert E["process_heat"] == pytest.approx(E["steam_reused"] + E["ext_heat"], rel=1e-6)
            assert C["C_feed"] == pytest.approx(C["C_htc_gas"] + C["C_flue"] + C["C_effluent"], rel=1e-6)
            ch = model.characterize(p)
            c_ind = float(Rv["m_daf_kg_h"][0]) * float(ch["C_daf"]) / float(Rv["fu_per_h"][0])
            assert C["C_feed"] == pytest.approx(c_ind, rel=1e-6)
            assert C["C_effluent_treated"] + C["C_effluent_discharged"] == pytest.approx(C["C_effluent"], rel=1e-9)
            assert C["C_flue"] == pytest.approx(C["C_hydrochar"], rel=1e-9)


def test_cinco_figuras_y_mc_pareado(sess):
    from circula import plotting
    figs = sess.figures(dpi=60)
    assert list(figs) == ["Figure_1_Hotspots", "Figure_2_Pareto", "Figure_3_Flows", "Figure_4_Uncertainty",
                          "Figure_5_Tornado", "Figure_6_Routes"]
    assert all(b[:4] == b"\x89PNG" for b in figs.values())
    assert list(plotting.FIGURE_NAMES.values()) == list(figs)
    pr = sess.R["mc"]["paired"]
    assert pr["available"]
    assert all(0.0 <= v <= 1.0 for v in pr["p_better"].values())
    assert sess.results()["monte_carlo"]["paired"]["available"] is True
    assert sess.results()["compromise"]["flows"]["energy"]["feed"] > 0
    assert "mc_samples" in sess.R["plot"] and sess.R["plot"]["mc_samples"]["ref"] is not None


def test_punto_fijo_sin_comparacion_pareada():
    from circula import cases
    s = pipeline.Session()
    s.run(cases.config_for("benavente2017"))
    pr = s.R["mc"]["paired"]
    assert pr["available"] is False and pr["p_better"] is None and pr["median_diff_pct"] is None
    assert s.R["plot"]["mc_samples"]["ref"] is None
    figs = s.figures(dpi=60)
    assert len(figs) == 5


def test_mano_de_obra_migracion():
    """Una configuración antigua con el total (`labor_USD_y`) conserva ese total."""
    lc = pipeline.merge_config({"lcca": {"labor_USD_y": 90000.0}})["lcca"]
    assert "labor_USD_y" not in lc
    assert lc["labor_workers"] * lc["labor_USD_worker_y"] == 90000.0
    d = pipeline.merge_config({})["lcca"]
    assert d["labor_workers"] * d["labor_USD_worker_y"] == 80000.0


def test_escenario_regional_cascarilla_manabi():
    """Cascarilla de café en Ecuador: escenario de escala acotado por la oferta de Manabí (INEC × 1 t/t de grano)."""
    from docx import Document
    from circula import catalog
    cfg = json.loads(json.dumps(CFG))
    cfg.update(location="EC", feedstock={"id": "coffee_husk"})
    s = pipeline.Session()
    s.run(cfg)
    esc = {r["label"]: r for r in s.R["scale"]}
    reg = esc["Oferta de Manabí"]
    h = esc["Caso base"]["operating_h_y"]
    assert reg["t_y"] == pytest.approx(1150.0) and reg["feed_wet_kg_h"] == pytest.approx(1150.0 * 1000 / h)
    assert reg["LCC"] > esc["Mitad del caudal"]["LCC"] > esc["Caso base"]["LCC"]
    # los escenarios de escala van en el material suplementario
    texto = "\n".join(p.text for p in Document(io.BytesIO(s.supplementary_docx())).paragraphs)
    assert "«oferta de Manabí» (1 150 t/año, 132 kg/h de sólidos secos)" in texto and "Tsigkou et al., 2025" in texto
    assert "Tsigkou, K., Demissie" in texto and "Encuesta de Superficie y Producción" in texto
    # sin ubicación, o con otro residuo, no hay escenario regional
    assert catalog.regional_supply({"feedstock": {"id": "coffee_husk"}}) is None
    assert catalog.regional_supply({"feedstock": {"id": "rice_husk"}, "location": "EC"}) is None


def test_tabla_s2_ecuaciones(sess):
    """La Tabla S2 del suplementario resume las ecuaciones con su origen; las propias de este estudio nombran la
    literatura en que se basan y cada autor citado figura en las referencias del borrador."""
    from docx import Document
    from circula import report
    t = sess.R["tables"]["table_s2_equations"] if "tables" in sess.R else report.make_tables(sess.R)["table_s2_equations"]
    assert t["title"].startswith("Table S2.") and len(t["rows"]) == len(report.EQUATIONS)
    origins = {r[3] for r in t["rows"]}
    assert origins <= {"Published", "Adapted", "This study", "Balance"} and "This study" in origins
    refs = "\n".join(report.REFERENCES)
    for blk, eq, mean, origin, src in report.EQUATIONS:
        if origin in ("Published", "Adapted"):
            assert "(" in src, eq            # cita una fuente con año
    for autor in ("Channiwala", "Overend", "Vallejo", "Urbanowska", "Mendecka", "Funke", "Gunarathne", "Golecha",
                  "Medina-Martos", "Hwang", "Wagner", "Lombardi", "Kulkarni", "Zeng", "Corvalán", "Peters"):
        assert any(autor in src for *_, src in report.EQUATIONS) and autor in refs, autor
    sup = Document(io.BytesIO(sess.supplementary_docx()))
    assert any(p.text.startswith("Table S2. Model equations") for p in sup.paragraphs)
    main = "\n".join(p.text for p in Document(io.BytesIO(sess.report_docx())).paragraphs)
    assert "Tabla S2 del material suplementario" in main and "Tabla S2, ecuaciones del modelo" in main


def test_comparacion_de_rutas(sess):
    """La corrida compara el compromiso HTC con la gasificación directa (Tabla 6, Figura 6, results.json)."""
    rt = sess.R["routes"]
    assert rt and rt["balance"]["closed"]
    assert set(rt["keys"]) >= {"LCC", "GWP", sess.R["obj2"]}
    assert all(0.0 <= v <= 1.0 for v in rt["p_htc_better"].values())
    assert rt["n_paired"] > 0
    mo = rt["moisture"]
    assert [r["moisture_pct"] for r in mo["rows"]] == list(pipeline.MOISTURE_GRID)
    for k, c in mo["crossover_pct"].items():
        assert c is None or 10.0 <= c <= 90.0
    assert "table6_routes" in sess.summary["tables"]
    assert sess.results()["direct_route"]["out"]["LCC"] > 0


def test_sin_rutas_en_casos_de_validacion():
    from circula import cases
    s = pipeline.Session()
    s.run({**cases.config_for("benavente2017"), "uncertainty": {"n_mc": 50}})
    assert s.R["routes"] is None and "table6_routes" not in s.summary["tables"]


def test_borrador_sin_rutas_del_repositorio(sess):
    """El manuscrito y el suplementario no remiten a archivos internos del repositorio (docs/..., circula/...)."""
    import re
    from docx import Document
    for b in (sess.report_docx(), sess.supplementary_docx()):
        d = Document(io.BytesIO(b))
        txt = [p.text for p in d.paragraphs] + [c.text for t in d.tables for r in t.rows for c in r.cells]
        assert not [x for x in txt if re.search(r"docs/|circula/\w+\.py|\b[A-Z_]+\.md\b", x)]

def test_cruces_de_humedad_y_pares_vacios():
    """Detección de todos los cambios de signo con su dirección y P = NaN sin pares factibles."""
    import numpy as np
    M = np.array([10.0, 20.0, 30.0, 40.0, 50.0])
    assert pipeline._sign_changes(M, np.array([1.0, -1.0, -2.0, 1.0, 2.0])) == [(10.0, 20.0, True), (30.0, 40.0, False)]
    assert pipeline._sign_changes(M, np.array([1.0, 0.0, -1.0, -1.0, -1.0])) == [(10.0, 20.0, True)]
    assert pipeline._sign_changes(M, np.ones(5)) == []
    pb, md = pipeline._paired_stats({"LCC": np.ones(3)}, {"LCC": np.ones(3)}, np.zeros(3, bool), ("LCC",))
    assert np.isnan(pb["LCC"]) and np.isnan(md["LCC"])


def test_cruce_con_incertidumbre(sess):
    mo = sess.R["routes"]["moisture"]
    for k, lst in mo["crossings"].items():
        assert all(10.0 <= x["moisture_pct"] <= 90.0 for x in lst)
        mx = mo["mc"][k]
        assert 0.0 <= mx["frac_with_crossover"] <= 1.0
        if mx["median"] is not None:
            assert mx["p2_5"] <= mx["median"] <= mx["p97_5"]


def test_escenario_credito_de_vapor(sess):
    """Con y sin crédito por el vapor exportado: solo cambian los términos del crédito, en ambas rutas."""
    st = sess.R["steam"]
    rows = {(r["route"], r["credit"]): r for r in st["rows"]}
    assert set(rows) == {("htc", False), ("htc", True), ("direct", False), ("direct", True)}
    assert st["base_credit"] is False
    comp = sess.R["comp"]["out"]
    assert rows[("htc", False)]["LCC"] == pytest.approx(comp["LCC"])
    assert rows[("direct", False)]["LCC"] == pytest.approx(sess.R["routes"]["out"]["LCC"])
    for route in ("htc", "direct"):
        a, b = rows[(route, False)], rows[(route, True)]
        if a["Q_exp_MJ_FU"] > 0:
            assert b["LCC"] < a["LCC"] and b["GWP"] < a["GWP"]
        else:
            assert b["LCC"] == pytest.approx(a["LCC"]) and b["GWP"] == pytest.approx(a["GWP"])
    assert "table7_steam" in __import__("circula.report", fromlist=["x"]).make_tables(sess.R)
    assert sess.results()["steam_credit_scenario"]["rows"]


def test_tabla_s1_con_rango_monte_carlo_y_rho(sess):
    from circula import catalog, report
    """La Tabla S1 lista el rango triangular del Monte Carlo y la ρ de Spearman de cada parámetro."""
    R = sess.R
    T = report.make_tables(R)["table2_inventory_cost"]
    assert T["columns"][5:] == ["Monte Carlo range", "ρ LCC", f"ρ {R['obj2']}"]
    assert all(len(r) == len(T["columns"]) for r in T["rows"])
    by = {r[0]: r for r in T["rows"]}
    pm = R["mc"]["pm"]
    for k, pr in catalog.PARAMS.items():
        if pr["label_en"] not in by or k in ("feed_kg_h", "operating_h_y", "transport_km"):
            continue
        rng, rl = by[pr["label_en"]][5], by[pr["label_en"]][6]
        if k in pm and pm[k] > 0 and float(R["p"][k]) != 0:
            v = float(R["p"][k])
            lo, hi = sorted((v * (1 - pm[k]), v * (1 + pm[k])))
            assert rng.startswith(f"{report.n(lo)} – {report.n(hi)}"), (k, rng)
            assert rl == report.rho_txt(R['sens'].loc[k, 'LCC'])
        elif k not in pm:
            assert rng == "fixed" and rl == "–"
    assert any(r[0].startswith("Gasifier equivalence ratio") for r in T["rows"])   # ER varía: está en la S1


def test_limites_activos_explicados_con_el_modelo(sess):
    """Cada límite activo se explica evaluando el compromiso con esa variable en el límite opuesto."""
    from circula import model, report
    R = sess.R
    be = R["bound_effects"]
    assert [e["variable"] for e in be] == [d["variable"] for d in R["active_bounds"]]
    for e in be:
        j = model.DECISION_NAMES.index(e["variable"])
        x2 = np.array(R["comp"]["x"], float)
        x2[j] = e["other_bound"]
        Rv = model.evaluate(x2[None, :], dict(R["p"]))
        assert abs(float(Rv["LCC"][0]) - e["other"]["LCC"]) < 1e-9 * max(1, e["other"]["LCC"])
        assert abs(e["at"]["LCC"] - float(R["comp"]["out"]["LCC"])) < 1e-6 * max(1, e["at"]["LCC"])
    txt = " ".join(report._bound_text(R))
    if any(e["variable"] == "T_htc_C" for e in be):
        assert "llevar la temperatura del HTC de" in txt


def test_segundo_objetivo_justificado_por_conflicto(sess):
    """El conflicto de GWP y ECOTOX con el LCC se mide en la muestra factible y se informa en Métodos 2.9."""
    from circula import report, uncertainty
    R = sess.R
    oc = R["objective_conflict"]
    assert set(oc) == {"GWP", "ECOTOX"}
    for d in oc.values():
        assert d["n_samples"] == R["degeneracy"]["n_space_samples"]
        assert -1 <= d["spearman_lcc"] <= 1 and d["n_nondominated"] >= 1
    # el ρ del objetivo elegido coincide con el que usa el diagnóstico de degeneración
    assert abs(oc[R["obj2"]]["spearman_lcc"] - R["degeneracy"]["spearman_f1_f2"]) < 1e-12
    # con el ejemplo por defecto el GWP va con el costo y la ecotoxicidad no
    if R["obj2"] == "ECOTOX":
        assert oc["GWP"]["spearman_lcc"] > 0.8 and oc["ECOTOX"]["spearman_lcc"] < 0
        txt = " ".join(report._obj2_text(R))
        assert "El GWP está alineado con el LCC" in txt
        assert f"ρ = {oc['GWP']['spearman_lcc']:.2f}" in txt


def test_energia_hidrochar_figura3_desglosa_ey_y_reabsorcion(sess):
    """La fracción de energía en el hidrochar (Figure 3) = EY de un paso + orgánicos reabsorbidos al recircular."""
    from circula import report
    R = sess.R
    E = R["comp"]["flows"]["energy"]
    ey = float(R["comp"]["out"]["EY"])
    tot = 100 * E["hydrochar"] / E["feed"]
    assert tot >= 100 * ey - 1e-9
    txt = report._ey_split(R)
    if tot - 100 * ey >= 0.05:
        assert "rendimiento energético EY de un paso" in txt and "reabsorbidos" in txt
    else:
        assert txt == ""


def test_formato_borrador_citas_leyendas_y_parrafos(sess):
    """Tabla 1 con citas cortas (sin DOI) y sus referencias en la lista; leyendas sin cursiva; párrafos ≤ 140
    palabras en Métodos y Resultados salvo una oración más larga que el límite."""
    from docx import Document
    from circula import report
    T = report.make_tables(sess.R)
    t1 = T["table1_feedstock_process"]
    assert all("doi" not in r[3].lower() and all(len(c) <= 120 for c in r[3].split("; ")) for r in t1["rows"])
    d = Document(io.BytesIO(sess.report_docx()))
    ps = [p for p in d.paragraphs]
    for p in ps:
        if p.text.startswith(("Table ", "Figure ")) and p.runs and p.runs[0].bold:
            assert not any(r.italic for r in p.runs), p.text[:40]
    i = [k for k, p in enumerate(ps) if p.text == "Referencias"][0]
    refs = "\n".join(p.text for p in ps[i + 1:])
    for r in t1["rows"]:
        for m in report._CITE.finditer(report._short_src(r[3])):
            au, yr = m.group(1).split()[0], re.search(r"\d{4}", m.group(1)).group(0)
            assert re.search(rf"{re.escape(au)}[^\n]*?\({yr}", refs), m.group(1)
    on = False
    for p in ps:
        if p.text.startswith("2. Materiales"):
            on = True
        if p.text.startswith("4. Discusión"):
            break
        nota = bool(p.runs) and p.runs[0].font.size is not None and p.runs[0].font.size.pt < 10   # nota de tabla
        if on and not nota and not p.style.name.startswith("Heading") and not p.text.startswith(("Table", "Figure", "[")):
            w = len(p.text.split())
            assert w <= 140 or max(len(x.split()) for x in report._sentences(p.text)) > 70, (w, p.text[:60])


def test_reflow_une_y_parte_parrafos():
    from circula import report
    s = "Una oración de prueba con once palabras para medir el reparto. "
    largo = (s * 30).strip()                    # 330 palabras
    out = report._reflow([largo])
    assert len(out) == 3 and all(80 <= len(t.split()) <= 140 for t in out)
    cortos = report._reflow([(s * 4).strip(), (s * 5).strip()])
    assert len(cortos) == 1 and len(cortos[0].split()) == 99
    assert report._sentences("Según Lucian et al. (2017) y la U.S. EPA. Fin de la prueba.") == [
        "Según Lucian et al. (2017) y la U.S. EPA.", "Fin de la prueba."]


def test_frente_informa_variables_efectivas_y_formato(sess):
    """El frente y el compromiso informan la razón de agua y la recirculación efectivas (las que usa el modelo):
    reevaluar en ellas da los mismos objetivos. Tabla 3 con nota y decimales fijos; Tabla 2 sin ceros finales."""
    import numpy as np
    from circula import model, report
    R = sess.R
    X = np.asarray(R["front"]["X"])
    o = model.evaluate(X, R["p"])
    assert np.allclose(o["water_ratio_eff"], X[:, 2]) and np.allclose(o["water_recycle_eff"], X[:, 4])
    assert np.allclose(np.column_stack([o["LCC"], o[R["obj2"]]]), R["front"]["F"], rtol=1e-9)
    assert np.allclose(R["comp"]["x"], X[R["front"]["idx"]])
    T = report.make_tables(R)
    t3 = T["table3_pareto"]
    assert "effective" in t3["note"] and all(re.fullmatch(r"\d+\.\d", r[2]) for r in t3["rows"])
    assert not any(re.fullmatch(r"\d+\.\d*0", r[1]) for r in T["table2_key_parameters"]["rows"])
    assert report.nv(0.85) == "0.85" and report.nv(2.0) == "2" and report.nv(1500.0) == "1500"


def test_recirculacion_un_solo_mecanismo():
    """b_r = 0 por defecto: el rendimiento de un paso no depende de r y la recirculación solo actúa por la
    reabsorción r·k_acc (más energía en el hidrochar, menos orgánicos en la purga)."""
    import numpy as np
    from circula import catalog, model, pipeline
    assert catalog.PARAMS["b_r"]["value"] == 0.0
    p = model.build_params(pipeline.merge_config({}))
    X = np.array([[200.0, 60.0, 8.0, 0.5, 0.0, 0.8], [200.0, 60.0, 8.0, 0.5, 0.5, 0.8]])
    o = model.evaluate(X, p)
    assert o["Y_daf"][0] == o["Y_daf"][1] and o["EY"][0] == o["EY"][1]
    assert o["E_char_MJ_h"][1] > o["E_char_MJ_h"][0] and o["DOC_kg_h"][1] < o["DOC_kg_h"][0]


def test_factor_de_instalacion_con_fuente():
    """install_factor = factor de Lang de plantas de sólidos (Towler y Sinnott, 2022) y escala todo el CAPEX."""
    import numpy as np
    from circula import catalog, model, pipeline
    pr = catalog.PARAMS["install_factor"]
    assert pr["value"] == 3.1 and pr["status"] == "literature" and "Towler" in pr["source"]
    X = np.array([[200.0, 60.0, 8.0, 0.5, 0.0, 0.8]])
    caps = []
    for f in (2.0, 3.1):
        p = model.build_params(pipeline.merge_config({"params": {"install_factor": f}}))
        caps.append(float(model.evaluate(X, p)["capex_total_USD"][0]))
    assert abs(caps[1] / caps[0] - 3.1 / 2.0) < 1e-9


def test_precios_mexico():
    """México: costo mínimo legal por trabajador (LFT, LSS, INFONAVIT 2026) y tarifas en UMA de Centro, Tabasco."""
    from circula import catalog
    SM, UMA, FX = 315.04, 117.31, 18.434
    sbc = SM * 383 / 365
    cuotas = (0.70 + 1.05 + 1.75 + 2.0 + 6.026 + 1.0 + 0.54355 + 5.0 + 2.375) / 100
    total = 365 * (SM + 0.2040 * UMA + cuotas * sbc) + 15 * SM + 12 * 0.25 * SM
    assert round(total / FX, 2) == 8357.58
    assert 2.51 <= sbc / UMA <= 3.00                      # tramo de la cuota de cesantía y vejez (6.026 % en 2026)
    mx = pipeline.merge_config({"location": "MX"})["lcca"]
    assert mx["labor_USD_worker_y"] == 8357.58
    assert mx["water_USD_m3"] == round(0.1 * UMA / FX, 4) == 0.6364
    assert mx["ash_disposal_USD_t"] == round(7 * UMA / FX, 2) == 44.55
    assert mx["natural_gas_USD_MJ"] == catalog.PARAMS["natural_gas_USD_MJ"]["value"]   # sin fuente oficial aún
    assert catalog.param_origin("water_USD_m3", 0.6364, "MX")[1] == "verified"


def test_redes_cl_co_pe_calculadas_con_metodo_hibrido():
    # Chile, Colombia y Perú: GWP oficial; las otras seis categorías calculadas con datos publicados
    # (docs/entrenamiento/30_red_cl_co_pe.md): RETC en Chile y U.S. Electricity Baseline por tecnología × mix oficial
    import importlib.util
    from circula import catalog, pipeline
    spec = importlib.util.spec_from_file_location("red_cl_co_pe", ROOT / "docs" / "entrenamiento" / "red_cl_co_pe.py")
    rcp = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rcp)
    tc = catalog.TRACI
    for cat, d in rcp.TRACI.items():   # los factores TRACI copiados en el script son los del catálogo
        for s, v in d.items():
            assert abs(v - tc[cat]["cf"][s]) < 1e-12, (cat, s)
    prop = {"AP": "AP_kgSO2eq_kWh", "EP": "EP_kgNeq_kWh", "SMOG": "SMOG_kgO3eq_kWh", "PM": "PM_kgPM25eq_kWh",
            "ODP": "ODP_kgCFC11eq_kWh", "ECOTOX": "ECOTOX_CTUe_kWh"}
    gwp = {"CL": 0.247, "CO": 0.220, "PE": 0.151}
    for gid in ("CL", "CO", "PE"):
        g = catalog.GRIDS[gid]["props"]
        f = rcp.factors(gid)
        assert g["GWP_kgCO2eq_kWh"] == gwp[gid]
        for cat, p in prop.items():
            assert g[p] == float(f"{f[cat]:.4g}"), (gid, p)
        assert set(catalog.GRID_CALCULATED_PROPS[gid]) == set(prop.values())
        assert not set(catalog.GRID_CALCULATED_PROPS[gid]) & set(catalog.GRID_VERIFIED_PROPS.get(gid, []))
        # contraste sin ajustar: el GWP del método se declara en la fuente, no sustituye al oficial
        assert f"{f['GWP']:.3g}" in catalog.GRIDS[gid]["source"]
    # Ecuador continental y Galápagos: ODP y ECOTOX con el mismo script
    fe = rcp.factors("EC")
    assert catalog.GRIDS["EC"]["props"]["ODP_kgCFC11eq_kWh"] == float(f"{fe['ODP']:.4g}")
    assert catalog.GRIDS["EC"]["props"]["ECOTOX_CTUe_kWh"] == float(f"{fe['ECOTOX']:.4g}")
    assert f"{fe['GWP']:.3g}" in catalog.GRIDS["EC"]["source"]
    assert abs(catalog._GAL_ECOTOX_GWP - rcp.galapagos_ecotox_per_gwp()) < 1e-15
    # de la red solo queda pendiente el GWP de Perú (sin cambio en este método)
    for loc in ("CL", "CO", "PE"):
        pend = {k for t, k, _, _ in pipeline.unverified_items(pipeline.merge_config({"location": loc})) if t == "red"}
        assert pend == ({"PE.GWP_kgCO2eq_kWh"} if loc == "PE" else set()), (loc, pend)


def test_fuentes_de_la_red_y_referencias_completas():
    """Cada categoría de la red cita su propio origen; las tablas conservan todas las referencias del valor."""
    from circula import catalog, report
    R = {"cfg": {"lca": {"grid": "EC"}, "case_id": None}, "grid": {"source": catalog.GRIDS["EC"]["source"]}}
    c = report.grid_source_cells(R)
    assert c["GWP"] == "Ministerio de Ambiente y Energía et al. (2026)"
    assert all("Ramirez et al. (2019)" in c[k] and "National" not in c[k] for k in ("AP", "EP", "SMOG", "PM"))
    assert c["ODP"] == c["ECOTOX"] == "National Renewable Energy Laboratory (2026); ARCONEL (2026b); CENACE (2026)"
    assert all("ARCONEL (2026b)" in c[k] for k in ("AP", "EP", "SMOG", "PM"))
    # dos entradas de ARCONEL de 2026: cada cita encuentra solo la suya
    arc = sorted(x for x in report.REFERENCES if x.startswith("Agencia de Regulación"))
    assert [report._cited(x, "ARCONEL (2026a)") for x in arc] == [True, False]
    assert [report._cited(x, "ARCONEL, 2026b") for x in arc] == [False, True]
    assert report.grid_source_cell(R).startswith("Ministerio de Ambiente y Energía et al. (2026)")
    for gid in catalog.GRIDS:           # ningún GWP oficial atribuido a USLCI
        Rg = {"cfg": {"lca": {"grid": gid}, "case_id": None}, "grid": {"source": catalog.GRIDS[gid]["source"]}}
        assert "National Renewable" not in report.grid_source_cells(Rg)["GWP"], gid
    src = lambda k: report._source_cell(catalog.source_en(catalog.PARAMS[k]["source"]))
    assert "Mendecka et al. (2020)" in src("f_phenolics") and "Mendecka et al. (2020)" in src("f_furans")
    assert "Mielcarek et al. (2025)" in src("e_tr_kWh_kgCOD")
    assert "Taskhiri" not in report._source_cell(catalog.source_en(catalog.BACKGROUND["truck"]["source"]))  # contraste


def test_rho_sin_ceros_falsos():
    from circula import report
    assert report.rho_txt(-0.0017) == "-0.0017"
    assert report.rho_txt(0.015) == "0.015"
    assert report.rho_txt(0.0996) == "0.10"
    assert report.rho_txt(0.456) == "0.46"
    assert report.rho_txt(0.0) == "0"

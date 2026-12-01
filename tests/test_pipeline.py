"""Pipeline completo: determinismo, borrador, paquete y reproducción."""
import io
import json
import subprocess
import sys
import zipfile
from pathlib import Path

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


def test_docx(sess):
    from docx import Document
    d = Document(io.BytesIO(sess.report_docx()))
    texto = "\n".join(p.text for p in d.paragraphs)
    for k in ("Table 1.", "Table 2.", "Table 3.", "Table 4.", "Figure 1.", "Figure 3."):
        assert k in texto
    assert "[espacio para 2 oraciones de contexto local]" in texto
    assert len(d.tables) == 4 and len(d.inline_shapes) == 3


def test_zip_y_reproduccion(sess, tmp_path):
    z = zipfile.ZipFile(io.BytesIO(sess.zip_package()))
    nombres = set(z.namelist())
    for n in ("results.json", "config.json", "reproduce_analysis.py", "requirements.txt", "LEEME.md",
              "borrador_circula.docx", "circula/pipeline.py", "figures/Figure_1_Pareto_300dpi.png",
              "figures/Figure_2_Hotspots.svg", "figures/Figure_3_Tornado_600dpi.png",
              "tables/table3_pareto.csv", "tables/pareto_front_full.csv"):
        assert n in nombres, n
    z.extractall(tmp_path)
    r = subprocess.run([sys.executable, "reproduce_analysis.py"], cwd=tmp_path, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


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

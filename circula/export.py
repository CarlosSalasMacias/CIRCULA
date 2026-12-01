"""Paquete de reproducibilidad (.zip): figuras, tablas, resultados, configuración efectiva y script de reproducción.

Contenido:
  figures/               Figure_1..3 en PNG (300 y 600 dpi) y SVG
  tables/                tablas 1-4 y tablas auxiliares en CSV
  results.json           resultados numéricos (los que verifica reproduce_analysis.py)
  config.json            configuración efectiva (con versión de CIRCULA y semilla)
  circula/               copia del paquete que produjo el análisis
  reproduce_analysis.py  script independiente: reejecuta con config.json y compara con results.json (1e-9)
  requirements.txt, LEEME.md, borrador_circula.docx
"""
from __future__ import annotations

import csv
import io
import json
import zipfile
from pathlib import Path

from . import catalog, plotting, report

_PKG_DIR = Path(__file__).resolve().parent

REPRODUCE = r'''"""Reproduce el análisis de CIRCULA con config.json y verifica que coincide con results.json.

Uso:
    pip install -r requirements.txt
    python reproduce_analysis.py                 # reejecuta y compara (tolerancia 1e-9)
    python reproduce_analysis.py --salida otra   # carpeta de salida (figuras y borrador regenerados)

Código de salida: 0 si todos los resultados coinciden; 1 si alguno difiere.
"""
import argparse
import json
import math
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))          # usa la copia de circula/ incluida en este paquete

from circula import pipeline  # noqa: E402

TOL = 1e-9


def comparar(a, b, ruta, diffs):
    """Compara recursivamente dos estructuras JSON; los números con tolerancia relativa y absoluta."""
    if isinstance(b, dict):
        if not isinstance(a, dict) or set(a) != set(b):
            diffs.append(f"{ruta}: claves distintas")
            return
        for k in b:
            comparar(a[k], b[k], f"{ruta}.{k}", diffs)
    elif isinstance(b, list):
        if not isinstance(a, list) or len(a) != len(b):
            diffs.append(f"{ruta}: longitud distinta")
            return
        for i, (x, y) in enumerate(zip(a, b)):
            comparar(x, y, f"{ruta}[{i}]", diffs)
    elif isinstance(b, bool) or isinstance(b, str) or b is None:
        if a != b:
            diffs.append(f"{ruta}: {a!r} != {b!r}")
    else:
        if a is None or not math.isclose(a, b, rel_tol=TOL, abs_tol=TOL):
            diffs.append(f"{ruta}: {a!r} != {b!r}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--salida", default=str(BASE / "resultados_reproduccion"))
    args = ap.parse_args()
    config = json.loads((BASE / "config.json").read_text(encoding="utf-8"))
    esperado = json.loads((BASE / "results.json").read_text(encoding="utf-8"))
    print(f"CIRCULA {pipeline.__version__}; el análisis original usó la versión {config.get('circula_version')} "
          f"y la semilla {config['optimization']['seed']}.")
    S = pipeline.Session()
    S.run(config, lambda p, m: print(f"  [{p:4.0%}] {m}", flush=True) if p in (0.02, 0.7, 1.0) else None)
    obtenido = json.loads(json.dumps(S.results()))
    diffs = []
    comparar(obtenido, esperado, "results", diffs)
    salida = Path(args.salida)
    (salida / "figures").mkdir(parents=True, exist_ok=True)
    for nombre, datos in S.figures().items():
        (salida / "figures" / f"{nombre}.png").write_bytes(datos)
    (salida / "borrador_circula.docx").write_bytes(S.report_docx())
    (salida / "results_reproducido.json").write_text(json.dumps(obtenido, ensure_ascii=False, indent=1),
                                                     encoding="utf-8")
    if diffs:
        print(f"LOS RESULTADOS DIFIEREN en {len(diffs)} valores (tolerancia {TOL:g}). Primeros:")
        for d in diffs[:10]:
            print("  -", d)
        return 1
    print(f"OK: los resultados coinciden con results.json (tolerancia {TOL:g}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
'''

LEEME = """# Paquete de reproducibilidad de CIRCULA v{version}

Este paquete contiene lo necesario para reproducir el análisis y revisar sus resultados.

## Contenido

| Elemento | Descripción |
|---|---|
| `figures/` | Figure 1 (frente de Pareto), Figure 2 (puntos críticos por etapa) y Figure 3 (tornado de Spearman) en PNG a 300 y 600 dpi y en SVG |
| `tables/` | Tablas 1-4 del borrador y tablas auxiliares en CSV (frente completo, sensibilidad, costos, parámetros con su estado de verificación) |
| `results.json` | Resultados numéricos del análisis |
| `config.json` | Configuración efectiva (versión de CIRCULA {version}, semilla {seed}) |
| `circula/` | Copia exacta del paquete Python que produjo el análisis |
| `reproduce_analysis.py` | Reejecuta el análisis con `config.json` y comprueba que coincide con `results.json` (tolerancia 1e-9) |
| `borrador_circula.docx` | Borrador del manuscrito (APA 7) |

## Cómo reproducir

```bash
pip install -r requirements.txt
```

```bash
python reproduce_analysis.py
```

El script termina con código 0 si todos los resultados coinciden. Regenera las figuras y el borrador en
`resultados_reproduccion/`.

## Aviso sobre los datos

Los valores marcados `verified = false` en `tables/parameters.csv` y `tables/unverified_items.csv` son indicativos
y deben sustituirse por datos verificados antes de publicar.
"""


def _csv(rows, header):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(header)
    w.writerows(rows)
    return buf.getvalue().encode("utf-8")


def _versions():
    out = []
    try:
        from importlib import metadata
        for pkg in ("numpy", "scipy", "pandas", "matplotlib", "python-docx"):
            try:
                out.append(f"{pkg}=={metadata.version(pkg)}")
            except Exception:  # noqa: BLE001
                out.append(pkg)
    except Exception:  # noqa: BLE001
        out = ["numpy", "scipy", "pandas", "matplotlib", "python-docx"]
    return "\n".join(out) + "\n"


def tables_csv(R):
    """{nombre de archivo: bytes CSV}."""
    out = {}
    for key, t in R["tables"].items():
        out[f"{key}.csv"] = _csv(t["rows"], t["columns"])
    fr = R["front"]
    cols = ["T_htc_C", "t_htc_min", "water_ratio", "heat_recovery", "water_recycle", "LCC", R["obj2"], "closeness",
            "Y_daf", "EY", "ED", "HHV_liq_MJ_kg"]
    rows = []
    for i in range(len(fr["F"])):
        rows.append(list(fr["X"][i]) + [fr["F"][i, 0], fr["F"][i, 1], fr["closeness"][i], fr["out"]["Y_daf"][i],
                                        fr["out"]["EY"][i], fr["out"]["ED"][i], fr["out"]["HHV_liq_MJ_kg"][i]])
    out["pareto_front_full.csv"] = _csv(rows, cols)
    sens = R["sens"]
    out["sensitivity_spearman.csv"] = _csv(
        [[k] + list(sens.loc[k].values) for k in sens.index], ["parameter"] + list(sens.columns))
    st = R["comp"]["stage_FU"]
    out["hotspots_by_stage.csv"] = _csv([[c] + [st[c][s] for s in catalog.STAGES] for c in catalog.CATEGORIES],
                                        ["category"] + [catalog.STAGE_LABELS[s] for s in catalog.STAGES])
    cf = R["comp"]["cost_FU"]
    out["cost_breakdown.csv"] = _csv([[catalog.COST_LABELS[k], v] for k, v in cf.items()],
                                     ["item", f"USD per {plotting.fu_label(R['fu'])}"])
    out["parameters.csv"] = _csv(
        [[k, R["p"][k], pr["unit"], pr["label_en"], pr["source"], pr["verified"], pr["uncertain"],
          R["mc"]["pm"].get(k, "")] for k, pr in catalog.PARAMS.items()],
        ["parameter", "value_used", "unit", "label", "source", "verified", "uncertain", "pm_used"])
    out["unverified_items.csv"] = _csv(R["unverified"], ["kind", "key", "label", "source"])
    return out


def build_zip(R):
    """Bytes del .zip de reproducibilidad a partir del resultado R de `Session.run`."""
    from . import pipeline  # noqa: F401  (comprueba que el paquete es importable)

    S = _SessionView(R)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in plotting.render_all(R["plot"], dpi=300, fmt="png").items():
            z.writestr(f"figures/{name}_300dpi.png", data)
        for name, data in plotting.render_all(R["plot"], dpi=600, fmt="png").items():
            z.writestr(f"figures/{name}_600dpi.png", data)
        for name, data in plotting.render_all(R["plot"], fmt="svg").items():
            z.writestr(f"figures/{name}.svg", data)
        for name, data in tables_csv(R).items():
            z.writestr(f"tables/{name}", data)
        z.writestr("results.json", json.dumps(S.results(), ensure_ascii=False, indent=1))
        z.writestr("config.json", json.dumps(R["cfg"], ensure_ascii=False, indent=2))
        for f in sorted(_PKG_DIR.glob("*.py")):
            z.writestr(f"circula/{f.name}", f.read_text(encoding="utf-8"))
        z.writestr("reproduce_analysis.py", REPRODUCE)
        z.writestr("requirements.txt", _versions())
        z.writestr("LEEME.md", LEEME.format(version=R["version"], seed=R["cfg"]["optimization"]["seed"]))
        z.writestr("borrador_circula.docx", report.build_docx(R))
    return buf.getvalue()


class _SessionView:
    """Adaptador mínimo para reutilizar `Session.results` sin crear otra sesión."""

    def __init__(self, R):
        from .pipeline import Session
        self._s = Session()
        self._s.R = R

    def results(self):
        return self._s.results()

"""Paquete de reproducibilidad (.zip): figuras, tablas, resultados, configuración efectiva y script de reproducción.

Contenido:
  figures/               Figure_1..5 en PNG (300 y 600 dpi) y SVG
  tables/                tablas 1-4 y tablas auxiliares en CSV
  results.json           resultados numéricos (los que verifica reproduce_analysis.py); con caso de validación,
                         incluye case_id, case_modified y la tabla de validación
  config.json            configuración efectiva (con versión de CIRCULA, semilla, case_id y case_modified)
  circula/               copia del paquete que produjo el análisis
  reproduce_analysis.py  script independiente: reejecuta con config.json y compara con results.json (1e-9;
                         --estricto: identidad, 1e-12)
  requirements.txt, LEEME.md, borrador_circula.docx y material_suplementario.docx

El paquete es publicable tal cual: no contiene el registro interno de verificación de fuentes ni las
indicaciones para los autores, que se exportan aparte con `build_internal_registry` (registro_interno.docx).
"""
from __future__ import annotations

import csv
import io
import json
import zipfile
from pathlib import Path

from . import catalog, model, plotting, report

_PKG_DIR = Path(__file__).resolve().parent

REPRODUCE = r'''"""Reproduce el análisis de CIRCULA en tres niveles y lo compara con results.json.

Uso:
    pip install -r requirements.txt
    python reproduce_analysis.py                 # los tres niveles
    python reproduce_analysis.py --estricto      # exige identidad con results.json (diferencia relativa <= 1e-12)
    python reproduce_analysis.py --salida otra   # carpeta de salida (figuras y borrador regenerados)

Niveles:
  1. Reevaluación determinista del modelo en las X guardadas (frente completo, compromiso y caso base):
     objetivos, impactos por etapa y costos; tolerancia relativa 1e-9. Debe coincidir en cualquier plataforma.
  2. Monte Carlo y Spearman en el compromiso guardado, con la misma semilla; tolerancia relativa 1e-6.
  3. Reejecución completa de NSGA-II: se informa si el frente es idéntico (misma plataforma); si no, se compara
     el hipervolumen relativo y la distancia del nuevo compromiso al frente original, normalizada por el rango de cada objetivo (tolerancia 2 %) y se declara «equivalente dentro de
     la tolerancia del algoritmo estocástico» (las diferencias de último bit en exp/log entre plataformas pueden
     desviar la trayectoria del algoritmo genético).

Código de salida: 0 si los niveles 1 y 2 coinciden y el nivel 3 no supera su tolerancia; 1 en otro caso.

Modo --estricto: sustituye el nivel 3 por una exigencia de identidad. NSGA-II cuantiza las variables de decisión
(rejilla diádica de 2^30 divisiones del rango) y los objetivos (mantisa de 40 bits) tras cada operador, de modo que
las diferencias de último bit de pow/exp/log entre la libm de WebAssembly (navegador) y la de glibc (CPython) no
alteran la trayectoria. Con la misma semilla, el frente de Pareto (X y F), el compromiso y los intervalos de
Monte Carlo deben coincidir con results.json con diferencia relativa máxima <= 1e-12; se imprime la diferencia
máxima en %. Código de salida: 0 solo si esto se cumple (y los niveles 1 y 2 coinciden).
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))          # usa la copia de circula/ incluida en este paquete

from circula import model, optimizer, pipeline  # noqa: E402

TOL1, TOL2, TOL3 = 1e-9, 1e-6, 0.02
TOL_ESTRICTO = 1e-12


def comparar(a, b, ruta, diffs, tol):
    """Compara recursivamente dos estructuras JSON; los números con tolerancia relativa y absoluta."""
    if isinstance(b, dict):
        if not isinstance(a, dict) or set(a) != set(b):
            diffs.append(f"{ruta}: claves distintas")
            return
        for k in b:
            comparar(a[k], b[k], f"{ruta}.{k}", diffs, tol)
    elif isinstance(b, list):
        if not isinstance(a, list) or len(a) != len(b):
            diffs.append(f"{ruta}: longitud distinta")
            return
        for i, (x, y) in enumerate(zip(a, b)):
            comparar(x, y, f"{ruta}[{i}]", diffs, tol)
    elif isinstance(b, (bool, str)) or b is None:
        if a != b:
            diffs.append(f"{ruta}: {a!r} != {b!r}")
    elif a is None or not math.isclose(a, b, rel_tol=tol, abs_tol=tol):
        diffs.append(f"{ruta}: {a!r} != {b!r}")


# Residuos de los balances (mass_err_pct, energy_err_pct): su valor exacto es 0 y lo que queda es ruido de redondeo de
# la plataforma (p. ej. -1.6e-14 en un navegador y 0.0 en CPython), así que se comparan con tolerancia ABSOLUTA.
RUIDO_ABS = ("mass_err_pct", "energy_err_pct")
TOL_RUIDO = 1e-9


def difmax(a, b, clave=None):
    """Diferencia relativa máxima |a-b| / max(|a|, |b|) entre dos estructuras numéricas (listas/dicts anidados).
    Forma o claves distintas, o None frente a número, cuentan como 1 (100 %); 0/0 cuenta como 0. Los residuos de balance
    (``RUIDO_ABS``) se comparan con tolerancia absoluta de 1e-9 (ruido de redondeo, valor exacto 0)."""
    if isinstance(b, dict):
        if not isinstance(a, dict) or set(a) != set(b):
            return 1.0
        return max([difmax(a[k], b[k], k) for k in b] + [0.0])
    if isinstance(b, list):
        if not isinstance(a, list) or len(a) != len(b):
            return 1.0
        return max([difmax(x, y, clave) for x, y in zip(a, b)] + [0.0])
    if isinstance(b, (bool, str)) or b is None or a is None or isinstance(a, (bool, str)):
        return 0.0 if a == b else 1.0
    if clave in RUIDO_ABS and abs(a - b) <= TOL_RUIDO:
        return 0.0
    esc = max(abs(a), abs(b))
    return 0.0 if esc == 0 else abs(a - b) / esc


def nivel(nombre, diffs, extra=""):
    if diffs:
        print(f"  {nombre}: FALLA ({len(diffs)} diferencias){extra}")
        for d in diffs[:8]:
            print("     -", d)
    else:
        print(f"  {nombre}: OK{extra}")
    return not diffs


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--salida", default=str(BASE / "resultados_reproduccion"))
    ap.add_argument("--estricto", action="store_true",
                    help="exige identidad con results.json (frente, compromiso y Monte Carlo; dif. relativa <= 1e-12)")
    args = ap.parse_args()
    config = json.loads((BASE / "config.json").read_text(encoding="utf-8"))
    esp = json.loads((BASE / "results.json").read_text(encoding="utf-8"))
    print(f"CIRCULA {pipeline.__version__}; el análisis original usó la versión {config.get('circula_version')} "
          f"y la semilla {config['optimization']['seed']}.")
    cfg = pipeline.merge_config(config)
    p = model.build_params(cfg)
    obj2 = esp["objective2"]
    print("Resumen de la reproducción:")

    # ---- nivel 1: reevaluación determinista en las X guardadas
    X = np.array(esp["pareto"]["X"], float)
    Rf = model.evaluate(X, p)
    xc = np.array(esp["compromise"]["x"], float)
    Rc = model.evaluate(xc[None, :], p)
    xb = np.array(esp["base_case"]["x"], float)
    Rb = model.evaluate(xb[None, :], p)
    d1 = []
    comparar(np.column_stack([Rf["LCC"], Rf[obj2]]).tolist(), esp["pareto"]["F"], "pareto.F", d1, TOL1)
    comparar(json.loads(json.dumps(pipeline._pt(Rc, 0))), esp["compromise"]["out"], "compromise.out", d1, TOL1)
    comparar(pipeline._stage(Rc, 0), esp["compromise"]["stage_FU"], "compromise.stage_FU", d1, TOL1)
    comparar(pipeline._cost(Rc, 0), esp["compromise"]["cost_FU"], "compromise.cost_FU", d1, TOL1)
    comparar(json.loads(json.dumps(pipeline._pt(Rb, 0))), esp["base_case"]["out"], "base_case.out", d1, TOL1)
    ok1 = nivel("Nivel 1 (reevaluación determinista de las X guardadas, tol. 1e-9)", d1,
                f"; {len(X)} soluciones del frente, compromiso y caso base")

    # ---- nivel 2: Monte Carlo y Spearman en el compromiso guardado
    mc = pipeline.monte_carlo_at(cfg, p, xc, obj2)
    d2 = []
    comparar(json.loads(json.dumps(mc["stats"])), esp["monte_carlo"]["stats"], "monte_carlo.stats", d2, TOL2)
    comparar(mc["sens"].values.tolist(), esp["spearman"]["rho"], "spearman.rho", d2, TOL2)
    if list(mc["sens"].index) != esp["spearman"]["parameters"]:
        d2.append("spearman.parameters: orden distinto")
    ok2 = nivel(f"Nivel 2 (Monte Carlo n = {cfg['uncertainty']['n_mc']} y Spearman, tol. 1e-6)", d2)

    # ---- nivel 3: reejecución de NSGA-II
    S = pipeline.Session()
    S.run(config, lambda q, m: None)
    new = json.loads(json.dumps(S.results()))
    ok3 = True
    if args.estricto:
        # identidad: misma semilla -> mismo frente, compromiso e intervalos de Monte Carlo en cualquier plataforma
        d_frente = max(difmax(new["pareto"]["X"], esp["pareto"]["X"]), difmax(new["pareto"]["F"], esp["pareto"]["F"]))
        d_comp = max(difmax(new["compromise"]["x"], esp["compromise"]["x"]),
                     difmax(new["compromise"]["out"], esp["compromise"]["out"]),
                     difmax(new["pareto"]["idx_compromise"], esp["pareto"]["idx_compromise"]))
        d_mc = difmax(new["monte_carlo"]["stats"], esp["monte_carlo"]["stats"])
        d_sp = difmax(new["spearman"]["rho"], esp["spearman"]["rho"])
        print(f"  Modo estricto (identidad, diferencia relativa máxima admitida {TOL_ESTRICTO:.0e}):")
        for nombre_, d_ in (("Frente de Pareto", d_frente), ("Compromiso TOPSIS", d_comp),
                            ("Intervalos de Monte Carlo", d_mc), ("Sensibilidad de Spearman", d_sp)):
            ok_ = d_ <= TOL_ESTRICTO
            ok3 = ok3 and ok_
            print(f"    {nombre_}: diferencia máxima {100 * d_:.2f} % ({d_:.1e} relativa) {'OK' if ok_ else 'FALLA'}")
        print(f"  Nivel 3 estricto (reejecución idéntica de NSGA-II): {'OK' if ok3 else 'FALLA'}; "
              f"{len(esp['pareto']['F'])} soluciones guardadas, {len(new['pareto']['F'])} reproducidas.")
    F0, F1 = np.array(esp["pareto"]["F"], float), np.array(new["pareto"]["F"], float)
    identico = F0.shape == F1.shape and np.allclose(np.array(esp["pareto"]["X"]), np.array(new["pareto"]["X"]),
                                                    rtol=1e-12, atol=1e-12)
    if args.estricto:
        pass
    elif identico:
        print("  Nivel 3 (reejecución de NSGA-II): OK, frente idéntico (misma plataforma y versiones)")
    else:
        allF = np.vstack([F0, F1])
        ref = allF.max(axis=0) + 0.1 * (allF.max(axis=0) - allF.min(axis=0)) + 1e-12
        h0, h1 = optimizer.hypervolume_2d(F0, ref), optimizer.hypervolume_2d(F1, ref)
        dhv = abs(h1 - h0) / max(abs(h0), 1e-300)
        # El compromiso TOPSIS puede desplazarse a lo largo de un frente plano aunque el frente sea el mismo; por
        # eso se exige que el nuevo compromiso esté SOBRE el frente original: distancia mínima normalizada por el
        # rango de cada objetivo (y, como información, se indica cuánto se desplazó).
        span = np.maximum(allF.max(axis=0) - allF.min(axis=0), 1e-300)
        c0, c1 = esp["compromise"]["out"], new["compromise"]["out"]
        p1 = np.array([c1["LCC"], c1[obj2]], float)
        dist = float(np.min(np.linalg.norm((F0 - p1) / span, axis=1)))
        dobj = {k: abs(c1[k] - c0[k]) / max(abs(c0[k]), 1e-300) for k in ("LCC", obj2)}
        ok3 = dhv <= TOL3 and dist <= TOL3
        estado = ("equivalente dentro de la tolerancia del algoritmo estocástico" if ok3
                  else "SUPERA la tolerancia del algoritmo estocástico")
        print(f"  Nivel 3 (reejecución de NSGA-II): {'OK' if ok3 else 'FALLA'}, frente distinto; {estado}: "
              f"HV relativo {dhv:.2e}; distancia del nuevo compromiso al frente original {dist:.2e} "
              f"(fracción del rango; tol. {TOL3:.0%} en ambos). El compromiso se desplazó a lo largo del frente "
              f"{dobj['LCC']:.1%} en LCC y {dobj[obj2]:.1%} en {obj2}.")
    salida = Path(args.salida)
    (salida / "figures").mkdir(parents=True, exist_ok=True)
    for nombre, datos in S.figures().items():
        (salida / "figures" / f"{nombre}.png").write_bytes(datos)
    (salida / "borrador_circula.docx").write_bytes(S.report_docx())
    (salida / "material_suplementario.docx").write_bytes(S.supplementary_docx())
    (salida / "results_reproducido.json").write_text(json.dumps(new, ensure_ascii=False, indent=1), encoding="utf-8")
    if ok1 and ok2 and ok3:
        print("RESULTADO: reproducción correcta.")
        return 0
    print("RESULTADO: la reproducción NO coincide (ver los niveles que fallan).")
    return 1


if __name__ == "__main__":
    sys.exit(main())
'''

LEEME = """# Paquete de reproducibilidad de CIRCULA v{version}

Este paquete contiene lo necesario para reproducir el análisis y revisar sus resultados.

## Contenido

| Elemento | Descripción |
|---|---|
| `figures/` | Figure 1 (puntos críticos por etapa), Figure 2 (frente de Pareto), Figure 3 (flujos de energía y carbono), Figure 4 (Monte Carlo pareado frente al diseño de referencia) y Figure 5 (tornado de Spearman) en PNG a 300 y 600 dpi y en SVG |
| `tables/` | Tablas 1-4 del borrador (y la 5, si se usó un caso de validación) y tablas auxiliares en CSV (frente completo, sensibilidad, costos, parámetros con su estado de verificación; `validation_vs_published.csv` con la comparación frente al estudio publicado) |
| `results.json` | Resultados numéricos del análisis |
| `config.json` | Configuración efectiva (versión de CIRCULA {version}, semilla {seed}) |
| `circula/` | Copia exacta del paquete Python que produjo el análisis |
| `reproduce_analysis.py` | Reproduce el análisis en tres niveles (ver abajo) y lo compara con `results.json`; con `--estricto`, exige identidad |
| `borrador_circula.docx` | Borrador del manuscrito (APA 7) |
| `material_suplementario.docx` | Tabla S1 (parámetros con fuentes detalladas), Tabla S2 (ecuaciones y su origen) y, con caso, Tabla S3 (validación) |

## Cómo reproducir

```bash
pip install -r requirements.txt
```

```bash
python reproduce_analysis.py
```

El script comprueba tres niveles y escribe un resumen en español:

1. **Reevaluación determinista** del modelo en las X guardadas (frente, compromiso y caso base): objetivos,
   impactos por etapa y costos con tolerancia relativa 1e-9. Debe coincidir en cualquier plataforma.
2. **Monte Carlo y Spearman** en el compromiso guardado con la misma semilla (tolerancia relativa 1e-6).
3. **Reejecución de NSGA-II**: informa si el frente es idéntico (misma plataforma). Si no lo es, compara el
   hipervolumen relativo y la distancia del nuevo compromiso al frente original (normalizada por el rango de cada
   objetivo), con tolerancia de 2 % y lo declara «equivalente dentro de la tolerancia del algoritmo estocástico».

El código de salida es 0 si los niveles 1 y 2 coinciden y el nivel 3 no supera su tolerancia. Regenera las figuras y
el borrador en `resultados_reproduccion/`.

### Modo estricto (identidad entre plataformas)

```bash
python reproduce_analysis.py --estricto
```

Con la misma semilla ({seed}), el análisis del navegador (WebAssembly/Pyodide) y el de CPython nativo deben dar el
mismo resultado. Las diferencias de último bit en `pow`/`exp`/`log` entre la libm de WebAssembly y la de glibc
alterarían la trayectoria de NSGA-II; por eso el algoritmo cuantiza las variables de decisión a una rejilla diádica
del rango (2^30 divisiones) y los objetivos y la violación de restricciones a una mantisa de 40 bits tras cada
operador (cruce, mutación, recorte y pulido), usando solo operaciones IEEE exactas (suma, resta, producto, cociente,
redondeo, `frexp`/`ldexp`). Los ordenamientos son estables con desempate por índice y las sumas del Monte Carlo y de
Spearman son exactas (`math.fsum`). Los valores de `results.json` son los cuantizados.

El modo estricto sustituye el nivel 3 por una exigencia de identidad: la diferencia relativa máxima entre la
reejecución y `results.json` debe ser ≤ 1e-12 en el frente de Pareto completo (X y F), en el compromiso TOPSIS y en
los intervalos de Monte Carlo (y en Spearman). Imprime la diferencia máxima en % (por ejemplo,
«Frente de Pareto: diferencia máxima 0.00 %») y devuelve código de salida 0 solo si se cumple. Limitación: una
variable o un objetivo situado justo en el borde de una celda de la rejilla puede redondearse de forma distinta en otra
plataforma; es improbable, y el modo estricto lo detecta.
"""


def changes_md(R):
    """Versión y cambios de la configuración (markdown) para el registro interno: versión del modelo y valores de la configuración distintos de los del catálogo."""
    from . import pipeline
    L = [f"# Versión y cambios de la configuración (CIRCULA v{R['version']})", "",
         f"- Semilla de NSGA-II: {R['cfg']['optimization']['seed']}; Monte Carlo: {R['mc']['seed']}.",
         f"- Caso de validación: {R['cfg'].get('case_id') or 'ninguno'}.", "",
         "## Valores de esta configuración distintos del catálogo", ""]
    diff = []
    for k, pr in catalog.PARAMS.items():
        try:
            v = pipeline.effective_value(R["cfg"], k)
        except Exception:  # noqa: BLE001
            v = R["p"].get(k)
        d = pr["value"]
        if isinstance(v, (int, float)) and isinstance(d, (int, float)) and not isinstance(v, bool):
            if abs(float(v) - float(d)) > 1e-9 * max(1.0, abs(float(d))):
                diff.append(f"- {k}: {v} (catálogo: {d})")
        elif v != d and v is not None:
            diff.append(f"- {k}: {v} (catálogo: {d})")
    return "\n".join(L + (diff or ["- Ninguno."])) + "\n"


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


def _parameter_rows(R):
    """Filas de tables/parameters.csv: fuente corta y base de los datos, como en la Tabla S1 (sin estado de
    verificación, que es del registro interno)."""
    rows = []
    for k, pr in catalog.PARAMS.items():
        v = R["p"][k]
        src, st = catalog.param_origin(k, v if not isinstance(v, bool) else None, R["cfg"].get("location"),
                                       R["cfg"]["feedstock"]["id"])
        rows.append([k, v, pr["unit"], pr["label_en"], report._source_cell(catalog.source_en(src)), report._smark(st),
                     pr["uncertain"], R["mc"]["pm"].get(k, "")])
    return rows


def tables_csv(R):
    """{nombre de archivo: bytes CSV}."""
    out = {}
    for key, t in R["tables"].items():
        out[f"{key}.csv"] = _csv(t["rows"], t["columns"])
    fr = R["front"]
    cols = list(model.DECISION_NAMES) + ["LCC", R["obj2"], "closeness",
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
    out["parameters.csv"] = _csv(_parameter_rows(R),
                                 ["parameter", "value_used", "unit", "label", "source", "data_basis", "uncertain",
                                  "pm_used"])
    val = R.get("validation")
    if val:      # comparación con el estudio publicado del caso de validación (cifras completas, sin redondeo)
        out["validation_vs_published.csv"] = _csv(
            [[val["case_id"], val["modified"], r["key"], r["label"], r["circula"], r["published"], r["unit"],
              r["basis"], r["ratio"], "" if r["within"] is None else r["within"], r["like_for_like"], r["point"],
              r["output"], r["page"], r["equivalence"]] for r in val["rows"]],
            ["case_id", "case_modified", "key", "label", "circula", "published", "unit", "basis",
             "ratio_circula_published", f"within_factor_{val['tolerance']:g}", "like_for_like", "point",
             "circula_output", "page", "equivalence"])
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
        z.writestr("material_suplementario.docx", report.build_supplementary_docx(R))
    return buf.getvalue()


def _md_to_docx(doc, md, level0=1):
    """Escribe en el documento un markdown simple (#, ##, ###, viñetas «- » y párrafos)."""
    from . import report as _r
    for line in md.splitlines():
        t = line.rstrip()
        if not t.strip():
            continue
        h = len(t) - len(t.lstrip("#"))
        if h and t[h:h + 1] == " ":
            doc.add_heading(t[h + 1:], level=min(level0 + h - 1, 4))
        elif t.startswith("- "):
            _r._runs(doc.add_paragraph(style="List Bullet"), t[2:], markup=False)
        else:
            _r._runs(doc.add_paragraph(), t, markup=False)


def build_internal_registry(R):
    """registro_interno.docx: documento de trabajo de los autores, aparte del paquete publicable.

    Reúne las indicaciones de redacción y los datos por completar (pendientes de los autores), la versión y los cambios de la
    configuración, los valores que el análisis usa sin verificar y la verificación de fuentes de cada parámetro (fuente
    corta de las tablas, base de los datos y fuente completa del catálogo)."""
    from docx.enum.section import WD_ORIENT
    from docx.shared import Cm
    doc = report._new_document()
    sec = doc.sections[0]
    sec.orientation, sec.page_width, sec.page_height = WD_ORIENT.LANDSCAPE, Cm(29.7), Cm(21.0)
    doc.add_heading(f"Registro interno (CIRCULA v{R['version']})", level=0)
    report._runs(doc.add_paragraph(), "Documento de trabajo de los autores: no forma parte del manuscrito, del "
                 "material suplementario ni del paquete de reproducibilidad, y no se publica.", italic=True,
                 markup=False)
    pend = report.author_pending(R).split("\n", 1)[1]
    doc.add_heading("Pendientes de los autores", level=1)
    _md_to_docx(doc, pend, level0=2)
    doc.add_heading("Versión y cambios de la configuración", level=1)
    _md_to_docx(doc, changes_md(R).split("\n", 1)[1], level0=2)
    doc.add_heading("Valores sin verificar que usa el análisis", level=1)
    if R.get("unverified"):
        report._add_table(doc, f"Tabla R1. Valores sin verificar ({len(R['unverified'])})",
                          ["Tipo", "Clave", "Etiqueta", "Fuente y estado"], [list(r) for r in R["unverified"]],
                          widths_cm=[2.2, 3.4, 6.0, 13.1], font_pt=7.5)
    else:
        doc.add_paragraph("Ninguno.")
    doc.add_heading("Verificación de fuentes", level=1)
    report._add_table(doc, "Tabla R2. Fuente corta de cada fila de las tablas, base de los datos y fuente completa del "
                           "catálogo, para verificarla con el documento primario",
                      ["Tabla", "Parámetro", "Valor", "Unidad", "Fuente corta", "Base o estado", "Fuente completa"],
                      report.source_registry_rows(R), widths_cm=[2.6, 3.6, 1.6, 1.6, 3.6, 2.6, 9.1], font_pt=7)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


class _SessionView:
    """Adaptador mínimo para reutilizar `Session.results` sin crear otra sesión."""

    def __init__(self, R):
        from .pipeline import Session
        self._s = Session()
        self._s.R = R

    def results(self):
        return self._s.results()

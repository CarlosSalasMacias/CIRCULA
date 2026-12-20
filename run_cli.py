"""Ejecución local de CIRCULA: python run_cli.py config_ejemplo.json [--salida resultados]

Caso de validación publicado:  python run_cli.py --caso leiva2025   (ids en circula/cases.py)
Verificaciones del entrenamiento: python run_cli.py --verificar   (escribe docs/VALIDACION.md)

Guarda en la carpeta de salida: resumen.json, figuras PNG, borrador y material suplementario (.docx), el paquete .zip
de reproducibilidad (publicable) y, aparte, registro_interno.docx (documento de trabajo de los autores, no publicable).
"""
import argparse
import json
import sys
from pathlib import Path

from circula import cases, pipeline


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config", nargs="?", default=None, help="archivo config.json (por defecto, valores por defecto)")
    ap.add_argument("--salida", default="resultados", help="carpeta de salida (por defecto: resultados)")
    ap.add_argument("--caso", default=None, choices=list(cases.CASES),
                    help="caso de validación (estudio publicado): carga todos sus parámetros y compara los resultados")
    ap.add_argument("--verificar", action="store_true",
                    help="ejecuta las verificaciones del entrenamiento y escribe docs/VALIDACION.md (circula/verificacion.py)")
    args = ap.parse_args()
    if args.verificar:
        from circula import verificacion
        return verificacion.main()
    cfg = json.loads(Path(args.config).read_text(encoding="utf-8")) if args.config else {}
    if args.caso:
        cfg = {**cases.config_for(args.caso), **{k: v for k, v in cfg.items() if k in ("case_modified",)}}
    S = pipeline.Session()
    v = S.validate(cfg)
    for w in v["warnings"]:
        print("AVISO:", w)
    if not v["ok"]:
        print("ERRORES:\n  - " + "\n  - ".join(v["errors"]))
        return 1
    resumen = S.run(cfg, lambda p, m: print(f"[{p:4.0%}] {m}", flush=True))
    out = Path(args.salida)
    (out / "figures").mkdir(parents=True, exist_ok=True)
    (out / "resumen.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=1), encoding="utf-8")
    for name, data in S.figures().items():
        (out / "figures" / f"{name}.png").write_bytes(data)
    (out / "borrador_circula.docx").write_bytes(S.report_docx())
    (out / "material_suplementario.docx").write_bytes(S.supplementary_docx())
    (out / "circula_paquete.zip").write_bytes(S.zip_package())
    (out / "registro_interno.docx").write_bytes(S.internal_registry_docx())
    print("\nResultados principales:")
    for k in resumen["kpis"]:
        ci = f"  (IC 95 %: {k['ci95'][0]:.4g} a {k['ci95'][1]:.4g})" if k.get("ci95") else ""
        print(f"  {k['label']}: {k['value']:.4g} {k['unit']}{ci}")
    v = resumen.get("validation")
    if v:
        print(f"\nCIRCULA frente a {v['short']}: {v['message']}")
        for r in v["rows"]:
            ver = "n/a" if r["within"] is None else ("dentro" if r["within"] else "FUERA")
            print(f"  {r['label']}: CIRCULA {r['circula']:.4g} frente a {r['published']:.4g} {r['unit']} "
                  f"(razón {r['ratio']:.3g}, {ver})")
    b = resumen["balance"]
    print(f"Balances {'cerrados' if b['closed'] else 'NO cerrados'} (masa {b['mass_error_pct']:.2g} %, "
          f"energía {b['energy_error_pct']:.2g} %)")
    print(f"Archivos en {out.resolve()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

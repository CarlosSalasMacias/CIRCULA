# Arquitectura de CIRCULA (contrato interno)

CIRCULA sigue el mismo patrón que BiblioTopic: **sitio estático en GitHub Pages** (HTML + JS) que ejecuta el
paquete Python `circula/` dentro del navegador con **Pyodide** en un *Web Worker*. El mismo paquete se usa sin
cambios desde la línea de comandos (`run_cli.py`) y desde el script de reproducibilidad del `.zip`.

```
CIRCULA/
├── index.html              interfaz en español (5 pasos)
├── css/style.css
├── js/app.js               interfaz: formulario, mensajes con el worker, descargas
├── js/worker.js            Pyodide v0.27.7 + paquete circula/
├── circula/                núcleo científico (Python puro + numpy/scipy/pandas/matplotlib/python-docx)
│   ├── __init__.py         __version__
│   ├── catalog.py          residuos precargados, matrices eléctricas, factores TRACI 2.1, valores por defecto
│   ├── model.py            caracterización (Channiwala & Parikh), validador físico, balances HTC + gasificación
│   ├── lca.py              inventario y caracterización TRACI 2.1 (7 categorías) por etapa
│   ├── lcca.py             CAPEX paramétrico anualizado (CRF), OPEX, mantenimiento, créditos
│   ├── optimizer.py        NSGA-II (Deb et al., 2002) vectorizado y TOPSIS
│   ├── uncertainty.py      Monte Carlo (triangulares) y correlación de rangos de Spearman
│   ├── plotting.py         Figuras 1–3 (inglés, viridis, 85/175 mm, PNG + SVG)
│   ├── report.py           borrador .docx (APA 7)
│   ├── export.py           paquete .zip (figuras, tablas CSV, results.json, config.json, reproduce_analysis.py)
│   └── pipeline.py         Session: API única para el worker, la CLI y el script de reproducción
├── run_cli.py              ejecución local: python run_cli.py config_ejemplo.json
├── config_ejemplo.json
├── tests/                  pytest (CI) + pruebas de humo del worker
└── .github/workflows/      tests en cada push; despliegue a Pages solo si los tests pasan
```

## Reglas comunes

- Python ≥ 3.10, sin dependencias compiladas fuera de las que trae Pyodide (numpy, scipy, pandas, matplotlib,
  lxml) + `python-docx` (micropip). Nada de red desde Python.
- Determinismo: toda aleatoriedad usa `numpy.random.default_rng(seed)`; la misma configuración produce los mismos
  números dentro de la tolerancia numérica (las diferencias de último bit en exp/log entre WebAssembly y CPython
  nativo pueden desviar la trayectoria de NSGA-II); la reproducción navegador→local se comprueba en CI.
  `reproduce_analysis.py` verifica tres niveles: (1) reevaluación determinista de las X guardadas (1e-9),
  (2) Monte Carlo y Spearman con la misma semilla (1e-6), (3) reejecución de NSGA-II (idéntica en la misma
  plataforma; si no, equivalente con tolerancia 2 % en hipervolumen y en la distancia del nuevo compromiso al frente original, normalizada por el rango de cada objetivo).
- Vectorización: `model.evaluate` recibe una matriz `X (n, d)` y devuelve arrays de longitud `n`; NSGA-II y
  Monte Carlo evalúan poblaciones completas en una sola llamada.
- Unidades en el nombre de la clave (`_kg`, `_kWh`, `_USD`, `_C`, `_min`, `_MJ`); divisa ISO 4217 `USD`.
- Interfaz y mensajes en español; figuras, tablas y nombres de columnas exportadas en inglés.

## Configuración (`config.json`)

```json
{
  "config_version": 1,
  "feedstock": {"id": "benchmark_mix", "overrides": {}},
  "process":   {"functional_unit": "1 t dry", "feed_kg_h": 1000, "operating_h_y": 7920,
                "bounds": {"T_htc_C": [180, 250], "t_htc_min": [30, 60], "water_ratio": [...],
                           "heat_recovery": [...], "water_recycle": [...]},
                "fixed": {...}},
  "lca":       {"grid": "EC", "grid_overrides": {}, "transport_km": 30},
  "lcca":      {"...": "..."},
  "optimization": {"objective2": "GWP", "pop": 80, "gens": 120, "seed": 42, "topsis_weights": [0.5, 0.5]},
  "uncertainty":  {"n_mc": 2000, "default_pm": 0.15, "pm": {}},
  "meta": {"title": "", "authors": "", "affiliation": "", "location": "", "dpi": 300}
}
```

`catalog.DEFAULTS` contiene la configuración por defecto completa; `pipeline.merge_config(user_cfg)` la completa.

## API de `pipeline.Session`

| Método | Devuelve | Uso |
|---|---|---|
| `catalog()` | dict JSON: residuos, matrices eléctricas, valores por defecto, descripción de cada campo (etiqueta en español, unidad, rango, fuente) | llenar el formulario |
| `validate(cfg)` | `{"ok": bool, "errors": [str], "warnings": [str]}` | validador físico antes de correr |
| `run(cfg, progress)` | resumen JSON (caso base, Pareto, TOPSIS, Monte Carlo, Spearman, cierre de balances) | análisis completo |
| `figures(dpi)` | `{nombre: bytes PNG}` | vista previa en la página |
| `report_docx()` | bytes `.docx` | borrador APA 7 |
| `zip_package()` | bytes `.zip` | paquete de publicación |

`progress(p: float, msg: str)` es un callable; en el worker se conecta a `postMessage`.

## Protocolo worker ↔ app

| `cmd` (app → worker) | respuesta (`type`) |
|---|---|
| `init` | `progress`…, `ready {catalog, version}` |
| `validate {cfg}` | `validated {result}` |
| `run {cfg}` | `progress`…, `results {summary, figures: {name: Uint8Array PNG}}` |
| `docx` | `file {name, data, mime}` |
| `zip` | `file {name, data, mime}` |
| cualquier error | `error {msg, trace}` |

## Esquemas que la interfaz consume (para que `js/app.js` no dependa de la física del módulo)

`catalog()`:

```json
{
  "version": "0.1.0",
  "feedstocks": {"banana_rachis": {"name": "Raquis de banano", "name_en": "Banana rachis",
                 "props": {"moisture_pct": 0, "VM_pct": 0, "FC_pct": 0, "ash_pct": 0,
                           "C_pct": 0, "H_pct": 0, "O_pct": 0, "N_pct": 0, "S_pct": 0,
                           "HHV_MJ_kg": null, "bulk_density_kg_m3": 0}, "source": "Phyllis2 #..."}},
  "grids": {"EC": {"name": "Ecuador", "props": {"GWP_kgCO2eq_kWh": 0}, "source": "..."}},
  "groups": [{"key": "process", "label": "Parámetros de proceso"}, "..."],
  "fields": [{"key": "process.bounds.T_htc_C", "group": "process", "label": "Temperatura HTC",
              "unit": "°C", "type": "range|number|select|bool|text", "default": [180, 250],
              "min": 150, "max": 270, "step": 1, "options": null, "help": "...", "source": "..."}],
  "defaults": {"...config completa...": null}
}
```

`key` usa puntos para indicar la ruta dentro de la configuración. `type: "range"` es un par `[mín, máx]`
(límites de una variable de decisión). Los campos del residuo (`feedstock.overrides.*`) se rellenan con
`feedstocks[id].props` al elegir el residuo y quedan editables.

Resumen devuelto por `run()`:

```json
{
  "kpis": [{"label": "LCC compromiso (TOPSIS)", "value": 0, "unit": "USD/t", "ci95": [0, 0]}],
  "balance": {"closed": true, "mass_error_pct": 0, "energy_error_pct": 0, "messages": []},
  "tables": {"table3_pareto": {"title": "Table 3. ...", "columns": ["..."], "rows": [["..."]]}},
  "text": {"methods": "...", "results": "..."},
  "warnings": ["..."]
}
```

La interfaz pinta `kpis` como tarjetas, `tables` como tablas HTML y las figuras como imágenes, sin conocer su
contenido.

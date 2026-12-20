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
│   ├── cases.py            casos de validación (SOLO DATOS): cita, config, procedencia, resultados publicados
│   ├── verificacion.py     verificaciones del entrenamiento (CLI: run_cli.py --verificar; escribe docs/VALIDACION.md)
│   ├── catalog.py          residuos precargados, matrices eléctricas, factores TRACI 2.1, valores por defecto
│   ├── model.py            caracterización (Channiwala & Parikh), validador físico, balances HTC + gasificación
│   ├── lca.py              inventario y caracterización TRACI 2.1 (7 categorías) por etapa
│   ├── lcca.py             CAPEX paramétrico anualizado (CRF), OPEX, mantenimiento, créditos
│   ├── optimizer.py        NSGA-II (Deb et al., 2002) vectorizado y TOPSIS
│   ├── uncertainty.py      Monte Carlo (triangulares) y correlación de rangos de Spearman
│   ├── plotting.py         Figuras 1–5 (inglés, viridis, 85/175 mm, PNG + SVG)
│   ├── diagnostics.py      diagnósticos del compromiso (umbral térmico, régimen del Monte Carlo, probabilidades
│   │                       por humedad con Clopper-Pearson, factor de equilibrio del segundo plano, límites activos)
│   ├── report.py           borrador .docx y material suplementario (APA 7; tablas, figuras y notas numeradas por
│   │                       orden de primera cita con marcas ⟦T:·⟧, ⟦F:·⟧, ⟦S:·⟧, ⟦N:·⟧)
│   ├── export.py           paquete .zip publicable (figuras, tablas CSV, results.json, config.json,
│   │                       reproduce_analysis.py) y, aparte, registro_interno.docx (pendientes de los autores,
│   │                       verificación de fuentes, cambios; no publicable)
│   └── pipeline.py         Session: API única para el worker, la CLI y el script de reproducción
├── run_cli.py              ejecución local: python run_cli.py config_ejemplo.json | --caso leiva2025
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
  "config_version": 2,             // 1: el caudal era siempre tal como se recibe (se migra a feed_basis "wet")
  "case_id": "leiva2025",          // opcional: caso de validación (circula/cases.py)
  "case_modified": false,          // true si el usuario cambió algo después de cargar el caso
  "feedstock": {"id": "cocoa_pod_husk", "overrides": {}},
  "process":   {"functional_unit": "1 t dry", "feed_kg_h": 1000, "feed_basis": "dry",   // "dry" | "wet"
                "operating_h_y": 7920,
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
| `catalog()` | dict JSON: residuos, matrices eléctricas, valores por defecto, descripción de cada campo (etiqueta en español, unidad, rango, fuente) `cases` (casos de validación completos, con el valor efectivo de cada parámetro de `provenance` y su `param_status` si es calibrado o de literatura), `status_labels` y `backed_params` (parámetros calibrados o de literatura, para la interfaz) | llenar el formulario y el selector de casos |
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
  "grid_verified_props": {"EC": ["GWP_kgCO2eq_kWh"]},
  "grid_calculated_props": {"EC": ["AP_kgSO2eq_kWh", "EP_kgNeq_kWh", "SMOG_kgO3eq_kWh", "PM_kgPM25eq_kWh"]},
  "locations": {"EC": {"name": "Ecuador continental", "country": "Ecuador", "grid": "EC",
                       "prices": {"electricity_USD_kWh": {"value": 0, "source": "...", "verified": true}}}},
  "verification_only": {"feedstock.id": ["benchmark_mix", "..."], "location": ["ES", "EU", "SA"],
                        "lca.grid": ["ES", "EU", "SA", "benchmark"]},
  "verification_group_label": "Casos de verificación (estudios publicados)",
  "groups": [{"key": "process", "label": "Parámetros de proceso"}, "..."],
  "fields": [{"key": "process.bounds.T_htc_C", "group": "process", "label": "Temperatura HTC",
              "unit": "°C", "type": "range|number|select|bool|text", "default": [180, 250],
              "min": 150, "max": 270, "step": 1, "options": null, "help": "...", "source": "...",
              "kind": "feedstock|local|project|model", "param": "nombre en PARAMS (solo si lo es)"}],
  "defaults": {"...config completa...": null}
}
```

`key` usa puntos para indicar la ruta dentro de la configuración. `type: "range"` es un par `[mín, máx]`
(límites de una variable de decisión). Los campos del residuo (`feedstock.overrides.*`) se rellenan con
`feedstocks[id].props` al elegir el residuo y quedan editables.

`location` (país o región de la planta) es una clave de primer nivel de la configuración. Al elegirla, la interfaz
pone la red de `locations[id].grid` y los precios de `locations[id].prices`; `pipeline.merge_config` hace lo mismo
con los que la configuración no fija, de modo que un `config.json` sin precios da el mismo resultado en el navegador
y en la línea de comandos. `catalog.param_origin` devuelve la fuente y el estado del precio local cuando el valor
coincide con él (Tabla 2 del borrador y lista de valores sin verificar).

`kind` decide la etiqueta del campo en la interfaz: `feedstock` (verde si la propiedad está en `verified_props` del
residuo, naranja si no), `local` (verde si la red o el precio del país tiene fuente verificada; verde azulado, «Calculado con datos publicados»,
si la propiedad de la red está en `grid_calculated_props`; naranja si es un valor genérico), `project` (rojo «Complete» hasta que el usuario lo cambia o lo confirma), `model` (gris). Un valor distinto
del que el programa pondría solo se marca en azul, «Editado por usted».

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

## Casos de validación

Un caso de validación es un estudio publicado cuyos supuestos se cargan en el formulario y cuyos resultados se
comparan con los de CIRCULA. **Es solo datos**: `circula/cases.py` define `CASES = {id: {...}}` y nada más cambia
al añadir uno (el catálogo registra su residuo y su red, la interfaz construye el selector desde `catalog().cases` y el
borrador lee todo de `R["validation"]`). Campos: `title`, `short`, `citation` (APA 7), `doi`, `description`, `config`,
`provenance`, `reported`, `scope_notes`, `tolerance`, `verified`; opcionales `feedstock_def` y `grid_def`. Descripción
detallada en el docstring de `cases.py`; plantilla en el README.

Flujo:

1. La app aplica `cases[id].config` al formulario y envía `case_id` en cada `cfg`. Si el usuario edita algo, envía
   `case_modified: true` (la interfaz compara con una instantánea del formulario al cargar el caso).
2. `pipeline.run()` calcula, con las mismas variables que el resto de resultados, `point_outputs` (`LCC_h`,
   `OPEX_equiv_h`, `<CAT>_h`, `<CAT>_h@<etapa>`) en el compromiso, el caso base y los extremos del frente, y arma
   `summary["validation"]` (cada fila trae `kind`: `ratio`, `min_share` o `top_stage`, y `detail`): `{case_id, short, citation, doi, modified, status, message, tolerance, verified, rows,
   scope_notes, n_within, n_total}`; cada fila: `{key, label, circula, published, unit, basis, ratio, within,
   equivalence, page, point, output, like_for_like}`. `within` es `true`/`false` si la razón está dentro de
   [1/tolerancia, tolerancia] y `null` si el caso está modificado (la comparación se informa sin veredicto). El
   servidor también marca `modified` si el modelo de `cfg` difiere del del caso aunque la app no envíe la marca
   (la semilla, el tamaño de búsqueda, Monte Carlo y los metadatos no cuentan).
3. `report.py` añade la tabla «Comparison with published results» y su texto («Comparación del modelo con <short>») al
   material suplementario, la sección de procedencia al final de Métodos, pone la procedencia en la columna *Source* de las Tablas 1 y 2, y agrega la cita a Referencias.
4. `export.py` guarda `case_id`, `case_modified` y `validation` en `results.json`, `case_id` y `case_modified` en
   `config.json`, y `tables/table5_validation.csv` y `tables/validation_vs_published.csv`.

`pipeline.check_case(id)` valida un caso (campos obligatorios, claves `circula_output`, puntos, procedencia y que su
configuración pase `validate_config`); `tests/test_casos.py` lo aplica a todos los casos.

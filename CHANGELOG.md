# Registro de cambios

## Sin publicar

- **Entrenamiento y validación** con 12 estudios publicados ([docs/ENTRENAMIENTO.md](docs/ENTRENAMIENTO.md), [docs/VALIDACION.md](docs/VALIDACION.md)). Ajustes con evidencia: `d1` = 0.47 (antes 0.9; Urbanowska et al., 2020, y Mendecka et al., 2020), especiación del efluente `f_acids`/`f_furans`/`f_phenolics` = 0.90/0.05/0.05 (antes 0.70/0.20/0.10; ±100 % en los furanos y ±50 % en los fenólicos), `e_tr_kWh_kgCOD` con ±70 % y nota de la ósmosis inversa de Lombardi et al. (2023), y camión 0.13 kg CO2-eq/t·km y gas natural 0.067 kg CO2-eq/MJ (Taskhiri et al., 2019, `literature`).
- **Transporte de Golecha y Gan (2016):** nuevos parámetros `tortuosity` (1.35) y `transport_roundtrip` (verdadero); `transport_fixed_USD_t` = 4.29 y `transport_USD_tkm` = 0.20 por defecto (antes 0 y 0.10). Costo = FC + β·τ·d·(2 si ida y vuelta); emisiones con τ·d t·km. El caso `leiva2025` fija τ = 1 y sin retorno para reproducir sus 64.29 USD/t. **Cambia el costo por defecto del transporte.**
- Nuevo estado `calibrated` («calibrado con datos publicados») y `literature` en `catalog.PARAMS` (campo `status`; `verified` solo para los contrastados); el pipeline solo avisa de los `indicative`. La interfaz y la Table 2 del borrador muestran el estado.
- η_tr = 0 (efluente sin tratar) se admite en los rangos: sin electricidad, reactivos ni planta de efluentes.
- Selector con exactamente **tres casos**: `leiva2025`, `urbanowska2020` (proceso y efluente de un digestato agrícola, punto único) y `benavente2017` (energía y etapas críticas de un residuo de almazara). Nuevo tipo de comparación `reported[].kind`: `ratio`, `min_share` y `top_stage`, con su veredicto en la interfaz, la Table 5 y el paquete; `per: "kg_wet"` y nuevas salidas (`Y_db`, `HHV_char_db_MJ_kg`, `COD_conc_mg_L`, `N_conc_mg_L`, `Q_htc_MJ_h`…). Un caso de rangos fijos se declara «punto de operación único» en lugar de «frente degenerado».
- `circula/verificacion.py` y `python run_cli.py --verificar`: escriben `docs/VALIDACION.md` (MAPE de balances con validación cruzada, jerarquía de etapas críticas con barrido de la red 0.1–0.8, Ec. 23 de Golecha y Gan, reparto del LCC frente a Wang et al., reproducibilidad). Redes indicativas `ES`, `EU` y `SA` (fuente pendiente). `tests/test_verificacion.py` aplica los umbrales.
- **Revisión independiente del entrenamiento:** MAPE informado por separado (validación cruzada de ED n = 2 con ED_db, y métricas independientes de d₁; EY fuera por doble conteo); ecotoxicidad por efluente: Mendecka comparable, Benavente «mecanismo distinto (metales)», Yin sin dato publicado comparable (excluido del criterio de robustez); GWP de Mendecka solo en orden de magnitud frente al rango completo; especiación 0.90/0.05/0.05 pasa a `literature`; caso Benavente: métricas de jerarquía informativas, tolerancia 2.5 (electricidad 3, al borde); Urbanowska: 270 min (los 150 min de la p. 5 son de la ref. [12]), HHV en base seca y fila informativa de COD (nueva salida `DOC_C_conc_mg_L`); la distancia de transporte de entrada es en línea recta; correcciones de páginas (Golecha p. 325, HHV de Mendecka Tabla 2, Corvalán p. 30).
- Bibliografía de entrenamiento añadida a `docs/REFERENCIAS.md`; el borrador cita los estudios que respaldan los parámetros usados.
- La prueba E2E recorre los tres casos del selector.

- Reproducibilidad exacta entre plataformas con la misma semilla: NSGA-II cuantiza las variables de decisión (rejilla diádica de 2^30) y los objetivos (mantisa de 40 bits) tras cada operador, con ordenamientos estables y sumas exactas (`math.fsum`) en Monte Carlo y Spearman. `reproduce_analysis.py --estricto` exige identidad (diferencia relativa ≤ 1e-12) en el frente, el compromiso y los intervalos de Monte Carlo; la CI lo usa sobre los paquetes generados en el navegador (caso por defecto y `leiva2025`). Los resultados numéricos de NSGA-II cambian ligeramente respecto de versiones anteriores (hipervolumen del ejemplo −0.07 %).
- Casos de validación frente a estudios publicados (`circula/cases.py`, solo datos): selector en la interfaz que carga todos los parámetros del artículo con su procedencia, tabla «CIRCULA frente al estudio publicado» con veredicto por métrica, aviso de caso modificado, Table 5 y sección 3.7 en el borrador, y tabla de validación en el paquete. Primer caso: `leiva2025` (Leiva-González et al., 2025).
- Nueva opción de proceso `process.fixed.heat_integration` (`internal` por defecto, `none`: todo el calor del HTC y del secado es externo y todo el vapor se exporta); el caso `leiva2025` usa `none`.
- `config_benchmark.json` se elimina: su contenido, el residuo `benchmark_mix` y la red `benchmark` pasan al caso `leiva2025` (`python run_cli.py --caso leiva2025`).

## 0.1.0 - 2026-12-01

Primera versión pública.

- Interfaz web en español que ejecuta todo en el navegador (Pyodide v0.27.7 en un Web Worker); el formulario se construye desde el catálogo del paquete Python.
- Caracterización del residuo, validador físico y balances de masa y energía para HTC y gasificación.
- Análisis de ciclo de vida (TRACI 2.1) y análisis de costos del ciclo de vida (CAPEX anualizado, OPEX, créditos).
- Optimización multiobjetivo NSGA-II vectorizada (restricciones de Deb, SBX, mutación polinomial), selección TOPSIS e hipervolumen 2D.
- Incertidumbre: Monte Carlo con distribuciones triangulares y sensibilidad por correlación de rangos de Spearman.
- Exportación: borrador en Word y paquete de publicación (.zip) con figuras, tablas, `results.json`, `config.json` y script de reproducción.
- Automatización: pruebas en cada push, despliegue a GitHub Pages solo si pasan, y publicación de releases archivadas en Zenodo.

# Registro de cambios

## Sin publicar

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

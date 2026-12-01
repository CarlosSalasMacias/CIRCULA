# Registro de cambios

## 0.1.0 - 2026-12-01

Primera versión pública.

- Interfaz web en español que ejecuta todo en el navegador (Pyodide v0.27.7 en un Web Worker); el formulario se construye desde el catálogo del paquete Python.
- Caracterización del residuo, validador físico y balances de masa y energía para HTC y gasificación.
- Análisis de ciclo de vida (TRACI 2.1) y análisis de costos del ciclo de vida (CAPEX anualizado, OPEX, créditos).
- Optimización multiobjetivo NSGA-II vectorizada (restricciones de Deb, SBX, mutación polinomial), selección TOPSIS e hipervolumen 2D.
- Incertidumbre: Monte Carlo con distribuciones triangulares y sensibilidad por correlación de rangos de Spearman.
- Exportación: borrador en Word y paquete de publicación (.zip) con figuras, tablas, `results.json`, `config.json` y script de reproducción.
- Automatización: pruebas en cada push, despliegue a GitHub Pages solo si pasan, y publicación de releases archivadas en Zenodo.

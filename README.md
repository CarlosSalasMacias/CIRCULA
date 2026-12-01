# CIRCULA

**Circular Impact, Reproducible Cost, Uncertainty, and Life-cycle Assessment.** Plataforma abierta de Análisis
de Ciclo de Vida (ACV, ISO 14040/14044, TRACI 2.1/2.2), costos de ciclo de vida (LCCA), optimización multiobjetivo
(NSGA-II + TOPSIS) e incertidumbre (Monte Carlo + Spearman) para la valorización de residuos agropecuarios.

**Abrir la aplicación:** https://carlossalasmacias.github.io/CIRCULA/

Todo se ejecuta en el navegador: no se sube ningún dato a un servidor y no hace falta instalar nada. La primera
carga tarda alrededor de un minuto mientras se descarga Python (Pyodide); las siguientes son más rápidas.
Se recomienda Chrome, Edge o Firefox actualizados.

**Versión 0.1.0, Módulo 1:** residuos sólidos agropecuarios mediante carbonización hidrotermal (HTC) acoplada a
gasificación.

## Qué hace

1. **Residuo:** siete residuos precargados y editables (raquis de banano, cáscara de cacao, cascarilla de café,
   cascarilla de arroz, estiércol bovino, gallinaza y la mezcla del estudio de referencia). Si falta la
   calorimetría, el HHV se estima con Channiwala & Parikh (2002).
2. **Modelo no lineal de proceso:** severidad hidrotermal (log R₀), rendimiento y densificación energética del
   hidrochar, presión de saturación (IAPWS), integración térmica con penalización del área del intercambiador
   cerca del *pinch*, gasificación y generación de vapor, secado y tratamiento de la purga acuosa.
3. **Validador físico:** balances independientes por elemento (C, H, O, N, S) a partir de la composición de cada
   corriente; coherencia entre el HHV de los orgánicos disueltos implícito por el balance de energía y el calculado
   por su composición; balance de energía global; plausibilidad. Se aplica al caso base, a todo el frente y al
   compromiso, y puede rechazar combinaciones de parámetros inconsistentes.
4. **ACV con TRACI:** siete categorías (GWP, AP, EP, ODP, PM2.5, smog y ecotoxicidad de agua dulce) desglosadas por
   etapa. Los factores de primer plano son los oficiales de la EPA (TRACI 2.2, idénticos a 2.1 para estas sustancias;
   extracto en `docs/data/traci_2_2_subset.csv`); la eutrofización usa TRACI 2.1, porque la EPA la retiró en 2.2.
5. **LCCA en USD:** OPEX, CAPEX paramétrico anualizado (regla de escala y CRF), mantenimiento y crédito opcional
   por vapor.
6. **Optimización:** NSGA-II (Deb et al., 2002) con semilla fija sobre temperatura, tiempo, relación agua/biomasa,
   recuperación de calor, recirculación de agua y eficiencia de tratamiento del efluente (6 variables), con archivo
   de soluciones no dominadas, pulido local y control de convergencia con 3 semillas adicionales. El compromiso se
   elige con TOPSIS. Si los objetivos no están en conflicto (frente degenerado) o hay variables en límites activos,
   el borrador lo declara.
7. **Incertidumbre:** Monte Carlo con distribuciones triangulares por parámetro e intervalo de incertidumbre del 95 % (percentiles 2.5–97.5); sensibilidad global con
   el ρ de Spearman.
8. **Entregables:**
   - Figuras en inglés (viridis, 85/175 mm, PNG a 300/600 DPI y SVG).
   - Borrador en Word con formato APA 7. *Métodos* y *Resultados* se generan automáticamente. *Introducción*,
     *Discusión* y *Conclusiones* son esquemas guiados que redacta el equipo.
   - Paquete `.zip` con datos, configuración y `reproduce_analysis.py`, que comprueba la reproducción en tres
     niveles: reevaluación exacta del modelo, Monte Carlo exacto y NSGA-II equivalente dentro de la tolerancia del
     algoritmo estocástico (un paquete generado en el navegador se reproduce en Python local; lo comprueba el CI).

## Trazabilidad de los datos

Cada parámetro tiene una fuente y un estado (`verified`). Los valores marcados como **no verificados** son
indicativos: composición de los residuos, factores de las redes eléctricas, especiación de los orgánicos del efluente
(ácidos, furanos y fenoles), factores de eutrofización, inventarios de segundo plano y los costos de
referencia del CAPEX. La aplicación y el borrador los señalan, y deben sustituirse por datos oficiales o medidos
antes de publicar (Fase 3 del plan).

## Ejecución local (opcional)

```bash
pip install -r requirements.txt
```

```bash
python run_cli.py config_ejemplo.json
```

Los resultados se guardan en `resultados/`. Las mismas funciones se ejecutan en el navegador, en la línea de
comandos y en el script del paquete exportado, con los mismos números para la misma semilla.

## Automatización

| Flujo | Cuándo | Qué hace |
|---|---|---|
| `tests.yml` | cada *push* y *pull request* | pytest (modelo, balances, optimizador, borrador, paquete); prueba en Chromium con Pyodide real; reproducción en CPython del paquete generado en el navegador |
| `pages.yml` | *push* a `main` | repite los tests y, solo si pasan, publica el sitio en GitHub Pages |
| `release.yml` | etiqueta `v*` | crea la *release* con las notas del CHANGELOG; Zenodo la archiva con DOI |

**Configuración única en GitHub:**

1. *Settings → Pages → Build and deployment → Source:* **GitHub Actions**.
2. En https://zenodo.org/account/settings/github/, activar el repositorio `CIRCULA`.

Después, publicar una versión consiste en actualizar `CHANGELOG.md` y `CITATION.cff` y ejecutar:

```bash
git tag v0.1.0
```

```bash
git push origin v0.1.0
```

## Documentación

- [docs/PLAN.md](docs/PLAN.md): plan del proyecto (revisado).
- [docs/MODELO.md](docs/MODELO.md): ecuaciones y supuestos del Módulo 1.
- [docs/ARQUITECTURA.md](docs/ARQUITECTURA.md): arquitectura y contrato interno.
- [docs/REFERENCIAS.md](docs/REFERENCIAS.md): referencias metodológicas (APA 7).

## Cómo citar

Véase [CITATION.cff](CITATION.cff). El DOI de Zenodo se añadirá tras la primera *release*.

## Licencia

MIT. Véase [LICENSE](LICENSE).

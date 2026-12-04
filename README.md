# CIRCULA

**Circular Impact, Reproducible Cost, Uncertainty, and Life-cycle Assessment.** Plataforma abierta de Análisis
de Ciclo de Vida (ACV, ISO 14040/14044, TRACI 2.1/2.2), costos de ciclo de vida (LCCA), optimización multiobjetivo
(NSGA-II + TOPSIS) e incertidumbre (Monte Carlo + Spearman) para la valorización de residuos agropecuarios.

**Abrir la aplicación:** https://carlossalasmacias.github.io/CIRCULA/

Todo se ejecuta en el navegador: no se sube ningún dato a un servidor y no hace falta instalar nada. La primera
carga tarda alrededor de un minuto mientras se descarga Python (Pyodide); las siguientes son más rápidas.
Se recomienda Chrome, Edge o Firefox actualizados.

**Versión 0.3.0, Módulo 1:** residuos sólidos agropecuarios mediante carbonización hidrotermal (HTC) acoplada a
gasificación.

## Qué hace

1. **Residuo:** siete residuos precargados y editables (raquis de banano, cáscara de cacao, cascarilla de café,
   cascarilla de arroz, estiércol bovino, gallinaza y la mezcla del caso de validación Leiva-González et al., 2025), más el
   digestato agrícola del caso Urbanowska et al. (2020) y el orujo de almazara (TPOMW) caracterizado en el material suplementario del caso Benavente et al. (2017). Si falta la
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

## Casos de validación

La aplicación permite validar CIRCULA frente a estudios publicados. En el paso 1, el selector **Caso de validación
(estudio publicado)** carga todos los parámetros del artículo (residuo, escala, precios, rangos, red eléctrica),
muestra su cita con DOI, las diferencias de alcance y la procedencia de cada parámetro (página del artículo o
supuesto de CIRCULA). Al ejecutar, los resultados y el borrador incluyen la tabla **CIRCULA frente al estudio
publicado** (Tabla S3 del material suplementario), con la razón CIRCULA/publicado y un veredicto ✓/✗ según un factor de tolerancia. Si se edita
cualquier campo después de cargar el caso, la configuración queda marcada como **modificada** y la comparación se
informa sin veredicto, porque ya no es una validación. En la línea de comandos: `python run_cli.py --caso leiva2025` (también `urbanowska2020` y `benavente2017`).

Casos disponibles (exactamente tres; fichas en [docs/CASOS.md](docs/CASOS.md)):

| Caso | Qué valida | Residuo |
|---|---|---|
| `leiva2025` | ACV + LCCA de HTC + gasificación (Chile); costo e impactos por hora | mezcla de referencia |
| `urbanowska2020` | el proceso HTC y su efluente (HHV del hidrochar, humedad tras prensado, DQO), 200 °C y 270 min, punto único | digestato agrícola |
| `benavente2017` | energía por kg, HHV del hidrochar, líquido y etapas críticas del ACV (calor, electricidad, ecotoxicidad por la descarga líquida, energía como etapa dominante del GWP) | orujo de almazara (TPOMW real del material suplementario, 2 h) |

Cada métrica publicada se compara con uno de tres criterios: razón CIRCULA/publicado dentro de un factor (`ratio`), participación
de una etapa por encima de un umbral (`min_share`) o etapa de mayor impacto (`top_stage`); la interfaz, la Tabla S3 del material suplementario y el
paquete muestran el criterio y el veredicto.

Un caso es **solo datos** en `circula/cases.py`; la interfaz, el pipeline y el borrador lo leen del catálogo.
Plantilla para añadir otro:

```python
# circula/cases.py: añadir una entrada a CASES (solo datos; no se toca ningún otro archivo)
"autor2026": {
    "title": "Título del artículo (es)",
    "short": "Autor et al. (2026)",
    "citation": "Autor, A., & Autora, B. (2026). Título. *Revista, 1*(2), Article 3. https://doi.org/10.xxxx/yyyy",
    "doi": "10.xxxx/yyyy",
    "description": "Residuo, ruta, escala y región en 2-3 frases.",
    "feedstock_def": {...},   # opcional: residuo propio {id, name, name_en, props, source}
    "grid_def": {...},        # opcional: red propia {id, name, props, verified_props, source}
    "config": {...},          # configuración completa de CIRCULA (feedstock, process, lca, lcca, optimization, uncertainty)
    "provenance": [           # una entrada por parámetro cargado
        {"key": "process.feed_kg_h", "label": "Alimentación", "origin": "article", "source": "p. 4"},
        {"key": "process.fixed.ER", "label": "ER", "origin": "assumption", "note": "No reportada."},
    ],
    "reported": [             # resultados publicados que se comparan
        {"key": "gwp_h", "label_en": "GWP", "label": "GWP", "value": 179.0, "unit": "kg CO2-eq/h",
         "basis": "por hora", "page": "p. 15", "circula_output": "GWP_h", "point": "compromise",
         "equivalence": "Qué tan comparable es.", "like_for_like": True},
    ],
    "scope_notes": ["Diferencia de alcance 1", "Diferencia de alcance 2"],
    "tolerance": 2,           # factor del veredicto
    "verified": False,        # true solo si las cifras se contrastaron con el PDF
},
```

`circula_output` admite `LCC_h`, `OPEX_equiv_h`, `<CAT>_h` (GWP, AP, EP, ODP, PM, SMOG, ECOTOX) y
`<CAT>_h@<etapa>` (transport, htc, drying, gasification, effluent_treatment, effluent_emissions, steam_credit).
`point` admite `compromise`, `base`, `min_f1` y `min_f2`. `tests/test_casos.py` recorre todos los casos de `CASES`
(esquema, validez de la configuración y ejecución completa), de modo que un caso nuevo queda cubierto sin escribir
tests.

## Entrenamiento y validación

CIRCULA se calibró y se verifica con 12 estudios publicados (diseño y decisiones en [docs/ENTRENAMIENTO.md](docs/ENTRENAMIENTO.md); las
extracciones, con su página, en `docs/entrenamiento/`). Solo se aplicaron los ajustes con evidencia: el coeficiente de
densificación energética d₁ = 0.47 (Urbanowska et al., 2020, y Mendecka et al., 2020), la especiación del efluente 0.90/0.05/0.05
(informada por Urbanowska et al., 2020, y Corvalán et al., 2021; estado «de literatura»), el transporte con tortuosidad (la distancia de entrada es en línea recta y τ la convierte en distancia por carretera) e ida y vuelta (Golecha y Gan, 2016) y los factores de
camión y gas natural (Taskhiri et al., 2019). Esos parámetros se muestran como **«calibrado con datos publicados»** (o «de literatura»)
en la interfaz y en la Table 2 del borrador. Los estudios que no son casos del selector (Mendecka, Lombardi, Yin, Corvalán,
Gómez, Owsianiak, Golecha, Wang, Taskhiri y Pandey) son bibliografía de entrenamiento.

`python run_cli.py --verificar` calcula las verificaciones y escribe [docs/VALIDACION.md](docs/VALIDACION.md): balances y proceso
(MAPE con validación cruzada), jerarquía de etapas críticas de Benavente, Mendecka y Yin, LCCA (Ec. 23 de Golecha y Gan y reparto del
LCC) y la salida de `reproduce_analysis.py --estricto`. `tests/test_verificacion.py` aplica los umbrales. Lo que no coincide o no
se puede evaluar se declara en ese documento.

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

- [docs/MODELO.md](docs/MODELO.md): ecuaciones y supuestos del Módulo 1.
- [docs/ARQUITECTURA.md](docs/ARQUITECTURA.md): arquitectura y contrato interno.
- [docs/CASOS.md](docs/CASOS.md): casos de validación frente a estudios publicados (tres).
- [docs/ENTRENAMIENTO.md](docs/ENTRENAMIENTO.md): diseño del entrenamiento y la validación (papel de cada estudio, ajustes, verificaciones).
- [docs/VALIDACION.md](docs/VALIDACION.md): resultados de las verificaciones (generado con `python run_cli.py --verificar`).
- [docs/REFERENCIAS.md](docs/REFERENCIAS.md): referencias metodológicas (APA 7).
- [docs/LITERATURA_CONSULTADA.md](docs/LITERATURA_CONSULTADA.md): literatura revisada para fijar y contrastar los parámetros (173 referencias; las que tienen DOI, verificadas en Crossref).

## Cómo citar

Véase [CITATION.cff](CITATION.cff). El DOI de Zenodo se añadirá tras la primera *release*.

## Licencia

MIT. Véase [LICENSE](LICENSE).

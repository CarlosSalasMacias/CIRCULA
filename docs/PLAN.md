# Plan Maestro y Documentación Técnica del Proyecto: CIRCULA

**Nombre oficial:** CIRCULA (*Circular Impact, Reproducible Cost, Uncertainty, and Life-cycle Assessment*)  
**Subtítulo:** Plataforma abierta de ACV, LCCA y optimización multiobjetivo  
**Versión actual:** v0.1 (Prototipo funcional — Módulo 1) · Plan revisado v0.2 (diciembre de 2026)  
**Naturaleza:** Proyecto académico-científico sin fines de lucro, 100 % código abierto (sin APIs ni licencias comerciales)  
**Licencia:** MIT License  
**Idioma de operación:** Interfaz y narrativa del borrador en español; tablas, figuras y código científico en inglés  
**Estándar editorial y monetario:** Normas APA 7.ª edición; divisa en código ISO 4217 (`USD`)  

---

## 1. Resumen Ejecutivo y Justificación Científica

La evaluación integral de tecnologías de valorización de residuos agropecuarios suele depender del encadenamiento manual de múltiples programas propietarios y desconectados (simuladores de procesos como Aspen HYSYS, software de Análisis de Ciclo de Vida como SimaPro y entornos de optimización como MATLAB). Esta fragmentación genera tres barreras críticas para la investigación académica en instituciones con presupuestos limitados:

1. **Costos prohibitivos de licencias** y dependencia de bases de datos cerradas.
2. **Baja reproducibilidad computacional**, dificultando la auditoría por pares en revistas de alto impacto.
3. **Inconsistencias editoriales**, frecuentes al transcribir manualmente resultados entre hojas de cálculo, gráficas y manuscritos.

**CIRCULA** nace para resolver este problema mediante una plataforma web abierta en Python que se ejecuta íntegramente en el navegador (Pyodide sobre GitHub Pages, igual que BiblioTopic) y unifica en un solo flujo reproducible: (i) balances no lineales de masa y energía, (ii) Análisis de Ciclo de Vida (ACV) bajo ISO 14040/14044 con el método TRACI 2.1/2.2, (iii) Análisis de Costos de Ciclo de Vida (LCCA), (iv) optimización multiobjetivo evolutiva (NSGA-II) y (v) propagación de incertidumbre (Monte Carlo) con sensibilidad global (Spearman).

### Superación metodológica frente al estudio de referencia (*benchmark*)
Tomando como punto de partida el marco conceptual de Leiva-González et al. (2025) sobre carbonización hidrotermal (HTC) y gasificación, CIRCULA introduce mejoras metodológicas sustanciales para elevar el rigor publicable. El estudio de referencia obtiene sus balances de masa y energía de una simulación en Aspen HYSYS y optimiza un modelo lineal (LP), pero no publica las ecuaciones de balance, los hiperparámetros de NSGA-II ni la caracterización próxima/elemental de la mezcla, y no incluye CAPEX ni análisis de incertidumbre. Por ello CIRCULA no reproduce su simulación: la compara en orden de magnitud con su caso equivalente (167.05 USD/h y 179 kg CO₂-eq/h a 300 kg/h). Las mejoras son:
* **Modelado no lineal:** Incorpora el factor de severidad hidrotermal ($\log R_0$), densificación energética no lineal y penalización de área de intercambiadores de calor al acercarse al límite *pinch*, justificando matemáticamente el uso de NSGA-II.
* **Fronteras económicas integrales:** Incluye tanto costos operativos (OPEX) como estimación paramétrica de inversión inicial anualizada (CAPEX) y mantenimiento.
* **Gestión de efluentes líquidos:** Modela explícitamente el costo energético, químico y de capital del tratamiento de purgas acuosas (ultrafiltración/oxidación) y su efecto directo sobre la ecotoxicidad ($\text{CTUe}$).
* **Robustez estadística:** Integra simulación de Monte Carlo y correlación de rangos de Spearman para cuantificar intervalos de confianza del $95\%$ ante el uso de datos secundarios.

---

## 2. Objetivos del Proyecto

### 2.1. Objetivo General
Desarrollar, validar y desplegar una plataforma científica de código abierto (**CIRCULA**) que integre modelado paramétrico de procesos, Análisis de Ciclo de Vida (ACV), Análisis de Costos de Ciclo de Vida (LCCA), optimización multiobjetivo y análisis de incertidumbre para la valorización sostenible de residuos sólidos agropecuarios, generando automáticamente entregables reproducibles y borradores estructurados listos para publicación científica.

### 2.2. Objetivos Específicos
* **OE1 — Arquitectura modular y escalable:** Diseñar un núcleo computacional único en Python (ACV + LCCA + NSGA-II + Monte Carlo + Exportador) desacoplado de la física específica de cada tecnología, permitiendo incorporar futuras familias de materiales y rutas de valorización como módulos independientes sin duplicar código.
* **OE2 — Modelado técnico-ambiental y económico riguroso (Módulo 1):** Implementar un modelo no lineal validado para la conversión de residuos sólidos agropecuarios mediante carbonización hidrotermal (HTC) acoplada a gasificación, con validador físico automático de cierre de balances y trazabilidad de fuentes de inventario.
* **OE3 — Optimización multiobjetivo e incertidumbre reproducible:** Programar un motor determinista (semilla aleatoria fija) de optimización evolutiva NSGA-II con selección de compromiso equilibrado (TOPSIS), acoplado a análisis de incertidumbre de Monte Carlo (distribuciones triangulares) y sensibilidad global por rangos de Spearman ($\rho$).
* **OE4 — Automatización editorial ética y de alta calidad:** Construir un generador de paquetes de publicación (`.zip`) que exporte: (a) figuras de calidad editorial en inglés (300–600 DPI en `PNG` y vectoriales `SVG`, paleta `viridis` apta para daltonismo), (b) script independiente `reproduce_analysis.py` y datos en `.csv`/`.json`, y (c) un borrador en Word (`.docx`, APA 7.ª edición) con *Materiales y Métodos* y *Resultados* automatizados, preservando la autoría intelectual mediante esquemas guiados para *Introducción*, *Discusión* y *Conclusiones*.
* **OE5 — Despliegue abierto y transferencia científica:** Publicar la plataforma de forma gratuita mediante GitHub Pages (ejecución en el navegador, sin servidor ni instalación), archivar versiones con DOI citable en Zenodo y generar un doble retorno académico (artículo metodológico de software y artículos aplicados a residuos locales).

---

## 3. Alcance y Arquitectura Técnica

### 3.1. Estrategia de Modularidad
Para mantener el rigor físico sin perder escalabilidad, CIRCULA separa el **motor analítico central** de los **módulos de proceso**:
* **Módulo 1 (Implementado en v0.1):** Residuos sólidos agropecuarios (7 materiales precargados editables: raquis de banano, cáscara de cacao, cascarilla de café, cascarilla de arroz, estiércol bovino, gallinaza y mezcla *benchmark*) bajo la ruta **HTC + Gasificación**.
* **Módulos futuros (v0.2+):** Pirólisis/biocarbón, digestión anaeróbica, compostaje industrial y nuevas familias de materiales (residuos forestales, lodos urbanos, agroindustria pesquera).

### 3.2. Stack Tecnológico (100 % Abierto y Gratuito)
* **Lenguaje:** Python 3.10+
* **Interfaz Web:** HTML + JavaScript estático en GitHub Pages; el paquete Python se ejecuta en el navegador con `Pyodide` dentro de un *Web Worker* (mismo patrón que BiblioTopic). La misma biblioteca se ejecuta en local con `run_cli.py` y en el `reproduce_analysis.py` del paquete exportado.
* **Automatización (GitHub Actions):** tests en cada *push*; despliegue a Pages solo si los tests pasan; *release* automática por etiqueta `v*` archivada con DOI por la integración GitHub–Zenodo.
* **Cálculo científico y optimización:** `NumPy`, `SciPy`, `Pandas` (implementación nativa de NSGA-II sin dependencias C++ compiladas)
* **Gráficas científicas:** `Matplotlib` (configurado con anchos de columna estándar de revista: $85\text{ mm}$ y $175\text{ mm}$)
* **Generación de manuscritos:** `python-docx` (formato XML nativo para tablas APA 7 sin bordes verticales)

### 3.3. Estructura del Repositorio (`CIRCULA/`)
Véase `docs/ARQUITECTURA.md` (contrato interno) y `docs/MODELO.md` (especificación del modelo del Módulo 1).
```text
CIRCULA/
├── index.html, css/, js/app.js, js/worker.js   # Interfaz en español + Pyodide (GitHub Pages)
├── circula/                                    # Núcleo científico (Python)
│   ├── cases.py (casos de validación)   catalog.py   model.py   lca.py   lcca.py
│   ├── optimizer.py (NSGA-II, TOPSIS)   uncertainty.py (Monte Carlo, Spearman)
│   ├── plotting.py  report.py (.docx APA 7)   export.py (.zip)   pipeline.py
├── run_cli.py, config_ejemplo.json              # run_cli.py --caso leiva2025 reemplaza a config_benchmark.json
├── tests/                                      # pytest (CI)
├── docs/                                       # plan, arquitectura, modelo, referencias, guía
├── .github/workflows/                          # tests, pages, release
└── CITATION.cff, .zenodo.json, CHANGELOG.md, LICENSE (MIT)
```

---

## 4. Metodología Científica y Gestión de Insumos

CIRCULA opera bajo un enfoque híbrido de **datos de primer plano (*foreground*)** ingresados por el investigador y **datos de segundo plano (*background*)** precargados desde fuentes abiertas y literatura científica (Phyllis2 de TNO, TRACI 2.1/2.2 de US EPA, inventarios públicos USLCI/Agribalyse, reportes técnico-económicos del NREL/DOE y factores oficiales de matrices eléctricas).

### Bloques de Entrada del Sistema
1. **Caracterización del material:** Análisis próximo (humedad, materia volátil, carbono fijo, cenizas), análisis elemental (C, H, O, N, S), densidad aparente y poder calorífico superior ($\text{HHV}$). Si falta calorimetría experimental, se estima mediante Channiwala & Parikh (2002):
   $$\text{HHV} = 0.3491\,\text{C} + 1.1783\,\text{H} + 0.1005\,\text{S} - 0.1034\,\text{O} - 0.0151\,\text{N} - 0.0211\,\text{Ash}$$
2. **Parámetros de proceso:** Unidad funcional ($1\text{ t}$ biomasa húmeda, $1\text{ t}$ seca o $1\text{ h}$ de operación), flujo másico ($\text{kg/h}$), temperatura HTC ($180\text{--}250\ ^\circ\text{C}$), tiempo de residencia ($30\text{--}60\text{ min}$), relación agua/biomasa seca, recuperación térmica, recirculación de agua y eficiencia de tratamiento de efluentes.
3. **Inventario ambiental (ACV — TRACI 2.1/2.2):** Matriz eléctrica local ($\text{kg CO}_2\text{-eq/kWh}$ y contaminantes asociados), distancia media de transporte ($\text{km}$) y 7 categorías de impacto ($\text{GWP}$, $\text{AP}$, $\text{EP}$, $\text{ODP}$, $\text{PM}_{2.5}$, $\text{Smog}$ y $\text{Ecotox}$).
4. **Parámetros técnico-económicos (LCCA en USD):** Costo de acopio de biomasa, tarifas de electricidad, agua y transporte, horizonte del proyecto, tasa de descuento, mano de obra, mantenimiento y crédito opcional por vapor desplazado.
5. **Configuración de optimización e incertidumbre:** Objetivo ambiental secundario ($\text{GWP}$ o $\text{Ecotox}$), tamaño de población, generaciones, semilla aleatoria (`seed`), iteraciones de Monte Carlo y rango de incertidumbre triangular ($\pm\%$).
6. **Metadatos editoriales:** Autores, afiliación, ubicación geográfica y resolución de figuras (300 o 600 DPI).

---

## 5. Estándar Editorial y Frontera de Automatización

Para garantizar la integridad científica y el cumplimiento de políticas editoriales internacionales, el borrador `.docx` generado por CIRCULA aplica una separación estricta:

| Sección del Manuscrito | Nivel de Automatización | Contenido Generado |
| :--- | :--- | :--- |
| **Resumen** | Semiautomatizado | Síntesis cuantitativa exacta con espacio reservado para 2 oraciones de contexto local. |
| **1. Introducción** | Esquema guiado (Modelo CARS) | Guía en 3 movimientos (territorio, nicho, objetivo) para redacción original del equipo. |
| **2. Materiales y Métodos** | Automatización completa | Unidad funcional, límites del sistema, ecuaciones, hiperparámetros NSGA-II/Monte Carlo, *Table 1* y *Table 2* (en inglés) con trazabilidad de fuentes. |
| **3. Resultados** | Automatización completa | Redacción técnica exacta de balances, *hotspots*, frente de Pareto, TOPSIS, IC 95 % de Monte Carlo y Spearman ($\rho$), sincronizada con *Table 3*, *Table 4* y *Figures 1–5* (en inglés). |
| **4. Discusión y 5. Conclusiones** | Esquema guiado con datos clave | Puntos críticos priorizados con los valores exactos de la corrida para contrastar con literatura. |
| **Referencias** | Automatización base (APA 7) | Referencias metodológicas núcleo (ISO, TRACI, NSGA-II, TOPSIS, Spearman, Channiwala, Overend & Chornet) más la fuente del residuo. |
| **Declaración de uso de herramientas automatizadas** | Automatizada | Qué secciones generó CIRCULA (versión y DOI) y cuáles redactó el equipo. |

---

## 6. Plan de Proyecto (Hoja de Ruta por Fases)

| Fase | Horizonte Estimado | Actividades Principales | Entregables Clave | Criterio de Éxito |
| :--- | :--- | :--- | :--- | :--- |
| **Fase 1: Diseño y Prototipo v0.1** *(Completada)* | Semana 1 | Definición de arquitectura modular, programación del motor no lineal, catálogo agropecuario, NSGA-II, Monte Carlo, gráficas y exportador Word APA 7. | Paquete `CIRCULA_v01_App.zip` y borrador piloto validado. | Corrida completa sin errores, convergencia de Pareto y coherencia numérica texto–tablas–figuras. |
| **Fase 2: Despliegue Abierto y Pruebas de Equipo** | Semanas 2–3 | Repositorio público en GitHub, despliegue automático en GitHub Pages (Actions) y pruebas de usabilidad con el equipo investigador. | URL pública activa de CIRCULA y registro de retroalimentación técnica. | Acceso estable desde navegador sin instalación local; validación de flujos de descarga `.zip`. |
| **Fase 3: Calibración Científica y Caso Piloto Real** | Semanas 4–8 | Recopilación de datos locales reales (tarifas vigentes, factor de emisión nacional oficial, distancias de acopio y caracterización primaria o Phyllis2 de 1–2 residuos objetivo). | Inventario local verificado y primer manuscrito aplicado en revisión interna. | Diferencia controlada frente a rangos de literatura; análisis de sensibilidad robusto. |
| **Fase 4: Expansión Modular (v0.2)** | Meses 3–4 | Incorporación de una segunda ruta tecnológica comparable (p. ej., pirólisis/biocarbón o digestión anaeróbica) y módulo de comparación directa entre rutas y escenario base (*business-as-usual*). | CIRCULA v0.2 con comparación multiruta y tabla comparativa automatizada. | Comparación justa bajo idéntica unidad funcional y límites del sistema. |
| **Fase 5: Publicación Científica y Transferencia** | Meses 5–6 | Registro de versión estable en Zenodo (DOI citable), envío de artículo metodológico/software (p. ej., *SoftwareX* o *Environmental Modelling & Software*) y envío del primer artículo aplicado. | DOI en Zenodo + 2 manuscritos sometidos a revistas indexadas. | Código auditado y reproducible por revisores externos mediante `reproduce_analysis.py`. |

### 6.1. Plan hacia CIRCULA 1.0 (revisión del 2026-12-03)

La revisión externa del borrador de la cascarilla de café señaló que el HTC no se justifica en un residuo seco sin
compararlo con la gasificación directa, y que la optimización acaba en las cotas (el optimizador «apaga» el HTC).
La respuesta es una segunda ruta, no un cambio de residuo: CIRCULA 1.0 compara, para cualquier residuo, HTC +
gasificación frente a gasificación directa. Esto cumple la Fase 4 de la tabla anterior con la ruta más cercana.

**Punto de recuperación.** La rama `respaldo/antes-de-circula-1.0` (commit `8960159`) guarda la versión anterior a
estos cambios. Para volver a ella basta con fusionarla o desplegarla desde esa rama.

**Alcance cerrado de la 1.0** (regla contra el efecto bola de nieve):

1. Ruta HTC + gasificación (actual).
2. Ruta de gasificación directa: secado del residuo si hace falta, gasificador y quemador con caldera, sin
   efluente; mismos modelos de gasificador, emisiones, red y precios que la ruta HTC.
3. Correcciones: crédito del vapor excedente por expansión del sistema (ACV y LCC); inventario ambiental de los
   reactivos del efluente; año base de costos con el CEPCI y revisión del factor de instalación; corridas no
   factibles del Monte Carlo excluidas y declaradas.
4. Comparación de rutas en la interfaz y en el borrador (Monte Carlo pareado) y curva de costo e impactos según
   la humedad del residuo.

Fuera de la 1.0: digestión anaerobia, pirólisis y química de cenizas. Después de la 1.0, un módulo nuevo solo entra
si sirve a dos residuos o artículos, se valida con datos publicados y no toca lo ya validado; si no, se declara como
limitación.

**Artículos con la 1.0** (luego se reevalúa):

| # | Artículo | Pregunta |
|---|---|---|
| 1 | Herramienta (*SoftwareX* o *Environmental Modelling & Software*) | CIRCULA y el umbral de humedad desde el que conviene el HTC |
| 2 | Cáscara de mazorca de cacao (Ecuador) | ¿HTC o secado + gasificación directa? |
| 3 | Raquis de banano | Lo mismo con un residuo muy húmedo y con 26 % de cenizas (limitación declarada) |
| 4 | Estiércoles | HTC o gasificación directa; la digestión anaerobia como trabajo futuro |

La cascarilla de café queda como punto seco de la curva de humedad; un artículo propio exigiría el submodelo de
cenizas, fuera de la 1.0.

**Etapas**

| Etapa | Contenido | Estado |
|---|---|---|
| A | Prueba con cacao en Ecuador para confirmar el diseño | Pendiente |
| B | Correcciones baratas: crédito de vapor, reactivos, CEPCI y factor de instalación, Monte Carlo | Pendiente |
| C | Ruta de gasificación directa y comparación de rutas | Pendiente |
| D | Datos del cacao: disponibilidad (ESPAC), razón cáscara/grano, HTC de cáscara de cacao (rendimientos, DQO, fenoles y furanos) | Pendiente |
| E | Escala del caso base coherente con la oferta; base húmeda o seca explícita | Pendiente |
| F | Borrador: sin rutas internas, citas cortas en la Tabla 1, ecuación del efluente y rendimiento energético explícitos, tabla de supuestos con rango y ρ | Pendiente |
| G | Verificación de los parámetros influyentes (electricidad del efluente, costo del gasificador, factor de instalación, especiación) y propiedades del agua (IAPWS) | Pendiente |
| H | Revisión independiente y ciclo editorial; versión 1.0 con DOI en Zenodo | Pendiente |

De la revisión externa no se adoptan: la crítica a la ecuación del efluente (el código ya usa la DQO eliminada; solo
se escribirá la ecuación), la idea de que el syngas emite «órdenes de magnitud» menos (aquí se quema sin limpiar; se
justificará con sensibilidad) ni el uso de ecoinvent (sin licencia; datos abiertos y literatura ecuatoriana).

---

## 7. Gestión de Riesgos y Estrategias de Mitigación

| Riesgo Identificado | Impacto | Estrategia de Mitigación |
| :--- | :--- | :--- |
| **Dependencia de datos secundarios de literatura** | Alto (observaciones de revisores) | Registrar la procedencia de cada parámetro en *Table 1* y *Table 2* y respaldar todas las conclusiones con intervalos de confianza de Monte Carlo ($\pm 15\text{--}20\%$). |
| **Simplificación del modelo paramétrico frente a simuladores rigurosos** | Medio | Declarar explícitamente el enfoque paramétrico en *Limitaciones*, validar rendimientos contra literatura experimental y habilitar un futuro "modo experimental" para ingresar rendimientos medidos en laboratorio. |
| **Primera carga lenta en el navegador (Pyodide, ~1 min) y cálculo 2–3× más lento que en local** | Bajo | Aviso de carga en la interfaz, caché del navegador en visitas posteriores y ejecución local (`python run_cli.py config.json`) para corridas masivas. |
| **Valores por defecto no verificados (composición de residuos, factores de red, eutrofización de TRACI 2.1, especiación de los orgánicos del efluente, costos de referencia del CAPEX)** | Alto | Cada parámetro lleva fuente y estado `verified`; la interfaz y el borrador advierten de los no verificados; Fase 3 los sustituye por datos oficiales o medidos. |
| **Factor de severidad (Overend & Chornet, 1987) definido para autohidrólisis, no para HTC** | Medio | Citar además trabajos que lo aplican a HTC y permitir calibrar los coeficientes del rendimiento con datos experimentales (modo experimental). |
| **Sobrerrepresentación de texto automatizado** | Alto (ética editorial) | Mantener estrictamente la política de esquemas guiados en *Introducción*, *Discusión* y *Conclusiones*, asegurando revisión crítica y redacción humana antes del envío a revista. |

---

## 8. Referencias Metodológicas Base (APA 7.ª edición)

Lista completa y verificada en `docs/REFERENCIAS.md`. Correcciones respecto a v0.1: Leiva-González et al. es *Article 493*; Hwang & Yoon (1981) lleva el título completo y DOI 10.1007/978-3-642-48318-9; Spearman (1904) lleva DOI 10.2307/1412159; TRACI 2.1 se cita como informe técnico de la EPA (EPA/600/R-12/554) y TRACI 2.2 como conjunto de datos de la EPA (2022). Todas las referencias núcleo se verificaron en Crossref (2026-12-01), salvo IPCC (2006), Peters et al. (2003) y el manual de TRACI 2.1.


* Bare, J. (2011). TRACI 2.0: The tool for the reduction and assessment of chemical and other environmental impacts 2.0. *Clean Technologies and Environmental Policy*, *13*(5), 687–696. https://doi.org/10.1007/s10098-010-0338-9
* Channiwala, S. A., & Parikh, P. P. (2002). A unified correlation for estimating HHV of solid, liquid and gaseous fuels. *Fuel*, *81*(8), 1051–1063. https://doi.org/10.1016/S0016-2361(01)00131-4
* Deb, K., Pratap, A., Agarwal, S., & Meyarivan, T. (2002). A fast and elitist multiobjective genetic algorithm: NSGA-II. *IEEE Transactions on Evolutionary Computation*, *6*(2), 182–197. https://doi.org/10.1109/4235.996017
* International Organization for Standardization. (2006a). *Environmental management — Life cycle assessment — Principles and framework* (ISO Standard No. 14040:2006).
* International Organization for Standardization. (2006b). *Environmental management — Life cycle assessment — Requirements and guidelines* (ISO Standard No. 14044:2006).
* Leiva-González, J., Araya, C., Palacios, J., Vargas, S., Cubillos, F., Diaz-Robles, L., & Vallejo, F. (2025). Multi-objective optimization using life cycle assessment for biomass utilization in hydrothermal carbonization and gasification. *Clean Energy Science and Technology*, *3*(4), Article 493. https://doi.org/10.18686/cest493
* Overend, R. P., & Chornet, E. (1987). Fractionation of lignocellulosics by steam-aqueous pretreatments. *Philosophical Transactions of the Royal Society of London. Series A*, *321*(1561), 523–536. https://doi.org/10.1098/rsta.1987.0029
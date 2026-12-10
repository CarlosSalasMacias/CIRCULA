# Redes de Chile, Colombia y Perú: AP, EP, smog, PM, ODP y ecotoxicidad (2026-12-10)

El GWP de las tres redes ya era oficial y verificado (Perú: calculado con datos primarios). Las otras seis categorías
eran indicativas, escaladas con el GWP. Ahora se calculan con fuentes abiertas y un **método híbrido**: dato nacional
donde lo hay y, si no, una base abierta internacional por tecnología ponderada con el mix oficial de cada país. La
fuente de cada valor se declara en `catalog.GRIDS` y en la Tabla S1.

**Estado: «calculado con datos publicados»** en AP, EP, smog, PM, ODP y ecotoxicidad. El GWP no cambia.

Reproducible con:

    python docs/entrenamiento/red_cl_co_pe.py

y, para los factores por tecnología:

    python docs/entrenamiento/uslci_traci.py <id> --repo Federal_LCA_Commons/commons_merged --directo "Electricity - "

## 1. Fuentes

| Dato | Fuente |
|---|---|
| Factores de ciclo de vida por MWh y tecnología | U.S. Electricity Baseline (Federal LCA Commons, repositorio `Federal_LCA_Commons/commons_merged`), procesos «Electricity - <tecnología> - US average», v. 03.00.000, con su cadena de proveedores; consultado el 10-dic-2026. Ids en el script |
| Caracterización | TRACI 2.1, hoja oficial de la EPA (la misma de `catalog.TRACI`) |
| Chile, emisiones de chimenea | RETC 2025 (Ministerio del Medio Ambiente, `datosretc.mma.gob.cl`, `ckan_fp_2025_da.xlsx`, emisiones al aire de fuentes puntuales), CIIU D351011, D351012 y D351019: SO2 17 692.3 t, NOx 22 158.3 t, PM2.5 377.3 t, CO 12 548.3 t, NH3 2.7 t, CH4 499.5 t. La fila SOx duplica a SO2 y no se suma |
| Chile, generación | Coordinador Eléctrico Nacional, `CEN-hist_gen_de_energia_por_tecnologia.xlsx`, generación bruta 2025: 85 150 GWh |
| Colombia, generación | XM, API pública (`servapibi.xm.com.co`), métrica «Gene» por recurso, 2024, con la fuente de energía de «ListadoRecursos»: 83 263 GWh |
| Perú, generación | MINEM, *Principales indicadores del sector eléctrico* (enero de 2026), Cuadro N° 4, 2024: 63 795 GWh |

El año del mix es el mismo que el del GWP oficial de cada país en el catálogo: 2025 en Chile y 2024 en Colombia y Perú.

## 2. Método

1. Para cada tecnología, el script de USLCI da el total del ciclo de vida y la parte «directa» (lo que emite la
   propia central).
2. **Hidráulica:** solo la parte no directa (construcción y cadena). Las emisiones directas que la base atribuye a las
   centrales hidráulicas de EE. UU. (PM2.5, CO, metanol, tritio, ODP) vienen de inventarios de instalaciones y no de la
   generación con agua.
3. **Chile:** en AP, EP, smog y PM, la parte directa de carbón, gas, petróleo y biomasa se sustituye por las emisiones
   del RETC divididas por la generación total. La cadena de suministro sigue siendo la de USLCI. ODP y ecotoxicidad
   usan USLCI completo, porque el RETC no las cubre.
4. **Colombia y Perú:** no hay datos nacionales de chimenea abiertos por central; se usa USLCI completo.
5. Ponderación con la generación por tecnología; el denominador es la generación total, incluida la no asignada.

## 3. Resultado (por kWh)

| Red | AP (kg SO2-eq) | EP (kg N-eq) | Smog (kg O3-eq) | PM (kg PM2.5-eq) | ODP (kg CFC-11-eq) | Ecotox (CTUe) |
|---|---|---|---|---|---|---|
| CL | 5.333e-4 | 7.956e-5 | 9.351e-3 | 2.845e-5 | 5.379e-9 | 1.439e-3 |
| CO | 1.175e-3 | 1.297e-4 | 2.485e-2 | 7.819e-5 | 5.203e-9 | 2.522e-3 |
| PE | 7.56e-4 | 9.464e-5 | 1.726e-2 | 4.825e-5 | 3.454e-9 | 1.399e-3 |

**Contraste sin ajustar (GWP).** El mismo método da 0.327 (CL), 0.263 (CO) y 0.232 (PE) kg CO2-eq/kWh, frente a los
factores oficiales 0.247, 0.220 y 0.151. Es de esperar que sea mayor: es ciclo de vida completo (los oficiales son
de operación) y la biomasa de EE. UU. incluye CO2 que probablemente es biogénico. No se ajusta nada para acercar los
valores; el GWP del catálogo sigue siendo el oficial.

## 4. Limitaciones

- Las centrales de EE. UU. no son las de cada país: eficiencias, combustibles y controles de emisión difieren. Es el
  respaldo declarado cuando no hay dato nacional.
- Chile tiene AP, EP, smog y PM con datos nacionales y Colombia y Perú no, así que los tres países no son
  estrictamente comparables en esas categorías. La fuente se declara por país y categoría.
- La ecotoxicidad está incompleta: el inventario de USLCI trae pocos metales. Es una cota inferior.
- El RETC registra las fuentes que declaran; las centrales que no declaran no están, así que en Chile la parte
  directa puede ser una cota inferior.

Datos USLCI de DOE/NREL/Alliance, con uso, modificación y distribución libres con el aviso de NREL.

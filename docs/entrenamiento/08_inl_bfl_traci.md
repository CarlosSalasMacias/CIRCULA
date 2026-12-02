# Lote de catálogo 1: TRACI (EPA) y Bioenergy Feedstock Library (INL)

22 archivos recibidos el 2026-12-02 (tres son copias idénticas, md5 28db0ed9…, del Excel de eutrofización
espacial). Cifras literales; la extracción de los Excel se hizo con un script (filas y columnas indicadas) y queda en
`docs/data/traci_2_1_ep_subset.csv` y `docs/data/bfl_residuos_subset.csv`.

## 1. Qué aporta cada archivo

| Archivo | Contenido | Uso en CIRCULA |
|---|---|---|
| `USEEIO_ElementaryFlowsLCIAFactors.xlsx` (EPA; Ingwersen y Garvey) | Factores TRACI 2.1 por flujo elemental (hoja «AllElemFlows&CFs») | **Verifica 4 de 5 factores de EP** (§2) |
| `traci_2_2.xlsx` | Ya usado (GWP, AP, SMOG, PM, ECOTOX) | Confirma que TRACI 2.2 no trae factor de DQO (fila 3446 «CHEMICAL OXYGEN DEMAND», n/a) |
| `Documentation_TRACI_2.2_23.09.2024.pdf` (openLCA) | TRACI 2.2 sustituye la EP por EP de agua dulce (kg P eq) y marina (kg N eq) espaciales (§1.1-1.2) | Nota metodológica (§3) |
| `TRACI_Spatial_Eutrophication_Characterization_Factors_2020-10.xlsx` (×3) y Henderson et al. (2021), *Int J LCA* 26:1832-1846 | Factores espaciales por estado, condado y país | Valores para Colombia, Ecuador y México anotados (§3); no se usan aún |
| Bare et al. (2002), *J Ind Ecol*; Bare (2011), *Clean Techn Environ Policy* 13:687-696 | Descripción de TRACI 1 y 2.0 | Referencia del método; no contienen los factores de EP usados |
| `LifeCycleDataInteroperability-SupportingAnalysis.xlsx` | Análisis de nomenclatura de flujos entre bases de datos | Sin parámetros para el catálogo |
| `BFLexport_AllAnalyticalandCarbon_202103177.xlsx` (INL) | Análisis próximo, elemental, HHV, humedad y densidad de 13 087 muestras | **Composición de 3 residuos agrícolas** (§4) |
| `Reference-Materials_Sugarcane-Bagasse_AH-20161128.pdf` (INL) | Ficha del bagazo de referencia (Tabla 2) | Confirma la fila 11434 del export (§4) |
| `BFLexport_CompAnal_FuelProperties_202108038.xlsx`, `BFLExport_FuelProperties_20220117.xlsx` | Subconjuntos del export anterior | Sin datos adicionales para los 3 residuos |
| RFP (miscanthus, sorgo, switchgrass de tierras altas y bajas, todas las muestras), FCIC, BFL Shareable, Image Analysis | Cultivos energéticos, inventarios de muestras disponibles, análisis de imagen de pacas | Sin parámetros para el catálogo (no son residuos agrícolas o no tienen composición) |

## 2. Factores de eutrofización (TRACI 2.1, kg N-eq/kg)

| Clave | Antes | USEEIO (fila, columna «Eutrophication-EP») | Estado |
|---|---|---|---|
| NOx (aire) | 0.0443 | 0.04429 (1028) | verificado |
| NH3 (aire) | 0.12 | 0.1186 (203) | verificado; **corrige el redondeo** |
| N (agua) | 0.986 | 0.9864 (1026) | verificado |
| P (agua) | 7.29 | 7.29 (1156) | verificado |
| DQO (agua) | 0.05 | no figura | verificado en la hoja oficial de TRACI 2.1 (abajo) |

**Fuente primaria (añadida después):** el manual de TRACI 2.1 (`P100HN53.pdf`, EPA/600/R-12/554) describe el
método pero no tabula los factores; remite a la hoja de cálculo. La hoja oficial `traci_2_1_2014_dec_10_0.xlsx`
(descargada de epa.gov/sites/default/files/2015-12/, SHA-256 98babad8abaa7506…; hoja «Substances», columnas G-H)
da los cinco valores: PHOSPHORUS fila 2 (7.29), NITROGEN fila 6 (0.9864), AMMONIA fila 8 (0.1186), NITROGEN OXIDES
fila 11 (0.04429) y CHEMICAL OXYGEN DEMAND fila 15 (0.05). Los cinco factores de EP quedan verificados.

Los cambios de NOx y NH3 no alteran `docs/VALIDACION.md` (regenerado sin diferencias).

## 3. Eutrofización espacial (TRACI 2.2; Henderson et al., 2021)

Hoja «S4. Global CFs», probabilidad «General»: Colombia (fila 57) P a agua dulce 0.0908 kg P-eq/kg, NOx como N
0.0594 kg N-eq/kg; Ecuador (fila 73) 0.0877 y 0.0453; México (fila 149) 0.1533 y 0.0807. Adoptarlos exige dividir la
categoría EP en dos (agua dulce y marina): es un cambio del método, no del catálogo. Queda propuesto; mientras tanto
CIRCULA usa la EP agregada de TRACI 2.1 y lo declara.

## 4. Residuos agrícolas (INL, ASTM D3172 / D3176 / D5865; % b.s.)

Medias de los registros con próximo, elemental y HHV completos (O por diferencia; HHV = BTU/lb × 0.002326).

| Residuo | n | HHV MJ/kg | Cenizas | VM | FC | C | H | N | S | O |
|---|---|---|---|---|---|---|---|---|---|---|
| Rastrojo de maíz | 24 | 18.30 ± 0.48 | 4.82 ± 3.49 | 80.23 | 14.95 | 47.96 ± 2.18 | 5.80 | 0.50 | 0.05 | 40.87 |
| Paja de trigo | 14 | 17.32 ± 0.59 | 10.72 ± 3.03 | 62.33 | 26.95 | 43.59 ± 1.71 | 5.46 | 0.80 | 0.14 | 39.29 |
| Bagazo de caña | 1 | 18.21 | 10.56 | 76.02 | 13.41 | 45.24 | 5.38 | 0.36 | 0.05 | 38.41 |

- Humedad del rastrojo: 16.9 ± 5.5 % (humedad de paca en campo, columna MC, n = 140): verificada.
- Humedad de la paja (12.8 %, columna MD, sin método) y del bagazo (50 %, valor típico de ingenio; el bagazo del INL
  está procesado y seco): **pendientes**.
- Densidad aparente suelta (columna OU, muestra molida): rastrojo 68.6 (n = 434), bagazo 36.6 (n = 15) kg/m³. Paja:
  sin dato (100 kg/m³ pendiente).
- Los residuos del catálogo previo (raquis de banano, cáscara de cacao, cascarillas de café y arroz, estiércoles)
  **no** están en la Bioenergy Feedstock Library: siguen pendientes.

## 5. Lo que este lote no cubre

Ningún archivo trae coeficientes de HTC (rendimiento, gas, retención de cenizas, N y S, humedad de torta), datos de
gasificación (CGE), eficiencias de equipos, calores específicos, factores de emisión de combustión ni costos: los 54
parámetros «indicativos» siguen igual. Tampoco hay hidrochar, así que no aparece el tercer punto de calibración del
HHV.

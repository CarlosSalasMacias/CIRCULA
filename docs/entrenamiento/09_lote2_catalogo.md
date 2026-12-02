# Lote de catálogo 2: factores de emisión, HTC de residuos agrícolas y gasificación

12 archivos recibidos el 2026-12-02. Extracción con el buscador; los valores que entran en el catálogo se
contrastaron con el PDF (AP-42, Tabla 1.6-1, p. 1.6-6, revisada visualmente). REVISAR = ambigüedad de la fuente.

## 1. Factores de emisión (entran en el catálogo)

| Parámetro | Antes | Ahora | Fuente | Estado |
|---|---|---|---|---|
| `ef_CH4_kg_TJ` | 1.0 (±30 %) | 1.0 (±70 %) | IPCC 2006, Vol. 2, cap. 2, Tabla 2.2 (Energy industries), p. 2.17, «Other Biogas»: 1 kg/TJ (0.3-3), base NCV | verificado |
| `ef_N2O_kg_TJ` | 0.1 (±30 %) | 0.1 (±70 %) | Ídem: 0.1 kg/TJ (0.03-0.3) | verificado |
| `ef_PM_kg_GJ` | 0.02 | 0.0761 | EPA AP-42 §1.6 (9/03), Tabla 1.6-1, p. 1.6-6: madera seca, colector mecánico (ciclones), PM2.5 filtrable 0.16 lb/MMBtu (D) + condensable 0.017 (A) | literatura |
| `ef_CO_kg_GJ` | 0.1 | 0.258 (±70 %) | AP-42 Tabla 1.6-2, p. 1.6-8: 0.60 lb/MMBtu (A); lecho fluidizado 0.17 (nota j) | literatura |

- Conversión: 1 lb/MMBtu = 0.453592 kg / 1.055056 GJ = 0.429923 kg/GJ.
- El gas de síntesis quemado se asimila a «Other Biogas» (gas de biomasa). El ±70 % triangular cubre el límite inferior
  del IPCC; el superior (×3) queda como sensibilidad. Contraste: EPA GHG Emission Factors Hub 2024, Table 1, «Other
  Biomass Gases»: 3.2 g CH4 y 0.63 g N2O por mmBtu (base HHV) = 3.0 y 0.60 kg/TJ.
- PM y CO: AP-42 describe calderas de residuos de madera, no gasificador + quemador; es una aproximación
  conservadora (la combustión directa del sólido emite más partículas y CO que la del gas de síntesis). Por eso el
  estado es «literatura» y no «verificado». La validación (`docs/VALIDACION.md`) no cambia.
- Otros valores extraídos (no usados): IPCC Tabla 2.2 madera/biomasa sólida CH4 30 (10-100), N2O 4 (1.5-15) kg/TJ;
  carbón vegetal CH4 200; Tablas 2.4-2.5 (comercial/residencial) madera CH4 300. EPA Hub: «Agricultural Byproducts»
  CH4 32, N2O 4.2 g/mmBtu. AP-42 Tabla 1.6-2: NOx 0.22 (madera húmeda) / 0.49 (seca) lb/MMBtu, SO2 0.025; Tabla 1.6-3:
  CH4 0.021, N2O 0.013 lb/MMBtu.

## 2. HTC de residuos

| Artículo | Residuo | Datos | Uso |
|---|---|---|---|
| Oliveira et al. (2013), *Bioresour Technol* 142:138-146 | 10 residuos agrícolas y 16 mezclas | Tabla 1a (p. 140): C/H/N/O, oDM, HHV de la materia prima; Tablas 2-3 (pp. 141, 143): rendimiento, C/H/N/O, HHV del hidrochar, materia seca de la torta prensada (15 bar, 30 min); TOC del agua 13-26 g/L; pH 3-5 | Comprobación de la humedad de la torta (abajo); candidato a verificación independiente del HHV |
| Oumabady et al. (2024), *Biomass Bioenergy* 187:107299 + SI | Sustrato de champiñón usado | 30 ensayos RSM (180-240 °C, 1-6 h); 6 a 1 h | **No se usa**: HHV de entrada 11.32 MJ/kg con C 41 % (incoherente con base seca), rendimientos de 98.95-99.78 %, R² predicho negativo (SI Tabla S1) y discrepancias entre Tabla 4 y SI Tabla S4 |
| Landázuri et al. (2023), *J Clean Prod* 426:139044 | Cáscara de cacao y de banano (Ecuador) | Tabla 1a (p. 5): cenizas 16.5 / 9.8 %, COT 44.0 / 44.0 %, NTK 0.79 / 1.62 % (base no indicada); rendimiento medio a 210 °C 65.77 / 64.13 % (2-6 h) | Contraste parcial (abajo); sin HHV, H, O ni análisis próximo |
| Tran et al. (2020), *Sci Total Environ* 725:138325 | Cascarilla de café | Rendimiento 59.70 % a 180 °C, 6 h | Sin composición de la materia prima: no utilizable |

**Humedad de la torta.** A la severidad de Oliveira (180 °C, 4 h: log R0 = 4.74, dentro del dominio de CIRCULA
3.83-6.19), CIRCULA predice 53.8 % (cake_m_lo + (cake_m_hi − cake_m_lo)·e^(−k_f·1.74)). Oliveira mide tras prensar
a 15 bar 38.6-72.0 % (mediana 52.6 %, n = 10 residuos; 100 − DM de la Tabla 3). Es coherente, pero un solo nivel de
severidad no calibra k_f: `cake_m_hi`, `cake_m_lo` y `cake_k_f` siguen «indicativos».

**Composición de residuos del catálogo.** Cáscara de cacao: Landázuri da cenizas 16.5 % y N 0.79 % frente a 10 % y
1.8 % en el catálogo; sin base declarada ni H, O, VM o HHV no permite sustituir la composición. Gallinaza: Oliveira
(N 1.3 %, cenizas 15.6 %, HHV 18.8 MJ/kg) describe gallinaza con cama; el catálogo (N 4.0 %, cenizas 32 %) no se
cambia. Ambas quedan pendientes.

**Datos crudos de Landázuri (carpeta de Drive del investigador, revisada el 2026-12-02):** BET, FTIR, propiedades
eléctricas y TGA (4 libros; rampa 25-900 °C, «controlled atmosphere» sin especificar, p. 4 del artículo). No permiten
el análisis próximo: sin saber si la atmósfera es inerte u oxidante, el residuo a 900 °C (cacao nativo 20.13 % en
`Cocoa150_210_TGA.xlsx`) puede ser carbono fijo + cenizas o solo cenizas, y no hay cambio de gas que separe ambos. Además,
la columna «Nativa» de `Cacoa210TGA.xlsx` es idéntica a la de banano (misma masa inicial, 10.205986 mg, y misma
curva): posible copia. No se usan.

**Tercer punto de calibración del HHV:** ninguno cumple (Oliveira: 4 h; Oumabady: no fiable; Landázuri y Tran: sin
HHV).

## 3. Gasificación

- No hay ningún par hidrochar frente a biomasa cruda con CGE en las cuatro fuentes; las revisiones no dan un rango de
  CGE para gasificación con aire. Chee et al. (2024) informa CGE 121.40 % y CCE 191.36 % (p. 8; el hidrochar es
  catalizador, definición en un SI no recibido): no utilizable. `CGE_0`, `c_ED_CGE` y `CGE_max` siguen pendientes.
- ER con aire: 0.21-0.48 (lecho fijo), 0.20-0.34 (fluidizado) (revisión de 2019, *Int J Hydrogen Energy* 44:25384,
  Tabla 4); óptimo 0.2-0.4 (Wang et al., *BioResources* 21(4), p. 12356). Coherente con `ER` = 0.3.
- Gas con aire: CO 13-18, H2 11-16, CH4 2-6, N2 45-60 % vol; 4-6 MJ/m³ (Wang et al., Tabla 1, p. 12355).

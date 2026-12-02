# Lote 14: eficiencia de gas frío (CGE) con aire en ocho artículos primarios

Textos recibidos el 2026-12-02, en Markdown convertido del PDF. Los DOI los localizó el bibliógrafo y se comprobaron
contra Crossref. Las cifras las extrajo el buscador, con número de línea del Markdown; las de Cerone et al. (2016),
Kulkarni et al. (2016) y González-Vázquez et al. (2018) se leyeron directamente. **Cambian `CGE_0` (estado),
`c_ED_CGE` y `CGE_max`.** El §2 recoge las correcciones de la revisión final.

## 1. Datos

Las CGE de las fuentes están en PCI (gas limpio y seco), salvo González-Vázquez (PCS). CIRCULA usa PCS
(E_syn = CGE · m_char · HHV_char). Para gas pobre con aire (10-15 % de H2) PCS/PCI del gas ≈ 1.06-1.08, y para la
biomasa seca ≈ 1.07-1.08 (almendra 19.5/18.1, Cerone y Zimbardi, 2018). Por eso la CGE en PCS difiere ≲ 2 % de la
CGE en PCI, y se usan las cifras sin convertir.

| Artículo | Reactor y agente | Alimentación | CGE |
|---|---|---|---|
| Cerone N., Zimbardi F. (2018), *Energies* 11:1280, doi:10.3390/en11051280 | Updraft piloto autotérmico, 20-30 kg/h | Cáscara de almendra y de avellana | **Aire solo (almendra, ER 0.24): 0.57 y 0.56**; aire + vapor 0.53-0.69; O2 + vapor 0.66-0.76 (Tabla 4). El 67 % que citaba la revisión de *Fluids* no aparece |
| Cerone N., Zimbardi F., Villone A., Strjiugas N., Kiyikci E. G. (2016), *Energy Fuels* 30:4034-4043, doi:10.1021/acs.energyfuels.6b00126 | Updraft piloto autotérmico, 20 kg/h | Eucalipto crudo (WE) y torrefactado (TE, 270 °C), abeto torrefactado (TS) | Calculadas de la Tabla 3 (gas × PCI / PCI de la alimentación; reproducen la potencia de planta publicada). **Aire solo: TS1 0.592.** Aire + vapor: **WE1 0.675 frente a TE1 0.670** (ED en PCI = 18.8/16.8 = 1.12), TS2-TS3 0.65-0.67. O2 + vapor 0.72-0.85. El resumen (0.85/0.67) y la conclusión (0.82/0.75) no coinciden entre sí |
| Kulkarni A., Baker R., Abdoulmomine N., Adhikari S., Bhavnani S. (2016), *Renew. Energy* 93:460-468, doi:10.1016/j.renene.2016.03.006 | Lecho fluidizado burbujeante de banco; O2 con N2 de fluidización | Pino crudo y torrefactado (HHV 23.6 MJ/kg) | Torrefactado: 0.735 (790 °C), 0.50-0.54 (935-1000 °C) (Tabla 3). **A 935 °C y ER 0.25: torrefactado 0.52 ± 0.13 frente a crudo 0.66 ± 0.03** (Tabla 5): la torrefacción baja la CGE (más char) |
| Carmo-Calado L. et al. (2023), *Hydrogen* 4:726-745, doi:10.3390/hydrogen4040046 | Downdraft piloto (20 kg/h) y lecho burbujeante (100 kg/h), aire | Pellets de orujo de oliva | **Downdraft: 0.668, 0.681 y 0.590** (700, 750 y 800 °C; ER 0.20-0.21; Tabla 2). Lecho burbujeante: 0.895-0.705 (Tabla 3): **no se usa**, porque su CGE supera la conversión de carbono (0.895 frente a 0.758 a 700 °C) |
| Ma Z., Ye J., Zhao C., Zhang Q. (2015), *BioResources* 10:2888-2902, doi:10.15376/biores.10.2.2888-2902 | Downdraft de banco (12 kWe), aire | Cascarilla de arroz (30 % de cenizas) | **Máximo 0.5085** a ER 0.211 |
| Carmona O. M., Vederza A., Morales R. A. D., Lenis Y. A. (2024), *Heliyon* 10:e34781, doi:10.1016/j.heliyon.2024.e34781 | TLUD (downdraft invertido) autotérmico, aire | Cascarilla de arroz (19.1 % de cenizas) | **~0.62** con el mayor caudal de aire (ER ~0.46); estacionario 0.32-0.65 (Tabla 3). El artículo no da la fórmula de la CGE |
| Guerrero J. et al. (2025), *Sustain. Chem. Clim. Action* 7:100150, doi:10.1016/j.scca.2025.100150 | Lecho fluidizado piloto (3 kg/h), con calentadores; aire y aire + vapor | Madera residual; hidrochar de **lodo de depuradora** (50 % de cenizas), no de la misma madera | **Madera, aire solo: 0.42-0.75 (máx. 0.747)**; con vapor 0.61-0.83. Hidrochar, aire solo: 0.36-0.58; con vapor 0.69-0.86 (Tabla 5). Sin condiciones de HTC |
| González-Vázquez M. P., García R., Gil M. V., Pevida C., Rubiera F. (2018), *Energy Convers. Manag.* 176:309-323, doi:10.1016/j.enconman.2018.09.020 | Lecho fluidizado burbujeante calentado eléctricamente (alotérmico), aire + vapor 70/30, 900 °C | 10 biomasas, entre ellas cáscara de cacao, y pino y castaño torrefactados | CGE en PCS 0.41-0.82; los valores por biomasa solo están en la Fig. 9d. Texto: el torrefactado da «ligeramente» más eficiencia que el crudo. Alotérmico: no comparable con CIRCULA |

## 2. Lectura y cambios

- **`CGE_0` = 0.60, sin cambio de valor; pasa a «literatura» con ±15 % (antes ±10 %, supuesto).** Con aire en
  gasificadores autotérmicos y biomasa sin pretratar, las CGE medidas son 0.51-0.69: cascarilla de arroz 0.51 y 0.62;
  almendra con aire solo 0.56-0.57; orujo 0.59-0.68; eucalipto con aire + vapor 0.675. El valor 0.60 ± 15 % cubre
  ese intervalo.
- **`c_ED_CGE`: 0.5 ± 50 % → 0.25 ± 100 % (intervalo 0-0.5); sigue indicativo.** Las dos comparaciones directas
  de material pretratado frente a su biomasa cruda no muestran ganancia:
  - Eucalipto torrefactado frente a crudo, con aire + vapor: 0.670 frente a 0.675 (Cerone et al., 2016).
  - Pino torrefactado frente a crudo, con O2 + N2: la torrefacción baja la CGE (Kulkarni et al., 2016).

  La única pendiente positiva medida es la de Zeng et al. (2021): hidrochar frente a crudo, con vapor y calor
  externo, entre 0.25 y 0.77. El intervalo va de 0 a 0.5 y se recorre entero en Monte Carlo. La moda (0.25) es un
  juicio: no hay ninguna comparación con aire entre un hidrochar y su biomasa cruda (tampoco en los seis textos del
  lote 15, `22_hidrochar_vs_crudo.md`). El hidrochar de Guerrero es de lodo de depuradora y la torrefacción es un
  pretratamiento seco, distinto de la HTC (que además lixivia cenizas). Por eso el parámetro queda «indicativo», no se
  fija en 0 y el pipeline lo sigue señalando.
- **`CGE_max`: 0.82 → 0.70 (literatura).** 0.82 es una cifra de O2 + vapor (Cerone et al., 2016: 0.72-0.85). En
  gasificadores autotérmicos con aire, lo máximo medido es 0.69 (Cerone y Zimbardi, 2018, aire + vapor), 0.681
  (Carmo-Calado et al., 2023, downdraft) y 0.675 (Cerone et al., 2016, aire + vapor). Los 0.747 (Guerrero et al.,
  2025) y 0.735 ± 0.115 (Kulkarni et al., 2016, O2 + N2) son de reactores con calor externo, igual que
  González-Vázquez, y quedan como sensibilidad. (En una primera versión de este lote el techo era 0.75; la revisión
  final lo bajó por esa incoherencia.) Con los valores centrales el techo no se alcanza: ED ≤ 1.31 en el dominio
  (Y ≥ 0.3), así que la CGE ≤ 0.60 + 0.25 · 0.31 = 0.68. Actúa solo en Monte Carlo.

## 3. Efecto en los resultados

En el ejemplo por defecto (`config_ejemplo.json`), el compromiso cambia así:

- LCC: 123.0 → 124.0 USD/h (+0.8 %; la unidad funcional del ejemplo es 1 h).
- GWP horario: 84.3 → 86.0 kg CO₂-eq/h (+2.0 %).
- Ecotoxicidad: 547 → 524 CTUe/h (−4.3 %).
- Frente de Pareto: 523 → 504 soluciones.

Con menos gas de síntesis hay menos vapor, así que hace falta más calor externo. Los tres casos de validación
cambian menos de 0.1 % y en los cuatro cierran los balances. La incertidumbre de Monte Carlo de la CGE se amplía.

## 4. Pendiente

Falta una comparación con aire entre un hidrochar y su biomasa cruda, en el mismo gasificador. Es lo único que
fijaría `c_ED_CGE`.

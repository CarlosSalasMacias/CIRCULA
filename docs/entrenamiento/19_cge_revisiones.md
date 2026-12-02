# Lote 12: eficiencia de gas frío (CGE) con aire en tres artículos de gasificación (sin cambios)

PDF recibidos el 2026-12-02 para respaldar `CGE_0` (0.60) y `CGE_max` (0.82), indicativos. Extracción con el buscador.
El de Zeng et al. (2021) era otra copia del ya usado para `c_ED_CGE` (`11_residuos_tropicales.md` §3).

| Artículo | Tipo | CGE que da | Uso |
|---|---|---|---|
| Sikarwar V. S., Zhao M., …, Fennell P. S. (2016), *Energy Environ. Sci.* 9:2939-2977, doi:10.1039/c6ee00935b | Revisión | Ninguna cifra de CGE; gas con aire 4-7 MJ/Nm³ (p. 2941, ref. Rapagnà et al., 2000) | Sin uso |
| Wang L., Zhou T., Hou B., Yang H., Hu N., Zhang M. (2025), *Fluids* 10:147, doi:10.3390/fluids10060147 | Revisión | Aire: 67 % (cáscara de almendra, lecho fijo piloto; Cerone et al.), 74.8 % (pellets de madera, lecho fluidizado, ER 0.27, CFD; Hwang et al., 2021); pino torrefactado 52.1 % a 935 °C (Kulkarni et al., 2016). Tabla 3: «eficiencia de gasificación» con aire 40-50 %, sin definir ni fuente | Índice de fuentes primarias |
| Wang J. et al. (2026), *Energies* 19:37, doi:10.3390/en19010037 | Simulación de equilibrio (Aspen Plus), O2/CO2/vapor, no aire | 0.92 → 0.62 con ER 0.15 → 0.37 en el lecho fluidizado; los propios autores advierten que son máximos teóricos y que los sistemas reales dan «típicamente 60-75 %» (sin cita) | Sin uso (no es aire ni medida) |

Lectura para CIRCULA (gasificación autotérmica con aire de hidrochar, ER 0.30):

- (Superado por el lote 14, `21_cge_aire.md`.) **`CGE_0` = 0.60** queda dentro de lo que citan las fuentes con aire (67 % medido con biomasa cruda en lecho fijo;
  60-75 % como intervalo práctico), en el extremo bajo: es conservador. Sigue indicativo porque ninguna de las tres es
  fuente primaria con CGE medida y aire.
- **`CGE_max` = 0.82** coincide con el extremo de gasificación con O2 y vapor (78-83 %, Frigo et al., citado en Fluids);
  con aire las cifras citadas no pasan de 75 %. Es un techo optimista para aire: candidato a revisar a la baja si una
  fuente primaria con aire lo confirma.
- No hay en estos artículos CGE con aire de hidrochar frente a biomasa cruda (lo que fija `CGE_0` y `c_ED_CGE`).

Fuentes primarias que convendría conseguir: Cerone et al. (gasificación con aire y aire-vapor de cáscara de almendra en
lecho fijo piloto; ref. 3 de la revisión de Fluids) y Kulkarni et al. (2016), *Renew. Energy* 93:460-468 (pino
torrefactado en lecho fluidizado burbujeante).

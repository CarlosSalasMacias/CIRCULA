# Extracción: Gómez et al. (2019) y Owsianiak et al. (2016)

Extracción del PDF por lectura de imágenes; las cifras de tablas y figuras están marcadas REVISAR hasta su contraste.

## Gómez et al. (2019). Modeling and simulation of a continuous biomass hydrothermal carbonization process. *Chemical Engineering Communications*. https://doi.org/10.1080/00986445.2019.1621858

- Modelo de estado estacionario en UniSim Design (base de Leiva-González et al., 2025), con conversiones fraccionales fijas (Tabla 2, p. 10): ácido láctico 4 %, acético 8 %, fórmico y levulínico 1 %, H2 5 %, CH4 2 %, HMF y furfural 95 %, hidrochar 90 %. Los autores advierten que no evalúa los efectos de la temperatura, el tiempo ni el caudal (p. 17).
- Escenario: 300 kg/h de biomasa húmeda, 350 kg/h de agua de reposición, relación biomasa/agua 0.86 (p. 8); 27–28 bar; hidrólisis a 170 °C y reactores R-101 a R-103 a 220 °C (p. 8–9); cuatro reactores de 2.5 m3 (p. 9); purga de 300 kg/h (p. 13). Sin tiempo de residencia.
- No reporta el análisis próximo, el elemental ni el HHV de la biomasa cruda (solo valores sueltos de HTC-BM6: C 69.51 %, O 20.93 %; p. 14–15).
- Tabla 3 (p. 13, REVISAR): carbono en gas, líquido y sólido (%) de 14 biomasas y mezclas; sólido entre 82.7 y 93.5 %.
- Tabla 4 (p. 14, REVISAR): hidrochar (kg/h), C, O, H, HHV y rendimiento energético simulados. Ejemplo HTC-BM1 (aserrín de Pinus radiata): 191.22 kg/h, C 62.16 %, HHV 22.28 MJ/kg, rendimiento energético 74.67 %.
- Validación frente a ensayos en batch (Carrasco, 2018, tesis): ΔHY = |HY_batch − HY_sim| / HY_batch de 0.5 a 99.6 % (p. 11–12). HY_sim varía entre 68.6 y 84.0 %; los rendimientos en batch, leídos de la Fig. 3 (REVISAR), son ≈ 67, 44, 50, 60, 43 y 42 % para BM1–BM6.
- No reporta la demanda de energía, la humedad de la torta ni la DQO del agua de proceso.

## Owsianiak et al. (2016). Environmental performance of hydrothermal carbonization of four wet biomass waste streams at industry-relevant scales. *ACS Sustainable Chemistry & Engineering*. https://doi.org/10.1021/acssuschemeng.6b01732

- Residuos: residuos de poda, residuos de alimentos (cáscara de naranja, 84 % de humedad), FORSU y digestato. Planta de Ingelia (Valencia), escalas piloto y completa.
- La caracterización, los inventarios, los parámetros de proceso (Tabla S3) y los resultados (Tablas S39–S47) están en el material suplementario, que NO está en el PDF disponible.
- ACV: unidad funcional = 1 MJ de calor de una estufa doméstica de 5–15 kW; ILCD 2011 Midpoint+ v1.05; ecoinvent 3.1; SimaPro 8.0.4.30; Monte Carlo con 1000 iteraciones; expansión del sistema (créditos por carbón, compostaje evitado y fertilizantes).
- Texto (p. 17): −0.54 kg CO2-eq por kg de residuo de poda húmedo (HTC en España, hidrochar en lugar de briquetas de carbón).
- Etapas críticas, cualitativas: cenizas, agua de proceso usada como fertilizante (P, eutrofización), electricidad de bombeo en residuos con > 80 % de agua, y emisiones de la estufa.

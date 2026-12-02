# Extracción: costos, logística y gasificación

Lectura de las páginas como imagen; las cifras de tablas y figuras están marcadas REVISAR hasta su contraste.

## Golecha, R., & Gan, J. (2016). Biomass transport cost from field to conversion facility when biomass yield density and road network vary with transport radius. *Applied Energy, 164*, 321–331. https://doi.org/10.1016/j.apenergy.2015.11.070
- Costo total: TTC = n·FC + DD (Ec. 14, p. 324). El costo fijo FC (carga y descarga) es de 4.29 USD/t (Tabla 2, p. 325, ref. Jenkins & Sutherland, 2014).
- Costo variable: β = 0.20 USD/t·km (Tabla 2, ref. Gan & Smith, 2011). Tortuosidad de la red cerca de la planta τ0 = 1.35, que disminuye con el radio (τ_r = τ0 − C2·r, C2 = 0.001).
- Costo variable medio ponderado: VTC = 1.33·τ0·β·R·(1 − ρR)/(1 − δR) (Ec. 23, p. 326). El 1.33·R equivale a ida y vuelta (2 × 2R/3, la distancia media en un círculo de radio R).
- Tabla 1 (p. 325, REVISAR): para una planta de 1000 kt/año, el VTC es 9.0 USD/t con el modelo convencional y 10.3–11.3 USD/t con su modelo.
- No reporta el año de los USD, las emisiones, la carga por viaje ni la velocidad.
- **Uso en CIRCULA:** el costo de transporte por t = FC + β·τ·d_media·2 (ida y vuelta) en lugar de β·d. Leiva-González (2025) usa 4.29 + 0.20 × 300 sin tortuosidad ni retorno.

## Wang, B., Gebreslassie, B. H., & You, F. (2013). Sustainable design and synthesis of hydrocarbon biorefinery via gasification pathway... *Computers & Chemical Engineering, 52*, 55–76. https://doi.org/10.1016/j.compchemeng.2012.12.008
- Escalado: CC = CC_b·(F/F_b)^sf y actualización por CEPCI (Ecs. 124–125, p. 69). Los valores base vienen de Swanson et al. (2010) y no figuran en el texto.
- Mantenimiento ≈ 7 % del costo total del proyecto (p. 74). Vida útil de 20 años (Fig. 10).
- Reparto del costo a 20 años (Fig. 10, p. 74, REVISAR): materia prima 47 %, capital 33 %, catalizador 11 %, mantenimiento 7 %, vapor 2 %. Costo operativo anual (Fig. 11): materia prima 70 %, catalizador 17 %, mantenimiento 10 %, vapor 3 %.
- Gasificación HT: 1300 °C, 28 bar, O2/biomasa 0.35. LT: 870 °C, O2/biomasa 0.26 (p. 59). No reporta la CGE ni el ER.
- Frente de Pareto por ε-constraint (20 puntos): GWP de 112 a 1767 kt CO2-eq/año; VPN de 0 a 810 M USD (p. 72–73).
- **Uso en CIRCULA:** la verificación del reparto relativo CAPEX/materia prima/O&M es solo cualitativa, porque es una biorrefinería FT y no HTC.

## Taskhiri, M. S., Jeswani, H., Geldermann, J., & Azapagic, A. (2019). Optimising cascaded utilisation of wood resources considering economic and environmental aspects. *Computers & Chemical Engineering, 124*, 302–316. https://doi.org/10.1016/j.compchemeng.2019.01.004
- MILP biobjetivo (costo y GWP) con ε-constraint; sin criterio formal de compromiso (p. 306–307, 314).
- Tabla 7 (p. 309, REVISAR):
  - Electricidad 0.084 EUR/kWh y 0.53 kg CO2-eq/kWh (Alemania).
  - Gas natural 0.067 kg CO2-eq/MJ.
  - Diésel 0.086 kg CO2-eq/MJ.
  - Camión: 7 EUR/t hasta 50 km y 15.79 EUR/t entre 50 y 150 km, con 0.13 kg CO2-eq/t·km.
  - Tren: 0.04 kg CO2-eq/t·km.

## Pandey, B., Prajapati, Y. K., & Sheth, P. N. (2019). Recent progress in thermochemical techniques to produce hydrogen gas from biomass: A state of the art review. *International Journal of Hydrogen Energy, 44*, 25384–25415. https://doi.org/10.1016/j.ijhydene.2019.08.031
- ER de la gasificación con aire de biomasa lignocelulósica: 0.20–0.34; con pellets de madera: 0.21–0.48 (Tabla 4, p. 25393, REVISAR).
- Con ER < 0.30 la combustión es incompleta; con ER > 0.40 el gas tiene pocos alquitranes (p. 25394).
- Temperatura con aire: > 700 °C (600–1100 °C según el estudio).
- H2 en el gas con aire: ~24–35 % vol (p. 25392; Tabla 4).
- Alquitranes: 0.5–100 g/m3.
- No reporta la CGE ni la eficiencia de calderas.
- **Uso en CIRCULA:** el rango de ER por defecto (0.30) es coherente; la CGE sigue viniendo de Gunarathne et al. (2014).

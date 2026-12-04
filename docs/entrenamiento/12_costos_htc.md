# Lote de catálogo 5: costos de plantas HTC (Medina-Martos 2020, Conversano 2026), Wang 2013 y Golecha y Gan 2016

PDF recibidos el 2026-12-02. Extracción con el buscador (cifras literales y verificación visual de las tablas citadas).

## 1. Fuentes

- Medina-Martos E., Istrate I.-R., Villamil J. A., Gálvez-Martos J.-L., Dufour J., Mohedano A. F. (2020).
  Techno-economic and life cycle assessment of an integrated hydrothermal carbonization system for sewage sludge.
  *J. Clean. Prod.* 277:122930. doi:10.1016/j.jclepro.2020.122930. Lodo de EDAR, 7500 t/año b.s., 208 °C, 1 h, sin
  agua añadida (85 % de humedad); EUR de febrero de 2019 (CEPCI 617.0); estimación clase 4 (±30 %); vida útil 20 años.
- Conversano A., Faccini P., Ozgen S., Zatti M., Viganò F. (2026). Partial vs total hydrothermal carbonization:
  process design, energy analysis and economic assessment for flexible sewage sludge treatment. *Biomass Bioenergy*
  209:108904. doi:10.1016/j.biombioe.2025.108904. Lodo de EDAR, 10 kt/año b.h. (23 % de sólidos), 7000 h/año, 210 °C,
  35 min; USD de 2023 (CEPCI 797.9); método de Ulrich y cotizaciones; CCR del EPRI.
- Wang B., Gebreslassie B. H., You F. (2013), *Comput. Chem. Eng.* 52:55-76, doi:10.1016/j.compchemeng.2012.12.008, y
  Golecha R., Gan J. (2016), *Appl. Energy* 164:321-331, doi:10.1016/j.apenergy.2015.11.070: ya usados (reparto del LCC
  y transporte). Wang da el CAPEX solo en forma simbólica (Ec. 124-126, p. 69; valores en Swanson et al., 2010, y en
  un material suplementario no recibido); Golecha y Gan no tienen costos de planta. Sin cambios.

Las dos plantas HTC procesan 7.5-10 kt/año, la misma escala que la referencia de CIRCULA (1000 kg/h × 7920 h =
7.9 kt/año b.h.).

## 2. Cambios en el catálogo

| Parámetro | Antes | Ahora | Fuente | Estado |
|---|---|---|---|---|
| `maintenance_frac` | 0.03 («verificado» con solo `MODELO.md` §8) | **0.05** (±20 %) | Medina-Martos, Tabla 3 (p. 6): mantenimiento 5 % del ISBL; Conversano, Tabla 5 (p. 6): O&M 5 % del TPC | literatura |

Efecto: el LCC del ejemplo por defecto pasa de 168.4 a 179.2 USD/t de residuo seco (+6.4 %; `docs/VALIDACION.md` §3);
los casos de validación de energía y balances no cambian. El 0.03 anterior figuraba como verificado sin fuente externa.

## 3. Contrastes que no cambian el catálogo

| Parámetro de CIRCULA | Valor | Literatura | Lectura |
|---|---|---|---|
| `capex_exp` | 0.6 | Conversano, Tabla 6 (p. 7): combustor de lecho fluidizado, 229.19 k$ a 96 kWth y 601.43 k$ a 480 kWth (cotizaciones) → exponente ln(601.43/229.19)/ln(5) = 0.60 | Coherente |
| `capex_gasifier_USD` × `install_factor` | 300 k$ a 500 kWth × 2.0 = 586 k$ instalado a 480 kWth | Conversano: 601 k$ (costo «overnight» de módulo, 480 kWth) | Mismo orden; el alcance difiere (combustor de lecho fluidizado frente a gasificador + caldera): sigue indicativo |
| `discount_rate`, `lifetime_y` | 8 %, 15 años → CRF 11.7 % | Conversano: CCR del EPRI 15 % (12 % vida larga, 18 % vida corta o riesgo alto); Medina-Martos: 20 años | CRF en el extremo bajo del intervalo del EPRI (el CCR incluye además impuestos y seguros); siguen indicativos |
| `labor_USD_y` (desde la 0.4: `labor_workers` × `labor_USD_worker_y` = 3 × 20 000) | 60 000 USD/año | Conversano: 50 k€/año (≈ 54 kUSD de 2023) + 9 k€ de gestión; Medina-Martos: 11.5 €/t de lodo húmedo de mano de obra operativa (≈ 0.58 M€/año, integrada en una EDAR) | Las dos fuentes difieren un orden de magnitud; sigue indicativo |
| `ash_disposal_USD_t` | 25 USD/t | Conversano: 150 €/t de ceniza de lodo (Italia) | Ceniza de lodo de EDAR con metales, no comparable con la de residuos agrícolas; sigue indicativo |
| `cp_w`, `cp_b` | 4.25, 1.5 kJ/kg·K | Conversano, Tabla 1 (p. 3): 4.186 (líquido) y 2.092 (sólidos del lodo) | 4.25 es la media del agua entre 25 y 250 °C (4.186 es el valor a 25 °C); el 2.092 es de sólidos de lodo con 40 % de cenizas. Sin cambio |
| `eta_b` | 0.85 | Conversano: combustor 71 % con hidrochar de lodo (LHV 8.7 MJ/kg b.s.) | Combustible muy distinto (40 % de cenizas); sin cambio |

## 4. Datos útiles para más adelante

- Reactivos de gases de combustión (Conversano, Tabla 5): bicarbonato 500 €/t (9 kg/t de lodo; 6-12), carbón activo
  inyectado 2 k€/t (1 kg/t; 0.5-3). CIRCULA no modela hoy la limpieza ácida de humos.
- Electricidad del separador de sólidos: 60 kWh por t de sólido de alimentación (Medina-Martos, Tabla 2, p. 4).
- Precio del hidrochar 103.08 €/t (Medina-Martos, Tabla 3) y emisiones de su combustión en estufa (Sec. 2.4.2.2, p. 6).
- REVISAR de la extracción: el total «overnight» de la Tabla 6 de Conversano (1.47 / 1.77 M$) no coincide con la suma
  de filas (1.248 / 1.496 M$); el factor de Lang de Medina-Martos (Tabla 3) está vacío.

## 5. Factor de instalación (`install_factor`: 2.0 → 3.1)

El 2.0 anterior se citaba a Peters et al. (2003) como indicativo, pero ese libro no da un factor tan bajo para pasar
del equipo entregado al capital fijo:

| Fuente | Plantas de sólidos | Sólido-fluido | Fluidos |
|---|---|---|---|
| Towler y Sinnott (2022), cap. 7, factor de Lang | 3.1 | 3.63 | 4.74 |
| Peters et al. (2003), Tabla 6-9 (capital fijo / equipo entregado) | 3.97 | 4.28 | 5.04 |
| Peters et al. (2003), Tabla 6-10 (Lang revisado) | 4.0 | 4.3 | 5.0 |

Se adopta 3.1, el valor más bajo de los publicados para plantas de sólidos, porque CIRCULA no añade aparte ingeniería,
contingencia ni obra civil y la planta procesa una suspensión de sólidos. El rango del Monte Carlo (±20 %, 2.5-3.7)
cubre la diferencia con el 3.63 de las plantas mixtas.

Contraste del total, en el compromiso del caso de la cáscara de cacao en Ecuador (1 000 kg/h secos):

| Partida | CIRCULA con 2.0 | CIRCULA con 3.1 | Literatura |
|---|---|---|---|
| HTC sin efluentes (reactor, intercambiador, filtro y secador) | 1.2-1.3 M USD | 1.9-2.0 M USD | Lucian y Fiori (2017): 1.77 M€ de inversión total con un reactor de 8 m³ (CIRCULA: 6.9-8.0 m³); el tratamiento del agua figura como costo de operación |
| Gasificador y caldera (3.4-4.1 MWth) | 1.9-2.1 M USD | 3.0-3.3 M USD | Porcu et al. (2019): 9.86 M€ para la sección de gasificación de 5.23 MWth de gas, con obra civil y diseño |

Con 2.0 el HTC queda por debajo de la planta de Lucian y Fiori, de reactor parecido, y con 3.1 queda en su orden. El
gasificador sigue por debajo de Porcu et al. (2019) también con 3.1, así que el cambio no sobrestima el capital. Las
cifras de Lucian y Fiori y de Porcu et al. son de 2017 y 2018 en euros, sin actualizar.

Efecto en el caso de la cáscara de cacao en Ecuador: LCC del compromiso 351.7 → 407 USD/t seca y de la gasificación
directa 471 → 520 USD/t seca; la humedad de cruce del LCC pasa de 79.6 a 79.9 %.

Los costos de referencia de cada equipo (`capex_*_USD`) siguen indicativos: el siguiente paso es sustituirlos por
correlaciones con fuente (Towler y Sinnott, 2022, cap. 7: filtro prensa, intercambiador, recipiente a presión,
secador rotatorio).

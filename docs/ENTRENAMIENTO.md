# Entrenamiento y validación de CIRCULA

CIRCULA se calibra y se verifica con 12 estudios publicados. Las extracciones de datos, con su página y el estado
REVISAR, están en `docs/entrenamiento/`. Este documento recoge las decisiones; `docs/VALIDACION.md` (generado por
los tests de verificación) recoge los resultados.

**Dominio:** residuos agropecuarios, HTC entre 180 y 250 °C y entre 30 y 60 min (rangos por defecto de CIRCULA).
Los datos fuera de ese dominio solo se usan como anclaje, y se declara.

## 1. Papel de cada estudio

| Estudio | Uso | Motivo |
|---|---|---|
| Leiva-González et al. (2025) | **Caso del selector**: ACV + LCCA de HTC + gasificación (Chile) | Ruta idéntica a la de CIRCULA |
| Urbanowska et al. (2020) | **Caso del selector**: validación del proceso y del efluente (digestato agrícola, 200 °C) | Caracterización completa y medida del sólido, el hidrochar y el agua de proceso, dentro del dominio |
| Benavente et al. (2017) | **Caso del selector**: energía por kg, HHV del hidrochar y etapas críticas del ACV (residuo de almazara, 225 °C y 2 h, España), con la caracterización real del TPOMW del material suplementario (SI-1) | Residuo agroindustrial; el HHV del hidrochar a 200/225/250 °C (SI-2) entra en las métricas independientes de d₁ |
| Mendecka et al. (2020) | Entrenamiento: densificación energética y rendimiento (ancla a 260 °C); energía por kg; ranking de etapas | Datos completos, pero a 260–305 °C |
| Lombardi et al. (2023) | Entrenamiento: tendencia del rendimiento sólido frente a T y t (18 condiciones de la Tabla S7); calor y electricidad por t; energía de la ósmosis inversa | Fracción de residuos municipales (no agropecuaria; ~60 % papel y plástico); solo tendencia |
| Yin et al. (2023) | Entrenamiento: ranking cualitativo de etapas | Escala de laboratorio, sin caracterización |
| Corvalán et al. (2021) | Entrenamiento: composición del agua de proceso (ácido acético y fenol) y HTC frente a gasificación | Residuos urbanos; solo ReCiPe endpoint |
| Gómez et al. (2019) | Entrenamiento: modelo base de Leiva-González; HHV y rendimiento a 220 °C | Sin la caracterización de las biomasas de entrada ni el tiempo de residencia |
| Owsianiak et al. (2016) | Verificación 1: **comprobación de banda parcial** (rendimiento másico y HHV de pellets de poda y digestato; comida y FORSU como urbanos) | El SI (Tabla S3) no da H, O, VM, FC ni HHV de entrada, tiempo ni sólidos: no se compara punto a punto y no entra en el MAPE |
| Golecha & Gan (2016) | Entrenamiento: modelo de costo de transporte (tortuosidad, ida y vuelta, costo fijo) | Sus valores (4.29 USD/t y 0.20 USD/t·km) coinciden con los de Leiva-González, que cita la ref. [2] |
| Wang et al. (2013) | Verificación cualitativa del reparto de costos | Biorrefinería FT, no HTC |
| Taskhiri et al. (2019) | Factores de transporte (0.13 kg CO2-eq/t·km) y de gas natural (0.067 kg CO2-eq/MJ) | Fuente secundaria (ecoinvent) |
| Pandey et al. (2019) | Rango de ER de la gasificación con aire (0.20–0.34) | Revisión |

## 2. Ajustes de parámetros con evidencia

1. **Densificación energética (d1).** ED = 1 + d1·(1 − Y_daf)^d2. Con d1 = 0.9, el modelo da ED = 1.40 frente a 1.197
   medido por Urbanowska (200 °C, 270 min) y 1.50 frente a 1.274 de Mendecka (260 °C, 180 min). Los dos estudios,
   por separado, dan d1 ≈ 0.44 y 0.50. **Nuevo valor: d1 = 0.47**. Validación cruzada con n = 2 (cada estudio predicho con el d1 del otro): +2.2 % y −2.5 % en
   la ED daf con la que se determinó d1 (+2.0 % y −3.3 % en ED_db, base seca, que es la de los HHV publicados). **d1 está
   determinado con 2 puntos, uno de ellos fuera del dominio (260 °C, 180 min; log R0 ≈ 7.0)**, así que la validación
   cruzada no equivale a una validación independiente. Hay que comprobar que la comprobación de coherencia energética del
   líquido siga pasando.
   
   **Intento de formulación con techo (no adoptada).** Se probó sustituir ED = 1 + d₁(1 − Y_daf)^d₂ (que no depende del HHV del residuo y sobrestima el HHV del hidrochar en residuos de HHV de entrada alto) por una forma con techo: HHV_char,daf = HHV_feed,daf + (HHV_max,daf − HHV_feed,daf)·(1 − exp(−a·(1 − Y_daf))), ED = HHV_char,daf / HHV_feed,daf (monótona, ED = 1 con Y = 1, nunca supera HHV_max). **HHV_max,daf = 32.6 MJ/kg** (14 000 Btu/lb: límite inferior del carbón bituminoso alto en volátiles A de ASTM D388, base húmeda libre de materia mineral; el umbral de 14 000 Btu/lb se confirmó en una búsqueda, la tabla completa no se pudo abrir: estado `literature`, `verified` falso, ±10 % en Monte Carlo), fijado a priori y no ajustado a los datos de validación. `a` se calibró SOLO con Urbanowska (2020) y Mendecka (2020), como promedio de los `a` que reproducen cada estudio (0.937 y 1.557; **a = 1.247**), con validación cruzada dejando uno fuera y evaluación sin reajuste de las métricas independientes. Se probó también la variante con el exponente d₂ = 1.2 en (1 − Y)^k (a = 1.396). **Regla de decisión (fijada antes de medir):** adoptar solo si mejora el MAPE de las métricas independientes sin empeorar más de ~2 puntos el de la validación cruzada ni romper los balances.

   | Métrica | Modelo actual (d₁ = 0.47, d₂ = 1.2) | Con techo (k = 1; a = 1.247) | Con techo (k = 1.2; a = 1.396) |
   |---|---|---|---|
   | MAPE de calibración (ED_db en la muestra, n = 2) | 1.5 % (+0.9, −2.1) | 3.7 % (+3.7, −3.6) | 3.4 % (+3.4, −3.5) |
   | **MAPE de validación cruzada (ED_db, n = 2)** | **2.6 %** (+2.0, −3.3) | **7.0 %** (+7.1, −7.0) | **6.6 %** (+6.5, −6.6) |
   | **MAPE de las métricas independientes (n = 5)** | **8.6 %** | **5.1 %** | **5.0 %** |
   | MAPE independientes sin Benavente (n = 2) | 3.4 % | 3.4 % | 3.4 % |
   | MAPE del HHV de Benavente (n = 3; conversión con cenizas publicadas) | 12.1 % | 6.2 % | 6.1 % |
   | HHV de Benavente 200 / 225 / 250 °C, error | +18.7 / +12.8 / +4.9 % | +10.2 / +3.0 / −5.4 % | +9.9 / +2.9 / −5.4 % |
   | HHV directo de Benavente (con cenizas de CIRCULA; publicado 25.54 / 27.87 / 30.63) | 29.69 / 30.24 / 30.60 | 27.57 / 27.61 / 27.60 | 27.50 / 27.59 / 27.61 |
   | MAPE de la tendencia de Lombardi (n = 16) | 7.3 % | 7.3 % | 7.3 % |
   | Banda de Owsianiak, HHV de pellets dentro (H = 6 % / H 5.5-6.5 %), 4 residuos | 0 de 4 / 1 de 4 | 2 de 4 / 3 de 4 | 3 de 4 / 3 de 4 |

   Casos y ejemplo (modelo actual → techo con k = 1; cifras con el catálogo vigente al hacer el experimento, antes de los lotes de catálogo 2-4). **Ejemplo por defecto** (`config_ejemplo.json`): LCC del compromiso 119.3 → 111.7 USD/t, GWP horario 84.9 → 67.3, ecotoxicidad 538.6 → 443.9, rendimiento energético 0.788 → 0.843, soluciones del frente de Pareto 684 → 782, temperatura del compromiso 180 °C en ambos. `leiva2025`: LCC 204.9 → 197.6, GWP 462.7 → 446.0, EY 0.721 → 0.776, frente 90 → 132. `urbanowska2020`: HHV del hidrochar 23.84 → 24.51 (publicado 23.63; razón 1.01 → 1.04), LCC 837.0 → 838.6, EY 0.592 → 0.608. `benavente2017`: HHV a 225 °C 30.24 → 27.61 (publicado 27.87; razón 1.09 → 0.99), LCC 66.7 → 65.7, GWP 104.0 → 103.8, EY 0.562 → 0.513. Los balances cierran en los cuatro. En los 9 residuos del catálogo y todo el dominio (500 puntos aleatorios + 64 vértices por residuo) la coherencia del HHV del líquido, los elementos del líquido, HHV_liq y EY no tienen violaciones, el cierre elemental es < 3e-14 %, ED queda en 1.07-1.40 y el HHV daf máximo del hidrochar es 29.5 MJ/kg (< 32.6; C_c ≤ C_char_max por construcción).

   **Decisión: NO se adopta; el modelo queda como está.** Mejora las métricas independientes (8.6 → 5.1 %, sobre todo el HHV de Benavente) y no rompe balances, pero **empeora la validación cruzada 4.4 puntos (2.6 → 7.0 %), por encima de los ~2 permitidos**. La causa: con la forma saturante los dos puntos de calibración piden valores muy distintos de `a` (0.94 frente a 1.56; cociente 1.66, frente a 1.14 de d₁ del modelo actual), porque Mendecka (260 °C, fuera del dominio) tiene una densificación mayor a un rendimiento solo algo menor, algo que una curva cóncava con techo no reproduce con un único `a`. El resultado es robusto al techo elegido (HHV_max = 30 → a = 2.10, VC 8.2 %, independientes 4.7 %; HHV_max = 35 → a = 0.93, VC 6.4 %, independientes 5.3 %), y la ganancia en independientes se apoya en un solo residuo (Benavente, n = 3) con la reserva HHV/LHV. Una reevaluación necesitaría un tercer punto de calibración dentro del dominio (HHV de entrada y de hidrochar a 180-250 °C y 30-60 min). Reproducible con `python docs/entrenamiento/experimento_ed_techo.py` (no modifica el modelo).
   **Reevaluación con un tercer punto en el dominio (Missaoui et al., 2017; 215 °C, 30 min, 1:6).** El d₁ que reproduce Missaoui es 0.483, entre Urbanowska (0.441) y Mendecka (0.499); el d₁ = 0.47 (calibrado sin él) lo predice con −0.4 % en la ED daf (−0.2 % en ED_db), de modo que Missaoui es **validación fuera de muestra** y d₁ no se recalibra (la media de los tres, 0.474, difiere 0.9 % de 0.47). Su HHV del hidrochar en las 10 condiciones del dominio (30-60 min, 180-250 °C) da un MAPE de 2.3 % (cumple; el error crece a baja temperatura, hasta +5.3 % a 180 °C). El rendimiento másico queda **subestimado** (MAPE 19.4 %, sesgo −11.8 %; el DOP tiene 18.6 % de extractivos que quedan en el sólido): informativo, y `y0`, `y_inf` y `k_y` siguen indicativos. Con el techo, el parámetro `a` que reproduce cada estudio es 0.937 / 1.557 / 1.345; la validación cruzada dejando uno fuera con n = 3 (ED daf) da 1.3 % para el modelo actual y 3.7 % para el techo (+2.4 puntos, por encima de los ~2 permitidos): **sigue sin adoptarse**. Datos y páginas en [entrenamiento/10_missaoui_2017.md](entrenamiento/10_missaoui_2017.md); cifras en VALIDACION.md §1.5.
   **Recalibración del rendimiento (lote 13; no adoptada).** Vallejo et al. (2020) y Missaoui dan ~12 puntos más de rendimiento seco que CIRCULA con la misma pendiente frente a logR0. Se probó ajustar `y0` e `y_inf` (a Missaoui + Mendecka, o a la regresión de Vallejo) con `d₁` recalibrado; regla fijada antes de medir. Ninguno la cumple: el Y_db de Mendecka pasa de −6 % a +20-24 %, las métricas independientes de 8.6 a 11-12 % y la cascarilla de arroz queda infactible en el 76-77 % del dominio (el líquido ya no puede contener la energía restante). `y0`, `y_inf` y `k_y` siguen indicativos. Detalle en [entrenamiento/20_regresiones_htc.md](entrenamiento/20_regresiones_htc.md) §4; reproducible con `python docs/entrenamiento/experimento_rendimiento.py`.
   **Rendimiento del cacao y del café (lote 16; sin cambios).** Con la misma curva, CIRCULA acierta el pergamino de café (Mendoza Martinez et al., 2021; error medio 3.2 puntos), queda 4-12 puntos bajo en la madera de café y 16-31 puntos bajo en la cáscara de cacao (Peneyra et al., 2025). Peneyra no se usa para calibrar: sus ensayos duran 6-12 h (fuera del dominio de 30-60 min), su caracterización del crudo coincide con la de Syamsiro et al. (2012), en base tal como se recibe, y tiene incoherencias internas. Detalle en [entrenamiento/27_rendimiento_cacao_cafe.md](entrenamiento/27_rendimiento_cacao_cafe.md).
   **y∞ propio del cacao (lote 17).** Landázuri et al. (2023; CCN-51 de Ecuador, 210 °C) y Susanti et al. (2022; 200-225 °C) confirman que la curva general queda 16-19 puntos bajo en la cáscara de mazorca de cacao. El residuo puede traer su propio y∞; el del cacao, ajustado a esos tres puntos, es 0.57 (0.47-0.67 según la retención de cenizas). Detalle en [entrenamiento/27_rendimiento_cacao_cafe.md](entrenamiento/27_rendimiento_cacao_cafe.md) §4.

2. **Especiación de los orgánicos del efluente.** Los compuestos medidos (Urbanowska: ácido acético 0.65 g/L,
   fenoles 0.035 g/L, sin furanos; Corvalán: ácido acético 29.07 kg/t, fenol 1.95 kg/t) muestran que dominan los
   ácidos y que los fenólicos son ~5–6 %. **Nuevo valor: ácidos 0.90, furanos 0.05, fenólicos 0.05**, con ±100 %
   en los furanos y ±50 % en los fenólicos dentro de Monte Carlo. Estado `literature` (informado por datos), **no
   `calibrated`**: no hay un ajuste. Limitación: los compuestos identificados son solo ≈ 4–8 % de la DQO (> 90 % no
   identificada) y la hidroxiacetona y el 3-piridinol (38 % de lo cuantificado por Urbanowska) no entran en la especiación. El
   supuesto de Mendecka (solo fenol y furfural) queda como escenario pesimista documentado.
3. **Transporte (Golecha & Gan, 2016).** Costo = FC + β·τ·d·k_rt, con FC = 4.29 USD/t, β = 0.20 USD/t·km, tortuosidad
   τ = 1.35 y k_rt = 2 (ida y vuelta: β se aplica a los km recorridos); d es la distancia de entrada EN LÍNEA RECTA y τ la convierte en distancia por carretera. Las emisiones usan t·km de ida (τ·d),
   porque los factores de t·km de las bases de datos ya incluyen el retorno vacío. El caso Leiva-González usa
   τ = 1 y k_rt = 1, que reproduce sus 4.29 + 0.20 × 300 = 64.29 USD/t.
4. **Factores de segundo plano.** Camión: calculado con USLCI y TRACI 2.1, 0.0875 kg CO2-eq/t·km
   (docs/entrenamiento/28_camion_uslci.md); los 0.13 de Taskhiri et al. (2019, Tabla 7) quedan como contraste. Gas natural: calculado con AP-42 §1.4 (combustión) y
   NETL (Khutal et al., 2024; cadena de suministro), 0.060 kg CO2-eq/MJ en PCS; los 0.067 de Taskhiri quedan como
   contraste.
5. **Tratamiento del efluente.** La ósmosis inversa en tres etapas consume ≈ 0.33 kWh/kg de DQO separada (Lombardi,
   cálculo propio), pero solo concentra la DQO y el retenido sigue necesitando gestión. La ultrafiltración sola
   elimina el 25–30 % (Urbanowska). **Se mantiene e_tr = 1.2 kWh/kg** (destrucción de DQO), con una incertidumbre
   del ±70 % que abarca el valor de la ósmosis inversa. Se documenta que η_tr > 0.3 exige tratamiento avanzado.
   **Referencias nuevas del tratamiento avanzado (sin cambiar e_tr):** Lombardi (SI, Tabla S15, pp. 19-20) da la electricidad de la
   ósmosis inversa en tres etapas, 19.4-19.7 + 17.9 + 6.0 kWh/t de USF más 1.6 del filtro de cartucho (≈ 45 kWh/t de USF, 220 °C,
   1-8 h); Owsianiak (SI, Tabla S3) da 1.2 kWh/m³ para su membrana de ósmosis inversa de 18 m³/d (solo la presión hidrostática). Son
   referencias de orden de magnitud: las unidades (por t de residuo y por m³) y los alcances difieren de e_tr (por kg de DQO), y ninguna
   da la DQO tratada, así que no hay evidencia sólida para modificar e_tr.
6. **Humedad de la torta.** El modelo (0.510) coincide con Urbanowska (0.513). Sin cambio.

Nota aparte, sin relación con los ajustes del proceso: la red de Ecuador continental tiene AP, EP, smog y PM «calculados con datos publicados» (estado nuevo, entre «verificado» e «indicativo»); método y límites en [entrenamiento/26_red_ecuador_traci.md](entrenamiento/26_red_ecuador_traci.md). Las redes de Chile, Colombia y Perú tienen el mismo estado en AP, EP, smog, PM, ODP y ecotoxicidad, con un método híbrido (RETC en Chile; U.S. Electricity Baseline por tecnología ponderada con el mix oficial donde no hay dato nacional): [entrenamiento/30_red_cl_co_pe.md](entrenamiento/30_red_cl_co_pe.md). ODP y ecotoxicidad de Ecuador continental y Galápagos, con el mismo método: [entrenamiento/31_red_ecuador_odp_ecotox.md](entrenamiento/31_red_ecuador_odp_ecotox.md).

## 3. Las cuatro verificaciones

1. **Balances de masa y energía (meta: MAPE < 10 %).** Se informan POR SEPARADO: (i) la validación cruzada de la ED
   (n = 2: cada estudio con el d1 del otro, ED_db frente al cociente de HHV en base seca) y (ii) las métricas
   independientes de d1 (rendimiento másico Y_db de Mendecka, a 260 °C, y humedad de la torta de Urbanowska). El
   rendimiento energético EY = Y·ED se quita del MAPE (doble conteo de Y y ED). Con Gómez (2019) no se puede hacer: falta la caracterización de entrada y los datos están en la tesis de Carrasco (2018).
   **Ampliaciones con el material suplementario:** (a) el HHV del hidrochar de Benavente (SI-2; 200/225/250 °C, 2 h, residuo real del
   SI-1) entra en las métricas independientes de d₁ (n = 5: MAPE 8.6 %; el HHV de Benavente solo, 12.1 %, **no cumple** por sí solo:
   CIRCULA sobrestima el HHV a 200 y 225 °C y casi acierta a 250 °C; reserva HHV/LHV: si el SI fuera LHV, el MAPE bajaría a 6.0 %).
   La conversión usa el HHV libre de cenizas de CIRCULA con las cenizas publicadas, porque CIRCULA retiene la mitad de las cenizas
   (a_ret = 0.5). (b) La tendencia de Lombardi pasa de 3 puntos a las 18 condiciones de la Tabla S7 (razón frente a 180 °C, 1 h,
   dentro de cada DS/W): MAPE de las razones 7.3 % (n = 16), correlación de rangos 0.93-0.98, sesgo −5.5 % (CIRCULA exagera la caída). Esta
   comparación sustituye a la de la Tabla 1 del artículo (misma información). (c) Owsianiak: comprobación de **banda**, sección propia
   (VALIDACION.md §1.x), fuera del MAPE: con H = 6 % daf y O por diferencia, el rendimiento publicado cae dentro de la banda de
   CIRCULA (200–250 °C, 30–60 min) solo para el digestato; poda queda +3.7 % por encima del extremo superior; comida (−14.7 %) y FORSU
   (+28 %) fuera. El HHV de los pellets queda por encima de la banda en los cuatro (poda +5.7 %, digestato +3.3 %; con la incertidumbre
   de H el digestato entra por el borde). Valores fuera de la banda: se informan tal cual.
2. **Jerarquía de etapas críticas.** Se reproduce cada estudio en condiciones equivalentes dentro del dominio, con la
   red eléctrica de su país (España, UE/Italia, Arabia Saudí; factores indicativos). (a) Ecotoxicidad: CIRCULA da > 90 % por
   la purga líquida en los tres, pero solo se compara con lo publicado cuando el mecanismo es el mismo. **Mendecka** (> 99 %
   por fenol y furfural) es la única comparación estricta («Cumple»). **Benavente** reporta 99 % por metales (Zn y Cu), que
   CIRCULA no modela: «coincide en magnitud, mecanismo distinto», no comparable estricto. **Yin** atribuye su ecotoxicidad
   (mínima) a emisiones directas de CO del HTC (p. 9) y no inventaría el líquido: «sin dato publicado comparable», y queda
   fuera del criterio de robustez del barrido. (b) GWP: que la energía del reactor y del secado domine es un resultado de
   CIRCULA bajo su supuesto de calor externo; para Benavente no se puede presentar como «Cumple» frente a lo publicado (en
   T.3 la electricidad del HTC es 8.3 % del GWP y el calor lo cubre sobre todo el incinerador, p. 2646). (c) El GWP por t de
   Mendecka se compara solo en orden de magnitud con el rango completo (0.468–1.024), sin veredicto: Mendecka calienta con
   pellets de madera / hidrochar (biomasa) y CIRCULA con gas natural.
3. **LCCA.** CIRCULA reproduce la Ec. 23 de Golecha & Gan con ρ = δ = 0 (diferencia de 0.00 %) y se compara el
   costo unitario de transporte. Se informa el reparto de CAPEX anualizado, electricidad y acopio frente a Wang et
   al. (2013) como verificación cualitativa (materia prima + capital ≈ 80 % del costo), en USD.
4. **Reproducibilidad.** Con seed = 42, la aplicación web y `reproduce_analysis.py --estricto` deben dar 0.00 % de
   diferencia en el frente de Pareto y en los intervalos de Monte Carlo (CI).

## 4. Estado de la implementación

Todo lo anterior está implementado: parámetros en `circula/catalog.py` (con estado `calibrated` y `literature`), los tres casos
del selector en `circula/cases.py`, las verificaciones en `circula/verificacion.py` (`python run_cli.py --verificar`) y sus
umbrales en `tests/test_verificacion.py`. Los resultados están en [VALIDACION.md](VALIDACION.md) y la ficha de cada caso en
[CASOS.md](CASOS.md). Aclaraciones surgidas al implementar:

- **ED y d₁.** d₁ se determinó con la ED daf del modelo frente al cociente de HHV publicado (23.63/19.74 y 27.82/21.83); la validación
  cruzada se informa en base seca (`ED_db`, con las cenizas retenidas), la de los HHV publicados, y también en daf. El rendimiento másico
  de Mendecka se compara en base seca (`Y_db`). El HHV del digestato de Urbanowska está en base seca (coherente con su LHV).
- **Ec. 23 de Golecha y Gan.** El coeficiente 1.33 del artículo es el redondeo de 4/3: la diferencia es 0.00 % frente a 4/3 y
  0.25 % frente al 1.33 literal (`VALIDACION.md` §3.1).
- **Condiciones de los casos de un solo punto.** Urbanowska y Benavente fijan los seis rangos a un punto; el «frente» tiene una
  solución y el borrador lo dice (no «frente degenerado»).
- **Redes ES, EU y SA** (0.17, 0.25 y 0.57 kg CO2-eq/kWh): indicativas, con fuente pendiente, solo para la verificación de la
  jerarquía; las demás categorías de cada red se escalan con el GWP.

## 5. Cifras contrastadas con los PDF (implementación)

Al implementar se contrastaron con el PDF original las cifras que usan los parámetros, los casos y las verificaciones (`pdftotext` y
lectura de la imagen de la Fig. 3 de Urbanowska). Las cifras de los casos siguen con `verified: false` hasta que el revisor las
contraste por su cuenta.

| Estudio | Cifra | Resultado |
|---|---|---|
| Urbanowska (2020), Tabla 1, p. 5 | 91.34, 59.67, 63.6, 8.1, 19.74, C/H/O 44.63/6.99/44.52 (crudo); 51.32, 9.7, 23.63 (tras HTC) | coincide; el HHV es en base seca (coherente con el LHV: 5.93 frente a 5.97 y 9.54 frente a 9.63) |
| Urbanowska (2020), pp. 3, 5 y 7 | 270 min (p. 3 y p. 7); agua/biomasa seca 12:1 (p. 3) | coincide; los 150 min de la p. 5 son de OTRO estudio (ref. [12]); **el HTC se hizo con digestato SECO y agua destilada** (p. 3) |
| Urbanowska (2020), Tabla 2, p. 6 y Fig. 3, p. 7 | DQO 31 650 mg/L, COD 15 281 mg C/L, N-NH4 700 mg/L, pH 6.3; ácido acético ~0.65, hidroxiacetona ~0.16, 3-piridinol ~0.26, fenol ~0.005, guayacol ~0.03 g/L; UF de 10 kDa hasta 30 % | coincide |
| Benavente (2017), Tabla 4, p. 2642 | T.3.225: calor consumido 2.01 MJ/kg, electricidad consumida 0.03 kWh/kg | coincide; el artículo no declara si los 2.01 MJ/kg incluyen el secado (se comparan las dos interpretaciones) |
| Benavente (2017), p. 2637 y p. 2644 | «> 65 %» de agua; 99 % de la ecotoxicidad por los metales Zn y Cu del líquido; electricidad del HTC 8.3 % del GWP | coincide (el 99 % es de metales, que CIRCULA no modela; en T.3 la energía no domina el GWP: la electricidad del HTC es 8.3 %) |
| Benavente (2017), Tabla 3, p. 2641 | «recuperación de calor 56 %» | **no coincide con el uso del diseño**: es la eficiencia de recuperación de calor de referencia del incinerador (SA3), no un ε del HTC |
| Mendecka (2020), Tablas 2 y 3, p. 5508 | C/H/N/O 52.47/6.25/1.53/36.75; HHV 21.83 y 27.82; SY 0.422; 260 °C, 180 min, 1:6 | coincide (las dos tablas, con los HHV en la Tabla 2, están en la p. 5508, no en la 5509) |
| Mendecka (2020), p. 5513 | GWP 0.468–1.024 kg CO2-eq/kg OP | coincide; es el rango sobre 260–305 °C y con/sin recuperación, sin asignar extremos a escenarios |
| Golecha y Gan (2016), Tabla 2 y Ec. 23, p. 325 | FC 4.29 USD/t, β 0.20, τ₀ 1.35; VTC = 1.33·τ₀·β·R(1−ρR)/(1−δR) | coincide |
| Taskhiri (2019), Tabla 7, p. 309 | camión 0.13 kg CO2-eq/t·km, gas natural 0.067 kg CO2-eq/MJ | coincide |
| Lombardi (2023), Tabla 1, p. 186 | hidrochar 450/430/422, 408/403/368, 384 kg/t | coincide |
| Corvalán (2021), inventario (p. 30 del PDF) | acético 29.07 kg, fenol 1.95 kg, DQO 444.6 kg por t | coincide (la extracción decía p. 31–32) |

**Material suplementario** (contrastado con el original: `pdftotext -layout` y python-docx):

| Estudio | Cifra | Resultado |
|---|---|---|
| Benavente (2017), SI-1 | agua 70 %, cenizas 5.51, C 56.11, H 7.39, N 0.7506, O 32.2552, S 0.0243 % TS; «Energy» 24.81 MJ/kg TS | coincide; la suma C+H+N+O+S+cenizas es 102.04 % (el O se toma por diferencia en el caso); Channiwala y Parikh con el O publicado da 24.84 (0.1 % de diferencia con 24.81) |
| Benavente (2017), SI-2 | 2 h; HHV del hidrochar 25.54/27.87/30.63 MJ/kg b.s.; cenizas 3.35/2.26/1.95 %; H 8.2/7.96/8.27 %; humedad tras drenaje 55.13 % (225 °C); DQO 88 495 mg/L y COT 33 144 mg C/L (225 °C) | coincide; «heating value» sin indicar HHV o LHV |
| Benavente (2017), SI-5 | T.3.225: GWP −1.23E-01 kg CO2-eq/kg; ET 2.03E-01 CTUe/kg | coincide |
| Owsianiak (2016), Tabla S3 | humedad 45/84/34/59 %; cenizas 23.5/4.8/32.7/16.2 % b.s.; C 49.8/47.9/49.8/48; N 1.7/1.7/2.6/1.0; S 0.1/0.1/0.6/0.2 % dwaf; rendimiento crudo 0.59/0.37/0.72/0.56; cenizas del lavado 13.0/4.8/16.3/10.7 %; HHV de pellets 21.0/23.2/23.0/20.4 MJ/kg («consider water and ash content»); RO 1.2 kWh/m³ | coincide |
| Lombardi (2023), Tabla S7 (p. 8) | SY de las 18 condiciones (0.15: 0.71…0.45; 0.07: 0.69…0.44) | coincide |
| Lombardi (2023), Tabla S15 (pp. 19-20) | RO: 1.ª etapa 19.43/19.64/19.69, 2.ª 17.87, 3.ª 5.96, cartucho 1.58-1.65 kWh/t | coincide |

No contrastadas (no se usan en ningún parámetro ni verificación): Gómez (2019), Yin (2023), Wang (2013) y Pandey (2019).

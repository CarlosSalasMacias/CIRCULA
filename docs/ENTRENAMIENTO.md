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
| Benavente et al. (2017) | **Caso del selector**: energía por kg y etapas críticas del ACV (residuo de almazara, 200–250 °C, España) | Residuo agroindustrial dentro del dominio, con energía por escenario y ranking de etapas |
| Mendecka et al. (2020) | Entrenamiento: densificación energética y rendimiento (ancla a 260 °C); energía por kg; ranking de etapas | Datos completos, pero a 260–305 °C |
| Lombardi et al. (2023) | Entrenamiento: tendencia del rendimiento frente a T y t; calor y electricidad por t; energía de la ósmosis inversa | Fracción de residuos municipales (no agropecuaria) |
| Yin et al. (2023) | Entrenamiento: ranking cualitativo de etapas | Escala de laboratorio, sin caracterización |
| Corvalán et al. (2021) | Entrenamiento: composición del agua de proceso (ácido acético y fenol) y HTC frente a gasificación | Residuos urbanos; solo ReCiPe endpoint |
| Gómez et al. (2019) | Entrenamiento: modelo base de Leiva-González; HHV y rendimiento a 220 °C | Sin la caracterización de las biomasas de entrada ni el tiempo de residencia |
| Owsianiak et al. (2016) | Bibliografía | Los datos están en el material suplementario, que no está disponible |
| Golecha & Gan (2016) | Entrenamiento: modelo de costo de transporte (tortuosidad, ida y vuelta, costo fijo) | Fuente de los 4.29 USD/t y 0.20 USD/t·km que usa Leiva-González |
| Wang et al. (2013) | Verificación cualitativa del reparto de costos | Biorrefinería FT, no HTC |
| Taskhiri et al. (2019) | Factores de transporte (0.13 kg CO2-eq/t·km) y de gas natural (0.067 kg CO2-eq/MJ) | Fuente secundaria (ecoinvent) |
| Pandey et al. (2019) | Rango de ER de la gasificación con aire (0.20–0.34) | Revisión |

## 2. Ajustes de parámetros con evidencia

1. **Densificación energética (d1).** ED = 1 + d1·(1 − Y_daf)^d2. Con d1 = 0.9, el modelo da ED = 1.40 frente a 1.197
   medido por Urbanowska (200 °C, 270 min) y 1.50 frente a 1.274 de Mendecka (260 °C, 180 min). Los dos estudios,
   por separado, dan d1 ≈ 0.44 y 0.50. **Nuevo valor: d1 = 0.47** (validación cruzada dejando un estudio fuera:
   error en ED de ~2.4 %). Hay que comprobar que la comprobación de coherencia energética del líquido siga
   pasando.
2. **Especiación de los orgánicos del efluente.** Los compuestos medidos (Urbanowska: ácido acético 0.65 g/L,
   fenoles 0.035 g/L, sin furanos; Corvalán: ácido acético 29.07 kg/t, fenol 1.95 kg/t) muestran que dominan los
   ácidos y que los fenólicos son ~5–6 %. **Nuevo valor: ácidos 0.90, furanos 0.05, fenólicos 0.05**, con ±100 %
   en los furanos y ±50 % en los fenólicos dentro de Monte Carlo. El supuesto de Mendecka (solo fenol y furfural)
   queda como escenario pesimista documentado.
3. **Transporte (Golecha & Gan, 2016).** Costo = FC + β·τ·d·k_rt, con FC = 4.29 USD/t, β = 0.20 USD/t·km, tortuosidad
   τ = 1.35 y k_rt = 2 (ida y vuelta: β se aplica a los km recorridos). Las emisiones usan t·km de ida (τ·d),
   porque los factores de t·km de las bases de datos ya incluyen el retorno vacío. El caso Leiva-González usa
   τ = 1 y k_rt = 1, que reproduce sus 4.29 + 0.20 × 300 = 64.29 USD/t.
4. **Factores de segundo plano.** Camión: 0.13 kg CO2-eq/t·km. Gas natural: 0.067 kg CO2-eq/MJ. Ambos de Taskhiri
   et al. (2019, Tabla 7), una fuente secundaria. Se marcan como «literatura», no como «verificado».
5. **Tratamiento del efluente.** La ósmosis inversa en tres etapas consume ≈ 0.33 kWh/kg de DQO separada (Lombardi,
   cálculo propio), pero solo concentra la DQO y el retenido sigue necesitando gestión. La ultrafiltración sola
   elimina el 25–30 % (Urbanowska). **Se mantiene e_tr = 1.2 kWh/kg** (destrucción de DQO), con una incertidumbre
   del ±70 % que abarca el valor de la ósmosis inversa. Se documenta que η_tr > 0.3 exige tratamiento avanzado.
6. **Humedad de la torta.** El modelo (0.510) coincide con Urbanowska (0.513). Sin cambio.

## 3. Las cuatro verificaciones

1. **Balances de masa y energía (meta: MAPE < 10 %).** Se comparan el rendimiento másico, el HHV (o ED), el
   rendimiento energético y la humedad de la torta con Urbanowska (200 °C) y Mendecka (260 °C, ancla), dejando un
   estudio fuera en cada ajuste. Con Gómez (2019) y Owsianiak (2016) no se puede hacer: falta la caracterización
   de entrada y los datos están en el material suplementario o en la tesis de Carrasco (2018).
2. **Jerarquía de etapas críticas.** Se reproduce cada estudio en condiciones equivalentes dentro del dominio, con la
   red eléctrica de su país (España, UE/Italia, Arabia Saudí; factores indicativos). Se verifica que (a) para el
   GWP domina la energía térmica o eléctrica del reactor y del secado, si el calor es externo; y (b) para la
   ecotoxicidad domina la purga líquida (> 90 %). También se comprueba el orden de magnitud del GWP por t.
3. **LCCA.** CIRCULA reproduce la Ec. 23 de Golecha & Gan con ρ = δ = 0 (diferencia de 0.00 %) y se compara el
   costo unitario de transporte. Se informa el reparto de CAPEX anualizado, electricidad y acopio frente a Wang et
   al. (2013) como verificación cualitativa (materia prima + capital ≈ 80 % del costo), en USD.
4. **Reproducibilidad.** Con seed = 42, la aplicación web y `reproduce_analysis.py --estricto` deben dar 0.00 % de
   diferencia en el frente de Pareto y en los intervalos de Monte Carlo (CI).

# Validación y verificaciones de CIRCULA

Archivo generado por `python run_cli.py --verificar` (`circula/verificacion.py`); `tests/test_verificacion.py` aplica los umbrales. No se edita a mano. Diseño y decisiones: [ENTRENAMIENTO.md](ENTRENAMIENTO.md). Datos publicados extraídos de los PDF (`docs/entrenamiento/`), **pendientes de contraste** por el revisor (marcados REVISAR). Los factores de red de ES, EU y SA son **indicativos con fuente pendiente**.

Versión de CIRCULA: 0.1.0. d₁ = 0.47.

## 1. Balances y proceso

Dominio de CIRCULA: 180-250 °C y 30-60 min. Mendecka (260 °C, 180 min, 1:6) está FUERA del dominio y se usa solo como ancla, declarada. Error = (CIRCULA − publicado)/publicado.

### 1.1 Con d₁ final (0.47)

| Estudio | Métrica | Publicado | CIRCULA | Error (%) | Página | Veredicto |
|---|---|---|---|---|---|---|
| Urbanowska et al. (2020) | Densificación energética ED (200 °C, 270 min) | 1.197 | 1.21 | +1.1 | Tabla 1, p. 5 | Cumple |
| Mendecka et al. (2020) | Densificación energética ED (260 °C, 180 min; ancla fuera del dominio) | 1.274 | 1.259 | -1.2 | Tabla 2, p. 5508 | Cumple |
| Mendecka et al. (2020) | Rendimiento másico del hidrochar, b.s. (260 °C) | 0.422 | 0.3955 | -6.3 | Tabla 3, p. 5508 | Cumple |
| Mendecka et al. (2020) | Rendimiento energético EY = 0.422 × 27.82/21.83 (260 °C) | 0.5378 | 0.4937 | -8.2 | Tabla 3, p. 5508 | Cumple |
| Urbanowska et al. (2020) | Humedad de la torta tras prensado (% b.h.) | 51.32 | 51.01 | -0.6 | Tabla 1, p. 5 | Cumple |

**MAPE = 3.5 % (n = 5; meta < 10 %): Cumple.** Las filas de ED y EY dependen de d₁, calibrado con estos mismos dos estudios; por eso se informa también la validación cruzada.

### 1.2 Validación cruzada dejando un estudio fuera (d₁ ajustado con el OTRO estudio)

d₁ que reproduce exactamente cada estudio por separado: Urbanowska et al. (2020): 0.441; Mendecka et al. (2020): 0.499; valor adoptado: 0.47 (≈ promedio).

| Estudio | Métrica | Publicado | CIRCULA | Error (%) | Página | Veredicto |
|---|---|---|---|---|---|---|
| Urbanowska et al. (2020) | Densificación energética ED (200 °C, 270 min) [d₁ de validación cruzada] | 1.197 | 1.223 | +2.2 | Tabla 1, p. 5 | Cumple |
| Mendecka et al. (2020) | Densificación energética ED (260 °C, 180 min; ancla fuera del dominio) [d₁ de validación cruzada] | 1.274 | 1.243 | -2.5 | Tabla 2, p. 5508 | Cumple |
| Mendecka et al. (2020) | Rendimiento másico del hidrochar, b.s. (260 °C) | 0.422 | 0.3955 | -6.3 | Tabla 3, p. 5508 | Cumple |
| Mendecka et al. (2020) | Rendimiento energético EY = 0.422 × 27.82/21.83 (260 °C) [d₁ de validación cruzada] | 0.5378 | 0.4874 | -9.4 | Tabla 3, p. 5508 | Cumple |
| Urbanowska et al. (2020) | Humedad de la torta tras prensado (% b.h.) | 51.32 | 51.01 | -0.6 | Tabla 1, p. 5 | Cumple |

**MAPE de validación cruzada = 4.2 % (n = 5): Cumple.**

### 1.3 Informativas (no entran en el MAPE)

| Estudio | Métrica | Publicado | CIRCULA | Error (%) | Página | Nota |
|---|---|---|---|---|---|---|
| Mendecka et al. (2020) | HHV del hidrochar, b.s. (MJ/kg; ancla) | 27.82 | 27.25 | -2.1 | Tabla 2, p. 5508 | Incluye las cenizas retenidas (a_ret = 0.5). |
| Urbanowska et al. (2020) | HHV del hidrochar, b.s. (MJ/kg) | 23.63 | 23.84 | +0.9 | Tabla 1, p. 5 | d₁ se calibró con este dato: no es independiente. |
| Urbanowska et al. (2020) | DQO del agua de proceso antes del tratamiento (mg/L) | 3.165e+04 | 3.926e+04 | +24.1 | Tabla 2, p. 6 | DQO teórica de los orgánicos disueltos; el artículo mide la DQO real. |

### 1.4 Tendencia del rendimiento frente a la temperatura (Lombardi et al., 2023)

Residuo municipal (no agropecuario): solo se compara la TENDENCIA, como razones frente a 180 °C (1 h, DS/W 0.15: 450, 408 y 384 kg/t a 180, 200 y 220 °C; REVISAR). CIRCULA: razones de Y_daf a 60 min.

| Estudio | Métrica | Publicado | CIRCULA | Error (%) | Página | Veredicto |
|---|---|---|---|---|---|---|
| Lombardi et al. (2023) | Razón de rendimiento Y(200 °C)/Y(180 °C), 1 h | 0.9067 | 0.878 | -3.2 | Tabla 1, p. 186-187 | Cumple |
| Lombardi et al. (2023) | Razón de rendimiento Y(220 °C)/Y(180 °C), 1 h | 0.8533 | 0.7844 | -8.1 | Tabla 1, p. 186-187 | Cumple |

**MAPE de la tendencia = 5.6 % (n = 2): Cumple.**

### 1.5 No evaluable

- **Gómez et al. (2019)**: No se publica la caracterización de las biomasas de entrada (análisis próximo, elemental ni HHV; solo valores sueltos de HTC-BM6) ni el tiempo de residencia; el modelo es de conversiones fraccionales fijas que, según los autores, no evalúan la temperatura ni el tiempo (p. 17). Los rendimientos en batch se leen de la Fig. 3 (REVISAR) y vienen de la tesis de Carrasco (2018).
- **Owsianiak et al. (2016)**: La caracterización, los inventarios, los parámetros de proceso (Tabla S3) y los resultados (Tablas S39-S47) están en el material suplementario, que no está en el PDF disponible.

## 2. Jerarquía de etapas críticas

Condiciones equivalentes DENTRO del dominio, con calor externo (`heat_integration = none`) y efluente sin tratar (η_tr = 0) en los tres estudios. Las redes de España (0.17), UE (0.25) y Arabia Saudí (0.57 kg CO2-eq/kWh) son **indicativas, con fuente pendiente**; el resto de sus categorías se escala con el GWP. Criterios: (a) en la ecotoxicidad, la etapa de emisiones del efluente > 90 %; (b) en el GWP, la energía (HTC + secado + calor externo) es la mayor entre las etapas de proceso (sin créditos ni transporte); (c) GWP por t dentro de un factor 3 del publicado, cuando existe.

| Estudio | Condiciones de CIRCULA | (a) Ecotox: efluente | Veredicto (a) | (b) GWP: energía | Veredicto (b) | GWP (kg CO2-eq) |
|---|---|---|---|---|---|---|
| Benavente et al. (2017), España | 225 °C (T.3.225), 60 min (supuesto), agua mínima de CIRCULA (3), ε = 0 (no declarada; el 56 % de la Tabla 3 es del incinerador), gas natural; residuo: proxy de orujo de Mendecka con 65 % de humedad | 99.91 % | Cumple | 98.6 % (siguiente: gasification, 1.4 %) | Cumple | 119.7 por t b.h. |
| Mendecka et al. (2020), UE | 250 °C y 60 min (lo más cercano a 260 °C y 180 min dentro del dominio, declarado), 1:6, sin recuperación de calor (ε = 0), gas natural | 99.86 % | Cumple | 98.9 % (siguiente: gasification, 1.1 %) | Cumple | 583.1 por t b.s. |
| Yin et al. (2023), Arabia Saudí | 230 °C, 60 min (dentro del dominio; el artículo usa 8 h), 1:10, sin recuperación de calor, calor eléctrico (horno de laboratorio); residuo: mezcla lignocelulósica genérica (el artículo no caracteriza las frondas) | 91.21 % | Cumple | 99.3 % (siguiente: gasification, 0.7 %) | Cumple | 1803 por t b.s. |

Publicado: Benavente (p. 2644) ≥ 99 % de la ecotoxicidad por la descarga del líquido y GWP dominado por el secado y la energía; Mendecka (p. 5511-5515) emisión del líquido > 99 % de la ecotoxicidad y combustión (hasta ~95 %) dominante en el GWP; Yin (2023) HTC y secado dominan sobre la molienda (escala de laboratorio, no representativo).

Sensibilidad de Benavente a ε (el caso usa ε = 0; el 56 % de su Tabla 3 es la eficiencia del incinerador, no la del intercambiador del HTC): con ε = 0.56 la ecotoxicidad del efluente es 99.93 % y la energía es 97.8 % del GWP de proceso (sigue siendo la mayor etapa): la jerarquía no depende de ε.

### 2.1 Orden de magnitud del GWP por t (c): Mendecka et al. (2020)

| Métrica | Publicado (kg CO2-eq/kg OP) | CIRCULA | Razón | Página | Veredicto (factor 3) |
|---|---|---|---|---|---|
| GWP por kg de OP seco, sin recuperación de calor (ε = 0) frente al extremo superior del rango publicado | 1.024 | 0.5831 | 0.57 | p. 5513 (texto; Figs. 4-7, REVISAR) | Cumple |
| GWP por kg de OP seco, con recuperación equivalente (ε = 0.60: calor externo −48 %, Mendecka: −43 a −53 %) frente al extremo inferior del rango publicado | 0.468 | 0.3117 | 0.67 | p. 5513 (texto; Figs. 4-7, REVISAR) | Cumple |

El rango publicado 0.468-1.024 kg CO2-eq/kg OP (p. 5513) abarca 260-305 °C y los escenarios con y sin recuperación de calor; el texto no asigna cada extremo a un escenario concreto (están en las Figs. 4-7), así que cada valor de CIRCULA se compara con el extremo más cercano. CIRCULA sin recuperación (0.583) cae DENTRO del rango publicado; con recuperación (0.312) queda por debajo de su extremo inferior.

No hay GWP publicado utilizable para Benavente (material suplementario no disponible) ni para Yin (laboratorio; no representativo). El GWP de CIRCULA no cuenta el CO2 biogénico y su gasificación difiere de la combustión del hidrochar de Mendecka (que domina su GWP): la comparación es de orden de magnitud.

### 2.2 Robustez frente al factor de red (0.1-0.8 kg CO2-eq/kWh)

Se escalan las siete categorías de la red con el GWP. Ecotox = participación de las emisiones del efluente; GWP = participación de la energía (HTC + secado) entre las etapas de proceso y si es la mayor.

| Factor de red | Benavente et al.: Ecotox / GWP energía | Mendecka et al.: Ecotox / GWP energía | Yin et al.: Ecotox / GWP energía |
|---|---|---|---|
| 0.1 | 99.9 % ✓ / 99.0 % ✓ | 99.9 % ✓ / 99.5 % ✓ | 98.3 % ✓ / 99.0 % ✓ |
| 0.2 | 99.9 % ✓ / 98.4 % ✓ | 99.9 % ✓ / 99.1 % ✓ | 96.7 % ✓ / 99.2 % ✓ |
| 0.3 | 99.9 % ✓ / 97.7 % ✓ | 99.8 % ✓ / 98.7 % ✓ | 95.2 % ✓ / 99.2 % ✓ |
| 0.4 | 99.8 % ✓ / 97.1 % ✓ | 99.8 % ✓ / 98.4 % ✓ | 93.7 % ✓ / 99.3 % ✓ |
| 0.5 | 99.8 % ✓ / 96.4 % ✓ | 99.8 % ✓ / 98.0 % ✓ | 92.2 % ✓ / 99.3 % ✓ |
| 0.6 | 99.8 % ✓ / 95.8 % ✓ | 99.8 % ✓ / 97.7 % ✓ | 90.8 % ✓ / 99.3 % ✓ |
| 0.7 | 99.8 % ✓ / 95.2 % ✓ | 99.7 % ✓ / 97.3 % ✓ | 89.4 % ✗ / 99.3 % ✓ |
| 0.8 | 99.7 % ✓ / 94.7 % ✓ | 99.7 % ✓ / 97.0 % ✓ | 88.1 % ✗ / 99.3 % ✓ |

En todo el barrido: ecotoxicidad > 90 % en los tres estudios: NO; energía como mayor etapa del GWP en los tres: sí → ranking NO robusto en todo el barrido. La ecotoxicidad por kWh de las redes es indicativa (inventada, escalada con el GWP): este barrido muestra la sensibilidad del veredicto a ese supuesto.

## 3. LCCA

Todo en USD. Golecha y Gan (2016) no declaran el año de los USD: no se aplica actualización por inflación.

### 3.1 Ec. 23 de Golecha y Gan (2016), p. 326

Con ρ = δ = 0, VTC = 1.33·τ₀·β·R (sin costo fijo). CIRCULA: `lcca.transport_cost_USD_t` con FC = 0, τ = 1.35, β = 0.20 USD/t·km, ida y vuelta y la distancia media de ida d = 2R/3. El coeficiente 1.33 del artículo es el redondeo de 4/3 = 2·(2/3): contra 4/3 la diferencia es 0.00 %; contra el 1.33 literal es 0.25 %.

| R (km) | VTC Ec. 23 con 4/3 (USD/t) | VTC Ec. 23 con 1.33 (USD/t) | CIRCULA (USD/t) | Diferencia con 4/3 (%) | Diferencia con 1.33 (%) | Página | Veredicto |
|---|---|---|---|---|---|---|---|
| 23 | 8.2800 | 8.2593 | 8.2800 | 0.00 | 0.25 | Ec. 23, p. 326 | Cumple |
| 50 | 18.0000 | 17.9550 | 18.0000 | 0.00 | 0.25 | Ec. 23, p. 326 | Cumple |
| 70 | 25.2000 | 25.1370 | 25.2000 | -0.00 | 0.25 | Ec. 23, p. 326 | Cumple |

Caso Leiva-González et al. (2025): τ = 1, sin retorno, 300 km → 64.29 USD/t frente a 64.29 publicados (p. 7). Con los valores por defecto (τ = 1.35, ida y vuelta, 30 km): 20.49 USD/t.

### 3.2 Reparto del LCC del ejemplo frente a Wang et al. (2013)

Ejemplo = configuración por defecto, solución de compromiso (T = 180 °C, t = 30 min, η_tr = 0.92); LCC = 168.4 USD por t de residuo seco. Wang et al. (Fig. 10, p. 74, REVISAR; biorrefinería FT, no HTC): materia prima 47 %, capital 33 %, catalizador 11 %, mantenimiento 7 %, vapor 2 %. Verificación cualitativa: materia prima + capital ≥ 50 % del LCC; informativa (otra tecnología, otro horizonte: 20 años frente al CAPEX anualizado de CIRCULA).

| Componente de CIRCULA | USD por UF | % del LCC | Referencia de Wang et al. |
|---|---|---|---|
| CAPEX anualizado | 52.73 | 31.3 | capital 33 % |
| Acopio + transporte (residuo) | 27.13 | 16.1 | materia prima 47 % |
| Electricidad | 31.57 | 18.7 | (no desglosada) |
| O&M (mano de obra + mantenimiento) | 21.61 | 12.8 | mantenimiento 7 % (solo) |
| Otros (agua, calor externo, reactivos, cenizas) | 35.34 | 21.0 | catalizador 11 %, vapor 2 % |

Materia prima + capital = 47.4 % del LCC (mantenimiento solo: 8.0 %). Veredicto cualitativo (≥ 50 %): **No cumple**; informativo.

## 4. Reproducibilidad

Resuelta: con seed = 42, la aplicación web y `reproduce_analysis.py --estricto` dan 0.00 % de diferencia en el frente de Pareto y en los intervalos de Monte Carlo. La CI (`.github/workflows/tests.yml`) lo comprueba sobre los paquetes generados en el navegador; aquí, la salida de una corrida local en CPython (`run_cli.py` con la configuración por defecto, luego `reproduce_analysis.py --estricto` sobre el .zip):

```
CIRCULA 0.1.0; el análisis original usó la versión 0.1.0 y la semilla 42.
Resumen de la reproducción:
  Nivel 1 (reevaluación determinista de las X guardadas, tol. 1e-9): OK; 610 soluciones del frente, compromiso y caso base
  Nivel 2 (Monte Carlo n = 2000 y Spearman, tol. 1e-6): OK
  Modo estricto (identidad, diferencia relativa máxima admitida 1e-12):
    Frente de Pareto: diferencia máxima 0.00 % (0.0e+00 relativa) OK
    Compromiso TOPSIS: diferencia máxima 0.00 % (0.0e+00 relativa) OK
    Intervalos de Monte Carlo: diferencia máxima 0.00 % (0.0e+00 relativa) OK
    Sensibilidad de Spearman: diferencia máxima 0.00 % (0.0e+00 relativa) OK
  Nivel 3 estricto (reejecución idéntica de NSGA-II): OK; 610 soluciones guardadas, 610 reproducidas.
RESULTADO: reproducción correcta.
```

Código de salida: 0 (Cumple).

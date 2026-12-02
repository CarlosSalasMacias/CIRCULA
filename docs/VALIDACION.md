# Validación y verificaciones de CIRCULA

Archivo generado por `python run_cli.py --verificar` (`circula/verificacion.py`); `tests/test_verificacion.py` aplica los umbrales. No se edita a mano. Diseño y decisiones: [ENTRENAMIENTO.md](ENTRENAMIENTO.md). Datos publicados extraídos de los PDF (`docs/entrenamiento/`); las cifras de los parámetros, los casos y estas verificaciones se contrastaron con el PDF (ENTRENAMIENTO.md §5); solo las marcadas REVISAR siguen pendientes. Los factores de red de ES, EU y SA son **indicativos con fuente pendiente**.

Versión de CIRCULA: 0.1.0. d₁ = 0.47.

## 1. Balances y proceso

Dominio de CIRCULA: 180-250 °C y 30-60 min. Mendecka (260 °C, 180 min, 1:6) está FUERA del dominio (log R₀ ≈ 7.0) y se usa solo como ancla, declarada. Error = (CIRCULA − publicado)/publicado. Se comparan magnitudes en base seca (`ED_db` y `Y_db` del modelo) con los valores publicados en base seca (el HHV del digestato de Urbanowska está en base seca, confirmado por el LHV). Se informan POR SEPARADO la validación cruzada de ED y las métricas independientes de d₁; el rendimiento energético EY = Y·ED no se usa (doble conteo de Y y ED).

### 1.1 Validación cruzada de la densificación energética (n = 2)

d₁ que reproduce exactamente cada estudio por separado (ED daf): Urbanowska et al. (2020): 0.441; Mendecka et al. (2020): 0.499; valor adoptado: 0.47 (≈ promedio). **d₁ está determinado con 2 puntos, uno de ellos fuera del dominio (log R₀ ≈ 7.0)**: la validación cruzada solo predice cada estudio con el d₁ del otro y no equivale a una validación independiente con más datos.

| Estudio | Métrica | Publicado | CIRCULA | Error (%) | Página | Veredicto |
|---|---|---|---|---|---|---|
| Urbanowska et al. (2020) | ED_db (200 °C, 270 min) con d₁ de Mendecka = 0.499 | 1.197 | 1.221 | +2.0 | Tabla 1, p. 5 | Cumple |
| Mendecka et al. (2020) | ED_db (260 °C, 180 min; fuera del dominio) con d₁ de Urbanowska = 0.441 | 1.274 | 1.232 | -3.3 | Tabla 2, p. 5508 | Cumple |

**MAPE de la validación cruzada = 2.6 % (n = 2; meta < 10 %): Cumple**, con la reserva de n = 2. Con la ED daf con la que se determinó d₁ los errores son +2.2 % y -2.5 %; la diferencia con la tabla es la ceniza retenida en el hidrochar (base seca).

### 1.2 Métricas independientes de d₁

No dependen de d₁ (no se calibraron con la ED): rendimiento másico en base seca de Mendecka (extrapolación a 260 °C), humedad de la torta de Urbanowska y, nuevo, el HHV del hidrochar de Benavente et al. (2017; SI-2) a 200, 225 y 250 °C y 2 h con la caracterización real del TPOMW (SI-1). Este último es un residuo y una temperatura que no entraron en la calibración de d₁ (aunque Mendecka es también orujo de oliva).

| Estudio | Métrica | Publicado | CIRCULA | Error (%) | Página | Veredicto |
|---|---|---|---|---|---|---|
| Mendecka et al. (2020) | Rendimiento másico del hidrochar Y_db (260 °C; fuera del dominio) | 0.422 | 0.3955 | -6.3 | Tabla 3, p. 5508 | Cumple |
| Urbanowska et al. (2020) | Humedad de la torta tras prensado (% b.h.) | 51.32 | 51.01 | -0.6 | Tabla 1, p. 5 | Cumple |
| Benavente et al. (2017) | HHV del hidrochar, b.s. (200 °C, 2 h; cenizas publicadas) | 25.54 | 30.31 | +18.7 | SI-2 | No cumple |
| Benavente et al. (2017) | HHV del hidrochar, b.s. (225 °C, 2 h; cenizas publicadas) | 27.87 | 31.44 | +12.8 | SI-2 | No cumple |
| Benavente et al. (2017) | HHV del hidrochar, b.s. (250 °C, 2 h; cenizas publicadas) | 30.63 | 32.12 | +4.9 | SI-2 | Cumple |

**MAPE de las métricas independientes = 8.6 % (n = 5; meta < 10 %): Cumple**, con la reserva de n pequeño (uno fuera del dominio). Desglose: los dos primeros (Mendecka, Urbanowska) dan 3.4 % (n = 2); el HHV de Benavente solo da **12.1 % (n = 3): No cumple** por sí solo. CIRCULA sobrestima el HHV a 200 y 225 °C (+19 % y +13 %) y casi lo acierta a 250 °C (+5 %): su HHV casi no crece con la temperatura (la ED depende solo del rendimiento), mientras que el publicado sube de 25.5 a 30.6 MJ/kg.

**Conversión y reservas del HHV de Benavente.** (1) El SI da «heating value (MJ/kg d.b.)» sin indicar HHV o LHV; se toma como HHV. Si fuera LHV (HHV = LHV + 0.22·H %), los errores serían +10.8, +6.1 y -1.0 % (MAPE 6.0 %). (2) CIRCULA retiene la mitad de las cenizas del residuo (a_ret = 0.5, ~5.5 % de cenizas en el hidrochar) mientras que el SI da 3.35, 2.26 y 1.95 %: para no mezclar el efecto de las cenizas, la tabla usa el HHV libre de cenizas de CIRCULA por las cenizas publicadas. El HHV directo de CIRCULA (con sus cenizas) es 29.69, 30.24 y 30.60 MJ/kg (+16.3, +8.5 y -0.1 %; MAPE 8.3 %); es lo que compara el caso `benavente2017`. (3) Los rendimientos del SI (sólido 3.7 % a 225 °C, etc.) no se usan: base no declarada y no suman 100 con líquido y gas (dato no utilizable).

### 1.3 Informativas (no entran en ningún MAPE)

| Estudio | Métrica | Publicado | CIRCULA | Error (%) | Página | Nota |
|---|---|---|---|---|---|---|
| Urbanowska et al. (2020) | ED_db con d₁ final (en la muestra) | 1.197 | 1.208 | +0.9 | Tabla 1, p. 5 | d₁ se calibró con este dato. |
| Mendecka et al. (2020) | ED_db con d₁ final (en la muestra; fuera del dominio) | 1.274 | 1.248 | -2.1 | Tabla 2, p. 5508 | d₁ se calibró con este dato. |
| Mendecka et al. (2020) | HHV del hidrochar, b.s. (MJ/kg; ancla) | 27.82 | 27.25 | -2.1 | Tabla 2, p. 5508 | Incluye las cenizas retenidas (a_ret = 0.5). |
| Urbanowska et al. (2020) | HHV del hidrochar, b.s. (MJ/kg) | 23.63 | 23.84 | +0.9 | Tabla 1, p. 5 | d₁ se calibró con este dato: no es independiente. |
| Urbanowska et al. (2020) | DQO del agua de proceso antes del tratamiento (mg/L) | 3.165e+04 | 3.926e+04 | +24.1 | Tabla 2, p. 6 | DQO teórica de los orgánicos disueltos; el artículo mide la DQO real (> 90 % no identificada). |
| Urbanowska et al. (2020) | C orgánico disuelto del agua de proceso (mg C/L) | 1.528e+04 | 1.337e+04 | -12.5 | Tabla 2, p. 6 | C de los orgánicos disueltos del líquido de CIRCULA frente al COD medido. |

### 1.4 Tendencia del rendimiento frente a T y t (Lombardi et al., 2023; Tabla S7)

Residuo municipal (fracción bajo criba de RSU mixtos, ~60 % papel y plástico; no agropecuario): solo se compara la TENDENCIA, como razón SY/SY(180 °C, 1 h) dentro de cada DS/W, con las 18 condiciones de la Tabla S7 (T = 180, 200, 220 °C; t = 1, 4, 8 h; DS/W = 0.15 y 0.07; 16 razones sin contar las dos de referencia). CIRCULA: razón de Y_daf; su rendimiento depende solo de la severidad, así que no distingue DS/W. t = 4 y 8 h están fuera del 30-60 min, pero log R₀ = 4.13-6.21 cae en el dominio de calibración (3.83-6.19), salvo 220 °C/8 h (6.21, un 0.3 % por encima). Esta tabla sustituye a la comparación previa de 3 puntos (Tabla 1 del artículo, p. 186: 450/408/384 kg/t a 180/200/220 °C, 1 h), que es la misma información (razones 0.907 y 0.853 frente a 0.901 y 0.845 de la Tabla S7 con DS/W 0.15).

| Estudio | Métrica | Publicado | CIRCULA | Error (%) | Página | Veredicto |
|---|---|---|---|---|---|---|
| Lombardi et al. (2023) | Y(180 °C, 4 h)/Y(180 °C, 1 h), DS/W 0.15 | 0.9577 | 0.8756 | -8.6 | Tabla S7, p. 8 | Cumple |
| Lombardi et al. (2023) | Y(180 °C, 8 h)/Y(180 °C, 1 h), DS/W 0.15 | 0.9296 | 0.825 | -11.2 | Tabla S7, p. 8 | No cumple |
| Lombardi et al. (2023) | Y(200 °C, 1 h)/Y(180 °C, 1 h), DS/W 0.15 | 0.9014 | 0.878 | -2.6 | Tabla S7, p. 8 | Cumple |
| Lombardi et al. (2023) | Y(200 °C, 4 h)/Y(180 °C, 1 h), DS/W 0.15 | 0.8873 | 0.7826 | -11.8 | Tabla S7, p. 8 | No cumple |
| Lombardi et al. (2023) | Y(200 °C, 8 h)/Y(180 °C, 1 h), DS/W 0.15 | 0.8169 | 0.7438 | -9.0 | Tabla S7, p. 8 | Cumple |
| Lombardi et al. (2023) | Y(220 °C, 1 h)/Y(180 °C, 1 h), DS/W 0.15 | 0.8451 | 0.7844 | -7.2 | Tabla S7, p. 8 | Cumple |
| Lombardi et al. (2023) | Y(220 °C, 4 h)/Y(180 °C, 1 h), DS/W 0.15 | 0.7465 | 0.7112 | -4.7 | Tabla S7, p. 8 | Cumple |
| Lombardi et al. (2023) | Y(220 °C, 8 h)/Y(180 °C, 1 h), DS/W 0.15 | 0.6338 | 0.6814 | +7.5 | Tabla S7, p. 8 | Cumple |
| Lombardi et al. (2023) | Y(180 °C, 4 h)/Y(180 °C, 1 h), DS/W 0.07 | 0.942 | 0.8756 | -7.0 | Tabla S7, p. 8 | Cumple |
| Lombardi et al. (2023) | Y(180 °C, 8 h)/Y(180 °C, 1 h), DS/W 0.07 | 0.8696 | 0.825 | -5.1 | Tabla S7, p. 8 | Cumple |
| Lombardi et al. (2023) | Y(200 °C, 1 h)/Y(180 °C, 1 h), DS/W 0.07 | 0.913 | 0.878 | -3.8 | Tabla S7, p. 8 | Cumple |
| Lombardi et al. (2023) | Y(200 °C, 4 h)/Y(180 °C, 1 h), DS/W 0.07 | 0.8261 | 0.7826 | -5.3 | Tabla S7, p. 8 | Cumple |
| Lombardi et al. (2023) | Y(200 °C, 8 h)/Y(180 °C, 1 h), DS/W 0.07 | 0.8116 | 0.7438 | -8.4 | Tabla S7, p. 8 | Cumple |
| Lombardi et al. (2023) | Y(220 °C, 1 h)/Y(180 °C, 1 h), DS/W 0.07 | 0.8551 | 0.7844 | -8.3 | Tabla S7, p. 8 | Cumple |
| Lombardi et al. (2023) | Y(220 °C, 4 h)/Y(180 °C, 1 h), DS/W 0.07 | 0.7826 | 0.7112 | -9.1 | Tabla S7, p. 8 | Cumple |
| Lombardi et al. (2023) | Y(220 °C, 8 h)/Y(180 °C, 1 h), DS/W 0.07 | 0.6377 | 0.6814 | +6.9 | Tabla S7, p. 8 | Cumple |

**MAPE de las razones = 7.3 % (n = 16; DS/W 0.15: 7.8 %; DS/W 0.07: 6.7 %): Cumple.** Sesgo medio -5.5 %: CIRCULA sobrestima la caída del rendimiento con la severidad. Orden: correlación de rangos de Spearman entre SY publicado y Y de CIRCULA 0.93 (DS/W 0.15) y 0.98 (DS/W 0.07); el modelo ordena igual 68 de 72 pares de condiciones con diferencia publicada. Solo tendencia: el valor absoluto del SY (0.44-0.71 kg/kg USF, sobre el residuo húmedo y con cenizas) no es comparable con el Y_daf de CIRCULA.

### 1.5 Validación fuera de muestra en el dominio: Missaoui et al. (2017)

Orujo de oliva seco (DOP), HTC discontinuo (50 mL), 180-250 °C, 0-120 min y agua/DOP de 2 a 10 (Tablas 1, 3 y 4, pp. 283-286). **Tercer punto en el dominio y validación fuera de muestra**: d₁ = 0.47 se calibró con Urbanowska y Mendecka, sin Missaoui, y no se recalibra. Este bloque es aparte: no entra en las métricas independientes (§1.2) ni en la validación cruzada de n = 2 (§1.1).

d₁ que reproduce exactamente cada estudio (ED daf): Urbanowska et al. (2020): 0.441; Mendecka et al. (2020): 0.499; Missaoui et al. (2017): 0.483. Media de los tres = 0.474 (difiere 0.9 % de 0.47); por eso no se recalibra.

**ED fuera de muestra** (215 °C, 30 min, 1:6; ED = 26.8/22.5 = 1.191):

| Estudio | Métrica | Publicado | CIRCULA | Error (%) | Página | Veredicto |
|---|---|---|---|---|---|---|
| Missaoui et al. (2017) | ED_db (215 °C, 30 min, 1:6) con d₁ final, fuera de muestra | 1.191 | 1.188 | -0.2 | Tablas 1 y 3, pp. 283-285 | Cumple |

**HHV del hidrochar en base seca, 10 condiciones del dominio** (30 y 60 min; verificación independiente: el HHV de Missaoui no entró en la calibración):

| Estudio | Métrica | Publicado | CIRCULA | Error (%) | Página | Veredicto |
|---|---|---|---|---|---|---|
| Missaoui et al. (2017) | HHV del hidrochar, b.s. (MJ/kg; 215 °C, 30 min, agua/DOP = 6.00) | 26.8 | 26.74 | -0.2 | Tabla 3, p. 285 | Cumple |
| Missaoui et al. (2017) | HHV del hidrochar, b.s. (MJ/kg; 215 °C, 60 min, agua/DOP = 6.00) | 26.5 | 27.03 | +2.0 | Tabla 3, p. 285 | Cumple |
| Missaoui et al. (2017) | HHV del hidrochar, b.s. (MJ/kg; 180 °C, 30 min, agua/DOP = 6.00) | 24.1 | 25.38 | +5.3 | Tabla 3, p. 285 | Cumple |
| Missaoui et al. (2017) | HHV del hidrochar, b.s. (MJ/kg; 200 °C, 30 min, agua/DOP = 6.00) | 25 | 26.23 | +4.9 | Tabla 3, p. 285 | Cumple |
| Missaoui et al. (2017) | HHV del hidrochar, b.s. (MJ/kg; 230 °C, 30 min, agua/DOP = 6.00) | 26.1 | 27.15 | +4.0 | Tabla 3, p. 285 | Cumple |
| Missaoui et al. (2017) | HHV del hidrochar, b.s. (MJ/kg; 250 °C, 30 min, agua/DOP = 6.00) | 27.6 | 27.59 | -0.0 | Tabla 3, p. 285 | Cumple |
| Missaoui et al. (2017) | HHV del hidrochar, b.s. (MJ/kg; 215 °C, 30 min, agua/DOP = 10.00) | 26.1 | 26.74 | +2.4 | Tabla 3, p. 285 | Cumple |
| Missaoui et al. (2017) | HHV del hidrochar, b.s. (MJ/kg; 215 °C, 30 min, agua/DOP = 4.29) | 26.3 | 26.74 | +1.7 | Tabla 3, p. 285 | Cumple |
| Missaoui et al. (2017) | HHV del hidrochar, b.s. (MJ/kg; 215 °C, 30 min, agua/DOP = 3.33) | 26.5 | 26.74 | +0.9 | Tabla 3, p. 285 | Cumple |
| Missaoui et al. (2017) | HHV del hidrochar, b.s. (MJ/kg; 215 °C, 30 min, agua/DOP = 2.00) | 26.3 | 26.74 | +1.7 | Tabla 3, p. 285 | Cumple |

**MAPE del HHV de Missaoui = 2.3 % (n = 10; meta < 10 %): Cumple.** El error del HHV aumenta a baja temperatura (180 y 200 °C) y CIRCULA no distingue la relación agua/DOP (el rendimiento depende solo de la severidad), que en los datos cambia el HHV en 0.4 MJ/kg o menos.

**Validación cruzada dejando uno fuera con n = 3** (ED_db; cada estudio con la media de los d₁ de los otros dos):

| Estudio | Métrica | Publicado | CIRCULA | Error (%) | Página | Veredicto |
|---|---|---|---|---|---|---|
| Urbanowska et al. (2020) | ED_db con la media de los d₁ de los otros dos = 0.491 | 1.197 | 1.217 | +1.7 |  | Cumple |
| Mendecka et al. (2020) | ED_db con la media de los d₁ de los otros dos = 0.462 | 1.274 | 1.244 | -2.4 |  | Cumple |
| Missaoui et al. (2017) | ED_db con la media de los d₁ de los otros dos = 0.470 | 1.191 | 1.188 | -0.2 |  | Cumple |

**MAPE = 1.4 % (n = 3): Cumple.** Con tres puntos, dos de ellos en el dominio, d₁ queda mejor acotado que con n = 2 (0.441-0.499), aunque sigue siendo una calibración de un solo parámetro con tres datos.

**Informativas (no entran en ningún MAPE).** Condiciones fuera del dominio (0, 5 y 120 min) y rendimiento másico:

| Estudio | Métrica | Publicado | CIRCULA | Error (%) | Página | Veredicto |
|---|---|---|---|---|---|---|
| Missaoui et al. (2017) | HHV del hidrochar, b.s. (MJ/kg; 215 °C, 0 min, agua/DOP = 6.00; fuera del dominio) | 24.9 | 22.79 | -8.5 | Tabla 3, p. 285 | Informativo |
| Missaoui et al. (2017) | HHV del hidrochar, b.s. (MJ/kg; 215 °C, 5 min, agua/DOP = 6.00; fuera del dominio) | 25.6 | 25.77 | +0.7 | Tabla 3, p. 285 | Informativo |
| Missaoui et al. (2017) | HHV del hidrochar, b.s. (MJ/kg; 215 °C, 120 min, agua/DOP = 6.00; fuera del dominio) | 26.2 | 27.28 | +4.1 | Tabla 3, p. 285 | Informativo |
| Missaoui et al. (2017) | Rendimiento másico Y_db (%; 215 °C, 0 min, agua/DOP = 6.00) | 66 | 98.66 | +49.5 | Tablas 3 y 4, pp. 285-286 | Informativo |
| Missaoui et al. (2017) | Rendimiento másico Y_db (%; 215 °C, 5 min, agua/DOP = 6.00) | 70 | 63.41 | -9.4 | Tablas 3 y 4, pp. 285-286 | Informativo |
| Missaoui et al. (2017) | Rendimiento másico Y_db (%; 215 °C, 30 min, agua/DOP = 6.00) | 69 | 53.69 | -22.2 | Tablas 3 y 4, pp. 285-286 | Informativo |
| Missaoui et al. (2017) | Rendimiento másico Y_db (%; 215 °C, 60 min, agua/DOP = 6.00) | 66 | 50.75 | -23.1 | Tablas 3 y 4, pp. 285-286 | Informativo |
| Missaoui et al. (2017) | Rendimiento másico Y_db (%; 215 °C, 120 min, agua/DOP = 6.00) | 61 | 48.18 | -21.0 | Tablas 3 y 4, pp. 285-286 | Informativo |
| Missaoui et al. (2017) | Rendimiento másico Y_db (%; 180 °C, 30 min, agua/DOP = 6.00) | 71 | 67.37 | -5.1 | Tablas 3 y 4, pp. 285-286 | Informativo |
| Missaoui et al. (2017) | Rendimiento másico Y_db (%; 200 °C, 30 min, agua/DOP = 6.00) | 67 | 58.79 | -12.3 | Tablas 3 y 4, pp. 285-286 | Informativo |
| Missaoui et al. (2017) | Rendimiento másico Y_db (%; 230 °C, 30 min, agua/DOP = 6.00) | 63 | 49.51 | -21.4 | Tablas 3 y 4, pp. 285-286 | Informativo |
| Missaoui et al. (2017) | Rendimiento másico Y_db (%; 250 °C, 30 min, agua/DOP = 6.00) | 56 | 45.08 | -19.5 | Tablas 3 y 4, pp. 285-286 | Informativo |
| Missaoui et al. (2017) | Rendimiento másico Y_db (%; 215 °C, 30 min, agua/DOP = 10.00) | 62 | 53.69 | -13.4 | Tablas 3 y 4, pp. 285-286 | Informativo |
| Missaoui et al. (2017) | Rendimiento másico Y_db (%; 215 °C, 30 min, agua/DOP = 4.29) | 67 | 53.69 | -19.9 | Tablas 3 y 4, pp. 285-286 | Informativo |
| Missaoui et al. (2017) | Rendimiento másico Y_db (%; 215 °C, 30 min, agua/DOP = 3.33) | 67 | 53.69 | -19.9 | Tablas 3 y 4, pp. 285-286 | Informativo |
| Missaoui et al. (2017) | Rendimiento másico Y_db (%; 215 °C, 30 min, agua/DOP = 2.00) | 64 | 53.69 | -16.1 | Tablas 3 y 4, pp. 285-286 | Informativo |

Rendimiento másico (13 condiciones): MAPE 19.4 %, sesgo medio -11.8 %. **CIRCULA lo subestima**: el DOP tiene 18.6 % de extractivos (aceite residual) que quedan en el sólido, algo que el modelo, con el rendimiento determinado solo por la severidad (log R₀), no representa. Los coeficientes de rendimiento (`y0`, `y_inf`, `k_y`) siguen **indicativos** y no se ajustan. La única excepción es 0 min: el modelo no ve reacción sin tiempo de residencia (Y ≈ 99 %), pero el calentamiento (~6 °C/min) ya carboniza la muestra en el reactor real; por eso el rendimiento queda sobrestimado y el HHV subestimado (la condición está fuera del dominio).

### 1.x Owsianiak et al. (2016): comprobación de banda

**Comprobación de BANDA, no punto a punto, y no entra en ningún MAPE.** Del SI (Tabla S3) se usan humedad, cenizas, C, N y S (dwaf) de cada residuo; el SI no da H, O, VM, FC ni HHV de entrada, así que H se estima en 6 % daf (valor típico lignocelulósico; sensibilidad 5.5-6.5) y O por diferencia; el HHV del residuo lo estima el modelo con Channiwala y Parikh. La banda es el rango que CIRCULA predice para 200-250 °C y 30-60 min (dentro del dominio): rendimiento másico en base seca (Y_db, con las cenizas que retiene CIRCULA) y HHV de los pellets, convertido a la base publicada (HHV libre de cenizas de CIRCULA × (1 − cenizas del hidrochar lavado) × (1 − 0.05 de agua)). Distancia = (publicado − extremo más cercano)/extremo. Poda y digestato son los agropecuarios; comida y FORSU son urbanos.

| Residuo | Agropecuario | Y crudo publicado (kg/kg b.s.) | Banda Y_db de CIRCULA | Y | HHV pellets publicado (MJ/kg) | Banda HHV (H = 6 %) | HHV (H = 6 %) | Banda HHV (H 5.5-6.5 %) | HHV (H 5.5-6.5 %) | Balances de CIRCULA cierran |
|---|---|---|---|---|---|---|---|---|---|---|
| Poda (green waste) | sí | 0.59 | 0.447-0.569 | fuera (+3.7 %) | 21.0 | 18.6-19.9 | fuera (+5.7 %) | 18.0-20.5 | fuera (+2.3 %) | sí |
| Digestato | sí | 0.56 | 0.442-0.576 | dentro | 20.4 | 18.5-19.8 | fuera (+3.3 %) | 17.9-20.4 | dentro | sí |
| Restos de comida (urbano) | no (urbano) | 0.37 | 0.434-0.586 | fuera (-14.7 %) | 23.2 | 20.0-21.4 | fuera (+8.5 %) | 19.4-22.1 | fuera (+4.9 %) | sí |
| FORSU (urbano) | no (urbano) | 0.72 | 0.453-0.561 | fuera (+28.4 %) | 23.0 | 17.7-18.9 | fuera (+21.5 %) | 17.1-19.6 | fuera (+17.6 %) | sí |

Rendimiento: 1 de 4 valores publicados caen dentro de la banda (digestato); poda queda un 3.7 % por encima del extremo superior, comida un 14.7 % por debajo del inferior y FORSU un 28 % por encima. HHV con H = 6 % daf: 0 de 4 dentro; con la incertidumbre de H (5.5-6.5 %) el digestato entra por el borde superior y poda sigue fuera. Los valores publicados fuera de la banda se informan tal cual: el modelo no los reproduce para FORSU (rendimiento y HHV muy por encima: 32.7 % de cenizas y un HHV de pellets que CIRCULA no alcanza) ni para comida (su rendimiento publicado, 0.37, es menor que el mínimo del modelo; con 84 % de humedad se carboniza sin agua de reposición, razón agua/biomasa efectiva ≥ 5.25). La banda de rendimiento no depende de la composición (el rendimiento sale de la severidad) salvo por las cenizas retenidas. El rendimiento publicado es de hidrochar crudo y CIRCULA retiene la mitad de las cenizas del residuo; poda pierde 0.05 kg/kg al lavarse (0.59 → 0.54), compatible con esa mitad, pero es una inferencia, no un dato. Conclusión: **comprobación de banda parcial** (2 residuos agropecuarios: digestato dentro en rendimiento; poda cerca, fuera; ambos HHV ligeramente por encima de la banda con H = 6 %).

### 1.6 No evaluable

- **Gómez et al. (2019)**: No se publica la caracterización de las biomasas de entrada (análisis próximo, elemental ni HHV; solo valores sueltos de HTC-BM6) ni el tiempo de residencia; el modelo es de conversiones fraccionales fijas que, según los autores, no evalúan la temperatura ni el tiempo (p. 17). Los rendimientos en batch se leen de la Fig. 3 (REVISAR) y vienen de la tesis de Carrasco (2018).
- **Owsianiak et al. (2016)**: pasa de «no evaluable» a **comprobación de banda parcial** (§1.x): el SI (Tabla S3) da humedad, cenizas, C, N y S, rendimiento del hidrochar y HHV de los pellets, pero no H, O, VM, FC, HHV de entrada, tiempo de residencia ni contenido de sólidos; no se hace comparación punto a punto.

### 1.7 Formulación alternativa de ED con techo (no adoptada)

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

**Reevaluación con un tercer punto en el dominio (Missaoui et al., 2017; 215 °C, 30 min).** Missaoui (orujo de oliva seco, 215 °C, 30 min, 1:6; ED = 26.8/22.5 = 1.191) es el tercer punto en el dominio que pedía esta nota. El d₁ que reproduce cada estudio es 0.441 (Urbanowska) / 0.499 (Mendecka) / 0.483 (Missaoui): el d₁ = 0.47 actual predice Missaoui con −0.4 % en la ED daf (−0.2 % en ED_db) sin haberlo visto. El parámetro `a` del techo (HHV_max = 32.6, k = 1) que reproduce cada estudio es 0.937 / 1.557 / 1.345 (cociente máximo 1.66, frente a 1.13 de d₁). Validación cruzada dejando uno fuera con n = 3 (ED daf): modelo actual **1.3 %** frente a techo **3.7 %** (+2.4 puntos, por encima de los ~2 permitidos por la regla de decisión) → **sigue sin adoptarse**. Tampoco se recalibra d₁: la media de los tres, 0.474, difiere 0.9 % de 0.47; Missaoui queda como validación fuera de muestra (§1.5). Reproducible con `python docs/entrenamiento/experimento_ed_techo.py`.

## 2. Jerarquía de etapas críticas

Condiciones equivalentes DENTRO del dominio, con calor externo (`heat_integration = none`) y efluente sin tratar (η_tr = 0) en los tres estudios. Las redes de España (0.17), UE (0.25) y Arabia Saudí (0.57 kg CO2-eq/kWh) son **indicativas, con fuente pendiente**; el resto de sus categorías se escala con el GWP. Criterios: (a) ecotoxicidad: la participación de las emisiones del efluente de CIRCULA se compara con lo publicado SOLO cuando el mecanismo es el mismo; (b) GWP: participación de la energía (HTC + secado + calor externo) entre las etapas de proceso (sin créditos ni transporte), un resultado de CIRCULA bajo su supuesto de calor externo; (c) GWP por t de orden de magnitud respecto del rango publicado, cuando existe.

| Estudio | Condiciones de CIRCULA | (a) Ecotox: efluente | Veredicto (a) | (b) GWP: energía | Veredicto (b) | GWP (kg CO2-eq) |
|---|---|---|---|---|---|---|
| Benavente et al. (2017), España | 225 °C (T.3.225), 120 min (SI-2; log R₀ = 5.76, dentro del dominio de calibración), agua mínima de CIRCULA (3), ε = 0 (no declarada; el 56 % de la Tabla 3 es del incinerador), gas natural; residuo: TPOMW real del SI-1 (70 % de humedad) | 99.91 % (publicado: 99 % (metales Zn y Cu; p. 2644)) | Coincide en magnitud, mecanismo distinto (metales Zn y Cu que CIRCULA no modela): no comparable estricto | 98.3 % (siguiente: gasification, 1.7 %) | Resultado de CIRCULA bajo su supuesto de calor externo por gas; sin veredicto frente a lo publicado | 104 por t b.h. |
| Mendecka et al. (2020), UE | 250 °C y 60 min (lo más cercano a 260 °C y 180 min dentro del dominio, declarado), 1:6, sin recuperación de calor (ε = 0), gas natural | 99.86 % (publicado: > 99 % (fenol y furfural; p. 5511-5515)) | Cumple (comparable: mismo mecanismo, orgánicos del líquido) | 98.9 % (siguiente: gasification, 1.1 %) | Resultado de CIRCULA; Mendecka reporta la combustión del hidrochar como dominante (no equivalente a la gasificación de CIRCULA): sin veredicto | 583.1 por t b.s. |
| Yin et al. (2023), Arabia Saudí | 230 °C, 60 min (dentro del dominio; el artículo usa 8 h), 1:10, sin recuperación de calor, calor eléctrico (horno de laboratorio); residuo: mezcla lignocelulósica genérica (el artículo no caracteriza las frondas) | 91.21 % (publicado: sin dato comparable) | Sin dato publicado comparable (Yin atribuye su ecotoxicidad, mínima, a las emisiones directas de CO del HTC, p. 9, y no inventaría el líquido) | 99.3 % (siguiente: gasification, 0.7 %) | Cumple (cualitativo; laboratorio) | 1803 por t b.s. |

Publicado: **Benavente** (p. 2644): 99 % de la ecotoxicidad por metales (Zn y Cu) de la descarga del líquido, un mecanismo que CIRCULA no modela (solo orgánicos con USEtox): coincide en magnitud, pero no es comparable de forma estricta. En el GWP del escenario T.3 la electricidad del HTC es 8.3 % y el calor lo cubre sobre todo el incinerador de biorresiduos (el gas solo cubre el déficit, p. 2646); que la energía domine el GWP es una conclusión de los escenarios T.1/T.2, no de T.3: aquí es un resultado de CIRCULA bajo su supuesto de calor externo por gas. **Mendecka** (p. 5511-5515): emisión del líquido > 99 % de la ecotoxicidad por fenol y furfural (mismo mecanismo que CIRCULA: única comparación estricta de (a)); combustión del hidrochar (hasta ~95 %) dominante en el GWP. **Yin** (2023, p. 9): su ecotoxicidad (mínima) se atribuye a emisiones directas de CO del HTC y no inventaría el líquido: **sin dato publicado comparable** en (a); HTC y secado dominan sobre la molienda en su GWP (escala de laboratorio, no representativo).

Sensibilidad de Benavente a ε (el caso usa ε = 0; el 56 % de su Tabla 3 es la eficiencia del incinerador, no la del intercambiador del HTC): con ε = 0.56 la ecotoxicidad del efluente es 99.92 % y la energía es 97.5 % del GWP de proceso (sigue siendo la mayor etapa): el resultado de CIRCULA no depende de ε.

### 2.1 Orden de magnitud del GWP por t (c): Mendecka et al. (2020)

**Solo orden de magnitud, sin veredicto «Cumple»**: Mendecka calienta con pellets de madera / hidrochar (biomasa) y CIRCULA con gas natural, así que los GWP no son equivalentes. Cada valor de CIRCULA se compara con el rango completo publicado, sin elegir el extremo más cercano.

| Métrica | Rango publicado (kg CO2-eq/kg OP) | CIRCULA | Posición frente al rango | Mismo orden (factor 3) | Página |
|---|---|---|---|---|---|
| GWP por kg de OP seco, sin recuperación de calor (ε = 0) | 0.468-1.024 | 0.5831 | dentro del rango publicado | sí | p. 5513 (texto; Figs. 4-7) |
| GWP por kg de OP seco, con recuperación equivalente (ε = 0.60: calor externo −48 %, Mendecka: −43 a −53 %) | 0.468-1.024 | 0.3117 | por debajo del rango (0.67 × el extremo inferior) | sí | p. 5513 (texto; Figs. 4-7) |

El rango publicado 0.468-1.024 kg CO2-eq/kg OP (p. 5513) abarca 260-305 °C y los escenarios con y sin recuperación de calor; el texto no asigna cada extremo a un escenario concreto (están en las Figs. 4-7). CIRCULA sin recuperación (0.583) cae dentro del rango; con recuperación (0.312) queda por debajo de su extremo inferior.

El GWP neto de Benavente (T.3.225: −0.123 kg CO2-eq/kg, SI-5) incluye el crédito de la incineración del hidrochar (carbón y gas evitados) y su signo difiere del de CIRCULA: no es comparable; tampoco hay GWP comparable para Yin (laboratorio; no representativo). El GWP de CIRCULA no cuenta el CO2 biogénico y su gasificación difiere de la combustión del hidrochar de Mendecka (que domina su GWP): la comparación es de orden de magnitud.

### 2.2 Robustez frente al factor de red (0.1-0.8 kg CO2-eq/kWh)

Se escalan las siete categorías de la red con el GWP. Ecotox = participación de las emisiones del efluente; GWP = participación de la energía (HTC + secado) entre las etapas de proceso y si es la mayor. Yin se muestra pero queda fuera del criterio de robustez de la ecotoxicidad (no hay dato publicado comparable).

| Factor de red | Benavente et al.: Ecotox / GWP energía | Mendecka et al.: Ecotox / GWP energía | Yin et al.: Ecotox / GWP energía |
|---|---|---|---|
| 0.1 | 99.9 % ✓ / 98.9 % ✓ | 99.9 % ✓ / 99.5 % ✓ | 98.3 % ✓ / 99.0 % ✓ |
| 0.2 | 99.9 % ✓ / 98.1 % ✓ | 99.9 % ✓ / 99.1 % ✓ | 96.7 % ✓ / 99.2 % ✓ |
| 0.3 | 99.9 % ✓ / 97.4 % ✓ | 99.8 % ✓ / 98.7 % ✓ | 95.2 % ✓ / 99.2 % ✓ |
| 0.4 | 99.8 % ✓ / 96.7 % ✓ | 99.8 % ✓ / 98.4 % ✓ | 93.7 % ✓ / 99.3 % ✓ |
| 0.5 | 99.8 % ✓ / 96.1 % ✓ | 99.8 % ✓ / 98.0 % ✓ | 92.2 % ✓ / 99.3 % ✓ |
| 0.6 | 99.8 % ✓ / 95.4 % ✓ | 99.8 % ✓ / 97.7 % ✓ | 90.8 % ✓ / 99.3 % ✓ |
| 0.7 | 99.8 % ✓ / 94.8 % ✓ | 99.7 % ✓ / 97.3 % ✓ | 89.4 % ✗ / 99.3 % ✓ |
| 0.8 | 99.7 % ✓ / 94.2 % ✓ | 99.7 % ✓ / 97.0 % ✓ | 88.1 % ✗ / 99.3 % ✓ |

En todo el barrido: ecotoxicidad > 90 % en Benavente y Mendecka (criterio de robustez; Yin excluido): sí; energía como mayor etapa del GWP en los tres (resultado de CIRCULA): sí → ranking robusto. (Yin, informativo: ecotoxicidad entre 88.1 y 98.3 %.) La ecotoxicidad por kWh de las redes es indicativa (inventada, escalada con el GWP): este barrido muestra la sensibilidad del resultado a ese supuesto.

## 3. LCCA

Todo en USD. Golecha y Gan (2016) no declaran el año de los USD: no se aplica actualización por inflación.

### 3.1 Ec. 23 de Golecha y Gan (2016), p. 325

Con ρ = δ = 0, VTC = 1.33·τ₀·β·R (sin costo fijo). CIRCULA: `lcca.transport_cost_USD_t` con FC = 0, τ = 1.35, β = 0.20 USD/t·km, ida y vuelta y la distancia media de ida d = 2R/3. El coeficiente 1.33 del artículo es el redondeo de 4/3 = 2·(2/3): contra 4/3 la diferencia es 0.00 %; contra el 1.33 literal es 0.25 %.

| R (km) | VTC Ec. 23 con 4/3 (USD/t) | VTC Ec. 23 con 1.33 (USD/t) | CIRCULA (USD/t) | Diferencia con 4/3 (%) | Diferencia con 1.33 (%) | Página | Veredicto |
|---|---|---|---|---|---|---|---|
| 23 | 8.2800 | 8.2593 | 8.2800 | 0.00 | 0.25 | Ec. 23, p. 325 | Cumple |
| 50 | 18.0000 | 17.9550 | 18.0000 | 0.00 | 0.25 | Ec. 23, p. 325 | Cumple |
| 70 | 25.2000 | 25.1370 | 25.2000 | -0.00 | 0.25 | Ec. 23, p. 325 | Cumple |

Caso Leiva-González et al. (2025): τ = 1, sin retorno, 300 km → 64.29 USD/t frente a 64.29 publicados (p. 7). Con los valores por defecto (τ = 1.35, ida y vuelta, 30 km): 20.49 USD/t.

### 3.2 Reparto del LCC del ejemplo frente a Wang et al. (2013)

Ejemplo = configuración por defecto, solución de compromiso (T = 180 °C, t = 30 min, η_tr = 0.92); LCC = 179.2 USD por t de residuo seco. Wang et al. (Fig. 10, p. 74, REVISAR; biorrefinería FT, no HTC): materia prima 47 %, capital 33 %, catalizador 11 %, mantenimiento 7 %, vapor 2 %. Verificación cualitativa: materia prima + capital ≥ 50 % del LCC; informativa (otra tecnología, otro horizonte: 20 años frente al CAPEX anualizado de CIRCULA).

| Componente de CIRCULA | USD por UF | % del LCC | Referencia de Wang et al. |
|---|---|---|---|
| CAPEX anualizado | 52.59 | 29.3 | capital 33 % |
| Acopio + transporte (residuo) | 27.13 | 15.1 | materia prima 47 % |
| Electricidad | 32.46 | 18.1 | (no desglosada) |
| O&M (mano de obra + mantenimiento) | 30.57 | 17.1 | mantenimiento 7 % (solo) |
| Otros (agua, calor externo, reactivos, cenizas) | 36.45 | 20.3 | catalizador 11 %, vapor 2 % |

Materia prima + capital = 44.5 % del LCC (mantenimiento solo: 12.6 %). Veredicto cualitativo (≥ 50 %): **No cumple**; informativo.

## 4. Reproducibilidad

Resuelta: con seed = 42, la aplicación web y `reproduce_analysis.py --estricto` dan 0.00 % de diferencia en el frente de Pareto y en los intervalos de Monte Carlo. La CI (`.github/workflows/tests.yml`) lo comprueba sobre los paquetes generados en el navegador; aquí, la salida de una corrida local en CPython (`run_cli.py` con la configuración por defecto, luego `reproduce_analysis.py --estricto` sobre el .zip):

```
CIRCULA 0.1.0; el análisis original usó la versión 0.1.0 y la semilla 42.
Resumen de la reproducción:
  Nivel 1 (reevaluación determinista de las X guardadas, tol. 1e-9): OK; 519 soluciones del frente, compromiso y caso base
  Nivel 2 (Monte Carlo n = 2000 y Spearman, tol. 1e-6): OK
  Modo estricto (identidad, diferencia relativa máxima admitida 1e-12):
    Frente de Pareto: diferencia máxima 0.00 % (0.0e+00 relativa) OK
    Compromiso TOPSIS: diferencia máxima 0.00 % (0.0e+00 relativa) OK
    Intervalos de Monte Carlo: diferencia máxima 0.00 % (0.0e+00 relativa) OK
    Sensibilidad de Spearman: diferencia máxima 0.00 % (0.0e+00 relativa) OK
  Nivel 3 estricto (reejecución idéntica de NSGA-II): OK; 519 soluciones guardadas, 519 reproducidas.
RESULTADO: reproducción correcta.
```

Código de salida: 0 (Cumple).

# Modelo del Módulo 1: HTC + gasificación (especificación v0.1)

Este documento es la especificación que implementa `circula/model.py`, `lca.py` y `lcca.py`. También es la base
del apartado *Materials and Methods* que genera `report.py`. Cada coeficiente tiene una clave en
`catalog.PARAMS` con valor por defecto, unidad, fuente y estado (`status`: `verified`, `calibrated` = «calibrado con datos publicados», `literature` = valor de literatura de fuente secundaria, `convention` = ajuste o convención del modelo o `indicative` = pendiente de verificar; `verified` es verdadero para el primero y para las convenciones). Véase §12 y [ENTRENAMIENTO.md](ENTRENAMIENTO.md).

## Diferencia con el estudio de referencia

Leiva-González et al. (2025) usan un modelo **lineal** (LP) cuyos balances provienen de Aspen HYSYS (p. 4): el artículo
**no publica las ecuaciones de balance** ni los hiperparámetros de NSGA-II, y no incluye CAPEX ni análisis de
incertidumbre. Su transporte es 4.29 + 0.20 × 300 = 64.29 USD/t (p. 7) y el agua cuesta 0.00145 USD/kg (p. 7); el
factor 2.05 × 10⁻⁴ kg CO₂-eq/kJ es la «contribución a la energía requerida» (p. 8), que CIRCULA interpreta como
factor de red. CIRCULA no intenta
reproducir su simulación. Usa correlaciones abiertas, no lineales, con cada coeficiente trazable y editable, y
compara su caso equivalente con los resultados publicados (caso de validación `leiva2025`, `docs/CASOS.md`): 300 kg/h, 300 km,
0.21 USD/kWh y red de 2.05 × 10⁻⁴ kg CO₂-eq/kJ (0.738 kg/kWh). El costo publicado es 167.05 USD/h y el GWP es
179 kg CO₂-eq/h (p. 15).

## 1. Variables de decisión (vector `x`, 6 componentes)

| Símbolo | Clave | Rango por defecto | Unidad |
|---|---|---|---|
| T | `T_htc_C` | 180–250 | °C |
| t | `t_htc_min` | 30–60 | min |
| R_w | `water_ratio` | 5–10 | kg agua / kg biomasa seca (≙ biomasa:agua 0.1–0.2) |
| ε | `heat_recovery` | 0.0–0.85 | eficacia del intercambiador alimentación/producto |
| r | `water_recycle` | 0.0–0.7 | fracción del agua de proceso recirculada |
| η_tr | `eta_tr` | 0.50–0.95 | eficiencia de eliminación de DQO del tratamiento de efluentes (sexta variable; ver §6 y §9bis). Se admite η_tr = 0 (efluente sin tratar: sin electricidad, reactivos ni planta de efluentes); η_tr > 0.3 exige tratamiento avanzado (la ultrafiltración sola elimina 25–30 %) |

## 2. Caracterización del residuo

Entrada: humedad `M` (% b.h.); materia volátil, carbono fijo y cenizas (% b.s.); C, H, O, N, S (% b.s.);
`HHV` (MJ/kg b.s., opcional). Si falta `HHV`, se estima con Channiwala & Parikh (2002), con porcentajes en base
seca:
`HHV = 0.3491 C + 1.1783 H + 0.1005 S − 0.1034 O − 0.0151 N − 0.0211 A`.

El validador exige: VM + FC + A = 100 ± 1; C + H + O + N + S + A = 100 ± 2 (si O falta, se calcula por
diferencia); 0 ≤ M < 95.

Alimentación: `feed_kg_h` se interpreta según `process.feed_basis`. Con `"dry"` (por defecto, desde
`config_version` 2) es el caudal de sólidos secos: `m_ds = feed_kg_h` y el residuo tal como se recibe es
`F = m_ds / (1 − M/100)`. Con `"wet"` es el caudal tal como se recibe: `F = feed_kg_h` y `m_ds = F · (1 − M/100)`.
Las configuraciones con `config_version` 1 se leen con `"wet"`. La base seca compara residuos de distinta humedad con la
misma capacidad de materia seca.

## 3. HTC

**Severidad** (Overend & Chornet, 1987): `log R0 = log10( t · exp((T − 100)/14.75) )`, con t en min y T en °C.

**Rendimiento de hidrochar orgánico** (base seca sin cenizas, un paso por el reactor), función exponencial
decreciente de la severidad:
`Y_daf = y_inf + (y_0 − y_inf) · exp(−k_y · (log R0 − 3)) + b_r · r`
con valores por defecto y_0 = 0.85, y_inf = 0.30, k_y = 0.45 y **b_r = 0** (calibrables). El residuo puede traer su propio y_inf (propiedad del catálogo, editable en la interfaz); la cáscara de mazorca de cacao trae 0.57, ajustado a Landázuri et al. (2023) y Susanti et al. (2022) ([entrenamiento/27_rendimiento_cacao_cafe.md](entrenamiento/27_rendimiento_cacao_cafe.md) §4). En el rango por defecto,
Y_daf ≈ 0.43–0.68, coherente con el 50–60 % de rendimiento másico del estudio de referencia.
La recirculación actúa sobre el hidrochar solo mediante la reabsorción `r · k_acc` de los orgánicos disueltos (§6):
el aumento de rendimiento que se observa al recircular procede de esos mismos orgánicos, así que un `b_r` distinto
de 0 los contaría dos veces. El término se conserva para quien quiera calibrarlo como efecto adicional, con datos que
lo separen de la reabsorción. (Hasta la versión 0.3.0, b_r = 0.05.)

**Cenizas:** una fracción `a_ret` = 0.5 queda en el hidrochar y el resto pasa al agua de proceso.

**Gas HTC** (CO₂ principalmente): `g = g_0 + g_1 · (log R0 − 3)` en kg/kg daf (0.02 y 0.015 por defecto).
CO₂ biogénico.

**Orgánicos disueltos:** `L = 1 − Y_daf − g` (kg/kg daf). El validador exige L ≥ 0.

**Densificación energética** (no lineal): `ED = 1 + d_1 · (1 − Y_daf)^d_2`, con d_1 = 0.47 (**calibrado con datos publicados**) y d_2 = 1.2. d_1 se calibró con la ED de Urbanowska et al. (2020; 23.63/19.74 = 1.197 a 200 °C y 270 min; d_1 = 0.44 por separado) y de Mendecka et al. (2020; 27.82/21.83 = 1.274 a 260 °C y 180 min; d_1 = 0.50 por separado); el valor adoptado es el promedio y la validación cruzada (un estudio fuera) da un error medio de ED de ~2 % ([VALIDACION.md](VALIDACION.md)). El valor anterior, 0.9, daba ED = 1.40 y 1.50 frente a 1.197 y 1.274.
`HHV_char,daf = ED · HHV_daf`. El rendimiento energético es `EY = Y_daf · ED` y el validador exige EY < 1.

**Partición elemental (por kg daf alimentado).** Las retenciones en el hidrochar son fracciones del elemento
ALIMENTADO: C_char = min(0.80, C_daf · ED) como fracción másica del hidrochar (C retenido = Y_daf · C_char /
C_daf); H_char = 0.95 · H_daf; N retenido = n_ret (0.6) del N alimentado; S retenido = s_ret (0.5) del S
alimentado; O_char por diferencia (debe ser ≥ 0). El gas HTC es CO₂ (su C = 12/44 y su O = 32/44 de la masa del
gas). El resto de CADA elemento va a los orgánicos disueltos, cuya composición (C, H, O, N, S) se obtiene por
diferencia de ese elemento (no del total). Con ella: DQO teórica = 32·(x_C/12 + x_H/4 − x_O/32 − 3·x_N/56) + 1.5·x_S
(kg O₂/kg; N como NH₃, S como SO₄²⁻) y HHV del líquido por Channiwala y Parikh.

**Cierre energético de la conversión:** la energía química de los orgánicos disueltos se obtiene por diferencia
(`E_feed + ΔH_r = E_char + E_liq`; ΔH_r = 0 por defecto, conservador). El validador compara ese HHV implícito
(E_liq / masa_liq) con el HHV por composición (tolerancia `tol_HHV_liq` = 15 %) y con el intervalo 5–30 MJ/kg.
Si no coinciden, la combinación de parámetros es inconsistente y se rechaza con un mensaje que nombra d₁, d₂,
C_char_max, n_ret o s_ret. Con d₁ = 0.47, en el espacio de decisión por defecto (180–250 °C, 30–60 min, 5–10, ε 0–0.85, r 0–0.7, η_tr 0.5–0.95) el
error máximo observado es ≈ 2.3 % (mezcla de referencia) y ≈ 11.1 % (gallinaza, el máximo): la comprobación no falla con
los coeficientes por defecto en ninguno de los residuos del catálogo (`tests/test_verificacion.py`). El HHV implícito
de los orgánicos disueltos sube a 15–19 MJ/kg (antes 10–15) porque el hidrochar retiene menos energía.

**Deshidratabilidad (la HTC mejora el filtrado):** la humedad de la torta tras el filtrado (b.h.) depende de la
severidad: `M_f = m_lo + (m_hi − m_lo) · exp(−k_f · (log R0 − 3))`, con m_hi = 0.70, m_lo = 0.45 y k_f = 0.6
(`verified: false`; tendencia cualitativa de Funke y Ziegler, 2010, *Biofuels, Bioproducts and Biorefining*, 4,
160–177, doi:10.1002/bbb.198 [verificar]). Sustituye el 50 % fijo: a baja severidad hay que evaporar más agua.

**Presión:** saturación del agua según IAPWS (ecuación de Wagner y Pruss) más un margen de 10 %:
`p = 1.1 · p_sat(T)`.

## 4. Energía del HTC e integración térmica

- Calor sensible de la suspensión: `Q_s = (m_w · cp_w + m_ds · cp_b) · (T − T_0)`, con cp_w = 4.25 kJ/kg·K
  (promedio entre 25 y 250 °C), cp_b = 1.5 kJ/kg·K y T_0 = 25 °C. m_w incluye la humedad del residuo.
- Recuperación: el intercambiador contracorriente (capacidades caloríficas equilibradas) recupera `ε · Q_s`.
  NTU = ε / (1 − ε), `UA = NTU · C_min` y `A_HX = UA / U` (U = 0.5 kW/m²·K). Este término, no lineal, penaliza la
  inversión cerca del pinch.
- Restricción de aproximación: `(1 − ε)(T − T_0) ≥ ΔT_min` (10 K) → g₁(x) ≤ 0.
- Pérdidas del reactor: `Q_loss = f_loss · Q_s · (t / 30)` (f_loss = 0.03).
- Calor neto del HTC: `Q_htc = (1 − ε) · Q_s + Q_loss`.
- Separación y secado: filtrado hasta la humedad `M_f` de la torta (§3) y secado hasta 10 %;
  `Q_dry = m_evap · 2.6 MJ/kg / η_dry` (η_dry = 0.8).
- Electricidad: bomba de alta presión `W_p = (m_slurry / ρ) · (p − p_0) / η_p` (ρ = 1000 kg/m³, η_p = 0.6);
  equipos auxiliares `e_aux` = 25 kWh/t b.s.; soplante de aire de gasificación 0.02 kWh/kg aire; tratamiento de
  efluentes (sección 6).

## 5. Gasificación, quemador y generación de vapor

- Hidrochar seco al gasificador, con aire y ER = 0.3 (parámetro). Aire estequiométrico (kg/kg char, fracciones
  másicas): `A_st = 11.53 C + 34.34 (H − O/8) + 4.32 S`.
- Energía química del gas de síntesis: `E_syn = CGE · m_char · HHV_char`, con la eficiencia de gas frío
  dependiente de la calidad del hidrochar: `CGE = CGE_0 + c_ED · (ED − 1)`, CGE_0 = 0.60 (±15 %), c_ED = 0 por
  defecto, acotada a [0.4, 0.70]. CGE_0 y el techo salen de CGE medidas con aire en gasificadores autotérmicos
  (estado «literatura»). c_ED = 0 porque, con aire, ningún sólido carbonizado da más CGE que su biomasa cruda
  (Gunarathne et al., 2014: 70-80 % frente a 76 %; Umeda et al., 2019: 48.4 → 43.6 % a 800 °C y 81.4 → 81.2 % a
  1 000 °C); las pendientes positivas solo aparecen con vapor y calor externo (Zeng et al., 2021). El término se
  conserva como opción. Detalle en docs/entrenamiento/22_hidrochar_vs_crudo.md y
  docs/entrenamiento/21_cge_aire.md.
- El gas de síntesis se quema y genera vapor: `Q_steam = η_b · E_syn` (η_b = 0.85).
- Prioridad de uso: `Q_steam` cubre primero `Q_htc + Q_dry`. Si falta calor, se cubre con la fuente externa
  elegida (electricidad con η = 0.98, o gas natural con η = 0.90). Si sobra, se exporta como vapor y se acredita
  solo si `steam_credit = true` (sustitución de una caldera de gas natural).
- Opción `process.fixed.heat_integration`: `"internal"` (por defecto) es la prioridad anterior; `"none"` no integra
  el vapor propio: `Q_ext = Q_htc + Q_dry` (todo el calor viene de la fuente externa) y `Q_exp = Q_steam` (todo el vapor
  sale como producto, acreditado solo si `steam_credit = true`). Ambas respetan los balances: en cada una
  `Q_ext − Q_exp = Q_htc + Q_dry − Q_steam`, de modo que el cierre de energía es el mismo.
- Emisiones de combustión por kg de hidrochar: CO₂ biogénico (no se cuenta en el GWP; se informa aparte);
  SO₂ = 2 · S_char · (1 − s_capt); NOx (como NO₂) = (46/14) · N_char · f_NOx (f_NOx = 0.2); CH₄ y N₂O según IPCC
  (2006) para gases de biomasa (1 y 0.1 kg/TJ); PM2.5 = 0.0761 kg/GJ (con ciclón) y CO = 0.258 kg/GJ (U.S. EPA, 2003, AP-42 §1.6; caldera de
  madera como aproximación).
- CH₄ y N₂O se aplican sobre la energía del gas de síntesis quemado (E_syn); PM2.5 y CO, sobre la energía del
  hidrochar alimentado.
- Cenizas del gasificador y lodo del tratamiento de efluentes (las cenizas que pasan al agua) a disposición
  (transporte a 20 km, mismo costo y factor de relleno).
- Supuesto conservador: el agua recirculada vuelve fría (T₀) y se recalienta con el resto de la suspensión; no se
  acredita calor adicional por ella.

## 6. Efluente líquido

- Agua de proceso total `W = m_w`; purga `P = W · (1 − r)`; agua de reposición = purga − humedad del residuo
  (≥ 0).
- Carga orgánica de la purga: `DOC_kg = L · m_daf · (1 − r · k_acc)`, donde k_acc = 0.5 es la fracción que se
  reabsorbe al recircular. DQO = DQO teórica de la composición del líquido (§3; ≈ 0.5–0.9 kg O₂/kg). N en la purga = N del líquido · (1 − r · k_acc).
- Tratamiento (ultrafiltración + oxidación) con eficiencia de eliminación η_tr, **sexta variable de decisión**
  (0.50–0.95). Electricidad y reactivos por kg de DQO afluente: `e(η) = e_ref · f(η)` con
  `f(η) = ln(1/(1 − η)) / ln(1/(1 − 0.8))`; con e_ref tal que a η = 0.8 coinciden con 1.2 kWh y 0.15 USD por kg de
  DQO eliminada. `f` crece sin límite cuando η → 1. El CAPEX de la planta escala con el caudal de purga multiplicado
  por `f(η)` (exponente 0.6). Los residuales al agua (DQO, N y orgánicos) son proporcionales a (1 − η).
- Electricidad del tratamiento: `e_tr_kWh_kgCOD` = 1.2 kWh/kg de DQO eliminada (destrucción; ±70 % en Monte Carlo). Cota inferior de
  referencia: la ósmosis inversa de tres etapas de Lombardi et al. (2023, Tabla 2, p. 188) consume ≈ 0.33 kWh/kg de DQO separada
  (cálculo propio), pero solo concentra la DQO: el retenido sigue necesitando gestión. El ±70 % abarca ese valor.
- Emisiones al agua: COD residual, N residual y orgánicos residuales. La ecotoxicidad de agua
  dulce caracteriza los orgánicos residuales con factores USEtox de TRACI 2.2 (U.S. EPA, 2022; emisión a agua dulce):
  ácido acético 49.84, furfural 386.8 y fenol 933.1 CTUe/kg (verificados), ponderados por la especiación SUPUESTA
  `f_acids` = 0.90, `f_furans` = 0.05, `f_phenolics` = 0.05 (estado `literature`, **informada por datos publicados**, no calibrada con un ajuste: Urbanowska et al., 2020, Fig. 3 y
  Tabla 2, ácidos dominantes, fenoles ~5 % y sin furanos detectados; Corvalán et al., 2021, p. 30, ácido acético 29.07 y
  fenol 1.95 kg/t; sustituir por la medida del agua de proceso propia). Limitación: los compuestos identificados son solo ≈ 4–8 % de la
  DQO (> 90 % no identificada), y la hidroxiacetona y el 3-piridinol (38 % de lo cuantificado por Urbanowska) no entran en la especiación. `CF_mix = Σ f·CF` ≈ 111 CTUe/kg (antes 206 con 70/20/10).
  El supuesto de Mendecka et al. (2020; solo fenol y furfural) queda como escenario pesimista. El validador exige suma 1 y
  fracciones ≥ 0.

## 7. ACV: TRACI 2.1/2.2, siete categorías

Los factores de GWP, AP, smog, PM y ecotoxicidad son de TRACI 2.2 (U.S. EPA, 2022; hoja `traci_2_2.xlsx`, «Updated 3/2/2022»; extracto en `docs/data/traci_2_2_subset.csv`), idénticos a los de 2.1 para estas sustancias. Eutrofización es de TRACI 2.1 (Bare, 2012), porque TRACI 2.2 la sustituye por factores espaciales separados para agua dulce y agua marina (Henderson et al., 2021); sus cinco factores se verificaron en la hoja oficial de TRACI 2.1. Las emisiones de primer plano (combustión, transporte, efluente) se caracterizan con `catalog.TRACI`. Las de
segundo plano (electricidad, gas natural, transporte por t·km) usan factores por unidad para las siete categorías,
de `catalog.GRIDS` y `catalog.BACKGROUND`. El resultado se desglosa por etapa: transporte, HTC (calor y
electricidad), secado, gasificación/combustión, tratamiento de efluentes, emisiones del efluente y crédito de vapor
(si aplica). Estas son las *hotspots* de la Figura 1.

**Transporte del residuo.** Las emisiones usan t·km de ida con tortuosidad: `t·km = (t de residuo) · τ · d`, donde d es la distancia en línea recta de entrada (los factores por t·km de las
bases de datos ya incluyen el retorno vacío). Camión, por t·km: respaldo calculado con USLCI
(proceso «Transport, combination truck; short-haul; diesel powered», flota de EE. UU. de 2024, con su cadena de
proveedores) y TRACI 2.1, en las siete categorías: GWP 0.0875 kg CO₂-eq/t·km (método en
docs/entrenamiento/28_camion_uslci.md; contraste: 0.13 de Taskhiri et al., 2019, fuente secundaria). Gas natural, por MJ en PCS: respaldo calculado con fuentes abiertas para usar
cuando no haya dato local. La combustión sale de AP-42 §1.4 (U.S. EPA, calderas pequeñas sin control: CO₂, CH₄, N₂O, NOx,
CO, PM y SO₂) caracterizada con TRACI, y la cadena de suministro suma 8.8 g CO₂-eq/MJ (NETL; Khutal et al., 2024, GWP del
AR6). Resultado: GWP 0.060 kg CO₂-eq/MJ; AP, EP, smog y PM solo de combustión (cota inferior). ODP y ecotoxicidad del gas,
siguen siendo indicativas. Cenizas en relleno, por t: respaldo calculado con USLCI
(«Municipal solid waste landfilling of inert material», adaptado de WARM v16) y TRACI 2.1, sin su transporte (CIRCULA lo
cuenta con el camión): GWP 23.45 kg CO₂-eq/t; la ecotoxicidad no incluye lixiviados y queda pendiente
(docs/entrenamiento/29_cenizas_uslci.md).

**Redes de Chile, Colombia y Perú.** GWP oficial. AP, EP, smog, PM, ODP y ecotoxicidad: calculados con un método
híbrido, con dato nacional donde lo hay (emisiones de chimenea del RETC 2025 en Chile) y, si no, factores de ciclo de
vida por tecnología de la U.S. Electricity Baseline (Federal LCA Commons) con TRACI 2.1, ponderados con la generación
oficial (CEN 2025, XM 2024, MINEM 2024). La fuente se declara por país y categoría; la ecotoxicidad es una cota inferior
(docs/entrenamiento/30_red_cl_co_pe.md).
Ecuador continental y Galápagos: ODP y ecotoxicidad con el mismo método (USLCI por tecnología × producción de 2025 de
ARCONEL en el continente; en Galápagos, ODP de los motores ecuatorianos y ecotoxicidad con la razón ecotoxicidad/GWP
de la generación con petróleo de USLCI por el GWP oficial; docs/entrenamiento/31_red_ecuador_odp_ecotox.md).

## 8. LCCA (USD por unidad funcional)

- OPEX: compra y acopio de biomasa (USD/t b.h.), transporte (ver abajo), agua de reposición (USD/m³),
  electricidad (USD/kWh), calor externo, tratamiento de efluentes, disposición de cenizas y mano de obra
  (número de trabajadores × costo anual por trabajador ÷ producción anual).
- CAPEX por regla de escala (`C = C_ref · (S / S_ref)^n`, n = 0.6) para: reactor HTC (volumen = caudal
  volumétrico de suspensión × t / 0.8 de llenado), intercambiador (área), gasificador + caldera (potencia térmica
  del char), filtro + secador (agua evaporada) y planta de efluentes (caudal de purga). El CAPEX se anualiza con
  `CRF = i(1 + i)^n / ((1 + i)^n − 1)` y se suma un mantenimiento del `f_m` · CAPEX por año (5 %; Medina-Martos et al., 2020). Los costos de
  referencia son indicativos y se marcan como tales.
- Crédito opcional por vapor exportado.
- **Transporte del residuo** (Golecha y Gan, 2016, Tabla 2 y Ec. 23, p. 325): costo por tonelada = `FC + β · τ · d · k_rt`, con
  FC = 4.29 USD/t (carga y descarga), β = 0.20 USD/t·km, tortuosidad τ = 1.35 (`tortuosity`; en el artículo τ₀ decrece con el radio,
  CIRCULA usa τ₀ constante), d la distancia de ida EN LÍNEA RECTA (`transport_km`; τ la convierte en distancia por carretera) y `k_rt` = 2 si `transport_roundtrip` es verdadero (ida y
  vuelta: β se aplica a los km recorridos) o 1 si no. Con ρ = δ = 0 y d = 2R/3, `FC = 0` reproduce la Ec. 23, VTC = 1.33·τ₀·β·R (1.33 es el
  redondeo de 4/3; diferencia 0.00 % con 4/3 y 0.25 % con 1.33; `docs/VALIDACION.md`). El caso `leiva2025` fija τ = 1 y `transport_roundtrip`
  = falso para reproducir sus 64.29 USD/t (los valores de Leiva-González coinciden con los de Golecha y Gan (2016) y cita la ref. [2], sin tortuosidad ni retorno). El año de los USD no se
  declara y no se aplica actualización por inflación. El transporte de cenizas conserva `β · ash_km` sin tortuosidad.

## 9. Objetivos y restricciones

- f₁ = LCC (USD/UF), siempre.
- f₂ = GWP (kg CO₂-eq/UF) o Ecotox (CTUe/UF), según `optimization.objective2`.
- Restricciones g(x) ≤ 0: aproximación del intercambiador (sección 4); HHV implícito de los orgánicos en rango;
  L ≥ 0; sólidos en la suspensión ≤ 25 %.

## 9bis. Conflictos entre objetivos

La primera versión del modelo (5 variables, 50 % de humedad de torta fija, CGE = 0.70 constante, η_tr fijo) daba
un frente degenerado: todas las variables mejoraban LCC y GWP en la misma dirección (baja severidad, máxima
recirculación), porque la electricidad del tratamiento de efluentes domina ambos objetivos. Se añadieron tres
mecanismos con base cualitativa en la literatura (todos `verified: false`):

1. **Deshidratabilidad dependiente de la severidad** (§3): la baja severidad exige más secado.
2. **CGE dependiente de ED** (§5): opción para un hidrochar más gasificable; desactivada por defecto (c_ED = 0) porque las medidas con aire no la respaldan.
3. **η_tr como variable de decisión** (§6): más eficiencia reduce los residuales al agua (EP y ecotoxicidad) pero
   cuesta más, de forma no lineal. Esto genera el conflicto LCC–Ecotox/EP.

TOPSIS usa la normalización vectorial de Hwang y Yoon (1981): divide cada objetivo por la norma euclídea de sus
valores en el frente y conserva las diferencias proporcionales, así que pesa más el objetivo con mayor variación
relativa (en el cacao de Ecuador, el ECOTOX varía un factor 13 en el frente y el LCC un factor 1.26).
`pipeline.topsis_sensitivity` reelige el compromiso, sin reoptimizar, con normalización min-max y con pesos 0.75/0.25 y
0.25/0.75; Resultados 3.4 informa de esos puntos.

Con GWP como segundo objetivo el frente puede seguir siendo casi degenerado (el GWP del efluente crece con η_tr
igual que el costo). `pipeline.run()` lo detecta (menos de 5 soluciones distintas, o un rango relativo de f1 o f2
menor de 2 % a lo largo del frente), emite un aviso y escribe en Resultados que los objetivos no están en conflicto
significativo, en lugar de presentar el compromiso TOPSIS como un intercambio real. La correlación de Spearman
entre f1 y f2 se calcula sobre diseños factibles muestreados al azar en el ESPACIO DE DISEÑO (no sobre el frente,
donde ρ = −1 por construcción): con los valores por defecto, ρ ≈ +0.96 para GWP (objetivos alineados) y
ρ ≈ −0.55 para ECOTOX (conflicto real).

## 10. Validador físico (se ejecuta en el caso base, en todo el frente de Pareto y en el compromiso)

- (a) Cierre de cada elemento C, H, O, N, S: alimentación = hidrochar + gas HTC + líquido a la purga, con la masa de
  cada elemento calculada desde la composición de cada corriente (error < 0.1 %); las fracciones de cada corriente
  suman 1.
- (b) Coherencia energética: HHV del líquido implícito en el balance frente al HHV por composición (Channiwala), con
  tolerancia `tol_HHV_liq` (15 %). Puede fallar; el mensaje indica d₁, d₂, C_char_max, n_ret o s_ret.
- (c) Las fracciones elementales del líquido (por diferencia de cada elemento) deben ser ≥ 0; si C_liq < 0, el
  hidrochar retiene más C del que entra.
- (d) Cierre global de masa (entradas: residuo húmedo + agua de reposición + aire; salidas: gas HTC + gases de
  combustión + cenizas + lodo + purga + vapor del secado; error < 0.1 %) y de energía: E_residuo + calor externo =
  vapor exportado + energía de los orgánicos de la purga + pérdidas (reactor, calor sensible no recuperado,
  secador, gasificador (1 − CGE), caldera (1 − η_b), conversión del calor externo); error < 1 %. La electricidad se
  disipa como calor de baja calidad y se excluye de ambos lados; ΔH_r no es término de entrada (es calor
  suministrado que queda en los orgánicos).
- Plausibilidad: rendimientos entre 0 y 1; EY < 1; HHV de los orgánicos entre 5 y 30 MJ/kg; presión ≤ 50 bar;
  caudales no negativos.
- Cada incumplimiento devuelve un mensaje en español que dice qué parámetro revisar.

## 11. Incertidumbre y sensibilidad

Monte Carlo con distribuciones triangulares sobre los parámetros escalares de `catalog.PARAMS` marcados
`uncertain: true`. Cada parámetro tiene su propio ±% por defecto según su fuente: precios ±20 %; factores de
emisión de la red ±15 %; coeficientes de rendimiento ±10 %; fracciones de especiación `f_furans` y `f_phenolics` ±50 % (`f_acids` = 1 − el resto, comprobado ≥ 0); costos de referencia del CAPEX ±30 %. `grid_mult` y `background_mult` son
multiplicadores comunes (totalmente correlacionados entre categorías). El análisis se evalúa en
la solución de compromiso de TOPSIS y reporta media, DE e intervalo de incertidumbre del 95 % (percentiles 2.5–97.5) de LCC, GWP, Ecotox y
las demás categorías. La sensibilidad global usa el ρ de Spearman de cada parámetro frente a f₁ y f₂.

## 11bis. Ruta alternativa: gasificación directa (sin HTC)

`model.evaluate(X, dict(p, route="direct"))`; `pipeline.direct_route` y `pipeline.moisture_curve`.

- Mismo residuo, ubicación, precios, red, gasificador, quemador, caldera, emisiones y supuestos de planta.
- Sin HTC: Y = 1, ED = 1 (CGE = CGE₀), sin gas HTC, sin orgánicos disueltos, sin suspensión, reactor, intercambiador,
  bomba ni efluente; a_ret = 1 (todas las cenizas al gasificador). CAPEX de reactor, intercambiador y planta de
  efluentes = 0.
- Secado: toda la humedad del residuo va al secador hasta `dried_moisture`; si el residuo ya es más seco, no se
  seca. El calor de secado se cubre con el vapor de la caldera y, si no basta, con la fuente externa elegida.
- Electricidad auxiliar `e_aux_kWh_t` por tonelada seca igual que en la ruta HTC (manejo, molienda, alimentación).
- Sin variables de decisión (punto fijo). Monte Carlo con las mismas muestras que el compromiso HTC (números
  aleatorios comunes); `p_htc_better[k]` = fracción de pares factibles en que el HTC da menos.
- Curva por humedad (10-90 %, cada 5 % para la figura): misma composición seca y mismo caudal de sólidos secos que el
  caso; el HTC en las variables de decisión del compromiso, sin reoptimizar. Cruces: cambios de signo en una malla de
  1 %, refinados por bisección, todos con su dirección; intervalo del 95 % repitiendo el cálculo en cada simulación de
  Monte Carlo. Se informa también la humedad desde la que la ruta directa necesita calor externo.
- Escenario de fuente de calor externo (`pipeline.heat_source_scenario`): ambas rutas en el mismo diseño y la curva por
  humedad, repetidas con la otra fuente (electricidad ↔ gas natural), sin Monte Carlo. Solo cambia la ruta que no cubre
  su secado y su HTC con el vapor propio; en el cacao de Ecuador, con electricidad la directa cuesta más que el HTC y
  con gas natural cuesta menos, así que la Table 6 y la Figura 6 muestran ambas fuentes.
- La electricidad auxiliar de la ruta directa se asigna a la etapa de gasificación.
- Limitaciones: la eficiencia de gas frío de la biomasa sin tratar es CGE₀, sin validar todavía con datos
  publicados de gasificación directa del mismo residuo; no se modela el desaguado mecánico previo ni la
  peletización; la química de cenizas (aglomeración y escorificación por K) queda fuera de la 1.0.

## 12. Estado de los parámetros

Cada parámetro de `catalog.PARAMS` tiene un `status`: **verified** (contrastado con la fuente primaria), **calibrated**
(«calibrado con datos publicados» del entrenamiento: `d1`), **literature** (valor informado por la literatura: los parámetros de
transporte de Golecha y Gan, 2016, y `f_acids`), **convention** (ajuste o convención del modelo sin medida detrás, como la
temperatura de referencia o la eficiencia del calentamiento eléctrico; `verified` es verdadero porque no espera una fuente externa)
o **indicative** (pendiente de verificar, incluidas `f_furans` y `f_phenolics`; es lo único que el pipeline señala con el aviso
«verified = false»). Un valor propio del residuo que este trae verificado (el y∞ del cacao) sale con la fuente del residuo y el
estado **calibrated**. La interfaz lo muestra en la ayuda de cada campo y en la tarjeta del
caso («Parámetros del modelo calibrados con datos publicados»); el borrador, en la columna «Verified» de la Table 2. Las verificaciones
(MAPE, jerarquía de etapas, LCCA) están en [VALIDACION.md](VALIDACION.md) y se regeneran con `python run_cli.py --verificar`.

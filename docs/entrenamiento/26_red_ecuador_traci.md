# Red de Ecuador continental: AP, EP, smog y PM calculados con datos publicados (2026-12-03)

CIRCULA tenía para la red «EC» (S.N.I., 2025) solo el GWP con fuente oficial; las demás categorías eran indicativas
(AP y ODP con la razón respecto al GWP del mix de 2012; EP, smog, PM y ecotoxicidad escaladas desde valores
genéricos). Esta nota documenta el cálculo de AP, EP, smog y PM con inventarios y estadísticas publicados. Es la
vía 3 de la «Búsqueda de fuentes TRACI para la red de Ecuador» de [23_precios_ecuador.md](23_precios_ecuador.md).

**Estado: «calculado con datos publicados»** (etiqueta verde azulada en la interfaz; «Calculated from published data» en la
Tabla S1). CIRCULA lo calcula con un método documentado y reproducible, pero ninguna fuente primaria reporta el valor.
No es «verificado». ECOTOX y ODP de la red EC: calculados después con USLCI × mix de 2025 (31_red_ecuador_odp_ecotox.md).

Reproducible con `python3 docs/entrenamiento/red_ecuador_traci.py` (solo biblioteca estándar). Los valores del catálogo
son los `total` del script a 4 cifras significativas; `tests/test_pipeline.py` comprueba que coinciden.

## 1. Fuentes

| Dato | Fuente | Dónde |
|---|---|---|
| Emisiones directas por kWh bruto de FO-SP, FO-ICE, NG-GT y D-GT (SO2, NOx, CO, PM, fosfato al agua) | Ramirez et al. (2019), Energy Policy 125, 467-477 | Tabla 2 (promedios) |
| Resultado de ciclo de vida CML-IA por kWh (AP, EP, POCP) de esas cuatro tecnologías | Ramirez et al. (2019); idéntico en Ramirez et al. (2020), RSER 134, 110373 | Tabla 4 |
| Hidroelectricidad de embalse (H-D), CML-IA por kWh | Ramirez et al. (2020), RSER 134, 110373 | Tabla 4 |
| Producción bruta del S.N.I. 2025 por fuente (33 964.78 GWh) | ARCONEL, Estadística del Sector Eléctrico Ecuatoriano 2025 | Tabla 4 |
| Generación con gas natural 2025 (486.24 GWh) | CENACE, Informe Anual 2025 | Fig. 1.7 |
| Factores TRACI | Catálogo de CIRCULA (`circula.catalog.TRACI`) | — |
| Factores CML-IA baseline (AP: SO2 1.2, NOx 0.5; EP: NOx 0.13, PO4 1) | Guinée et al. (2002), solo para la razón de ciclo de vida | — |

## 2. Método en 6 pasos

1. **Emisiones directas** por kWh bruto de cada tecnología térmica ecuatoriana (Ramirez et al., 2019, Tabla 2,
   promedios). El artículo declara como unidad funcional «1 kWh net electricity», pero el combustible por kWh de la
   Tabla 2 y el ADPf de la Tabla 4 (10.4, 7.40, 10.0 y 10.5 MJ) coinciden con el consumo térmico **bruto** de la
   Tabla 3; se toman las dos tablas como brutas. Como el factor del paso 3 es un cociente entre ellas, la base se
   cancela.
2. **Caracterización con TRACI** del catálogo: AP (SO2, NOx), EP (NOx y fosfato al agua como P), smog (NOx, CO) y PM
   (PM, SO2, NOx, CO). El material particulado total se trata como PM2.5 (cota superior).
3. **Cadena de suministro** (extracción, refinación y transporte del combustible, construcción): factor de ciclo de vida
   por tecnología = resultado de ciclo de vida CML-IA de la Tabla 4 / mismas emisiones directas caracterizadas con
   CML-IA baseline. Smog y la parte secundaria del PM (SO2, NOx, CO) usan el factor de AP (mismos precursores de
   combustión). El PM primario de chimenea no se multiplica: el factor de AP sale solo de SO2 y NOx.
4. **Ponderación** con la producción bruta 2025 del S.N.I. por tecnología: MCI a FO-ICE; turbovapor a FO-SP; turbogás a
   NG-GT en la fracción de gas natural (CENACE, 486.24 GWh) y a D-GT en el resto.
5. **Hidroelectricidad:** su parte relativa en cada categoría se toma igual a la que tiene en CML-IA con los resultados
   de embalse H-D de Ramirez et al. (2020), Tabla 4 (cota superior: no se separa la pasada). Smog con POCP y PM con AP.
   Se usa la Tabla 4: el texto del mismo artículo cita otro estudio con 0.02 g SO2-eq y 0.06 g PO4-eq por kWh, que
   no son los resultados propios de los autores.
6. **Denominador:** producción bruta del S.N.I. 2025 (33 964.78 GWh), el mismo que el factor oficial de GWP. Sin
   importaciones (1.8 %), como el factor oficial. Eólica, solar, biomasa y biogás: sin carga en estas categorías.

## 3. Resultados

Por tecnología térmica (por kWh generado por esa tecnología, con cadena de suministro):

| Tecnología | Parte de la producción | Factor de ciclo de vida AP / EP | AP (kg SO2-eq) | EP (kg N-eq) | Smog (kg O3-eq) | PM (kg PM2.5-eq) |
|---|---|---|---|---|---|---|
| FO-SP (turbovapor) | 0.0515 | 1.12 / 1.65 | 1.180e-2 | 2.033e-4 | 7.695e-2 | 1.263e-3 |
| FO-ICE (MCI) | 0.0744 | 1.18 / 1.21 | 9.178e-3 | 3.748e-4 | 2.045e-1 | 6.580e-4 |
| NG-GT (turbogás, gas) | 0.0143 | 1.04 / 1.09 | 2.254e-3 | 1.182e-4 | 6.308e-2 | 8.189e-5 |
| D-GT (turbogás, diésel) | 0.0131 | 10.31 / 15.07 | 1.768e-3 | 8.211e-5 | 3.144e-2 | 1.481e-4 |

Fracción térmica del S.N.I. 2025: 0.1534. Fracción de la hidro en el total: AP 2.33 %, EP 6.55 %, POCP (smog) 2.56 %.

Por kWh del S.N.I. (total):

| Categoría | Térmico, solo directo | Térmico con cadena | **Total S.N.I.** (catálogo, 4 cifras) |
|---|---|---|---|
| AP (kg SO2-eq/kWh) | 1.1513e-3 | 1.3462e-3 | **1.378e-3** |
| EP (kg N-eq/kWh) | 3.0956e-5 | 4.1135e-5 | **4.402e-5** |
| Smog (kg O3-eq/kWh) | 1.7301e-2 | 2.0498e-2 | **2.104e-2** |
| PM (kg PM2.5-eq/kWh) | 1.0980e-4 | 1.1713e-4 | **1.199e-4** |

### Comparación con los valores indicativos anteriores

| Categoría | Antes (indicativo) | Ahora (calculado) | Cambio |
|---|---|---|---|
| AP | 1.487e-3 | 1.378e-3 | −7 % |
| EP | 4.686e-5 | 4.402e-5 | −6 % |
| Smog | 6.444e-3 | 2.104e-2 | ×3.3 |
| PM | 4.686e-5 | 1.199e-4 | ×2.6 |

AP y EP coinciden en orden de magnitud con los indicativos; smog y PM suben porque los valores genéricos escalados con
el GWP subestimaban el NOx y el material particulado de los motores y turbinas ecuatorianos.

### Referencias de contexto

- **Factor oficial 2024:** 0.1616 t CO2-eq/MWh (informe CTFE 2024, Tabla 15, p. 28), frente a 0.1113 de 2025. Indica
  cuánto varía el mix entre años (el peso de la generación térmica cambia con la hidrología); los cuatro valores
  calculados llevan la misma sensibilidad, que no se cuantifica aquí.
- **Tesis EPN** (Lazo Vásquez y Urbina Velasco, 2015; CML 2000; Agoyán y Paute): AP de 1.4-1.6e-5 kg SO2-eq/kWh. Confirma
  el orden de magnitud de la hidro, pero tiene incoherencias internas en EP y no se usa como fuente principal.

## 4. Limitaciones

a. **GWP y resto no son del mismo alcance.** El GWP oficial es de chimenea: sin cadena de suministro, sin metano de
   embalses y sin importaciones (IPCC 2006 por defecto, AR5). AP, EP, smog y PM incluyen la cadena de suministro.
b. **PM total tratado como PM2.5** (cota superior): la Tabla 2 no separa fracciones.
c. **D-GT** tiene un factor de ciclo de vida de 10-15 porque sus emisiones directas son muy bajas en la Tabla 2 y el
   resultado de ciclo de vida de la Tabla 4 no lo es; pesa el 1.3 % de la producción. Afecta sobre todo al smog y a
   la parte secundaria del PM.
d. **Hidro con valores de embalse** (cota superior; no se separa la pasada). Su parte es 2-7 % según la categoría.
e. **Sin biomasa ni biogás** (1.2 % de la producción: 370.72 + 42.94 GWh), y el inventario no trae NMVOC ni NH3.
f. **MCI asignado entero a FO-ICE** aunque unos 136 GWh son diésel. Contraste del fuel oil: asignado 4 277 GWh
   (MCI 2 528.09 + turbovapor 1 749.44) frente a 4 068 GWh de fuel oil + residuo del CENACE; diferencia de unos 209 GWh
   (5 %).
g. **Datos de las centrales de 2012** (Ramirez et al., 2019) aplicados al mix de 2025: no recogen mejoras ni
   degradación de los equipos.
h. **Factores CML-IA baseline** (Guinée et al., 2002) usados solo para la razón de ciclo de vida; la caracterización
   final es TRACI.
i. **Smog con el factor de ciclo de vida de AP**, no con uno propio de POCP. Calculado con CML-IA (SO2 0.048, NOx
   0.028, CO 0.027), el factor de POCP de FO-ICE sale menor que 1 (≈0.66): la caracterización de NOx de los autores
   no se puede reproducir con esos factores, y el de AP es más robusto.
j. **Sin pérdidas de transmisión y distribución.** El factor es por kWh bruto generado, igual que el GWP oficial;
   ARCONEL da para 2025 unas pérdidas de transmisión del 4.64 % y técnicas de distribución del 5.90 %. Por kWh
   entregado en media tensión los cuatro valores serían alrededor de un 11 % mayores (1 / (1 − 0.105)). El valor
   indicativo anterior de AP era por kWh distribuido (Ramirez et al., 2015), así que la base cambia.

ECOTOX sigue indicativo (genérico escalado con el GWP) porque el inventario de chimenea solo trae unos pocos metales y
omite la cadena de suministro. ODP sigue indicativo (razón ODP/GWP de Ramirez et al., 2015).

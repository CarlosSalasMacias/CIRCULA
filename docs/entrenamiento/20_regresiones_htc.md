# Lote 13: regresiones de rendimiento HTC (Vallejo, Li) y cinco artículos sin CGE (sin cambios en el catálogo)

PDF recibidos el 2026-12-02 como posibles fuentes de CGE con aire. Ninguno la da. Dos de ellos son regresiones sobre
bases de datos de carbonización hidrotermal y sirven para contrastar, sin ajustar nada, el submodelo HTC (`y0`, `y_inf`,
`k_y`, indicativos). Extracción con el buscador; ecuaciones copiadas de la imagen de las tablas (el texto del PDF pierde
los signos menos).

| Artículo | Tipo | Qué aporta | Uso |
|---|---|---|---|
| Vallejo F., Díaz-Robles L. A., Vega R., Cubillos F. (2020), *J. Energy Inst.* 93:1755-1762, doi:10.1016/j.joei.2020.03.006 | Regresión (MLR y árboles) sobre ~50 estudios, 70 biomasas, 500 corridas | Tabla 4: rendimiento másico y HHV del hidrochar en función de HHV₀, logR0, IP = (O+N+S)/C y H/C | Contraste del submodelo HTC (abajo) |
| Li L., Flora J. R. V., Caicedo J. M., Berge N. D. (2015), *Bioresour. Technol.* 187:263-274, doi:10.1016/j.biortech.2015.03.054 | Regresión sobre 340 puntos de literatura | Tabla 2: rendimiento, %C y energía del hidrochar; dependen del calentamiento del reactor (HT, HR, VR) | Sin uso cuantitativo (ver abajo) |
| Velásquez-Arredondo H. I., Ruiz-Colorado A. A., De Oliveira Junior S. (2010), *Energy* 35:3081-3087, doi:10.1016/j.energy.2010.03.052 | Balance de proceso de etanol (datos de laboratorio) | Raquis («flower stalk») de banano, Tabla 1: humedad 93.6 %, C 38.9, H 3.0, O 35.1, cenizas 23.0 %, HHV 13.53 MJ/kg (base del elemental no indicada) | Corroboración del raquis |
| Syamsiro M., Saptoadi H., Tambunan B. H., Pambudi N. A. (2012), *Energy Sustain. Dev.* 16:74-77, doi:10.1016/j.esd.2011.10.005 | Experimental, combustión de pellets | Cáscara de cacao secada al sol (Indonesia), Tabla 1: humedad 16.1, VM 49.9, FC 20.5, cenizas 13.5 %; HHV 17.0 MJ/kg | Sin uso (dispersión) |
| Mansur D., Tago T., Masuda T., Abimanyu H. (2014), *Biomass Bioenergy* 66:275-285, doi:10.1016/j.biombioe.2014.03.065 | Experimental, pirólisis | Cáscara de cacao: humedad 14.93 % (secada), C 42.78 % (base no indicada) | Sin uso |
| Tock J. Y., Lai C. L., Lee K. T., Tan K. T., Bhatia S. (2010), *Renew. Sustain. Energy Rev.* 14:798-805, doi:10.1016/j.rser.2009.10.010 | Revisión | Energía media de residuos de banano 13.1 MJ/kg; gasificación solo cualitativa | Sin uso |

El artículo de gasificación de estiércoles que el buscador encontró en la carpeta de PDF anteriores (Applied Energy,
2015; «energy conversion efficiency» 66.8-83.2 % con aire, 850 °C) calcula la eficiencia en equilibrio, no la mide:
tampoco sirve para `CGE_0`.

## 1. Contraste del submodelo HTC con Vallejo et al. (2020)

Ecuaciones de la Tabla 4 (sin el índice de reactividad, que necesita celulosa, hemicelulosa y lignina, no
disponibles en el catálogo):

    MY  [% b.s.] =  133.71 − 0.31857·HHV₀ − 9.2390·logR0 − 18.796·IP                (R²v 0.77; RMSE 5.93 %)
    HHV [MJ/kg]  = −10.534 + 1.0836·HHV₀ + 2.1694·H/C + 2.1545·logR0 − 1.0407·IP   (R²v 0.89; RMSE 1.91 MJ/kg)

MY se define como hidrochar seco / biomasa seca (su ec. 4), igual que `Y_db` de CIRCULA, y la severidad es la misma
(Tref = 100 °C, ω = 14.75, t en min). En su Tabla 2 los intervalos de H/C (0.31-1.58) y O/C (0.92-2.18) parecen
intercambiados; se usa H/C molar (1.3-1.7 en el catálogo), que da HHV razonables. Script:
[`contraste_regresiones_htc.py`](contraste_regresiones_htc.py) (8 residuos del catálogo, esquinas y centro del
dominio 180-250 °C y 30-60 min, Rw = 7, sin recirculación).

| | CIRCULA − Vallejo | Error de la regresión | Dentro de ±2·RMSE |
|---|---|---|---|
| Rendimiento seco | −11.7 puntos de media (−7 a −16) | RMSE 5.93 | 57 % de los puntos |
| HHV del hidrochar | −0.70 MJ/kg de media (+1.9 a −4.1) | RMSE 1.91 | 98 % de los puntos |

Lectura:

- **Rendimiento.** La pendiente con la severidad coincide (CIRCULA 8-10 puntos por unidad de logR0; Vallejo 9.24), pero
  el nivel de CIRCULA está unos 12 puntos por debajo en todo el dominio. Es el mismo sesgo que dio Missaoui et al.
  (2017) con orujo de oliva (sesgo relativo −11.8 %, MAPE 19.4 %; `10_missaoui_2017.md`): dos fuentes independientes apuntan a que `y0` e `y_inf`
  subestiman el rendimiento. El efecto en CIRCULA es conservador en la masa de hidrochar, pero no en la energía del
  líquido: menos sólido implica más orgánicos disueltos (DQO).
- **HHV del hidrochar.** Dentro del error de la regresión casi siempre, pero con otra forma: CIRCULA lo sobrestima a
  baja severidad (+0.6 a +2.0 MJ/kg) y lo subestima a alta (−2.4 a −4.1 MJ/kg a 250 °C y 60 min). Es consecuencia del
  acoplamiento ED = 1 + d₁(1 − Y)^d₂: con rendimientos bajos, ED crece poco con la severidad. Con el `d₁` calibrado
  (Urbanowska, Mendecka, Missaoui) la ED a severidad alta está validada en esos tres puntos.
- **No se recalibra.** Vallejo es una regresión con RMSE de 6 puntos sobre materiales muy diversos, no una medida de
  estos residuos. `y0`, `y_inf` y `k_y` siguen indicativos. Si se decide moverlos, subir `y0` e `y_inf` cambia también
  ED (por el acoplamiento) y obliga a recalibrar `d₁` contra los mismos tres estudios: es una decisión de modelo, no
  de catálogo.

## 2. Li et al. (2015): sin uso cuantitativo

Sus regresiones dependen del tiempo de calentamiento, la velocidad de calentamiento y la fracción de llenado del
reactor, que CIRCULA no modela. Evaluada en los promedios de su propia base de datos (HR 28 °C/min, HT 81 min, VR 0.40,
18 % de sólidos), la ecuación de rendimiento da 95-137 %, y la de energía cientos de kJ/g (el término 25.25·HR domina).
Con los coeficientes tal como están impresos no sirve fuera de su base de datos. Útil solo como cualitativa: las
condiciones de proceso pesan más en el rendimiento y la composición del residuo más en el HHV (su Tabla 4).

## 3. Residuos: corroboraciones sin cambios

- **Raquis de banano (Velásquez-Arredondo, Colombia).** C 38.9 % y cenizas 23.0 % corroboran a Díaz Molina et al. (2024;
  39.09 y 25.92). H (3.0 frente a 4.75) y O (35.1 frente a 28.60) difieren. La humedad del raquis fresco (93.6 %)
  corrobora la del catálogo (90.41 %). Su HHV de 13.53 MJ/kg es coherente con su propio elemental
  (Channiwala-Parikh 13.0), no con el de Díaz Molina (15.72): combinado con esa composición viola la restricción de
  coherencia energética del líquido en el 100 % del dominio (`factible.py`). El catálogo mantiene el HHV calculado.
- **Cáscara de cacao (Syamsiro; Mansur).** Syamsiro, en base seca: cenizas 16.1 %, VM 59.5 %, FC 24.4 % (catálogo 9.50,
  80.13 y 10.37; Villasana et al., 2023). La diferencia es de origen y preparación (Indonesia, secada al sol), no
  corregible. Mansur no indica la base del C (42.78 %). Ninguno cambia el catálogo.

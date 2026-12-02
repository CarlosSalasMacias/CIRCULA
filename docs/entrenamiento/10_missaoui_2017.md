# Missaoui et al. (2017): HTC de orujo de oliva seco a 30 min (tercer punto en el dominio)

Fuente: Missaoui, A., Bostyn, S., Belandria, V., Cagnon, B., Sarh, B., & Gökalp, I. (2017). Hydrothermal carbonization
of dried olive pomace: Energy potential and process performances. *Journal of Analytical and Applied Pyrolysis, 128*,
281-290. https://doi.org/10.1016/j.jaap.2017.09.022 (PDF `S0165237017303893`). Cifras literales de la capa de texto
(tablas limpias). Reactor discontinuo de 50 mL; calentamiento ~6 °C/min y enfriamiento ~4 °C/min (p. 284, Fig. 1); el
tiempo de residencia cuenta desde que se alcanza la temperatura. Rendimiento másico sobre la biomasa seca introducida
(Ec. 1); ED = HHV del hidrochar seco / HHV del DOP seco (Ec. 2); EY = MY·ED (Ec. 3).

## Materia prima (Tabla 1, p. 283)

Humedad 7.4 %; VM 74.2; FC 16.1; cenizas 2.3 % (suman 100 con la humedad: base tal como se recibe). C 53.5 ± 0.2;
H 6.8 ± 0.1; N 1.1 ± 0.1; O 38.6 ± 0.3 (por diferencia); S n.d. (< 0.1 %): C + H + N + O = 100, es decir sin cenizas
(se toma como daf). Extractivos 18.6 ± 3.3; hemicelulosa 39.4; celulosa 12.6; lignina ácido-insoluble 29.3 %.
**HHV 22.5 MJ/kg (muestra seca).**

En CIRCULA (base seca): cenizas 2.3/0.926 = 2.48 %; VM 80.13; FC 17.39; C, H, N, O = valores × (1 − 0.0248).

## Hidrochar (Tablas 3 y 4, pp. 285-286)

| t (min) | T (°C) | DOP/agua | MY (%) | HHV (MJ/kg) | ED | EY (%) | C | H | N | O |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 215 | 1/6 | 66 | 24.9 | 1.1 | 73 | 62.3 | 7.1 | 1.4 | 29.2 |
| 5 | 215 | 1/6 | 70 | 25.6 | 1.1 | 77 | 61.2 | 6.8 | 1.5 | 30.5 |
| 30 | 215 | 1/6 | 69 | 26.8 | 1.2 | 83 | 64.0 | 7.0 | 1.5 | 27.6 |
| 60 | 215 | 1/6 | 66 | 26.5 | 1.2 | 79 | 63.3 | 6.8 | 1.3 | 28.5 |
| 120 | 215 | 1/6 | 61 | 26.2 | 1.2 | 73 | 65.2 | 6.5 | 1.4 | 26.8 |
| 30 | 180 | 1/6 | 71 | 24.1 | 1.1 | 78 | 57.8 | 6.7 | 1.6 | 33.9 |
| 30 | 200 | 1/6 | 67 | 25.0 | 1.1 | 74 | 60.7 | 6.6 | 1.4 | 31.2 |
| 30 | 230 | 1/6 | 63 | 26.1 | 1.2 | 76 | 64.8 | 6.7 | 1.2 | 27.2 |
| 30 | 250 | 1/6 | 56 | 27.6 | 1.2 | 67 | 67.8 | 6.5 | 1.4 | 24.3 |
| 30 | 215 | 1/10 | 62 | 26.1 | 1.2 | 74 | 62.1 | 6.8 | 1.3 | 29.9 |
| 30 | 215 | 7/30 | 67 | 26.3 | 1.2 | 80 | 63.6 | 6.9 | 1.4 | 28.2 |
| 30 | 215 | 3/10 | 67 | 26.5 | 1.2 | 80 | 64.6 | 6.9 | 1.5 | 26.9 |
| 30 | 215 | 1/2 | 64 | 26.3 | 1.2 | 77 | 62.3 | 6.8 | 1.2 | 29.6 |

Cenizas del hidrochar (Tabla 2, p. 284): 0.1-1.8 % (< 0.1 a 200 °C). En el dominio de CIRCULA (30-60 min, 180-250 °C)
entran 10 condiciones (las de 30 min y la de 60 min); 0, 5 y 120 min quedan fuera.

## Uso en CIRCULA

- **Tercer punto de calibración en el dominio** (215 °C, 30 min, 1:6; ED = 26.8/22.5 = 1.191): el d₁ que reproduce su
  ED es 0.483, entre Urbanowska (0.441) y Mendecka (0.499). Se usa como **validación fuera de muestra** de d₁ = 0.47
  (calibrado sin él), no para recalibrar.
- HHV del hidrochar en las 10 condiciones del dominio: verificación independiente.
- Rendimiento másico: CIRCULA lo subestima (≈ −5 a −23 %); el DOP tiene 18.6 % de extractivos (aceite residual) que
  quedan en el sólido. Informativo; los coeficientes de rendimiento (`y0`, `y_inf`, `k_y`) siguen indicativos.

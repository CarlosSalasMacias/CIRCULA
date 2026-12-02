# Lote de catálogo 9: estiércol bovino (Maglinao et al., 2015; Shen et al., 2015; Wang et al., 2011)

PDF recibidos el 2026-12-02, localizados a partir de las revisiones de Maj (2022) y Font-Palma (2019) (lote 8).
Extracción con el buscador; la Tabla 1 de Maglinao se contrastó con el PDF.

## 1. Fuentes

- Maglinao A. L. Jr., Capareda S. C., Nam H. (2015). Fluidized bed gasification of high tonnage sorghum, cotton gin
  trash and beef cattle manure: evaluation of synthesis gas production. *Energy Convers. Manag.* 105:578-587.
  doi:10.1016/j.enconman.2015.08.005. Vacuno de carne, Texas A&M Beef Center; n = 3.
- Shen X., Huang G., Yang Z., Han L. (2015). Compositional characteristics and energy potential of Chinese animal
  manure by type and as a whole. *Appl. Energy* 160:108-119. doi:10.1016/j.apenergy.2015.09.034. 139 muestras de
  vacuno de carne y 217 de lechero (2011-2013), media ± DE, base seca salvo la humedad.
- Wang L., Shahbazi A., Hanna M. A. (2011). Characterization of corn stover, distiller grains and cattle manure for
  thermochemical conversion. *Biomass Bioenergy* 35:171-178. doi:10.1016/j.biombioe.2010.08.018. Una muestra compuesta
  de estiércol fresco (Nebraska).

## 2. Cambios en el catálogo

| Propiedad | Antes (indicativo) | Maglinao (Tabla 1, b.s.) | Shen, carne (Tabla 1) | Wang (Tabla 1) | Ahora |
|---|---|---|---|---|---|
| Humedad (% b.h.) | 70.0 | 13.08 (tal como se recibe, secado) | 75.66 ± 7.82 | 70.7 (fresco) | **75.66** (Shen) |
| VM / FC / cenizas (%) | 66 / 12 / 22 | 59.05 / 11.15 / 29.80 | 64.58 / 13.73 / 22.64 ± 11.88 | 52.0 / — / 37.2 | **Maglinao** |
| C / H / N / S (%) | 38.5 / 5.2 / 2.4 / 0.5 | 35.40 / 5.04 / 1.79 / 0.40 | 37.64 / 5.26 / 2.16 / 0.59 | daf | **Maglinao** |
| O (%, por diferencia con cenizas) | 31.4 | 27.58 | 31.90 | daf | 27.57 (cierra a 100) |
| HHV (MJ/kg b.s.) | Channiwala-Parikh | 15.93 ± 0.26 (ASTM D5865, Parr 6200) | 15.21 (Tabla 4; ASTM E711) | 13.3 (Parr 1241) | **15.93** |
| Densidad aparente (kg/m³) | 400 | — | — | 780 (tras secado) | 411 (Landry et al., 2004; lote 10) |

- **Por qué Maglinao para la composición:** es la única de las tres con próximo, elemental y HHV en bomba de la misma
  muestra, en base seca declarada y con sumas que cierran (próximo 100.00; elemental con cenizas 100.01). Las medias de
  Shen no cierran exactamente (próximo 100.95, elemental 100.19), porque son medias de 139 muestras de cada propiedad, y
  Wang da el elemental en base daf sin carbono fijo.
- **Representatividad:** la composición de Maglinao cae dentro de 1 DE de la media de Shen para cenizas, VM, C, H, N y S
  (lo comprueba `tests/test_model.py`). Cenizas de 22-37 % entre las tres fuentes: varían con la cama y con el suelo
  arrastrado; declarar como sensibilidad.
- **Coherencia:** Channiwala-Parikh da 14.8 MJ/kg (−7 % frente a la bomba). La coherencia energética del líquido se
  cumple en todo el dominio, también con las medias de Shen.
- **Humedad de otra fuente:** la de Maglinao (13 %) es la del estiércol ya secado; se usa la del estiércol fresco de
  Shen (139 muestras), corroborada por Wang (70.7 %). Con 75.7 % el residuo se carboniza tal cual cuando la razón
  agua/biomasa nominal es menor que 3.1.
- **Densidad:** Wang da 780 kg/m³ del estiércol seco, no del fresco que entra en la planta; sigue pendiente.

Residuos que siguen pendientes: densidad aparente del estiércol bovino, de la cáscara de cacao y del raquis de banano;
humedad de la gallinaza al retirarla.

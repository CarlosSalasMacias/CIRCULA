# Caso de estudio: cascarilla de café, supuestos de planta y fuentes candidatas (2026-12-03)

CIRCULA trata los datos de planta que solo conoce un operador como **supuestos de un caso de estudio**, es decir, de
una planta hipotética de referencia (`catalog.CASE_ASSUMPTIONS`). El borrador los declara en la sección 2.1 y analiza
la escala y el régimen de operación en la sección 3.7 y la Table 5. Esta nota reúne las fuentes candidatas para
justificar esos supuestos en un artículo sobre la cascarilla de café en Ecuador.

**Estado:** búsqueda bibliográfica preliminar.
- Los DOI se comprobaron en Crossref.
- **Ninguna cifra se ha contrastado todavía con el texto completo.** Vienen de resúmenes o de fragmentos de búsqueda
  y están marcadas NO VERIFICADO. No se ha cargado ninguna en el catálogo.

## Supuestos actuales y escenarios

| Dato de planta | Supuesto | Escenarios (Table 5) |
|---|---|---|
| Caudal | 1 000 kg/h de residuo húmedo | 500 y 2 000 kg/h |
| Horas de operación | 7 920 h/año (330 d × 24 h) | 4 000 h/año (estacional) |
| Distancia de acopio | 30 km en línea recta | Solo Monte Carlo |
| Precio del residuo | 5 USD/t b.h. | Monte Carlo ±20 % |
| Trabajadores | 3 equivalentes a tiempo completo | — |

## Fuentes candidatas

### Cascarilla por unidad de café (contrastado con el texto completo, 2026-12-03)

Las cuatro revisiones dicen lo mismo: la cascarilla es el residuo del beneficio **seco** y reúne piel, pulpa, mucílago y
pergamino (Esquivel y Jiménez 2012, p. 489; Hoseini et al. 2021, p. 2). En el beneficio húmedo el residuo es la pulpa,
que no es comparable.

| Fuente (página) | Cifra literal | Base | Fuente primaria citada |
|---|---|---|---|
| Murthy y Madhava Naidu 2012, p. 49 | «represents about 12% of the berry on dry-weight basis. About 0.18 ton of husk is produced from 1 ton of coffee fruits» | 12 %: base seca; 0.18: fruto (base no indicada) | Adams y Dougan (1981) |
| Janissen y Huynh 2018, pp. 110-111 | «0.5 and 0.18 t of coffee pulp (CP) and husk (CH) respectively per tonne of fresh coffee»; pulpa y cascarilla «29% and 12% of the overall coffee cherry (dry weight)» | 0.18: café fresco | Roussos et al. (1995) |
| Hoseini et al. 2021, p. 2 | «Every ton of fresh coffee cherry produces 0.12–0.18 tons of coffee husk with the dry method»; «≈12–18% of the dried fruit weight is coffee husk» | cereza fresca; fruto seco | Roussos et al. (1995); Monaco et al. (1977) |
| Murthy y Madhava Naidu 2012, p. 49 | «coffee husks/peel/pulp, comprise of nearly 45% cherry» | no indicada; agrupa pulpa y cascarilla | — |
| Murthy y Madhava Naidu 2012, p. 49 | humedad de la cascarilla «15.0% moisture» | tal como se recibe | Gouvea et al. (2009) |
| Hoseini et al. 2021, p. 6 | poder calorífico «18.34 MJ kg−1» | no indicada | Miito y Banadda (2017) |

- **Valor propuesto para CIRCULA:** 0.18 t de cascarilla por tonelada de cereza fresca (beneficio seco), con 0.12 como
  límite inferior en el análisis de sensibilidad. Base húmeda de la cascarilla: unos 15 % de humedad.
- **Fuente primaria leída (Roussos et al. 1995, p. 756):** «in the dry process 0.18 ton coffee husk is generated for
  every ton of fresh coffee cherries (Adams and Dougan 1981)». Roussos tampoco es la fuente original: cita a Adams y
  Dougan (1981), igual que Murthy y Madhava Naidu. Roussos da solo 0.18, no el intervalo 0.12-0.18 que le atribuyen
  Hoseini et al.; el 0.12 de Hoseini queda sin fuente identificada y se usa solo como límite de sensibilidad.
  Recomendación: citar «0.18 t por t de cereza fresca (Adams y Dougan, 1981, citado en Roussos et al., 1995)».
- **Mussatto et al. (2011)** no da fracción de cascarilla: trata la película plateada y el café molido usado
  (650 kg por tonelada de café verde, p. 666). No sirve para este caso.
- **Falta:** la relación entre cereza fresca y café oro. Ninguna de las cinco revisiones ni la documentación de la
  ESPAC la da (el manual solo trae rendimientos por hectárea de cada estado, que no son factores de conversión).

### Producción de café en Ecuador (fuentes oficiales leídas, 2026-12-03)

**Base:** la ESPAC publica el café en **grano oro** (café verde). El índice de los tabulados ESPAC 2024 titula la T15
«Superficie, producción y ventas, según región y provincia café (grano oro)». El manual ESPAC 2024 (Anexo 2) codifica
cinco estados primarios por especie (cereza fresca, cereza seca, pergamino oreado, pergamino seco, grano oro) y la
malla de validación convierte las unidades (Metodología ESPAC 2024, sección 4.5). La ESPAC excluye Galápagos.

| Fuente | Año | Superficie (ha) | Producción, grano oro (t) | Rendimiento (t/ha) |
|---|---|---|---|---|
| INEC, tabulados ESPAC 2024, T15 | 2024 | 23 494 plantada; 18 533 cosechada | 5 465 (ventas 5 335) | 0.29 (sobre cosechada) |
| INEC, T15, Manabí (solo + asociado) | 2024 | 3 426 plantada; 3 050 cosechada | 1 150 (933 + 217) | 0.38 |
| MAG, Panorama Agroestadístico, enero 2024 | 2022 | 36 398 | 7 966 | 0.27 |
| MAG, Panorama Agroestadístico, mayo 2025 | 2024 | 23 402 | 6 530 | 0.35 |
| MAG, Panorama Agroestadístico, septiembre 2026 | 2025 | 28 137 | 11 586 | 0.41 |

- **INEC y MAG no coinciden** para 2024 (5 465 frente a 6 530 t). La ficha del cultivo del MAG advierte que «desde el
  año 2018 la información de superficie, producción y rendimiento corresponde a datos generados por el MAG». Para el
  artículo se propone la cifra del INEC (operación estadística oficial con metodología publicada) y la del MAG como
  contraste.
- **Manabí** es la provincia con más producción de la Costa en 2024 (1 150 t de 1 253 t), el 21 % del total nacional.
- La T15 no separa arábigo de robusta ni el tipo de beneficio (seco o húmedo); solo la parte que se beneficia en seco
  genera cascarilla.
- Precio al productor (MAG-SIPA): café robusta en cereza, 17.03 USD/qq en enero 2024; entre 34.00 y 36.81 USD por
  quintal de unas 100 lb de enero a junio de 2025 (ficha del cultivo). Contexto, no entra en el modelo.

### Caudal de cascarilla que necesita la planta frente al disponible

Demanda de cascarilla tal como se recibe (caudal × horas):

| Escenario | kg/h | h/año | t/año |
|---|---|---|---|
| Base | 1 000 | 7 920 | 7 920 |
| Mitad | 500 | 7 920 | 3 960 |
| Doble | 2 000 | 7 920 | 15 840 |
| Estacional | 1 000 | 4 000 | 4 000 |

Sin la relación cereza/café oro, la oferta se expresa con *r* = t de cascarilla por t de café oro. La *r* necesaria
para cubrir la demanda es:

| Oferta (grano oro) | Base | Mitad | Estacional |
|---|---|---|---|
| Manabí, INEC 2024: 1 150 t | 6.9 | 3.4 | 3.5 |
| Nacional, INEC 2024: 5 465 t | 1.45 | 0.72 | 0.73 |
| Nacional, MAG 2025: 11 586 t | 0.68 | 0.34 | 0.35 |

- Con la cascarilla como el 12 % del peso seco de la cereza (Janissen y Huynh 2018, pp. 110-111; Murthy y Madhava
  Naidu 2012, p. 49), la cascarilla pesa menos que el grano, así que *r* de 3 a 7 es imposible. **La cascarilla de
  Manabí no alcanza para ningún escenario**, ni el de la mitad ni el estacional. A *r* = 1, Manabí daría unos
  1 150 t/año, es decir unos 145 kg/h durante 7 920 h.
- El caso base (1 000 kg/h) exige toda la cascarilla del país o más, y además que todo el café se beneficie en seco.
- **Decisión de los autores (2026-12-03): combinar (a) y (b).** Se mantiene 1 000 kg/h como planta de referencia
  genérica, comparable con los análogos, y se añade el escenario «Oferta de Manabí» (catalog.REGIONAL_SUPPLY), que
  solo aparece con cascarilla de café en Ecuador continental: 1 150 t/año repartidas en las horas del caso
  (145 kg/h a 7 920 h/año). La sección 3.7 dice que es un límite superior. La opción (c), varias biomasas, queda
  como trabajo futuro.

### Cascarilla por tonelada de café oro (*r*; contrastado con el texto completo, 2026-12-03)

| Fuente (página) | Cifra literal | Fuente primaria citada |
|---|---|---|
| Tsigkou et al. 2025, *Renew. Sustain. Energy Rev.* 210:115263, p. 9 | «for 1 kg coffee beans, an average of 1 kg husk is produced through dry processing»; «120–180 kg of coffee husk (dry processing)» por t de cereza | ref. [124]; refs. [77,120] |
| Carneiro et al. 2025, *Resources* 14:26, pp. 1-2 | «each kilogram of beans produced generates an equal amount of husk»; «for every ton of coffee, one ton of coffee husk is produced» | Lee et al. (2023), *Molecules* 28:3562 |
| Soto (Anacafé), presentación sin revisión por pares | composición del fruto en peso (beneficio húmedo): café oro 20 %, pulpa 40 %, mucílago 18 %, cascarilla (pergamino) 4 %, agua 18 % | — |
| Terán-Rivera et al. 2023, *TIP* 26, p. 3 | «El grano de café representa un 50 % del peso seco del fruto» | Janissen y Huynh (2018) |

- **Valor adoptado:** *r* = 1 t de cascarilla por t de café oro (Tsigkou et al. 2025, revisión Q1). Se cita en el
  borrador y figura en Referencias junto con la tabla T15 del INEC.
- **Contraste independiente:** con la cereza:oro de 5:1 de Anacafé y 0.18 t de cascarilla por t de cereza (Adams y
  Dougan 1981, citado en Roussos et al. 1995), *r* = 0.9. Coincide con 1 dentro de la precisión de los datos.
- Rebollo-Hernanz et al. 2021 (*Foods* 10:653) no da relación de masas: trata la extracción de fenoles.

### Escalas en análisis tecnoeconómicos (análogos; contrastado con el texto completo, 2026-12-03)

Extracción del buscador y contraste propio: se cotejaron con el texto 8 cifras (las de capacidad y horas de los seis
artículos, el umbral de 63/93/146 €/t y la fracción de pergamino). Todas coincidieron.
No se encontró un análisis tecnoeconómico ni un ACV de gasificación o HTC de cascarilla de café.

| Artículo | Tecnología y residuo | Capacidad | h/año | Vida y tasa | Residuo | Personal | Humedad de entrada |
|---|---|---|---|---|---|---|---|
| Lucian y Fiori 2017, *Energies* 10: 211 | HTC; compost fuera de especificación y orujo de uva | 20 000 t/año «as received» (2 500 kg/h) | 8 000 | repago 10 años, préstamo 5 % | no indicado | 4 operadores, uno por turno | 30 % y 65 % |
| González-Arias et al. 2021, *Sci. Total Environ.* 784: 147169 | HTC; poda de olivo | 1 250, 625 y 312.5 kg/h | 8 000 | 15 años, descuento 5 %, interés 6 % | 20 €/t (costo de gestión) | 8 | no indicada |
| Mendoza-Martinez et al. 2021, *Biomass Bioenergy* **147**: 106004 | HTC; bambú, madera y pergamino de café, eucalipto | 2 t/h de pellets (4-6 t/h de materia prima al 40 % b.h.) | continua, sin cifra | no indicada | no indicado | no indicado | 40 % b.h. |
| Islam et al. 2023, *Biofuels Bioprod. Bioref.* 17: 1668-1680 | HTC por lotes y continua; rastrojo de maíz | 544 320 kg/día «as-received» | no indicadas | 20 años, interés 10 % | 0.0441 USD/kg | 18 y 13 (tabla mal maquetada) | 6.7 % |
| Carmo-Calado et al. 2023, *Agronomy* 13: 2278 | gasificación downdraft; cáscara de almendra | 100 kg/h (unos 100 kWe; 720 t/año) | 7 200 | 10 años | transporte «negligible» | 1 | 9.8 % y 11.3 % |
| Kamaruzaman et al. 2024, *Waste Manag.* 189: 219-229 | gasificación; residuos de palma, astilla, coco | 20 kW a 20 MW (24 kg/h a 20 kW) | 8 760 | 20 años, descuento 10 % | 0 (gratuito) | 4 a 2 MW | en material suplementario |

- **Horas de operación:** el supuesto de 7 920 h/año está entre 7 200 y 8 760 h/año; dos análisis de HTC usan
  8 000 h/año.
- **Caudal:** 1 000 kg/h está dentro del intervalo de los análogos de HTC (312.5 a 2 500 kg/h).
- **Personal:** 3 trabajadores es menos que los 4 de Lucian y Fiori, uno por turno, para una operación continua similar.
  El texto del supuesto lo advierte. Cambiar el supuesto a 4 es decisión de los autores.
- **Precio del residuo:** González-Arias et al. muestran que la rentabilidad exige cobrar por gestionar el residuo:
  63, 93 y 146 €/t para 1 250, 625 y 312.5 kg/h, respectivamente.
- **Pergamino de café:** Mendoza-Martinez et al. dicen que el pergamino «constitutes 12% (dry basis) of the coffee
  cherry», la misma cifra que otros autores dan para toda la cascarilla. Confirma que hay que fijar la definición.
- Lucian y Fiori, González-Arias et al. y Kamaruzaman et al. se citan ahora en los supuestos (`catalog.CASE_ASSUMPTIONS`)
  y se añaden a Referencias en los borradores que no son casos de validación (`report.CASE_REFERENCES`).

### Precio y acopio

- **Precio:** en Colombia, una empresa de pellets paga unos 240 COP/kg por la cascarilla (nota comercial, no revisada
  por pares). NO VERIFICADO.
- **Ecuador:** no hay precio ni radios de acopio documentados.

## Pendiente

1. ~~Contrastar la fracción de cascarilla~~ (hecho; falta Roussos et al. 1995 y la relación cereza/café oro).
2. ~~Tomar la producción de café de la tabla ESPAC~~ (hecho: INEC 2024, grano oro; MAG 2022, 2024 y 2025 como contraste).
3. ~~Extraer la escala y las horas de operación de los análogos~~ (hecho).
4. ~~Caudal disponible~~ (hecho: *r* = 1 con Tsigkou et al. 2025; escenario «Oferta de Manabí» de 145 kg/h en el
   código, sección 3.7 y Table 5).

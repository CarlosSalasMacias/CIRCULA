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
- **Discrepancia:** Janissen y Huynh atribuyen a Roussos et al. (1995) el valor 0.18, y Hoseini et al. el intervalo
  0.12-0.18. Conviene leer la fuente primaria: Roussos et al. (1995), *Applied Microbiology and Biotechnology* 42:
  756-762, doi:10.1007/BF00171958.
- **Mussatto et al. (2011)** no da fracción de cascarilla: trata la película plateada y el café molido usado
  (650 kg por tonelada de café verde, p. 666). No sirve para este caso.
- **Falta:** la relación entre cereza fresca y café oro (o la base en que la ESPAC publica la producción). Ninguna de las
  cinco revisiones la da.

### Producción de café en Ecuador

- La cifra oficial es la ESPAC del INEC; el texto oficial no se ha leído aún.
- La prensa que cita la ESPAC da:
  - 2023: 5 584 t;
  - 2024: 5 465 t producidas.
- La base (grano oro o cereza) no está indicada.
- Anecafé da cifras mayores: unos 150 000 sacos de 60 kg.
- Todo NO VERIFICADO. Hay que descargar la tabla ESPAC y fijar el año y la base.

### Escalas en análisis tecnoeconómicos (análogos)

No se encontró un análisis tecnoeconómico ni un ACV de gasificación de cascarilla de café.

**HTC:**
- **Mendoza-Martinez et al. (2021), *Biomass and Bioenergy* 148, 106004** (doi:10.1016/j.biombioe.2021.106004):
  HTC de pergamino y madera de café, con simulación industrial; escala por extraer.
- **González-Arias et al. (2021), *Science of the Total Environment* 784, 147169**
  (doi:10.1016/j.scitotenv.2021.147169): capacidades de 1 250, 625 y 312.5 kg/h.
- **Islam et al. (2023), *Biofuels, Bioproducts and Biorefining* 17, 1668-1680** (doi:10.1002/bbb.2533):
  544 320 kg/día.
- **Lucian y Fiori (2017), *Energies* 10, 211** (doi:10.3390/en10020211).

**Gasificación:**
- **Carmo-Calado et al. (2023), *Agronomy* 13, 2278** (doi:10.3390/agronomy13092278): 100 kg/h.
- **Kamaruzaman et al. (2024), *Waste Management* 189, 219-229** (doi:10.1016/j.wasman.2024.08.020): de 20 kW a
  20 MW.

Las horas de operación anuales de estos estudios están por extraer de sus métodos.

### Precio y acopio

- **Precio:** en Colombia, una empresa de pellets paga unos 240 COP/kg por la cascarilla (nota comercial, no revisada
  por pares). NO VERIFICADO.
- **Ecuador:** no hay precio ni radios de acopio documentados.

## Pendiente

1. ~~Contrastar la fracción de cascarilla~~ (hecho; falta Roussos et al. 1995 y la relación cereza/café oro).
2. Tomar la producción de café de la tabla ESPAC (INEC) del año más reciente y anotar la base.
3. Extraer la escala y las horas de operación de los métodos de los análogos.
4. Con 1 y 2, el caudal disponible en la región de estudio. Si no alcanza para 1 t/h todo el año, el escenario
   estacional o el de la mitad del caudal pasa a ser el caso base.

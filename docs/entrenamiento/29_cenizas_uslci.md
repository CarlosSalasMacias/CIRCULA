# Disposición de cenizas en relleno calculada con USLCI y TRACI 2.1 (2026-12-10)

CIRCULA tenía el factor de disposición de cenizas en relleno como un valor indicativo, sin fuente. Se recalcula con
una base abierta y se usa como **respaldo** cuando no hay un dato local primario, por ejemplo en Galápagos.

**Estado: «calculado con datos publicados»** en GWP, AP, EP, ODP, PM y smog. La ecotoxicidad queda pendiente: el
valor calculado es una cota inferior, porque el proceso no incluye lixiviados.

Reproducible con:

    python docs/entrenamiento/uslci_traci.py 5bcf8b86-866d-45b6-8e00-e1ea39c03c53 --sin "Transport;"

## 1. Fuentes

| Dato | Fuente |
|---|---|
| Proceso «Municipal solid waste landfilling of inert material», EE. UU., por tonelada corta | USLCI (NREL, Federal LCA Commons, repositorio `USLCI_Database_Public`), id `5bcf8b86-866d-45b6-8e00-e1ea39c03c53`, versión 00.00.041 (24-sep-2026), consultado el 10-dic-2026. Es una adaptación de WARM v16 (EPA, 2023) con datos de 1996-2018 |
| Cadena de proveedores por defecto | Mismo repositorio, 368 procesos |
| Factores de caracterización | TRACI 2.1, hoja oficial de la EPA |

El proceso incluye la recogida, el transporte (18.1 t·mi por tonelada corta en camión de corta distancia) y la
maquinaria del relleno (230 800 Btu de diésel por tonelada corta). CIRCULA ya cuenta el transporte de las cenizas con
el camión (`ash_km`), así que **se excluye la entrada de transporte** para no contarla dos veces.

## 2. Resultado

Por tonelada corta con la salida del script, y por tonelada métrica (÷ 0.90718474), que es lo que usa el catálogo:

| Categoría | Antes (indicativo) | Por t corta | Por t (catálogo) |
|---|---|---|---|
| GWP (kg CO2-eq) | 10 | 21.27 | 23.45 |
| AP (kg SO2-eq) | 0.05 | 0.2965 | 0.3268 |
| EP (kg N-eq) | 0.01 | 0.01885 | 0.02078 |
| ODP (kg CFC-11-eq) | 1.0e-7 | 4.099e-8 | 4.518e-8 |
| PM (kg PM2.5-eq) | 0.01 | 0.01736 | 0.01914 |
| Smog (kg O3-eq) | 1.0 | 6.826 | 7.524 |
| ECOTOX (CTUe) | 5.0 | 0.08192 | 0.0903 (pendiente) |

Sin excluir el transporte, el GWP por tonelada corta sería 23.83 kg CO2-eq.

## 3. Limitaciones

- El proceso trata el material como inerte. La ceniza de biomasa contiene metales y sales, y sus lixiviados pueden
  dominar la ecotoxicidad. Por eso la ecotoxicidad queda pendiente.
- Representa la maquinaria de un relleno medio de EE. UU. con datos de WARM (1996-2018).
- Hay entradas cortadas porque no tienen proveedor por defecto en USLCI.
- Si hay un dato local primario, por ejemplo de un relleno de Galápagos, ese dato tiene prioridad.

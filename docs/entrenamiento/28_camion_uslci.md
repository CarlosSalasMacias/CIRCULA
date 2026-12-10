# Camión de segundo plano calculado con USLCI y TRACI 2.1 (2026-12-10)

CIRCULA tomaba el factor del camión de Taskhiri et al. (2019, Tabla 7), una fuente secundaria basada en ecoinvent,
con las demás categorías indicativas. El proyecto no usa ecoinvent, así que el factor se recalcula con una base
abierta. Es un **respaldo**: se usa cuando no hay un dato local primario.

**Estado: «calculado con datos publicados»** en las siete categorías. No es «verificado».

Reproducible con `python docs/entrenamiento/uslci_traci.py 8d1daa68-bede-347a-86a4-aeca5383906c`
(necesita `numpy` y `openpyxl`, y acceso a www.lcacommons.gov y www.epa.gov).

## 1. Fuentes

| Dato | Fuente |
|---|---|
| Proceso «Transport, combination truck; short-haul; diesel powered», Estados Unidos, 1 t·km | USLCI (NREL, Federal LCA Commons, repositorio `USLCI_Database_Public`), id `8d1daa68-bede-347a-86a4-aeca5383906c`, versión 01.00.003 (10-mar-2026), consultado el 10-dic-2026 |
| Cadena de proveedores por defecto (diésel en surtidor, refinería, crudo, gas, electricidad, transportes) | Mismo repositorio, 367 procesos |
| Factores de caracterización | TRACI 2.1, hoja oficial `traci_2_1_2014_dec_10_0.xlsx` (EPA), hoja «Substances» |

El proceso del camión se modeló con MOVES4 (EPA) para la flota de EE. UU. de 2024. Incluye el escape, el ralentí
y el desgaste de frenos y neumáticos, pero no la fabricación del vehículo ni las carreteras. Se eligió el camión de
corta distancia (≤ 200 millas al día) porque corresponde a la recogida de residuos agrícolas.

Licencia de USLCI: los datos pueden usarse, copiarse, modificarse y distribuirse libremente, con el aviso de NREL y
con crédito a DOE/NREL/Alliance. CIRCULA solo publica los factores agregados.

## 2. Método

1. Descarga del proceso y de todos los proveedores por defecto de sus entradas, de forma recursiva.
2. Cantidades en la unidad de referencia de cada flujo. Los procesos con varios productos, como la refinería, se
   asignan con los factores y el método por defecto del propio USLCI. Las entradas sin proveedor se cortan.
3. Sistema lineal `A s = f` para 1 t·km y suma de las emisiones escaladas.
4. Caracterización por CAS y compartimento con TRACI 2.1. El GWP usa el AR4 (CH4 25, N2O 298), igual que en el resto
   de CIRCULA. Se excluyen el CO2 biogénico y el CO2 tomado del aire. El PM2.5 cuenta con CF = 1 y los NOx usan la
   fila «NITROGEN OXIDES». La ecotoxicidad usa USEtox de TRACI 2.1 (aire continental, agua dulce y suelo agrícola).

## 3. Resultado (por t·km)

| Categoría | Antes (Taskhiri o indicativo) | USLCI + TRACI 2.1 | Contribución principal |
|---|---|---|---|
| GWP (kg CO2-eq) | 0.13 | 0.08754 | CO2 del escape: 0.072; la cadena del diésel añade un 18 % |
| AP (kg SO2-eq) | 6.0e-4 | 1.295e-4 | NOx: 91 % |
| EP (kg N-eq) | 6.0e-5 | 8.041e-6 | NOx: 93 % |
| ODP (kg CFC-11-eq) | 2.0e-9 | 1.575e-10 | halones de la cadena del crudo |
| PM (kg PM2.5-eq) | 2.0e-5 | 5.628e-6 | PM2.5: 69 %; NOx: 22 % |
| Smog (kg O3-eq) | 1.5e-2 | 2.858e-3 | NOx: 99 % |
| ECOTOX (CTUe) | 0.15 | 3.106e-4 | pesticidas del etanol mezclado en el combustible |

## 4. Limitaciones

- La flota es de EE. UU. y tiene control de emisiones reciente. Una flota latinoamericana más antigua emite más NOx
  y más PM por t·km, así que AP, EP, smog y PM son probablemente una cota inferior. El GWP depende sobre todo del
  consumo de diésel y es menos sensible a la flota.
- Hay entradas cortadas porque no tienen proveedor por defecto en USLCI.
- La ecotoxicidad está incompleta: USLCI declara pocos metales.
- No se ajustó ningún valor para coincidir con Taskhiri (0.13), que queda solo como contraste.

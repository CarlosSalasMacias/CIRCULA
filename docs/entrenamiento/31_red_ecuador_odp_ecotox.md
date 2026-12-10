# Ecuador continental y Galápagos: ODP y ecotoxicidad de la red (2026-12-10)

En Ecuador continental, AP, EP, smog y PM ya se calculaban con datos nacionales (26_red_ecuador_traci.md). ODP y
ecotoxicidad eran indicativos: el ODP salía de la razón ODP/GWP del mix de 2012 (Ramirez et al., 2015) y la
ecotoxicidad, de un valor genérico escalado con el GWP. En Galápagos, el ODP ya salía de los motores ecuatorianos
(Ramirez et al., 2019) y la ecotoxicidad era genérica.

Se aplica el mismo método híbrido de Chile, Colombia y Perú (30_red_cl_co_pe.md): dato nacional donde lo hay y, si
no, base abierta internacional. El GWP no cambia.

Reproducible con:

    python docs/entrenamiento/red_cl_co_pe.py

## 1. Método

- **Ecuador continental, ODP y ecotoxicidad:** factores de ciclo de vida por tecnología de la U.S. Electricity
  Baseline (Federal LCA Commons, v. 03.00.000, TRACI 2.1), ponderados con la producción bruta del S.N.I. de 2025
  (ARCONEL, Tabla 4; gas natural de CENACE, Fig. 1.7), la misma de AP, EP, smog y PM y la del GWP oficial. MCI,
  turbovapor y el turbogás que no es de gas pasan a petróleo; biomasa y biogás, a biomasa. Hidráulica solo con
  construcción y cadena.
- **Galápagos, ODP:** no cambia el valor: razón ODP/GWP de ciclo de vida de los motores ecuatorianos (Ramirez et al.,
  2019, Tabla 4) por el GWP oficial de cada isla. Pasa a «calculado con datos publicados», porque es un dato
  nacional de la misma tecnología.
- **Galápagos, ecotoxicidad:** no hay dato nacional. Razón ecotoxicidad/GWP del ciclo de vida de «Electricity - OIL -
  US average» (74.88 CTUe y 1747 kg CO2-eq por MWh: 0.04286 CTUe/kg CO2-eq) por el GWP oficial de cada isla. Las
  islas generan con motores diésel, y la parte solar y eólica no tiene carga apreciable, así que el GWP oficial
  hace de proporción térmica.

## 2. Resultado (por kWh)

| Red | ODP antes | ODP ahora | Ecotox antes | Ecotox ahora |
|---|---|---|---|---|
| EC | 1.25e-8 | 1.354e-8 | 0.293 | 1.044e-2 |
| EC_GAL_SCZ | 8.89e-8 | 8.89e-8 | 1.78 | 2.90e-2 |
| EC_GAL_SCR | 8.71e-8 | 8.71e-8 | 1.74 | 2.84e-2 |
| EC_GAL_ISA | 1.30e-7 | 1.30e-7 | 2.60 | 4.23e-2 |

La ecotoxicidad baja mucho: el valor genérico anterior no tenía fuente. Es mayor que en Chile, Colombia y Perú
(1.4e-3 a 2.5e-3) porque la generación con petróleo de USLCI tiene una ecotoxicidad por MWh mucho más alta que la de
carbón o gas.

**Contrastes sin ajustar.**
- ODP de EC: la razón del mix de 2012 de Ramirez et al. (2015) daba 1.25e-8, un 8 % por debajo de USLCI.
- GWP de EC: el mismo método da 0.265 kg CO2-eq/kWh, frente a 0.1113 oficial. Las centrales de petróleo de EE. UU.
  emiten más por kWh que las ecuatorianas.
- ODP de Galápagos: la razón de USLCI (5.07e-8 por kg CO2-eq) es 2.6 veces menor que la de los motores ecuatorianos
  (1.31e-7). Se mantiene el dato nacional.

## 3. Limitaciones

- La parte térmica de EC puede estar sobrestimada (centrales de EE. UU. menos eficientes), mientras que la
  ecotoxicidad omite metales (cota inferior). No se compensan entre sí de forma conocida.
- En Galápagos, la ecotoxicidad supone que la de los motores diésel guarda con el GWP la misma razón que la
  generación con petróleo de EE. UU.
- En Galápagos, AP, EP, smog y PM siguen indicativos (sin cambio en este paso).

Datos USLCI de DOE/NREL/Alliance, con uso, modificación y distribución libres con el aviso de NREL.

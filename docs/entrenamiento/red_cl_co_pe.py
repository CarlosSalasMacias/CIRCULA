"""Factores TRACI por kWh (AP, EP, smog, PM, ODP y ecotoxicidad) de las redes de Chile, Colombia y Perú, y ODP y
ecotoxicidad de las de Ecuador continental y Galápagos.

Cálculo reproducible de las matrices «CL», «CO», «PE», «EC» y «EC_GAL_*» de circula/catalog.py
(docs/entrenamiento/30_red_cl_co_pe.md y docs/entrenamiento/31_red_ecuador_odp_ecotox.md).
Solo usa la biblioteca estándar:

    python docs/entrenamiento/red_cl_co_pe.py

Método híbrido: dato nacional donde lo hay y, si no, base abierta internacional.
1. Factores de ciclo de vida por MWh y tecnología de la U.S. Electricity Baseline (Federal LCA Commons, repositorio
   Federal_LCA_Commons/commons_merged, procesos «Electricity - <TEC> - US average», v. 03.00.000), con su cadena de
   proveedores y TRACI 2.1, calculados con docs/entrenamiento/uslci_traci.py --directo "Electricity - ". «directo» es
   lo que emiten las propias centrales y «total», el ciclo de vida completo.
2. Hidráulica: solo la parte no directa (construcción y cadena). Las emisiones directas que la base atribuye a las
   centrales hidráulicas de EE. UU. (PM2.5, CO, metanol, etc.) vienen de inventarios de instalaciones y no de la
   generación con agua.
3. Chile: las emisiones de chimenea de las centrales térmicas son nacionales (RETC 2025, emisiones al aire de fuentes
   puntuales, CIIU D35101x: SO2, NOx, PM2.5, CO, NH3 y CH4) y sustituyen a la parte directa de USLCI de carbón, gas,
   petróleo y biomasa en AP, EP, smog y PM. La cadena de suministro sigue siendo la de USLCI.
4. Ponderación con la generación oficial del mismo año que el GWP oficial del catálogo: Chile 2025 (CEN), Colombia
   2024 (XM) y Perú 2024 (MINEM). Denominador: generación total, incluida la no asignada.
5. Ecuador continental: solo ODP y ecotoxicidad (AP, EP, smog y PM ya son nacionales; red_ecuador_traci.py), con el
   mix de 2025 de ARCONEL. Galápagos: la ecotoxicidad es el GWP oficial de cada isla por la razón ecotoxicidad/GWP del
   ciclo de vida de la generación con petróleo de USLCI (las islas generan con motores diésel; el resto es solar y
   eólica, sin carga apreciable).
"""
CATS = ["GWP", "AP", "EP", "SMOG", "PM", "ODP", "ECOTOX"]
# 1. kg (o CTUe) por MWh generado; uslci_traci.py <id> --repo Federal_LCA_Commons/commons_merged --directo "Electricity - "
USLCI = {
    "COAL": {"total": [1108, 1.806, 0.06857, 21.63, 0.1293, 1.111e-05, 2.394], "directo": [1048, 1.74, 0.05613, 20.73, 0.1241, 9.409e-06, 1.205]},
    "GAS": {"total": [489.8, 0.6316, 0.047, 14.24, 0.03926, 2.876e-06, 0.5316], "directo": [414.5, 0.2456, 0.01534, 4.997, 0.03189, 2.269e-06, 0.1208]},
    "OIL": {"total": [1747, 28.64, 3.809, 661.8, 1.949, 8.863e-05, 74.88], "directo": [1072, 27.14, 2.818, 639.2, 1.745, 6.759e-06, 19.77]},
    "HYDRO": {"total": [10.81, 0.06008, 0.00212, 0.2216, 0.05573, 2.139e-05, 0.152], "directo": [10.46, 0.0583, 0.002002, 0.1786, 0.0557, 2.139e-05, 0.152]},
    "BIOMASS": {"total": [1173, 6.754, 0.4255, 160.2, 0.255, 9.656e-05, 1.568], "directo": [1169, 6.745, 0.4243, 160, 0.2547, 9.651e-05, 1.53]},
    "WIND": {"total": [22.65, 0.1394, 0.2127, 1.485, 0.01382, 1.193e-07, 0.325], "directo": [0.9351, 0.003427, 8.421e-05, 0.02568, 0.0001557, 9.999e-09, 0.001679]},
    "SOLAR": {"total": [32.42, 0.1662, 0.1034, 3.672, 0.01738, 7.807e-07, 1.832], "directo": [0.8125, 0.002736, 0.0001572, 0.0565, 6.566e-05, 1.267e-09, 0.0002257]},
    "GEOTHERMAL": {"total": [60.39, 0.231, 0.0005197, 0.2066, 0.0004922, 9.464e-12, 0.0003126], "directo": [60.39, 0.231, 0.0005197, 0.2066, 0.0004922, 9.464e-12, 0.0003126]},
}
ID = {"COAL": "084fdfde-7744-3bf2-adab-4b9b789d6a44", "GAS": "33ab0062-e228-39d8-bfd6-0d93ad61e301",
      "OIL": "045d5669-c0c2-3f4b-9da8-3a2253bf6707", "HYDRO": "f5d99be9-a735-3c36-a7af-df5a51b2b3bd",
      "BIOMASS": "4029ad81-1155-340d-9f54-7115492e2617", "WIND": "3d8c18aa-e72e-326f-a7a4-de0dadf1bdf2",
      "SOLAR": "d0e022e1-5d3e-3900-8205-d6b98f845d44", "GEOTHERMAL": "baa02ecc-28b1-3fcf-9771-ee0d08adb164"}
THERMAL = {"COAL", "GAS", "OIL", "BIOMASS"}
# 4. Generación por tecnología, GWh
MIX = {
    # CEN, CEN-hist_gen_de_energia_por_tecnologia.xlsx (mayo de 2026), generación bruta 2025. Petcoke -> carbón;
    # cogeneración -> gas; fuel oil y diésel -> petróleo; biogás y biomasa -> biomasa; termosolar: 0.
    "CL": {"HYDRO": 20775.83, "COAL": 15061.86 + 306.60, "OIL": 447.60 + 4.51, "GAS": 13217.70 + 565.67,
           "BIOMASS": 156.53 + 1812.37, "WIND": 12193.15, "SOLAR": 20490.44, "GEOTHERMAL": 117.90, "total": 85150.16},
    # XM, API pública (servapibi.xm.com.co), métrica «Gene» por recurso, 2024, sumada; fuente de energía de
    # «ListadoRecursos». ACPM, combustóleo, JET-A1 y GLP -> petróleo; bagazo, biogás y biomasa -> biomasa.
    "CO": {"HYDRO": 54494.3, "GAS": 12620.6, "COAL": 9473.3, "SOLAR": 3297.2, "OIL": 1652.3 + 554.2 + 20.8 + 85.2,
           "BIOMASS": 864.3 + 6.1 + 0.6, "WIND": 148.8, "total": 83262.9},
    # MINEM, Principales indicadores del sector eléctrico (enero 2026), Cuadro N° 4, 2024. Gas natural + Flexigas ->
    # gas; diésel/carbón/residual -> petróleo; bagazo/biogás -> biomasa; calor de proceso sin carga.
    "PE": {"HYDRO": 32033.0, "GAS": 24577.0 + 383.0, "OIL": 952.0, "BIOMASS": 649.0, "WIND": 3866.0, "SOLAR": 1317.0,
           "total": 63795.0},
    # ARCONEL, Estadística del Sector Eléctrico Ecuatoriano 2025, Tabla 4 (producción bruta del S.N.I., la misma de
    # red_ecuador_traci.py); CENACE, Informe Anual 2025, Fig. 1.7 (gas natural 486.24 GWh). MCI, turbovapor y el
    # turbogás que no es de gas -> petróleo; biomasa y biogás -> biomasa.
    "EC": {"HYDRO": 28124.02, "WIND": 185.82, "SOLAR": 31.65, "BIOMASS": 370.72 + 42.94,
           "OIL": 2528.09 + 1749.44 + (932.12 - 486.24), "GAS": 486.24, "total": 33964.78},
}
# 3. RETC 2025 (MMA, datosretc.mma.gob.cl, ckan_fp_2025_da.xlsx, columna emision_retc), t/año, centrales de generación
# (CIIU D351011, D351012 y D351019). SO2 (la fila SOx lo duplica) y PM2.5 primario.
RETC_CL = {"SO2": 17692.3, "NOx": 22158.3, "PM2.5": 377.3, "CO": 12548.3, "NH3": 2.7, "CH4": 499.5}
# Factores TRACI (circula.catalog.TRACI)
TRACI = {"AP": {"SO2": 1.0, "NOx": 0.7, "NH3": 1.88}, "EP": {"NOx": 0.04429, "NH3": 0.1186},
         "SMOG": {"NOx": 24.793589743589738, "CO": 0.05562230769230769, "CH4": 0.014379487179487182},
         "PM": {"PM2.5": 1.0, "SO2": 0.06111111111111111, "NOx": 0.007222222222222222, "NH3": 0.06666666666666667,
                "CO": 0.00035555555555555557}}


def factors(grid):
    mix = MIX[grid]
    out = {}
    for k, c in enumerate(CATS):
        v = 0.0
        for t, gwh in mix.items():
            if t == "total":
                continue
            tot, d = USLCI[t]["total"][k], USLCI[t]["directo"][k]
            national = grid == "CL" and t in THERMAL and c in TRACI
            v += gwh * ((tot - d) if (t == "HYDRO" or national) else tot)
        v /= mix["total"] * 1000.0                                     # GWh · kg/MWh -> kg/kWh
        if grid == "CL" and c in TRACI:
            v += sum(RETC_CL[s] * cf for s, cf in TRACI[c].items()) / (mix["total"] * 1000.0)   # t / GWh -> kg/kWh
        out[c] = v
    return out


def galapagos_ecotox_per_gwp():
    """CTUe por kg CO2-eq: razón de ciclo de vida de la generación con petróleo de USLCI."""
    oil = USLCI["OIL"]["total"]
    return oil[CATS.index("ECOTOX")] / oil[CATS.index("GWP")]


if __name__ == "__main__":
    for g in MIX:
        print(g, "  ".join(f"{c} {v:.4g}" for c, v in factors(g).items()))
    print("Galápagos, ecotoxicidad/GWP:", f"{galapagos_ecotox_per_gwp():.4g}", "CTUe/kg CO2-eq")

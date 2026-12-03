"""Factores TRACI por kWh de la red de Ecuador continental (S.N.I., 2025) calculados con datos publicados.

Cálculo reproducible de AP, EP, smog y PM de la matriz «EC» de circula/catalog.py
(docs/entrenamiento/26_red_ecuador_traci.md). Solo usa la biblioteca estándar:

    python docs/entrenamiento/red_ecuador_traci.py

Método
------
1. Emisiones directas por kWh bruto de cada tecnología térmica ecuatoriana (Ramirez et al., 2019, Energy Policy
   125, 467-477, Tabla 2, promedios; el combustible por kWh coincide con el consumo térmico bruto de la Tabla 3).
2. Caracterización con los factores TRACI del catálogo (circula.catalog.TRACI): AP (SO2, NOx), EP (NOx y fosfato
   al agua como P), smog (NOx, CO) y PM (PM, SO2, NOx, CO). El material particulado total se trata como PM2.5
   (cota superior: la tabla no separa fracciones).
3. Cadena de suministro (extracción, refinación y transporte del combustible, construcción): factor de ciclo de
   vida por tecnología = resultado de ciclo de vida CML-IA de la Tabla 4 / mismas emisiones directas
   caracterizadas con CML-IA baseline (AP: SO2 1.2, NOx 0.5; EP: NOx 0.13, PO4 1). Smog y la parte secundaria
   del PM (SO2, NOx, CO) usan el factor de AP (mismos precursores de combustión); el PM primario de chimenea no
   se multiplica (el factor de AP sale solo de SO2 y NOx).
4. Ponderación con la producción bruta 2025 del S.N.I. por tecnología (ARCONEL, Estadística del Sector Eléctrico
   Ecuatoriano 2025, Tabla 4): MCI -> FO-ICE; turbovapor -> FO-SP; turbogás -> NG-GT en la fracción de gas
   natural (CENACE, Informe Anual 2025, Fig. 1.7: 486.24 GWh) y D-GT en el resto.
5. Hidroelectricidad: su parte relativa en cada categoría se toma igual a la que tiene en CML-IA con los
   resultados de embalse H-D de Ramirez et al. (2020), RSER 134, 110373, Tabla 4 (cota superior: no se separa
   la generación de pasada). Smog con POCP y PM con AP.
6. Denominador: producción bruta del S.N.I. 2025 (33 964.78 GWh), el mismo que el factor oficial de GWP.
   Sin importaciones (1.8 %), como el factor oficial. Eólica, solar, biomasa y biogás: sin carga en estas
   categorías (limitación: la biomasa es 1.1 % de la producción).
"""

# 1. Ramirez et al. (2019), Tabla 2, kg/kWh bruto (promedios)
DIRECT = {
    "FO-SP": {"SO2": 8.56e-3, "NOx": 2.76e-3, "CO": 2.71e-4, "PM": 6.52e-4, "PO4_water": 4.71e-7},
    "FO-ICE": {"SO2": 2.88e-3, "NOx": 6.97e-3, "CO": 7.77e-4, "PM": 3.90e-4, "PO4_water": 0.0},
    "NG-GT": {"SO2": 4.56e-4, "NOx": 2.45e-3, "CO": 2.46e-4, "PM": 3.45e-5, "PO4_water": 0.0},
    "D-GT": {"SO2": 8.54e-5, "NOx": 1.23e-4, "CO": 1.89e-5, "PM": 8.51e-5, "PO4_water": 0.0},
}
# Ramirez et al. (2019), Tabla 4 (= Ramirez et al., 2020, Tabla 4), CML-IA, por kWh
LC_CML = {
    "FO-SP": {"AP": 1.31e-2, "EP": 5.92e-4, "POCP": 5.04e-4},
    "FO-ICE": {"AP": 8.21e-3, "EP": 1.10e-3, "POCP": 2.33e-4},
    "NG-GT": {"AP": 1.84e-3, "EP": 3.47e-4, "POCP": 3.84e-5},
    "D-GT": {"AP": 1.69e-3, "EP": 2.41e-4, "POCP": 9.12e-5},
}
# Ramirez et al. (2020), Tabla 4, hidroelectricidad de embalse (H-D), CML-IA, por kWh
HYDRO_CML = {"AP": 3.84e-5, "EP": 1.02e-5, "POCP": 1.43e-6}

# CML-IA baseline (Guinée et al., 2002), solo para el factor de cadena de suministro
CML_AP = {"SO2": 1.2, "NOx": 0.5}
CML_EP = {"NOx": 0.13, "PO4_water": 1.0}

# TRACI (circula.catalog.TRACI). Fosfato -> P: 30.974 / 94.971 g/g
P_IN_PO4 = 30.973762 / 94.971362
TRACI = {
    "AP": {"SO2": 1.0, "NOx": 0.7},
    "EP": {"NOx": 0.04429, "PO4_water": 7.29 * P_IN_PO4},
    "SMOG": {"NOx": 24.793589743589738, "CO": 0.05562230769230769},
    "PM": {"PM": 1.0, "SO2": 0.06111111111111111, "NOx": 0.007222222222222222, "CO": 0.00035555555555555557},
}

# 4. ARCONEL (2025), Tabla 4, producción bruta S.N.I. 2025 (GWh); CENACE (2025), Fig. 1.7, gas natural (GWh)
GEN_SNI = {"hidraulica": 28124.02, "eolica": 185.82, "fotovoltaica": 31.65, "biomasa": 370.72, "biogas": 42.94,
           "MCI": 2528.09, "turbogas": 932.12, "turbovapor": 1749.44}
TOTAL_SNI = 33964.78
NG_GWh = 486.24
GEN_TECH = {"FO-ICE": GEN_SNI["MCI"], "FO-SP": GEN_SNI["turbovapor"],
            "NG-GT": NG_GWh, "D-GT": GEN_SNI["turbogas"] - NG_GWh}


def _char(em, cf):
    return sum(cf[s] * em.get(s, 0.0) for s in cf)


def compute():
    assert abs(sum(GEN_SNI.values()) - TOTAL_SNI) < 0.05, "la suma por fuente no cuadra con el total del S.N.I."
    out = {"by_tech": {}, "lc_factor": {}}
    thermal = {c: 0.0 for c in TRACI}
    thermal_direct = {c: 0.0 for c in TRACI}
    thermal_cml = {"AP": 0.0, "EP": 0.0, "POCP": 0.0}
    for t, em in DIRECT.items():
        k_ap = LC_CML[t]["AP"] / _char(em, CML_AP)
        k_ep = LC_CML[t]["EP"] / _char(em, CML_EP)
        k = {"AP": k_ap, "EP": k_ep, "SMOG": k_ap, "PM": k_ap}
        pm_primary = TRACI["PM"]["PM"] * em["PM"]   # el PM primario no lleva el factor de ciclo de vida
        out["lc_factor"][t] = {"AP": k_ap, "EP": k_ep}
        w = GEN_TECH[t] / TOTAL_SNI
        out["by_tech"][t] = {"share": w}
        for c, cf in TRACI.items():
            d = _char(em, cf)
            lc = (pm_primary + (d - pm_primary) * k[c]) if c == "PM" else d * k[c]
            out["by_tech"][t][c] = lc
            thermal_direct[c] += w * d
            thermal[c] += w * lc
        for c in thermal_cml:
            thermal_cml[c] += w * LC_CML[t][c]
    h = GEN_SNI["hidraulica"] / TOTAL_SNI
    hydro_frac = {c: h * HYDRO_CML[c] / (h * HYDRO_CML[c] + thermal_cml[c]) for c in HYDRO_CML}
    hmap = {"AP": "AP", "EP": "EP", "SMOG": "POCP", "PM": "AP"}
    total = {c: thermal[c] / (1.0 - hydro_frac[hmap[c]]) for c in TRACI}
    out.update(thermal_direct=thermal_direct, thermal=thermal, hydro_frac=hydro_frac, total=total,
               thermal_share=sum(GEN_TECH.values()) / TOTAL_SNI)
    return out


# Valores que guarda circula/catalog.py (GRIDS["EC"]); tests/test_pipeline.py comprueba que coinciden
EC_CALCULATED = {"AP_kgSO2eq_kWh": "AP", "EP_kgNeq_kWh": "EP", "SMOG_kgO3eq_kWh": "SMOG", "PM_kgPM25eq_kWh": "PM"}


if __name__ == "__main__":
    r = compute()
    print(f"Fracción térmica del S.N.I. 2025: {r['thermal_share']:.4f}")
    for t, v in r["by_tech"].items():
        lc = r["lc_factor"][t]
        print(f"{t:7s} parte {v['share']:.4f}  factor ciclo de vida AP {lc['AP']:.2f} EP {lc['EP']:.2f}  "
              + "  ".join(f"{c} {v[c]:.3e}" for c in TRACI))
    print("Hidro (fracción del total):", {c: round(f, 4) for c, f in r["hydro_frac"].items()})
    for c in TRACI:
        print(f"{c:5s} directo térmico {r['thermal_direct'][c]:.4e}  con cadena {r['thermal'][c]:.4e}  "
              f"total S.N.I. {r['total'][c]:.4e}")

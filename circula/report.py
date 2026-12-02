"""Borrador .docx (APA 7) de CIRCULA, al estilo del borrador de BiblioTopic.

Interfaz y narrativa en español; tablas y figuras en inglés. Métodos y Resultados se redactan completos;
Resumen, Discusión y Conclusiones son semiautomáticos o esquemas guiados; la Introducción es un esquema CARS sin
contenido redactado. TODAS las cifras del texto salen de las mismas variables que las tablas (diccionario R de
`pipeline.Session.run`): no hay números escritos a mano salvo las cifras publicadas del caso de referencia
(Leiva-González et al., 2025), que se citan con su página.
"""
from __future__ import annotations

import inspect
import io

import numpy as np

from . import cases, catalog, model, optimizer, plotting

REFERENCES = [
    "Bare, J. (2011). TRACI 2.0: The tool for the reduction and assessment of chemical and other environmental "
    "impacts 2.0. *Clean Technologies and Environmental Policy, 13*(5), 687–696. "
    "https://doi.org/10.1007/s10098-010-0338-9",
    "Bare, J. (2012). *Tool for the Reduction and Assessment of Chemical and other Environmental Impacts (TRACI): "
    "User's manual, version 2.1* (EPA/600/R-12/554). U.S. Environmental Protection Agency. "
    "https://www.epa.gov/chemical-research/tool-reduction-and-assessment-chemicals-and-other-environmental-impacts-traci "
    "[verificar]",
    "Carmo-Calado, L., Hermoso-Orzáez, M. J., Diaz-Perete, D., La Cal-Herrera, J., Brito, P., & Terrados-Cepeda, J. "
    "(2023). Experimental research on the production of hydrogen-rich synthesis gas via the air-gasification of olive "
    "pomace: A comparison between an updraft bubbling bed and a downdraft fixed bed. *Hydrogen, 4*(4), 726–745. "
    "https://doi.org/10.3390/hydrogen4040046",
    "Cerone, N., & Zimbardi, F. (2018). Gasification of agroresidues for syngas production. *Energies, 11*(5), 1280. "
    "https://doi.org/10.3390/en11051280",
    "Cerone, N., Zimbardi, F., Villone, A., Strjiugas, N., & Kiyikci, E. G. (2016). Gasification of wood and "
    "torrefied wood with air, oxygen, and steam in a fixed-bed pilot plant. *Energy & Fuels, 30*(5), 4034–4043. "
    "https://doi.org/10.1021/acs.energyfuels.6b00126",
    "Channiwala, S. A., & Parikh, P. P. (2002). A unified correlation for estimating HHV of solid, liquid and "
    "gaseous fuels. *Fuel, 81*(8), 1051–1063. https://doi.org/10.1016/S0016-2361(01)00131-4",
    "Corvalán, C., Espinoza, A., Díaz-Robles, L. A., Cubillos, F., Vallejo, F., Gómez, J., … Figueroa Meriño, J. "
    "(2021). Life cycle assessment for hydrothermal carbonization of urban organic solid waste in comparison with "
    "gasification process: A case study of Southern Chile. *Environmental Progress & Sustainable Energy*. "
    "https://doi.org/10.1002/ep.13688",
    "Deb, K., Pratap, A., Agarwal, S., & Meyarivan, T. (2002). A fast and elitist multiobjective genetic "
    "algorithm: NSGA-II. *IEEE Transactions on Evolutionary Computation, 6*(2), 182–197. "
    "https://doi.org/10.1109/4235.996017",
    "Funke, A., & Ziegler, F. (2010). Hydrothermal carbonization of biomass: A summary and discussion of chemical "
    "mechanisms for process engineering. *Biofuels, Bioproducts and Biorefining, 4*(2), 160–177. "
    "https://doi.org/10.1002/bbb.198",
    "Golecha, R., & Gan, J. (2016). Biomass transport cost from field to conversion facility when biomass yield "
    "density and road network vary with transport radius. *Applied Energy, 164*, 321–331. "
    "https://doi.org/10.1016/j.apenergy.2015.11.070",
    "Gunarathne, D. S., Mueller, A., Fleck, S., Kolb, T., Chmielewski, J. K., & Yang, W. (2014). Gasification "
    "characteristics of hydrothermal carbonized biomass in an updraft pilot-scale gasifier. *Energy & Fuels, "
    "28*(3), 1992–2002. https://doi.org/10.1021/ef402342e",
    "Hwang, C.-L., & Yoon, K. (1981). *Multiple attribute decision making: Methods and applications. A "
    "state-of-the-art survey* (Lecture Notes in Economics and Mathematical Systems, Vol. 186). Springer. "
    "https://doi.org/10.1007/978-3-642-48318-9",
    "International Organization for Standardization. (2006a). *Environmental management — Life cycle assessment — "
    "Principles and framework* (ISO Standard No. 14040:2006). https://www.iso.org/standard/37456.html",
    "International Organization for Standardization. (2006b). *Environmental management — Life cycle assessment — "
    "Requirements and guidelines* (ISO Standard No. 14044:2006). https://www.iso.org/standard/38498.html",
    "IPCC. (2006). *2006 IPCC guidelines for national greenhouse gas inventories, Volume 2: Energy* (Cap. 2, Tabla 2.2). "
    "IGES. https://www.ipcc-nggip.iges.or.jp/public/2006gl/vol2.html",
    "Jeder, A., Sanchez-Sanchez, A., Gadonneix, P., Masson, E., Ouederni, A., & Celzard, A. (2018). The severity "
    "factor as a useful tool for producing hydrochars and derived carbon materials. *Environmental Science and "
    "Pollution Research, 25*(2), 1497–1507. https://doi.org/10.1007/s11356-017-0366-7",
    "Kulkarni, A., Baker, R., Abdoulmomine, N., Adhikari, S., & Bhavnani, S. (2016). Experimental study of "
    "torrefied pine as a gasification fuel using a bubbling fluidized bed gasifier. *Renewable Energy, 93*, "
    "460–468. https://doi.org/10.1016/j.renene.2016.03.006",
    "Leiva-González, J., Araya, C., Palacios, J., Vargas, S., Cubillos, F., Diaz-Robles, L., & Vallejo, F. (2025). "
    "Multi-objective optimization using life cycle assessment for biomass utilization in hydrothermal "
    "carbonization and gasification. *Clean Energy Science and Technology, 3*(4), Article 493. "
    "https://doi.org/10.18686/cest493",
    "Lombardi, L., Tuci, F., Śliz, M., Czerwińska, K., Fabrizi, S., & Wilk, M. (2023). Life cycle assessment of the "
    "hydrothermal carbonization process applied to the wet fraction mechanically separated from municipal mixed "
    "waste. *Waste Management, 166*, 181–193. https://doi.org/10.1016/j.wasman.2023.04.043",
    "Medina-Martos, E., Istrate, I.-R., Villamil, J. A., Gálvez-Martos, J.-L., Dufour, J., & Mohedano, A. F. (2020). "
    "Techno-economic and life cycle assessment of an integrated hydrothermal carbonization system for sewage sludge. "
    "*Journal of Cleaner Production, 277*, 122930. https://doi.org/10.1016/j.jclepro.2020.122930",
    "Mendecka, B., Lombardi, L., Micali, F., & De Risi, A. (2020). Energy recovery from olive pomace by hydrothermal "
    "carbonization on hypothetical industrial scale: A LCA perspective. *Waste and Biomass Valorization, 11*, "
    "5503–5519. https://doi.org/10.1007/s12649-020-01212-0",
    "Overend, R. P., & Chornet, E. (1987). Fractionation of lignocellulosics by steam-aqueous pretreatments. "
    "*Philosophical Transactions of the Royal Society of London. Series A, Mathematical and Physical Sciences, "
    "321*(1561), 523–536. https://doi.org/10.1098/rsta.1987.0029",
    "Pandey, B., Prajapati, Y. K., & Sheth, P. N. (2019). Recent progress in thermochemical techniques to produce "
    "hydrogen gas from biomass: A state of the art review. *International Journal of Hydrogen Energy, 44*, "
    "25384–25415. https://doi.org/10.1016/j.ijhydene.2019.08.031",
    "Peters, M. S., Timmerhaus, K. D., & West, R. E. (2003). *Plant design and economics for chemical engineers* "
    "(5th ed.). McGraw-Hill. [verificar]",
    "Spearman, C. (1904). The proof and measurement of association between two things. *The American Journal of "
    "Psychology, 15*(1), 72–101. https://doi.org/10.2307/1412159",
    "Taskhiri, M. S., Jeswani, H., Geldermann, J., & Azapagic, A. (2019). Optimising cascaded utilisation of wood "
    "resources considering economic and environmental aspects. *Computers & Chemical Engineering, 124*, 302–316. "
    "https://doi.org/10.1016/j.compchemeng.2019.01.004",
    "Urbanowska, A., Kabsch-Korbutowicz, M., Wnukowski, M., Seruga, P., Baranowski, M., Pawlak-Kruczek, H., … "
    "Niedźwiecki, Ł. (2020). Treatment of liquid by-products of hydrothermal carbonization (HTC) of agricultural "
    "digestate using membrane separation. *Energies, 13*(1), 262. https://doi.org/10.3390/en13010262",
    "U.S. Environmental Protection Agency. (2003). *Compilation of air pollutant emission factors (AP-42), Volume I, "
    "Section 1.6: Wood residue combustion in boilers*. https://www.epa.gov/air-emissions-factors-and-quantification/ap-42-compilation-air-emissions-factors-stationary-sources",
    "U.S. Environmental Protection Agency. (2022). *Tool for the Reduction and Assessment of Chemical and other "
    "Environmental Impacts (TRACI), version 2.2* [Data set]. "
    "https://www.epa.gov/chemical-research/tool-reduction-and-assessment-chemicals-and-other-environmental-impacts-traci",
    "Wagner, W., & Pruß, A. (2002). The IAPWS formulation 1995 for the thermodynamic properties of ordinary water "
    "substance for general and scientific use. *Journal of Physical and Chemical Reference Data, 31*(2), 387–535. "
    "https://doi.org/10.1063/1.1461829",
    "Zeng, M., Ge, Z., Ma, Y., Zha, Z., & Zhang, H. (2021). On-line analysis of the correlation between gasification "
    "characteristics and microstructure of woody biowaste after hydrothermal carbonization. *Bioresource Technology, "
    "342*, 126009. https://doi.org/10.1016/j.biortech.2021.126009",
]


# ---------------------------------------------------------------------------------------------------------
# Formato de cifras
# ---------------------------------------------------------------------------------------------------------
def n(x, sig=4):
    """Cifra con `sig` cifras significativas, sin notación científica salvo magnitudes extremas."""
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return "n.d."
    x = float(x)
    if x == 0:
        return "0"
    if abs(x) >= 1e5 or abs(x) < 1e-3:
        return f"{x:.{max(sig - 1, 1)}e}"
    digits = max(sig - int(np.floor(np.log10(abs(x)))) - 1, 0)
    return f"{x:.{digits}f}"


def _fu(R):
    return plotting.fu_label(R["fu"])


def _obj2(R):
    return catalog.CATEGORY_INFO[R["obj2"]]


def _dominant(R, cat):
    st = R["comp"]["stage_FU"][cat]
    tot = sum(max(v, 0.0) for v in st.values())
    s = max(st, key=lambda k: st[k])
    return s, (100.0 * st[s] / tot if tot > 0 else 0.0)


def _nsga_defaults():
    sig = inspect.signature(optimizer.nsga2).parameters
    return {k: sig[k].default for k in ("eta_c", "eta_m", "pc", "pm") if k in sig}


def _case(R):
    """Caso de validación de la corrida (dict de cases.CASES) o None."""
    return cases.CASES.get(R["cfg"].get("case_id") or "")


def _prov(R):
    case = _case(R)
    return {p["key"]: p for p in case["provenance"]} if case else {}


def _src(R, key, default):
    """Fuente de un parámetro: la procedencia del caso si existe (en inglés, para las tablas)."""
    pv = _prov(R).get(key)
    if not pv:
        return default
    short = _case(R)["short"]
    mod = " (case value; may have been modified)" if R["validation"]["modified"] else ""
    if pv["origin"] == "article":
        return f"{short}, {pv['source']}{mod}"
    return f"CIRCULA assumption (not reported by {short}){mod}"


# ---------------------------------------------------------------------------------------------------------
# Tablas (inglés). Cada tabla: {"title", "columns", "rows"}
# ---------------------------------------------------------------------------------------------------------
def _vmark(v):
    return "✓" if v else "✗ (pending)"


def _smark(status):
    """Estado de un parámetro de catalog.PARAMS para la columna «Verified» de la Table 2."""
    return {"verified": "✓", "calibrated": "calibrated with published data",
            "literature": "literature value (secondary source)"}.get(status, "✗ (pending)")


def make_tables(R):
    p, cfg = R["p"], R["cfg"]
    fs = R["feedstock"]
    props = fs["props"]
    fu = _fu(R)
    T = {}
    # ---------------- Table 1
    rows = []
    prop_labels = [("moisture_pct", "Moisture (as received)", "% w.b."), ("VM_pct", "Volatile matter", "% d.b."),
                   ("FC_pct", "Fixed carbon", "% d.b."), ("ash_pct", "Ash", "% d.b."),
                   ("C_pct", "C", "% d.b."), ("H_pct", "H", "% d.b."), ("O_pct", "O", "% d.b."),
                   ("N_pct", "N", "% d.b."), ("S_pct", "S", "% d.b."), ("bulk_density_kg_m3", "Bulk density", "kg/m³")]
    src_fs = fs["source"]
    for k, lab, u in prop_labels:
        v = props.get(k)
        rows.append([lab, n(v) if v is not None else "by difference", u,
                     _src(R, f"feedstock.overrides.{k}", src_fs)])
    hhv_src = "User input" if R["feedstock"]["HHV_given"] else "Estimated, Channiwala & Parikh (2002)"
    rows.append(["HHV (dry basis)", n(R["feedstock"]["HHV_used_MJ_kg"]), "MJ/kg", hhv_src])
    pb = "process.bounds."
    b = cfg["process"]["bounds"]
    for key, lab, u in [("T_htc_C", "HTC temperature (bounds)", "°C"), ("t_htc_min", "HTC residence time (bounds)", "min"),
                        ("water_ratio", "Water-to-dry-biomass ratio (bounds)", "kg/kg"),
                        ("heat_recovery", "Heat-recovery effectiveness ε (bounds)", "-"),
                        ("water_recycle", "Process-water recycle fraction r (bounds)", "-"),
                        ("eta_tr", "Effluent-treatment efficiency η_tr (bounds)", "-")]:
        rows.append([lab, f"{n(b[key][0])} – {n(b[key][1])}", u,
                     _src(R, pb + key, "User input (decision-variable range)")])
    rows += [
        ["Feed rate (wet)", n(p["feed_kg_h"]), "kg/h", _src(R, "process.feed_kg_h", "User input")],
        ["Operating time", n(p["operating_h_y"]), "h/year", _src(R, "process.operating_h_y", "User input")],
        ["Feedstock transport distance", n(p["transport_km"]), "km", _src(R, "lca.transport_km", "User input")],
        ["Gasifier equivalence ratio (ER)", n(p["ER"]), "-",
         _src(R, "process.fixed.ER", catalog.PARAMS["ER"]["source"])],
        ["External heat source", {"electricity": "Electricity", "natural_gas": "Natural gas"}[
            p["external_heat_source"]], "-", _src(R, "process.fixed.external_heat_source", "User input")],
        ["Heat integration", {"internal": "Internal (own steam covers HTC and drying)",
                              "none": "None (all heat external; all steam exported)"}[p["heat_integration"]], "-",
         _src(R, "process.fixed.heat_integration", "User input")],
        ["Export-steam credit", "Yes" if p["steam_credit"] else "No", "-",
         _src(R, "process.fixed.steam_credit", "User input")],
        ["Functional unit", R["fu"], "-", _src(R, "process.functional_unit", "ISO 14040/14044")],
        ["Electricity grid", R["grid"]["name"], "-", _src(R, "lca.grid", R["grid"]["source"])],
    ]
    T["table1_feedstock_process"] = {"title": "Table 1. Feedstock characterization and process parameters",
                                     "columns": ["Parameter", "Value", "Unit", "Source"], "rows": rows}
    # ---------------- Table 2
    rows = []
    skip = {"feed_kg_h", "operating_h_y", "transport_km", "ER"}   # ya están en la Table 1
    for k, pr in catalog.PARAMS.items():
        if k not in skip:
            rows.append([pr["label_en"], (("Yes" if p[k] else "No") if isinstance(p[k], (bool, np.bool_)) else n(p[k])), pr["unit"],
                         _src(R, catalog.CONFIG_PATHS.get(k, f"params.{k}"), pr["source"]), _smark(pr["status"])])
    gid = cfg["lca"]["grid"]
    g = catalog.get_grid(gid)
    gv = catalog.GRID_VERIFIED_PROPS.get(gid, [])
    for prop, cat in catalog.GRID_PROP_TO_CAT.items():
        ci = catalog.CATEGORY_INFO[cat]
        rows.append([f"Grid ({g['name']}): {ci['label_en']}", n(p[f"grid_{cat}"]), f"{ci['unit']}/kWh",
                     _src(R, f"lca.grid_overrides.{prop}", g["source"]),
                     _vmark(prop in gv or g.get("verified", False))])
    for cat in catalog.CATEGORIES:
        info = catalog.TRACI[cat]
        if info["cf"]:
            vals = "; ".join(f"{s} {n(v, 3)}" for s, v in info["cf"].items())
            rows.append([f"TRACI 2.1 foreground CFs: {catalog.CATEGORY_INFO[cat]['label_en']}", vals, info["unit"],
                         info["source"], _vmark(all(info["verified"].values()))])
    for key, bgd in catalog.BACKGROUND.items():
        vals = "; ".join(f"{c} {n(v, 3)}" for c, v in bgd["factors"].items())
        lit = bgd.get("literature_cats") or []
        rows.append([f"Background: {bgd['label']}", vals, f"per {bgd['unit']}", bgd["source"],
                     _vmark(bgd["verified"]) if not lit else
                     f"literature value (secondary source) for {', '.join(lit)}; others ✗ (pending)"])
    T["table2_inventory_cost"] = {"title": "Table 2. Life-cycle inventory and cost parameters",
                                  "columns": ["Parameter", "Value", "Unit", "Source", "Verified"], "rows": rows}
    # ---------------- Table 3: Pareto / compromiso
    F, X, out = R["front"]["F"], R["front"]["X"], R["front"]["out"]
    m = len(F)
    pick = {R["front"]["idx_min_f1"]: "Minimum LCC", R["front"]["idx_min_f2"]: f"Minimum {R['obj2']}"}
    seen = {(round(float(F[i, 0]), 6), round(float(F[i, 1]), 6)) for i in pick}
    for q in np.linspace(0, m - 1, 5).round().astype(int):
        key = (round(float(F[q, 0]), 6), round(float(F[q, 1]), 6))
        if key not in seen:       # un frente degenerado no repite filas idénticas
            seen.add(key)
            pick.setdefault(int(q), "Pareto point")
    pick[R["front"]["idx"]] = "TOPSIS compromise"
    o2 = _obj2(R)
    cols = ["Solution", "T (°C)", "t (min)", "Water ratio", "ε", "r", "η_tr", f"LCC (USD/{fu})",
            f"{R['obj2']} ({o2['unit']}/{fu})", "Y_daf", "EY"]
    rows = []
    for i in sorted(pick, key=lambda j: F[j, 0]):
        rows.append([pick[i], n(X[i, 0]), n(X[i, 1]), n(X[i, 2], 3), n(X[i, 3], 3), n(X[i, 4], 3), n(X[i, 5], 3), n(F[i, 0]),
                     n(F[i, 1]), n(out["Y_daf"][i], 3), n(out["EY"][i], 3)])
    T["table3_pareto"] = {"title": f"Table 3. Selected solutions of the Pareto front ({m} non-dominated solutions) "
                                   "and TOPSIS compromise", "columns": cols, "rows": rows}
    # ---------------- Table 4: Monte Carlo
    mc = R["mc"]["stats"]
    c = R["comp"]["out"]
    rows = []
    for key in ["LCC"] + catalog.CATEGORIES:
        st = mc[key]
        if key == "LCC":
            lab, unit = "LCC", f"USD/{fu}"
        else:
            ci = catalog.CATEGORY_INFO[key]
            lab, unit = f"{ci['label_en']} ({key})", f"{ci['unit']}/{fu}"
        rows.append([lab, unit, n(c[key]), n(st["mean"]), n(st["sd"]), n(st["p2_5"]), n(st["p97_5"])])
    T["table4_montecarlo"] = {
        "title": f"Table 4. Monte Carlo results at the TOPSIS compromise (n = {R['mc']['n']})",
        "columns": ["Output", "Unit", "Deterministic", "Mean", "SD", "2.5th percentile", "97.5th percentile"],
        "rows": rows}
    # ---------------- Table 5: comparación con el estudio publicado (solo con caso de validación)
    val = R.get("validation")
    if val:
        case = _case(R)
        en = {r["key"]: r.get("label_en", r["label"]) for r in case["reported"]}
        kinds = {r["key"]: r.get("kind", "ratio") for r in case["reported"]}
        rows = []
        for r in val["rows"]:
            verdict = "n/a (modified)" if r["within"] is None else ("Yes" if r["within"] else "No")
            kind = {"ratio": f"ratio within ×{r['tolerance']:g}" if r.get("tolerance") else "ratio",
                    "min_share": "share ≥ published threshold", "top_stage": "stage ranked first"}[kinds[r["key"]]]
            circ = n(r["circula"], 3)
            rows.append([en[r["key"]], circ, n(r["published"], 3), r["unit"],
                         n(r["ratio"], 3) if r["ratio"] is not None else "n.d.", kind, verdict,
                         "Yes" if r["like_for_like"] else "No", r["page"]])
        mod = " Configuration modified by the user: comparison is informative only, not a validation." \
            if val["modified"] else ""
        T["table5_validation"] = {
            "title": f"Table 5. Comparison with published results ({val['short']}); magnitudes per hour of operation or "
                     f"per the basis stated for each metric; hierarchy metrics compare shares or stage order.{mod}",
            "columns": ["Metric", "CIRCULA", "Published", "Unit", "Ratio (CIRCULA/published)", "Comparison",
                        "Verdict", "Like-for-like", "Page"], "rows": rows}
    return T


# ---------------------------------------------------------------------------------------------------------
# Narrativa (español). Devuelve listas de párrafos por sección
# ---------------------------------------------------------------------------------------------------------
def _fmt_val(v):
    if isinstance(v, (list, tuple)):
        return " a ".join(n(x) for x in v)
    if isinstance(v, bool):
        return "sí" if v else "no"
    if isinstance(v, (int, float)):
        return n(v)
    return str(v)


def _provenance_section(R):
    """Sección de Métodos: de dónde sale cada parámetro del caso de validación."""
    from . import pipeline
    case, cfg = _case(R), R["cfg"]
    units = {f["key"]: f["unit"] for f in catalog.FIELDS}
    art, ass = [], []
    for pv in case["provenance"]:
        v = pipeline.effective_value(cfg, pv["key"])
        u = units.get(pv["key"], "")
        txt = f"{pv['label']} = {_fmt_val(v)}{' ' + u if u else ''}"
        if pv["origin"] == "article":
            art.append(f"{txt} ({pv['source']})")
        else:
            ass.append(f"{txt} ({pv['note']})")
    intro = (f"La configuración parte del caso de validación {case['short']} (circula/cases.py). ")
    if R["validation"]["modified"]:
        intro += ("El usuario la modificó después de cargar el caso o difiere de él: los valores de abajo son los "
                  "de esta corrida y la procedencia describe el caso original. ")
    return ("2.13 Procedencia de los parámetros del caso de validación", [
        intro + "Parámetros reportados por el artículo: " + "; ".join(art) + ".",
        "Supuestos de CIRCULA (el artículo no los reporta): " + "; ".join(ass) + "."])


def _methods(R):
    p, cfg = R["p"], R["cfg"]
    fs = R["feedstock"]
    fu, fu_es = R["fu"], catalog.FUNCTIONAL_UNITS[R["fu"]]
    opt, unc = cfg["optimization"], cfg["uncertainty"]
    nd = _nsga_defaults()
    b = cfg["process"]["bounds"]
    o2 = _obj2(R)
    n_unc = len(R["mc"]["unc_names"])
    g = R["grid"]
    heat = {"electricity": "electricidad (η = %s)" % n(p["eta_el"]),
            "natural_gas": "gas natural (η = %s)" % n(p["eta_ng"])}[p["external_heat_source"]]
    sec = []
    sec.append(("2.1 Unidad funcional y límites del sistema", [
        f"La unidad funcional es {fu_es} y todos los resultados (costo del ciclo de vida, impactos y objetivos) se "
        f"expresan por esa unidad (ISO 14040:2006; ISO 14044:2006). El sistema se analiza de la cuna a la puerta de "
        f"la planta e incluye: el transporte del residuo ({n(p['transport_km'])} km en línea recta, convertidos en distancia por carretera con una tortuosidad "
        f"τ = {n(p['tortuosity'])}{' e ida y vuelta para el costo' if p['transport_roundtrip'] else ', solo de ida'}), la carbonización "
        f"hidrotermal (HTC) con integración térmica, la separación sólido-líquido y el secado del hidrochar, su "
        f"gasificación con quemador y caldera de vapor, el tratamiento de la purga acuosa y la disposición de las "
        f"cenizas (transporte de {n(p['ash_km'])} km). La planta procesa {n(p['feed_kg_h'])} kg/h de residuo "
        f"húmedo durante {n(p['operating_h_y'])} h/año. El CO₂ biogénico se informa, pero no se suma al "
        f"calentamiento global. Quedan fuera la construcción de la planta (solo se considera su costo) y los "
        f"reactivos del tratamiento de efluentes (solo se considera su costo)."]))
    sec.append(("2.2 Caracterización del residuo", [
        f"El residuo es «{fs['name']}» (fuente: {fs['source']}). La humedad se expresa en base húmeda y las demás "
        f"propiedades en base seca. Cuando no hay calorimetría, el poder calorífico superior se estima con la "
        f"correlación de Channiwala y Parikh (2002): HHV = 0.3491 C + 1.1783 H + 0.1005 S − 0.1034 O − 0.0151 N − "
        f"0.0211 A (porcentajes en base seca). Aquí el HHV usado es {n(fs['HHV_used_MJ_kg'])} MJ/kg "
        f"({'informado por el usuario' if fs['HHV_given'] else 'estimado con esa correlación'}). El validador exige "
        f"VM + FC + A = 100 ± 1, C + H + O + N + S + A = 100 ± 2 (O por diferencia si falta) y 0 ≤ humedad < 95 %."]))
    sec.append(("2.3 Modelo de la carbonización hidrotermal (HTC)", [
        f"La severidad se calcula con el factor de severidad de Overend y Chornet (1987), aplicado a la HTC como en Jeder et al. (2018): log R₀ = log₁₀[t · exp((T − 100)/14.75)], "
        f"con t en min y T en °C. El rendimiento de hidrochar orgánico (base seca sin cenizas) decrece con la "
        f"severidad: Y_daf = y∞ + (y₀ − y∞) · exp[−k_y (log R₀ − 3)] + b_r · r, con y₀ = {n(p['y0'])}, "
        f"y∞ = {n(p['y_inf'])}, k_y = {n(p['k_y'])} y b_r = {n(p['b_r'])}. El gas HTC (CO₂ biogénico) es "
        f"g = g₀ + g₁ (log R₀ − 3), con g₀ = {n(p['g0'])} y g₁ = {n(p['g1'])} kg/kg daf; los orgánicos disueltos son "
        f"L = 1 − Y_daf − g. La densificación energética es ED = 1 + d₁ (1 − Y_daf)^d₂ (d₁ = {n(p['d1'])}, "
        f"d₂ = {n(p['d2'])}; d₁ se calibró con los datos de densificación energética de Urbanowska et al., 2020, y "
        f"Mendecka et al., 2020, mediante validación cruzada, docs/VALIDACION.md); el rendimiento energético es EY = Y_daf · ED y el validador exige EY < 1. Las "
        f"retenciones en el hidrochar son fracciones del elemento alimentado (C_char = min({n(p['C_char_max'])}, "
        f"C_daf·ED); H_char = {n(p['H_char_factor'])}·H_daf; N retenido = {n(p['n_ret'])}; S retenido = "
        f"{n(p['s_ret'])}); el gas HTC es CO₂ y el resto de cada elemento va a los orgánicos disueltos, cuya "
        f"composición (C, H, O, N, S) se obtiene por diferencia de cada elemento. Con ella se calculan su DQO teórica "
        f"(estequiometría CcHhOoNn, N como NH₃) y su HHV (Channiwala y Parikh, 2002). Una "
        f"fracción {n(p['a_ret'])} de las cenizas queda en el hidrochar. La energía de los orgánicos disueltos se "
        f"obtiene por diferencia (E_residuo + ΔH_r = E_hidrochar + E_líquido, con ΔH_r = {n(p['dH_r_MJ_kg'])} "
        f"MJ/kg daf) y su HHV implícito debe estar entre 5 y 30 MJ/kg. La fracción r·k_acc (k_acc = {n(p['k_acc'])}) "
        f"de los orgánicos disueltos se reabsorbe en el hidrochar al recircular el agua. La presión es "
        f"p = {n(p['p_margin'])} · p_sat(T), con p_sat según la formulación IAPWS de Wagner y Pruß (2002)."]))
    sec.append(("2.4 Energía e integración térmica", [
        f"El calor sensible de la suspensión es Q_s = (m_w · cp_w + m_ds · cp_b)(T − T₀), con cp_w = {n(p['cp_w'])} "
        f"kJ/kg·K, cp_b = {n(p['cp_b'])} kJ/kg·K y T₀ = {n(p['T0_C'])} °C. Un intercambiador contracorriente de "
        f"capacidades equilibradas recupera ε · Q_s (NTU = ε/(1 − ε); A = NTU · C_min/U con U = {n(p['U_HX'])} "
        f"kW/m²·K) y la aproximación mínima de {n(p['dT_min'])} K impone (1 − ε)(T − T₀) ≥ ΔT_min. Las pérdidas del "
        f"reactor son f_loss · Q_s · (t/30), con f_loss = {n(p['f_loss'])}. El hidrochar se filtra hasta "
        f"una humedad que depende de la severidad, M_f = m_lo + (m_hi − m_lo)·exp[−k_f (log R₀ − 3)] "
        f"(m_hi = {n(p['cake_m_hi'])}, m_lo = {n(p['cake_m_lo'])}, k_f = {n(p['cake_k_f'])}; forma funcional supuesta por CIRCULA, motivada cualitativamente por Funke y Ziegler, 2010), "
        f"y se seca hasta {n(100 * p['dried_moisture'])} % con una "
        f"eficiencia de {n(p['eta_dry'])} y {n(p['latent_MJ_kg'])} MJ/kg evaporado. La bomba de alta presión consume "
        f"W_p = (m_suspensión/ρ)(p − p₀)/η_p (η_p = {n(p['eta_pump'])}); los equipos auxiliares, "
        f"{n(p['e_aux_kWh_t'])} kWh/t de residuo seco, y el soplante, {n(p['blower_kWh_kg'])} kWh/kg de aire."]))
    sec.append(("2.5 Gasificación, quemador y vapor", [
        f"El hidrochar seco se gasifica con aire a una razón de equivalencia ER = {n(p['ER'])} (aire "
        f"estequiométrico A_st = 11.53 C + 34.34 (H − O/8) + 4.32 S) y el gas de síntesis se quema con un exceso de "
        f"aire global λ = {n(p['lambda_burner'])} (el rango habitual de ER con aire, 0.20-0.34, es coherente con "
        f"Pandey et al., 2019). La energía del gas es E_syn = CGE · E_hidrochar "
        f"(CGE = CGE₀ + c_ED·(ED − 1), con CGE₀ = {n(p['CGE_0'])} y c_ED = {n(p['c_ED_CGE'])}, acotada a "
        f"[{n(p['CGE_min'])}, {n(p['CGE_max'])}]; forma funcional supuesta por CIRCULA, motivada cualitativamente por Gunarathne et al., 2014; CGE₀ y el techo corresponden a CGE medidas con aire en gasificadores autotérmicos, Cerone et al., 2016; Cerone y Zimbardi, 2018; Carmo-Calado et al., 2023; c_ED, indicativo, va de 0, porque la biomasa torrefactada no mejora la CGE, Kulkarni et al., 2016, a 0.5, dentro de la pendiente medida con vapor por Zeng et al., 2021) y el vapor generado es η_b · E_syn (η_b = {n(p['eta_b'])}). {'El vapor cubre primero el calor del HTC y del secado; el déficit' if p['heat_integration'] == 'internal' else 'Sin integración del calor (heat_integration = none), todo el calor del HTC y del secado proviene de la fuente externa y todo el vapor se exporta como producto; el calor externo'} "
        f"se cubre con {heat}; el excedente se exporta "
        f"{'y se acredita como sustitución de una caldera de gas natural' if p['steam_credit'] else 'sin acreditarse'}. "
        f"Las emisiones de combustión son: SO₂ = 2 · S · (1 − s_capt), NOx (como NO₂) = (46/14) · N · f_NOx "
        f"(f_NOx = {n(p['f_NOx'])}), CH₄ y N₂O según IPCC (2006) ({n(p['ef_CH4_kg_TJ'])} y {n(p['ef_N2O_kg_TJ'])} "
        f"kg/TJ), PM2.5 = {n(p['ef_PM_kg_GJ'])} kg/GJ y CO = {n(p['ef_CO_kg_GJ'])} kg/GJ (U.S. EPA, 2003, caldera de madera)."]))
    sec.append(("2.6 Efluente líquido", [
        f"El agua de proceso es W = R_w · m_ds. Una fracción r se recircula; el agua de reposición es el agua del "
        f"circuito menos el agua recirculada y la humedad del residuo. La carga orgánica de la purga es "
        f"L · m_daf · (1 − r · k_acc) con DQO teórica de {n(R['comp']['streams']['COD_gen_kg_h'] / max(R['comp']['streams']['DOC_kg_h'], 1e-12), 3)} kg O₂/kg en el compromiso (estequiometría de la composición del líquido). Las cenizas disueltas se disponen como lodo del tratamiento. La eficiencia de tratamiento η_tr "
        f"(ultrafiltración y oxidación) es la sexta variable de decisión. La electricidad y los reactivos por kg de "
        f"DQO afluente crecen como f(η) = ln[1/(1 − η)]/ln[1/(1 − {n(p['eta_tr_ref'])})], de modo que a "
        f"η = {n(p['eta_tr_ref'])} equivalen a {n(p['e_tr_kWh_kgCOD'])} kWh y {n(p['reagent_USD_kgCOD'])} USD por kg "
        f"de DQO eliminada (η = 0 significa efluente sin tratar: sin electricidad, reactivos ni planta), y el CAPEX de la planta escala además con f(η)^{n(p['capex_exp'])}. La electricidad de referencia es una cota "
        f"de destrucción de DQO; la ósmosis inversa de Lombardi et al. (2023) consume ≈ 0.33 kWh/kg de DQO separada (cálculo propio), "
        f"pero solo concentra la DQO. Esto genera el "
        f"conflicto entre costo y emisiones del efluente (EP, ecotoxicidad). La ecotoxicidad de agua dulce "
        f"caracteriza los orgánicos residuales con factores USEtox de TRACI 2.2 (U.S. Environmental Protection "
        f"Agency, 2022) para ácido acético ({n(catalog.TRACI['ECOTOX']['cf']['acetic_acid'])}), furfural "
        f"({n(catalog.TRACI['ECOTOX']['cf']['furfural'])}) y fenol ({n(catalog.TRACI['ECOTOX']['cf']['phenol'])}) "
        f"CTUe/kg, ponderados por la especiación f_acids = {n(p['f_acids'])}, f_furans = {n(p['f_furans'])} y "
        f"f_phenolics = {n(p['f_phenolics'])}, calibradas con las medidas de Urbanowska et al. (2020; ácidos orgánicos "
        f"dominantes, fenoles ~5 %, sin furanos detectados) y Corvalán et al. (2021; ácido acético 29.07 y fenol 1.95 kg/t); "
        f"es una especiación de residuos de otro tipo y debe sustituirse por la medida del agua de proceso propia."]))
    sec.append(("2.7 Análisis de ciclo de vida (ACV)", [
        f"Se aplica TRACI 2.1/2.2 (Bare, 2011, 2012; U.S. Environmental Protection Agency, 2022) en siete categorías de impacto: calentamiento global (GWP), "
        f"acidificación (AP), eutrofización (EP), agotamiento del ozono (ODP), material particulado (efectos "
        f"respiratorios, PM2.5), formación de smog y ecotoxicidad de agua dulce. Los factores de GWP, AP, smog, PM y ecotoxicidad son de TRACI 2.2 (idénticos a los de 2.1 para estas sustancias); el de eutrofización es de TRACI 2.1 (la EPA lo retiró en 2.2). Las emisiones de primer plano "
        f"(combustión, efluente y cenizas) se caracterizan con los factores de la Tabla 2; el segundo plano "
        f"(electricidad de la red «{g['name']}», camión, gas natural y disposición de cenizas) usa factores por "
        f"unidad; el camión (0.13 kg CO₂-eq/t·km) y el gas natural (0.067 kg CO₂-eq/MJ) son de Taskhiri et al. (2019, "
        f"Tabla 7; fuente secundaria) y las demás categorías de segundo plano son indicativas. Las emisiones de transporte usan "
        f"t·km de ida con la tortuosidad (τ·d). Los resultados se desglosan por etapa: transporte, HTC (calor y electricidad), secado, "
        f"gasificación y combustión, tratamiento de efluentes, emisiones del efluente y crédito de vapor."]))
    sec.append(("2.8 Análisis de costos del ciclo de vida (LCCA)", [
        f"El costo por unidad funcional suma el OPEX (residuo, transporte, agua de reposición, electricidad, calor "
        f"externo, reactivos, cenizas y mano de obra); el transporte del residuo cuesta FC + β·τ·d·k_rt por tonelada "
        f"(Golecha y Gan, 2016, Tabla 2 y Ec. 23: FC = {n(p['transport_fixed_USD_t'])} USD/t, β = {n(p['transport_USD_tkm'])} USD/t·km, "
        f"τ = {n(p['tortuosity'])}, k_rt = {2 if p['transport_roundtrip'] else 1}; el año de los USD no se declara y no se aplica "
        f"actualización por inflación), el mantenimiento ({n(100 * p['maintenance_frac'])} % del "
        f"CAPEX por año; Medina-Martos et al., 2020) y el CAPEX anualizado con el factor de recuperación de capital "
        f"CRF = i(1 + i)ⁿ/[(1 + i)ⁿ − 1] (i = {n(100 * p['discount_rate'])} %, n = {n(p['lifetime_y'])} años). El "
        f"CAPEX de cinco equipos (reactor HTC, intercambiador, gasificador y caldera, filtro y secador, planta de "
        f"efluentes) sigue la regla de escala C = C_ref (S/S_ref)^{n(p['capex_exp'])} con un factor de instalación "
        f"de {n(p['install_factor'])} (Peters et al., 2003). Los costos de referencia son indicativos."]))
    sec.append(("2.9 Optimización multiobjetivo y selección del compromiso", [
        f"Las seis variables de decisión son la temperatura ({n(b['T_htc_C'][0])}–{n(b['T_htc_C'][1])} °C), el tiempo "
        f"({n(b['t_htc_min'][0])}–{n(b['t_htc_min'][1])} min), la razón agua/biomasa seca "
        f"({n(b['water_ratio'][0])}–{n(b['water_ratio'][1])}), la eficacia de recuperación de calor "
        f"({n(b['heat_recovery'][0])}–{n(b['heat_recovery'][1])}) y la fracción de agua recirculada "
        f"({n(b['water_recycle'][0])}–{n(b['water_recycle'][1])}) y la eficiencia de tratamiento del efluente "
        f"({n(b['eta_tr'][0])}–{n(b['eta_tr'][1])}). Los objetivos, ambos a minimizar, son el LCC y "
        f"{o2['label'].lower()} ({R['obj2']}). Se usó NSGA-II (Deb et al., 2002) con población {R['nsga']['pop']}, "
        f"{R['nsga']['gens']} generaciones, cruce binario simulado (η_c = {n(nd['eta_c'])}, probabilidad "
        f"{n(nd['pc'])}), mutación polinomial (η_m = {n(nd['eta_m'])}, probabilidad 1/{len(model.DECISION_NAMES)}), manejo de restricciones "
        f"por dominancia restringida y semilla {opt['seed']} (numpy.random.default_rng). Se mantiene un archivo "
        f"externo con todas las soluciones factibles evaluadas, se devuelve su conjunto no dominado sin duplicados y "
        f"se aplica un pulido local de una evaluación (perturbaciones de ±1 % del rango por coordenada); el resultado "
        f"se llama frente no dominado aproximado. La convergencia se evalúa con {len(R['convergence']['seeds']) - 1} "
        f"semillas adicionales (hipervolumen con referencia común). Las restricciones son la "
        f"aproximación del intercambiador, la coherencia del HHV del líquido, fracciones elementales del líquido ≥ 0, "
        f"HHV implícito de los orgánicos, L ≥ 0, sólidos ≤ 25 %, presión ≤ 50 bar y flujos de agua no negativos. El compromiso se elige con TOPSIS (Hwang & Yoon, 1981) con pesos "
        f"{n(opt['topsis_weights'][0])} (LCC) y {n(opt['topsis_weights'][1])} ({R['obj2']})."]))
    sec.append(("2.10 Incertidumbre y sensibilidad", [
        f"Se realizó un Monte Carlo de {R['mc']['n']} simulaciones (semilla {R['mc']['seed']}) en la solución de "
        f"compromiso, con distribuciones triangulares independientes sobre {n_unc} parámetros escalares marcados "
        f"como inciertos (precios ±20 %, factores de la red ±15 %, coeficientes de rendimiento ±10 %, costos de "
        f"referencia ±30 %, fracciones de especiación f_furans y f_phenolics ±50 % (f_acids = 1 − el resto); el detalle por parámetro está en la Tabla 2 y en el "
        f"paquete de reproducibilidad). Se reportan media, desviación estándar e intervalo de incertidumbre del 95 % "
        f"(percentiles 2.5–97.5). Los multiplicadores grid_mult y background_mult son comunes: escalan a la vez "
        f"las siete categorías (correlación total entre categorías); los factores de emisión de primer plano varían "
        f"±30 % (CH₄, N₂O, PM2.5, CO), ±10 % (f_NOx) y los de la red ±15 %. La sensibilidad global es el coeficiente de correlación de rangos de "
        f"Spearman (1904) entre cada parámetro y los dos objetivos."]))
    sec.append(("2.11 Validación física", [
        "El caso base (punto medio de los rangos), todo el frente de Pareto y el compromiso pasan por un validador "
        "con comprobaciones separadas. (a) Cierre de cada elemento (C, H, O, N, S): la alimentación se compara con "
        "hidrochar + gas HTC + líquido disuelto, con la masa de cada elemento calculada desde la composición de cada "
        "corriente (error < 0.1 %). (b) Coherencia energética: el HHV del líquido implícito en el balance "
        "[(E_residuo + ΔH_r − E_hidrochar)/m_líquido] se compara con el HHV de su composición elemental "
        f"(Channiwala y Parikh, 2002), con tolerancia de {n(100 * p['tol_HHV_liq'])} %; esta comprobación puede "
        "fallar y, si lo hace, indica qué parámetro revisar (d₁, d₂, C_char_max, n_ret, s_ret). (c) Las fracciones "
        "elementales del líquido, obtenidas por diferencia de cada elemento, deben ser ≥ 0. (d) Cierre global de "
        "masa (< 0.1 %) y de energía (< 1 %), con la electricidad (disipada como calor de baja calidad) excluida de "
        "ambos lados y ΔH_r sin entrar como término de entrada. Además: rendimientos entre 0 y 1, EY < 1, HHV de los "
        "orgánicos entre 5 y 30 MJ/kg, presión ≤ 50 bar y caudales no negativos. El agua recirculada se supone "
        "enfriada a la temperatura ambiente (supuesto conservador: no se acredita calor adicional). El modelo "
        "difiere del estudio de Leiva-González et al. (2025), que no publica las ecuaciones de balance "
        "(sus balances provienen de Aspen HYSYS, p. 4) y no incluye CAPEX ni incertidumbre: CIRCULA emplea "
        "correlaciones abiertas y no lineales con cada coeficiente trazable."]))
    sec.append(("2.12 Reproducibilidad", [
        "El paquete exportado incluye reproduce_analysis.py, que verifica tres niveles: (1) reevaluación "
        "determinista del modelo en las X guardadas (frente y compromiso), con tolerancia relativa 1e-9, válida en "
        "cualquier plataforma; (2) Monte Carlo y Spearman en el compromiso guardado con la misma semilla "
        "(tolerancia relativa 1e-6); (3) reejecución de NSGA-II. Para que la reejecución sea idéntica entre el "
        "navegador (WebAssembly) y CPython nativo, cuyas bibliotecas matemáticas difieren en el último bit de "
        "pow/exp/log, NSGA-II cuantiza las variables de decisión a una rejilla diádica de 2^30 divisiones del "
        "rango y los objetivos y la violación de restricciones a una mantisa de 40 bits tras cada operador, con "
        "ordenamientos estables, desempates por índice y sumas exactas en Monte Carlo y Spearman; los valores "
        "reportados son los cuantizados. Con la opción --estricto, el script exige que, con la misma semilla, el "
        "frente de Pareto (X y F), el compromiso y los intervalos de Monte Carlo coincidan con results.json con "
        "diferencia relativa máxima de 1e-12 e imprime la diferencia máxima en porcentaje. Sin esa opción, si el "
        "frente difiere, se acepta como equivalente dentro de la tolerancia del algoritmo estocástico "
        "(hipervolumen relativo y distancia del nuevo compromiso al frente original, normalizada por el rango de "
        "cada objetivo, 2 %)."]))
    if _case(R):
        sec.append(_provenance_section(R))
    return sec


def _results(R):
    c, base = R["comp"]["out"], R["base"]["out"]
    mc = R["mc"]["stats"]
    fu, o2, ob = _fu(R), R["obj2"], _obj2(R)
    F = R["front"]["F"]
    bal = R["balance"]
    sec = []
    allbal = bal["base"]["closed"] and bal["front"]["closed"] and bal["compromise"]["closed"]
    sec.append(("3.1 Cierre de balances", [
        f"Los balances {'cerraron' if allbal else 'NO cerraron'} en el caso base, en los {len(F)} puntos del frente "
        f"de Pareto y en el compromiso. El error máximo de masa fue {n(max(bal['base']['mass_error_pct'], bal['front']['mass_error_pct'], bal['compromise']['mass_error_pct']), 3)} % "
        f"(umbral 0.1 %) y el de energía {n(max(bal['base']['energy_error_pct'], bal['front']['energy_error_pct'], bal['compromise']['energy_error_pct']), 3)} % "
        f"(umbral 1 %). En el compromiso, las entradas de masa suman {n(R['comp']['streams']['mass_in_kg_h'])} kg/h "
        f"y las salidas {n(R['comp']['streams']['mass_out_kg_h'])} kg/h; las de energía, "
        f"{n(R['comp']['streams']['energy_in_MJ_h'])} y {n(R['comp']['streams']['energy_out_MJ_h'])} MJ/h."]))
    hs = []
    for cat in catalog.CATEGORIES:
        s, pct = _dominant(R, cat)
        hs.append(f"{catalog.CATEGORY_INFO[cat]['label'].lower()}: {catalog.STAGE_LABELS_ES[s].lower()} "
                  f"({n(pct, 3)} %)")
    sec.append(("3.2 Caso base y puntos críticos por etapa", [
        f"En el caso base (punto medio de los rangos: T = {n(R['base']['x'][0])} °C, t = {n(R['base']['x'][1])} min, "
        f"razón agua/biomasa = {n(R['base']['x'][2], 3)}, ε = {n(R['base']['x'][3], 3)}, r = "
        f"{n(R['base']['x'][4], 3)}, η_tr = {n(R['base']['x'][5], 3)}) el LCC es {n(base['LCC'])} USD/{fu} y el {o2} {n(base[o2])} "
        f"{ob['unit']}/{fu}; el rendimiento de hidrochar es {n(base['Y_daf'], 3)} kg/kg daf y el rendimiento "
        f"energético {n(base['EY'], 3)}.",
        f"En el compromiso, la etapa dominante de cada categoría es: " + "; ".join(hs) + " (Figure 2)."]))
    s_gwp, p_gwp = _dominant(R, "GWP")
    sec.append(("3.3 Frente de Pareto", [
        f"NSGA-II encontró un frente no dominado aproximado de {len(F)} soluciones factibles tras "
        f"{R['nsga']['evaluations']} evaluaciones (hipervolumen {n(R['nsga']['hv'])}, con punto de referencia igual "
        f"al máximo más 0.1 veces el rango de cada objetivo). El hipervolumen (referencia común) de "
        f"{len(R['convergence']['hv'])} corridas con semillas {R['convergence']['seeds'][0]}–"
        f"{R['convergence']['seeds'][-1]} varía {n(100 * (R['convergence']['hv_rel_variation'] or 0), 2)} % "
        f"((máx − mín)/media), indicador de convergencia. El LCC del frente va de {n(F[:, 0].min())} a {n(F[:, 0].max())} USD/{fu} y el {o2} de "
        f"{n(F[:, 1].min())} a {n(F[:, 1].max())} {ob['unit']}/{fu} (Figure 1; Table 3). La solución de menor LCC "
        f"tiene {o2} = {n(F[R['front']['idx_min_f1'], 1])} y la de menor {o2} tiene LCC = "
        f"{n(F[R['front']['idx_min_f2'], 0])}."]))
    ab = R["active_bounds"]
    sec[-1][1].append(
        ("Variables en un límite activo (> 90 % de las soluciones a < 1 % del rango): " + ", ".join(
            f"{d['variable']} ({'mínimo' if d['side'] == 'lower' else 'máximo'} = {n(d['bound'])}; "
            f"{n(100 * d['fraction'], 3)} % del frente)" for d in ab) + ". El óptimo reportado depende del rango "
         "elegido para esas variables.") if ab else "Ninguna variable de decisión está en un límite activo.")
    if R["sens_unverified"]:
        sec[-1][1].append("El resultado depende de parámetros no verificados con alta sensibilidad: " + "; ".join(
            f"{catalog.PARAMS[d['parameter']]['label']} ({d['parameter']}, ρ = {n(d['rho'], 3)} con "
            f"{d['output']})" for d in R["sens_unverified"]) + "; su fuente debe verificarse antes de interpretar "
            "el conflicto entre objetivos.")
    dg = R["degeneracy"]
    if dg.get("fixed_point"):
        sec[-1][1].append("Todos los rangos de decisión están fijos (caso de validación de un solo punto de operación): no hay "
                          "optimización, el frente tiene una solución y el compromiso TOPSIS es ese punto; la incertidumbre "
                          "(Monte Carlo) y los balances sí se evalúan en él.")
    elif dg["degenerate"]:
        rho = ("no definible (un objetivo es constante)" if dg["spearman_f1_f2"] is None
               else f"ρ = {n(dg['spearman_f1_f2'], 3)}")
        sec[-1][1].append(
            f"En el dominio explorado los objetivos no están en conflicto significativo: el frente tiene "
            f"{dg['n_distinct']} soluciones distintas y un rango relativo de {n(100 * dg['range_rel_f1'], 2)} % en LCC "
            f"y {n(100 * dg['range_rel_f2'], 2)} % en {o2}; la correlación de Spearman entre ambos objetivos en "
            f"{dg.get('n_space_samples', 0)} diseños factibles muestreados al azar en el espacio de decisión es {rho}. Una sola configuración casi minimiza ambos objetivos, por lo que el "
            f"compromiso TOPSIS que sigue no debe interpretarse como un intercambio entre costo y ambiente.")
    xc = R["comp"]["x"]
    sec.append(("3.4 Solución de compromiso (TOPSIS)", [
        f"TOPSIS (pesos {n(R['cfg']['optimization']['topsis_weights'][0])} y "
        f"{n(R['cfg']['optimization']['topsis_weights'][1])}) selecciona T = {n(xc[0])} °C, t = {n(xc[1])} min, "
        f"razón agua/biomasa = {n(xc[2], 3)}, ε = {n(xc[3], 3)}, r = {n(xc[4], 3)} y η_tr = {n(xc[5], 3)}. Con ello el LCC es "
        f"{n(c['LCC'])} USD/{fu} y el {o2} {n(c[o2])} {ob['unit']}/{fu}; el rendimiento de hidrochar es "
        f"{n(c['Y_daf'], 3)} kg/kg daf (densificación energética {n(c['ED'], 3)}, rendimiento energético "
        f"{n(c['EY'], 3)}). Por hora de operación, el compromiso cuesta {n(c['LCC_h'])} USD/h y emite "
        f"{n(c['GWP_h'])} kg CO₂-eq/h. El CO₂ biogénico es {n(c['CO2_bio_kg_h'])} kg/h (no contabilizado en el GWP)."]))
    sec.append(("3.5 Incertidumbre (Monte Carlo)", [
        f"Con {R['mc']['n']} simulaciones, el LCC del compromiso tiene media {n(mc['LCC']['mean'])} USD/{fu} "
        f"(DE {n(mc['LCC']['sd'])}; intervalo de incertidumbre del 95 %: {n(mc['LCC']['p2_5'])} a {n(mc['LCC']['p97_5'])}) y el {o2} "
        f"media {n(mc[o2]['mean'])} {ob['unit']}/{fu} (DE {n(mc[o2]['sd'])}; intervalo de incertidumbre del 95 %: {n(mc[o2]['p2_5'])} a "
        f"{n(mc[o2]['p97_5'])}); ver Table 4." + (
            f" {n(100 * R['mc']['infeasible_frac'], 3)} % de las simulaciones incumple alguna restricción física."
            if R["mc"]["infeasible_frac"] > 0 else "")]))
    sens = R["sens"]
    top = []
    for out in ("LCC", o2):
        s = sens[out]
        order = s.abs().sort_values(ascending=False).index[:3]
        top.append(f"para {'LCC' if out == 'LCC' else o2}: " + ", ".join(
            f"{catalog.PARAMS[k]['label'] if k in catalog.PARAMS else k} (ρ = {n(s[k], 3)})" for k in order))
    sec.append(("3.6 Sensibilidad global (Spearman)", [
        "Los tres parámetros con mayor |ρ| de Spearman son, " + "; ".join(top) + " (Figure 3)."]))
    val = R.get("validation")
    if val:
        sec.append((f"3.7 Validación frente a {val['short']}", _validation_text(R, val)))
    return sec


def _validation_text(R, val):
    """Párrafos de la sección 3.7 (validación frente al estudio publicado del caso)."""
    case = _case(R)
    rows = val["rows"]
    tol = f"{val['tolerance']:g}"
    ver = ("Las cifras publicadas se contrastaron con el PDF del artículo." if val["verified"]
           else "Las cifras publicadas NO se han contrastado aún con el PDF del artículo (verified = false).")
    par = [f"Se comparan {len(rows)} resultados de CIRCULA con los publicados por {val['short']} (Table 5), con la base "
           f"indicada en cada métrica (por hora de operación, intensiva o por kg de residuo) y con los parámetros del "
           f"caso cargados en la configuración. {ver}"]
    if val["modified"]:
        par.append(val["message"] + " Las razones CIRCULA/publicado de la Table 5 se informan como referencia y no "
                   "llevan veredicto.")
    else:
        par.append(f"El criterio es que la razón CIRCULA/publicado esté entre 1/{tol} y {tol} (métricas de magnitud) y, en "
                   f"las métricas de jerarquía, que se cumpla el umbral de participación o el orden de etapas. {val['message']}")
        det = [r for r in rows if r.get("detail")]
        if det:
            par.append("Detalle de las métricas de jerarquía: " + "; ".join(
                f"{r['label']}: {r['detail']} ({'cumple' if r['within'] else 'NO cumple'})" for r in det) + ".")
    out = [r for r in rows if r["within"] is False and r["ratio"] is not None]
    if out and not val["modified"]:
        par.append("Fuera del factor: " + "; ".join(
            f"{r['label']} (CIRCULA {n(r['circula'])} frente a {n(r['published'])} {r['unit']}, razón "
            f"{n(r['ratio'], 3)})" for r in out) + ".")
    inn = [r for r in rows if r["within"] is True and r["ratio"] is not None]
    if inn:
        par.append("Dentro del factor: " + "; ".join(
            f"{r['label']} (razón {n(r['ratio'], 3)})" for r in inn) + ".")
    nl = [r for r in rows if not r["like_for_like"] or r["within"] is False]
    if nl:
        par.append("Comparabilidad de las métricas señaladas: " + " ".join(
            f"{r['label']}: {r['equivalence']}" for r in nl))
    par.append("Diferencias de alcance entre el estudio publicado y CIRCULA: " + " ".join(
        f"({i}) {t}" for i, t in enumerate(case["scope_notes"], 1)))
    par.append("Coincidir en una métrica no implica coincidir en sus contribuyentes: la comparación valida el orden "
               "de magnitud y la coherencia de los supuestos cargados, no los coeficientes internos de CIRCULA, que "
               "no se ajustan al artículo del caso. La única calibración es la de d₁ (y la especiación del efluente) con "
               "Urbanowska et al. (2020) y Mendecka et al. (2020), descrita en docs/ENTRENAMIENTO.md: las métricas de "
               "densificación y de DQO del caso urbanowska2020 no son por tanto una validación independiente "
               "(la validación cruzada está en docs/VALIDACION.md).")
    return par


def _guide(R):
    """Esquemas guiados (Introducción CARS, Discusión, Conclusiones) con los valores clave de la corrida."""
    c, mc = R["comp"]["out"], R["mc"]["stats"]
    fu, o2, ob = _fu(R), R["obj2"], _obj2(R)
    s_gwp, p_gwp = _dominant(R, "GWP")
    sens = R["sens"]
    t1 = sens["LCC"].abs().sort_values(ascending=False).index[0]
    t2 = sens[o2].abs().sort_values(ascending=False).index[0]
    lab = lambda k: catalog.PARAMS[k]["label"] if k in catalog.PARAMS else k  # noqa: E731
    intro = [
        ("Movimiento 1. Establecer el territorio", [
            "Indicaciones: (a) importancia de la valorización de residuos agropecuarios en el contexto local; "
            "(b) HTC y gasificación como vías de conversión; (c) uso de ACV (ISO 14040/14044) y LCCA para "
            "evaluarlas. Cite fuentes primarias y datos del contexto local."]),
        ("Movimiento 2. Establecer el nicho", [
            "Indicaciones: señale el vacío. Por ejemplo, el estudio de referencia (Leiva-González et al., 2025) usa un "
            "modelo lineal cuyas ecuaciones de balance no se publican (provienen de Aspen HYSYS), sin CAPEX y sin análisis de incertidumbre. Formule el vacío con "
            "evidencia propia de su revisión de la literatura."]),
        ("Movimiento 3. Ocupar el nicho", [
            "Indicaciones: declare el objetivo del estudio, el residuo y el contexto, y anuncie la estructura del "
            "artículo. Describa en una frase el aporte (modelo no lineal abierto, optimización multiobjetivo, "
            "incertidumbre y paquete reproducible). No incluya resultados."])]
    disc = [
        ("4.1 Interpretación de los resultados principales", [
            f"Valores clave: compromiso con LCC = {n(c['LCC'])} USD/{fu} (intervalo de incertidumbre del 95 %: {n(mc['LCC']['p2_5'])} a "
            f"{n(mc['LCC']['p97_5'])}) y {o2} = {n(c[o2])} {ob['unit']}/{fu} (intervalo de incertidumbre del 95 %: {n(mc[o2]['p2_5'])} a "
            f"{n(mc[o2]['p97_5'])}); etapa dominante del GWP: {catalog.STAGE_LABELS_ES[s_gwp].lower()} "
            f"({n(p_gwp, 3)} %). Indicaciones: explique por qué esa etapa domina y qué decisiones de diseño lo "
            f"cambiarían."]),
        ("4.2 Compromiso entre costo y ambiente", [
            f"Valores clave: el frente tiene {len(R['front']['F'])} soluciones; el LCC mínimo es "
            f"{n(R['front']['F'][:, 0].min())} USD/{fu} y el {o2} mínimo {n(R['front']['F'][:, 1].min())} "
            f"{ob['unit']}/{fu}. Indicaciones: discuta qué variables del proceso gobiernan el compromiso y el "
            f"costo marginal de reducir el {o2}."]),
        ("4.3 Sensibilidad e incertidumbre", [
            f"Valores clave: parámetro más influyente en el LCC: {lab(t1)} (ρ = {n(sens.loc[t1, 'LCC'], 3)}); en el "
            f"{o2}: {lab(t2)} (ρ = {n(sens.loc[t2, o2], 3)}). Indicaciones: relacione estos parámetros con la "
            f"calidad de sus fuentes (véase la marca de verificación en la Table 2) y priorice qué datos medir."]),
        ("4.4 Comparación con la literatura y limitaciones", [
            "Indicaciones: compare con Leiva-González et al. (2025) y con otros estudios de HTC y gasificación; "
            "declare las limitaciones del modelo (coeficientes de rendimiento sin calibrar con datos propios, "
            "especiación supuesta de los orgánicos residuales, costos de referencia indicativos, un solo módulo de conversión)."])]
    concl = [
        ("5. Conclusiones", [
            f"Indicaciones: (1) responda al objetivo con la cifra principal: compromiso con LCC = {n(c['LCC'])} "
            f"USD/{fu} y {o2} = {n(c[o2])} {ob['unit']}/{fu}; (2) señale el punto crítico ambiental "
            f"({catalog.STAGE_LABELS_ES[s_gwp].lower()}) y el parámetro más influyente ({lab(t1)}); (3) indique la "
            f"implicación práctica para el contexto local; (4) proponga el trabajo futuro (calibración con datos "
            f"experimentales, USEtox, otros residuos). Sin citas ni resultados nuevos."])]
    return intro, disc, concl


def _abstract(R):
    c, mc = R["comp"]["out"], R["mc"]["stats"]
    fu, o2, ob = _fu(R), R["obj2"], _obj2(R)
    return (f"[espacio para 2 oraciones de contexto local] Se evaluó la valorización de «{R['feedstock']['name']}» "
            f"mediante carbonización hidrotermal acoplada a gasificación, con ACV (TRACI 2.1), costos del ciclo de "
            f"vida y optimización multiobjetivo NSGA-II (semilla {R['cfg']['optimization']['seed']}). El frente de "
            f"Pareto reúne {len(R['front']['F'])} soluciones y la solución de compromiso (TOPSIS) tiene un LCC de "
            f"{n(c['LCC'])} USD/{fu} (intervalo de incertidumbre del 95 %: {n(mc['LCC']['p2_5'])} a {n(mc['LCC']['p97_5'])}) y un {o2} de "
            f"{n(c[o2])} {ob['unit']}/{fu} (intervalo de incertidumbre del 95 %: {n(mc[o2]['p2_5'])} a {n(mc[o2]['p97_5'])}). La sensibilidad "
            f"de Spearman identifica los parámetros dominantes. [completar con la implicación práctica]")


def narrative_text(R):
    """Texto plano de Métodos y Resultados para el resumen JSON (la interfaz lo muestra en bloques)."""
    def flat(sec):
        return "\n\n".join(f"{h}\n{' '.join(ps)}" for h, ps in sec)
    return {"methods": flat(_methods(R)), "results": flat(_results(R))}


# ---------------------------------------------------------------------------------------------------------
# Construcción del .docx
# ---------------------------------------------------------------------------------------------------------
def _set_cell_borders(cell, **kw):
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    tcPr = cell._tc.get_or_add_tcPr()
    b = tcPr.find(qn("w:tcBorders"))
    if b is None:
        b = OxmlElement("w:tcBorders")
        tcPr.append(b)
    for edge, val in kw.items():
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), val)
        el.set(qn("w:sz"), "8")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "000000")
        b.append(el)


def _table_borders(table):
    """Borde horizontal superior e inferior de la tabla; sin bordes verticales ni interiores."""
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    tblPr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        on = edge in ("top", "bottom")
        el.set(qn("w:val"), "single" if on else "nil")
        if on:
            el.set(qn("w:sz"), "8")
            el.set(qn("w:space"), "0")
            el.set(qn("w:color"), "000000")
        borders.append(el)
    tblPr.append(borders)


def _runs(par, text, size=None, bold=False, italic=False):
    """Escribe texto con *cursiva* estilo markdown en un párrafo."""
    parts = text.split("*")
    for i, part in enumerate(parts):
        if not part:
            continue
        r = par.add_run(part)
        r.italic = italic or (i % 2 == 1)
        r.bold = bold
        if size:
            r.font.size = size


def _add_table(doc, title, columns, rows, widths_cm=None, font_pt=8):
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt

    cap = doc.add_paragraph()
    head, _, rest = title.partition(". ")
    r = cap.add_run(head + ". ")
    r.bold = True
    r2 = cap.add_run(rest)
    r2.italic = True
    cap.paragraph_format.keep_with_next = True
    t = doc.add_table(rows=1, cols=len(columns))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    _table_borders(t)
    for j, col in enumerate(columns):
        c = t.rows[0].cells[j]
        c.text = ""
        run = c.paragraphs[0].add_run(str(col))
        run.bold = True
        run.font.size = Pt(font_pt)
        _set_cell_borders(c, bottom="single")
    trPr = t.rows[0]._tr.get_or_add_trPr()
    th = OxmlElement("w:tblHeader")
    th.set(qn("w:val"), "true")
    trPr.append(th)
    for row in rows:
        cells = t.add_row().cells
        for j, v in enumerate(row):
            cells[j].text = ""
            run = cells[j].paragraphs[0].add_run(str(v))
            run.font.size = Pt(font_pt)
    if widths_cm:
        for row in t.rows:
            for j, w in enumerate(widths_cm):
                row.cells[j].width = Cm(w)
    for row in t.rows:
        for c in row.cells:
            for par in c.paragraphs:
                par.paragraph_format.space_after = Pt(1)
                par.paragraph_format.space_before = Pt(1)
    doc.add_paragraph()
    return t


def build_docx(R):
    """Devuelve los bytes del borrador .docx."""
    from docx import Document
    from docx.enum.text import WD_COLOR_INDEX
    from docx.shared import Cm, Pt

    cfg, meta = R["cfg"], R["cfg"]["meta"]
    tables = R.get("tables") or make_tables(R)
    doc = Document()
    sec0 = doc.sections[0]
    sec0.page_width, sec0.page_height = Cm(21.0), Cm(29.7)
    sec0.left_margin = sec0.right_margin = Cm(2.5)
    st = doc.styles["Normal"]
    st.font.name = "Times New Roman"
    st.font.size = Pt(11)
    st.paragraph_format.space_after = Pt(6)
    st.paragraph_format.line_spacing = 1.15
    for h in ("Heading 1", "Heading 2", "Heading 3"):
        doc.styles[h].font.name = "Times New Roman"

    def para(text, italic=False, bold=False, highlight=False, size=None):
        p = doc.add_paragraph()
        if highlight:
            r = p.add_run(text)
            r.font.highlight_color = WD_COLOR_INDEX.YELLOW
            r.italic, r.bold = italic, bold
        else:
            _runs(p, text, size=size, bold=bold, italic=italic)
        return p

    note = doc.add_paragraph()
    nr = note.add_run(f"BORRADOR GENERADO AUTOMÁTICAMENTE por CIRCULA v{R['version']}. Revise, complete los "
                      f"campos entre corchetes y verifique todas las fuentes antes de enviar.")
    nr.bold = True
    nr.font.size = Pt(9)
    doc.add_heading(meta.get("title") or "[Título del manuscrito]", level=0)
    para(meta.get("authors") or "[Autores]")
    para(meta.get("affiliation") or "[Afiliación]", italic=True)
    if meta.get("location"):
        para(f"Contexto local: {meta['location']}")

    # Avisos de trazabilidad
    if R["warnings"]:
        doc.add_heading("Avisos de la corrida", level=2)
        for w in R["warnings"]:
            para("• " + w, size=Pt(9))

    # Resumen
    doc.add_heading("Resumen", level=1)
    abs_text = _abstract(R)
    pre, _, post = abs_text.partition("]")
    p = doc.add_paragraph()
    r = p.add_run(pre + "]")
    r.font.highlight_color = WD_COLOR_INDEX.YELLOW
    p.add_run(post)
    para("Palabras clave: [completar: 4-6 términos]", italic=True)

    intro, disc, concl = _guide(R)
    doc.add_heading("1. Introducción", level=1)
    para("Esquema CARS guiado (Swales): redacte cada movimiento; este borrador no incluye contenido.", italic=True)
    for h, ps in intro:
        doc.add_heading(h, level=2)
        for t in ps:
            para("[" + t + "]", highlight=False, italic=True)

    doc.add_heading("2. Materiales y Métodos", level=1)
    methods = _methods(R)
    for i, (h, ps) in enumerate(methods):
        doc.add_heading(h, level=2)
        for t in ps:
            para(t)
        if h.startswith("2.2"):
            _add_table(doc, tables["table1_feedstock_process"]["title"], tables["table1_feedstock_process"]["columns"],
                       tables["table1_feedstock_process"]["rows"], widths_cm=[4.6, 3.0, 1.8, 6.6], font_pt=8)
        if h.startswith("2.8"):
            _add_table(doc, tables["table2_inventory_cost"]["title"], tables["table2_inventory_cost"]["columns"],
                       tables["table2_inventory_cost"]["rows"], widths_cm=[4.0, 2.6, 1.9, 6.0, 1.5], font_pt=7)

    doc.add_heading("3. Resultados", level=1)
    pngs = plotting.render_all(R["plot"], dpi=int(meta.get("dpi", 300) or 300), fmt="png")
    figcap = {
        plotting.FIGURE_NAMES["fig1"]: ("Figure 1. ", f"Pareto front of life-cycle cost versus {R['obj2']} per "
                                                      f"{_fu(R)} with the TOPSIS compromise and its Monte Carlo 95% "
                                                      "uncertainty intervals (2.5th–97.5th percentiles).", 8.5),
        plotting.FIGURE_NAMES["fig2"]: ("Figure 2. ", "Stage contributions (hotspots) to the seven TRACI 2.1 impact "
                                                      "categories at the TOPSIS compromise, normalized to 100%.", 16.0),
        plotting.FIGURE_NAMES["fig3"]: ("Figure 3. ", f"Spearman rank correlation (ρ) of the ten most influential "
                                                      f"parameters for LCC and {R['obj2']} at the compromise.", 16.0),
    }

    def add_fig(key):
        name = plotting.FIGURE_NAMES[key]
        head, cap, w = figcap[name]
        doc.add_picture(io.BytesIO(pngs[name]), width=Cm(w))
        doc.paragraphs[-1].alignment = 1
        pc = doc.add_paragraph()
        r1 = pc.add_run(head)
        r1.bold = True
        r2 = pc.add_run(cap)
        r2.italic = True

    for h, ps in _results(R):
        doc.add_heading(h, level=2)
        for t in ps:
            para(t)
        if h.startswith("3.2"):
            add_fig("fig2")
        if h.startswith("3.3"):
            add_fig("fig1")
            _add_table(doc, tables["table3_pareto"]["title"], tables["table3_pareto"]["columns"],
                       tables["table3_pareto"]["rows"], widths_cm=[2.4, 0.9, 0.9, 1.2, 0.8, 0.8, 0.8, 1.7, 1.9, 1.0, 0.9],
                       font_pt=7.5)
        if h.startswith("3.5"):
            _add_table(doc, tables["table4_montecarlo"]["title"], tables["table4_montecarlo"]["columns"],
                       tables["table4_montecarlo"]["rows"], widths_cm=[4.2, 2.6, 1.7, 1.5, 1.4, 2.0, 2.0],
                       font_pt=8)
        if h.startswith("3.6"):
            add_fig("fig3")
        if h.startswith("3.7") and "table5_validation" in tables:
            _add_table(doc, tables["table5_validation"]["title"], tables["table5_validation"]["columns"],
                       tables["table5_validation"]["rows"], widths_cm=[3.6, 1.5, 1.5, 1.6, 1.6, 2.2, 1.2, 1.3, 1.4],
                       font_pt=7.5)

    doc.add_heading("4. Discusión", level=1)
    para("Esquema guiado: complete cada apartado con su argumentación.", italic=True)
    for h, ps in disc:
        doc.add_heading(h, level=2)
        for t in ps:
            para("[" + t + "]", italic=True)
    doc.add_heading("5. Conclusiones", level=1)
    for _, ps in concl:
        for t in ps:
            para("[" + t + "]", italic=True)

    doc.add_heading("Declaración de uso de herramientas automatizadas", level=1)
    para(f"[Declaración de uso de herramientas automatizadas: las tablas, las figuras y los apartados de Materiales "
         f"y Métodos y de Resultados de este borrador se generaron automáticamente con CIRCULA v{R['version']} "
         f"(https://github.com/CarlosSalasMacias/CIRCULA) a partir de la configuración y la semilla "
         f"({cfg['optimization']['seed']}) incluidas en el paquete de reproducibilidad. Completar: quién revisó el "
         f"contenido, qué fuentes de datos se verificaron y qué política de la revista aplica.]")

    doc.add_heading("Referencias", level=1)
    refs = list(REFERENCES)
    case = _case(R)
    if case and case["doi"].lower() not in " ".join(refs).lower():
        refs = sorted(refs + [case["citation"]], key=lambda t: t.lower())
    refs.append(f"Fuente de las propiedades del residuo ({R['feedstock']['name']}): {R['feedstock']['source']}")
    for ref in refs:
        pr = doc.add_paragraph()
        _runs(pr, ref)
        pr.paragraph_format.left_indent = Cm(1.0)
        pr.paragraph_format.first_line_indent = Cm(-1.0)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()

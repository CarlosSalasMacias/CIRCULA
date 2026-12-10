"""Factores de segundo plano por unidad calculados con USLCI y TRACI 2.1 (docs/entrenamiento/28_camion_uslci.md).

Descarga un proceso de la U.S. Life Cycle Inventory Database (USLCI; NREL, Federal LCA Commons, repositorio
National_Renewable_Energy_Laboratory/USLCI_Database_Public) y toda su cadena de proveedores por defecto, resuelve el
sistema (s = A^-1 f) y caracteriza las emisiones con la hoja oficial de TRACI 2.1 de la EPA. Hace lo que haría
openLCA con «defaultProvider», sin ecoinvent:

    pip install numpy openpyxl
    python docs/entrenamiento/uslci_traci.py 8d1daa68-bede-347a-86a4-aeca5383906c
    python docs/entrenamiento/uslci_traci.py 5bcf8b86-866d-45b6-8e00-e1ea39c03c53 --sin "Transport;"

Con ``--repo <grupo/repositorio>`` se usa otro repositorio del Federal LCA Commons (por ejemplo,
``Federal_LCA_Commons/commons_merged`` para la electricidad por tecnología del U.S. Electricity Baseline).
Con ``--directo <prefijo>`` se informa aparte lo que emiten los procesos cuyo nombre empieza por ese prefijo (por
ejemplo, ``"Electricity - "`` separa las chimeneas de las centrales de la cadena de suministro).
Con ``--sin <texto>`` se quitan del proceso objetivo las entradas cuyo flujo contiene ese texto (por ejemplo, el
transporte al relleno, que CIRCULA ya cuenta aparte).

Reglas del cálculo
------------------
* Cantidades en la unidad de referencia de cada flujo (grupo de unidades y factores de propiedad del flujo).
* Procesos con varios productos: factores de asignación del propio proceso para su método por defecto
  (físico, económico o causal). Los coproductos no se enlazan.
* Entradas sin proveedor por defecto: se cortan (se informa cuántas).
* Caracterización por número CAS y compartimento (aire, agua, suelo) con TRACI 2.1 (hoja «Substances»):
  GWP (AR4), AP, EP, ODP, PM, smog y ecotoxicidad USEtox (emisión al aire continental, al agua dulce o al suelo
  agrícola). Se excluyen el CO2 biogénico y el CO2 tomado del aire. El PM2.5 (sin CAS) se cuenta con CF = 1.
  Los NOx (sin CAS en USLCI) usan la fila «NITROGEN OXIDES» (10102-44-0 como NO2).
* Licencia de USLCI: uso, copia, modificación y distribución libres con el aviso de NREL y crédito a
  DOE/NREL/Alliance; CIRCULA publica solo los factores agregados.
"""
import json
import os
import re
import sys
import time
import urllib.request

import numpy as np

REPO = "National_Renewable_Energy_Laboratory/USLCI_Database_Public"
BASE = "https://www.lcacommons.gov/lca-collaboration/ws/public/browse/{}/"
TRACI_URL = "https://www.epa.gov/sites/default/files/2015-12/traci_2_1_2014_dec_10_0.xlsx"
CACHE = os.environ.get("USLCI_CACHE", os.path.join(os.path.expanduser("~"), ".cache", "circula_uslci"))
CATS = ["GWP", "AP", "EP", "ODP", "PM", "SMOG", "ECOTOX"]


def _get(kind, ref):
    fn = os.path.join(CACHE, REPO.replace("/", "__"), kind, ref + ".json")
    os.makedirs(os.path.dirname(fn), exist_ok=True)
    if not os.path.exists(fn):
        for k in range(4):
            try:
                data = urllib.request.urlopen(BASE.format(REPO) + kind + "/" + ref, timeout=60).read()
                json.loads(data)
                open(fn, "wb").write(data)
                break
            except Exception as e:      # noqa: BLE001 (reintentos de red)
                err = e
                time.sleep(2 * (k + 1))
        else:
            raise err
    return json.load(open(fn, encoding="utf-8"))


def download(target):
    procs, todo = {}, [target]
    while todo:
        pid = todo.pop()
        if pid in procs:
            continue
        procs[pid] = _get("PROCESS", pid)
        todo += [e["defaultProvider"]["@id"] for e in procs[pid]["exchanges"]
                 if e.get("isInput") and e.get("defaultProvider") and e["defaultProvider"]["@id"] not in procs]
    flows = {e["flow"]["@id"] for p in procs.values() for e in p["exchanges"]}
    flows = {f: _get("FLOW", f) for f in sorted(flows)}
    props = {fp["flowProperty"]["@id"] for f in flows.values() for fp in f.get("flowProperties", [])}
    groups = {_get("FLOW_PROPERTY", p)["unitGroup"]["@id"] for p in props}
    units = {u["@id"]: u["conversionFactor"] for g in groups for u in _get("UNIT_GROUP", g)["units"]}
    return procs, flows, units


def _alloc(d):
    ref = next(e for e in d["exchanges"] if e.get("isQuantitativeReference"))
    outs = [e for e in d["exchanges"] if not e.get("isInput") and e["flow"]["flowType"] == "PRODUCT_FLOW"]
    if len(outs) < 2:
        return lambda e: 1.0
    m, af, pid = d.get("defaultAllocationMethod"), d.get("allocationFactors", []), ref["flow"]["@id"]
    if m == "CAUSAL_ALLOCATION":
        tab = {a["exchange"]["internalId"]: a["value"] for a in af
               if a.get("allocationType") == m and a["product"]["@id"] == pid and a.get("exchange")}
        return lambda e: tab.get(e["internalId"], 1.0)
    val = next(a["value"] for a in af if a.get("allocationType") == m and a["product"]["@id"] == pid
               and not a.get("exchange"))
    return lambda e: val


def inventory(target, procs, flows, units, drop=(), part=None):
    """Emisiones del sistema por flujo elemental. Con ``part`` (prefijo de nombre), devuelve además las emisiones de
    los procesos cuyo nombre empieza por ese prefijo (sin el proceso objetivo)."""
    def to_ref(e):
        fl = flows[e["flow"]["@id"]]
        cf = next(x["conversionFactor"] for x in fl["flowProperties"]
                  if x["flowProperty"]["@id"] == e["flowProperty"]["@id"])
        return e["amount"] * units[e["unit"]["@id"]] / cf
    ids = sorted(procs)
    ix = {p: i for i, p in enumerate(ids)}
    A = np.zeros((len(ids), len(ids)))
    B, cut = [], 0
    for j, p in enumerate(ids):
        fac = _alloc(procs[p])
        for e in procs[p]["exchanges"]:
            fl = flows[e["flow"]["@id"]]
            isref = e.get("isQuantitativeReference")
            if p == target and e.get("isInput") and any(t in fl["name"] for t in drop):
                continue                                   # entrada excluida a propósito (--sin)
            if not e.get("isInput") and fl["flowType"] == "PRODUCT_FLOW" and not isref:
                continue                                   # coproducto (asignado)
            v = to_ref(e) * (-1.0 if e.get("isInput") else 1.0) * (1.0 if isref else fac(e))
            if e.get("isAvoidedProduct"):
                v = -abs(v)
            if isref:
                A[j, j] += v
            elif fl["flowType"] == "ELEMENTARY_FLOW":
                B.append((e["flow"]["@id"], j, v))
            elif e.get("defaultProvider") and e["defaultProvider"]["@id"] in ix:
                A[ix[e["defaultProvider"]["@id"]], j] += v
            else:
                cut += 1
    f = np.zeros(len(ids))
    f[ix[target]] = A[ix[target], ix[target]]
    s = np.linalg.solve(A, f)
    g, gp = {}, {}
    for fid, j, v in B:
        g[fid] = g.get(fid, 0.0) + v * s[j]
        if part and ids[j] != target and procs[ids[j]]["name"].startswith(part):
            gp[fid] = gp.get(fid, 0.0) + v * s[j]
    return (g, cut, gp) if part else (g, cut)


def traci21():
    import openpyxl
    fn = os.path.join(CACHE, "traci_2_1.xlsx")
    if not os.path.exists(fn):
        open(fn, "wb").write(urllib.request.urlopen(TRACI_URL, timeout=120).read())
    rows = list(openpyxl.load_workbook(fn, read_only=True)["Substances"].iter_rows(values_only=True))
    col = {h: i for i, h in enumerate(rows[0])}
    tab = {}
    for r in rows[1:]:
        if str(r[0]).strip().isdigit():
            tab.setdefault(int(r[0]), r)
    c = lambda h: col[h]  # noqa: E731
    air = {"GWP": c("Global Warming Air (kg CO2 eq / kg substance)"),
           "AP": c("Acidification Air (kg SO2 eq / kg substance)"),
           "PM": c("HH Particulate Air (PM2.5 eq / kg substance)"),
           "EP": c("Eutrophication Air (kg N eq / kg substance)"),
           "ODP": c("Ozone Depletion Air (kg CFC-11 eq / kg substance)"),
           "SMOG": c("Smog Air (kg O3 eq / kg substance)"),
           "ECOTOX": c("Ecotox. CF [CTUeco/kg], Em.airC, freshwater")}
    water = {"EP": c("Eutrophication Water (kg N eq / kg substance)"),
             "ECOTOX": c("Ecotox. CF [CTUeco/kg], Em.fr.waterC, freshwater")}
    soil = {"ECOTOX": c("Ecotox. CF [CTUeco/kg], Em.agr.soilC, freshwater")}
    return tab, {"air": air, "water": water, "soil": soil}


def characterize(g, flows):
    tab, comps = traci21()
    res = {k: 0.0 for k in CATS}

    def num(x):
        try:
            return float(x)
        except (TypeError, ValueError):
            return 0.0
    for fid, amt in g.items():
        fl = flows[fid]
        cat, name = fl.get("category", ""), fl["name"]
        refprop = next(x for x in fl["flowProperties"] if x.get("isRefFlowProperty"))["flowProperty"]["name"]
        if "/emission/" not in cat or refprop != "Mass":
            continue
        comp = "air" if "/air" in cat else "water" if "/water" in cat else "soil" if ("/ground" in cat or "/soil" in cat) else None
        if name.startswith("Particulate matter, ≤ 2.5"):
            res["PM"] += amt if comp == "air" else 0.0
            continue
        if "biogenic" in name.lower() or "in air" in name.lower():
            continue
        cas = re.sub(r"\D", "", fl.get("cas") or "")
        cas = 10102440 if name == "Nitrogen oxides" else (int(cas) if cas else None)
        if cas not in tab or comp not in comps:
            continue
        for k, ci in comps[comp].items():
            res[k] += amt * num(tab[cas][ci])
    return res


if __name__ == "__main__":
    target = sys.argv[1]
    if "--repo" in sys.argv:
        REPO = sys.argv[sys.argv.index("--repo") + 1]
    drop = [sys.argv[i + 1] for i, a in enumerate(sys.argv) if a == "--sin"]
    part = sys.argv[sys.argv.index("--directo") + 1] if "--directo" in sys.argv else None
    procs, flows, units = download(target)
    if part:
        g, cut, gp = inventory(target, procs, flows, units, drop, part)
    else:
        g, cut = inventory(target, procs, flows, units, drop)
    res = characterize(g, flows)
    ref = next(e for e in procs[target]["exchanges"] if e.get("isQuantitativeReference"))
    print(procs[target]["name"], procs[target].get("version"), procs[target].get("lastChange"))
    print(f"por 1 {ref['unit']['name']} de «{ref['flow']['name']}»; entradas excluidas: {drop or 'ninguna'}")
    print(f"procesos: {len(procs)}; entradas cortadas (sin proveedor): {cut}")
    for k in CATS:
        print(f"{k:7s} {res[k]:.4g}")
    if part:
        rp = characterize(gp, flows)
        print(f"solo procesos «{part}…» (emisiones directas de las centrales):")
        for k in CATS:
            print(f"{k:7s} {rp[k]:.4g}")

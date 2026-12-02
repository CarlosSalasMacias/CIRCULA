"""Contraste del submodelo HTC de CIRCULA con dos regresiones de literatura (sin ajustar nada).

Uso (desde la raíz del repositorio):  python docs/entrenamiento/contraste_regresiones_htc.py

- Vallejo et al. (2020), J. Energy Inst. 93:1755-1762, Tabla 4 (MLR sin índice de reactividad; 220 corridas):
    MY  [% b.s.] =  133.71 − 0.31857·HHV0 − 9.2390·logR0 − 18.796·IP                (R²v = 0.77; RMSE 5.93 %)
    HHV [MJ/kg]  = −10.534 + 1.0836·HHV0 + 2.1694·H/C + 2.1545·logR0 − 1.0407·IP   (R²v = 0.89; RMSE 1.91 MJ/kg)
  IP = (O + N + S)/C (fracciones másicas, b.s.); H/C molar; logR0 = log10(t[min]·exp((T − 100)/14.75)), la misma
  severidad que usa CIRCULA.
- Li et al. (2015), Bioresour. Technol. 187:263-274, Tabla 2 (MLR del rendimiento de sólidos; 263 puntos; R² aj. 0.63).
  Depende de variables del reactor que CIRCULA no tiene (HT, HR, VR): se evalúan en los PROMEDIOS de su base de datos
  (Tabla 1: HR 28 °C/min, HT 81 min, VR 0.40, sólidos 18 %), así que solo sirve como orden de magnitud. Su ecuación de
  energía no se usa: con los coeficientes impresos (25.25·HR) da cientos de kJ/g en los promedios de su propia tabla.

Se informa el rendimiento seco (Y_db) y el HHV del hidrochar (b.s.) de CIRCULA en las esquinas del dominio
(180-250 °C, 30-60 min) con Rw = 7, sin recirculación.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import numpy as np  # noqa: E402

from circula import catalog, model, pipeline  # noqa: E402

FEEDS = ["banana_rachis", "cocoa_pod_husk", "coffee_husk", "rice_husk", "cattle_manure", "poultry_manure",
         "wheat_straw", "sugarcane_bagasse"]
COND = [(180, 30), (180, 60), (215, 45), (250, 30), (250, 60)]


def vallejo(f, T, t):
    logR0 = np.log10(t * np.exp((T - 100.0) / 14.75))
    IP = (f["O"] + f["N"] + f["S"]) / f["C"]
    HC = (f["H"] / 1.008) / (f["C"] / 12.011)
    my = 133.71 - 0.31857 * f["HHV0"] - 9.2390 * logR0 - 18.796 * IP
    hhv = -10.534 + 1.0836 * f["HHV0"] + 2.1694 * HC + 2.1545 * logR0 - 1.0407 * IP
    return my, hhv, logR0, IP, HC


def li(f, T, t, HR=28.0, HT=81.0, VR=0.40, sol=18.0):
    return (-1.12 * f["ash"] - 1.22 * f["VM"] - 1.58 * f["FC"] + 1.63 * f["C"] - 4.89 * f["H"] - 0.73 * f["O"]
            + 0.43 * sol - 0.21 * T + 9.70 * HT / t + 1.36 * HR - 22.19 * VR + 212.76)


def main():
    rows = []
    print(f"{'residuo':18s} {'T':>4s} {'t':>3s} {'logR0':>5s} | {'Y_db CIR':>8s} {'MY Val':>6s} {'Y Li':>6s} | "
          f"{'HHV CIR':>7s} {'HHV Val':>7s}")
    for fid in FEEDS:
        cfg = pipeline.merge_config({"feedstock": {"id": fid}})
        p = model.build_params(cfg)
        ch = model.characterize(p)
        fs = catalog.FEEDSTOCKS[fid]["props"]
        f = dict(C=fs["C_pct"], H=fs["H_pct"], O=fs["O_pct"], N=fs["N_pct"], S=fs["S_pct"], ash=fs["ash_pct"],
                 VM=fs["VM_pct"], FC=fs["FC_pct"], HHV0=ch["HHV_db"])
        for T, t in COND:
            X = np.array([[T, t, 7.0, 0.0, 0.0, 0.8]])
            R = model.evaluate(X, p, with_lca_lcca=False)
            ydb, hc = 100 * float(R["Y_db"][0]), float(R["HHV_char_db_MJ_kg"][0])
            my, hv, lr, IP, HC = vallejo(f, T, t)
            yl = li(f, T, t)
            rows.append((fid, T, t, ydb, my, yl, hc, hv))
            print(f"{fid:18s} {T:4d} {t:3d} {lr:5.2f} | {ydb:8.1f} {my:6.1f} {yl:6.1f} | {hc:7.1f} {hv:7.1f}")
        print(f"{'':18s} HHV0 = {f['HHV0']:.2f} MJ/kg, IP = {IP:.2f}, H/C = {HC:.2f}")
    a = np.array([r[3:] for r in rows])
    d_my, d_li, d_h = a[:, 0] - a[:, 1], a[:, 0] - a[:, 2], a[:, 3] - a[:, 4]
    print(f"\nY_db CIRCULA − MY Vallejo: media {d_my.mean():+.1f}, |máx| {np.abs(d_my).max():.1f} puntos "
          f"(RMSE de validación de Vallejo: 5.93); dentro de ±2·RMSE: {np.mean(np.abs(d_my) <= 2 * 5.93):.0%}")
    print(f"Y_db CIRCULA − Y Li:       media {d_li.mean():+.1f}, |máx| {np.abs(d_li).max():.1f} puntos")
    print(f"HHV CIRCULA − HHV Vallejo: media {d_h.mean():+.2f}, |máx| {np.abs(d_h).max():.2f} MJ/kg "
          f"(RMSE 1.91); dentro de ±2·RMSE: {np.mean(np.abs(d_h) <= 2 * 1.91):.0%}")


if __name__ == "__main__":
    main()

"""Figuras 1-3 de CIRCULA (texto en inglés, viridis, 85 y 175 mm, sans 8 pt; PNG 300/600 dpi y SVG).

Figure 1: frente de Pareto (LCC vs objetivo 2) con el compromiso TOPSIS y las barras de intervalo de incertidumbre del 95 % de Monte Carlo.
Figure 2: contribución por etapa (hotspots) de las siete categorías TRACI 2.1, normalizada a 100 %.
Figure 3: tornado de Spearman (rho) de los 10 parámetros principales para f1 y f2.
"""
from __future__ import annotations

import io
import textwrap

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from . import catalog  # noqa: E402

MM = 1.0 / 25.4
W85, W175 = 85 * MM, 175 * MM
FIGURE_NAMES = {"fig1": "Figure_1_Pareto", "fig2": "Figure_2_Hotspots", "fig3": "Figure_3_Tornado"}

_RC = {
    "font.family": "sans-serif", "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica"], "font.size": 8,
    "axes.titlesize": 8, "axes.labelsize": 8, "xtick.labelsize": 7, "ytick.labelsize": 7,
    "legend.fontsize": 7, "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
    "axes.spines.top": False, "axes.spines.right": False, "svg.fonttype": "none", "figure.dpi": 100,
}
_FU_EN = {"1 t dry": "t dry feedstock", "1 t wet": "t wet feedstock", "1 h": "h"}
_VIR = plt.get_cmap("viridis")


def fu_label(fu):
    return _FU_EN.get(fu, fu)


def obj_label(key, fu):
    info = catalog.CATEGORY_INFO.get(key)
    if key == "LCC":
        return f"LCC (USD per {fu_label(fu)})"
    return f"{info['label_en']} ({info['unit']} per {fu_label(fu)})"


def _panel(ax, letter):
    ax.text(-0.02, 1.04, letter, transform=ax.transAxes, fontsize=9, fontweight="bold", va="bottom", ha="right")


def fig_pareto(F, idx, mc, obj2, fu):
    """F (m, 2) frente; idx: índice del compromiso; mc: {'LCC': {...}, obj2: {...}} con p2_5 y p97_5."""
    with plt.rc_context(_RC):
        fig, ax = plt.subplots(figsize=(W85, 75 * MM), constrained_layout=True)
        F = np.asarray(F, float)
        ax.plot(F[:, 0], F[:, 1], "-", color=_VIR(0.15), lw=0.8, zorder=1)
        ax.scatter(F[:, 0], F[:, 1], s=9, color=_VIR(0.15), zorder=2, label="Pareto front (NSGA-II)")
        x0, y0 = F[idx]
        cap_x = 0.015 * max(float(np.ptp(F[:, 0])), abs(x0) * 0.05, 1e-9)
        cap_y = 0.015 * max(float(np.ptp(F[:, 1])), abs(y0) * 0.05, 1e-9)
        lo, hi = mc["LCC"]["p2_5"], mc["LCC"]["p97_5"]
        ax.hlines(y0, lo, hi, color=_VIR(0.55), lw=1.2, zorder=3)
        ax.vlines([lo, hi], y0 - cap_y, y0 + cap_y, color=_VIR(0.55), lw=1.2, zorder=3)
        lo, hi = mc[obj2]["p2_5"], mc[obj2]["p97_5"]
        ax.vlines(x0, lo, hi, color=_VIR(0.55), lw=1.2, zorder=3)
        ax.hlines([lo, hi], x0 - cap_x, x0 + cap_x, color=_VIR(0.55), lw=1.2, zorder=3)
        ax.plot([], [], color=_VIR(0.55), lw=1.2, label="95% uncertainty interval (MC)")
        ax.scatter([x0], [y0], s=46, marker="*", color=_VIR(0.9), edgecolor="black", linewidth=0.5, zorder=4,
                   label="TOPSIS compromise")
        ax.set_xlabel(_short(obj_label("LCC", fu), 45))
        ax.set_ylabel(_short(obj_label(obj2, fu), 30))
        ax.grid(alpha=0.25, lw=0.4)
        ax.legend(frameon=False, loc="best")
    return fig


def fig_hotspots(stage_FU):
    """stage_FU: {cat: {stage: valor}}; barras apiladas normalizadas al 100 % de las cargas positivas."""
    with plt.rc_context(_RC):
        fig, ax = plt.subplots(figsize=(W175, 85 * MM), constrained_layout=True)
        cats = catalog.CATEGORIES
        stages = catalog.STAGES
        colors = [_VIR(v) for v in np.linspace(0.0, 0.95, len(stages))]
        tot = {c: sum(max(stage_FU[c][s], 0.0) for s in stages) for c in cats}
        ypos = np.arange(len(cats))[::-1]
        left_pos = np.zeros(len(cats))
        left_neg = np.zeros(len(cats))
        for s, col in zip(stages, colors):
            share = np.array([100.0 * stage_FU[c][s] / tot[c] if tot[c] > 0 else 0.0 for c in cats])
            pos = np.where(share > 0, share, 0.0)
            neg = np.where(share < 0, share, 0.0)
            ax.barh(ypos, pos, left=left_pos, color=col, edgecolor="white", linewidth=0.4,
                    label=catalog.STAGE_LABELS[s], height=0.7)
            if np.any(neg < 0):
                ax.barh(ypos, neg, left=left_neg, color=col, edgecolor="white", linewidth=0.4, height=0.7)
            left_pos += pos
            left_neg += neg
        ax.set_yticks(ypos)
        ax.set_yticklabels([f"{catalog.CATEGORY_INFO[c]['label_en']}" for c in cats])
        ax.set_xlabel("Contribution to impact category (% of total burden)")
        ax.set_xlim(min(left_neg.min(), 0) - 2, 102)
        ax.axvline(0, color="black", lw=0.5)
        ax.legend(frameon=False, ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.16), fontsize=7)
    return fig


def _short(label, width=34):
    return "\n".join(textwrap.wrap(label, width)) if len(label) > width else label


def fig_tornado(sens, outputs, fu, top=10):
    """sens: DataFrame (parámetros x salidas) con rho de Spearman; outputs: ['LCC', obj2]."""
    from . import catalog as cat

    with plt.rc_context(_RC):
        fig, axes = plt.subplots(1, 2, figsize=(W175, 90 * MM), constrained_layout=True)
        for ax, out, letter in zip(axes, outputs, "ab"):
            s = sens[out].copy()
            s = s.reindex(s.abs().sort_values(ascending=False).index).head(top)[::-1]
            labels = [_short(cat.PARAMS[k]["label_en"] if k in cat.PARAMS else k) for k in s.index]
            colors = [_VIR(0.85) if v >= 0 else _VIR(0.15) for v in s.values]
            ax.barh(np.arange(len(s)), s.values, color=colors, height=0.7)
            ax.set_yticks(np.arange(len(s)))
            ax.set_yticklabels(labels, fontsize=7)
            ax.axvline(0, color="black", lw=0.5)
            lim = max(0.1, float(np.abs(s.values).max()) * 1.15)
            ax.set_xlim(-lim, lim)
            # el objetivo va en el eje X (dentro del ancho del panel) y la letra como título
            ax.set_xlabel("Spearman ρ with\n" + _short(obj_label(out, fu), 30))
            ax.set_title(f"({letter})", fontsize=9, fontweight="bold", loc="left")
            ax.grid(axis="x", alpha=0.25, lw=0.4)
    return fig


def to_bytes(fig, fmt="png", dpi=300):
    buf = io.BytesIO()
    fig.savefig(buf, format=fmt, dpi=dpi, bbox_inches="tight" if fmt == "svg" else None)
    return buf.getvalue()


def render_all(data, dpi=300, fmt="png"):
    """data: dict con F, idx, mc, obj2, fu, stage_FU, sens. Devuelve {nombre: bytes}."""
    figs = {
        FIGURE_NAMES["fig1"]: fig_pareto(data["F"], data["idx"], data["mc"], data["obj2"], data["fu"]),
        FIGURE_NAMES["fig2"]: fig_hotspots(data["stage_FU"]),
        FIGURE_NAMES["fig3"]: fig_tornado(data["sens"], ["LCC", data["obj2"]], data["fu"]),
    }
    out = {}
    for name, fig in figs.items():
        out[name] = to_bytes(fig, fmt, dpi)
        plt.close(fig)
    return out

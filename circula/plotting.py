"""Figuras 1-5 de CIRCULA (texto en inglés, viridis, 85 y 175 mm, sans 8 pt; PNG 300/600 dpi y SVG).

Numeradas por orden de aparición en el informe:
Figure 1: contribución por etapa (hotspots) de las siete categorías TRACI 2.1, normalizada a 100 %.
Figure 2: frente de Pareto (LCC vs objetivo 2) con el compromiso TOPSIS y las barras de intervalo de incertidumbre del 95 % de Monte Carlo.
Figure 3: diagramas de Sankey de energía (a) y carbono (b) del compromiso, con el bucle de vapor recuperado.
Figure 4: Monte Carlo pareado (números aleatorios comunes): compromiso frente al diseño de referencia (centro de los rangos).
Figure 5: tornado de Spearman (rho) de los 10 parámetros principales para f1 y f2.
Figure 6: HTC + gasificación frente a gasificación directa según la humedad del residuo (si hay comparación de rutas).
"""
from __future__ import annotations

import io
import re
import textwrap

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from . import catalog  # noqa: E402

MM = 1.0 / 25.4
W85, W175 = 85 * MM, 175 * MM
FIGURE_NAMES = {"hotspots": "Figure_1_Hotspots", "pareto": "Figure_2_Pareto", "sankey": "Figure_3_Flows",
                "mc": "Figure_4_Uncertainty", "tornado": "Figure_5_Tornado",
                "routes": "Figure_6_Routes"}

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
        ax.plot([], [], color=_VIR(0.55), lw=1.2, label="95% parametric uncertainty interval (MC)")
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
            if not np.any(share != 0):      # etapa nula en todas las categorías: ni barra ni entrada en la leyenda
                continue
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
        n_leg = len(ax.get_legend_handles_labels()[1])
        ax.legend(frameon=False, ncol=4 if n_leg > 6 else 3, loc="upper center", bbox_to_anchor=(0.5, -0.16), fontsize=7)
    return fig


def _short(label, width=34):
    label = re.sub(r";[^()]*\)", ")", label)     # sin aclaraciones internas: «(y_inf; general, …)» → «(y_inf)»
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


# ---------------------------------------------------------------------------------------------------------
# Figure 3: diagramas de Sankey (motor propio, sin dependencias nuevas)
# ---------------------------------------------------------------------------------------------------------
_GRAY = "0.72"        # pérdidas y sumideros sin valor útil
_NODE_W = 3.0         # ancho de los nodos (mm; 1 unidad de datos = 1 mm porque el eje es equal y mide 175 mm)
_THR = 0.005          # flujos < 0.5 % de la entrada del panel no se dibujan (se agrupan en pérdidas)


def _f3(v):
    """3 cifras significativas sin notación científica."""
    v = float(v)
    if v == 0:
        return "0"
    if abs(v) >= 1000:
        return f"{v:,.0f}"
    s = f"{v:#.3g}".rstrip(".")       # conserva ceros finales: 2.00, no 2
    return s if "e" not in s else f"{v:.0f}"


def _pc(v, tot):
    p = 100.0 * v / tot if tot > 0 else 0.0
    return "<0.1" if 0 < p < 0.1 else (f"{p:.1f}" if p < 10 else f"{p:.0f}")


def _bez(x0, y0, x1, y1, n=48):
    """Cúbica con tangentes horizontales entre (x0, y0) y (x1, y1)."""
    t = np.linspace(0.0, 1.0, n)
    xm = 0.5 * (x0 + x1)
    x = (1 - t) ** 3 * x0 + 3 * (1 - t) ** 2 * t * xm + 3 * (1 - t) * t ** 2 * xm + t ** 3 * x1
    y = (1 - t) ** 3 * y0 + 3 * (1 - t) ** 2 * t * y0 + 3 * (1 - t) * t ** 2 * y1 + t ** 3 * y1
    return x, y


class _Sankey:
    """Motor Sankey mínimo. Coordenadas en mm, y hacia abajo. Los nodos se colocan a mano (x, y, alto); las bandas
    se apilan en cada borde ordenadas por la altura del otro extremo (sin cruces) y se dibujan como polígonos con
    bordes Bézier. Los bucles de retorno son bandas de ancho constante con esquinas de arcos concéntricos."""

    def __init__(self):
        self.nodes, self.links, self.texts = {}, [], []

    def node(self, nid, x, y, h, color, w=_NODE_W, edge=None):
        self.nodes[nid] = {"x": x, "y": y, "h": h, "w": w, "color": color, "edge": edge, "out": [], "in": []}

    def link(self, s, d, h, color, loop=None, alpha=0.55):
        L = {"s": s, "d": d, "h": h, "color": color, "loop": loop, "alpha": alpha}
        self.links.append(L)
        self.nodes[s]["out"].append(L)
        self.nodes[d]["in"].append(L)
        return L

    def text(self, x, y, s, ha="left", va="center", weight="normal", size=6.5, color="black"):
        self.texts.append((x, y, s, ha, va, weight, size, color))

    def top_extent(self):
        """Ordenada mínima (nodos y etiquetas, estimando 2.7 mm por línea de texto)."""
        ys = [nd["y"] for nd in self.nodes.values()]
        for x, y, s, ha, va, *_ in self.texts:
            n = s.count("\n") + 1
            ys.append(y - n * 2.7 if va == "bottom" else (y - n * 1.35 if va == "center" else y))
        return min(ys)

    def shift(self, dy):
        for nd in self.nodes.values():
            nd["y"] += dy
        self.texts = [(x, y + dy, *r) for x, y, *r in self.texts]
        for L in self.links:
            if L["loop"] is not None:
                L["loop"]["y_bot"] += dy

    def _slots(self):
        """Posición vertical (borde superior) de cada banda en sus dos nodos; los bucles van siempre abajo."""
        cy = lambda n: self.nodes[n]["y"] + self.nodes[n]["h"] / 2.0  # noqa: E731
        for nid, nd in self.nodes.items():
            for key, other in (("out", "d"), ("in", "s")):
                ls = sorted(nd[key], key=lambda L, o=other: 1e9 if L["loop"] else cy(L[o]))
                y = nd["y"]
                for L in ls:
                    L["y_" + ("s" if key == "out" else "d")] = y
                    y += L["h"]

    def draw(self, ax):
        self._slots()
        nodes = self.nodes
        for L in self.links:
            a, b = nodes[L["s"]], nodes[L["d"]]
            xs, xd = a["x"] + a["w"], b["x"]
            if L["loop"] is None:
                x, yt = _bez(xs, L["y_s"], xd, L["y_d"])
                _, yb = _bez(xs, L["y_s"] + L["h"], xd, L["y_d"] + L["h"])
                poly = np.column_stack([np.r_[x, x[::-1]], np.r_[yt, yb[::-1]]])
            else:
                poly = self._loop_poly(L, xs, xd)
            ax.add_patch(plt.Polygon(poly, closed=True, facecolor=L["color"], edgecolor="none", alpha=L["alpha"],
                                     zorder=1))
        for nd in nodes.values():
            ax.add_patch(plt.Rectangle((nd["x"], nd["y"]), nd["w"], nd["h"], facecolor=nd["color"],
                                       edgecolor=nd["edge"] or "0.2", linewidth=0.4, zorder=3))
        for x, y, s, ha, va, weight, size, color in self.texts:
            ax.text(x, y, s, ha=ha, va=va, fontweight=weight, fontsize=size, color=color, zorder=4,
                    linespacing=1.15)

    @staticmethod
    def _loop_poly(L, xs, xd):
        """Banda de retorno: sale a la derecha de `s`, baja hasta y_bot, vuelve a la izquierda y sube para entrar por la
        izquierda de `d`. Esquinas con arcos circulares concéntricos (radio de la línea central R)."""
        lp, h = L["loop"], L["h"]
        R, xr, xl, yb = lp["R"], lp["x_right"], lp["x_left"], lp["y_bot"]
        y0, y1 = L["y_s"] + h / 2.0, L["y_d"] + h / 2.0

        def arc(cx, cy, a0, a1):
            a = np.radians(np.linspace(a0, a1, 40))
            return np.column_stack([cx + R * np.cos(a), cy + R * np.sin(a)])

        seg = lambda p, q: np.array([p, q], float)  # noqa: E731
        parts = [seg((xs, y0), (xr - R, y0)), arc(xr - R, y0 + R, -90, 0), seg((xr, y0 + R), (xr, yb - R)),
                 arc(xr - R, yb - R, 0, 90), seg((xr - R, yb), (xl + R, yb)), arc(xl + R, yb - R, 90, 180),
                 seg((xl, yb - R), (xl, y1 + R)), arc(xl + R, y1 + R, 180, 270), seg((xl + R, y1), (xd, y1))]
        c = np.vstack(parts)
        d = np.gradient(c, axis=0)
        d /= np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-12)[:, None]
        nrm = np.column_stack([-d[:, 1], d[:, 0]])
        return np.vstack([c + nrm * h / 2.0, (c - nrm * h / 2.0)[::-1]])


def _label(name, v, tot, unit, extra=None, pct=True):
    s = f"{name}\n{_f3(v)} {unit}" + (f" ({_pc(v, tot)}%)" if pct else "")
    return s + (f"\n{extra}" if extra else "")


def _wrap(s, w):
    return "\n".join(textwrap.fill(p, w) for p in s.split("\n"))


def _build_energy(E, k, unit, W=175.0):
    """Diagrama de energía con la escala k (mm por MJ/UF). Devuelve (Sankey, alto del panel en mm, ancho en mm)."""
    tot = E["feed"] + E["ext_in"]
    big = lambda v: v >= _THR * tot  # noqa: E731
    S = _Sankey()
    w = _NODE_W
    c_feed, c_ext, c_proc = _VIR(0.02), _VIR(0.18), _VIR(0.36)
    c_char, c_syn, c_steam, c_exp, c_eff = _VIR(0.55), _VIR(0.68), _VIR(0.82), _VIR(0.97), _VIR(0.30)

    feed, hh, hd = E["feed"], (E["heat_htc"] if big(E["heat_htc"]) else 0.0), (E["heat_dry"] if big(E["heat_dry"]) else 0.0)
    ext_heat = E["ext_heat"] if big(E["ext_heat"]) else 0.0
    ext_loss = E["ext_loss"] if big(E["ext_loss"]) else 0.0
    reused = E["steam_reused"] if big(E["steam_reused"]) else 0.0
    export = E["steam_export"] if big(E["steam_export"]) else 0.0
    effl = E["effluent_organics"] if big(E["effluent_organics"]) else 0.0
    hydro, syn, steam = E["hydrochar"], E["syngas"], E["steam"]
    # flujos pequeños: su valor se agrupa en pérdidas aunque no se dibuje su banda
    loss_htc = E["htc_loss"]
    loss_gas, loss_boil = E["gasif_loss"], E["boiler_loss"]
    lump = {"ext": E["ext_heat"] - ext_heat, "dry": E["heat_dry"] - hd, "htc": E["heat_htc"] - hh}
    proc = ext_heat + reused
    h_ = lambda v: v * k  # noqa: E731
    has_loop = reused > 0

    # ---- bucle: radio y posiciones horizontales
    hl = h_(reused)
    R = hl / 2.0 + 2.5
    x = [2.0]
    x.append(max(22.0, hl + 11.0) if has_loop else 22.0)
    for step in (22.0, 20.0, 19.0, 19.0):
        x.append(x[-1] + step)
    X_R = x[5] + w + R + 1.0
    x6 = (X_R + 9.0) if has_loop else x[5] + w + 14.0

    top_pad = 0.0           # el panel se desplaza al final para que quepa todo (ver `_Sankey.shift`)
    h_htc = h_(feed + hh)
    yF = top_pad + h_htc + 3.0                       # "suelo" común de la cadena principal (borde inferior de los nodos)
    # ---- cadena principal
    S.node("feed", x[0], yF - h_(feed), h_(feed), c_feed)
    S.node("htc", x[2], yF - h_htc, h_htc, _VIR(0.12))
    S.node("hydro", x[3], yF - h_(hydro), h_(hydro), c_char)
    S.node("syn", x[4], yF - h_(syn), h_(syn), c_syn)
    S.node("steam", x[5], yF - h_(steam), h_(steam), c_steam)
    S.link("feed", "htc", h_(feed), c_feed)
    S.link("htc", "hydro", h_(hydro), c_char)
    S.link("hydro", "syn", h_(syn), c_syn)
    S.link("syn", "steam", h_(steam), c_steam)

    # ---- calor de proceso, secador y suministro externo (por debajo del suelo)
    y_below = yF + 12.0
    ext_in = E["ext_in"] if big(E["ext_in"]) else 0.0
    bottom = yF + 12.0
    gT = 1.5
    if ext_in > 0:
        yE = y_below + (gT if ext_loss > 0 else 0.0)
        S.node("ext", x[0], yE, h_(ext_in), c_ext)
        bottom = max(bottom, yE + h_(ext_in))
        yP = yE + h_(ext_loss)
        if ext_loss > 0:
            S.node("tloss", x[1], yE - gT, h_(ext_loss), _GRAY)
            S.link("ext", "tloss", h_(ext_loss), _GRAY)
    else:
        yP = y_below
    if proc > 0:
        S.node("proc", x[1], yP, h_(proc), c_proc)
        bottom = max(bottom, yP + h_(proc))
        if ext_heat > 0:
            S.link("ext", "proc", h_(ext_heat), c_ext)
        if hh > 0:
            S.link("proc", "htc", h_(hh), c_proc)
        if hd > 0:
            S.node("dry", x[2], yP + h_(hh) + 2.0, h_(hd), _GRAY)
            S.link("proc", "dry", h_(hd), c_proc)
            bottom = max(bottom, yP + h_(hh) + 2.0 + h_(hd))
    # ---- sumideros a la derecha
    h_exp, h_eff = h_(export), h_(effl)
    loss_tot = loss_htc + loss_gas + loss_boil + sum(lump.values())
    h_loss = h_(loss_tot)
    y_exp = yF - h_(steam)
    if export > 0:
        S.node("exp", x6, y_exp, h_exp, c_exp, edge="0.1")
        S.link("steam", "exp", h_exp, c_exp)
    # el sumidero de pérdidas queda por encima de todos los nodos de la cadena (las bandas no atraviesan nodos)
    y_top_chain = yF - max(h_(hydro), h_(syn), h_(steam))
    y_loss_bot = min(y_top_chain - 2.0, (y_exp - 12.0) if export > 0 else y_top_chain - 2.0)
    S.node("loss", x6, y_loss_bot - h_loss, h_loss, _GRAY)
    if effl > 0:
        S.node("eff", x6, y_loss_bot - h_loss - 12.0 - h_eff, h_eff, c_eff)
        S.link("htc", "eff", h_eff, c_eff)
    S.link("htc", "loss", h_(loss_htc), _GRAY)
    if loss_gas >= _THR * tot:
        S.link("hydro", "loss", h_(loss_gas), _GRAY)
    if loss_boil >= _THR * tot:
        S.link("syn", "loss", h_(loss_boil), _GRAY)
    # ---- bucle de vapor recuperado
    y_bot = None
    if has_loop:
        y_bot = bottom + 6.0 + hl / 2.0 + (4.0 if "dry" in S.nodes else 0.0) + (5.0 if hh > 0 else 0.0)
        S.link("steam", "proc", hl, c_steam, loop={"R": R, "x_right": X_R, "x_left": x[1] - R - 1.0, "y_bot": y_bot},
               alpha=0.7)

    # ---- etiquetas
    lab = lambda nm, v, wd=20, extra=None: _wrap(_label(nm, v, tot, unit, extra), wd)  # noqa: E731
    S.text(x[0], S.nodes["feed"]["y"] - 1.5, lab("Feedstock (chemical energy)", feed, 24), va="bottom")
    S.text(x[2] + w, S.nodes["htc"]["y"] - 1.5, _wrap(_label("HTC reactor", feed + hh, tot, unit, pct=False), 22), ha="right", va="bottom")
    # etiquetas escalonadas (la del gas de síntesis más abajo) para que no se toquen las de nodos vecinos
    for nid, nm, v, dy_l in (("hydro", "Hydrochar", hydro, 0.0), ("syn", "Syngas", syn, 5.5), ("steam", "Steam", steam, 0.0)):
        S.text(x[{"hydro": 3, "syn": 4, "steam": 5}[nid]] + w / 2, yF + 1.8 + dy_l, lab(nm, v, 18), ha="center", va="top")
    if ext_in > 0:
        extra = f"incl. {_f3(E['ext_loss'])} {unit} lost" if ext_loss > 0 else None
        S.text(x[0], S.nodes["ext"]["y"] - gT - 1.0 - (0 if ext_loss > 0 else 0.0),
               lab("External heat supply", ext_in, 24, extra), va="bottom")
    if proc > 0:
        extra = f"({_f3(E['heat_htc'])} {unit} to the HTC reactor)" if hh > 0 else None
        S.text(x[1] + w + 1.5, S.nodes["proc"]["y"] + S.nodes["proc"]["h"] + 1.5, lab("Process heat", proc, 22, extra),
               va="top")
    if "dry" in S.nodes:
        S.text(x[2] + w + 1.5, S.nodes["dry"]["y"] + S.nodes["dry"]["h"] / 2.0,
               lab("Dryer (heat to evaporate water)", E["heat_dry"], 24), va="center")
    lx = x6 + w + 2.0
    if export > 0:
        S.text(lx, y_exp + h_exp / 2.0, lab("Exported steam", E["steam_export"], 26), weight="bold")
    S.text(lx, S.nodes["loss"]["y"] + S.nodes["loss"]["h"] / 2.0,
           lab("Losses", loss_tot + E["ext_loss"] * 0 + (0 if "dry" in S.nodes else 0.0), 26,
               "(HTC, gasification, boiler)"))
    if effl > 0:
        S.text(lx, S.nodes["eff"]["y"] + h_eff / 2.0, lab("Dissolved organics (effluent)", E["effluent_organics"], 26))
    if has_loop:
        S.text((x[1] + X_R) / 2.0, y_bot + hl / 2.0 + 1.5, lab("Recovered steam (internal reuse)", reused, 60).replace("\n", " — ", 1)
               .replace("\n", " "), ha="center", va="top", weight="bold")
        height = y_bot + hl / 2.0 + 6.0
    else:
        height = bottom + 6.0
    dy = 1.5 - S.top_extent()
    S.shift(dy)
    return S, height + dy, lx + 34.0


def _fit_k(builder, h_max, w_max=174.0):
    """Mayor escala (mm por unidad de flujo) tal que el panel cabe en h_max x w_max."""
    lo, hi = 1e-6, 1e3
    for _ in range(40):
        mid = np.sqrt(lo * hi)
        _, h, w = builder(mid)
        if h <= h_max and w <= w_max:
            lo = mid
        else:
            hi = mid
    return lo


def _build_carbon(C, k, unit, W=175.0):
    tot = C["C_feed"]
    big = lambda v: v >= _THR * tot  # noqa: E731
    S = _Sankey()
    w = _NODE_W
    h_ = lambda v: v * k  # noqa: E731
    gas, hyd, eff = C["C_htc_gas"], C["C_hydrochar"], C["C_effluent"]
    rem, dis = C["C_effluent_treated"], C["C_effluent_discharged"]
    rem = rem if big(rem) else 0.0     # el vertido se dibuja siempre: es el origen del ECOTOX del efluente
    x = [2.0, 40.0, 80.0, 122.0]
    c_feed, c_htc, c_char, c_org = _VIR(0.02), _VIR(0.15), _VIR(0.62), _VIR(0.42)
    top = 11.0
    H = h_(tot)
    S.node("feed", x[0], top, H, c_feed)
    S.node("htc", x[1], top, H, c_htc)
    S.link("feed", "htc", H, c_feed)
    # columna 2: gas HTC (sumidero), hidrochar y orgánicos disueltos, con hueco para sus etiquetas
    y = top - 4.0
    nodes2 = []
    if big(gas):
        S.node("gas", x[2], y, h_(gas), _GRAY)
        S.link("htc", "gas", h_(gas), _GRAY)
        y += h_(gas) + 12.0
    S.node("hyd", x[2], y, h_(hyd), c_char)
    S.link("htc", "hyd", h_(hyd), c_char)
    y_hyd = y
    y += h_(hyd) + 11.0
    y_eff = y
    if big(eff):
        S.node("eff", x[2], y, h_(eff), c_org)
        S.link("htc", "eff", h_(eff), c_org)
        y += h_(eff)
    S.node("flue", x[3], y_hyd, h_(hyd), _GRAY)
    S.link("hyd", "flue", h_(hyd), _GRAY)
    yy = y_eff
    if rem > 0:
        S.node("rem", x[3], yy, h_(rem), _GRAY)
        S.link("eff", "rem", h_(rem), _GRAY)
        yy += h_(rem) + 7.5
    if dis > 0:
        S.node("dis", x[3], yy, h_(dis), _VIR(0.30))
        S.link("eff", "dis", h_(dis), _VIR(0.30))
        yy += h_(dis)
    lab = lambda nm, v, wd=22: _wrap(_label(nm, v, tot, unit), wd)  # noqa: E731
    S.text(x[0], top - 1.5, lab("Feedstock carbon", tot, 30), va="bottom")
    S.text(x[1], top - 1.5, lab("HTC reactor", tot, 30), va="bottom")
    lx = x[3] + w + 2.0
    if "gas" in S.nodes:
        S.text(x[2] + w + 2.0, S.nodes["gas"]["y"] + S.nodes["gas"]["h"] / 2.0, lab("HTC gas (CO₂)", gas, 30))
    S.text(x[2], y_hyd - 1.5, lab("Hydrochar", hyd, 30), va="bottom")
    if "eff" in S.nodes:
        S.text(x[2], y_eff - 1.5, lab("Dissolved organics", eff, 30), va="bottom")
    S.text(lx, y_hyd + h_(hyd) / 2.0, lab("Flue gas CO₂ (biogenic)", hyd, 30))
    if "rem" in S.nodes:
        S.text(lx, S.nodes["rem"]["y"] + S.nodes["rem"]["h"] / 2.0, lab("Removed in effluent treatment", rem, 34))
    if "dis" in S.nodes:
        S.text(lx, S.nodes["dis"]["y"] + S.nodes["dis"]["h"] / 2.0, lab("Discharged with effluent", dis, 34))
    height = max(y, yy, y_hyd + h_(hyd), top + H) + 6.0
    dy = 1.5 - S.top_extent()
    S.shift(dy)
    return S, height + dy, lx + 44.0


def fig_sankey(flows, fu):
    """Figure 3: flujos de energía (a) y carbono (b) del compromiso por unidad funcional (flujos de `model.flow_summary`)."""
    E, C = flows["energy"], flows["carbon"]
    fu_s = fu_label(fu)
    with plt.rc_context(_RC):
        kE = _fit_k(lambda k: _build_energy(E, k, flows["unit_energy"]), 74.0)
        kC = _fit_k(lambda k: _build_carbon(C, k, flows["unit_carbon"]), 50.0)
        SE, hE, _ = _build_energy(E, kE, flows["unit_energy"])
        SC, hC, _ = _build_carbon(C, kC, flows["unit_carbon"])
        title_h = 5.0
        Ht = hE + hC + 2 * title_h + 2.0
        fig = plt.figure(figsize=(W175, Ht * MM))
        axes = []
        y0 = 0.0
        for S, h, letter, ttl in ((SE, hE, "(a)", f"Energy (MJ per {fu_s})"), (SC, hC, "(b)", f"Carbon (kg C per {fu_s})")):
            ax = fig.add_axes([0, 1 - (y0 + title_h + h) / Ht, 1, h / Ht])
            ax.set_xlim(0, 175)
            ax.set_ylim(h, 0)
            ax.set_aspect("equal")
            ax.axis("off")
            S.draw(ax)
            fig.text(0.004, 1 - (y0 + 3.2) / Ht, letter, fontsize=9, fontweight="bold", va="center", ha="left")
            fig.text(0.04, 1 - (y0 + 3.2) / Ht, ttl, fontsize=8, va="center", ha="left")
            axes.append(ax)
            y0 += title_h + h + 1.0
    return fig


# ---------------------------------------------------------------------------------------------------------
# Figure 4: Monte Carlo pareado (compromiso frente al diseño de referencia)
# ---------------------------------------------------------------------------------------------------------
def _kde(v, grid):
    """Densidad gaussiana (regla de Silverman); degenera a una campana estrecha si la muestra es casi constante."""
    v = np.asarray(v, float)
    v = v[np.isfinite(v)]
    sd = float(v.std(ddof=1)) if v.size > 1 else 0.0
    iqr = float(np.subtract(*np.percentile(v, [75, 25]))) if v.size > 1 else 0.0
    sig = min(sd, iqr / 1.349) if iqr > 0 else sd
    bw = 0.9 * max(sig, 1e-12) * v.size ** (-0.2)
    from scipy.stats import gaussian_kde
    try:
        d = gaussian_kde(v, bw_method=bw / max(sd, 1e-12))(grid)
    except Exception:  # noqa: BLE001 - muestra singular
        d = np.exp(-0.5 * ((grid - v.mean()) / bw) ** 2) / (bw * np.sqrt(2 * np.pi))
    return d


def _pfmt(p):
    if p >= 0.9995:
        return "P(compromise < reference) > 99.9 %"
    if p <= 0.0005:
        return "P(compromise < reference) < 0.1 %"
    return f"P(compromise < reference) = {100 * p:.1f} %"


def _dark(col, f=0.55):
    """Versión oscurecida de un color RGBA, para contornos legibles sobre rellenos claros."""
    r, g, b = col[:3]
    return (r * f, g * f, b * f, 1.0)


def fig_mc_paired(samples, paired, obj2, fu):
    """Figure 4: densidades Monte Carlo del compromiso y del diseño de referencia (LCC y objetivo 2).

    samples: {"comp": {"LCC": arr, obj2: arr}, "ref": {...} | None}; paired: dict de `pipeline` (available, p_better,
    median_diff_pct)."""
    comp, ref = samples["comp"], samples.get("ref")
    avail = bool(paired and paired.get("available") and ref)
    c_comp, c_ref = _VIR(0.75), _VIR(0.25)
    with plt.rc_context(_RC):
        fig, axes = plt.subplots(1, 2, figsize=(W175, 72 * MM), constrained_layout=True)
        for ax, key, letter in zip(axes, ("LCC", obj2), "ab"):
            series = [("comp", comp[key], c_comp)] + ([("ref", ref[key], c_ref)] if avail else [])
            allv = np.concatenate([np.asarray(s[1], float)[np.isfinite(s[1])] for s in series])
            lo, hi = np.percentile(allv, [0.2, 99.8])
            pad = 0.08 * max(hi - lo, abs(hi) * 1e-6, 1e-12)
            grid = np.linspace(lo - pad, hi + pad, 400)
            ymax = 0.0
            for tag, v, col in series:
                v = np.asarray(v, float)
                v = v[np.isfinite(v)]
                d = _kde(v, grid)
                ymax = max(ymax, d.max())
                p25, p50, p975 = np.percentile(v, [2.5, 50, 97.5])
                inside = (grid >= p25) & (grid <= p975)
                # Compromiso: relleno claro solo en el IC95 %. Referencia: sin relleno, solo rayado en su IC95 %.
                # Así, donde se superponen, se ve el rayado sobre el color claro en vez de una mezcla turbia.
                if tag == "comp":
                    ax.fill_between(grid, 0, d, where=inside, color=col, alpha=0.35, lw=0, zorder=1)
                else:
                    ax.fill_between(grid, 0, d, where=inside, facecolor="none", edgecolor=col, hatch="//////",
                                    lw=0, alpha=0.55, zorder=2)
                ax.plot(grid, d, color=_dark(col) if tag == "comp" else col, lw=1.3, zorder=3)
                ax.plot([p50, p50], [0, np.interp(p50, grid, d)], color=_dark(col) if tag == "comp" else col,
                        lw=1.1, ls="-" if tag == "comp" else "--", zorder=4)
            ax.set_ylim(0, ymax * 1.30)
            ax.set_xlim(grid[0], grid[-1])
            ax.set_yticks([])
            ax.spines["left"].set_visible(False)
            ax.set_xlabel(_short(obj_label(key, fu), 38))
            ax.set_ylabel("Probability density" if letter == "a" else "")
            ax.set_title(f"({letter})", fontsize=9, fontweight="bold", loc="left")
            ax.grid(axis="x", alpha=0.25, lw=0.4)
            if not avail:
                ax.text(0.97, 0.97, "Single operating point:\nno distinct reference design", transform=ax.transAxes,
                        ha="right", va="top", fontsize=6.5, color="0.35")
            if avail:
                mid = (np.median(comp[key]) - grid[0]) / (grid[-1] - grid[0])
                xa, ha = (0.97, "right") if mid < 0.5 else (0.03, "left")
                md = paired["median_diff_pct"][key]
                txt = _pfmt(paired["p_better"][key]) + "\nMedian change: " + f"{md:+.1f} %".replace("-", "−")
                ax.text(xa, 0.97, txt, transform=ax.transAxes, ha=ha, va="top", fontsize=7, fontweight="bold",
                        bbox={"boxstyle": "round,pad=0.3", "fc": "white", "ec": "0.6", "lw": 0.5, "alpha": 0.9})
        handles = [plt.Rectangle((0, 0), 1, 1, fc=(*c_comp[:3], 0.35), ec=_dark(c_comp), lw=1.0,
                                 label="TOPSIS compromise (shaded: 95% interval)")]
        if avail:
            handles.append(plt.Rectangle((0, 0), 1, 1, fc="none", ec=c_ref, hatch="//////", lw=1.0,
                                         label="Reference design, centre of decision ranges (hatched: 95% interval)"))
        handles.append(plt.Line2D([0], [0], color="0.2", lw=1.1, label="Median (dashed: reference)" if avail else "Median"))
        fig.legend(handles=handles, loc="outside lower center", ncol=2, frameon=False, fontsize=7)
    return fig


def fig_routes(routes, fu):
    """Indicadores de ambas rutas según la humedad del residuo (misma composición seca y mismos sólidos secos por
    hora), con la humedad del caso (línea punteada) y la humedad de cruce de cada indicador (rombo; hueco con la otra fuente
    de calor externo)."""
    mo = routes["moisture"]
    keys = mo["keys"]
    M = np.array([r["moisture_pct"] for r in mo["rows"]])
    with plt.rc_context(_RC):
        fig, axes = plt.subplots(1, len(keys), figsize=(W175, 58 * MM), layout="constrained")
        axes = np.atleast_1d(axes)
        c_htc, c_dir = _VIR(0.25), _VIR(0.75)
        for i, (ax, k) in enumerate(zip(axes, keys)):
            h = np.array([r[f"htc_{k}"] for r in mo["rows"]])
            d = np.array([r[f"direct_{k}"] for r in mo["rows"]])
            ax.plot(M, h, color=c_htc, lw=1.3, marker="o", ms=2.5, label="HTC + gasification")
            ax.plot(M, d, color=c_dir, lw=1.3, marker="s", ms=2.5, ls="--", label="Direct gasification")
            ha = routes.get("heat_alt")
            if ha:
                ax.plot(M, [r[f"direct_{k}"] for r in ha["moisture"]["rows"]], color=c_dir, lw=0.9, ls="-.")
                ha_h = np.array([r[f"htc_{k}"] for r in ha["moisture"]["rows"]])
                ax.plot(M, ha_h, color=c_htc, lw=0.9, ls="-.")
                mca = ha["moisture"]["crossover_pct"].get(k)    # cruce con la otra fuente de calor: rombo hueco
                if mca is not None:
                    ax.plot([mca], [np.interp(mca, M, ha_h)], marker="D", ms=4.5, mfc="white", mec="0.15",
                            mew=0.9, lw=0, zorder=5)
            if routes.get("case_moisture_pct") is not None:
                ax.axvline(routes["case_moisture_pct"], color="0.45", lw=0.7, ls=":")
            mc = mo["crossover_pct"].get(k)
            if mc is not None:
                ax.plot([mc], [np.interp(mc, M, h)], marker="D", ms=4.5, color="0.15", zorder=5)
            ax.set_xlabel("Moisture (% w.b.)")
            ax.set_ylabel(textwrap.fill(obj_label(k, fu), 24))
            _panel(ax, "abcd"[i])
        handles = [plt.Line2D([0], [0], color=c_htc, lw=1.3, marker="o", ms=2.5, label="HTC + gasification"),
                   plt.Line2D([0], [0], color=c_dir, lw=1.3, marker="s", ms=2.5, ls="--", label="Direct gasification"),
                   plt.Line2D([0], [0], color="0.45", lw=0.7, ls=":", label="Case moisture"),
                   plt.Line2D([0], [0], color="0.15", marker="D", ms=4.5, lw=0, label="Crossover")]
        ha = routes.get("heat_alt")
        if ha:
            src = "Natural-gas" if ha["source"] == "natural_gas" else "Electric"
            handles.append(plt.Line2D([0], [0], color="0.3", lw=0.9, ls="-.", label=src + " external heat (both routes)"))
            if any(v is not None for v in ha["moisture"]["crossover_pct"].values()):
                handles.append(plt.Line2D([0], [0], marker="D", ms=4.5, mfc="white", mec="0.15", mew=0.9, lw=0,
                                          label="Crossover, " + src.lower() + " external heat"))
        fig.legend(handles=handles, loc="outside lower center", ncol=3 if ha else 4, frameon=False, fontsize=7)
    return fig


def to_bytes(fig, fmt="png", dpi=300):
    buf = io.BytesIO()
    fig.savefig(buf, format=fmt, dpi=dpi, bbox_inches="tight" if fmt == "svg" else None)
    return buf.getvalue()


def render_all(data, dpi=300, fmt="png"):
    """data: dict con F, idx, mc, obj2, fu, stage_FU, sens, flows, paired, mc_samples. Devuelve {nombre: bytes}
    en el orden de aparición en el informe (Figure 1 a Figure 6; la 6 solo con comparación de rutas)."""
    figs = {
        FIGURE_NAMES["hotspots"]: fig_hotspots(data["stage_FU"]),
        FIGURE_NAMES["pareto"]: fig_pareto(data["F"], data["idx"], data["mc"], data["obj2"], data["fu"]),
        FIGURE_NAMES["sankey"]: fig_sankey(data["flows"], data["fu"]),
        FIGURE_NAMES["mc"]: fig_mc_paired(data["mc_samples"], data["paired"], data["obj2"], data["fu"]),
        FIGURE_NAMES["tornado"]: fig_tornado(data["sens"], ["LCC", data["obj2"]], data["fu"]),
    }
    if data.get("routes"):
        figs[FIGURE_NAMES["routes"]] = fig_routes(data["routes"], data["fu"])
    out = {}
    for name, fig in figs.items():
        out[name] = to_bytes(fig, fmt, dpi)
        plt.close(fig)
    return out

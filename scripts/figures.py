"""Draws the paper's figures from results/. Usage: python scripts/figures.py"""
import json, pathlib, sys
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
RES, FIG = ROOT / "results", ROOT / "figures"
FUELS = ["Hydrogen", "Methane", "Kerosene", "Ethanol"]
ALLOYS = ["Pure copper, soft", "Cu-Cr-Zr", "Cu-Ag-Zr", "Cu-8Cr-4Nb", "Cu-4Cr-2Nb", "Nickel superalloy"]
COL = dict(Hydrogen="#2F6DB5", Methane="#178A6B", Kerosene="#B4521E", Ethanol="#8A4FA3"); MK = dict(Hydrogen="o", Methane="s", Kerosene="^", Ethanol="D")
INK, GREY = "#222222", "#6B6B6B"
STOICH = dict(Hydrogen=7.94, Methane=3.99, Kerosene=3.41, Ethanol=2.08)
TMAX = {"Pure copper, soft": 667, "Cu-Cr-Zr": 773, "Cu-Ag-Zr": 773, "Cu-8Cr-4Nb": 973, "Cu-4Cr-2Nb": 973, "Nickel superalloy": 1000}


def style():
    plt.rcParams.update({"font.size": 8, "axes.labelsize": 9, "axes.titlesize": 9, "xtick.labelsize": 7.5, "ytick.labelsize": 7.5, "legend.fontsize": 8, "legend.frameon": False,
                         "axes.spines.top": False, "axes.spines.right": False, "axes.titlelocation": "left", "savefig.dpi": 300, "savefig.bbox": "tight"})


def best(name="main"):
    d = pd.read_csv(RES / f"{name}.csv"); d = d[d.ok].sort_values("payload", ascending=False)
    return d.drop_duplicates(["fuel", "alloy"]).set_index(["fuel", "alloy"])


def validation():
    d = pd.read_csv(RES / "validation.csv"); f, a = plt.subplots(1, 3, figsize=(7.1, 2.9), layout="constrained")
    k = d[d.group == "kerosene throat heat flux"]; m = np.array([25, 125]); a[0].fill_between(m, m * .8, m * 1.2, color="#E4E1E6", lw=0); a[0].plot(m, m, color=GREY, lw=1)
    a[0].plot(k.model, k.reference, "^", color=COL["Kerosene"], ms=6, mec="white", mew=.6); a[0].set(xlabel="Model heat flow (MW/m²)", ylabel="Measured (MW/m²)", xlim=(25, 125), ylim=(22, 132), title="Kerosene heat flow, 11 tests")
    a[0].text(78, 48, "band: ±20%", color=GREY)
    h = d[d.group == "hydrogen chamber wall"]; m = np.array([590, 780]); a[1].fill_between(m, m * .87, m * 1.13, color="#E4E1E6", lw=0); a[1].plot(m, m, color=GREY, lw=1)
    u = h[h.used_for_fit == True]; v = h[h.used_for_fit != True]
    a[1].plot(v.model, v.reference, "o", color=COL["Hydrogen"], ms=6, mec="white", mew=.6, label="not tuned"); a[1].plot(u.model, u.reference, "o", mfc="white", mec=COL["Hydrogen"], ms=6, mew=1.4, label="tuned on this")
    a[1].set(xlabel="Model hottest wall (K)", ylabel="NASA analysis (K)", xlim=(590, 780), ylim=(585, 800), title="Hydrogen chamber, 8 cases"); a[1].legend(loc="upper left"); a[1].text(700, 600, "band: ±13%", color=GREY)
    g = d[d.group == "flown engine specific impulse"]; m = np.array([280, 455]); a[2].plot(m, m, color=GREY, lw=1)
    for fu, k in (("Hydrogen", "hydrogen"), ("Kerosene", "kerosene")):
        q = g[g.case.str.startswith(k)]; a[2].plot(q.model, q.reference, MK[fu], color=COL[fu], ms=6, mec="white", mew=.6, label=fu)
    a[2].set(xlabel="Model specific impulse (s)", ylabel="Published (s)", xlim=(280, 455), ylim=(280, 455), title="Six engines that flew"); a[2].legend(loc="upper left")
    f.get_layout_engine().set(wspace=.08)
    return f


def swap():
    """Copper alloys only: nickel has no safe pressure after a plain swap and would stretch the axis."""
    B = best(); S = pd.read_csv(RES / "swap.csv").set_index(["fuel", "alloy"]); f, ax = plt.subplots(1, 4, figsize=(7.1, 2.6), sharey=True, sharex=True, layout="constrained"); cu = ALLOYS[:5][::-1]
    for a, fu in zip(ax, FUELS):
        top = B.loc[fu].payload.max()
        for i, al in enumerate(cu):
            r = B.loc[(fu, al)].payload - top; s = min(S.loc[(fu, al)].payload_retuned - top, r)
            a.plot([s, r], [i, i], color="#C9C4CC", lw=2, zorder=1); a.plot(s, i + .0, "X", color=GREY, ms=6, mec="white", mew=.5); a.plot(r, i, "o", color=COL[fu], ms=6, mec="white", mew=.5)
        a.set(title=fu, ylim=(-.6, 4.6)); a.set_yticks(range(5), cu); a.grid(axis="x", color="#ECE9ED", lw=.7); a.set_axisbelow(True)
    f.supxlabel("Payload compared with the best metal for that fuel (kg)", fontsize=9)
    H = [plt.Line2D([], [], marker="X", ls="", color=GREY, ms=6), plt.Line2D([], [], marker="o", ls="", color=INK, ms=6)]; f.legend(H, ["metal swapped, only pressure retuned", "whole cooling design redone"], loc="outside upper center", ncols=2)
    return f


def profiles():
    P = json.load(open(RES / "profiles.json")); f, ax = plt.subplots(1, 4, figsize=(7.1, 2.7), sharey=True, layout="constrained"); coke = dict(Methane=970, Kerosene=590, Ethanol=590)
    for a, fu in zip(ax, FUELS):
        p = P[f"{fu}|Cu-4Cr-2Nb"]; x = -np.array(p["x"]) * 1e3; a.fill_between(x, p["Twc"], p["Twg"], color=COL[fu], alpha=.22, lw=0); a.plot(x, p["Twg"], color=COL[fu], lw=1.8); a.plot(x, p["Twc"], color=COL[fu], lw=1.2, ls=(0, (4, 2))); a.plot(x, p["Tb"], color=GREY, lw=1.2, ls=":")
        a.axhline(973, color=INK, lw=1)
        if fu in ("Kerosene", "Ethanol"): a.axhline(590, color=INK, lw=1, ls=(0, (1, 1.5)))
        a.axvline(0, color="#D5D0D8", lw=.8, zorder=0); a.set(title=fu, ylim=(0, 1080))
    H = [plt.Line2D([], [], color=INK, lw=1.8), plt.Line2D([], [], color=INK, lw=1.2, ls=(0, (4, 2))), plt.Line2D([], [], color=GREY, lw=1.2, ls=":"), plt.Line2D([], [], color=INK, lw=1), plt.Line2D([], [], color=INK, lw=1, ls=(0, (1, 1.5)))]
    f.legend(H, ["metal, gas side", "metal, fuel side", "fuel", "alloy limit", "fuel coking limit"], loc="outside upper center", ncols=5, handlelength=1.8, columnspacing=1.2)
    ax[0].set_ylabel("Temperature (K)"); f.supxlabel("Distance upstream of the throat (mm)", fontsize=9)
    return f


def reuse():
    B, Q, H = best(), best("reusable"), best("softened"); f, ax = plt.subplots(1, 4, figsize=(7.1, 2.8), sharey=True, sharex=True, layout="constrained"); cu = ALLOYS[:5][::-1]
    for a, fu in zip(ax, FUELS):
        top = B.loc[fu].payload.max()
        for i, al in enumerate(cu):
            r = B.loc[(fu, al)].payload - top; s = min(Q.loc[(fu, al)].payload - top, r)
            if (fu, al) in H.index: h = H.loc[(fu, al)].payload - top; a.plot([h, s], [i, i], color="#C9C4CC", lw=1, ls=":", zorder=1); a.plot(h, i, "^", mfc="white", mec=COL[fu], ms=5.5, mew=1.2)
            a.plot([s, r], [i, i], color="#C9C4CC", lw=2, zorder=1); a.plot(s, i, "D", mfc="white", mec=COL[fu], ms=5, mew=1.2); a.plot(r, i, "o", color=COL[fu], ms=6, mec="white", mew=.5)
        a.set(title=fu, ylim=(-.6, 4.6)); a.set_yticks(range(5), cu); a.grid(axis="x", color="#ECE9ED", lw=.7); a.set_axisbelow(True)
    f.supxlabel("Payload compared with the best single-use engine for that fuel (kg)", fontsize=9)
    L = [plt.Line2D([], [], marker="o", ls="", color=INK, ms=6), plt.Line2D([], [], marker="D", ls="", mfc="white", mec=INK, ms=5), plt.Line2D([], [], marker="^", ls="", mfc="white", mec=INK, ms=5.5)]
    f.legend(L, ["single use", "reusable", "reusable, metal softened to half strength (two alloys)"], loc="outside upper center", ncols=3)
    return f


def exchange():
    B = best(); E = pd.read_csv(RES / "exchange.csv"); E = E[E.ok]; f, ax = plt.subplots(1, 3, figsize=(7.1, 2.9), sharey=True, layout="constrained")
    for a, (k, lab, base) in zip(ax, (("fk", "Conductivity (× real)", 1.0), ("dT", "Temperature limit (K, change)", 0.0), ("ks", "Strength (× real)", 1.0))):
        for fu in FUELS:
            g = E[(E.fuel == fu) & E[k].notna()].groupby(k).payload.max(); b = B.loc[(fu, "Cu-4Cr-2Nb")].payload; g.loc[base] = b; g = g.sort_index() - b
            a.plot(g.index, g.values, marker=MK[fu], color=COL[fu], ms=5, lw=1.5, mec="white", mew=.5, label=fu)
        a.axhline(0, color="#D5D0D8", lw=.8, zorder=0); a.set_xlabel(lab); a.grid(axis="y", color="#ECE9ED", lw=.7)
    ax[0].set_ylabel("Payload change (kg)"); f.legend(*ax[0].get_legend_handles_labels(), loc="outside upper center", ncols=4)
    return f


def levers():
    B = best(); L = pd.read_csv(RES / "levers.csv"); H = pd.read_csv(RES / "heatflux.csv"); al = "Cu-4Cr-2Nb"; cu = ALLOYS[:5]
    rows = [("Worst copper alloy", lambda f: B.loc[f].loc[cu].payload.min() - B.loc[f].loc[cu].payload.max()), ("Nickel superalloy", lambda f: B.loc[(f, ALLOYS[5])].payload - B.loc[f].payload.max())]
    for t, n in (("no wall-zone bias", "No fuel-rich layer at the wall"), ("shallow channels", "Shallow channels (height ≤ 2 × width)"), ("rough channels", "Rough printed channels (20 µm)")):
        rows.append((n, lambda f, t=t: L[(L.fuel == f) & (L.alloy == al) & (L.tag == t)].payload.iloc[0] - B.loc[(f, al)].payload))
    rows.append(("Built for 30% more heat than expected", lambda f: H[(H.fuel == f) & (H.alloy == al) & (H.fg == 1.3)].payload.iloc[0] - B.loc[(f, al)].payload))
    f, a = plt.subplots(figsize=(7.1, 3.1), layout="constrained")
    for i, (n, g) in enumerate(rows[::-1]):
        for j, fu in enumerate(FUELS): a.plot(g(fu), i + (1.5 - j) * .17, MK[fu], color=COL[fu], ms=5.5, mec="white", mew=.5, label=fu if i == 0 else None)
        if i: a.axhline(i - .5, color="#ECE9ED", lw=.7)
    a.set_yticks(range(len(rows)), [r[0] for r in rows[::-1]]); a.axvline(0, color=GREY, lw=.8); a.set_xlabel("Payload change (kg)"); a.legend(loc="center left", bbox_to_anchor=(1.0, .5))
    return f


def mixture():
    M = pd.read_csv(RES / "mixture.csv"); M = M[M.ok]; B = best(); f, a = plt.subplots(figsize=(4.6, 3.0), layout="constrained")
    for fu in FUELS:
        g = M[M.fuel == fu].sort_values("x_of"); b = B.loc[(fu, "Cu-4Cr-2Nb")]; x = np.append(g.x_of, b.x_of) / STOICH[fu]; y = np.append(g.payload, b.payload) - b.payload; o = np.argsort(x)
        a.plot(x[o], y[o], marker=MK[fu], color=COL[fu], ms=4.5, lw=1.5, mec="white", mew=.5, label=fu)
    a.set(xlabel="Oxygen supplied, as a share of what complete burning needs", ylabel="Payload change from the best mixture (kg)"); a.legend(); a.grid(axis="y", color="#ECE9ED", lw=.7)
    return f


def throttle():
    T = pd.read_csv(RES / "throttle_curves.csv"); B = best(); Q = best("throttle"); f, a = plt.subplots(1, 2, figsize=(7.1, 3.0), layout="constrained", width_ratios=(1.25, 1))
    for fu in FUELS:
        g = T[(T.fuel == fu) & (T.alloy == "Cu-4Cr-2Nb")]; a[0].plot(g.throttle * 100, g.worst.clip(upper=1.45), color=COL[fu], lw=1.6, marker=MK[fu], ms=4, mec="white", mew=.4, label=fu)
    a[0].axhline(1, color=INK, lw=1); a[0].set(xlabel="Throttle (% of full pressure)", ylabel="Worst limit reached (1 = at the limit)", ylim=(.9, 1.45), title="Engines designed for full power only"); a[0].invert_xaxis(); a[0].legend()
    al = ["Pure copper, soft", "Cu-Cr-Zr", "Cu-4Cr-2Nb"]
    for i, n in enumerate(al[::-1]):
        for j, fu in enumerate(FUELS): a[1].plot(Q.loc[(fu, n)].payload - B.loc[(fu, n)].payload, i + (1.5 - j) * .17, MK[fu], color=COL[fu], ms=5.5, mec="white", mew=.5)
        if i: a[1].axhline(i - .5, color="#ECE9ED", lw=.7)
    a[1].axvline(0, color=GREY, lw=.8); a[1].set_yticks(range(3), al[::-1]); a[1].set(xlabel="Payload change (kg)", title="Redesigned to run safely at 40%")
    return f


def size():
    B, S = best(), pd.read_csv(RES / "size.csv"); S = S[S.ok].groupby(["fuel", "alloy", "scale"]).payload.max(); f, ax = plt.subplots(1, 4, figsize=(7.1, 2.8), sharey=True, layout="constrained")
    st = {"Cu-4Cr-2Nb": ("o", "-"), "Cu-Cr-Zr": ("s", "--"), "Pure copper, soft": ("^", ":")}
    for a, fu in zip(ax, FUELS):
        P = {(n, c): (B.loc[(fu, n)].payload if c == 1 else S.get((fu, n, c), np.nan)) for n in st for c in (.1, 1, 10)}
        for n, (m, l) in st.items(): a.plot([10, 100, 1000], [P[n, c] - max(P[k, c] for k in st) for c in (.1, 1, 10)], m + l, color=COL[fu], ms=5, lw=1.4, mec="white", mew=.5)
        a.set_xscale("log"); a.set_xticks([10, 100, 1000], ["10", "100", "1,000"]); a.minorticks_off(); a.set_title(fu); a.grid(axis="y", color="#ECE9ED", lw=.7); a.margins(x=.12)
    ax[0].set_ylabel("Payload compared with the\nbest copper alloy (kg per 20 t stage)"); f.supxlabel("Engine thrust (kN)", fontsize=9)
    f.legend([plt.Line2D([], [], marker=m, ls=l, color=INK, ms=5, lw=1.4) for m, l in st.values()], list(st), loc="outside upper center", ncols=3)
    return f


def life():
    B, Q, L = best(), best("reusable"), pd.read_csv(RES / "life.csv"); L = L[L.ok]; st = {"Cu-4Cr-2Nb": ("o", "-"), "Cu-Ag-Zr": ("s", "--"), "Pure copper, soft": ("^", ":")}
    f, ax = plt.subplots(1, 4, figsize=(7.1, 2.8), sharey=True, layout="constrained")
    for a, fu in zip(ax, FUELS):
        top = B.loc[fu].payload.max()
        for n, (m, l) in st.items():
            g = L[(L.fuel == fu) & (L.alloy == n)].set_index("stress").payload; b = B.loc[(fu, n)]; x = [1.0] + list(g.index); y = [Q.loc[(fu, n)].payload] + list(g); y = np.maximum.accumulate(y)
            a.plot(x, y - top, m + l, color=COL[fu], ms=5, lw=1.4, mec="white", mew=.5)
        a.set(title=fu); a.set_xticks([1, 1.5, 2, 3], ["1", "1.5", "2", "3"]); a.grid(axis="y", color="#ECE9ED", lw=.7); a.margins(x=.08)
    ax[0].set_ylabel("Payload compared with the best\nsingle-use engine (kg)"); f.supxlabel("Allowed thermal stress (1 = repeated yielding starts)", fontsize=9)
    f.legend([plt.Line2D([], [], marker=m, ls=l, color=INK, ms=5, lw=1.4) for m, l in st.values()], list(st), loc="outside upper center", ncols=3)
    return f


def margin():
    M = pd.read_csv(RES / "margin.csv"); M = M[M.alloy == "Cu-4Cr-2Nb"]; f, a = plt.subplots(figsize=(4.8, 3.1), layout="constrained")
    for fu in FUELS:
        g = M[M.fuel == fu].sort_values("design_heat"); a.plot(g.payload - g.payload.iloc[0], g.p_ok * 100, color=COL[fu], marker=MK[fu], ms=5, lw=1.5, mec="white", mew=.5, label=fu)
    a.set(xlabel="Payload change (kg)", ylabel="Chance of staying within every limit (%)", ylim=(30, 102)); a.legend(loc="lower left"); a.grid(axis="y", color="#ECE9ED", lw=.7)
    return f


ALL = dict(fig1_validation=validation, fig2_swap_or_redesign=swap, fig3_wall_temperatures=profiles, fig4_property_value=exchange, fig5_reuse=reuse, fig6_levers=levers, fig7_mixture=mixture,
           fig8_reuse_tradeoff=life, fig9_throttle=throttle, fig10_margin=margin, fig11_size=size)
if __name__ == "__main__":
    style(); FIG.mkdir(exist_ok=True)
    for n, g in ALL.items(): f = g(); f.savefig(FIG / f"{n}.png"); plt.close(f); print(n)

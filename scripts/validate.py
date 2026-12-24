"""Checks the simulator against published engine data. Usage: python scripts/validate.py (writes results/validation.csv)

Sources: public encyclopedia pages for six flown engines (specific impulse); NASA RP-1311 example 8 (combustion); Masters, Armstrong and Price 1988 (kerosene heat flux, read by eye from a plot);
Wadel 1997/1998 and Wadel and Meyer 1996 (89 kN hydrogen chamber; NASA's own calculated wall temperatures).
"""
import pathlib, sys
import numpy as np, pandas as pd
import scipy.sparse as sp, scipy.sparse.linalg as sl
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from enginesim import engine as en, gas, materials, thermal as th
IN = 0.0254; ROWS = []


def add(group, case, unit, ref, model, fitted=False):
    ROWS.append(dict(group=group, case=case, unit=unit, reference=ref, model=round(float(model), 3), error_pct=round(100 * (model / ref - 1), 2), used_for_fit=fitted))


def combustion():
    r = gas.burn("Hydrogen", 5.55157, 53.3172e5, pratio=(10,))
    for n, ref, v in (("chamber", 3383.84, r["T0"]), ("throat", 3185.67, r["Tt"]), ("exit at p/10", 2567.34, r["exit"][10][2])): add("combustion temperature", n, "K", ref, v)


def qthroat(f, of, pc, D, Tw):
    (T0, cs, ga, mu, cp, Pr, W), _ = th.gas_state(f, of, pc); c = 1 + (ga - 1) / 2
    s = (.5 * Tw / T0 * c + .5) ** -.68 * c ** -.12
    return .026 / D ** .2 * mu ** .2 * cp / Pr ** .6 * (pc / cs) ** .8 * s * (T0 * (1 + Pr ** (1 / 3) * (c - 1)) / c - Tw)


KERO = [(2.39, 4.32, 32), (2.63, 4.32, 38), (2.64, 4.32, 34), (2.795, 4.32, 42), (2.86, 4.32, 38), (2.99, 4.32, 39), (3.01, 4.32, 46), (3.32, 8.87, 80), (1.9, 13.58, 80), (2.58, 13.65, 106), (2.8, 13.65, 115)]


def kerosene():
    for of, pc, q in KERO: add("kerosene throat heat flux", f"O/F {of}, {pc} MPa", "MW/m2", q, qthroat("Kerosene", of, pc * 1e6, .0659, 700) / 1e6)


def zoning():
    """Fuel-rich outer ring: 28% of the fuel and 15% of the oxidiser. Published: 47% less throat heat flux for 4.5% less c*."""
    of, pc, ff, fo = 2.5, 8.3e6, .28, .15; oo, oc = of * fo / ff, of * (1 - fo) / (1 - ff); cs = lambda z: th.gas_state("Kerosene", z, pc)[0][1]; y = (ff + fo * of) / (1 + of)
    add("fuel-rich outer ring", "throat heat flux left", "%", 53, 100 * qthroat("Kerosene", oo, pc, .0659, 700) / qthroat("Kerosene", of, pc, .0659, 700))
    add("fuel-rich outer ring", "c* left", "%", 95.5, 100 * (y * cs(oo) + (1 - y) * cs(oc)) / cs(of))


W3 = np.array([.05, .05, .05, .05, .049, .048, .047, .040, .035, .027, .025, .015, .01, .01, .01, .01, .01, .012, .015, .02, .028, .035, .04, .045] + [.05] * 17)
H3 = np.array([.125, .125, .125, .125, .122, .12, .117, .131, .114, .148, .16, .267, .4, .4, .4, .4, .4, .333, .35, .288, .214, .179, .156, .139] + [.125] * 17)
W4 = np.array([.035, .035, .035, .035, .034, .034, .033, .032, .026, .024, .023, .02, .02, .02, .02, .02, .02, .022, .027, .03, .032, .034] + [.035] * 19)
H4 = np.array([.089, .089, .089, .089, .088, .085, .083, .082, .077, .083, .087, .1, .1, .1, .1, .1, .1, .091, .097, .096, .094, .092] + [.089] * 19)
WB = np.sqrt(W3 * H3 / 2.5); HB = 2.5 * WB


def h2_chamber(w, h, N, cut=0.0):
    x, r = th.contour(1.30 * IN); g, _ = th.gas_state("Hydrogen", 6.0, 11e6); mat, _ = materials.pack("Pure copper, soft"); out = np.zeros((11, len(x)))
    pin = th.march(x, r, w * IN, h * IN, np.broadcast_to(np.asarray(N, float), len(x)).copy(), .035 * IN, g[:6], 11e6, en.FG["Hydrogen"], en.FC["Hydrogen"], 1., 1., 2.3 * (1 - cut), 44.4, 11e6, 1e-9, 0.,
                   mat, materials.T, *th.coolant("Hydrogen"), th.curvature(1.30 * IN), 1.0, out)
    return out[1].max(), (pin - 11e6) / 1e6


def hydrogen():
    for n, w, h, N, T, dp in (("100 channels, aspect ratio 2.5", WB, HB, 100, 764, 3.7), ("design 3", W3, H3, 100, 637, 4.3), ("design 4", W4, H4, 200, 609, 4.8)):
        a, b = h2_chamber(w, h, N); add("hydrogen chamber wall", n, "K", T, a, N == 100 and T == 764); add("hydrogen chamber pressure drop", n, "MPa", dp, b)
    thr = (th._X > -3.1) & (th._X < 1.2); N5 = np.where(thr, 200., 100.); w5 = np.where(thr, .020, .05); h5 = np.where(thr, WB * HB * 100 / N5 / w5, .125)
    for cut, T in ((0, 640), (.05, 641), (.06, 647), (.11, 653), (.20, 685)): add("hydrogen chamber wall", f"split channels, coolant cut {cut:.0%}", "K", T, h2_chamber(w5, h5, N5, cut)[0])


def fd(k, t, w, H, b, hg, Taw, hc, Tb, tc=1.5e-3, n=24):
    """Finite-difference conduction in half a rib and half a channel; the fin model must agree with it."""
    d = min(w, b) / 2 / n; nx = int(round((w + b) / 2 / d)); ny = int(round((t + H + tc) / d)); bx = int(round(b / 2 / d)); y1 = int(round(t / d)); y2 = int(round((t + H) / d))
    solid = np.ones((ny, nx), bool); solid[y1:y2, bx:] = False
    idx = -np.ones_like(solid, int); idx[solid] = np.arange(solid.sum()); R, C, V = [], [], []; B = np.zeros(solid.sum())
    for y, x in zip(*np.where(solid)):
        m = idx[y, x]; dg = 0
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            yy, xx = y + dy, x + dx
            if xx < 0 or xx >= nx or yy >= ny: continue
            if yy < 0: G = 1 / (1 / hg / d + .5 / k); dg += G; B[m] += G * Taw; continue
            if solid[yy, xx]: R.append(m); C.append(idx[yy, xx]); V.append(-k); dg += k
            else: G = 1 / (1 / hc / d + .5 / k); dg += G; B[m] += G * Tb
        R.append(m); C.append(m); V.append(dg)
    F0 = sl.spsolve(sp.csr_matrix((V, (R, C))), B)[idx[0]]; Ts = (F0 * 2 * k / d + hg * Taw) / (2 * k / d + hg)
    return Ts.mean()


def fin(k, t, w, H, b, hg, Taw, hc, Tb):
    m = np.sqrt(2 * hc / k / b); e = np.tanh(m * H) / (m * H)
    return Taw - (Taw - Tb) / (1 / hg + t / k + (w + b) / (hc * (w + 2 * e * H))) / hg


# Six engines that have flown, all with gas generators: fuel, chamber pressure (MPa), mixture, nozzle area ratio, published vacuum specific impulse (s)
FLOWN = [("hydrogen upper stage, 1966", "Hydrogen", 5.26, 5.5, 27.5, 421), ("hydrogen upper stage, 1979", "Hydrogen", 3.7, 5.0, 83.1, 444.6), ("hydrogen core stage, 1996", "Hydrogen", 10.0, 5.3, 45.1, 431),
         ("hydrogen core stage, 2002", "Hydrogen", 11.73, 6.1, 58.2, 429), ("kerosene booster, 1963", "Kerosene", 4.8, 2.23, 8.0, 289), ("kerosene booster, 1967", "Kerosene", 7.0, 2.27, 16.0, 304)]


def flown():
    """Specific impulse of real engines, from their published pressure, mixture and nozzle. Fuel pressure is taken as 1.6 x chamber pressure."""
    for n, f, pc, of, eps, ref in FLOWN:
        gw, cs, I, *_ = en.streams(f, pc * 1e6, of, 1.0, eps); c = en.ETA_C * en.ETA_N * I(eps); mf, mo = 1 / (1 + of), of / (1 + of)
        g = (mf * 1.6 * pc * 1e6 / en.RHO[f] + mo * en.INJ * pc * 1e6 / en.RHO["O2"]) / en.ETA_P / en.turbine_work(f)
        add("flown engine specific impulse", n, "s", ref, (c + g * en.GG[f][2] * en.G0) / (1 + g) / en.G0)


def ribs():
    for n, *a in (("copper", 370, .89e-3, 1.0e-3, 2.5e-3, 1.1e-3, 3e4, 1.5e5), ("copper, deep channels", 370, .89e-3, .5e-3, 2.5e-3, .56e-3, 3e4, 1.5e5), ("nickel alloy", 19, .7e-3, .8e-3, 2.4e-3, .8e-3, 2e4, 1e5), ("copper, kerosene", 340, .8e-3, .8e-3, 3e-3, .8e-3, 1.5e4, 6e4)):
        *g, hg, hc = a; add("rib model against 2-D conduction", n, "K", round(fd(*g, hg, 3400, hc, 150), 1), fin(*g, hg, 3400, hc, 150))


if __name__ == "__main__":
    for f in (combustion, flown, kerosene, zoning, hydrogen, ribs): f()
    d = pd.DataFrame(ROWS); (ROOT / "results").mkdir(exist_ok=True); d.to_csv(ROOT / "results" / "validation.csv", index=False)
    print(d.to_string()); k = d[d.group == "kerosene throat heat flux"]; r = k.reference / k.model
    print("kerosene measured/model mean %.3f sd %.3f" % (r.mean(), r.std(ddof=1)))

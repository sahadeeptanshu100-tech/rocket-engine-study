"""Whole engine and stage: performance, pump power, cooling limits and payload.

Reference problem: a 100 kN vacuum engine with a gas-generator cycle and a 1.0 m nozzle exit, on a 20 t stage that
must add 4,500 m/s. Everything but the propellant, wall alloy and design variables is held fixed.
"""
import numpy as np
from numba import njit
from scipy.optimize import differential_evolution
from . import thermal as th
from .gas import EPS
from .materials import pack, T as TM

G0 = 9.80665
THRUST, D_EXIT, M0, DV = 100e3, 1.0, 20e3, 4500.0
ETA_C, ETA_N, ETA_P, ETA_T = 0.98, 0.97, 0.65, 0.55
INJ = 1.2                                   # coolant leaves, and oxidiser arrives, at 1.2 x chamber pressure
Y_OUT = 0.19                                # share of the flow in the outer injector ring (Masters 1988)
# calibration: gas-side and coolant-side factors
FG = {"Hydrogen": 0.885, "Methane": 1.0, "Kerosene": 1.0, "Ethanol": 1.0}
FC = {"Hydrogen": 1.53, "Methane": 1.0, "Kerosene": 1.0, "Ethanol": 1.0}
RHO = {"Hydrogen": 70.8, "Methane": 422.0, "Kerosene": 806.0, "Ethanol": 789.0, "O2": 1141.0}
TANK = {"Hydrogen": 9.1, "Methane": 12.2, "Kerosene": 12.2, "Ethanol": 12.2, "O2": 12.2}     # kg per m3 of tank
# gas-generator turbine at 900 K, pressure ratio 20: heat capacity, exponent, exhaust specific impulse (typical values)
GG = {"Hydrogen": (8200.0, 1.36, 260.0), "Methane": (3600.0, 1.16, 160.0), "Kerosene": (2650.0, 1.11, 130.0), "Ethanol": (2650.0, 1.12, 130.0)}
DRY = 900.0                                 # engine, structure and avionics, kg

P_FLOOR = {"Hydrogen": 3e6, "Methane": 5.6e6, "Kerosene": 3e6, "Ethanol": 7.5e6}      # lowest fuel pressure in the channels (Pa): stays above the critical point where that matters

VARS = ["pc", "of", "bias", "w_t", "b_t", "h_t", "w_c", "h_c", "t"]
LO = np.array([2.5e6, 0, 0.45, 0.5e-3, 0.5e-3, 0.8e-3, 0.6e-3, 0.8e-3, 0.6e-3])
HI = np.array([30e6, 1, 1.0, 1.6e-3, 1.5e-3, 6e-3, 3.0e-3, 6e-3, 1.5e-3])
SF, AR_MAX, B_MIN = 1.5, 8.0, 0.5e-3


def bounds(fuel, fixed=None):
    lo, hi = LO.copy(), HI.copy()
    lo[1], hi[1] = th.FUELS[fuel]["of"]
    for k, v in (fixed or {}).items():
        lo[VARS.index(k)] = v; hi[VARS.index(k)] = v
    return lo, hi


def streams(fuel, pc, of, bias, eps):
    """Two unmixed streams: a fuel-rich ring next to the wall and a leaner core with the same overall mixture."""
    olo, ohi = th.FUELS[fuel]["of"]
    oo = max(of * bias, olo)
    yf, yo = 1 / (1 + of), of / (1 + of)
    f_o = Y_OUT / (1 + oo); o_o = Y_OUT - f_o
    oc = (yo - o_o) / (yf - f_o)
    go, Io = th.gas_state(fuel, oo, pc); gc, Ic = th.gas_state(fuel, min(oc, ohi), pc)
    I = lambda e, tab: np.interp(np.log(e), EPS_LOG, tab)
    cs = Y_OUT * go[1] + (1 - Y_OUT) * gc[1]
    return go, cs, (lambda e: Y_OUT * I(e, Io) + (1 - Y_OUT) * I(e, Ic)), oo, oc, oc <= ohi


EPS_LOG = np.log(EPS)


@njit(cache=True)
def _size(P, O, A, I, le, of, pc, bias, olo, ohi, eta, etac, thrust, dexit):
    """Compiled core of `streams` plus the nozzle-size iteration. Returns both gas states, c*, isp, flow, throat area, area ratio, ring and core mixture."""
    lp = np.log(P); i = 0
    while i < len(P) - 2 and np.log(pc) >= lp[i + 1]: i += 1
    v = (np.log(pc) - lp[i]) / (lp[i + 1] - lp[i])
    oo = max(of * bias, olo); yf, yo = 1 / (1 + of), of / (1 + of); f_o = Y_OUT / (1 + oo); oc = (yo - (Y_OUT - f_o)) / (yf - f_o)
    S = np.zeros((2, A.shape[2])); J = np.zeros((2, I.shape[2]))
    for n, z in enumerate((oo, min(oc, ohi))):
        j = min(max(int((z - O[0]) / (O[1] - O[0])), 0), len(O) - 2); u = (z - O[j]) / (O[1] - O[0])
        for B, out in ((A, S), (I, J)):
            for q in range(B.shape[2]): out[n, q] = (1 - u) * ((1 - v) * B[j, i, q] + v * B[j, i + 1, q]) + u * ((1 - v) * B[j + 1, i, q] + v * B[j + 1, i + 1, q])
    cs = Y_OUT * S[0, 1] + (1 - Y_OUT) * S[1, 1]; eps = 100.0; md = isp = At = 0.0
    for _ in range(4):
        l = np.log(eps); isp = eta * (Y_OUT * np.interp(l, le, J[0]) + (1 - Y_OUT) * np.interp(l, le, J[1]))
        md = thrust / isp; At = md * cs * etac / pc; eps = np.pi / 4 * dexit ** 2 / At
    return S[0], S[1], cs, isp, md, At, eps, oo, oc


def channels(x, r, rt, d):
    n_ch = max(np.floor(2 * np.pi * (rt + d["t"]) / (d["w_t"] + d["b_t"])), 20)
    pitch = 2 * np.pi * (r + d["t"]) / n_ch
    u = np.clip((r / rt - 1) / 0.45, 0, 1)
    w = np.minimum(d["w_t"] + u * (d["w_c"] - d["w_t"]), pitch - B_MIN)
    h = np.minimum(d["h_t"] + u * (d["h_c"] - d["h_t"]), AR_MAX * w)
    return n_ch, np.maximum(w, 0.3e-3), h


def turbine_work(fuel):
    """Shaft work per kg of gas-generator flow (J/kg)."""
    cp, g, _ = GG[fuel]
    return cp * 900 * ETA_T * (1 - 20 ** (-(g - 1) / g))


def limits(fuel, m, s, out, pin, ks=1.0, coke=1.0, dT=0.0):
    """Metal temperature, fuel-side temperature, channel stress and pressure, each as value / allowed."""
    q, Tg, Tc = out[0], out[1], out[2]
    E = np.interp(0.5 * (Tg + Tc), TM, m[2]); sy = ks * np.interp(0.5 * (Tg + Tc), TM, m[1])
    ratchet = E * s[0] * (Tg - Tc) / (2 * (1 - 0.33)) / (2 * sy)      # through-wall thermal stress over the elastic-shakedown range
    lim = np.array([Tg.max() / (s[1] + dT), Tc.max() / (th.COKE[fuel] * coke), SF * out[7].max(), pin / 70e6])
    return lim, dict(Twg=Tg.max(), Twc=Tc.max(), qmax=q.max(), Tb=out[3, -1], ratchet=ratchet.max(), dT_wall=(Tg - Tc).max())


def evaluate(fuel, mat, d, fg=1.0, fc=1.0, fk=1.0, ks=1.0, rough=5e-6, rsoot=0.0, coke=1.0, dT=0.0, scale=1.0, dv=DV, full=False):
    """d: dict of the design variables (SI). Returns performance, limits (value / allowed) and, if full, station profiles.

    scale multiplies thrust, stage mass and hardware mass (nozzle width by its square root); payload is reported per 20 t stage.
    """
    pc, of = d["pc"], d["of"]
    m, s = pack(mat); m = m.copy(); m[1] *= 1e6
    olo, ohi = th.FUELS[fuel]["of"]
    gw, _, cs, isp, md, At, eps, oo, oc = _size(*th.gas_table(fuel), EPS_LOG, of, pc, d["bias"], olo, ohi, ETA_C * ETA_N, ETA_C, THRUST * scale, D_EXIT * np.sqrt(scale))
    okz = oc <= ohi
    rt = np.sqrt(At / np.pi); x, r = th.contour(rt)
    n_ch, w, h = channels(x, r, rt, d)
    mf = md / (1 + of)
    igg = GG[fuel][2]; wsp = turbine_work(fuel)
    out = np.zeros((11, len(x))); N = np.full(len(x), n_ch)
    pout = max(INJ * pc, P_FLOOR[fuel])
    pox = md * of / (1 + of) * INJ * pc / RHO["O2"]
    pin = th.march(x, r, w, h, N, d["t"], gw[:6], pc, fg * FG[fuel], fc * FC[fuel], fk, ks, mf, th.T_IN[fuel], pout, rough, rsoot,
                   m, TM, *th.coolant(fuel), th.curvature(rt), 1.0, out, RHO[fuel], pox, wsp * ETA_P)
    bad = pin < 0
    if bad: pin = 90e6
    mgg = min(th.turbine_flow(mf, pin, RHO[fuel], pox, wsp * ETA_P), 0.5 * md) if wsp * ETA_P > 0.7 * pin / RHO[fuel] else 0.5 * md
    power = mgg * wsp
    isp_eff = (md * isp + mgg * igg * G0) / (md + mgg)
    mp = M0 * (1 - np.exp(-dv / isp_eff))
    tank = mp * (of / (1 + of) / RHO["O2"] * TANK["O2"] + 1 / (1 + of) / RHO[fuel] * TANK[fuel])
    payload = M0 - mp - tank - DRY
    res = dict(payload=payload, isp=isp_eff / G0, isp_chamber=isp / G0, pc=pc, eps=eps, rt=rt, md=md, mf=mf, n_ch=n_ch, dp=pin - pout, gg_share=mgg / md,
               power=power, of_out=oo, of_core=oc, bad=bad)
    if bad:
        lim = np.full(4, 3.0)
    else:
        lim, more = limits(fuel, m, s, out, pin, ks, coke, dT); res.update(more)
    lim = np.append(lim, 1.0 if okz else 1.5)
    res["lim"] = lim; res["ok"] = (not bad) and bool((lim[:4] <= 1.001).all()) and okz
    if full: res.update(x=x, r=r, w=w, h=h, out=out)
    return res


def throttled(fuel, mat, d, base, thr, of=None):
    """The same hardware at another throttle setting (chamber pressure x thr) and, if given, another mixture. base: evaluate(..., full=True)."""
    of = of or d["of"]; pc = d["pc"] * thr; rt = base["rt"]; olo, ohi = th.FUELS[fuel]["of"]
    gw, cs, I, *_ = streams(fuel, pc, of, d["bias"], base["eps"])
    md = pc * np.pi * rt ** 2 / (cs * ETA_C); isp = ETA_C * ETA_N * I(base["eps"]); mf = md / (1 + of)
    turb = turbine_work(fuel) * ETA_P; pox = md * of / (1 + of) * INJ * pc / RHO["O2"]
    m, s = pack(mat); m = m.copy(); m[1] *= 1e6; out = np.zeros((11, len(base["x"]))); pout = max(INJ * pc, P_FLOOR[fuel])
    pin = th.march(base["x"], base["r"], base["w"], base["h"], np.full(len(base["x"]), float(base["n_ch"])), d["t"], gw[:6], pc, FG[fuel], FC[fuel], 1.0, 1.0, mf, th.T_IN[fuel], pout,
                   5e-6, 0.0, m, TM, *th.coolant(fuel), th.curvature(rt), 1.0, out, RHO[fuel], pox, turb)
    if pin < 0: return dict(ok=False, lim=np.full(4, 3.0), out=out, F=md * isp, md=md, pc=pc, T0=gw[0], isp=isp / G0, dp=0.0)
    mgg = th.turbine_flow(mf, pin, RHO[fuel], pox, turb); lim, more = limits(fuel, m, s, out, pin)
    return dict(ok=bool((lim <= 1.001).all()), lim=lim, out=out, F=md * isp, md=md, pc=pc, T0=gw[0], isp=(md * isp + mgg * GG[fuel][2] * G0) / (md + mgg) / G0, dp=pin - pout, **more)


def optimise(fuel, mat, fixed=None, reusable=False, seed=0, maxiter=160, popsize=9, stress=None, throttles=(), **kw):
    """Largest payload that respects every limit. reusable adds the no-cyclic-yield limit on through-wall thermal stress.

    stress sets that limit to another multiple of the yielding point; throttles lists part-power settings the same hardware must also survive.
    """
    cap = stress or (1.0 if reusable else None)
    lo, hi = bounds(fuel, fixed)
    free = hi > lo

    def dec(z):
        v = lo.copy(); v[free] = lo[free] + z * (hi - lo)[free]
        return dict(zip(VARS, v))

    def cost(z):
        d = dec(z); e = evaluate(fuel, mat, d, full=bool(throttles), **kw)
        over = np.maximum(e["lim"] - 1, 0).sum()
        if cap: over += max(e.get("ratchet", 3.0 * cap) / cap - 1, 0)
        for f in throttles: over += 0 if e["bad"] else np.maximum(throttled(fuel, mat, d, e, f)["lim"] - 1, 0).sum()
        return -e["payload"] + 2e4 * over + (500 if over > 1e-3 else 0)
    s = differential_evolution(cost, [(0, 1)] * int(free.sum()), seed=seed, popsize=popsize, maxiter=maxiter, tol=1e-6, polish=False, init="sobol")
    d = dec(s.x)
    e = evaluate(fuel, mat, d, full=bool(throttles), **kw)
    if cap: e["ok"] = e["ok"] and e.get("ratchet", 3 * cap) / cap <= 1.001
    for f in throttles: e["ok"] = e["ok"] and throttled(fuel, mat, d, e, f)["ok"]
    e["design"] = d
    return e

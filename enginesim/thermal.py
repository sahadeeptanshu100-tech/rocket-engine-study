"""Regeneratively cooled thrust chamber: gas side, wall with cooling ribs, coolant, stress.

Quasi-one-dimensional: a coolant march from the nozzle end to the injector, with the wall heat balance solved
at each station. Compiled with numba so that thousands of designs can be searched.
"""
import pathlib
import numpy as np
from numba import njit
from .gas import TABLE, FUELS
from .materials import T as TM

HERE = pathlib.Path(__file__).resolve().parent
COOL = HERE.parent / "data" / "coolant_tables.npz"
FLUID = {"Hydrogen": ("ParaHydrogen", 25.0, 1100.0), "Methane": ("Methane", 112.0, 900.0),
         "Kerosene": ("n-Dodecane", 290.0, 780.0), "Ethanol": ("Ethanol", 290.0, 640.0)}
T_IN = {"Hydrogen": 30.0, "Methane": 120.0, "Kerosene": 298.0, "Ethanol": 298.0}
# Coolant-side wall limit (K): deposits or decomposition. Hydrogen has none below the metal limits.
COKE = {"Hydrogen": 2000.0, "Methane": 970.0, "Kerosene": 590.0, "Ethanol": 590.0}

# Contour of the NASA 89 kN cooled chamber (Wadel 1998): axial position from throat (in) and channel pitch x 100 / 2 pi - wall (in).
_X = np.array([3.208, 2.872, 2.009, 1.719, 1.464, 1.347, 1.135, 1.038, .947, .778, .701, .452, .25, .1, 0, -.1, -.274, -.506, -.906, -1.306,
               -1.706, -1.906, -2.106, -2.306, -2.506, -2.906, -3.106, -3.306, -3.506, -3.706, -3.906, -4.106, -4.506, -5.506, -5.906, -6.106,
               -6.506, -7.572, -8.35, -9.0, -9.375])
_P = np.array([.212, .199, .164, .152, .140, .135, .125, .121, .117, .109, .105, .093, .087, .084, .084, .084, .086, .088, .094, .099, .105,
               .107, .110, .113, .115, .121, .123, .126, .129, .131, .133, .135, .139, .147, .149, .150, .151, .153, .153, .153, .153])
TWALL_REF = 0.035 * 0.0254
R_REF = _P * 100 / (2 * np.pi) - 0.035
RT_REF = 1.30


def _smooth_curvature():
    """Wall curvature (1/in) from a smoothing fit: the table is rounded, so differencing it directly would amplify the rounding."""
    from scipy.interpolate import UnivariateSpline
    x = _X[::-1]; f = UnivariateSpline(x, np.maximum(R_REF, RT_REF)[::-1], k=5, s=1e-4 * len(x))
    k = f(x, 2) / (1 + f(x, 1) ** 2) ** 1.5
    k[[0, 1, -2, -1]] = 0
    return k[::-1].copy()


KAP_REF = _smooth_curvature()


def curvature(rt):
    """Wall curvature (1/m) at the stations of `contour`, for a chamber of throat radius rt."""
    return KAP_REF * RT_REF / rt


def contour(rt):
    """Axial positions and radii (m), from nozzle end of the cooled jacket to the injector, scaled to throat radius rt."""
    s = rt / RT_REF
    r = np.maximum(R_REF, RT_REF)
    return _X * s, r * s


def build_coolants(path=COOL, nT=220, nP=60, nH=320):
    from CoolProp.CoolProp import AbstractState
    import CoolProp as CP
    d = {}
    for f, (name, lo, hi) in FLUID.items():
        st = AbstractState("HEOS", name)
        P = np.linspace(2.5e6 if f != "Ethanol" else 6.5e6, 90e6, nP)
        Tg = np.linspace(lo, hi, nT)
        A = np.full((nP, nT, 5), np.nan)     # rho, cp, mu, k, h
        for i, p in enumerate(P):
            for j, t in enumerate(Tg):
                try:
                    st.update(CP.PT_INPUTS, p, t)
                    A[i, j] = st.rhomass(), st.cpmass(), st.viscosity(), st.conductivity(), st.hmass()
                except Exception:
                    pass
            for q in range(5):
                c = A[i, :, q]; ok = np.isfinite(c)
                A[i, :, q] = np.interp(Tg, Tg[ok], c[ok])
        H = np.linspace(A[:, 0, 4].min(), A[:, -1, 4].max(), nH)
        TH = np.array([np.interp(H, A[i, :, 4], Tg) for i in range(nP)])
        d.update({f + "_P": P, f + "_T": Tg, f + "_A": A, f + "_H": H, f + "_TH": TH})
    path.parent.mkdir(exist_ok=True, parents=True)
    np.savez_compressed(path, **d)


_cache = {}


def coolant(f):
    if f not in _cache:
        if not COOL.exists(): build_coolants()
        z = np.load(COOL)
        _cache[f] = tuple(np.ascontiguousarray(z[f + s]) for s in ("_P", "_T", "_A", "_H", "_TH"))
    return _cache[f]


@njit(cache=True)
def _props(T, p, P, Tg, A, out):
    i = min(max((p - P[0]) / (P[1] - P[0]), 0), len(P) - 1.001); j = min(max((T - Tg[0]) / (Tg[1] - Tg[0]), 0), len(Tg) - 1.001)
    a = int(i); b = int(j); u = i - a; v = j - b
    for q in range(5):
        out[q] = (1 - u) * ((1 - v) * A[a, b, q] + v * A[a, b + 1, q]) + u * ((1 - v) * A[a + 1, b, q] + v * A[a + 1, b + 1, q])


@njit(cache=True)
def _temp(h, p, P, H, TH):
    i = min(max((p - P[0]) / (P[1] - P[0]), 0), len(P) - 1.001); j = min(max((h - H[0]) / (H[1] - H[0]), 0), len(H) - 1.001)
    a = int(i); b = int(j); u = i - a; v = j - b
    return (1 - u) * ((1 - v) * TH[a, b] + v * TH[a, b + 1]) + u * ((1 - v) * TH[a + 1, b] + v * TH[a + 1, b + 1])


@njit(cache=True)
def _mach(ar, g, sup):
    lo, hi = (1.0, 8.0) if sup else (1e-4, 1.0)
    for _ in range(50):
        m = 0.5 * (lo + hi)
        a = (2 / (g + 1) * (1 + (g - 1) / 2 * m * m)) ** ((g + 1) / (2 * (g - 1))) / m
        if (a < ar) == sup: lo = m
        else: hi = m
    return 0.5 * (lo + hi)


GG_FUEL = 0.7      # fuel share of the gas-generator flow


@njit(cache=True)
def turbine_flow(mf, pin, rhoF, pox, turb):
    """Gas-generator flow whose work drives both pumps, including the pumping of its own fuel."""
    return (mf * pin / rhoF + pox) / (turb - GG_FUEL * pin / rhoF)


@njit(cache=True)
def march(x, r, w, H, N, t, gasv, pc, fg, fc, fk, ks, mdot, Tin, pout, rough, Rsoot, mat, TMt, P, Tg, A, HH, TH, kap, Taw_f, out, rhoF=1.0, pox=0.0, turb=0.0):
    """Counterflow coolant march. mdot is the fuel burned in the chamber; the fuel that feeds the turbine cools the wall first,
    so it is added here from the pump power balance (turb = turbine work x pump efficiency; 0 switches this off). gasv = T0, cstar, gamma, mu, cp, Pr. Returns inlet pressure needed so that the coolant leaves at pout.

    out rows: q, Twg, Twc, Tb, p, hg, hc, sigma_p/yield, strain, M, velocity
    """
    T0, cstar, g, mu, cp, Pr = gasv
    n = len(x); rt = r.min(); Dt = 2 * rt; it = int(np.argmin(np.abs(x)))
    h0 = 0.026 * fg / Dt ** 0.2 * (mu ** 0.2 * cp / Pr ** 0.6) * (pc / cstar) ** 0.8
    # throat radius of curvature from the contour
    pr = np.zeros(5); pf = np.zeros(5)
    pin = pout * 1.3; mf = mdot
    hot = np.full(n, 600.0); cold = np.full(n, -1.0)
    Ms = np.empty(n)
    for i in range(n):
        ar = (r[i] / rt) ** 2
        Ms[i] = 1.0 if ar < 1.0005 else _mach(ar, g, x[i] > 0)
    for outer in range(25):
        if turb > 0: mdot = mf + GG_FUEL * turbine_flow(mf, pin, rhoF, pox, turb)
        p = pin
        _props(Tin, p, P, Tg, A, pr); h = pr[4]; q0 = 0.0; rho0 = 0.0; A0 = 1.0; g0 = 0.0; ok = True
        for i in range(n):
            Ac = N[i] * w[i] * H[i]; Dh = 2 * w[i] * H[i] / (w[i] + H[i]); G = mdot / Ac
            ds = 0.0 if i == 0 else np.hypot(x[i] - x[i - 1], r[i] - r[i - 1])
            if i > 0: h += q0 * 2 * np.pi * 0.5 * (r[i] + r[i - 1]) * ds / mdot
            Tb = _temp(h, p, P, HH, TH); _props(Tb, p, P, Tg, A, pr)
            rho, cb, mb, kb = pr[0], pr[1], pr[2], pr[3]
            Re = G * Dh / mb
            f = (-1.8 * np.log10((rough / Dh / 3.7) ** 1.11 + 6.9 / Re)) ** -2
            fs = (-1.8 * np.log10(6.9 / Re)) ** -2
            if i > 0: p -= 0.5 * (f * G * G / (Dh * 2 * rho) + g0) * ds + 0.5 * (G + mdot / A0) * (G / rho - mdot / A0 / rho0)
            rho0 = rho; A0 = Ac; g0 = f * G * G / (Dh * 2 * rho)
            if p < 2.6e6 or G / rho > 900: ok = False; break
            ar = (r[i] / rt) ** 2
            M = Ms[i]
            c = 1 + (g - 1) / 2 * M * M
            Taw = T0 * Taw_f * (1 + Pr ** (1 / 3) * (c - 1)) / c
            # local curvature of the heated wall: enhances cooling near the throat, reduces it at the start of convergence
            cur = 1.0
            arg = Re * (Dh / 4 * abs(kap[i])) ** 2
            if arg > 1: cur = arg ** (0.05 if kap[i] > 0 else -0.05)
            b = 2 * np.pi * (r[i] + t) / N[i] - w[i]
            pitch = 2 * np.pi * r[i] / N[i]
            Twg = hot[i]; Twc = cold[i] if cold[i] > 0 else Tb + 0.7 * (Twg - Tb); q = 0.0; hg = 0.0; hc = 0.0
            for _ in range(60):
                sig = (0.5 * Twg / T0 * c + 0.5) ** -0.68 * c ** -0.12
                hg = h0 * (1 / ar) ** 0.9 * sig
                hgo = hg / (1 + hg * Rsoot)
                Tf = 0.5 * (Tb + Twc); _props(Tf, p, P, Tg, A, pf)
                Prf = pf[2] * pf[1] / pf[3]
                Ref = G / rho * pf[0] * Dh / pf[2]
                hc = fc * 0.023 * Ref ** 0.8 * Prf ** 0.4 * pf[3] / Dh * cur * (f / fs) ** min(1.0, 0.68 * Prf ** 0.215)
                Tm = 0.5 * (Twg + Twc)
                km = fk * np.interp(Tm, TMt, mat[0]); kr = fk * np.interp(0.5 * (Twc + Tb), TMt, mat[0])
                m_ = np.sqrt(2 * hc / (kr * b)); eta = np.tanh(m_ * H[i]) / (m_ * H[i])
                Rc = pitch / (hc * (w[i] + 2 * eta * H[i])); Rw = t / km
                qn = (Taw - Tb) / (1 / hgo + Rw + Rc)
                Tn = Tb + qn * (Rw + Rc); Tc = Tb + qn * Rc
                e = abs(Tn - Twg) + abs(Tc - Twc)
                Twg += 0.85 * (Tn - Twg); Twc += 0.85 * (Tc - Twc); q = qn
                if e < 0.3: break
            hot[i] = Twg; cold[i] = Twc; q0 = q
            pg = pc * c ** (-g / (g - 1))
            sy = ks * np.interp(0.5 * (Twg + Twc), TMt, mat[1])
            out[0, i] = q; out[1, i] = Twg; out[2, i] = Twc; out[3, i] = Tb; out[4, i] = p; out[5, i] = hg; out[6, i] = hc
            out[7, i] = 0.5 * max(p - pg, 0) * (w[i] / t) ** 2 / sy
            out[8, i] = Twg - Tb; out[9, i] = M; out[10, i] = G / rho
        if not ok:
            pin *= 1.4
            if pin > 88e6: return -2.0
            continue
        miss = pout - p
        if abs(miss) < 0.002 * pout and outer > 0: return pin
        pin += miss
        if pin > 88e6: return -2.0
    return -3.0


_gas = {}


def gas_table(fuel):
    if fuel not in _gas:
        if not TABLE.exists():
            from .gas import build
            build()
        z = np.load(TABLE); _gas[fuel] = tuple(np.ascontiguousarray(z[k], dtype=float) for k in ("pc", fuel + "_of", fuel + "_A", fuel + "_I"))
    return _gas[fuel]


def gas_state(fuel, of, pc):
    """Bilinear lookup: T0, c*, gamma, mu, cp, Pr, W and vacuum specific impulse (m/s) at the tabulated area ratios."""
    P, O, A, I = gas_table(fuel)
    lp = np.log(P); i = np.clip(np.searchsorted(lp, np.log(pc)) - 1, 0, len(P) - 2); v = (np.log(pc) - lp[i]) / (lp[i + 1] - lp[i])
    j = np.clip(int((of - O[0]) / (O[1] - O[0])), 0, len(O) - 2); u = (of - O[j]) / (O[1] - O[0])
    f = lambda B: (1 - u) * ((1 - v) * B[j, i] + v * B[j, i + 1]) + u * ((1 - v) * B[j + 1, i] + v * B[j + 1, i + 1])
    return f(A), f(I)

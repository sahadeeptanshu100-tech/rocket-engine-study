"""Combustion gas: chemical-equilibrium chamber state, shifting expansion and transport properties.

Thermodynamics come from the NASA polynomials shipped with Cantera (nasa_gas.yaml). Viscosity and
conductivity use mixture-averaged transport from the GRI 3.0 species set.
"""
import pathlib
import numpy as np

R = 8314.462618
HERE = pathlib.Path(__file__).resolve().parent
TABLE = HERE.parent / "data" / "gas_tables.npz"

# Liquid reactants at storage conditions: atoms per formula unit, molar mass, enthalpy (J/kmol), as listed in the NASA CEA library.
O2L = dict(atoms={"O": 2}, W=31.9988, h=-12.979e6)
FUELS = {
    "Hydrogen": dict(atoms={"H": 2}, W=2.01588, h=-9.012e6, of=(3.0, 8.0)),
    "Methane": dict(atoms={"C": 1, "H": 4}, W=16.0425, h=-89.233e6, of=(2.0, 4.2)),
    "Kerosene": dict(atoms={"C": 1, "H": 1.95}, W=13.9762, h=-24.717e6, of=(1.2, 3.4)),
    "Ethanol": dict(atoms={"C": 2, "H": 6, "O": 1}, W=46.0684, h=-277.51e6, of=(0.8, 2.4)),
}
EPS = np.array([1.5, 2.5, 4, 7, 12, 20, 35, 60, 100, 160, 250, 400, 600, 900.0])
SPECIES = ["H", "H2", "O", "O2", "OH", "H2O", "HO2", "H2O2", "CO", "CO2", "HCO", "CH4", "CH3", "CH2O", "C2H2,acetylene", "C2H4"]


def _phases():
    import cantera as ct
    allsp = {s.name: s for s in ct.Species.list_from_file("nasa_gas.yaml")}
    names = [s for s in SPECIES if s in allsp]
    gas = ct.Solution(thermo="ideal-gas", species=[allsp[s] for s in names])
    tr = ct.Solution("gri30.yaml", transport_model="mixture-averaged")
    return gas, tr


def reactants(fuel, of):
    f = FUELS[fuel]
    y = {}
    for s, frac in ((f, 1 / (1 + of)), (O2L, of / (1 + of))):
        for e, n in s["atoms"].items():
            y[e] = y.get(e, 0) + frac / s["W"] * n
    return y, (f["h"] / f["W"] + of * O2L["h"] / O2L["W"]) / (1 + of)


def burn(fuel, of, pc, phases=None, eps=EPS, pratio=()):
    """Equilibrium chamber, throat and exit states. pc in Pa. Returns a dict in SI units."""
    gas, tr = phases or _phases()
    el, h0 = reactants(fuel, of)
    x = {"H2": el.get("H", 0) * 0.3, "H": el.get("H", 0) * 0.4, "O": 0, "CO": el.get("C", 0)}
    x["O"] = el["O"] - el.get("C", 0)
    if x["O"] < 0:
        x["CO"] = el["O"]; x["O"] = 0; x["CH4"] = el["C"] - el["O"]; x["H"] -= 4 * x["CH4"]
        if x["H"] < 0: x["H2"] += x["H"] / 2; x["H"] = 0
    gas.TPX = 3000, pc, x
    gas.equilibrate("TP")
    gas.HP = h0, pc
    gas.equilibrate("HP", rtol=1e-10)
    s0, T0, W0, X0 = gas.s, gas.T, gas.mean_molecular_weight, gas.X.copy()

    def state(p):
        gas.SP = s0, p
        gas.equilibrate("SP", rtol=1e-10)
        return np.sqrt(max(2 * (h0 - gas.h), 0)), gas.density, gas.T

    lo, hi = 0.50 * pc, 0.62 * pc            # throat: maximum mass flux
    g = (np.sqrt(5) - 1) / 2
    a, b = hi - g * (hi - lo), lo + g * (hi - lo)
    F = lambda p: np.prod(state(p)[:2])
    fa, fb = F(a), F(b)
    while hi - lo > 1e-6 * pc:
        if fa > fb: hi, b, fb = b, a, fa; a = hi - g * (hi - lo); fa = F(a)
        else: lo, a, fa = a, b, fb; b = lo + g * (hi - lo); fb = F(b)
    pt = (lo + hi) / 2
    ut, rt, Tt = state(pt)
    Gt = ut * rt
    gam = np.log(pt / pc)                       # isentropic exponent that reproduces the throat pressure ratio
    from scipy.optimize import brentq
    gamma = brentq(lambda k: k / (k - 1) * np.log(2 / (k + 1)) - gam, 1.02, 1.66)
    out = dict(T0=T0, W=W0, Tt=Tt, pt=pt, cstar=pc / Gt, gamma=gamma, h0=h0)
    out["exit"] = {pr: state(pc / pr) for pr in pratio}
    ivac = []
    lp = np.linspace(np.log(pt * 0.9), np.log(pc * 4e-6), 40)
    e_, i_ = [], []
    for p in np.exp(lp):
        try: u, r, T = state(p)
        except Exception: break
        e_.append(Gt / (u * r)); i_.append(u + p / (u * r))
        if e_[-1] > eps[-1] * 1.1: break
    ivac = np.interp(np.log(eps), np.log(e_), i_)
    # transport at the chamber state, frozen composition of the major species
    X = {n.split(",")[0]: v for n, v in zip(gas.species_names, X0) if n.split(",")[0] in tr.species_names and v > 1e-9}
    tr.TPX = T0, pc, X
    out.update(mu=tr.viscosity, k=tr.thermal_conductivity, cp=tr.cp_mass, ivac=ivac)
    out["Pr"] = out["mu"] * out["cp"] / out["k"]
    return out


def build(path=TABLE, n_of=15, pcs=(2e6, 4e6, 7e6, 11e6, 16e6, 22e6, 30e6)):
    ph = _phases()
    d = dict(pc=np.array(pcs), eps=EPS)
    keys = ["T0", "cstar", "gamma", "mu", "cp", "Pr", "W"]
    for f, info in FUELS.items():
        ofs = np.linspace(*info["of"], n_of)
        A = np.zeros((n_of, len(pcs), len(keys))); I = np.zeros((n_of, len(pcs), len(EPS)))
        for i, of in enumerate(ofs):
            for j, pc in enumerate(pcs):
                r = burn(f, of, pc, ph)
                A[i, j] = [r[k] for k in keys]; I[i, j] = r["ivac"]
        d[f + "_of"], d[f + "_A"], d[f + "_I"] = ofs, A, I
    path.parent.mkdir(exist_ok=True, parents=True)
    np.savez_compressed(path, **d)
    return path

"""Every experiment in the paper. Usage: python scripts/run_all.py [stage ...]; no argument runs them all (about 90 min on 2 cores)."""
import json, pathlib, sys, time
from multiprocessing import get_context
import numpy as np, pandas as pd
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from enginesim import engine as en, thermal as th
from enginesim.materials import MATERIALS
RES = ROOT / "results"; RES.mkdir(exist_ok=True)
FUELS, ALLOYS = list(th.FUELS), list(MATERIALS)
KEEP = ["ok", "payload", "isp", "isp_chamber", "pc", "eps", "rt", "md", "mf", "n_ch", "dp", "gg_share", "of_out", "of_core", "Twg", "Twc", "Tb", "qmax", "ratchet", "dT_wall"]


def job(a):
    tag, fuel, alloy, kw = a
    fixed = kw.pop("fixed", None); ar = kw.pop("ar", None); it = kw.pop("maxiter", 130)
    if ar: en.AR_MAX = ar
    try: e = en.optimise(fuel, alloy, fixed=fixed, maxiter=it, **kw)
    finally: en.AR_MAX = 8.0
    r = dict(tag=tag, fuel=fuel, alloy=alloy, **{k: v for k, v in kw.items()}, **{k: e.get(k, np.nan) for k in KEEP}, **{"x_" + k: v for k, v in e["design"].items()})
    names = ["wall temperature", "coolant-side wall", "stress", "coolant pressure"]
    r["active"] = "; ".join(n for n, v in zip(names, e["lim"][:4]) if v > 0.985) or "none (pump power)"
    return r


def pool(name, jobs):
    t = time.time()
    with get_context("fork").Pool(2) as p: rows = p.map(job, jobs, chunksize=1)
    pd.DataFrame(rows).to_csv(RES / f"{name}.csv", index=False, float_format="%.7g"); print(name, len(jobs), "searches", round(time.time() - t), "s", flush=True)


def main():
    pool("main", [("main", f, a, dict(seed=s)) for f in FUELS for a in ALLOYS for s in (0, 1)])


def reusable():
    pool("reusable", [("reusable", f, a, dict(seed=s, reusable=True)) for f in FUELS for a in ALLOYS for s in (0, 1)])


def softened():
    """Reusable engines again with half the yield strength, as after a hot brazing cycle that undoes the hardening."""
    pool("softened", [("softened", f, a, dict(seed=s, reusable=True, ks=0.5)) for f in FUELS for a in ("Cu-Cr-Zr", "Cu-4Cr-2Nb") for s in (0, 1)])


def heatflux():
    pool("heatflux", [("heatflux", f, a, dict(seed=s, fg=g)) for f in FUELS for a in ALLOYS for g in (0.75, 1.3) for s in (0, 1)])


def levers():
    J = []
    for f in FUELS:
        for a in ("Cu-Cr-Zr", "Cu-4Cr-2Nb"):
            J += [("no wall-zone bias", f, a, dict(seed=0, fixed=dict(bias=1.0))), ("shallow channels", f, a, dict(seed=0, ar=2.0)),
                  ("rough channels", f, a, dict(seed=0, rough=20e-6))]
    pool("levers", J)


def mixture():
    J = []
    for f in FUELS:
        lo, hi = th.FUELS[f]["of"]
        for of in np.linspace(lo + 0.12 * (hi - lo), hi - 0.06 * (hi - lo), 8): J.append(("mixture", f, "Cu-4Cr-2Nb", dict(seed=0, fixed=dict(of=float(of)), maxiter=80)))
    pool("mixture", J)


def coke():
    pool("coke", [("coke", f, a, dict(seed=s, coke=c)) for f in ("Kerosene", "Ethanol") for a in ("Pure copper, soft", "Cu-Cr-Zr", "Cu-4Cr-2Nb", "Nickel superalloy") for c in (0.9, 1.2) for s in (0, 1)])


def exchange():
    """What a better alloy is worth: change one property of Cu-4Cr-2Nb at a time and re-optimise."""
    J = [("exchange", f, "Cu-4Cr-2Nb", dict(seed=s, **k)) for f in FUELS for k in [dict(fk=v) for v in (.5, .75, 1.25, 1.5, 2.0)] + [dict(ks=v) for v in (.5, 1.5)] + [dict(dT=float(v)) for v in (-200, -100, 100, 200)] for s in (0, 1)]
    pool("exchange", J)


def size():
    """Does the metal ranking hold for engines a tenth and ten times the size?"""
    pool("size", [("size", f, a, dict(seed=s, scale=c)) for f in FUELS for a in ("Pure copper, soft", "Cu-Cr-Zr", "Cu-4Cr-2Nb", "Nickel superalloy") for c in (0.1, 10.0) for s in (0, 1)])


def mission():
    pool("mission", [("mission", f, a, dict(seed=0, dv=v)) for f in FUELS for a in ("Pure copper, soft", "Cu-Cr-Zr", "Cu-4Cr-2Nb") for v in (3000.0, 6000.0)])


def life():
    """Between single use and no yielding at all: let the thermal stress reach a multiple of the point where repeated yielding starts."""
    pool("life", [("life", f, a, dict(seed=0, stress=v)) for f in FUELS for a in ("Pure copper, soft", "Cu-Ag-Zr", "Cu-4Cr-2Nb") for v in (1.5, 2.0, 3.0)])


def throttle():
    """Engines that must also survive 70% and 40% power on the same hardware."""
    pool("throttle", [("throttle", f, a, dict(seed=s, throttles=(0.7, 0.4))) for f in FUELS for a in ("Pure copper, soft", "Cu-Cr-Zr", "Cu-4Cr-2Nb") for s in (0, 1)])
    B, rows = best_designs(), []
    for (f, a), d in B.items():
        b = en.evaluate(f, a, d, full=True)
        for t in np.arange(0.3, 1.001, 0.05):
            o = en.throttled(f, a, d, b, t); rows.append(dict(fuel=f, alloy=a, throttle=round(t, 2), ok=o["ok"], Twg=o.get("Twg"), Twc=o.get("Twc"), Tb=o.get("Tb"), limit=MATERIALS[a]["Tmax"], worst=o["lim"].max()))
    pd.DataFrame(rows).to_csv(RES / "throttle_curves.csv", index=False, float_format="%.6g")


def margin(n=1500):
    """Design for more heat than expected, then apply random errors: what does reliability cost?"""
    A = ("Cu-Cr-Zr", "Cu-4Cr-2Nb"); pool("margin_designs", [("margin", f, a, dict(seed=0, fg=g)) for f in FUELS for a in A for g in (1.15, 1.3, 1.5, 1.75, 2.0)])
    d = pd.read_csv(RES / "margin_designs.csv"); B = best_designs(); U = draws(n, np.random.default_rng(5)); rows = []
    J = [(f, a, 1.0, B[f, a]) for f in FUELS for a in A] + [(r.fuel, r.alloy, r.fg, {k: getattr(r, "x_" + k) for k in en.VARS}) for r in d.itertuples()]
    for f, a, g, x in J:
        rows.append(dict(fuel=f, alloy=a, design_heat=g, payload=en.evaluate(f, a, x)["payload"], p_ok=np.mean([en.evaluate(f, a, x, **{k: v[i] for k, v in U.items()})["ok"] for i in range(n)])))
    pd.DataFrame(rows).to_csv(RES / "margin.csv", index=False, float_format="%.6g"); print("margin done", flush=True)


def best_designs():
    d = pd.read_csv(RES / "main.csv"); d = d[d.ok].sort_values("payload", ascending=False).drop_duplicates(["fuel", "alloy"])
    return {(r.fuel, r.alloy): {k: getattr(r, "x_" + k) for k in en.VARS} for r in d.itertuples()}


def swap():
    """Conventional material comparison: keep one alloy's channels and pressure, change only the alloy; then retune pressure alone."""
    B = best_designs(); rows = []
    for f in FUELS:
        d0 = dict(B[f, "Cu-Cr-Zr"])
        for a in ALLOYS:
            e = en.evaluate(f, a, d0)
            pcs = np.linspace(2.5e6, 30e6, 180); ok = []
            for pc in pcs:
                g = en.evaluate(f, a, {**d0, "pc": pc})
                if g["ok"]: ok.append((g["payload"], pc))
            b = max(ok) if ok else (np.nan, np.nan)
            rows.append(dict(fuel=f, alloy=a, Twg=e.get("Twg"), Twc=e.get("Twc"), limit=MATERIALS[a]["Tmax"], q=e.get("qmax"), dp=e["dp"], ok=e["ok"], payload_retuned=b[0], pc_retuned=b[1]))
    pd.DataFrame(rows).to_csv(RES / "swap.csv", index=False); print("swap done", flush=True)


def draws(n, rng):
    z = lambda s: np.exp(rng.normal(0, s, n))
    return dict(fg=z(0.20), fc=z(0.20), fk=z(0.05), ks=z(0.10), rough=5e-6 * z(0.5), coke=z(0.05))


def uncertainty(n=1500):
    """Fly each optimised design through random errors in the inputs: how often does it break a limit?"""
    B = best_designs(); rng = np.random.default_rng(3); U = draws(n, rng); rows = []; S = []
    for (f, a), d in B.items():
        R = [en.evaluate(f, a, d, **{k: v[i] for k, v in U.items()}) for i in range(n)]
        ok = np.array([r["ok"] for r in R]); T = np.array([r.get("Twg", np.nan) for r in R])
        rows.append(dict(fuel=f, alloy=a, p_ok=ok.mean(), Twg_p5=np.nanpercentile(T, 5), Twg_p50=np.nanpercentile(T, 50), Twg_p95=np.nanpercentile(T, 95), limit=MATERIALS[a]["Tmax"]))
        lt = np.log(T); good = np.isfinite(lt); X = np.column_stack([np.log(v)[good] for v in U.values()]); X = (X - X.mean(0)) / X.std(0)
        c = np.linalg.lstsq(np.column_stack([np.ones(good.sum()), X]), T[good], rcond=None)[0][1:]
        S.append(dict(fuel=f, alloy=a, **dict(zip(U, c)), sd=T[good].std()))
    pd.DataFrame(rows).to_csv(RES / "uncertainty.csv", index=False); pd.DataFrame(S).to_csv(RES / "uncertainty_sources.csv", index=False); print("uncertainty done", flush=True)


def profiles():
    B = best_designs(); out = {}
    for (f, a), d in B.items():
        e = en.evaluate(f, a, d, full=True); o = e["out"]
        out[f"{f}|{a}"] = dict(design=d, **{k: [float(f"{z:.5g}") for z in v] for k, v in dict(x=e["x"], r=e["r"], q=o[0], Twg=o[1], Twc=o[2], Tb=o[3], p=o[4], v=o[10]).items()},
                               payload=e["payload"], isp=e["isp"], pc=e["pc"], eps=e["eps"], md=e["md"], dp=e["dp"])
    (RES / "profiles.json").write_text(json.dumps(out)); print("profiles done", flush=True)


STAGES = dict(main=main, swap=swap, profiles=profiles, reusable=reusable, softened=softened, heatflux=heatflux, levers=levers, mixture=mixture, coke=coke, uncertainty=uncertainty, exchange=exchange,
              size=size, mission=mission, life=life, throttle=throttle, margin=margin)
if __name__ == "__main__":
    [(th.coolant(f), th.gas_table(f)) for f in FUELS]          # builds the property tables on the first run
    for s in (sys.argv[1:] or STAGES): STAGES[s]()

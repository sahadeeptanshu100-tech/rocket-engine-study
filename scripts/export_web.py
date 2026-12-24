"""Fixed-hardware maps for the interactive page: each optimised engine run at other throttle settings and mixture ratios."""
import json, pathlib, sys
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
from enginesim import engine as en, thermal as th
from enginesim.materials import MATERIALS, pack, T as TM
from run_all import best_designs

THR = np.array([0.4, 0.55, 0.7, 0.85, 1.0, 1.1])
IDX = np.array([0, 1, 2, 3, 5, 8, 10, 11, 12, 14, 16, 18, 19, 21, 24, 27, 31, 33, 35, 37, 40])


def off_design(fuel, alloy, d, thr, of):
    base = en.evaluate(fuel, alloy, d, full=True)
    pc = d["pc"] * thr; rt = base["rt"]; At = np.pi * rt ** 2
    gw, cs, I, *_ = en.streams(fuel, pc, of, d["bias"], base["eps"])
    md = pc * At / (cs * en.ETA_C); isp = en.ETA_C * en.ETA_N * I(base["eps"]); mf = md / (1 + of)
    cp_, g_, igg = en.GG[fuel]; turb = cp_ * 900 * en.ETA_T * (1 - 20 ** (-(g_ - 1) / g_)) * en.ETA_P
    pox = md * of / (1 + of) * en.INJ * pc / en.RHO["O2"]
    m, s = pack(alloy); m = m.copy(); m[1] *= 1e6
    out = np.zeros((11, len(base["x"])))
    pout = max(en.INJ * pc, 7.5e6 if fuel == "Ethanol" else (5.6e6 if fuel == "Methane" else 3e6))
    pin = th.march(base["x"], base["r"], base["w"], base["h"], np.full(len(base["x"]), base["n_ch"]), d["t"], gw[:6], pc, en.FG[fuel], en.FC[fuel], 1.0, 1.0,
                   mf, th.T_IN[fuel], pout, 5e-6, 0.0, m, TM, *th.coolant(fuel), th.curvature(rt), 1.0, out, en.RHO[fuel], pox, turb)
    mgg = th.turbine_flow(mf, abs(pin), en.RHO[fuel], pox, turb)
    return dict(F=md * isp / 1e3, isp=(md * isp + mgg * igg * en.G0) / (md + mgg) / en.G0, T0=gw[0], Tg=out[1], Tc=out[2], Tb=out[3], q=out[0], dp=max(pin - pout, 0) / 1e6, ok=pin > 0, pc=pc / 1e5, md=md)


out = dict(thr=THR.tolist(), fuels={}, alloys={a: dict(limit=v["Tmax"]) for a, v in MATERIALS.items()}, coke=th.COKE, engines={})
B = best_designs()
for f in th.FUELS:
    ofs0 = np.linspace(th.FUELS[f]["of"][0] + 0.15, th.FUELS[f]["of"][1] - 0.1, 7)
    out["fuels"][f] = dict(Tin=th.T_IN[f])
    for a in MATERIALS:
        d = B[f, a]; ofs = np.sort(np.append(ofs0, d["of"])); e = en.evaluate(f, a, d, full=True); S = []; P = []
        for t in THR:
            for of in ofs:
                o = off_design(f, a, d, t, of)
                S.append([round(o["F"], 1), round(o["isp"], 1), round(o["T0"]), round(o["dp"], 2), round(o["pc"], 1), round(o["md"], 2), int(o["ok"])])
                P.append([[int(round(v)) for v in o[k][IDX] / (1 if k != "q" else 1e5)] for k in ("Tg", "Tc", "Tb", "q")])
        out["engines"][f"{f}|{a}"] = dict(x=(e["x"][IDX] * 1e3).round(1).tolist(), r=(e["r"][IDX] * 1e3).round(1).tolist(), eps=round(e["eps"]), of=round(d["of"], 3), ofs=ofs.round(3).tolist(), pc=round(d["pc"] / 1e5, 1),
                                          payload=round(e["payload"]), isp=round(e["isp"], 1), S=S, P=P)
p = ROOT / "web"; p.mkdir(exist_ok=True)
(p / "engines.json").write_text(json.dumps(out, separators=(",", ":")))
print("web data", (p / "engines.json").stat().st_size // 1024, "KB")

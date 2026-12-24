"""Fixed-hardware maps for the interactive page: each optimised engine run at other throttle settings and mixture ratios."""
import json, pathlib, sys
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
from enginesim import engine as en, thermal as th
from enginesim.materials import MATERIALS
from run_all import best_designs

THR = np.array([0.4, 0.55, 0.7, 0.85, 1.0, 1.1])
IDX = np.array([0, 1, 2, 3, 5, 8, 10, 11, 12, 14, 16, 18, 19, 21, 24, 27, 31, 33, 35, 37, 40])


out = dict(thr=THR.tolist(), fuels={}, alloys={a: dict(limit=v["Tmax"]) for a, v in MATERIALS.items()}, coke=th.COKE, engines={})
B = best_designs()
for f in th.FUELS:
    ofs0 = np.linspace(th.FUELS[f]["of"][0] + 0.15, th.FUELS[f]["of"][1] - 0.1, 7)
    out["fuels"][f] = dict(Tin=th.T_IN[f])
    for a in MATERIALS:
        d = B[f, a]; ofs = np.sort(np.append(ofs0, d["of"])); e = en.evaluate(f, a, d, full=True); S = []; P = []
        for t in THR:
            for of in ofs:
                o = en.throttled(f, a, d, e, t, of); g = o["out"]
                S.append([round(o["F"] / 1e3, 1), round(o["isp"], 1), round(o["T0"]), round(o["dp"] / 1e6, 2), round(o["pc"] / 1e5, 1), round(o["md"], 2), int(g[1].max() > 0)])
                P.append([[int(round(v)) for v in g[k][IDX] / (1 if k else 1e5)] for k in (1, 2, 3, 0)])
        out["engines"][f"{f}|{a}"] = dict(x=(e["x"][IDX] * 1e3).round(1).tolist(), r=(e["r"][IDX] * 1e3).round(1).tolist(), eps=round(e["eps"]), of=round(d["of"], 3), ofs=ofs.round(3).tolist(), pc=round(d["pc"] / 1e5, 1),
                                          payload=round(e["payload"]), isp=round(e["isp"], 1), S=S, P=P)
p = ROOT / "web"; p.mkdir(exist_ok=True)
(p / "engines.json").write_text(json.dumps(out, separators=(",", ":")))
print("web data", (p / "engines.json").stat().st_size // 1024, "KB")

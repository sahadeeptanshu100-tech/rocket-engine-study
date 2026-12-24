"""Run: python -m pytest tests"""
import pathlib, sys
import numpy as np, pytest
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
from enginesim import engine as en, gas, thermal as th
from enginesim.materials import MATERIALS
import validate as V
D = dict(pc=6e6, of=3.0, bias=.6, w_t=.8e-3, b_t=.8e-3, h_t=4e-3, w_c=1.5e-3, h_c=4e-3, t=.8e-3)


def test_combustion_matches_nasa_example():
    r = gas.burn("Hydrogen", 5.55157, 53.3172e5)
    assert r["T0"] == pytest.approx(3383.84, rel=.003) and r["Tt"] == pytest.approx(3185.67, rel=.003)


@pytest.mark.parametrize("fuel", list(gas.FUELS))
def test_gas_table_matches_direct_solution(fuel):
    lo, hi = gas.FUELS[fuel]["of"]; of = lo + .43 * (hi - lo); a, I = th.gas_state(fuel, of, 9e6); r = gas.burn(fuel, of, 9e6)
    assert a[0] == pytest.approx(r["T0"], rel=.01) and a[1] == pytest.approx(r["cstar"], rel=.01) and np.allclose(I, r["ivac"], rtol=.01)


def test_energy_balance():
    """Heat leaving the gas equals the enthalpy the coolant gains."""
    e = en.evaluate("Methane", "Cu-4Cr-2Nb", D, full=True); o, x, r = e["out"], e["x"], e["r"]
    ds = np.hypot(np.diff(x), np.diff(r)); Q = (o[0][:-1] * np.pi * (r[1:] + r[:-1]) * ds).sum()
    from CoolProp.CoolProp import PropsSI
    h = [PropsSI("H", "T", o[3, i], "P", o[4, i], "Methane") for i in (0, -1)]
    m = e["mf"] + .7 * e["gg_share"] * e["md"]
    assert Q / m == pytest.approx(h[1] - h[0], rel=.03)


def test_pump_power_balance():
    """Turbine work equals the work of both pumps, with the turbine's own fuel included."""
    e = en.evaluate("Methane", "Cu-4Cr-2Nb", D); mg = e["gg_share"] * e["md"]; mo = e["md"] - e["mf"]
    pin = e["dp"] + max(en.INJ * D["pc"], 5.6e6)
    pumps = ((e["mf"] + .7 * mg) * pin / en.RHO["Methane"] + mo * en.INJ * D["pc"] / en.RHO["O2"]) / en.ETA_P
    assert pumps == pytest.approx(e["power"], rel=1e-6)


def test_wall_between_gas_and_coolant():
    o = en.evaluate("Methane", "Cu-4Cr-2Nb", D, full=True)["out"]; assert (o[1] > o[2]).all() and (o[2] > o[3]).all()


def test_rib_model_against_two_dimensions():
    a = (370, .89e-3, 1e-3, 2.5e-3, 1.1e-3, 3e4, 3400, 1.5e5, 150); assert V.fin(*a) == pytest.approx(V.fd(*a, n=12), rel=.03)


def test_hydrogen_chamber_unseen_design():
    assert V.h2_chamber(V.W4, V.H4, 200)[0] == pytest.approx(609, rel=.09)


def test_better_conductor_runs_cooler():
    T = {a: en.evaluate("Methane", a, D)["Twg"] for a in ("Pure copper, soft", "Nickel superalloy")}; assert T["Pure copper, soft"] < T["Nickel superalloy"]


def test_flown_engines_specific_impulse():
    V.ROWS.clear(); V.flown(); assert all(abs(r["error_pct"]) < 5 for r in V.ROWS)


def test_full_throttle_matches_design_point():
    e = en.evaluate("Methane", "Cu-4Cr-2Nb", D, full=True); o = en.throttled("Methane", "Cu-4Cr-2Nb", D, e, 1.0)
    assert o["Twg"] == pytest.approx(e["Twg"], abs=1) and o["isp"] == pytest.approx(e["isp"], rel=1e-3) and o["F"] == pytest.approx(100e3, rel=2e-3)


def test_size_leaves_combustion_performance_alone():
    a, b = (en.evaluate("Hydrogen", "Cu-4Cr-2Nb", {**D, "of": 6.0}, scale=c) for c in (1.0, 4.0))
    assert a["isp_chamber"] == pytest.approx(b["isp_chamber"], rel=1e-6) and b["rt"] == pytest.approx(2 * a["rt"], rel=1e-6)

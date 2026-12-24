# When does the wall metal matter in a rocket engine?

A simulator for fuel-cooled rocket engines, and a study that uses it to ask one question: once the cooling is redesigned for each metal, how much payload does the metal decide?

**Very little for a single-use engine, unless the fuel is methane. A lot for a reusable one.**

![Payload of single-use and reusable engines for each copper alloy](figures/fig5_reuse.png)

All results are simulated. Nothing here has been built or fired.

## Main findings

Each engine gives 100 kN and pushes a 20 t stage. Payload is 4,000 to 6,000 kg.

- With a full redesign, five copper alloys differ by 8 to 13 kg of payload with hydrogen, kerosene and ethanol, and by 76 kg with methane.
- Swapping the metal without a redesign misleads. It made soft copper look 20 times worse than it is in a hydrogen engine.
- Doubling the wall's conductivity adds only 1 to 21 kg.
- If the wall must survive repeated firings without yielding, soft copper loses 50 to 304 kg, and strength sets the ranking.
- Letting kerosene run 20% hotter before it cokes is worth about 230 kg, far more than any copper alloy.
- Methane engines with copper walls overheat when throttled to 70% power, unless they are designed for it. Designing for 40% power costs 14 kg with the best alloy and 83 kg with soft copper.
- Designing for 50% more heat than expected lifts the chance of staying within every limit from about half to over 90%, for 7 to 155 kg.
- At a tenth of the size, a methane engine depends three times as much on its metal.

The full write-up, with its limits, is in [PAPER.md](PAPER.md).

## Run it

```bash
pip install -r requirements.txt
python -m pytest tests          # 14 checks; the first run builds the gas and fuel tables
python scripts/validate.py      # compares the model with NASA data and six flown engines
python scripts/run_all.py       # every experiment, about 90 minutes on 2 cores
python scripts/figures.py       # redraws the figures
```

Try your own engine:

```python
from enginesim import engine

design = dict(pc=10e6, of=3.4, bias=0.9, w_t=0.6e-3, b_t=0.6e-3, h_t=2.5e-3, w_c=1.2e-3, h_c=3e-3, t=0.7e-3)
e = engine.evaluate("Methane", "Cu-4Cr-2Nb", design)
print(f"{e['payload']:.0f} kg payload, hottest wall {e['Twg']:.0f} K, within limits: {e['ok']}")
```

| Input | Meaning |
| --- | --- |
| `pc`, `of` | Chamber pressure (Pa) and oxygen-to-fuel ratio |
| `bias` | Mixture of the layer next to the wall, as a share of the overall mixture |
| `w_t`, `b_t`, `h_t` | Channel width, rib width and channel height at the throat (m) |
| `w_c`, `h_c` | Channel width and height in the chamber (m) |
| `t` | Wall thickness between gas and fuel (m) |

## See it

`web/` holds an interactive 3D hot-fire page. Serve the folder and open it:

```bash
python -m http.server -d web
```

`scripts/export_web.py` rebuilds its data from the results.

## What is here

| Folder | Contents |
| --- | --- |
| `enginesim/` | The simulator: combustion, wall and channel cooling, pumps, payload and design search |
| `scripts/` | Experiments, validation, figures and web data |
| `results/` | The numbers behind the paper |
| `figures/` | The paper's figures |
| `web/` | The interactive page |
| `tests/` | Checks against NASA data and flown engines, a 2-D heat solution, and energy and power balances |

## Limits

The model is one-dimensional and its heat equations carry errors of 10% to 20% or more. Use it to study trends and compare options. It is not a design tool for real hardware.

## Credits

Project by Deeptanshu. An AI assistant (Claude) wrote the code, ran the simulations and drafted the paper. Combustion data come from the NASA polynomials shipped with Cantera, and fuel properties from CoolProp. The code, results and paper are under the MIT licence.

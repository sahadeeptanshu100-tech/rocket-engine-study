"""Wall materials: conductivity, yield strength, expansion, stiffness and temperature limit.

Every curve is a short table in kelvin. `src` says where each came from; "read" means taken by eye from a
published plot, so allow a few percent. Alloys are named by composition.
"""
import numpy as np

C = 273.15
T = np.array([100, 293, 473, 673, 773, 873, 973, 1073.0])


def _i(tc, v):
    return np.interp(T, np.array(tc) + C, v)


MATERIALS = {
    "Pure copper, soft": dict(
        k=np.array([420, 397, 389, 378, 372, 366, 360, 354.0]),
        sy=_i([25, 200, 400, 500, 600, 700, 800], [50, 45, 35, 28, 20, 14, 9]),
        alpha=17.7e-6, E=np.array([128, 120, 113, 103, 97, 90, 82, 74.0]) * 1e9, Tmax=667, rho=8940,
        src="conductivity: standard reference values; yield: typical annealed values; limit: fatigue-based 667 K used by Wadel (1998)"),
    "Cu-Cr-Zr": dict(
        k=np.array([300, 324, 340, 345, 345, 342, 335, 325.0]),
        sy=_i([25, 200, 400, 500, 600, 650, 800], [410, 355, 285, 240, 140, 90, 20]),
        alpha=18.0e-6, E=np.array([133, 128, 120, 110, 104, 97, 89, 80.0]) * 1e9, Tmax=773, rho=8890,
        src="conductivity: typical handbook values; yield: 0.8 x as-received curve read from de Groh et al. (2008); limit: strength falls above 500 C, same paper"),
    "Cu-Ag-Zr": dict(
        k=np.array([320, 320, 325, 328, 328, 325, 320, 312.0]),
        sy=_i([25, 200, 400, 500, 600, 800], [170, 128, 115, 100, 72, 25]),
        alpha=18.4e-6, E=np.array([133, 127, 119, 108, 102, 95, 87, 78.0]) * 1e9, Tmax=773, rho=9130,
        src="conductivity about 320 and yield read from de Groh et al. (2008); limit: 100 MPa yield criterion, Ellis et al. (2000)"),
    "Cu-8Cr-4Nb": dict(
        k=243.8 + 0.1792 * np.maximum(T, 200) - 1.325e-4 * np.maximum(T, 200) ** 2,
        sy=_i([20, 200, 400, 500, 600, 700, 800], [208, 192, 164, 138, 108, 78, 46]),
        alpha=17.0e-6, E=np.array([125, 119, 112, 102, 96, 89, 81, 72.0]) * 1e9, Tmax=973, rho=8756,
        src="conductivity fit: Ellis et al. (2000); yield read from Gradl et al. (2019); limit: 100 MPa yield criterion, Ellis et al. (2000)"),
    "Cu-4Cr-2Nb": dict(
        k=329.14 + 0.97 * T / 1e3 + 4.17 * (T / 1e3) ** 2 - 39.86 * (T / 1e3) ** 3,
        sy=_i([20, 200, 400, 500, 600, 700, 800], [178, 166, 141, 124, 104, 78, 51]),
        alpha=17.5e-6, E=np.array([125, 119, 112, 102, 96, 89, 81, 72.0]) * 1e9, Tmax=973, rho=8789,
        src="conductivity fit: Chen et al. (2023); yield read from Gradl et al. (2019); limit: taken equal to Cu-8Cr-4Nb"),
    "Nickel superalloy": dict(
        k=np.array([7.5, 11.2, 14.0, 17.3, 18.9, 20.5, 22.2, 24.0]),
        sy=_i([25, 200, 400, 500, 600, 700, 800], [1030, 970, 930, 910, 880, 760, 500]),
        alpha=14.4e-6, E=np.array([210, 200, 190, 178, 171, 163, 154, 143.0]) * 1e9, Tmax=1000, rho=8190,
        src="typical handbook values for UNS N07718, aged"),
}
COMPOSITION = {"Pure copper, soft": "oxygen-free copper, annealed", "Cu-Cr-Zr": "UNS C18150", "Cu-Ag-Zr": "Cu-3Ag-0.5Zr by weight",
               "Cu-8Cr-4Nb": "atomic percent, balance copper", "Cu-4Cr-2Nb": "atomic percent, balance copper", "Nickel superalloy": "UNS N07718, aged"}


def pack(m):
    """(3, 8) property table plus scalars, in the form the compiled solver takes."""
    d = MATERIALS[m]
    return np.array([d["k"], d["sy"], d["E"]]), np.array([d["alpha"], d["Tmax"], d["rho"]])

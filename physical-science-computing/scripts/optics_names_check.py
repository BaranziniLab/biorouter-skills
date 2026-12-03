#!/usr/bin/env python3
"""Check that the SymPy optics names named in references/physical-optics.md exist.

Imports sympy.physics.optics (and its polarization module) in the current Python
environment and reports which of the listed names are present or missing, with the
installed SymPy version. It evaluates nothing and reads no files. Exit status is 0 when
every name is present, 1 when any is missing, 2 when SymPy is not installed.
"""
from __future__ import annotations

import importlib.util
import json
import sys

OPTICS = [
    "BeamParameter", "RayTransferMatrix", "FreeSpace", "ThinLens", "FlatRefraction",
    "CurvedRefraction", "FlatMirror", "CurvedMirror", "GeometricRay", "waist2rayleigh",
    "rayleigh2waist", "geometric_conj_ab", "geometric_conj_af", "geometric_conj_bf",
    "gaussian_conj", "conjugate_gauss_beams", "Medium", "refraction_angle",
    "fresnel_coefficients", "deviation", "brewster_angle", "critical_angle",
    "lens_makers_formula", "lens_formula", "mirror_formula", "hyperfocal_distance",
    "transverse_magnification",
]
POLARIZATION = [
    "jones_vector", "stokes_vector", "linear_polarizer", "phase_retarder",
    "half_wave_retarder", "quarter_wave_retarder", "transmissive_filter",
    "reflecting_filter", "mueller_matrix", "polarizing_beam_splitter",
]


def main() -> int:
    if importlib.util.find_spec("sympy") is None:
        print(json.dumps({"error": "sympy is not installed"}))
        return 2
    import sympy
    from sympy.physics import optics
    from sympy.physics.optics import polarization

    missing = [n for n in OPTICS if not hasattr(optics, n)]
    missing += ["polarization." + n for n in POLARIZATION if not hasattr(polarization, n)]
    print(json.dumps({
        "sympy_version": sympy.__version__,
        "checked": len(OPTICS) + len(POLARIZATION),
        "missing": missing,
    }, indent=2))
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())

---
name: computational-fluid-dynamics
description: "Plan, run and review computational fluid dynamics: governing equations and assumptions, mesh and wall treatment (y+), boundary conditions, turbulence model choice, OpenFOAM, SU2, FluidSim and similar solvers, and above all the evidence a result is trustworthy: iterative and grid convergence (grid convergence index per Celik et al. 2008), ASME V&V 20 validation uncertainty, comparison with PIV measurements (OpenPIV), and hemodynamics (non-Newtonian blood, Windkessel outlets, SimVascular and svFSI). Use whenever someone asks for a flow simulation, a mesh study, a solver set-up, a CFD result to be checked, or a CFD-versus-experiment comparison."
user-invocable: true
license: Apache-2.0 AND MIT AND BSD-3-Clause
metadata:
  version: "1.2.0"
  origin: "adapted"
  credit: "Adapted from Scientific Agent Skills by K-Dense Inc. (BSD-3-Clause, MIT)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Computational Fluid Dynamics

A flow solver will return a smooth picture whatever it was given. This skill is about the work that makes the picture evidence: stating the physics, building a mesh the model can use, converging the iteration, measuring the discretisation error, and comparing with an experiment with the uncertainties written down.

## When to use it

Use it for CFD and flow-simulation planning, set-up, troubleshooting and review: laminar, RANS, LES and spectral simulations; internal and external flow; biomedical flow in vessels and devices; and comparisons of simulation with measured velocity fields.

Route elsewhere when the question is different:

- `simulation-optimization`: sweeps, design optimisation and discrete-event models, once a flow case runs.
- `physical-science-computing`: unit systems, uncertainty propagation and symbolic algebra around any physical calculation.
- `gpu-compute-optimization`: a GPU-bound solver that is slow.
- `scientific-machine-learning`: neural surrogates and physics-informed models of a flow.
- `replication-package-audit`: before a CFD workflow or figure is published.
- `scientific-visual-communication`: flow-field figures and schematics.
- `ucsf-hpc`: submitting and managing cluster jobs.
- `biomedical-imaging-pathology`: if the geometry comes from clinical images, the image side and the privacy of the images.
- `clinical-decision-support-review`: if a hemodynamic result would inform care. This skill supports research modelling only.

## Intake

1. **Physics.** Flow regime and Reynolds, Mach, Womersley or Rayleigh numbers; dimensionality; compressibility; thermal, multiphase or reactive coupling; moving or deforming boundaries; fluid properties and whether they are constant.
2. **Quantity of interest.** What number or field will be used (a drag, a pressure drop, a wall shear stress, a velocity profile at a station) and the accuracy that is needed. Everything below is judged against this.
3. **Geometry and boundaries.** Domain, inlet, outlet, wall, symmetry and periodic conditions, with the values and their source.
4. **Tool.** OpenFOAM, SU2, FluidSim, FEniCS, SimVascular and svFSI, or a commercial export; version and licence.
5. **Validation target.** Analytic solution, benchmark, experiment or a prior simulation; its uncertainty.
6. **Budget.** Core hours, memory, wall time, and who owns the results.

## The chain of evidence

Work in this order, and report each link, because each depends on the one before it:

1. **Code verification** (is the solver solving the equations right?): a manufactured or analytic solution, or published benchmark cases. For a mature solver, cite the verification record and test one case in your configuration.
2. **Set-up check:** units, nondimensional numbers, boundary condition consistency, domain long enough that outlet and inlet conditions do not control the region of interest.
3. **Iterative convergence:** residuals falling several orders of magnitude, monitored quantities flat, conserved balances closed (mass, momentum and energy imbalance reported). For unsteady cases, a stated time step study and, for periodic flow, enough cycles that the cycle-to-cycle change in the quantity of interest is below a set tolerance.
4. **Solution verification** (how big is the discretisation error?): three systematically refined grids and the grid convergence index (`scripts/gci.py`, `references/verification-and-validation.md`), and a time-step study.
5. **Model-form sensitivity:** turbulence model, wall treatment, boundary condition placement and fluid model changed one at a time. A conclusion that flips between plausible models is not a result.
6. **Validation:** a comparison with measurements on the same quantity, with the numerical, input and experimental uncertainties combined (`scripts/verification.py`, `references/piv-comparison.md`).
7. **Uncertainty statement and archive:** what the result is good for, and the files needed to rerun it.

## Setup checklist

1. State the governing equations, assumptions, units and nondimensional numbers.
2. Choose laminar, RANS, LES, DNS or reduced-order modelling deliberately, and say what the choice cannot capture.
3. Plan the mesh: element type, quality limits, boundary-layer layers (`references/mesh-and-wall-treatment.md`), refinement where the gradients are, and the three-grid study.
4. Specify inlet, outlet, wall and symmetry conditions, and check each against the physics; a wrong outlet condition shows up as a reflected wave or a spurious recirculation.
5. Choose the time step from the Courant number and the physics (`CFL` for explicit schemes, accuracy and the shortest time scale for implicit ones); define convergence criteria and write intervals.
6. Preserve the solver version, dictionaries or configuration, mesh files, and logs. A result without them cannot be reviewed.

## Biomedical flow

Vessel and device flow has specific traps: shear-thinning blood, outlet boundary conditions that stand in for the rest of the circulation, pulsatile inlet waveforms, and wall shear stress that depends strongly on the near-wall mesh. See `references/hemodynamics.md`. Patient-specific geometry derived from clinical images is protected health information: handle it under the project's data rules, on approved compute, and do not paste it into tools that send it outside.

## Spectral simulations

For periodic boxes and pseudospectral solvers, FluidSim is a Python framework; its validity rests on resolution, dealiasing, time step and forcing choices rather than on a run finishing. See `references/fluidsim.md`.

## Output shape

Return the physics framing, solver route, mesh and boundary plan, the evidence chain with the status of each link, the quantity of interest with its numerical uncertainty, validation status, expected artifacts, and the risks that would invalidate the result. State plainly when a result is qualitative.

## Files

- `references/verification-and-validation.md`: code and solution verification, the three-grid GCI, ASME V&V 20 validation uncertainty, V&V 40 for medical devices.
- `references/mesh-and-wall-treatment.md`: y+, first-cell height, wall functions or wall resolution, boundary layers, mesh quality, turbulence model notes.
- `references/piv-comparison.md`: Particle Image Velocimetry with OpenPIV, validating vectors, and comparing PIV with a simulation.
- `references/hemodynamics.md`: blood rheology, boundary conditions, Windkessel outlets, SimVascular and svFSI, wall shear stress metrics, the research-use boundary.
- `references/fluidsim.md`: planning and checking FluidSim simulations, resolution and budget rules.
- `scripts/gci.py`, `scripts/yplus.py`, `scripts/verification.py`, `scripts/windkessel.py`, `scripts/test_cfd.py`: small checked tools on invented numbers, run with `python3 -I scripts/test_cfd.py`.

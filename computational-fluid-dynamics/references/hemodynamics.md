# Hemodynamics

> Research modelling only. Nothing here supports a decision about a person's care, and no value on this page is a calibrated parameter. A result that would inform treatment needs a validated, credibility-assessed model (see ASME V&V 40 in `verification-and-validation.md`) and review by a qualified clinician and engineer.
>
> Patient-specific geometries derived from clinical images are protected health information. Keep them on approved storage and compute, and never send them to a service outside the project's data rules.

## Blood as a fluid

Blood is a suspension of cells in plasma, and its viscosity falls with shear rate and rises with haematocrit. The Newtonian assumption (a constant viscosity of roughly 3 to 4 mPa s and a density near 1050 to 1060 kg per cubic metre) is common in large arteries at high shear. It is poor where shear is low or the vessel is small: recirculation zones, aneurysm sacs, stagnation, veins and microvessels.

- **Shear-thinning models**: Carreau, Carreau-Yasuda and Casson. A frequently cited Carreau set (from the literature on blood, associated with Cho and Kensey, 1991) is a zero-shear viscosity near 56 mPa s, an infinite-shear viscosity near 3.45 mPa s, a time constant near 3.3 s and a power-law index near 0.36. Treat it as a starting point and confirm the source, the haematocrit and the temperature before using it.
- Test sensitivity: run the same case with a Newtonian viscosity and with the shear-thinning model and report which outputs change. If wall shear stress in the region of interest changes, the rheology matters there.
- Viscoelastic and thixotropic effects, and the Fahraeus-Lindqvist effect in small vessels, are outside the usual continuum models; say when they are ignored.

## Boundary conditions

- **Inlet**: a measured flow waveform (phase-contrast MRI, Doppler, or a published waveform for the vessel and population) rather than a made-up sinusoid. Say whether the profile is plug, parabolic, or Womersley (the pulsatile analytic profile) and how long the inlet extension is. A short extension makes the inlet profile control the region of interest.
- **Outlets**: the rest of the circulation matters, so a fixed-pressure outlet is a strong assumption. Use a lumped model, most often a three-element Windkessel (below), or a coupled one-dimensional or zero-dimensional network. Outlet parameters are usually tuned so the model reproduces measured pressures and flow splits.
- **Walls**: rigid walls are simplest and overstate wall shear stress and pressure pulse where the vessel is compliant. A fluid-structure interaction (FSI) model needs wall thickness, stiffness and a tissue support condition, with large uncertainty.
- **Cycles**: run enough cardiac cycles for the solution to become periodic, check the cycle-to-cycle change of the quantity of interest against a tolerance, and analyse the last cycle. Report how many were run.
- **Time step**: small enough to resolve the upstroke; a thousand or more steps per cycle is common, and a time-step study is still needed.

## The three-element Windkessel

At an outlet the pressure is `P = Pd + Zc*Q + Pc`, where `Pc` obeys `C dPc/dt = Q - Pc/Rd`. `Zc` is the proximal (characteristic) resistance that absorbs the incoming wave, `Rd` the distal resistance, `C` the compliance of the downstream vessels and `Pd` a reference pressure. `scripts/windkessel.py` computes `P(t)` from a flow history with an update that is exact for flow that is constant over each step, and gives a first design from a mean pressure, mean flow, a chosen proximal share and a distal time constant. Its tests check a step input against the analytic solution, the steady state, and free decay.

Use consistent units, with resistances as pressure per volumetric flow. The design function gives starting values to tune; calibrated values come from the patient or population data you are modelling, and the tuned model should be tested against data that were not used for tuning.

## Solvers

SimVascular is an open-source cardiovascular modelling package covering image segmentation, meshing, 3-D flow, and reduced-order models; svFSI is its finite-element solver, including fluid-structure interaction. Check the licence and version of each component you use and record them. Whatever the solver, the evidence chain in `SKILL.md` applies: verification, iterative convergence, grid and time-step convergence, model sensitivity, and validation against measurement.

## Wall shear stress metrics

With wall shear stress vector `tau_w(t)` over a cycle of period `T`:

- Time-averaged wall shear stress: `TAWSS = (1/T) * integral of |tau_w| dt`.
- Oscillatory shear index: `OSI = 0.5 * (1 - |integral of tau_w dt| / integral of |tau_w| dt)`, between 0 and 0.5.
- Relative residence time: `RRT = 1 / ((1 - 2*OSI) * TAWSS)`.

Wall shear stress is a gradient at the wall and the most mesh-sensitive output in these simulations: do a grid-convergence study on it specifically, with a boundary-layer mesh, and report it with its numerical uncertainty. Thresholds for "low" or "high" shear differ between studies and vessels; cite the source of any threshold and do not carry a published cut-off onto a different geometry or a different method without saying so.

## Report

The geometry source and its processing, fluid model and the sensitivity to it, inlet and outlet conditions with their provenance, wall model, cycles and time step, mesh and grid-convergence results for the quantities reported, validation against measured data if any, and the stated research-use boundary.

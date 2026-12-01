# FluidSim: planning and checking pseudospectral simulations

> This page rewrites, in Biorouter's words, the workflow of the K-Dense `fluidsim` skill (K-Dense Inc., MIT; reviewed there against fluidsim 0.9.0, fluidfft 0.4.5 and pyFFTW 0.15.1). The skill's own MIT licence covers that skill text only. FluidSim itself, the library, is published under the CeCILL-2.1 licence, and no FluidSim code is bundled here. FluidSim is not installed in the Biorouter build of this page, so nothing below was run.

FluidSim is a Python framework for numerical solvers, best known for periodic Cartesian pseudospectral simulations of fluid flow (two- and three-dimensional Navier-Stokes, stratified and shallow-water solvers, and others). It suits idealised turbulence and geophysical-style problems in periodic boxes; it is not a general engineering CFD code for complex geometry.

## What counts as evidence

A finished run, a stable time step, a smooth plot and a clean exit are not evidence of numerical convergence or physical validity. The checks below are.

## Workflow

1. **State the problem.** Equations, units or a nondimensionalisation, domain and its periodicity, boundary or forcing, initial condition, the observables to be measured, and the acceptance criteria.
2. **Choose a solver** from the solvers the package provides and inspect the default parameters it generates before changing them.
3. **Write a plan with bounds**: CPU, memory, disk and wall-time limits, the number of output files, the time step, the Courant number, the resolution and the dealiasing rule. A plan with no limits is a plan that will exhaust the machine.
4. **Estimate cost before running**: grid points, memory per field, output size per save, and total steps. Refuse a plan whose estimate exceeds its own limits.
5. **Pilot.** Run one tiny serial case. Inspect energy and other budgets (the balance of injection, transfer and dissipation), divergence or constraint violation, the spectral tail (spectra should fall to well below the peak at the highest retained wavenumbers, with no pile-up at the cut-off), the Courant history, and how fast output grows.
6. **Refine independently.** Raise the resolution and shorten the time step separately, and check that the quantities of interest and the budgets change little. Report the sensitivity.
7. **Only then scale up**, preparing a site-specific parallel job (MPI, with a scheduler script). Never launch or submit it automatically, and match the MPI, FFT and compiler stack to the cluster.
8. **Preserve** the configuration, the script, a lock file, the package, platform and backend versions, logs, an inventory of outputs with checksums, and the restart lineage.

Stop and ask when physical assumptions, units, boundary or forcing definitions, resolution criteria, resource limits or acceptance criteria are missing.

## Specific cautions

- **Resolution and dealiasing.** The retained wavenumber range has to extend past the dissipation scale for the flow's viscosity or hyperviscosity; a spectrum that is flat or rising at the cut-off means under-resolution, whatever the solver reports.
- **Time step.** A stable step is not an accurate one. Use the Courant number to bound it, and confirm results do not move when it is halved.
- **Restarts.** A restart must use compatible parameters, solver, resolution and package version. Verify the restart reproduces a continuous run over a short interval before relying on it.
- **Forcing and dissipation.** Say what drives the flow and what removes energy; a statistically steady state requires a balance, and the averaging window starts after the transient.
- **Installation.** The pseudospectral solvers need FluidFFT with a Fast Fourier Transform backend; parallel use needs a compatible MPI and compiled libraries. Pin versions in a project lock and do not reuse a lock across platforms or MPI builds.
- **Not for patient data or for clinical use.** FluidSim is for idealised and geophysical problems; use the hemodynamics page for vessels.

# Reporting a dynamic model

A reader should be able to rebuild the model, rerun it, and tell which statements the checks support. Use `assets/report-checklist.md` as the list and this page for what each item means.

## Order

1. **Question and scope.** What the model is for, and what it is not for.
2. **Model.** The specification: states with units, rules, parameters with their status, initial conditions, observation model. The parameter table with status (measured here, from a source, assumed, estimated) is the single most useful table.
3. **Numerics.** Solver, tolerances, time grid, and the convergence evidence: tolerances tightened by a stated factor and the change in the reported quantities, a second solver, conservation drift, minimum values.
4. **Stochastic parts.** Method, master seed, replicates, how many were needed for the precision stated, threshold definitions (a major outbreak is a final size above x), runs still active at the end.
5. **Estimation.** Data and window used for fitting and for validation, noise model, bounds and scales, number of starts and how many reached the best, objective at the optimum, residual checks, validation error.
6. **Identifiability.** Structural status and how it was assessed; profile intervals; parameters that are not identified and what was done (fixed, combined, prior).
7. **Sensitivity.** Output chosen, ranges with reasons, design size, convergence evidence by doubling, indices with intervals.
8. **Results.** Scenarios with uncertainty, against the ODE or the baseline, with the assumptions that define each scenario.
9. **Limits.** What the model leaves out, which results depend on assumed parameters, where it was not validated.
10. **Reproduction.** Software and versions, how to rerun, the files (model, parameters, seeds, outputs).

## Language

- A fit is a fit. Say "the model reproduces the data over this window" and not "the model explains". Calibration to a window is not validation.
- A scenario is a conditional statement, not a prediction: "if contacts fall to 40 percent between days 30 and 90, the model gives an attack fraction of x under these assumptions". A forecast needs out-of-sample evaluation against data held back, and says how it did.
- An estimate comes with its interval and its status. Do not give a point value with false precision; digits beyond what the interval supports mislead.
- Report failures and the checks that did not pass, including the starts that did not converge, the runs that failed, and the parameters that are not identified.
- Do not recommend a clinical or public-health decision. This skill supports research on models. Anything about treating a person belongs with the treating clinician; anything about a population response belongs with the people accountable for it, who will want the assumptions in this report.

## Figures

State what is plotted (a mean of how many runs, which interval), show the data with the fit, show a stochastic ensemble as a band plus a few trajectories, and show the ODE for comparison. Put the time unit on the axis. Use the lab's figure conventions where they exist.

## Archive

For reaction models, a COMBINE archive (SBML plus SED-ML) from `kinetic_experiment.py` is a replayable record of the experiment. For others, keep the model code, a `requirements` file with pinned versions, the parameter file, the seeds and a script that regenerates every figure.

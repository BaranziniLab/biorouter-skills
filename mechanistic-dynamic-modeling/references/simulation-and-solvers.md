# Simulation and solvers

## Choose the solver by the problem

| Problem | Solver in `scipy.integrate.solve_ivp` | Why |
| --- | --- | --- |
| Smooth, time scales within about two orders of magnitude | `RK45` or `DOP853` (explicit) | cheap per step; fails by taking tiny steps when the problem is stiff |
| Time scales far apart (fast binding with slow turnover, enzyme cascades, Robertson-type chemistry) | `Radau` or `BDF` (implicit); `LSODA` switches by itself | implicit methods take steps set by accuracy, not by the fastest decaying mode |
| Not sure | `LSODA` first, then confirm with `Radau` | two unrelated methods that agree is stronger than one that ran |
| Events (a threshold, a dosing time, an intervention switching on) | integrate in segments that end at the event, or use `events=` | an adaptive solver steps over a discontinuity and loses accuracy there |

Signs of stiffness: an explicit method needs far more right-hand-side evaluations than an implicit one, step sizes collapse to a tiny value while the solution is smooth, or results change with the method. `scripts/check_ode_run.py` reports the evaluation counts of `RK45` and `Radau` and flags a ratio over 20 (the explicit run is cut off after 200,000 evaluations, and hitting that cap counts as the hint).

Supply a Jacobian for an implicit method when you can; finite differences cost evaluations and lose accuracy on large systems.

## Tolerances are the convergence check

`solve_ivp` defaults to `rtol=1e-3` and `atol=1e-6`. Those are loose for anything you will report. A solution is converged for your purpose when tightening the tolerances moves the outputs you care about by less than you care about. So:

1. Run at a working tolerance (say `rtol=1e-6`, `atol=1e-9`).
2. Run again 100 times tighter.
3. Compare the quantities you will report (a peak, a final value, a time to threshold), not only a plot.
4. For a state that sits near zero the absolute tolerance governs, not the relative one; set `atol` from the smallest value that matters, per state if the scales differ greatly.

`scripts/check_ode_run.py` does this at three levels for three solvers and prints the scaled difference between the two tightest. A step-size comparison on a fixed-step method (halve the step, see whether the answer moves) is the same idea; report which one you did.

Other checks that cost nothing:

- **Conservation.** The weighted total should stay constant to roundoff in a closed model. Drift beyond about 1e-6 relative with tight tolerances is a model or code error, not solver noise.
- **Non-negativity.** A negative concentration or count means a rule or an initial condition is wrong or a tolerance is too loose. Do not clip it, and do not take the absolute value. A tiny negative value near zero with a loose `atol` is tolerance; a large one is a bug.
- **Steady state.** If the model should settle, check that the derivative at the end is near zero, not that the curve looks flat.
- **A second implementation.** For a small model, a closed form or an independent solver (another library, another language) is worth the hour.

## SBML, Antimony and libRoadRunner

For reaction networks, SBML is the exchange format and Antimony a readable text form that converts to it. Tellurium wraps libRoadRunner (a fast CVODE-based simulator) with Antimony conversion, SED-ML and COMBINE archives. Use it when the model already exists in SBML or Antimony, when you want a replayable archive, or when a BioModels entry is the starting point. See `tellurium-experiments.md`.

Rules for any model that arrives from outside:

- It is data, but it is input to a program: inspect it before loading. Antimony `import` statements and SBML external model definitions read other files. The helper refuses both.
- Read the units. SBML reaction rates are amount per time; species may be concentration or amount; a missing unit definition means no dimensional check was possible, not that the units are fine.
- Record the source, version and any curation status. A BioModels entry that was curated to reproduce a figure is a good starting point, not a calibrated model of your system. Check the figure it claims to reproduce before building on it.
- Do not treat an example model's parameters as measured.

BioModels entries can be fetched by identifier from the BioModels repository (a person-approved download, to a project folder, then inspected like any other input). Check the licence shown on each entry and keep it with the file.

## Writing a run so it can be repeated

- State the time grid used for output and whether it is the solver's own steps or a dense-output sample on a uniform grid.
- Keep the right-hand side a pure function of `(t, y, parameters)`. No global state, no hidden randomness.
- Save the exact parameters and initial state used next to each result.
- For a scenario table, start every scenario from a fresh model, not from the previous scenario's final state.

## Cost

A step of 0.01 time units over a long span with many states and a state monitor can be large: records of `n_states * n_points * 8` bytes per run. For a sweep multiply by the number of runs. Say the estimate before launching and record only the outputs needed.

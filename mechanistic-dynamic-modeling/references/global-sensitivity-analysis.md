# Global sensitivity analysis

Which inputs drive the output, over the whole range each could take? A local derivative at one point answers a narrower question and can mislead in a nonlinear model.

## Decide first

- **The output.** A scalar summary: a peak, a final size, an area under a curve, a time to threshold, a fitted rate. Sensitivity of a whole time course is a family of such analyses, not one.
- **The inputs and their ranges.** The ranges are assumptions, and the result is conditional on them. Write each range with its reason (a literature interval, a plausible factor around a baseline). Use a log scale for a quantity that varies over orders of magnitude.
- **The purpose.** Screening (which of many inputs matter at all), ranking (which matter most), or factor fixing (which can be fixed without changing the output).

## Screening: Morris elementary effects

Morris's one-at-a-time-trajectories method (Morris, 1991) moves each input by a step in a random order along a trajectory and records the change in output per unit step. For each input, `mu*` (the mean absolute effect) measures overall influence, and `sigma` (the spread of effects) measures nonlinearity or interaction. Cost is `r (d + 1)` runs for `d` inputs and `r` trajectories (10 to 50 is typical). Use it to throw out inputs that do nothing before a more expensive analysis. `sensitivity.py selftest ... --method morris` runs the design and the estimate; for your model use `morris_design` and `morris_effects` from a short script.

## Variance decomposition: Sobol indices

The first-order index `S1` is the share of output variance explained by an input alone. The total-effect index `ST` includes every interaction the input takes part in. `ST - S1` is its interaction share. `S1` summing to well below 1 means interactions matter. Estimators in `sensitivity.py`: Saltelli's (2010) for `S1` and Jansen's for `ST`, on a scrambled Sobol sequence, with bootstrap intervals. The design has `n (d + 2)` runs: blocks A and B, and for each input a copy of A with that column taken from B.

- `n` should be a power of two, from 1,024 upward for a smooth model and much more for a rough one.
- **Convergence is a check you run, not a number you read.** Double `n`, rerun, and see whether the ranking and the values move. A bootstrap interval wider than about 0.1 on an index you want to rank says `n` is too small.
- Negative small `S1` values are estimator noise around zero.
- A constant output (no variance) is refused; there is nothing to apportion.
- A failed run is a result to report, not a row to drop: dropping it changes the design. Make failed runs impossible (fix the model), or report their share and handle them explicitly.

## The file-based path

Because the model is often expensive or lives elsewhere:

```bash
python3 -I scripts/sensitivity.py design assets/examples/sensitivity-design.json design.csv
# run the model on every row of design.csv, in order; write column y, one number per row, to out.csv
python3 -I scripts/sensitivity.py analyse assets/examples/sensitivity-design.json out.csv
```

The design refuses to overwrite an existing file, and `analyse` refuses a wrong row count or a blank output.

## SALib

SALib (MIT) implements Morris, Sobol and several other methods (FAST, delta, PAWN) and is the usual tool; use it where it is installed and cite it. `sensitivity.py` is a dependency-free cross-check with known answers (Ishigami and Sobol's g function, tested against their closed-form indices), useful for confirming that a pipeline recovers a known result before it is trusted on a real model.

## Pitfalls

- **Correlated inputs.** Sobol indices assume independent inputs. If inputs are correlated, indices are not additive and need other methods; at minimum, say so.
- **Ranges set by the answer.** Choosing ranges after seeing which inputs matter is a forking path.
- **Sensitivity is not importance.** An input can drive variance and still be irrelevant to the decision, or the reverse.
- **Local versus global.** A parameter with zero local sensitivity at the baseline can matter across its range (a threshold).
- **Time-varying sensitivity.** Indices computed at a single time point can hide a change over the course of the run.
- **Stochastic models.** The output is random; replicate each design point enough that the sampling noise is small against the effect, or treat the noise as an extra input.

# Global sensitivity analysis

Which inputs of a model (a simulation, a dose-response curve, a pipeline, a cost model)
drive the output, and how much does each matter over its whole plausible range? Global
methods vary all inputs together across their ranges, so they find interactions and
non-linear effects that one-at-a-time changes around a single point miss.

## 1. Decide what you are asking

| Question | Method | Cost in model runs (D inputs) |
| --- | --- | --- |
| Which few of many inputs matter at all (screening) | Morris elementary effects | r x (D + 1), r about 10 to 50 |
| How much of the output variance does each input cause alone and with its interactions | Sobol first-order and total-order indices | N x (D + 2), or N x (2D + 2) with pairs |
| A rough rank when a run is very expensive | Morris, or regression of output on standardised inputs (rank-based if monotone) | r x (D + 1), or a few hundred |
| Importance that is not about variance (heavy tails, a threshold) | Moment-independent measures (delta, PAWN) | Library dependent |
| The effect of one input near the base case | Not this guide: use a local or one-at-a-time sweep and say so | D + 1 |

Screen with Morris when D is above about 10, drop the inputs with negligible effect (fix
them at nominal values and say so), then run Sobol on the rest.

## 2. Set up the problem before any run

- **Ranges are assumptions, and the indices depend on them.** Write down for each input the
  range or distribution, its source, and whether it is a physical limit or a belief. Doubling
  a range can reorder the inputs. Report the ranges next to the indices.
- **Independent inputs.** Sobol and Morris as written assume inputs vary independently. If
  inputs are correlated (age and weight, two rates from one fit), either sample them jointly
  from a fitted joint distribution and use a method built for dependence, or reparametrise
  to independent quantities, or state that the indices are conditional on independence.
- **Scalar outputs.** Compute indices per output (peak concentration, time to threshold, cost),
  not for a vector. For a time series, summarise first, or analyse a few chosen times.
- **Stochastic models.** Average over replicates inside the model function, with a seed that
  depends on the sample row, so the noise is part of the output and not an input. Report how
  many replicates and check that more of them do not move the indices.
- **Failed runs.** A model that returns NaN, infinity or a failure code for some inputs
  corrupts every index. Count them, look at where in the input space they occur, and either
  narrow the ranges to where the model is valid or treat failures explicitly; do not
  replace them with zeros silently.
- **Add a dummy input.** Include an input the model ignores. Its total-order index must come
  out near zero; if it does not, the sample is too small or the estimator is noisy.

## 3. Morris screening

Each trajectory moves one input at a time along a grid, giving one elementary effect per
input; r trajectories give r effects per input. Report, for each input:

- `mu_star`, the mean absolute effect: how much the input matters;
- `sigma`, the standard deviation of the effects: large relative to `mu_star` means the
  effect depends on where the other inputs are (non-linearity or interaction).

Rules of thumb: 4 to 8 grid levels, 10 to 50 trajectories, a large gap between a few
inputs and the rest, and the same ranking on a rerun with a different seed. The method ranks
inputs; it does not apportion variance.

```python
# not run here: needs SALib (pip install SALib); check argument names against your installed version
import numpy as np
from SALib.sample import morris as morris_sample
from SALib.analyze import morris as morris_analyze

problem = {"num_vars": 4, "names": ["k_on", "k_off", "dose", "clearance"],
           "bounds": [[0.1, 10.0], [0.01, 1.0], [1.0, 100.0], [0.5, 5.0]]}
X = morris_sample.sample(problem, N=20, num_levels=4, seed=1)        # 20 x (4 + 1) = 100 rows
Y = np.array([my_model(row) for row in X])                            # my_model: your function
Si = morris_analyze.analyze(problem, X, Y, num_levels=4, conf_level=0.95, seed=1)
for name, mu_star, sigma, conf in zip(problem["names"], Si["mu_star"], Si["sigma"], Si["mu_star_conf"]):
    print(f"{name:10s} mu*={mu_star:9.3g} +/- {conf:7.3g}  sigma={sigma:9.3g}")
```

## 4. Sobol variance-based indices

For each input i:

- **First-order index S1**: share of the output variance explained by input i alone.
- **Total-order index ST**: share explained by input i and all its interactions. ST >= S1;
  the difference is the interaction effect.
- The S1 values of an additive model sum to about 1. A sum well below 1 means interactions
  matter, so look at ST and at pairs.

### Sample size and convergence

- Cost is N x (D + 2) runs for S1 and ST, and N x (2D + 2) if pair indices are also
  estimated, where N is the base sample size. SALib's Sobol' sequence wants N to be a power of
  2 (256, 512, 1024, ...). Typical starting values are 512 to 4096, then increase.
- **Judge by the confidence intervals, not by N.** Bootstrap intervals (SALib returns
  `S1_conf` and `ST_conf`) should be narrow compared with the differences you want to
  interpret. A common stopping rule is an interval half-width below 0.05 to 0.1 on the
  indices that matter, and unchanged ranking when N doubles.
- **Convergence table.** Compute the indices at N, 2N, 4N and look at them together. Indices
  that keep drifting are not ready to report.
- Small negative S1 values and ST slightly above 1 are noise. They say the sample is too
  small for that input; they are not an error to clip silently.
- If the interval on an index includes zero, report that input as "not distinguishable from
  no effect at this sample size".
- Repeat the final analysis with a different seed. The ranking must hold.

`scripts/sobol_indices.py` is a small NumPy implementation (the Saltelli first-order and
Jansen total-order estimators with a bootstrap interval) for cheap models, for a convergence
table, and for cross-checking a library run:

```bash
python3 -I scripts/sobol_indices.py demo        # Ishigami test function, N = 256 to 16384
python3 -I scripts/sobol_indices.py selftest    # asserts the known analytic indices
```

It runs on the Ishigami function, whose indices are known (S1 = 0.314, 0.442, 0 and
ST = 0.558, 0.442, 0.244). Use it on your own model by importing it:

```python
import sys
sys.path.insert(0, "scripts")            # run from the skill folder
import numpy as np
from sobol_indices import sobol_indices

def model(x):                             # x has one row per run; returns one number per row
    dose, clearance, noise_scale = x[:, 0], x[:, 1], x[:, 2]
    return dose / clearance + 0.0 * noise_scale   # the third input is inert on purpose

res = sobol_indices(model, bounds=[(1, 100), (0.5, 5), (0, 1)], n=4096, seed=1)
for i, name in enumerate(["dose", "clearance", "inert"]):
    print(f"{name:10s} S1 {res['S1'][i]:6.3f} +/- {res['S1_ci'][i]:.3f}   ST {res['ST'][i]:6.3f} +/- {res['ST_ci'][i]:.3f}")
assert res["ST"][2] < 0.02                # the inert input must come out near zero
```

For an expensive model use SALib, which draws from a Sobol' low-discrepancy sequence and
converges faster than plain random sampling:

```python
# not run here: needs SALib (pip install SALib); check argument names against your installed version
import numpy as np
from SALib.sample import sobol as sobol_sample
from SALib.analyze import sobol as sobol_analyze

problem = {"num_vars": 3, "names": ["dose", "clearance", "inert"],
           "bounds": [[1, 100], [0.5, 5], [0, 1]]}
X = sobol_sample.sample(problem, 1024, calc_second_order=False, seed=1)   # 1024 x (3 + 2) rows
Y = np.array([my_model(row) for row in X])
Si = sobol_analyze.analyze(problem, Y, calc_second_order=False, num_resamples=300, conf_level=0.95, seed=1)
print(Si["S1"], Si["S1_conf"], Si["ST"], Si["ST_conf"])
```

Older tutorials import `SALib.sample.saltelli`; current releases use `SALib.sample.sobol`.
In R, the `sensitivity` package offers Sobol and Morris designs and estimators.

## 5. Report

State the model and version, each input with range, distribution and source, the output
analysed, the method and sample size, the failure count, the indices with intervals, the
convergence evidence (a table at two or three sample sizes, and a second seed), the dummy
check, and what the result does and does not support. An index says how much output
variation the input causes **over the stated range**; it does not say the input is
unimportant outside it, and it is not a causal effect in the real system.

## 6. What to do with the answer

- Inputs with negligible ST can be fixed at nominal values in later work, with the range
  caveat stated.
- Inputs with large ST are where measurement effort, calibration data or design
  attention should go. Feed them to `bayesian-optimization.md` or `mathematical-programming.md`
  as the variables to tune.
- A large gap between ST and S1 means a one-factor-at-a-time study of that input would have
  misled; say so.

## Scope

The estimators follow the standard variance-based definitions (Sobol'; Saltelli; Jansen) and
the Morris elementary-effects design as documented by the SALib project (MIT); the text and
code are written for Biorouter. Library code marked "not run here" was not executed when this
guide was written.

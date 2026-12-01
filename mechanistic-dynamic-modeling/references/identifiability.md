# Identifiability

Can the data determine the parameters? Two different questions, answered in order.

## Structural identifiability

Given perfect, noise-free, continuous observations of the stated outputs, are the parameters uniquely determined (or only finitely many values fit)? This depends only on the model equations and what is observed, not on data quality.

Typical structural failures:

- **A scale and an amount that multiply.** If the observation is `s * x(t)` and the initial amount `x0` is unknown, only `s * x0` is determined. The skill's `scaled_decay` model is exactly this.
- **Two rates that can swap.** In a two-step chain observed only at the second compartment, the output is symmetric in the two rates, so their values can be exchanged without changing the data.
- **A parameter that appears only in an unobserved branch.**
- **Conserved quantities** that make the initial conditions and totals dependent.

How to check:

- **Symbolic or algebraic tools** for small and medium models: differential-algebra methods, available in packages such as StructuralIdentifiability.jl, SIAN or the DAISY software. Name the tool and version used.
- **A numerical check at the best fit** (what `profile_likelihood.py` does): compute the matrix of sensitivities of the outputs to the log-parameters, normalise the columns, take its singular values, and look at the ratio of smallest to largest. A ratio near machine precision (below 1e-6 in the script) with a singular vector that names a combination of parameters is the signature of a structural problem, and the vector says which combination is determined and which direction is free. This is a screen at one point, not a proof.
- **A reparameterisation** removes the problem: estimate the product, or fix one factor from independent measurement, and say so.

## Practical identifiability

The parameters are structurally identifiable, but do these data, with this noise and these sampling times, pin them down? Failures are about information, not algebra:

- sampling that misses the part of the time course that carries the information (a rate measured only after the system has settled);
- noise large relative to the signal's sensitivity to a parameter;
- two parameters whose effects are nearly interchangeable over the observed window (a sum of two exponentials with close rates);
- an observation period that is too short.

### Profile likelihood

For each parameter in turn (Raue and colleagues, 2009): fix it on a grid, refit all the others at each value, and record the objective's excess over its minimum. Under the usual conditions an approximate 95 percent interval is where the excess in -2 log-likelihood stays under the chi-square threshold for one degree of freedom (3.84). Read the shape:

| Profile | Meaning |
| --- | --- |
| a clear parabola-like bowl that crosses the threshold on both sides | identified, with an interval |
| crosses on one side only, flat on the other | one-sided: a bound is determined, not the value |
| flat across the whole range | not identified; the data say nothing about it |
| ragged with several minima | local optima, or the fit at each profile point did not converge; raise the effort |

`profile_likelihood.py` locates each crossing by root finding on refitted profile points, not by interpolating between coarse grid points, which misplaces the interval on a curved profile. It marks an interval as open when it does not close inside the bounds. When a structural problem is flagged, it says that any interval printed for the affected parameters is set by the search bounds, because the profile closes only when another parameter runs into its own bound.

## What to do with a parameter that is not identified

- Report the identified combination (a product, a ratio, a growth rate) and not its parts.
- Fix the parameter from outside knowledge, state the source, and propagate its uncertainty by sampling it from a stated distribution.
- Add data: sample where the sensitivity is, add an experiment that separates the effects, or measure one quantity directly.
- Put an informative prior on it, say the prior carries the result, and show a prior predictive check and a posterior-to-prior comparison.
- Simplify the model until what remains is identified.
- Do not report a point estimate with a tight-looking interval taken from an optimiser that stopped at a bound or inside a flat region.

## Reporting identifiability

For each estimated parameter: structural status (identified, not identified, not checked and how), the profile interval or the statement that it is open, the data window and noise model used, and which fixed values came from where. Predictions that depend on a non-identified parameter need an interval that reflects the freedom, or a statement that they are not determined by the data.

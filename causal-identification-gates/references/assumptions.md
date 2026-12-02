# Assumptions and how to handle them

Every causal estimate rests on assumptions that data cannot fully check. This file covers what to do
with them: write them down, ask the person about the untestable ones, run the checks that can fail,
and say in plain words what remains.

## Functional form can be doing the identifying

Ask whether the estimate would survive a more flexible model. A selection model identified only by
the assumed shape of the error distribution, or an effect read off a linear term when the true
relationship bends, is identification by functional form. Label it. Prefer an argument that rests on
variation in the data (an excluded variable, a threshold, a policy change) and show that the result
does not depend on one distributional choice. Parametric identification is identification inside the
chosen family; if the model is wrong, the estimate need not mean anything.

## Support and positivity

Treated and comparison units must both exist at the covariate values being compared. Where one group
has no units, the estimate extrapolates from the model. Show the overlap, trim or restrict where the
support is thin, and restate the estimand for the retained population. For a continuous running
variable or instrument, check that its range covers what the argument needs.

## Monotonicity

For instrumental variables and local average treatment effects, assume the instrument moves everyone
the same way or not at all. Ask who would move the other way (defiers) and whether a policy could do
that. Indirect evidence: first-stage effects with the same sign across subgroups. An estimate with this
reading is the effect for compliers, not for everyone.

## Point identification and set identification

Point identification pins one value from the assumptions. If an assumption is not credible, one honest
alternative is to report an identified set (a range consistent with weaker assumptions) and show
how much each added assumption narrows it. Confidence intervals for the set and the sampling
uncertainty are different things; report which one a statement is about. Bounds that include zero say
nothing about sign, and that is a finding. Computing bounds belongs to `robustness-and-sensitivity-analysis`.

## The user checkpoint for untestable assumptions

Untestable assumptions are the person's to confirm, not the model's to assume. For each one:

1. State it in one sentence in terms of their setting ("no factor that moved both the lottery draw and
   later earnings except through enrolment").
2. Say why it matters: what bias results if it fails, and in which direction when that is knowable.
3. Ask whether they can defend it, and what they would say to a skeptical reviewer.
4. Record the answer in the gate as `pass` with their stated argument, `caveat` if they hold it
   with doubt, or `fail` if they cannot defend it. Do not enter `pass` on silence, and do not accept
   "it is standard in this field" as the argument.

If the person is not available, leave the item open. An open item blocks causal wording.

## What a refutation result means

| Result | Reading | Wording |
|---|---|---|
| The check could have failed and did not | The assumption survives this test | "not contradicted by" |
| The check failed | The assumption or the estimate is in doubt | the item fails; list it first |
| The check had too little power to fail | It says little | a caveat that names the power |

A pass is "not refuted", never "proved". Run each check once, with the settings fixed beforehand.
Re-running with other bandwidths, windows or placebo dates until one passes is a search, and its result
no longer counts as a test (see `robustness-and-sensitivity-analysis` on inference after a search).

## Triangulation

Where designs with different weaknesses are available, run more than one and compare. A result that
holds under a randomised comparison, an instrument and an adjusted observational estimate is stronger
than the same number three times, because each design closes a threat the others leave open. Agreement
between designs with the same weakness (two observational adjustments for the same missing confounder)
adds little. Disagreement is information: report it, and say which design's assumption is more
credible and why.

## Falsification tests that should show no effect

Use effects that the causal story says must be zero:

- A negative-control outcome: an outcome the exposure cannot cause but the same confounders affect.
- A negative-control exposure: a similar exposure with no causal route to the outcome.
- An outcome measured before the treatment (the effect should be nil).
- Units that should not be affected (those far from a threshold, outside the policy area).
- A placebo treatment date, or a placebo cutoff, in the pre-period.

A non-zero result points to confounding or a design flaw. A zero result is weak comfort: it only
shows this confounding path is absent, and only when the control shares the confounding structure of
the real comparison.

## What to say at the end

Name the assumptions that carry the claim, say which are testable and what was done to test them,
and give the wording the evidence supports: causal, causal with stated caveats, associational, or
descriptive.

<!-- Adapted for Biorouter from glebis/claude-skills, rigorous-experiments/ (SKILL.md and references/design.md,
     statistics.md, data-validation.md, lead-investigation.md) at commit 6ad40256007c8085389440616fb3bfdc63cdbe61.
     Licence: MIT, Copyright (c) 2025-2026 Gleb Kalinin. Licence text is in LICENSE-UPSTREAM at the skill root.
     The scripts are in scripts/n_of_1/, adapted from the same source; each says what changed.
     Not taken: explorer.py (a web viewer), dist.zip, and the tie-in to the author's own personal data sources. -->

# Single-person and wearable time-series designs (n-of-1)

For a study of one person or a handful of people, followed over days or weeks: a self-tracking sleep and
screen-time series, a wearable stream, a diary, a symptom log, a single patient with an ABAB or randomised
crossover design. The statistics are different from a cohort's: there is one unit, the observations are
serially correlated, and the number of independent observations is much smaller than the number of rows.
The result describes that person, and generalising it is a separate and weaker claim.

Scripts (numpy only; see their docstrings): `scripts/n_of_1/perm_stats.py` (exact circular-shift tests, event
and break contrasts, Benjamini-Hochberg with a declared family size, an AR(1) prewhitened correlation) and
`scripts/n_of_1/lint_experiment.py` (an AST linter for the habits below). `examples/n_of_1/` has a script that
passes the linter, one that fails it, and the expected findings. `python3 -I scripts/n_of_1/lint_experiment.py
--self-test` runs both.

## Pick the design

| Design | Use when | Core analysis |
| --- | --- | --- |
| Randomised N-of-1 crossover (periods in random order, washout, repeated) | A stable condition and a treatment with quick on and off effects | Paired comparison of periods, or a mixed model over periods; report with the CENT 2015 items |
| ABAB or reversal | Behavioural or reversible interventions | Level and trend change at each phase change; exact permutation over allowed phase changes |
| Multiple baseline | Irreversible effects, several behaviours or settings | Staggered start times, compared across series |
| Observational wearable or diary series | A natural exposure, such as screen time, light, an event | Lagged association and event study with exact permutation tests, as below |

Randomise whenever an intervention is under your control, from a recorded seed, and write the generated
schedule into the protocol, not only the seed.

## Design before data: the pre-registration block

Write this into the script's docstring before the first look at outcomes, and the linter will check it:

1. **Hypotheses**, directional, with what a positive and a null result would each mean (if a null teaches nothing,
   redesign).
2. **The tests**: predictor, outcome, lag, statistic and permutation scheme for each, five to ten at most per family.
3. **The family size, `m = <number>`**, fixed now as a literal. Never `len(tests)`, which makes the correction
   follow the results. Confirmatory families (one to five tests of things to be believed) stay separate from an
   exploratory sweep.
4. **Thresholds**: for example, confirmatory when the exact q-value is below 0.10, a lead when only p is below 0.06.
5. **Power sanity.** With n paired days, an approximate two-sided test at 80% power detects a correlation of about
   `tanh(2.8 / sqrt(n - 3))`: 0.21 at n = 180 and 0.15 at n = 365. Serial correlation, missing days and multiplicity
   all lower the effective power, so treat these as ceilings. At 20 to 30 sessions only a very large correlation is
   detectable, and the smallest possible exact p is 1 / n.
6. **A positive control**: one effect the instrument must detect (a documented move, a vacation, a dose). If it does
   not fire, a null elsewhere is void.
7. **A negative control**: an outcome the predictor must not move, or placebo dates. A predictor that "works" there
   is measuring confounding or instrumentation.

A broad sweep (every marker against every outcome) at small n produces leads at the chance rate and none survive
correction. Prefer small, theory-tagged confirmatory families; run any sweep as explicitly exploratory, and report
its p-value histogram (is the leftmost bin above the uniform line?), not a list of leads. The number of leads is
compared with `0.06 x number of tests`, the count expected by chance.

## Validate the data source first

Each item has silently corrupted a real analysis.

1. **Zero versus missing.** A day with no events is a real zero, not a missing day. Build the full calendar and
   fill expected keys explicitly; a dictionary built from counters drops the zeros.
2. **Degenerate units and leverage.** A near-empty day or session makes every rate exactly zero and sits at the
   corner of a scatter as a maximum-leverage point that can carry a correlation. Drop units below a sensible size
   before analysis and look at the scatter. A "size" variable that does not really vary is not a covariate.
3. **What one row means** (deduplication). A unique key can turn "visits per day" into "new pages per day".
4. **Category matching** by substring. Match on specific tokens and compare per-category counts with raw counts.
5. **Time zones and day boundaries**, and travel. Establish the convention before computing hour-of-day or day features.
6. **Retention.** If the source expires data, harvest first and analyse later.
7. **Coverage per field**, month by month. Fields appear and vanish with app or firmware versions.
8. **Mixed formats.** Standardise within a format when exports differ.
9. **Silent exclusions**: count every dropped row by reason.
10. **Instrumentation breaks versus life breaks**: device non-wear, firmware or app changes and sync outages on the
    date of an apparent change mean the change is flagged, not interpreted.
11. **Identifier drift** in names, hosts and ids.
12. **Missingness mechanism**: correlate the observed-or-missing indicator with the key series. Days that are missing
    because of the state being studied bias complete-case results (`references/missing-data.md`).
13. **A positive control** as above.

Write a short validation note: rows, window, per-field coverage, exclusion counts, time zone, positive-control result, and
the measures that are safe to design against.

## Conduct

- **Exact permutation, not sampled.** For lagged associations, `exact_circ_p(x, y)` enumerates all circular shifts of the
  full calendar series and re-applies the joint missingness mask at each. A session sequence of n = 19 has 18 shifts,
  so the smallest honest p is about 0.05; sampling 2,000 random shifts invents precision. If the shift universe is too small
  the function returns `None` for p and the test is reported as unpowered.
- **Full calendar, gaps as gaps.** Shifting a series with the gaps removed breaks the timeline; `t + 1` must mean the next
  calendar day, not the next row.
- **Events.** `exact_event_diff(indicator, values, step=7)` contrasts days with and without an event in SD units; the
  indicator is a pure 0/1 series (missingness lives in the outcome only), and a weekly step keeps weekday structure.
- **Breaks.** `break_diff(values, cut)` compares the level change at a known date with the same change at every other
  non-wrapping cut point.
- **Multiplicity.** `bh(tests, m=<literal>)`, with `dependent=True` (Benjamini-Yekutieli) for strongly dependent tests such
  as several lags of one series. Keep q-values at full precision and round only for display.
- **Trends.** Circular shifts preserve each series' own autocorrelation but a shared trend still makes a correlation look
  real. Report `prewhitened_r` (AR(1) residuals) and a stationary bootstrap beside the exact p; a claim that dies under
  prewhitening was a shared trend. Use differenced series, not levels, for lead-lag questions.
- **Stratify before pooling** (a Simpson check): within group (therapy versus coaching, weekday versus weekend) and within
  regime (before and after a known change). A pooled correlation can hide opposite signs inside groups.
- **A control can re-describe a finding.** When a covariate removes an effect, check its correlation with the predictor.
  A high correlation means "mechanism ambiguous", not "the effect was fake"; report the decomposition.
- **Series scope is part of the test.** A lagged "t + 1" means the next unit in the series the hypothesis is about. Pooling
  two series and lagging by row once flipped a sign. When recomputing an earlier result, first reproduce a stored number on
  the chosen scope, then run the test.
- **Residualise-then-permute** is an approximation that is anti-conservative; acceptable for a null result, but refit in each
  permutation for a positive claim.

## Triage leads, honestly

A lead (p below the lead threshold but not confirmed) gets three cheap checks, and passing them makes it a candidate for a
prospective test, never a finding: **leave-one-out** (does the sign hold and does the size stay above half when each point
is dropped?), **direction** (for a lag claim, compare forward and reverse lags), and **gradual or step** (a trend has slopes
of the same sign in both halves; opposite signs mean a step in disguise). Consolidate same-direction leads into one composite
rather than counting each as a new finding. A robust lead at small n is still underpowered.

Statuses are fixed words: **confirmed** (passes the pre-registered exact threshold), **lead**, **null** (with adequate power,
a finding), **descriptive** (post hoc or diagnostic). A status change is recorded with its reason, never edited silently.

## Reporting

- Plain words first; each statistic carries its meaning inline; define r, p, q and n once per report.
- For every effect you defend, give an uncertainty interval from a bootstrap or a permutation, not only a p.
- Results files hold statistics, rates and scores only. Raw text, audio or identifiers never go into an output file or an
  outside service. Serve any local viewer on the loopback address only.
- List the caveats: one person; the trend and seasonality handling; the missing days; any instrumentation change.
- Say what the result is not: not a claim about other people, and not causal unless the design (randomised crossover, a
  controlled reversal) supports it.

# Exhibits: regression tables and figures that survive a referee

Adapted for Biorouter from `aer-tables-figures` (its SKILL.md and exhibit
cookbook), the exhibit and cross-check advice in `aer-statspai` and the reporting
advice in `aer-robustness`'s robustness menu, all by Bryce Wang
(brycewang-stanford/AER-Skills, MIT, commit 85eae99; see `LICENSE-UPSTREAM`).
The conventions are rewritten in Biorouter's words. The two-engine check follows
`aer-statspai`'s advice to cross-check a headline number against a reference
implementation, and the robustness master table follows the robustness menu's
one-table, one-row-per-check advice. The other named patterns (IV triplet, design
horse race, multi-outcome table, stacked panels, the controls footnote, the
mixed-magnitude trap) are Biorouter's own write-up of common practice, not copied
from a file at the pin. Journal-specific rules in the source are not carried
over; check the target journal's current instructions.

## What a table must say

Readers of an empirical paper look at the tables first, so each one is a claim
with its own evidence. One claim per exhibit.

Layout: caption above a table and below a figure; horizontal rules only (top,
header, bottom), no vertical rules; numbered columns; a header row naming the
dependent variable; the coefficient and, directly under it in parentheses, its
standard error; indicator rows (Controls, Unit fixed effects, Year fixed effects,
Sample) in place of burying the specification in a note; the number of
observations and a fit statistic in every column; the first-stage statistic in
every IV column.

Columns run from the plainest specification to the richest, 3 to 7 of them, with
the coefficient of interest on the same row throughout. Use readable labels
("Log wage", not `lnwage`). Pick one star convention for the whole paper and
state the thresholds once; letters instead of stars are fine, mixing is not.
Report magnitudes and interpret them against the outcome's mean, not only
significance.

The note states, in sentences: the estimator, the standard error type and the
level and number of clusters ("clustered by state, 48 clusters", never bare
"robust"), the correction used when clusters are few, the star thresholds, the
sample and its period, the source and its vintage, and why N varies across
columns if it does.

```
Notes: Each column reports [estimator] estimates of [equation or design].
Standard errors in parentheses, clustered at the [level] level ([k] clusters).
Sample: [definition], [period]. Source: [dataset, vintage]. [Star thresholds].
```

## Figures

Vector output (PDF or SVG) for production, labels readable at the printed width,
sans-serif at 9 points or larger, no three-dimensional or pie charts, nothing
that does not carry information. Never encode by colour alone: it must read in
grayscale and for colour-blind readers, so vary marker or line type as well.
One claim per figure; split panels instead of overlaying six lines. Every figure
has a note stating the estimator, the omitted reference category, the interval
type and coverage, the sample restrictions and N (observations or clusters); a
note that says only "see text" is useless. Coefficient plots beat tables when the
reader must compare eight or more specifications. Event-study plots follow the
conventions in `event-studies-r.md` and always show the pre-period.

## Patterns worth naming

**IV triplet.** Put the ordinary least squares estimate, the first stage and the
reduced form beside the two-stage estimate (the second stage), in that order, for
the same sample. The first stage and the reduced form are the evidence a reader
can check without trusting the exclusion restriction; never hide the reduced
form. Report an effective first-stage statistic and Anderson-Rubin intervals when
the instrument may be weak, not a pass mark of 10.

**Design horse race.** When several designs or estimators answer the same
question (TWFE, Callaway and Sant'Anna, imputation; or OLS, IV, matching), show
one row each in one panel, same sample and outcome, with the headline estimate in
the first column for direct comparison and the sample-size change flagged per
row. Say which one is the preferred specification and why before the reader asks.

**Multi-outcome table.** One outcome per column, one specification, and a column
or row of adjusted p-values (Romano-Wolf for correlated outcomes; Bonferroni or
Holm if few). The family of outcomes is fixed before looking; state its size.

**Stacked panels.** When two outcomes or two samples share a layout, use Panel A
and Panel B inside one table with shared column headings, so the specification
labels appear once. Every panel carries its own N.

**Robustness master table.** One table, main text: each row is one check (drop a
control, alternative outcome definition, alternative estimator, drop the largest
unit, balanced panel), the first column is the headline estimate repeated, and the
note says what changed. Put grids and long variants in the appendix. A check that
shares the identifying variation of the main result is not independent evidence;
do not count it as a fifth confirmation. For sensitivity curves, honest bounds and
specification curves, see `robustness-and-sensitivity-analysis`.

**The controls footnote.** In a table that shows only the coefficient of interest,
or one that shows controls too, add a sentence that the coefficients on controls
are not estimates of their own causal effects (the "Table 2 fallacy": each control
needs its own identification argument, and adjusting for a mediator of one
control's effect biases it). Prefer to leave controls out of the main table.

**Mixed-magnitude precision trap.** One decimal format across rows of very
different scale either rounds a small coefficient to 0.000 or prints noise digits
on a large one. Fix the units instead of the format: rescale the variable (per
thousand dollars, per standard deviation), say so in the stub, then print each
number to 2 or 3 significant digits of its standard error. Never let rounding
change the sign or order of magnitude a reader sees.

**Two-engine headline check.** Estimate the headline coefficient and its standard
error in a second, independent implementation (R `fixest` against Stata `reghdfe`
against `pyfixest`) and require agreement to the precision printed; record the
tolerance used and the versions. Agreement across engines is cheap robustness
and catches silent defaults (singleton dropping, small-sample corrections,
clustering). Some convenience estimators carry a validation status; do not use an
estimator that is only API-stable as the main specification without this check.

## Export

Write tables from code, never by hand. Stata: `esttab` or `etable`. R:
`fixest::etable` (with an AER-like style available through `style.tex`) or
`modelsummary`. Python: `pyfixest.etable` (types `"tex"`, `"md"`, `"docx"`, among
others). Whatever the tool, the output must match the layout above, and
`replication-package-audit` checks that every table regenerates from the code.

## Before submission

- No vertical rules; captions positioned correctly; one star convention.
- Every note names estimator, standard error, clusters, sample and source.
- Every figure note names estimator, reference period, interval and N.
- N is shown in every column and the changes between columns are explained.
- Figures are vector and readable in grayscale.
- Coefficient order is the same across tables; labels are not variable names.
- Every number in the text matches a cell; `claim-evidence-integrity` checks it.

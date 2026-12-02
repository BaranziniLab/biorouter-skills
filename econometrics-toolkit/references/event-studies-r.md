# Event studies and staggered difference in differences in R

Adapted for Biorouter from the event-study skill by Dariia Mykhailyshyna
(dariia-m/my_claude_skills, MIT, `event-studies/` at commit 4ad3aac; see
`LICENSE-UPSTREAM`). The structure (decision order, estimator by estimator, then
diagnostics) follows that skill. The text is rewritten, two statements in it are
corrected (below), and the permutation test is replaced.

**Not run here.** `fixest`, `did`, `did2s`, `didimputation`, `HonestDiD` and
`bacondecomp` are not installed in the build environment, and no third-party
package was run to write this guide. Calls follow each package's documented
interface; check argument names against the installed version
(`?att_gt`, `?sunab`, and so on). The claim that matters most here, that plain
two-way fixed effects goes wrong when units adopt at different dates, is checked
offline by `scripts/twfe_already_treated_demo.py` (NumPy only, known answer).

## Choose by timing

1. **One adoption date for all treated units.** A two-way fixed-effects event
   study is fine. Estimate leads and lags around the event with one reference
   period (normally the period just before treatment), and cluster at the level
   of treatment assignment.
2. **Staggered adoption.** Use an estimator built for it, and show plain TWFE only
   as a comparison. Why: TWFE averages many two-by-two comparisons, and some of
   them use units that were treated earlier as the control group for units treated
   later. If effects change with time since treatment, those comparisons subtract
   a moving treatment effect, so the weights on some treated cells turn negative
   and the estimate can have the wrong sign.
3. **Treatment switches on and off.** Use `DIDmultiplegtDYN`, which is designed
   for non-absorbing treatment; the others assume an absorbing treatment.

## A correction to a common pitfall

A frequent summary says the staggered-adoption problem is the use of
*not-yet-treated* units as controls. That is wrong. A unit that has not yet been
treated is a valid control for a unit treated earlier, provided there is no
anticipation and parallel trends hold between them; two of the robust estimators
below use exactly that group. The problem is **already-treated controls**:
treated units that still carry their own, possibly growing, treatment effect.
Say it that way, and decide the control group (never-treated, or not-yet-treated)
as a design choice with its own assumption, not as a defect.

## The estimators

| Estimator | R call | Control group | Needs |
| --- | --- | --- | --- |
| Callaway and Sant'Anna | `did::att_gt()`, then `aggte(type = "dynamic")` | `control_group = "nevertreated"` or `"notyettreated"` | A column with the first treated period, 0 for never-treated |
| Sun and Abraham | `fixest::feols(y ~ sunab(cohort, period) \| unit + year)` | Never-treated or last-treated cohort | Never-treated coded with a cohort value far outside the sample years (the `fixest` documentation uses 10000); read `?sunab` |
| Borusyak, Jaravel and Spiess | `didimputation::did_imputation()` | Untreated cells (never and not-yet) | Treatment effects imputed from a model fitted on untreated cells only |
| Gardner two-stage | `did2s::did2s()` | Untreated cells | First stage on untreated cells, second stage on residualized outcome |
| de Chaisemartin and D'Haultfoeuille | `DIDmultiplegtDYN::did_multiplegt_dyn()` | Stable units | Allows treatment that turns on and off; check the package for current arguments, older `DIDmultiplegt` syntax differs |

```r
library(did)
cs <- att_gt(yname = "y", tname = "year", idname = "unit", gname = "first_treated",
             data = df, control_group = "notyettreated", est_method = "dr",
             clustervars = "unit", base_period = "varying")
es <- aggte(cs, type = "dynamic")   # event-time path
summary(es); ggdid(es)
aggte(cs, type = "simple")          # one overall ATT
aggte(cs, type = "group")           # by adoption cohort
```

```r
library(fixest)
sa <- feols(y ~ sunab(first_treated_or_10000, year) | unit + year,
            data = df, cluster = ~unit)
iplot(sa)                       # event-time coefficients
summary(sa, agg = "ATT")        # overall effect
```

```r
library(did2s)
g <- did2s(df, yname = "y", first_stage = ~ 0 | unit + year,
           second_stage = ~ i(rel_time, ref = c(-1, Inf)),
           treatment = "treated", cluster_var = "unit")
iplot(g)
```

Run two or three of these and compare the event-time paths. If they agree, say
so; if they differ materially, find out why before choosing one. Different
estimators target slightly different weightings (by cohort size, by calendar
time, by event time), so state the aggregation.

Practical limits: Sun and Abraham needs a never-treated or last-treated group;
Borusyak, Jaravel and Spiess rests on parallel trends in levels for the untreated
potential outcome; with no never-treated units, periods after the last adoption
have no untreated unit left and some estimators cannot identify effects there (the
demo script shows the imputation estimator losing those cells).

## Reference period and identification

- Drop one pre-treatment period (`-1`) and say so. Its coefficient is zero by
  construction, not a finding.
- A fully saturated TWFE event study without a never-treated group cannot include
  every relative-time dummy: they are collinear with the unit and time effects, so
  drop at least two of them and treat the long-run trend with care (Borusyak,
  Jaravel and Spiess; Sun and Abraham).
- Bin or trim distant relative periods that few units contribute to; count units
  per relative period before plotting.
- Check the panel: unbalanced panels change which cohorts fill which event times.

## Pre-trends, honestly

A flat pre-period is necessary, not sufficient, and a non-significant pre-trend
test does not establish parallel trends. Roth (2022) shows that conditioning on
passing a pre-test biases what follows and that such tests often have low power;
report the event study whether or not it "passes", and examine the power against
violations of the size that would matter (the `pretrends` R package of Roth
does this). Then show how much a violation could matter with `HonestDiD`.

```r
library(HonestDiD)
# betahat and sigma: the pre-period coefficients (reference period left out)
# followed by the post-period coefficients, in event-time order.
originalResults <- constructOriginalCS(betahat = betahat, sigma = sigma,
  numPrePeriods = n_pre, numPostPeriods = n_post)
rm <- createSensitivityResults_relativeMagnitudes(
  betahat = betahat, sigma = sigma,
  numPrePeriods = n_pre, numPostPeriods = n_post,
  Mbarvec = seq(0, 2, by = 0.5))
createSensitivityPlot_relativeMagnitudes(rm, originalResults)
```

`Mbar = 0` is exact parallel trends; `Mbar = 1` allows the post-period change in
the violation to be as large as the largest change between consecutive
pre-period coefficients. If the interval excludes zero at
`Mbar = 1`, the conclusion holds against violations that size. The smoothness
version (`createSensitivityResults`, grid `Mvec`) bounds how fast the trend
violation may bend. The full sensitivity toolkit (breakdown values, specification
curves, honest inference after a search) belongs to the
`robustness-and-sensitivity-analysis` skill when it is installed; this guide stops
at what an event study needs.

## Diagnostics

- **Goodman-Bacon decomposition** (`bacondecomp::bacon(y ~ treatment, data,
  id_var, time_var)`, balanced panel with a 0/1 treatment): lists every two-by-two
  comparison with its weight. Large weight on "later versus earlier treated"
  comparisons, with estimates unlike the clean ones, means TWFE is contaminated.
- **Placebo timing**: move treatment earlier by a few periods using only data
  before the real treatment and test for an effect.
- **Placebo outcome**: run the design on an outcome the treatment cannot touch.
- **Covariate event studies**: run the same design on pre-determined covariates.
- **Few treated clusters or small samples**: use randomization inference, written
  correctly below, or a wild cluster bootstrap.

### Permutation inference that respects the design

Shuffle the treatment-assignment object, not the rows. For staggered adoption the
object is the adoption date of each unit (never-treated included), moved between
units as a whole; then rebuild the treatment indicator and event time from the
shuffled dates and re-estimate. Shuffling a treated flag while leaving each
unit's original adoption date in place gives a null distribution that no longer
resembles the real assignment.

```r
set.seed(1)
units  <- unique(df[, c("unit", "first_treated")])
stat   <- function(d) coef(feols(y ~ treated | unit + year, d, cluster = ~unit))["treated"]
obs    <- stat(df)
draws  <- replicate(999, {
  shuffled <- units; shuffled$first_treated <- sample(units$first_treated)
  d <- merge(df[, setdiff(names(df), "first_treated")], shuffled, by = "unit")
  d$treated <- as.numeric(d$year >= d$first_treated)
  stat(d)
})
p <- (1 + sum(abs(draws) >= abs(obs))) / (1 + length(draws))
```

(Use a robust estimator in place of `stat` when effects are heterogeneous.) The
`+ 1` terms keep the p-value above zero. Randomization inference answers "how
unusual is this estimate under random assignment of timing", which is the right
question only when assignment is plausibly random; say that.

## Plotting

Points with vertical error bars at each event time, not a ribbon, a horizontal
line at zero, a vertical line between the last pre and first post period, the
reference period marked, intervals named in the note (pointwise, or uniform for
the bootstrap bands in `did`). Colour-blind safe colours and distinct shapes when
estimators share a panel; facet instead of overlaying more than three. Notes and
captions: `exhibits.md`. Figure styling: the `ggplot-visualization` skill.

## Power

Event studies are often underpowered for the effects people care about. Before
fitting, compute the minimum detectable effect from the number of treated units
and clusters, the pre-period noise and serial correlation (simulate from the
pre-period residuals with the actual assignment structure). A formula that
ignores the staggered timing will flatter the design.

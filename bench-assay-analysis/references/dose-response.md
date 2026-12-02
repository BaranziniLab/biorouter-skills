# Concentration-response fitting

> **Source.** The data-preparation table, the parameter meanings and the quality traps are adapted from the ToolUniverse `tooluniverse-dose-response` guide (Apache-2.0, Shanghua Gao and the ToolUniverse team), rewritten in Biorouter's words. The ToolUniverse runtime is not used. `scripts/dose_response.py` and `scripts/_fit.py` are Biorouter's own fitters; no upstream code ships here. Where this page differs from the guide, the difference is listed at the end.

Turn concentrations and responses into a potency, a slope and an efficacy, with an interval that says what was measured.

## The model

`y = yinf + (y0 - yinf) / (1 + (x / c)^h)^f`, fitted on log10 concentration.

- `y0` is the response as concentration goes to zero, `yinf` as it goes to infinity. They are named by position, so an inhibition curve (high to low) and an activation curve (low to high) are the same model.
- `h` is the Hill slope (above 0). `f` is the asymmetry: 1 gives the 4PL, and the 5PL frees it.
- The **relative EC50** (relative IC50 for inhibition) is the concentration halfway between the fitted plateaus. For the 4PL it is `c`. For the 5PL it is `c * (2^(1/f) - 1)^(1/h)`, which the script reports; `c` itself is not the EC50 when `f` differs from 1.
- The **absolute EC50 or IC50** is the concentration where the curve crosses a response level you name (for example 50 on a percent scale). It differs from the relative value whenever the plateaus are not 0 and 100. Say which one you report. `--absolute-level` computes it, and refuses when the crossing lies outside the tested range or the curve never reaches the level.

## Preparing the data

| Issue | What to do |
| --- | --- |
| Units | One concentration unit for every row; the potency comes back in it. `--conc-unit` is required so the unit is written into the result. |
| Scale | Give linear concentrations. The fitter takes logs. |
| Concentration 0 | Not fitted (log of 0). The script lists the rows. Use the vehicle wells to normalise upstream, or fix `y0` with a stated reason. |
| Normalisation | `percent = 100 * (raw - blank) / (control - blank)`. Raw signal also fits; the plateaus are then in raw units. State the normalisation. |
| Replicates | Wells at one concentration are fitted as separate points. That makes the interval describe the wells of one run. For the repeatability of a potency, run independent experiments and give an `experiment` column: each is fitted alone and the log10 EC50 is summarised across them. |
| Coverage | Six or more distinct concentrations that span both plateaus, with several near the midpoint. The script flags fewer than six and any plateau that is not reached. |

## Intervals and what they mean

- 4PL: the interval of the relative EC50 is a **profile likelihood** interval (the data's own shape, asymmetric on the log scale, open on a side the data do not bound). For the shipped noisy file it matches R's `confint(nls)` to four digits (`known-answers.md`).
- 5PL and absolute EC50: a Wald interval on the log10 scale with t quantiles, from the delta method. It is symmetric on the log scale and can be too narrow when the data are thin.
- Several experiments: a t interval on the mean log10 EC50 across experiments, only when 3 or more experiments give a reportable value.
- r squared is printed as `r_squared_descriptive`. A high value does not make an incomplete curve trustworthy, and it is never a pass mark.

## Constraints

Fix a plateau only when controls define it (for example 100 and 0 after normalising to vehicle and to a full-inhibition control), and write the constraint in the report. `--fix-y0`, `--fix-yinf` and `--fix-h` do this. Fixing a plateau to rescue a curve that does not reach it is a result of the choice, not of the data. Weighting (`--weights 1/y`, `1/y2`) is for responses whose spread grows with the signal; say why and fit both ways if unsure.

## Model comparison

`--compare` fits 4PL and 5PL, gives AICc for each and the nested F test. A difference under 2 AICc units does not distinguish them. With under about 10 points the 5PL is rarely supported. Report the model chosen before looking at which gives the lower potency.

## Comparing two compounds

`--parallel` fits the groups with shared plateaus and slope and separate EC50 values, tests parallelism by F test against separate fits, and gives the ratio of EC50 values with a t interval. A ratio is a relative potency only when the curves are parallel; the script adds a finding when the parallelism test fails at 5 percent. Two curves of different slope have a potency ratio that depends on the response level, so report it at a named level or not at all.

## Traps

- **No plateau.** If responses do not flatten at both ends, `y0`, `yinf` and the potency are extrapolated. The script flags a plateau with more than 10 percent of the span remaining at the end of the tested range, and refuses to print an EC50 that falls outside the range. When the potency is withheld, its log10 value, standard error and interval are null too, a parameter that hit its bound prints no value, and the remaining plateaus and slope carry an `unreliable` label.
- **Few points near the inflection.** A fit can converge on a value with a high r squared and no information. Check the interval, not r squared.
- **Biphasic or bell-shaped data.** A monotone model cannot describe them. Do not force one EC50; report the shape and fit a model chosen for it.
- **IC50 is not Ki.** An IC50 depends on substrate or ligand concentration. Convert with the stated mechanism (`enzyme-kinetics.md`, Cheng-Prusoff), or call it an IC50.
- **Potency is not efficacy.** A more potent compound can be a partial agonist. Report `y0`, `yinf` and the potency together.
- **Hill slope at a bound** (0.05 or 20) means the data do not determine it. The script says so.

## R equivalent

```r
# drc (Ritz et al. 2015) is the usual R tool; base nls gives the same 4PL fit
library(drc)
m <- drm(response ~ concentration, data = d, fct = LL.4(names = c("h", "yinf", "y0", "EC50")))
summary(m); ED(m, 50, interval = "delta")
# absolute 50 on a non-0/100 scale: ED(m, 50, type = "absolute")
```

drc's `LL.4` slope sign is the opposite of this page's; check the signs before comparing. This skill's scripts were checked against base `nls` and `confint`, since drc was not installed on the machine used.

## Where this page differs from the ToolUniverse guide

The guide's tool calls (`tu run DoseResponse_...`) are not used. The guide fits with a Wald interval of plus or minus 1.96 standard errors on the linear EC50 and gates quality by r squared (0.90, 0.95); this page uses profile and t intervals on the log scale and does not gate on r squared. The guide drops rows with a non-numeric value; the scripts stop and name the row. The guide's replicate advice ("average, or pass all points") is replaced by the experimental-unit rule. Five-parameter fits, fixed plateaus, absolute levels, the parallel-curve comparison and the experiment summary are additions.

## References

Sebaugh JL. Guidelines for accurate EC50/IC50 estimation. Pharm Stat 2011;10:128-134. Ritz C, Baty F, Streibig JC, Gerhard D. Dose-response analysis using R. PLoS ONE 2015;10:e0146021. Gottschalk PG, Dunn JR. The five-parameter logistic: a characterization and comparison with the four-parameter logistic. Anal Biochem 2005;343:54-65. Gadagkar SR, Call GB. Computational tools for fitting the Hill equation to dose-response curves. J Pharmacol Toxicol Methods 2015;71:68-76. These were cited from memory of the literature and not re-read here; check the details before quoting.

# Item response theory, adaptive testing and differential item functioning

Use this guide when item-level behaviour matters: calibrating an item bank, building a short
form, scoring on the latent scale with a standard error, checking whether items work the same
across groups, or planning a computer adaptive test (CAT). For internal consistency and
factor structure see `SKILL.md`.

Structure and the model comparison table follow the item response theory and adaptive testing
parts of the assessment-design guide of **research-plugins** (Wentor AI, MIT); the code and the
DIF workflow are written for Biorouter. Textbooks: Embretson and Reise (2000), de Ayala (2022),
and Chalmers (2012) for the `mirt` package. See `LICENSE-UPSTREAM`.

## The runnable example

`scripts/irt_dif_example.R` fits a graded response model to invented five-category items,
checks fit, prints parameters and test information, scores people, and runs likelihood-ratio
DIF with anchor purification. It was run with `mirt` 1.48 on invented data; replace the
simulation block with your item data frame and grouping variable. Packages for CAT
(`mirtCAT`, `catR`) were not run for this guide.

## Choosing a model

| Model | Parameters | Use when |
| --- | --- | --- |
| Rasch (1PL) | Difficulty only; discrimination equal | Measurement principles matter (sum score sufficiency) and the data accept equal slopes |
| 2PL | Discrimination and difficulty | Binary items with unequal discrimination, the general-purpose default |
| 3PL | Adds a lower asymptote for guessing | Multiple-choice ability items; needs large samples and often priors |
| Graded response | Discrimination and ordered thresholds | Ordered categories such as Likert items and symptom frequencies |
| Generalised partial credit | Slope and step parameters | Ordered categories scored by steps; an alternative to graded response |
| Nominal | Slope and intercept per category | Distractors or categories carry information |

The discrimination parameter `a` is the slope of the item curve at its steepest; the
difficulty or threshold parameters `b` are the trait levels at which a category becomes more
likely than the one below. IRT parameters belong to the model and the sample's scale
(trait mean 0, SD 1 by default), so compare them across studies only after linking.

## Assumptions to check, in this order

1. **Dimensionality.** One dominant dimension (or the dimensions the model specifies).
   Check with a parallel analysis or the fit of a one-factor model on polychoric
   correlations, the limited-information fit statistics (`M2` with `type = "C2"` for ordinal
   items, RMSEA and SRMSR), and, if two or more dimensions are plausible, a bifactor or
   multidimensional model and the share of common variance on the general factor.
2. **Local independence.** Residual correlations between items (Q3 or the local dependence
   statistics) should be small; a pair that stands out is a duplicated stem, a shared
   passage or a method effect. Remove one, merge them into a testlet, or model the
   dependence.
3. **Monotonicity.** Higher trait, higher expected score. Nonparametric checks (`mokken`)
   find items that break it.
4. **Item fit.** `itemfit()` with `S_X2` (and its RMSEA) flags items whose observed
   responses do not follow the model; with many items some flags are chance, so look at the
   effect size and the plotted curve.
5. **Sample.** Several hundred respondents for a 2PL or graded response model, more for 3PL
   or multidimensional models, with responses in every category of every item. Collapse
   categories nobody uses.

## Information and measurement precision

Each item contributes information about the trait where its curve is steep. The test
information function sums them; the standard error of the trait estimate at a given level is
`1 / sqrt(information)`. Use it to say where the scale measures well, instead of a single
reliability: a scale that is precise near the middle and poor at the extremes cannot track
change in very ill or very well people (the ceiling and floor problem). A reliability can be
computed from the information (empirical reliability of the scores), and it is for the
sample and scoring method used.

## Short forms

Choose items to give the information you need where you need it (near a clinical cut point
or across the range), subject to content balance, not simply the highest slopes. Check that
the short form's scores correlate highly with the full bank's (above about 0.95 for
interchangeable use), that content coverage is kept, and that precision at the target range
is acceptable. Re-estimate in a new sample if the short form will be used on its own.

## Computer adaptive testing

A CAT picks the next item from a calibrated bank based on the current trait estimate.

1. Start from a prior (or a fixed first item), then repeat: select the unused item that gives
   the most information at the current estimate (or by another criterion), present it, update
   the estimate (EAP or maximum likelihood), and test the stopping rule.
2. Stopping rules: a fixed length, a standard error below a target (an SE of 0.30 on the z
   metric is 3 points on a T-score metric with SD 10; choose by use), or a
   time or item cap. A minimum length protects against stopping on a lucky streak.
3. Constraints: content balancing so each domain is represented, exposure control (a maximum
   exposure rate per item, randomesque selection, or a-stratified selection) so a few items
   are not overused, and a plan for items that stop working.
4. Before use: simulate the CAT on the calibration data and on simulated people over the
   trait range, and report the mean number of items, the distribution of the standard error
   and the correlation with the full-bank score. Pilot with real respondents.

The `mirtCAT` and `catR` packages implement these designs. Treat their defaults as starting
points to review, not as a validated procedure.

## Differential item functioning (DIF)

An item shows DIF when people with the same trait level but different group membership have
different chances of a response. It is a statistical flag, not a finding of bias on its own.

1. **Establish structure and invariance of dimensionality** in each group first.
2. **Pick a method.** Likelihood-ratio tests in a multiple-group IRT model (the example),
   ordinal logistic regression with a matching total score (`lordif`, `difR`), and, for
   binary items, Mantel-Haenszel (`difR`). Test uniform DIF (difficulty differs) and
   non-uniform DIF (discrimination differs) separately or together.
3. **Control the error rate.** Many items mean many tests: adjust (Holm or false discovery
   rate), and report both adjusted and raw values.
4. **Purify the anchor.** An item with DIF contaminates the matching variable and can make
   clean items look flagged. Free the strongest flagged item, test the others against the
   rest, and repeat until the set stops changing. The example shows this.
5. **Look at size, not only significance.** With large samples trivial DIF is significant.
   Plot the item curves for each group, compute the difference in expected item score or in
   expected total score across the trait range, and use a pre-specified size threshold (for
   example the effect size classes of the method used).
6. **Decide with content.** Review the wording with people from the groups. Options are to
   keep the item and report the effect, to revise it, to drop it, or to give the groups
   separate parameters for that item (partial invariance) and say that scores are then
   comparable only through the anchor items. Scores compared across groups with unexamined
   DIF are not on a shared scale.

Large DIF across many items is evidence about the instrument, not noise to purify away:
report it.

## Reporting

The model and estimation method and software version; dimensionality and local dependence
checks; item parameters with standard errors and item fit; the information curve and where
the scale is precise; the DIF method, groups, adjustment, purification steps, effect sizes and
the decision for each flagged item; and, for a CAT, the simulation results and the stopping
and exposure rules.

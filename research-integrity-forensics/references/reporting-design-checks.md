# Reporting and design checks for statistics

These checks need no recomputation. They read what a paper says about its design and its statistics and ask whether the reporting hangs together. They use the same finding format as everything else, and nothing here is a statistical reanalysis. A statistician reanalyses the raw data. This reads the paper.

Adapted from the `stats-reporting-audit` skill of the Nature-Paper-Skills collection (itself from the `nature-statistics` skill of Yuan1z0825/nature-skills, Apache-2.0), rewritten as screening checks. See `LICENSE-UPSTREAM`.

## Questions to ask of the text

1. **What is n, and what is the independent unit?** Cells, fields of view, repeated readings, wells, spectra or simulation runs are not independent samples when they come from one animal, donor, culture or batch. A p computed on them overstates precision. Record the unit the paper says it analysed and the unit the design suggests.
2. **Is the analysis built for the design?** Paired, matched, blocked, repeated-measures or nested data analysed with independent tests ignore the dependence.
3. **Do declared and reported statistics match, both ways?** A test declared for every comparison but reported only as a mean difference is a declared-but-unused statistic. A reported p whose test is not declared is the other direction. Map every claim to its analysis and every declared analysis to a claim.
4. **Is there a family of comparisons?** Many genes, time points, panels or contrasts, with only the significant ones reported and no correction or family stated.
5. **Does an interaction claim rest on an interaction test?** "Differs because one effect is significant and the other is not" is not a test of a difference.
6. **Are exclusions and outliers stated?** Points that vanish between a figure and its source data, or exclusions with no rule.
7. **Is the claim scaled to the evidence?** Very small n with strong language and no interval. Association worded as mechanism.
8. **Is anything significance-only?** Stars or thresholds with no effect size, interval or exact p.

## Figure statistics

For each quantitative panel the legend should say what a point, bar, box or line is, what n is and what it counts, the summary (mean and SD, SEM, median and range, interval), the test or model, whether the design is paired, the correction if several contrasts are shown, and exact p or the star thresholds. Bar plots hide the spread and the sample size; where n is small, ask for the points. Box plots need the whisker rule. Dense cell-level violins can look like many independent experiments. Time courses of the same units need a repeated-measures reading. Stars alone are not a definition: ask what test and what correction they stand for.

## How findings read

State the risk, not the motive: "n is given as 412 cells; the methods describe 4 animals; the p values may treat cells as independent." Level 1 or 2 unless a number also fails to recompute. The raw data that would settle it is the per-unit values.

Nothing here fixes the paper's text. Do not invent a missing sample size, test, correction or software version. If the paper does not say, the finding says the paper does not say.

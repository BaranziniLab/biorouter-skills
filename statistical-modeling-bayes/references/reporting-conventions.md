<!-- Adapted for Biorouter from synthetic-sciences/openscience, backend/cli/skills/core/statistical-conventions/SKILL.md
     at commit fea7c5e8c5b710069a765cb07fbfea844440fb6b (Apache-2.0 for the repository, MIT in the skill's own front matter;
     Copyright 2026 InkVell Inc., Synthetic Sciences; authors Ishaan Gangwani and ishaan1124). Licence texts are in
     LICENSE-UPSTREAM at the skill root. Changes: edited and reordered, with many passages kept close to the source; the worked example and every
     number in it are placeholders; set-level readings need the person's agreement and run locally; the rule on overlapping
     error bars was added and is stated correctly; the checklist was reworded, with the set-level reading made conditional
     on the person's agreement and a last item against unsupported numbers. No text from other sources was folded in. -->

# Reporting conventions: choose and report tests the way a careful referee expects

The design and the measurement scale pick the test, never the size of the p-value it
would give. Every reported number travels with what it estimates, its uncertainty, the
assumption it rests on, and the software that produced it.

Facts nobody gave you stay placeholders. In the example sentences below, `<n1>`, `<median>`
and the like mark values to be filled from the person's own output. Do not invent a sample
size, a threshold, a gene set or a software version to make a sentence read smoothly; ask,
or leave the placeholder and say so.

## Choosing the test

1. **Design first.** The same units measured twice (before and after, matched pairs, two methods
   on the same samples) are paired: `scipy.stats.ttest_rel`, `wilcoxon`. Independent groups use
   Welch's `ttest_ind(a, b, equal_var=False)` unless equal variances are a design fact you can
   state, or `mannwhitneyu`. Three or more groups: `f_oneway` or `kruskal`; repeated measures
   across blocks: `friedmanchisquare`, or a mixed model (`references/r-frequentist-models.md`).
   Name the unit of analysis before choosing. Observations nested in a unit (cells within a
   donor, trials within a participant, technical replicates within a sample) are either reduced
   to one value per unit or fitted with a mixed model. Testing nested observations as if they were
   independent inflates n and makes every p-value meaningless.
2. **Scale and distribution.** Ordinal outcomes, heavy skew, small n with outliers, or values
   censored at a bound call for rank-based tests (Mann-Whitney, Wilcoxon signed-rank,
   Kruskal-Wallis, Spearman `spearmanr`, Kendall `kendalltau`). Continuous, roughly symmetric
   data with adequate n use the t family. Look rather than assume: a Q-Q plot, `shapiro` (useful
   for modest n only), `levene` for variances. Say what you looked at.
   Intensity data (proteomics and metabolomics signal, expression values, fluorescence,
   concentrations spanning decades) are compared on the log scale, because a difference of log2
   means is the fold change the question asks about. "Normalised" or "batch-corrected" does not
   mean "log-transformed": values in the thousands are on the linear scale. Decide the scale per
   step, say which scale each statistic used, and when two readings give different calls, run both
   and report the other as a sensitivity analysis.
3. **Ordered categories need a trend test.** Doses, grades, stages and exposure levels: use
   Jonckheere-Terpstra for a continuous or ordinal outcome (R `clinfun::jonckheere.test`,
   `DescTools::JonckheereTerpstraTest`), Cochran-Armitage for a binary outcome
   (`stats::prop.trend.test`; Python `statsmodels.stats.contingency_tables.Table(counts).test_ordinal_association()`),
   Page's L for ordered treatments in a blocked design (`scipy.stats.page_trend_test`). A
   Kruskal-Wallis p says some group differs; it is not evidence of a monotone trend. State the
   scores given to the levels.
4. **Counts and proportions.** `chi2_contingency` (say whether Yates' correction was applied),
   `fisher_exact` when any expected count is below five, `barnard_exact` or `boschloo_exact` as
   more powerful exact options. Odds ratio with interval:
   `Table2x2(t).oddsratio_confint()`; risk ratio: `riskratio_confint()`. Show the 2x2 table itself.
5. **Correlation.** Pearson for a linear relation between roughly bivariate normal variables,
   Spearman otherwise. Give r with its interval (`pearsonr(x, y).confidence_interval()`) and n.
   A correlation of group means is not a correlation of individuals; say which this is.
6. **The field's standard model is the primary analysis.** For the data type in front of you, run
   what a reader of the field expects first and report it as the result: a count model with
   dispersion and shrinkage (DESeq2, edgeR, limma-voom) for RNA-seq counts rather than a t-test on
   log counts per million; a paired or mixed model for repeated measures; Kaplan-Meier with a
   log-rank test and a Cox model for survival; dimensionality reduction before clustering for
   single-cell matrices. A simpler custom test is a sensitivity analysis beside the standard one,
   not its replacement.
   **A set-level reading** (a pathway or gene-set view of a gene-level result) is offered, and run
   only when the person agrees. Run it on the person's machine with a locally stored annotation
   release whose source and version you name. Do not paste gene lists into an online enrichment
   site: a gene list from a patient cohort can be sensitive, and a web service cannot be audited.
7. **The words pick the quantity.** "Strongest", "largest", "most changed" and "top" rank by effect
   size (the correlation, the fold change, the difference). "Most significant" ranks by adjusted p.
   A question about which is strongest is not answered by a p-value ordering, and a "top N" is
   exactly N items.
8. **A threshold is a filter, not a test.** A set chosen by a fold-change or read-count cutoff
   carries a p-value and an adjusted p per element, or it is called a candidate list.
9. **Named sets come whole.** When the question names a gene set or pathway, take it from the
   canonical source and release the person names (or ask which), not a hand-picked subset, which
   answers a different question. Test enrichment against the universe of genes that could have
   been detected, and state that universe.
10. **Scope every definition to the population the question names.** A threshold or median is
    computed within that group, not the whole cohort; a restriction the question implies is applied
    before the analysis; test families are formed within the unit of comparison, one adjustment per
    family.

## Multiplicity

11. Fix the family of hypotheses before looking at results and report its size m. Holm controls the
    family-wise error rate with no extra assumption and is never less powerful than Bonferroni.
    Benjamini-Hochberg controls the false discovery rate and suits screens with many hypotheses.
    `statsmodels.stats.multitest.multipletests(p, alpha=0.05, method="holm")` also takes
    `"bonferroni"`, `"fdr_bh"`, `"fdr_by"` (arbitrary dependence), `"sidak"` and `"hommel"`. Put the
    raw and the adjusted p in adjacent columns of one table, with the method and m in the caption.
    Never show only one of the two.

## Effect sizes and intervals

12. A p-value without an effect size is half a result. Use Cohen's d with the pooled SD, or Hedges'
    g with the small-sample correction; Cliff's delta for rank comparisons (delta = 2U/(n1 n2) - 1
    from the Mann-Whitney U of the first sample, which equals twice the probability of superiority
    minus one); odds or risk ratios for binary outcomes; r itself for associations. Give every effect
    size a confidence interval. Labels such as "medium" need a named threshold source and a note
    that thresholds depend on the field.
13. **Bootstrap** when no formula applies (medians, ratios, differences of AUCs, Cliff's delta):
    `scipy.stats.bootstrap((x, y), statistic, n_resamples=9999, method="BCa", confidence_level=0.95,
    rng=<seeded generator>)`, with `paired=True` for paired data. Older SciPy takes `random_state=`
    in place of `rng=`. Report the number of resamples, the method and the seed.
    `scipy.stats.permutation_test` gives a p for the same statistic.
14. **Overlapping error bars do not decide significance.** Two independent groups with equal
    standard errors: their 95% intervals can overlap by up to about 0.6 of one interval's half-width
    (the margin of error) and the difference still has p = 0.05; intervals that just touch
    correspond to p of about 0.006, not 0.05. Standard-error bars that just touch correspond to p of
    about 0.16, so they are not a test either. For paired or repeated designs bars of the raw groups
    say nothing about the paired difference. Show the contrast with its own interval and test it.

## Reporting

15. Exact p to two significant figures (p = 0.031, p = 0.0042); write `p < 0.001` only below that
    threshold; never `p = 0.000`, `p = 0` or a bare "n.s.". One-sided tests only when
    pre-specified, and say so.
16. Give the test statistic with its degrees of freedom and the sample sizes: t(<df>) = <t>
    (Welch degrees of freedom are fractional; do not round them), F(<df1>, <df2>) = <F>,
    chi-square(<df>) = <x> with N, U = <U> with n1 and n2, W for Wilcoxon, and for a large-sample z
    say whether an exact method or a continuity correction was used.
17. Descriptives per group: n, mean (SD) for parametric comparisons, median [IQR] for rank-based
    ones, the count of missing values and how they were handled (`references/missing-data.md`).
18. Write a complete sentence in this shape and fill every slot from the output:
    "<Group A> exceeded <group B> (median <a> vs <b>; <test> = <statistic>, n = <n1> and <n2>,
    p = <p>; <effect size> = <value>, 95% <interval method> CI <low> to <high>; <adjustment>-adjusted
    p = <p adj> over m = <m> comparisons)."

## A quantity the model constrains

19. When the answer is a feature of a fitted curve (where it peaks, crosses zero, saturates), check
    whether the form you chose fixes that feature by construction before you read the number off it.
    A curve made symmetric about a point puts its extremum there for every dataset; an exponential with
    two parameters puts its asymptote at zero; a model without a phase term puts its maximum at the
    phase you assumed. What the fit reports is then the constraint, not an estimate. Fit the freer
    form, report where the data put the feature with an interval, and use the constrained form only to
    ask whether the data are consistent with the constraint.
20. **Parsimony ranks predictions; it does not say what is identifiable.** AIC and BIC answer whether an
    extra parameter earns its place in a forecast. They do not say whether the quantity you must report
    can be estimated without it. A term that is "not significant" at a dozen points is usually unresolved
    rather than absent. Dropping it deletes the estimate and leaves the assumption in its place. When a
    selection criterion and the reported feature disagree, give the interval from the freer fit and say
    the constrained model is not excluded.

## Checklist before a result leaves the analysis

- [ ] Design named (paired or independent, number of groups, ordered or not); unit of analysis stated.
- [ ] Assumption checks named, not only run.
- [ ] Test named, with library and version taken from the session, not from memory.
- [ ] Raw and adjusted p in one table, with method and m.
- [ ] An effect size with an interval for every comparison.
- [ ] Exact p, statistic, degrees of freedom, n.
- [ ] Seed recorded for any resampling.
- [ ] The field's standard model run as primary; a set-level reading offered and run locally only
      with the person's agreement; any custom test labelled a sensitivity analysis.
- [ ] Rankings by the quantity the words pick; threshold-selected sets carrying p and adjusted p; named
      sets taken whole from a named source; the enrichment universe stated.
- [ ] Every threshold, restriction and family scoped to the population the question names.
- [ ] No sentence carries a number the person's output did not produce.

## Sources

- SciPy statistical functions: https://docs.scipy.org/doc/scipy/reference/stats.html
- statsmodels `multipletests`: https://www.statsmodels.org/stable/generated/statsmodels.stats.multitest.multipletests.html
- Wasserstein and Lazar (2016), The ASA statement on p-values: https://doi.org/10.1080/00031305.2016.1154108
- Cumming and Finch (2005), Inference by eye: confidence intervals and how to read pictures of data,
  American Psychologist 60:170-180 (the error-bar rules above).
- APA Style, numbers and statistics: https://apastyle.apa.org/style-grammar-guidelines/numbers-statistics

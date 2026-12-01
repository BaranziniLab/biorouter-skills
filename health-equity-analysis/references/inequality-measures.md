# Inequality measurement

Use for income, wealth, education or health when the question is how unequal a distribution is
and where the inequality sits. For health, apply the authorisation, privacy and label rules of
the main skill; they apply even though a distribution feels harmless.

## Fix the concept first

If any of these is ambiguous and would change the result, ask once, together: the income or
wealth concept (market, disposable, per household or per person), the equivalence scale, the unit
(person, household), the weights, the currency and price year, and the treatment of zero and
negative values (the Gini and Theil measures here need non-negative values). State the choice and
test sensitivity to it.

## Measures

- **Gini coefficient** from the weighted Lorenz curve, with a seeded bootstrap interval. It is
  sensitive to the middle of the distribution and to top-coding.
- **Theil T** (generalised entropy, one of the family), which decomposes exactly into within-group
  and between-group parts.
- **Percentile ratios** (90/10, 80/20) and **top and bottom shares** (top 10%, bottom 50%).
  Print them only when the tail holds at least the threshold number of people; otherwise they
  describe one or two persons' values.
- **Decomposition by subgroup:** within versus between. Small groups are pooled before the
  decomposition; if the pool is itself below the threshold, merge categories yourself.
- **Drivers:** Oaxaca-Blinder or a regression-based decomposition for the gap between groups
  (see `references/disparity-measures.md`), with uncertainty on each contribution.
- **Trends:** repeat on each period with the same definitions, adjust money values to one price
  year, and show the interval of each period.
- **Benchmarks:** compare with published international or national figures, cite their source,
  definition and year, and do not make a figure up. If you cannot find one, say so.

## Script

```
python3 -I scripts/inequality_measures.py data.csv --value income [--weight w] [--group region] \
    [--threshold 11] [--boot 200] [--seed 1]
```

It prints the weighted Gini with its bootstrap interval, Theil T, percentile ratios and shares
(or "withheld"), and the within/between decomposition. It never prints a row, a minimum or a
maximum. Report the seed and package versions. The default 200 resamples is for a quick look;
use more (1000 or more) for a figure you will publish.

## Cautions

- Top-coded or topped-out data understate inequality; say how the top is treated.
- Household measures depend on the equivalence scale.
- Between-group share depends on how the groups are defined and on how many there are.
- Do not read the Gini as a statement about any individual or about fairness; it is a summary.

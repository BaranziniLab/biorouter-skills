# Score file audit before the gate

Written for Biorouter. Run these checks on the scoring file and the genotype before assembling the gate's evidence. Each one is a reason to stop, not a warning to scroll past. They are drawn from the audits of the ClawBio `prs-abstain` skill (MIT) and restated in new wording.

## 1. Build

Read the genome build from the scoring file's header and from the genotype file itself. A harmonised PGS Catalog file names its build; a value of `NR` or a missing field means the build is not known, and an unknown build is not GRCh37 or GRCh38 by default. Do not guess from rsIDs. If the two builds differ, lift one over with a tool the person approves before scoring. Record the result as `genotype.build`.

## 2. Duplicate positions

Two scored variants at one coordinate mean a lift-over error or a locus counted twice. Either corrupts the sum. This is a defect in the file, not a property of the person, so it blocks the score instead of lowering a grade.

## 3. Weight coverage, not variant count

Missing variants are not zero dose. A variant absent from the genotype removes its weight from the sum, which biases the score downward and systematically, not randomly.

Compute the share of the total absolute effect weight that was genotyped:

```
coverage = sum(|w_i| for genotyped variants) / sum(|w_i| for all variants)
```

Stop below 0.90. Report this number, not the count of matched variants. Strand-ambiguous variants (A/T and C/G) that cannot be resolved by allele frequency drop out of the numerator; count them as missing.

## 4. How many independent variants carry the score

The effective number of contributions is the inverse Herfindahl index of the absolute weights:

```
n_eff = (sum |w_i|)^2 / sum(w_i^2)
```

Fewer than 10 means a handful of alleles decide the score, and a single frequency difference between populations moves it materially. Variants within 250 kb of each other are not independent. Group them before computing `n_eff`, and say that proximity only gives a lower bound on correlation: it misses correlated variants that sit far apart. Real correlation needs a haplotype panel from the matching group.

## 5. What a percentile is centred on

For many published and demonstration scores, the reference mean is the sum over variants of `2 * f_ref_i * w_i`, where `f_ref_i` is an allele frequency in the reference population. A percentile from such a reference is a statement about distance from that population's expected score. Moving to another population shifts the mean by `sum(2 * (f_pop_i - f_ref_i) * w_i)`, and that sum can be listed variant by variant. Refuse a percentile whose reference is only an allele-frequency estimate and not a cohort distribution, and say which reference the percentile used.

## 6. Sex-specific traits

Scores for breast, ovarian, cervical, endometrial and uterine traits come from female cohorts, and prostate and testicular scores from male cohorts. Check the person's recorded sex against the score's trait before computing anything, and put the result in `score.sex_specific` and `person.sex`.

## 7. Absolute risk

Do not add an exponentiated percentile or a z-score multiplier as "relative risk" and do not label one an absolute risk. Absolute risk needs an external incidence model matched to ancestry, age and sex, with its own validation. The gate never allows it.

## Related documentation

- `../SKILL.md`
- `../usage-guide.md`

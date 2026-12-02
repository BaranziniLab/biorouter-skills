---
name: causal-genomics-sumstats-harmonisation-and-meta-analysis
description: Put GWAS summary statistics from several sources on one footing, then combine them. Covers the GWAS-SSF format, MungeSumstats, allele and strand alignment to a reference panel (with palindromic variants), genome-build checks, liftover, fixed-effect meta-analysis with METAL and multi-ancestry meta-analysis with MR-MEGA. Use before colocalization, MR, LDSC or any cross-study comparison.
license: Apache-2.0
tool_type: mixed
primary_tool: MungeSumstats
user-invocable: false
metadata:
  version: "1.3.0"
  origin: "ideas-derived"
  credit: "Made by the Baranzini Lab (Wanjun Gu, UCSF), with ideas from ClawBio (Manuel Corpas; AlsammanAlsamman)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Summary-statistics harmonisation and meta-analysis

Summary statistics fail quietly. A swapped effect allele reverses a sign, a wrong genome build moves every variant, a missing effective sample size breaks a per-variant weight. This component fixes the order of work: name the columns, check the build, align alleles, count every drop, and only then combine.

## Version compatibility

Written for MungeSumstats 1.x (Bioconductor, R 4.3 or later), METAL (2020-05-05 release), MR-MEGA 0.2 and the GWAS-SSF specification of the GWAS Catalog. The bundled script uses only the Python 3 standard library and was tested offline on invented data. Command lines for the other tools follow their documentation and were not run in this build.

## Order of work

1. **Say what each column is.** Map the file's headers to chromosome, position, effect allele (the allele the effect is for), other allele, effect size, standard error, P, effect-allele frequency and sample size. Never infer the effect allele from allele order: PLINK 2 reports `A1` as the tested allele, which is the ALT allele only in some outputs; BOLT-LMM, REGENIE and SAIGE each differ. Read the tool's own header notes.
2. **Fix the genome build first.** Find the build from the file's documentation or by checking a few known variants (rsID to position in the reference). The reference panel and the statistics must use the same build. Liftover (UCSC `liftOver` chain files, or the `rtracklayer` or MungeSumstats liftover options) is a separate step, drops variants that do not map, and must be counted. Do not lift positions and keep the old rsIDs.
3. **Derive what is missing, with the rule written down.** BETA from an odds ratio is `ln(OR)`; SE from P and BETA is `abs(BETA) / z(P)` with P read from a log10 column when P underflows; do not derive anything from a p-value of exactly 0.
4. **Align to the panel.** Run `scripts/harmonise_sumstats.py` (below) or MungeSumstats' `format_sumstats`. After alignment the effect allele is the panel ALT allele for every row. Strand-flip a variant only when the complement of both alleles matches; for palindromic variants (A/T and C/G) decide by allele frequency, and drop them when the frequency is near 0.5 or missing.
5. **Quality control with counted drops.** Remove duplicates (keep the smaller P), non-finite or non-positive SE, P outside 0 to 1, alleles that are not A, C, G, T for SNV work, and variants outside the panel. Report the number dropped for each reason; a table with no drop report is not harmonised.
6. **Combine.** Meta-analysis only on harmonised tables with the same build and allele coding.

## The bundled script

```bash
python3 -I "$SKILL_DIR/scripts/harmonise_sumstats.py" study.tsv.gz --panel panel.tsv --out study.harmonised.tsv --build GRCh38 \
  --chr CHROM --pos POS --ea ALLELE1 --nea ALLELE0 --beta BETA --se SE --p PVAL --eaf A1FREQ
```

The panel is a tab-separated file with `CHR BP REF ALT` and optionally `AF` (the ALT frequency). The script never overwrites its output, refuses to run without `--build`, writes the kept table and prints a JSON report with the count for each alignment case and each drop reason. It does not lift over, impute or pick a panel for you; take the panel from the same build and an ancestry that matches the study.

## Meta-analysis

- **Fixed effect (METAL).** Inverse-variance weighting on BETA and SE for studies of similar ancestry: `SCHEME STDERR`, with `MARKER`, `ALLELE`, `EFFECT`, `STDERR`, `PVALUE` and `FREQ` declared per study, `GENOMICCONTROL OFF` when the studies are already adjusted, `ANALYZE HETEROGENEITY` to get Cochran's Q and I-squared. Sample-size weighting (`SCHEME SAMPLESIZE`) is for studies whose effect sizes are on different scales.
- **Heterogeneity.** A fixed-effect result with a strong heterogeneity P (below 0.001) at a lead variant says the studies disagree; show the per-study effects before reporting it.
- **Multi-ancestry (MR-MEGA).** Axes of genetic variation computed from allele frequencies across the cohorts, then a meta-regression on those axes; it needs at least 5 cohorts for 2 axes and returns a heterogeneity term that separates ancestry-related from residual differences.
- **Sample overlap.** Cohorts that share samples (for example two biobanks drawing on one hospital) are not independent; an LDSC cross-trait intercept estimates the overlap, and an unmodelled overlap inflates the test.

## Failure modes

- Reporting a lead variant by rsID when positions came from another build; carry the position and build with every result.
- Using the effect-allele frequency of one cohort as the panel frequency in a different ancestry.
- Dropping palindromic variants silently; count them, because they are a large share of variants in some arrays.
- Treating a negative `BETA` and a swapped allele as unrelated; they are the same event.
- Mixing logistic and linear scales in one meta-analysis.

## Related skills

- `causal-genomics-colocalization-analysis`, `causal-genomics-mendelian-randomization`, `causal-genomics-genetic-correlation` and `causal-genomics-heritability-partitioning` all expect harmonised input.
- `causal-genomics-qtl-mapping` produces QTL summary statistics that need the same steps.
- `population-genetics-association-testing` produces the statistics in the first place.

Method ideas: the aliases-then-derive-then-align order follows the published ClawBio `gwas-sumstats-harmonize` skill; no text or code was taken.

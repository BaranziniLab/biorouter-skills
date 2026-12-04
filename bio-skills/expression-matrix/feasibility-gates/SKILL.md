---
name: expression-matrix-feasibility-gates
description: Decides, before any model is fit, whether one public expression cohort can answer a trait question, and writes the reasons to a small ledger record. Covers the two early gates (is there human gene expression, is the trait stated and varying), the later gates (samples matched between expression and phenotype, enough genes, enough samples, enough in the smallest class, missing values in genes and samples), what to do with age and sex (keep, drop, never silently impute), a confounding warning for trait against each covariate, and why an unknown result counts as a failure. Ships a Python script that reads a gene matrix and a covariate table and writes one JSON ledger file with exit codes 0, 3 and 2. Use before differential expression, regression or a meta-analysis across several public cohorts, and whenever a cohort's results look implausibly clean or implausibly empty.
license: Apache-2.0 AND MIT
tool_type: python
primary_tool: feasibility_gates.py
user-invocable: false
metadata:
  version: "1.3.1"
  origin: "adapted"
  credit: "Adapted from GenoMAS by Haoyang Liu, Yijiang Li, Haohan Wang (MIT)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Feasibility Gates

Research use only.

**"Is this cohort good enough to analyze for this trait?"** -> Run the gates in order, stop at the first hard failure, keep a record of why, and carry only the cohorts that pass into the test.

Public series are uneven: the expression may be miRNA or methylation, the trait may be absent or constant, one class may have two samples, half the genes may be missing. Testing them anyway produces numbers that look like results. Gating first, with the reasons kept, is cheaper and honest.

The two-stage idea (a quick check on gene and trait availability, then a final check on the linked data, each writing a usability record) follows the preprocessing method published with GenoMAS (Liu, Li and Wang, arXiv 2507.21035). The gates, thresholds, warnings and script here are written for Biorouter, and several defaults differ on purpose, as noted below.

## The gates

| Gate | Fails when | Notes |
|------|------------|-------|
| Early: expression | The series holds no gene-level human expression (pure miRNA, methylation or protein data do not count) | Decide from the platform and design text before downloading the matrix |
| Early: trait | No row holds the trait, or every sample shares one value | Use characteristics-to-covariates |
| G1 genes | Fewer genes than the minimum (default 1000) | After probe-collapse |
| G2 trait column | The covariate table has no `trait` column | Fix the table; nothing else is checked |
| G3 sample match | Under 80 percent of samples in common between expression and phenotype | Mismatched IDs are the usual cause, not missing data |
| G4 trait varies | One distinct value, or a binary trait with other than two | Check mapping rules first |
| G5 smallest class | Smallest class under the minimum (default 5) | Applied again after missing-value filtering |
| G6 genes after missing | Fewer genes than the minimum once genes missing in over 20 percent of samples are removed | |
| G7 samples | Fewer samples than the minimum (default 20) once samples missing over 5 percent of the remaining genes are removed | |

Warnings never fail a cohort but must be read: a smallest class under 10 percent of samples, a continuous trait with only three to five integer values (it may be categorical), a covariate dropped or needing a decision, and a trait that is associated with age or sex at p under 0.01 (confounded).

## Rules that differ on purpose

- **Counts, not only shares, set the bias gate.** A class of 4 of 40 samples fails here. A rule that fails only when both the share is under 10 percent and the count is under 5 lets a class of 6 of 100 pass; the warning is kept for that case.
- **Covariates are dropped, not quietly filled.** Age or sex with more than 20 percent missing is dropped and said so. Smaller gaps raise a warning that asks for a recorded decision, complete-case or imputation. Imputing a mean age for a fifth of the samples invents data and shrinks the covariate's effect.
- **A biased or constant covariate is dropped with a note**, not repaired. The trait itself is never dropped; its failure is the cohort's failure.
- **Unknown fails.** A check that cannot be computed (a missing column, a crash in the confounding test) is a failure or a visible warning, never a pass.
- **One ledger file per cohort.** The record is a new JSON file; there is no shared file to lock, and nothing is overwritten.

## After a cohort passes

Gene-wise imputation by the column mean is acceptable only for the small remainder the gates allow, and it must be reported as a fraction. If the downstream test handles missing values itself (limma does not tolerate them in a gene it cannot fit; most tools drop the gene), prefer that over imputation. Record the fraction of values touched.

A passing record means the data are available and balanced enough to try. It does not mean the cohort is free of batch effects, platform artefacts or an unrepresentative sample.

## Running the script

```bash
python3 -I examples/feasibility_gates.py --cohort GSE0000 \
  --genes gene_matrix.csv --covariates covariates.csv --out GSE0000_ledger.json
python3 -I examples/feasibility_gates.py --demo
```

Needs numpy, pandas and scipy. Exit code 0 means usable, 3 not usable, 2 invalid input. Every threshold has a flag (`--min-genes`, `--min-samples`, `--min-per-class`, `--max-gene-missing`, `--max-sample-missing`, `--max-covariate-missing`) and the values used are written into the record. `--demo` checks each gate on invented cohorts.

## Related components

- characteristics-to-covariates and probe-collapse produce the two inputs.
- processed-matrix-limma and expression-meta-analysis (differential-expression) use only the cohorts that pass.
- metadata-joins checks sample swaps and design traps for data you quantified yourself.

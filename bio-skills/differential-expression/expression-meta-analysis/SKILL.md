---
name: differential-expression-expression-meta-analysis
description: Combines per-cohort differential expression results from several public expression cohorts into one estimate per gene, and states how much to trust it. Covers testing each cohort on its own and pooling effects instead of pooling raw matrices, requiring the same contrast, direction and log scale in every cohort, fixed-effect and DerSimonian-Laird random-effects pooling from logFC and standard error, heterogeneity (Cochran Q, I-squared, tau-squared), the Knapp-Hartung small-k correction, sign agreement and leave-one-out stability, minimum cohorts, platform and gene-coverage gaps, false-discovery control across genes, and the risks of predicting a missing covariate from another cohort. Ships a Python script that pools per-cohort tables into a new CSV and self-tests on invented cohorts. Use after processed-matrix-limma on each cohort, when two or more independent cohorts address the same trait.
license: Apache-2.0 AND MIT
tool_type: python
primary_tool: meta_combine.py
user-invocable: false
metadata:
  version: "1.3.1"
  origin: "adapted"
  credit: "Adapted from GenoMAS by Haoyang Liu, Yijiang Li, Haohan Wang (MIT)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Expression Meta-analysis

Research use only.

**"Do these cohorts agree about this gene?"** -> Test each cohort alone, line up the effects, pool them with their standard errors, and report heterogeneity and sign agreement beside the pooled value.

Several public cohorts for one trait rarely share a platform, a population or a batch. Stacking their matrices into one table and testing it mixes those differences into the result. Pooling per-cohort effects keeps each cohort's own variance and lets heterogeneity show.

The cohort-by-cohort approach (gate each dataset, process it independently, then use the cohorts that pass for a joint analysis) follows the pipeline published with GenoMAS (Liu, Li and Wang, arXiv 2507.21035). The pooling methods, checks and script here are standard meta-analysis written for Biorouter.

## Before pooling

- **Same question in every cohort.** One contrast with one direction (trait 1 minus 0), one covariate policy as far as the data allow, and one log scale. A flipped group coding in one cohort turns a true effect into a cancelling one.
- **Gate each cohort** with feasibility-gates and keep only those that pass. Record the ones left out and why.
- **Each cohort tested alone**, with processed-matrix-limma or the counts-based components, keeping `logFC` and `SE`.
- **Same gene names.** Collapse and update symbols the same way in every cohort (probe-collapse, gene-id-mapping). A gene present in only one cohort cannot be pooled.
- **Effect scale.** Microarray and RNA-seq effects are not the same size. With mixed technologies, treat the pooled logFC as a ranking and a direction, or pool signed z-scores weighted by the square root of the sample size (a Stouffer-type combination, not in the script) and say so.

## What the pooling gives

| Column | Meaning |
|--------|---------|
| `fixed`, `fixed_se`, `fixed_p` | Inverse-variance fixed-effect estimate: assumes one true effect shared by every cohort |
| `random`, `random_se`, `random_p` | DerSimonian-Laird random-effects estimate: allows the true effect to differ between cohorts |
| `hk_p` | Knapp-Hartung p-value for the random-effects estimate, with a t distribution on k - 1 degrees of freedom; the better choice when there are few cohorts |
| `Q`, `Q_p`, `I2`, `tau2` | Heterogeneity: how much the cohorts disagree beyond their standard errors |
| `same_sign` | How many of the k cohorts have the same sign as the pooled estimate |
| `loo_max_random_p` | The largest random-effects p after dropping each cohort in turn (only for k above 2) |
| `random_adj_p`, `hk_adj_p` | Benjamini-Hochberg adjusted across genes |

## Reading it

1. **Start with heterogeneity.** A high I-squared (above about 75 percent, a rule of thumb) or a small Q p-value means the average hides cohorts that differ. Look at the cohorts one by one; do not report the pooled number as a finding.
2. **Sign agreement.** A gene that is significant in the pool but has the same sign in only half the cohorts is not a replicated finding.
3. **Leave-one-out.** If `loo_max_random_p` is far above `random_p`, one cohort carries the result.
4. **Few cohorts.** With two to four cohorts the between-cohort variance is estimated badly. Use `hk_p`, treat random-effects results as unstable, and say the number of cohorts in every sentence about significance.
5. **Gene coverage.** The `k` and `cohorts` columns say who contributed. A gene seen in two of five cohorts is weaker evidence than one seen in all five.
6. **Publication and selection.** Public cohorts are those someone chose to deposit and that happened to carry a usable trait. The pooled estimate describes them, not the disease in general.
7. **Report the denominator.** Cohorts found, cohorts passing the gate, cohorts pooled, genes tested.

## Predicting a missing covariate from another cohort

A cohort without age or sex can have it predicted from genes shared with a cohort that has it, then used as an adjustment. This carries the prediction's error into the next step, and the standard errors of that step ignore it, so effects are attenuated and p-values are too small. Use it only as a labelled sensitivity analysis, never as the main result, and never for sex or age where a measured value exists.

## Running the script

```bash
python3 -I examples/meta_combine.py --out meta.csv A=limma_A.csv B=limma_B.csv C=limma_C.csv
python3 -I examples/meta_combine.py --demo
```

Each input needs `gene`, `logFC` and `SE`. Needs numpy, pandas and scipy. Genes seen in fewer than `--min-cohorts` cohorts (default 2) are left out and counted. It refuses to write over an existing file. `--demo` pools invented cohorts with a consistent effect, an opposing effect and a missing gene, and checks the pooled values, I-squared and sign agreement.

Citations to confirm before they go in a paper: DerSimonian and Laird 1986, Controlled Clinical Trials 7:177; Higgins and Thompson 2002, Statistics in Medicine 21:1539 (I-squared); Hartung and Knapp 2001, Statistics in Medicine 20:3875; IntHout, Ioannidis and Borm 2014, BMC Medical Research Methodology 14:25 (small numbers of studies).

## Related components

- processed-matrix-limma writes the per-cohort tables.
- expression-matrix feasibility-gates, probe-collapse and characteristics-to-covariates prepare each cohort.
- batch-correction applies to batches inside one cohort, not between public cohorts.

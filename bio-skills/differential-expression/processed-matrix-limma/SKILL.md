---
name: differential-expression-processed-matrix-limma
description: Tests a processed, log-scale gene-by-sample matrix for a trait with limma, the route for public microarray series and other already-normalized tables that are not raw counts. Covers confirming the scale before testing (log2 or linear, and why voom and DESeq2 are wrong here), whether between-array normalization is needed, building the design from the trait with age and sex only when present and complete, complete-case handling and the stop rule for missing covariates, moderated testing with a variance trend and robust fitting, keeping the effect and its standard error for later pooling, and reading the table. Ships an R script that stops on a linear-looking matrix, writes a CSV with logFC, SE and adjusted p-values into a new file, and self-tests on invented data. Use after probe-collapse and feasibility-gates, for one public cohort at a time.
license: Apache-2.0 AND MIT
tool_type: r
primary_tool: limma
user-invocable: false
metadata:
  version: "1.3.1"
  origin: "adapted"
  credit: "Adapted from GenoMAS by Haoyang Liu, Yijiang Li, Haohan Wang (MIT)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Processed Matrix limma

**"Test this GEO series for the trait"** -> Confirm the matrix is log-scale and gene-level, build a small design from the trait and the covariates that are really present, fit limma with a variance trend, and keep the effect and its standard error with the p-value.

For raw counts use the DESeq2, edgeR or limma-voom components of this bundle. This component is for processed intensities and similar log-scale tables: microarrays, and any matrix a depositor already normalized and logged. It tests one cohort. Combining cohorts is the expression-meta-analysis component.

The public-cohort routine this fits into (gate the cohort, link trait and covariates, test, keep what a later pooling needs) follows the approach published with GenoMAS (Liu, Li and Wang, arXiv 2507.21035), whose own statistical step is a penalized or mixed regression. The limma route, its checks and its script are written for Biorouter.

## Before testing

1. **Scale.** Look at the range. Log2 microarray values mostly sit between 2 and 16. A maximum in the hundreds or thousands is linear. Testing linear intensities with limma treats variance as flat, which it is not. If the matrix is linear and non-negative, take log2(x + 1) and say you did; if you cannot tell, ask the depositor's notes, not the data alone.
2. **Gene level.** The matrix should already be collapsed with probe-collapse, with one row per gene.
3. **Gate.** Only a cohort that passed feasibility-gates comes here.
4. **Between-array normalization.** Processed series are usually normalized already. The script reports the spread of sample medians; if it is large (more than one log2 unit) a quantile normalization is reasonable (`--quantile`). Do not normalize twice, and do not normalize an already quantile-normalized matrix again. Never switch normalization because it makes a result significant.

## Design

- The trait is the coefficient of interest: for a 0 and 1 trait the coefficient is the difference in mean log value, 1 minus 0. Say which group is 1.
- Add age and sex only when the covariate table has them and they are complete enough. The script stops if a requested covariate is missing in more than a fifth of samples, so a quiet loss of many samples cannot happen; drop the covariate with `--adjust` instead, and write that down.
- Missing covariate values for a few samples mean complete-case: those samples leave the test, and the script says how many.
- Keep the model small. A design that leaves fewer than three residual degrees of freedom is refused.
- A covariate that is constant after filtering is dropped. A trait that is also nearly a copy of sex or age needs thought before adjusting: see the warning from feasibility-gates.
- Repeated subjects (several samples per person) need `duplicateCorrelation` or a mixed model; this script assumes independent samples and is not safe for paired data.

## Fit and read

- Use a variance trend and robust fitting (`eBayes(trend = TRUE, robust = TRUE)`), the usual choice for log-scale microarray values (Smyth 2004, Statistical Applications in Genetics and Molecular Biology 3: Article 3; Ritchie et al. 2015, Nucleic Acids Research 43: e47). Confirm both citations before a manuscript.
- Control false discoveries across genes with Benjamini-Hochberg (the `adj.P.Val` column). Report the number tested.
- Keep `logFC` and `SE` for each gene. The standard error is the moderated one (`sqrt(s2.post) * stdev.unscaled`), and it is what a later inverse-variance pooling needs. Do not rebuild it from a p-value.
- A small p-value with a tiny logFC in a big cohort is a statistical, not a biological, finding. Show the effect next to the p-value, and a volcano plot (see de-visualization).
- Microarray fold changes are compressed compared with RNA-seq. Do not compare the size of an effect across platforms without saying so.

## Running the script

```bash
Rscript examples/processed_limma.R genes.csv covariates.csv limma_out.csv --assume-log
Rscript examples/processed_limma.R genes.csv covariates.csv limma_out.csv --log2 --adjust age
Rscript examples/processed_limma.R --demo
```

Needs R with limma. Inputs are the files made by probe-collapse (genes by samples) and characteristics-to-covariates. It refuses to write over an existing file and never reads input as code. With neither `--assume-log` nor `--log2` it stops when the range looks linear. `--demo` plants a shift in 15 of 300 invented genes and checks that they are found, that the effect and standard error are sensible, and that a linear-looking matrix is refused.

## Related components

- deseq2-basics, edger-basics and de-results: counts-based testing and result handling.
- expression-meta-analysis: pools the per-cohort tables this component writes.
- expression-matrix probe-collapse, characteristics-to-covariates and feasibility-gates: the steps before this one.
- batch-correction: when several batches sit inside one cohort.

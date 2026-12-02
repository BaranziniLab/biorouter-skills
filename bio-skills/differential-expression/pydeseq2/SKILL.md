---
name: differential-expression-pydeseq2
description: "Run DESeq2-style bulk RNA-seq differential expression in Python with PyDESeq2 0.5.4: count and metadata checks, a full-rank formula design with stated reference levels, size factors, dispersions, an explicit Wald-test contrast, adjusted p-values with missing values kept, and optional apeGLM-style shrinkage of one coefficient. PyDESeq2 provides Wald tests only: it has no likelihood-ratio test, so omnibus and reduced-model tests go to R DESeq2 (deseq2-basics). Use when the project is Python-first, counts come from biological replicates, and DESeq2-compatible methods are wanted without switching to R."
license: Apache-2.0 AND MIT
tool_type: python
primary_tool: pydeseq2
user-invocable: false
metadata:
  version: "1.2.0"
  origin: "adapted"
  credit: "Adapted from scientific-agent-skills by K-Dense Inc. (MIT)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

## Version Compatibility

Written against PyDESeq2 0.5.4, which needs Python 3.11 or newer. Its dependency floors include AnnData 0.11, NumPy 2, pandas 2.2 and formulaic 1.0.2; AnnData 0.13 needs Python 3.12 or newer. Check the installed version with `python -c "import pydeseq2; print(pydeseq2.__version__)"` and read the release notes before using a call that this file does not show. The older `design_factors`, `continuous_factors` and `ref_level` arguments are deprecated in favour of a formula string.

# PyDESeq2 Differential Expression

**"Run DESeq2 in Python"** -> Fit a negative-binomial model to raw counts from biological replicates, test one named comparison with the Wald test, and keep the full result table.

For an established Bioconductor pipeline, or any test other than a Wald test, use `differential-expression/deseq2-basics`.

## What PyDESeq2 does and does not do

- It provides the Wald test for a coefficient or a contrast, Cook's-distance handling, independent filtering, Benjamini-Hochberg adjustment and apeGLM-style shrinkage of a single coefficient.
- **It has no likelihood-ratio test (LRT).** An omnibus question such as "does anything change across these time points" or a reduced-model comparison cannot be run here. Do not describe a PyDESeq2 result as an LRT. Use R DESeq2 with `test = "LRT"` (see `deseq2-basics` and `timeseries-de`), or state the question as a set of named Wald contrasts and adjust across them yourself.
- Numbers are close to R DESeq2 but not guaranteed identical, and not every R option exists. Check a feature in the installed version before relying on it.
- It is for bulk counts with replicates. Cells, lanes and repeated measures from one donor are not independent replicates; for single-cell data, aggregate to donor-level pseudobulk only when that matches the question.

## Analysis contract

1. Fix the experimental unit, the sample exclusions, the reference levels and the one comparison before fitting.
2. Counts are raw non-negative integers in **samples x genes** order with unique ids. TPM, FPKM, CPM, log and VST values are not model inputs. An integer check cannot prove that counts are raw; record where they came from. Estimated counts from Salmon or kallisto need an explicit conversion and length-offset policy (see `expression-matrix/counts-ingest`).
3. Metadata rows must equal the count rows. Resolve any mismatch; never take an intersection silently.
4. Apply a prespecified gene prefilter after deliberate sample exclusions. A total count of 10 is an example, not a rule for every study.
5. Build a full-rank design with residual degrees of freedom. Make categories and reference levels explicit (`pd.Categorical(..., categories=[reference, other])`); a numeric column is treated as continuous.
6. Fit with `dds.deseq2()`, then check the size factors are finite and positive and read the warnings.
7. Test one explicit contrast and keep the whole table. Shrink only if that contrast is exactly one coefficient of the design.

A runnable example on invented counts is `examples/pydeseq2_minimal.py`:

```python
from pydeseq2.dds import DeseqDataSet
from pydeseq2.default_inference import DefaultInference
from pydeseq2.ds import DeseqStats

inference = DefaultInference(n_cpus=1)
dds = DeseqDataSet(counts=counts_df, metadata=metadata, design="~batch + condition",
                   refit_cooks=True, inference=inference)
dds.deseq2()                                            # fit; this does not test anything
stats = DeseqStats(dds, contrast=["condition", "treated", "control"], alpha=0.05, inference=inference)
stats.summary()                                         # Wald test; stats.results_df holds the table
unshrunk = stats.results_df.copy(deep=True)             # keep before shrinking
stats.lfc_shrink(coeff="condition[T.treated]")          # changes log2FoldChange and lfcSE only
```

## Reading the result table

- `log2FoldChange` for `["condition", "treated", "control"]` is treated over control. `lfcSE` is on the log2 scale and `stat` has no unit; the stored model coefficients in `dds.varm["LFC"]` are natural log.
- `baseMean` is the mean of normalized counts over all samples, not over one group.
- `padj` is Benjamini-Hochberg within this one contrast. It does not adjust across several contrasts. It is not the probability that one gene is a false positive.
- Missing `pvalue` or `padj` has causes (all-zero genes, Cook's filtering, independent filtering). Count how many genes received a finite test, keep the missing values, and never replace them with 0 or 1.
- A statement that a gene changed by more than a given fold needs a test of that statement (`lfc_null`, `alt_hypothesis="greaterAbs"`), not a filter `abs(log2FoldChange) > 1` applied after the fact.
- `lfc_shrink()` changes `log2FoldChange` and `lfcSE` but leaves `stat`, `pvalue` and `padj` as they were, so the shrunk fold change divided by its new error is not `stat`. Run another hypothesis on a fresh `DeseqStats` object, not on the shrunk one. Use shrunk values for ranking and plotting, and the unshrunk table for testing claims.
- For preranked enrichment (GSEA) of a standard two-sided test, the signed `stat` from the unshrunk table, including non-significant genes, is the usual ranking. An unsigned statistic, an absolute fold change or a thresholded hit list is not.

## Normalization and fitting pitfalls

- Median-of-ratios normalization assumes most genes are unchanged; it cannot identify a global shift in RNA content. Size factors need to be finite and positive, not close to 1.
- Normalized counts compare one gene across samples; they are not TPM and do not correct for gene length.
- `refit_cooks=True` replaces eligible extreme counts and refits the affected genes; it does not delete outlier samples. Replacement needs enough replicates per group (the default threshold is 7).
- Never fit gene chunks separately and join the results: size factors, dispersion trends and the multiple-testing filter are shared across genes. Lower the CPU count or use `low_memory=True` instead.
- A coefficient name that exists is not enough for shrinkage: it must stand for exactly the comparison requested. Reverse or non-reference comparisons usually need releveling and refitting.

## Reporting

State the formula, the reference level, the contrast direction, `alpha`, the prefilter, the exclusions and the package versions; keep the counts, the unshrunk table and the shrunk table. Multiple-testing choices beyond the default belong to `experimental-design/multiple-testing`.

## Related Skills

- `differential-expression/deseq2-basics` - The R implementation, including the LRT that PyDESeq2 lacks
- `differential-expression/edger-basics` - edgeR quasi-likelihood tests
- `differential-expression/de-results` - Filtering, annotating and exporting a DE table, and the meanings of a missing padj
- `differential-expression/de-visualization` - Diagnostic plots; the volcano figure itself is `data-visualization/volcano-and-ma-plots`
- `differential-expression/timeseries-de` - Time-course designs, which need the LRT
- `expression-matrix/counts-ingest` - Building the count matrix, including tximport
- `experimental-design/multiple-testing` - Choice of adjustment method
- `experimental-design/power-analysis` - Replicates needed before the experiment

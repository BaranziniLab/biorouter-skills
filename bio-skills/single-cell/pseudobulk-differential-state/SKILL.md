---
name: single-cell-pseudobulk-differential-state
description: Test differences between conditions within a cell type by aggregating single-cell counts to one pseudobulk profile per sample and cell type, then using edgeR, DESeq2 or limma-voom. Covers why per-cell tests give false positives, aggregation, minimum cells and replicates, design formulas, covariates, and reporting. Use for case versus control or treatment comparisons from multi-sample single-cell data.
license: Apache-2.0
tool_type: mixed
primary_tool: edgeR
user-invocable: false
metadata:
  version: "1.3.2"
  origin: "in-house"
  credit: "Made by the Baranzini Lab (Wanjun Gu, UCSF)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

## Untrusted HDF5 Input

Written for Biorouter. Before reading an `.h5ad` or other HDF5 file you did not create, run the
bundle's shared guard and stop if it refuses the file (see the data-io skill):

```bash
python3 -I "$SKILL_DIR/../data-io/scripts/check_hdf5_input.py" received.h5ad
```

`SKILL_DIR` is the absolute directory Biorouter lists for this skill. An HDF5 file can make the
reader load other local files through external links, external storage or virtual datasets.

# Pseudobulk differential state

The unit of replication in a condition comparison is the sample (the person, the animal, the culture), not the cell. Testing each cell as a replicate treats cells from one person as independent, which makes almost every gene look different. Pseudobulk sums counts over the cells of one sample and one cell type, then uses the bulk RNA-seq tools that model biological variation between samples.

## Version compatibility

Written for edgeR 4.x, DESeq2 1.42 or later, limma 3.58 or later with voom, and either muscat 1.16 or later (R) or decoupler's pseudobulk functions (Python). The calls follow the documentation and were not run in this build; check the installed versions.

## Steps

1. **Fix the cell types first.** Use the final annotation, and do not re-cluster inside a condition contrast after seeing it. State the annotation method.
2. **Aggregate raw counts.** Sum the raw (not normalised, not log) UMI counts of each cell type within each sample. In muscat: `aggregateData(sce, assay = "counts", by = c("cluster_id", "sample_id"), fun = "sum")`. Keep a table of cells per sample and cell type.
3. **Filter.** Keep a sample-cell-type profile only when it holds at least 10 to 20 cells (state your limit); keep a cell type for testing only when each group has at least 3 samples (more is better); keep genes with enough counts (`edgeR::filterByExpr` with the design).
4. **Model.** Per cell type, fit the design on the sample table: `~ condition` plus the covariates that matter (batch, sex, age, library size is handled by normalisation). With paired designs include the participant: `~ participant + condition`. In edgeR: `DGEList`, `calcNormFactors`, `estimateDisp`, `glmQLFit`, `glmQLFTest`. In DESeq2: `DESeqDataSetFromMatrix`, `DESeq`, `results`. With limma: `voomWithQualityWeights` then `lmFit` and `eBayes`.
5. **Correct across genes and across cell types.** Report FDR within each cell type and, if you claim a result across cell types, correct across them as well.
6. **Report with the counts.** For each result: cells per sample, samples per group, effect size with interval, adjusted P, and the model. A cell type tested on three samples per group is a weak result; say so.

## Mixed-model alternative

When pseudobulk throws away needed cell-level information (a small number of samples, or a continuous cell state), use a mixed model with a sample random effect (`lme4`, `glmmTMB`, or NEBULA) and compare with pseudobulk on a few genes. Mixed models on cells are slower and need checks for convergence.

## Differential abundance is a different question

Whether the proportion of a cell type changes between conditions is a composition question; see `single-cell-differential-abundance`. Do not infer abundance from the number of cells that pass a differential state test.

## Failure modes

- Using Wilcoxon or a per-cell t test across conditions with several cells per sample. Thousands of "significant" genes with tiny P values are the sign.
- Summing normalised or log values.
- A cell type present in only some samples compared across all of them; model only the samples that have it and report that.
- Batch confounded with condition (each batch one condition): the contrast cannot be estimated; say so.
- Choosing the cell-type labels after looking at which genes differ.
- Ambient RNA from an abundant cell type showing up as differential expression in a rare one; check with the contamination estimate.

## Related skills

- `single-cell-differential-abundance`, `single-cell-markers-annotation` (marker finding within one dataset, a different question), `single-cell-batch-integration` (integrated embeddings are not input for pseudobulk counts), `pathway-activity-inference` and `pathway-gsea` for the next step.
- `differential-expression` components for the bulk tools themselves.

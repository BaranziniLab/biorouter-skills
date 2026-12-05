---
name: expression-matrix-immune-deconvolution
description: Estimates immune-cell infiltration from a bulk RNA-seq expression matrix and compares groups, with the traps that make the numbers misleading. Covers choosing between enrichment scoring (ssGSEA, GSVA, MCP-counter, xCell) and reference deconvolution (CIBERSORT, EPIC, quanTIseq), which input scale each method expects, why an enrichment score is not a cell fraction, gene-set overlap and gene-symbol checks, tumour purity and shared-marker confounding, per-cell-type group tests with false-discovery control, and what to record so a result can be repeated. Ships a short Python ssGSEA scorer that runs on a gene by sample table and writes only new files. Use when asked for immune infiltration, immune scores or cell-type abundance from bulk expression, when comparing case and control immune profiles, or when a deconvolution result looks implausible.
license: Apache-2.0
tool_type: mixed
primary_tool: GSVA
user-invocable: false
metadata:
  version: "1.3.1"
  origin: "ideas-derived"
  credit: "Made by the Baranzini Lab (Wanjun Gu, UCSF), with ideas from Medical Research Skills (AIpoch)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Bulk Immune Deconvolution

**"Estimate immune infiltration in my bulk RNA-seq"** -> Decide first whether the question is "how much of this cell type is in each sample" (a fraction, needs a reference-based method) or "is this cell type's signature higher in cases than controls" (an enrichment score, a relative quantity). Then check the input scale, the signature set and the gene overlap before any number is read.

This component is for bulk expression of mixed tissue (tumour, blood, biopsy). It is not for single-cell data (use the cell-annotation skills of the single-cell bundle) and it never supports a clinical decision about one person.

## Pick the method by the question

| Question | Use | Output means | Not safe for |
|----------|-----|--------------|--------------|
| Is signature X higher in group A than group B? | Enrichment scoring: ssGSEA or GSVA with a marker-gene table | A relative score per sample and signature | Comparing two cell types with each other; reading as a percentage |
| How is one cell type ranked across samples, with few assumptions? | MCP-counter or xCell style scores | An arbitrary-unit abundance per cell type, comparable across samples for the same cell type | Comparing cell types with each other; comparing across cohorts run separately |
| What share of the immune compartment is each cell type in this sample? | Reference deconvolution: CIBERSORT with LM22, EPIC or quanTIseq | Fractions that sum to a total within one sample | Tissue types the reference does not cover; small cohorts with no purity data |

Published method papers to cite and to read the exact input rules from: Barbie et al. 2009 Nature 462:108 (ssGSEA), Haenzelmann, Castelo and Guinney 2013 BMC Bioinformatics 14:7 (GSVA), Newman et al. 2015 Nature Methods 12:453 (CIBERSORT), Becht et al. 2016 Genome Biology 17:218 (MCP-counter), Aran, Hu and Butte 2017 Genome Biology 18:220 (xCell), Racle et al. 2017 eLife 6:e26476 (EPIC), Finotello et al. 2019 Genome Medicine 11:34 (quanTIseq), and the benchmark by Sturm et al. 2019 Bioinformatics 35:i436, which is the best single place to see where each method fails. Confirm each citation against the paper before it goes in a manuscript.

When the cohort has single-cell data from the same tissue, a reference built from it beats a generic one; say which reference was used.

## Inputs: scale and identity come first

1. **Scale.** Reference deconvolution methods built on linear mixing (CIBERSORT, EPIC, quanTIseq) expect non-log, depth-normalized values such as TPM; feeding log values or VST output breaks the mixing model and gives confident wrong fractions. Rank-based enrichment (ssGSEA, GSVA) uses only the order of genes inside each sample, so log or not does not matter, but raw counts with very different library sizes still add noise through ties and low counts. Use TPM or a normalized log expression; see the normalization component of this bundle.
2. **Gene identity.** Marker tables use HGNC symbols. Old aliases (for example the SEPT and MARCH renames), Ensembl IDs with version suffixes and mixed letter case make genes silently drop out of a signature. Map IDs first with the gene-id-mapping component, then upper-case symbols only if the signature table is also upper-case. Refuse a matrix with duplicated gene IDs rather than averaging them without saying so.
3. **Sample identity.** The expression columns and the group table must match exactly. Fix the tables; do not guess a match by position.
4. **Gene filter.** Do not drop low-expression genes before scoring a signature unless that is documented; a marker gene absent from the matrix and one at zero expression mean different things.

## Check the signature set before scoring

- Report, per cell type, how many signature genes exist and how many were found in the matrix. A set with fewer than 3 to 5 found genes, or with under about 60 percent of its genes found, produces a score that mostly reflects the few genes present; drop it or flag it.
- Check that signature genes are specific. Sets for T-cell subsets share genes (CD3 genes, CD8A in several CD8 subsets), so their scores correlate by construction. A correlation between two such scores is not evidence of co-infiltration.
- Take a published signature set with a licence you can reuse and cite it. Do not build one from a few remembered markers and call it validated. The invented table in the example script exists only to test the code.

## Scoring pitfalls

- **Enrichment is not abundance.** A higher ssGSEA score means the signature genes rank higher in that sample. Two cell types with the same score are not equally abundant, and scores from different signature sets have different scales. Compare one cell type across samples; do not rank cell types within a sample.
- **Cohort-dependent rescaling.** Some ssGSEA implementations rescale scores by the range seen across all samples supplied. Then adding or removing samples changes every score. Read the implementation's setting, record it, and score the whole cohort in one run.
- **Purity and composition.** In tumour tissue a rise in one immune signature can reflect lower tumour content rather than more of that cell type. Add a purity estimate or a tumour-content covariate when the cohort has one, and say so when it does not.
- **Platform and batch.** Scores from microarray, RNA-seq and different library preparations are not interchangeable. Correct or stratify by batch before a group test; see the batch-correction skill of the differential-expression bundle.
- **Fractions that sum to one.** CIBERSORT-style fractions are compositional: a rise in one cell type forces others down. Test them with methods suited to compositions or report as relative fractions, and keep the p-value and deconvolution quality output the method gives.

## Group comparison done safely

1. One test per cell type with a rank-sum (Wilcoxon-Mann-Whitney) test for two independent groups, or a signed-rank test for matched pairs.
2. Control false discoveries across all cell types tested (Benjamini-Hochberg is the usual choice). The number of tests is the number of signatures, so 20 signatures at 0.05 give one false hit by chance.
3. Report an effect size next to every p-value: the difference in medians and the group sizes. With fewer than 5 samples per group a rank test cannot reach small p-values; say that instead of reporting "no difference".
4. Covariates (age, sex, purity, batch) go in a model, for example a linear model on scores; a rank test cannot adjust for them.
5. Correlation among cell types (Spearman) is for exploring; it does not show interaction or cause.
6. Never use immune scores to classify or treat one patient.

## Record for repeatability

Method and version, signature source and version, per-set gene overlap, input scale and normalization, any rescaling setting, random seed if the method uses one, number of samples per group, and the test with its false-discovery control. Put these in the methods text and next to the output tables.

## Running the bundled scorer

`examples/ssgsea_scores.py` is a small, readable ssGSEA scorer written for this skill. It needs numpy, pandas and scipy. It reads a gene-by-sample table, a group table and a gene-set table, scores each sample, compares two groups per cell type with a rank-sum test and Benjamini-Hochberg correction, and writes new CSV files into an output folder that must not already exist. It never deletes or overwrites a file and never runs anything it reads.

```bash
python3 -I examples/ssgsea_scores.py --demo ./demo_out
python3 -I examples/ssgsea_scores.py \
  --expression expr.csv --groups groups.csv --gene-sets sets.csv \
  --case treatment --control control --out-dir ./immune_out
```

`--demo` writes invented data and checks that a planted signal is found. For production work on a large cohort, prefer the maintained GSVA package in R and cite it; this scorer is for checking a result, teaching and small tables.

Input formats: expression CSV or TSV with gene IDs in the first column and one column per sample; groups with columns `sample` and `group`; gene sets with columns `gene` and `cell_type`.

## Failure checklist

- Every cell type has a similar score in all samples: the matrix is likely not normalized, or sample columns are shuffled.
- One cell type is extreme in every sample: a few marker genes carry the set; look at gene overlap.
- Fractions are all near zero or one: log-scaled input to a linear method.
- Results change when samples are added: scores are rescaled across the cohort.
- Nothing is significant after false-discovery control with groups of 3: the test has no power; report effect sizes and run a larger cohort.

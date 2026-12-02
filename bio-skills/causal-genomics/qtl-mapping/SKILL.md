---
name: causal-genomics-qtl-mapping
description: Map molecular QTLs (eQTL, sQTL, pQTL, caQTL) from genotypes and a phenotype matrix with tensorQTL or QTLtools. Covers phenotype preparation, covariates, cis nominal and permutation passes, conditional (independent) signals, trans mapping, cross-tissue sharing with mashr, and reuse of eQTL Catalogue results. Use when you hold individual-level data and need your own QTL results, before colocalization or MR.
license: Apache-2.0
tool_type: mixed
primary_tool: tensorQTL
user-invocable: false
metadata:
  version: "1.3.0"
  origin: "in-house"
  credit: "Made by the Baranzini Lab (Wanjun Gu, UCSF)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# QTL mapping

Individual-level QTL mapping: one phenotype per molecular feature (a gene, an intron cluster, a protein, a peak), one test per variant in a window, with covariates that remove technical structure. The output is a nominal association table, a per-feature permutation-adjusted table (the lead variant and an empirical p-value per feature), and, when asked, a list of independent signals per feature.

## Version compatibility

Written for tensorQTL 1.0.x (Python 3, a GPU is optional and much faster), QTLtools 1.3.x, mashr 0.2.x in R and PLINK 2 genotype files. The commands follow each tool's documentation; they were not run in this build, so check `python3 -m tensorqtl --help` and `QTLtools cis --help` on the installed version before copying a flag.

## Before any mapping

1. **Samples.** One row per individual, the same identifiers in genotypes, phenotypes and covariates. Check genotype to phenotype identity first (QTLtools `mbv` on RNA-seq BAMs, or a concordance check on a handful of known eQTLs). A sample swap costs more power than any model choice.
2. **Genotypes.** PLINK 2 `.pgen` or `.bed` for one ancestry group. Keep variants with MAF of at least 0.01 and at least 10 minor-allele carriers among the samples with a phenotype; run one ancestry group at a time or include genotype PCs and say which.
3. **Phenotypes.** A BED-like table with `#chr start end phenotype_id` then one column per sample. For expression: TMM-normalise across samples, then rank-based inverse normal transform each gene. Positions are the transcription start site, so the cis window is centred on it. For splicing: LeafCutter intron clusters, with the cluster as the group so the multiple-testing correction covers every intron of one cluster. For proteins: the platform's own normalised values (see the affinity-proteomics component).
4. **Covariates.** Genotype PCs (3 to 5 from the same samples), sex, batch and sequencing platform, and hidden-factor estimates (PEER factors or expression PCs). Choose the number of hidden factors by the number of features with a cis signal at 5% FDR, not by habit; more factors than about 1 per 10 samples removes real signal.

## Cis mapping with tensorQTL

```bash
# nominal associations for every variant in a +/- 1 Mb window of each feature
python3 -m tensorqtl GENO_PREFIX PHENO.bed.gz OUT_PREFIX --covariates COV.txt --mode cis_nominal --window 1000000

# permutation pass: one lead variant per feature with a beta-approximated empirical p-value
python3 -m tensorqtl GENO_PREFIX PHENO.bed.gz OUT_PREFIX --covariates COV.txt --mode cis --window 1000000

# independent signals per feature (forward-backward selection); needs the permutation output
python3 -m tensorqtl GENO_PREFIX PHENO.bed.gz OUT_PREFIX --covariates COV.txt --cis_output OUT_PREFIX.cis_qtl.txt.gz --mode cis_independent
```

Call FDR on the per-feature permutation p-values (Storey q-values, 5% by convention), never on the nominal table. The nominal table is for fine-mapping and colocalization. The equivalent in QTLtools is `QTLtools cis --vcf G.vcf.gz --bed P.bed.gz --cov C.txt --nominal 0.01` for nominal and `--permute 1000` for permutations, with `--grp` for grouped phenotypes such as splice clusters.

## Trans mapping

Trans is a different problem: tens of thousands of times more tests, so the power is small and cross-mapping artefacts dominate. Restrict to variants with MAF of at least 0.05, drop features whose reads cross-map to the variant's chromosome (use a mappability blacklist), and report a trans result only with replication or a stated, stricter threshold.

## Sharing across tissues or cell types

When the same features are mapped in several contexts, estimate sharing with mashr: take effect sizes and standard errors for a strong subset (the lead variant of each feature in any context) and a random subset, fit the correlation of null effects on the random subset, then `mash()` on the strong subset. Report posterior effects and local false sign rates. Do not call a QTL tissue-specific because it is non-significant in a second tissue with fewer samples: compare through mashr instead.

## Reusing public results

The eQTL Catalogue (EMBL-EBI) holds uniformly processed summary statistics for many studies and contexts. Use it when you do not hold genotypes, name the study, context, quantification method and release, and treat results from different quantification methods as different phenotypes. Sending a locus or a gene name to a public service is fine; sending the person-level data is not (see the database-access skills for the fixed hosts).

## Failure modes

- Few samples (below about 70) give a short list of the strongest signals only. Say so; do not compare counts between studies of different size.
- A lead variant is the strongest in the window, not the causal one; take credible sets from fine-mapping.
- Allele frequency and effect-allele coding must be carried through to colocalization; a sign flip is silent.
- Reference bias in RNA-seq inflates allelic effects at heterozygous sites; use WASP-filtered alignments when reads are available.
- Related samples need a mixed model or removal of one of each pair; the cis scan above assumes independence.
- Windows differ between tools (TSS-centred versus gene-body); record the window with the result.

## Related skills

- `causal-genomics-colocalization-analysis` tests whether a QTL and a GWAS signal share a variant.
- `causal-genomics-fine-mapping` turns a locus into credible sets.
- `causal-genomics-transcriptome-wide-association` and `causal-genomics-mendelian-randomization` use QTLs as instruments.
- `causal-genomics-sumstats-harmonisation-and-meta-analysis` aligns alleles before any of them.

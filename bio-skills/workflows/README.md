# workflows

## Overview

Orchestration guides that chain several topic bundles into one end-to-end analysis, each with a recommended path, alternatives and QC checkpoints between the major steps. Single-topic pipelines now live in their topic bundle as `<bundle>-pipeline` (for example atac-seq/atac-seq-pipeline). This bundle keeps the pipelines that chain several topic bundles, and the table below says which.

**Tool type:** mixed | **Primary tools:** Various (workflow-specific)

## Skills

| Skill | Description |
|-------|-------------|
| genome-assembly-pipeline | Profile, QC, assemble (short/long/HiFi/meta), polish, decontaminate, scaffold, and three-axis QC from reads |
| gwas-pipeline | Genotypes to genome-wide associations: ancestry-matched panel + strand/allele harmonization gate, controls-only HWE, joint imputation to dosages, long-range-LD-excluded PCA, structure-driven engine (GLM/LMM/SAIGE), LDSC-intercept diagnostics |
| multiome-pipeline | Joint scRNA + scATAC (Cell Ranger ARC) to a WNN-integrated annotated object: shared-barcode intersection, per-modality QC + AMULET doublets before WNN, drop depth-correlated LSI, RNA-based annotation, LinkPeaks |
| somatic-variant-pipeline | End-to-end tumor-normal somatic SNV/indel + SV/CNV pipeline (Mutect2/Strelka2) with PoN, contamination, orientation-bias filtering, and AMP/ASCO/CAP tier interpretation |
| neoantigen-pipeline | Somatic variants to ranked vaccine candidates: binding-is-single-digit-PPV, full-resolution HLA + LOHHLA gating, proximal-variant phasing (--phased-proximal-variants-vcf), CCF-not-raw-VAF clonality, rank-within-patient |
| genome-annotation-pipeline | Assembled contigs to functional annotation: pro-vs-eukaryotic fork + genetic-code-table-from-taxonomy, annotate-only-decontaminated-QC-passed-assembly (CheckM2 gate), RNA-seq+protein evidence for BRAKER3, tool+DB-version pinning |
| grn-pipeline | Single-cell data to regulons + in-silico perturbation (pySCENIC/SCENIC+/CellOracle): GRNs are undirected-by-default (report the evidence tier), species/DB-vintage matching, raw-counts-of-cleaned-cells, ctx-buys-directionality |
| timecourse-pipeline | Expression matrix to temporal gene modules: temporal DE (limma-splines/DESeq2-LRT), z-scored soft clustering (Mfuzz/tslearn), GAM trajectories, temporal-gene-background enrichment, and a design-gated circadian rhythm branch |

## Example Prompts

- "I have FASTQ files, how do I find differentially expressed genes?"
- "Run the complete RNA-seq pipeline from raw reads to DE results"
- "Process my ChIP-seq data from FASTQ to annotated peaks"
- "Analyze my 10X single-cell data end to end"
- "Call variants from my whole genome sequencing data"
- "Find structural variants from my Nanopore reads"
- "Run GWAS on my case-control study"
- "Detect CNVs from my exome sequencing"
- "Analyze my Visium spatial transcriptomics data"
- "Process my Hi-C data to find TADs and loops"
- "Analyze my CRISPR screen from FASTQ to hit genes"
- "Run metabolomics analysis from raw MS data to pathways"
- "Process my imaging mass cytometry data with spatial analysis"
- "Analyze my flow cytometry data end to end"
- "Integrate my RNA-seq, proteomics, and metabolomics data"
- "Run the TCR repertoire pipeline from FASTQ to diversity"
- "Analyze my small RNA-seq for differential miRNAs"
- "Process my Ribo-seq to translation efficiency"
- "Run m6A analysis from MeRIP-seq data"
- "Find RBP binding sites from my CLIP-seq data"
- "Find neoantigens from my somatic VCF for vaccine design"
- "Investigate this outbreak with genomic data"
- "Design CRISPR guides to knock out my target gene"
- "Build a metabolic model from my genome annotation"
- "Analyze differential splicing between my conditions"
- "Estimate tumor fraction from my plasma cfDNA"
- "Run a complete liquid biopsy pipeline for my samples"
- "Annotate my newly assembled genome from scratch"
- "Build gene regulatory networks from my single-cell data"
- "Run post-GWAS causal inference on my summary statistics"
- "Analyze my time-course expression experiment end to end"
- "Process my eDNA water samples through the full biodiversity pipeline"
- "Analyze my clinical trial data from CDISC files to odds ratios and forest plots"

## Requirements

Requirements vary by workflow. See individual skill files for specific dependencies.

```bash
# Common tools
conda install -c bioconda samtools bcftools bwa-mem2 star salmon fastp

# R/Bioconductor
BiocManager::install(c('DESeq2', 'Seurat', 'clusterProfiler'))
```

## Related Skills

- **database-access** - Download public data (SRA / GEO / NCBI Datasets / Ensembl / UniProt / interaction DBs) before running any pipeline that starts from public records
- **read-qc** - Quality control and preprocessing (first step in most workflows)
- **read-alignment** - Alignment tools used by many workflows
- **differential-expression** - DE analysis details
- **single-cell** - Single-cell analysis details
- **variant-calling** - Variant calling details
- **alternative-splicing** - Splicing analysis skills
- **liquid-biopsy** - cfDNA analysis skills
- **genome-annotation** - Genome annotation skills
- **gene-regulatory-networks** - GRN inference skills
- **causal-genomics** - Causal inference from GWAS
- **temporal-genomics** - Circadian and differential rhythmicity, periodicity, temporal clustering, trajectory modeling, dynamic GRN
- **ecological-genomics** - eDNA metabarcoding, biodiversity metrics, community ecology
- **clinical-biostatistics** - Clinical trial statistical methods

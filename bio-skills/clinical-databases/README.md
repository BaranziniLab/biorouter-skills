# clinical-databases

## Overview

Decision-grade clinical and population genetics database skills covering variant interpretation, ACMG/AMP classification, pharmacogenomics, trio variant prioritization and the public variant databases (ClinVar, dbSNP, gnomAD, MyVariant). Skills encode the ClinGen SVI 2020+ specifications, Tavtigian Bayesian point system, Pejaver 2022 PP3/BP4 calibration, Caudle 2020 CYP2D6 activity scores and current FDA, ESMO and NCCN guidance.

Tumour-wide analyses (mutational signatures, TMB, MSI) live in cancer-genomics, HLA typing in immunoinformatics and polygenic risk scores in population-genetics. This bundle keeps the lookups and the clinical interpretation of a variant.

**Tool type:** mixed | **Primary tools:** myvariant, requests, cyvcf2, PharmCAT, Cyrius, InterVar, GeneBe, Exomiser, DeNovoGear, WhatsHap

## Skills

| Skill | Description |
|-------|-------------|
| myvariant-queries | BioThings aggregator for ClinVar / gnomAD / dbSNP / dbNSFP / COSMIC / CIViC with _meta versioning |
| clinvar-lookup | VCV / SCV / RCV hierarchy, 2024 XML schema, ClinGen VCEPs, star ratings, ClinGen Allele Registry CA IDs |
| dbsnp-queries | Build 156 JSON, RsMergeArch multi-hop merge chains, SPDI canonical, ALFA vs gnomAD frequencies |
| gnomad-frequencies | v4 / v3 / v2.1.1 decision matrix, grpmax FAF95, LOEUF constraint, MID ancestry, Whiffin max-credible-AF |
| acmg-classification | Tavtigian point system, PVS1 decision tree, Pejaver REVEL/AlphaMissense calibration, Brnich OddsPath, Walker splicing, cancer AMP Tier I-IV, Horak oncogenicity points, framework choice, ClinVar leads and reanalysis (merged from variant-calling/clinical-interpretation) |
| variant-prioritization | Trio rare-disease pipeline: DeNovoGear, WhatsHap compound het, Exomiser hiPHIVE, ClinGen gene-disease validity, ACMG SF v3.2 (81 genes) |
| pharmacogenomics | CPIC vs DPWG, PharmVar, Caudle 2020 CYP2D6 activity (*10 = 0.25), Cyrius for CYP2D6 SVs, DPYD 2024 AS, PharmCAT, HLA-drug; research-review mode (no individual dose, fails closed) and array-input rules for 23andMe, AncestryDNA and MyHeritage files |

## Example Prompts

- "Resolve these HGVS variants to ClinGen Allele Registry CA IDs and pull ClinVar + gnomAD v4 grpmax FAF95"
- "Apply ACMG/AMP classification with Tavtigian point system + Pejaver 2022 REVEL calibration; check VCEP CSpec for this gene"
- "Calculate CYP2D6 activity score for *4xN/*10 using Caudle 2020 (note *4xN is clinically silent)"
- "Run PharmCAT on this VCF + Cyrius for CYP2D6 SVs; generate CPIC-compliant report"
- "Check this research array file before any pharmacogenomic call: format, build, no-calls, strand and coverage; show what is withheld"
- "Filter trio exome to candidate Mendelian variants: rare grpmax FAF95 < 0.0001 + de novo + Exomiser hiPHIVE ranking"
- "Cross-check ACMG SF v3.2 (Miller 2023; 81 genes including new CALM1/2/3) for incidental findings"
- "Summarize how the IWPC warfarin algorithm performs in African-ancestry cohorts, including the role of CYP2C9 *5/*6/*8/*11 (COAG as the ancestry-algorithm failure example); research only, no individual dose"
- "Apply Walker 2023 ClinGen Splicing Subgroup: SpliceAI DS_max + SpliceVault aberrant transcript prediction"

## Requirements

```bash
pip install myvariant requests pandas cyvcf2 hail

# PharmCAT (Java)
# Download: https://pharmcat.org

# CYP2D6 SV calling
pip install cyrius

# Variant prioritization tools
# Exomiser, DeNovoGear, WhatsHap from bioconda
conda install -c bioconda denovogear whatshap exomiser

# Variant classification
# InterVar: github.com/WGLab/InterVar
# GeneBe API: genebe.net
```

## Related Skills

- **variant-calling** - Upstream variant calling and annotation
- **variant-calling/variant-calling-annotation** - Consequence and transcript columns that feed classification
- **database-access** - General Entrez query patterns
- **causal-genomics** - Mendelian randomization (uses gnomAD + ClinVar)
- **chemoinformatics/admet-prediction** - Drug metabolism prediction
- **immunoinformatics/mhc-binding-prediction** - Downstream neoantigen prediction from HLA + TMB
- **machine-learning/biomarker-discovery** - PRS + TMB + MSI in biomarker pipelines
- **population-genetics/population-structure** - Ancestry inference for polygenic scores and HLA imputation
- **cancer-genomics** - Mutational signatures, TMB, MSI, fusions, drivers and clones
- **immunoinformatics/hla-typing** - HLA typing from sequencing data
- **population-genetics/polygenic-risk** - Polygenic risk scores
- **workflows/neoantigen-pipeline** - End-to-end neoantigen workflow

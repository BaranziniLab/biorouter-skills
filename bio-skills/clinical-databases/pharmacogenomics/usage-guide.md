# Pharmacogenomics - Usage Guide

## Overview

> **Research use only.** This skill groups genotypes into CPIC phenotype categories and summarizes guideline evidence for cohorts and papers. It never gives an individual dose or treatment change, and its code fails closed: an unknown allele, a malformed diplotype or a gene that was not fully called is Indeterminate, never normal. A real person's genotype belongs only in a chat on a private model.

Call CYP2D6, CYP2C9, CYP2C19, DPYD, TPMT, NUDT15, UGT1A1, SLCO1B1, CYP3A5, VKORC1, and other CPIC Level A pharmacogenes from sequencing data; translate diplotype to activity score (Caudle 2020) and phenotype; summarize what the CPIC and DPWG guidelines say for each phenotype group (no individual dose). Covers HLA-B*57:01 / B*15:02 / B*58:01 / A*31:01 / B*35:02 screening for ICI / antiepileptics / abacavir / minocycline, with explicit recognition of the CYP2D6 SV footgun (*4xN clinical silence), the 2024 DPYD activity-score framework, the 2025 TPMT+NUDT15 compound-IM update, and the COAG paradigmatic ancestry-algorithm failure.

## Prerequisites

```bash
# PharmCAT (CPIC-recommended multi-gene)
java -jar pharmcat.jar --help
# Download from https://pharmcat.org

# Cyrius (CYP2D6 SV-aware; mandatory for CYP2D6)
pip install cyrius
# or: conda install -c bioconda cyrius

# Aldy (alternative multi-gene)
pip install aldy

# HLA imputation from SNP arrays
# R: install.packages('HIBAG')
# Download ancestry-matched reference panel from https://hibag.s3.amazonaws.com/

# ClinPGx API (formerly PharmGKB; https://api.clinpgx.org/v1)
pip install requests pandas
```

## Quick Start

Tell the agent what to do:
- "Run PharmCAT on this VCF; supplement CYP2D6 with Cyrius; cross-reference HLA from typing"
- "Calculate CYP2D6 activity score for *4xN/*10 (this is the clinical-silence footgun)"
- "For this East-Asian research cohort, count NUDT15 *3 carriers alongside TPMT; do NOT rely on TPMT alone"
- "Apply the CPIC DPYD activity-score framework to group this research cohort by activity score (no dosing)"
- "Pre-emptive PGx panel from VCF: report all CPIC Level A genes with phenotype group and the guideline category (no dose)"
- "Count HLA-B*57:01 carriers in this research cohort; require 4-field specificity to distinguish *57:01 from *57:03"

## Example Prompts

### Multi-Gene Pipeline

> "Run PharmCAT on my cohort VCF. For samples with CYP2D6 suspected SVs (CN!=2 in BAM coverage), run Cyrius and merge outside calls. Generate per-sample CPIC report."

> "Apply Swen 2023 PREPARE-style 12-gene panel to this cohort; count the samples in each CPIC category for each drug-gene pair, as cohort totals with no per-person flag."

### CYP2D6-Specific

> "For sample with CYP2D6 *4xN/*10, compute activity score using Caudle 2020 values. Confirm *4xN is clinically silent (AS contribution = 0)."

> "Run Cyrius on this WGS BAM; report CYP2D6 diplotype + activity + phenotype + copy number. Cross-check against PharmCAT prediction."

> "Genotype *2xN/*4 (copy number not counted). Is this an Ultra-rapid Metabolizer? Show the activity score calculation, and say what is missing."

### DPYD 2024 Framework

> "Apply the CPIC DPYD activity-score framework to my research cohort. Report activity score and phenotype group per sample, with both alleles and phase stated; mark any sample whose variants were not all called as Indeterminate. Note: c.85T>C is NOT in the CPIC actionable set. Do not give doses."

> "For this African-ancestry research cohort, list the DPYD variants called beyond the 4-variant CPIC core panel, and count the samples carrying each one."

### TPMT + NUDT15

> "Apply Maillard 2026 update: compound TPMT IM + NUDT15 IM is a different CPIC category from single-gene IM. Report which category applies and quote what the guideline says for that group; do not give a dose."

> "Screen East-Asian thiopurine cohort for NUDT15 *3 (c.415C>T, rs116855232). Do NOT rely on TPMT-only testing."

### HLA Screening

> "Count HLA-B*57:01 carriers in this research cohort (abacavir hypersensitivity association); require 4-field. Distinguish *57:01 (risk) from *57:02 / *57:03 (no risk)."

> "Count the carriers of B*15:02 (carbamazepine SJS), B*58:01 (allopurinol) and B*13:01 (dapsone) in this Han Chinese research cohort, as a carrier count and frequency per allele with no per-person result."

> "Impute HLA from SNP-array genotypes using HIBAG with the ancestry-matched reference panel."

### Research-review mode and array files

> "Review the CPIC and DPWG evidence for CYP2C19 and clopidogrel as a research summary for a paper. Give the evidence and where the two guidelines differ; no recommendation for any person."

> "I have a 23andMe raw data file from a research volunteer (private model confirmed). Run the array input checks first: format, build, no-calls, partial calls, strand and coverage. Show the data-quality block and every withheld gene before any phenotype group."

> "The build check says unknown_build. What happens to the gene calls?" (Every gene is withheld as Indeterminate; the file's rsIDs cannot be trusted either.)

> "What dose of this drug should I take with my result?" The answer is the refusal pattern in `references/research-review-mode.md`: a research review cannot advise on a person's treatment; a prescriber and a validated clinical test can.

### Clopidogrel and CYP2C19

> "For a research summary on CYP2C19 *2/*17 (an Intermediate Metabolizer, not Normal), cite what CPIC says about P2Y12 agents, with the TAILOR-PCI sensitivity analyses and the Pereira 2021 meta-analysis. Do not choose a drug for a person."

### Warfarin Cross-Ancestry

> "For a research summary, describe how the IWPC warfarin algorithm performs in African-ancestry cohorts, including the role of CYP2C9 *5/*6/*8/*11, and document why COAG is the paradigmatic ancestry-algorithm failure. Do not compute a dose for any person."

## What the Agent Will Do

0. State that the work is research only and that a real person's genotype stays in a private-model chat.
1. Choose appropriate tool stack: PharmCAT for the multi-gene panel + Cyrius for CYP2D6 (SV-aware) + dedicated HLA typer for HLA loci.
2. Apply Caudle 2020 activity values for CYP2D6 (note *10 = 0.25, not 0.5).
3. Handle CYP2D6 SV correctly: *4xN is clinically silent; *1xN/*2xN multiply functional activity.
4. Apply CPIC DPYD activity-score framework (not single-variant logic), scoring both alleles and keeping phase; report a group, never a dose.
5. Pair TPMT + NUDT15 for thiopurines; group compound TPMT+NUDT15 IM by the Maillard 2026 update and cite what it says for that group; give no dose.
6. Require 4-field HLA resolution for PGx screening; distinguish risk-allele from non-risk family members.
7. For African-ancestry warfarin cohorts, explicitly include CYP2C9 *5/*6/*8/*11 in the research summary and document the COAG failure rationale; never produce an individual dose.
8. Cite both CPIC and DPWG when they disagree.

## Tips

- PharmCAT is the CPIC-recommended multi-gene tool; pair with Cyrius for CYP2D6 SVs.
- Cyrius is 99.3% accurate on GeT-RM reference samples vs Aldy 82-87% vs Stargazer 84%.
- CYP2D6 *4xN is clinically silent (no-function * N = 0). This is the most common reportable error in clinical PGx.
- Caudle 2020 reset CYP2D6 *10 activity from 0.5 to 0.25; reclassified large fractions of East-Asian populations to IM.
- The CPIC DPYD guideline uses the activity-score framework (not single-variant logic); c.85T>C is NOT in the CPIC actionable set despite frequent commercial reporting.
- TPMT-only testing misses NUDT15 *3 (~9.8% frequency in East Asians vs <1% EUR). Always pair TPMT + NUDT15.
- HLA-B*57:01 vs *57:02 / *57:03 distinguishes abacavir risk vs no-risk; require 4-field.
- HLA-B*35:02 (minocycline DILI) vs *35:01 (TMP-SMX DILI); different drugs, different alleles.
- COAG (Kimmel 2013 *NEJM*) failed in African Americans because the algorithm omitted CYP2C9 *5/*6/*8/*11; paradigmatic ancestry-algorithm failure.
- TAILOR-PCI primary endpoint was negative (HR 0.66, p=0.06), but Pereira 2021 meta-analysis of 7 RCTs shows ~30% MACE reduction.
- PREPARE (Swen 2023) showed 30% reduction in actionable ADRs with pre-emptive 12-gene panel.
- CPIC vs DPWG: CPIC tells you what to do once you have a result; DPWG also advises whether to test. They sometimes disagree.
- HLA imputation from SNP arrays drops 10-20 percentage points without ancestry-matched reference panels.
- CYP3A5 *3/*3 is the COMMON state in non-AFR (non-expressers); expressers (any *1) have lower tacrolimus exposure at the same dose in published cohorts; any dosing question goes to the clinician and the current CPIC guideline.

## Related Skills

- immunoinformatics/hla-typing - HLA-B*57:01, B*15:02, B*58:01, A*31:01 typing
- clinical-databases/clinvar-lookup - Non-PGx variant pathogenicity
- clinical-databases/variant-prioritization - Rare-disease pipeline
- clinical-databases/myvariant-queries - Aggregated PGx variant annotation
- chemoinformatics/admet-prediction - Drug metabolism prediction

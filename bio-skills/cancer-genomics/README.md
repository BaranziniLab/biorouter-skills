# cancer-genomics

## Overview

Tumour-level somatic genomics once the variants are called: mutational signatures, tumour mutation burden, microsatellite instability, gene fusions, driver genes under selection, and the clonal structure of the tumour. The skills encode the choices that change a result: which signature catalogue and which burden cutoff, which fusion caller for which library, how hypermutated samples and covariates enter a driver test, and why a variant allele fraction has to be turned into a cancer cell fraction before it is clustered.

All of it is research method guidance. A result here is a candidate for a validated clinical assay, not a clinical finding.

**Tool type:** mixed | **Primary tools:** SigProfilerAssignment, MuSiCal, MSIsensor-pro, STAR-Fusion, Arriba, FusionInspector, dNdScv, OncodriveFML, PyClone-VI, MOBSTER

## Skills

| Skill | Description |
|-------|-------------|
| somatic-signatures | COSMIC v3.4 (SBS40a/b/c split; SBS17b 5-FU; SBS10a-d POLE/POLD1), MuSiCal mvNMF, HRDetect, FFPE-as-SBS30 correction, Petljak A3A dominance |
| tumor-mutational-burden | Vega 2021 FoCR harmonization; Ramos-Paradas 2021 TMB2 panel-equivalent cutoffs (FoundationOne 0.8 Mb scored; TSO500 7.8; Oncomine 8.4), FDA pembrolizumab pan-tumor, McGrail 2021 tumor-type exclusions, HLA-LOH |
| msi-detection | MSIsensor-pro tumor-only, MSIsensor-ct cfDNA, MANTIS, Lynch syndrome workflow (IHC + MSI + MLH1 methylation), POLE-exo vs MMR-D disambiguation |
| gene-fusion-detection | Fusion callers for tumour RNA-seq and long reads (STAR-Fusion, Arriba, FusionCatcher, FusionInspector, LongGF, JAFFAL, CTAT-LR-fusion); STAR settings; read-through, paralog and recurrent-in-normal artifacts; frame and domain checks |
| driver-gene-detection | dNdScv, OncodriveFML and MutSig2CV: what each tests, mutation-table preparation, hypermutated samples, covariates, q-values and per-class dN/dS |
| clonal-architecture | Cancer cell fraction from VAF, copy number and purity; PyClone-VI input and fit; MOBSTER for one sample and the neutral tail; what depth supports |

## Method Selection

| Question | Use |
|----------|-----|
| Which mutational processes shaped this genome? | somatic-signatures |
| Is this tumour hypermutated, and is it MSI-high? | tumor-mutational-burden, msi-detection |
| Does this RNA-seq sample carry a fusion? | gene-fusion-detection |
| Which genes are mutated more than chance in this cohort? | driver-gene-detection |
| Are these mutations clonal or subclonal? | clonal-architecture |
| What is the copy number, purity and ploidy that clonal-architecture needs? | copy-number (allele-specific-copy-number, hrd-scoring) |
| What is the evidence for this single variant? | clinical-databases |

## Example Prompts

- "Extract de novo SBS signatures from this 100-sample WGS cohort with SigProfilerExtractor stability gates"
- "Calculate TMB on TSO500 panel; apply the TMB2 (Ramos-Paradas 2021) equivalent threshold (7.8/Mb)"
- "Run MSIsensor-pro tumor-only; apply the Lynch syndrome workflow if MSI-H with retained IHC"
- "Distinguish a POLE-exo hypermutator (SBS10a/10b; typically MSI-stable) from MMR-D (SBS6/15/26/44; MSI-H)"
- "Run Arriba and STAR-Fusion on these tumour RNA-seq samples and keep only the fusions both callers support"
- "Remove read-through and recurrent-in-normal fusions, then check the survivors with FusionInspector"
- "Prepare a dNdScv input from this MAF, leave out the hypermutated samples and list the genes with q below 0.1"
- "Turn these allele counts, copy-number segments and purities into a PyClone-VI input and a first-pass CCF table"
- "Is this driver mutation clonal in every region of the tumour?"

## Requirements

```bash
# Signatures, burden and MSI
pip install SigProfilerMatrixGenerator SigProfilerExtractor SigProfilerAssignment
conda install -c bioconda msisensor-pro msisensor

# Fusions (STAR is needed by both callers; use the version each documents)
conda install -c bioconda star arriba star-fusion

# Driver genes (R)
# remotes::install_github("im3sanger/dndscv")
pip install oncodrivefml

# Clonal architecture
pip install pyclone-vi
# remotes::install_github("caravagnalab/mobster")
```

## Related Skills

- **clinical-databases** - Variant evidence, ACMG/AMP classification and pharmacogenomics
- **copy-number** - Purity, ploidy, allele-specific copy number, HRD scoring and recurrent copy-number events
- **variant-calling** - Calling the somatic variants these skills start from
- **liquid-biopsy** - Tracking tumour mutations and clones in plasma
- **immunoinformatics** - Neoantigen prediction from the mutations and HLA types
- **alternative-splicing** - Splice outliers that are not fusions

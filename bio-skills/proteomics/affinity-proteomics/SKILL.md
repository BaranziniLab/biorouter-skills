---
name: proteomics-affinity-proteomics
description: Analyse affinity-based plasma and serum proteomics (Olink NPX from Explore, Target and Flex panels; SomaScan RFU) before any association testing. Covers the units, limit of detection, plate and batch normalisation, bridging samples, SomaScan hybridisation, median and adaptive normalisation (ANML), epitope-altering variants, and how the two platforms differ. Use before differential abundance, pQTL or Mendelian randomization on proteins.
license: Apache-2.0
tool_type: mixed
primary_tool: OlinkAnalyze
user-invocable: false
metadata:
  version: "1.3.0"
  origin: "in-house"
  credit: "Made by the Baranzini Lab (Wanjun Gu, UCSF)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Affinity proteomics (Olink and SomaScan)

Affinity platforms measure a protein by binding, not by peptide mass. The numbers have platform-specific units, floors and artefacts, and a protein's measurement can change because a variant altered its binding site, not its abundance.

## Version compatibility

Written for the OlinkAnalyze R package 4.x and the SomaDataIO R package 6.x. The calls follow each package's documentation and were not run in this build; check `packageVersion()` and the help pages before use.

## Olink (proximity extension assay)

- **Unit.** NPX (Normalised Protein eXpression) is on a log2 scale, relative within a panel and run. A difference of 1 NPX is a two-fold change in the amount of protein within the assay's range. NPX values from different panels or products are not on one scale; Olink Explore and Target 96 values of the same protein are not interchangeable without bridging.
- **Limit of detection (LOD).** Each assay has a LOD per plate, from negative controls. Count and report the share of samples below LOD for every protein. Keep values below LOD with the measured NPX in the usual analysis, flag them, and drop a protein when most samples are below LOD; do not replace by zero (NPX is a log scale and zero is a real value).
- **Controls and QC.** Use the vendor's QC warnings: a sample that fails the plate controls or the internal-control deviation is flagged, and a sample failing on one panel can pass on another. Show the number removed per reason.
- **Plates and batches.** Randomise cases and controls across plates; include inter-plate controls. Normalise with bridging samples when projects or lots differ: `olink_normalization()` in OlinkAnalyze with the same samples run in both projects (use at least 8 bridging samples, more when the proteins' ranges differ).
- **Analysis.** `olink_ttest`, `olink_anova` and `olink_lmer` run the usual tests on NPX with multiple-testing correction; for repeated measures use a mixed model with a participant term.

## SomaScan (SOMAmer aptamers)

- **Unit.** RFU (relative fluorescence units), strongly right-skewed; analyse `log2(RFU)`. Values are relative to the run and to the dilution group.
- **Normalisation chain.** Hybridisation control normalisation, median signal normalisation within dilution groups and, in the 7K and 11K menus, adaptive normalisation by maximum likelihood (ANML) against a reference. Say which steps were applied. Compare only data on the same normalisation, assay version (5K, 7K, 11K) and matrix (plasma or serum). Use SomaDataIO's `read_adat()` to keep the feature table (aptamer to protein, UniProt, Ensembl) with the values.
- **Calibration.** Plate calibration and inter-run calibration scale factors can be large for some aptamers. Flag aptamers with extreme scale factors.
- **Quality.** The sample-level normalisation scale factors should sit between 0.4 and 2.5; samples outside are flagged by the vendor.

## Both platforms

1. **Epitope-altering variants.** A missense variant in a protein can change how well an aptamer or antibody binds, so the protein level looks different in carriers although the amount is the same. In a pQTL or MR analysis, check the cis variants for protein-altering annotations and drop or flag the protein; compare platforms, since a signal that appears on one platform and not the other is a warning.
2. **Platform disagreement.** Correlation between platforms for one protein is often modest; do not pool them as if they were replicates. Replicate on the other platform and say how many proteins agree.
3. **Covariates.** Age, sex, batch, plate, time of day, fasting, freezing time and kidney function change many proteins. Record them and include the ones that matter for the question.
4. **Missingness and sample matrix.** Plasma anticoagulant (EDTA, heparin, citrate) changes some proteins; do not mix matrices.
5. **Multiple testing.** With thousands of proteins, control the false discovery rate and report effect sizes with intervals.

## Failure modes

- Treating NPX as a count or taking its log again.
- Comparing NPX between projects without bridging.
- Calling a protein "not detected" when it is only below LOD in a single plate.
- Using MR on a cis-pQTL that is an epitope-altering variant.

## Related skills

- `proteomics-differential-abundance` for tests that start from a clean abundance table.
- `causal-genomics-proteome-mr-drug-target` for cis-pQTL Mendelian randomization with these platforms.
- `causal-genomics-qtl-mapping` for pQTL mapping with individual-level genotypes.
- `proteomics-proteomics-qc` for mass-spectrometry QC, which does not apply to these assays.

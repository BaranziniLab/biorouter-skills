---
name: variant-calling-somatic-variant-calling
description: Call somatic SNVs and indels from tumour and matched normal sequencing with GATK Mutect2 (panel of normals, germline resource, contamination and orientation-bias filters), cross-check with Strelka2 or DeepSomatic, build a consensus call set, and separate clonal haematopoiesis (CHIP) from tumour variants. Use for tumour-normal and tumour-only exome, panel or whole-genome data after alignment and duplicate marking.
license: Apache-2.0
tool_type: cli
primary_tool: gatk
user-invocable: false
metadata:
  version: "1.3.0"
  origin: "in-house"
  credit: "Made by the Baranzini Lab (Wanjun Gu, UCSF)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Somatic variant calling

Somatic callers separate variants that arose in the tumour from the person's germline variants and from artefacts. The result is only as good as the normal, the panel of normals (PoN) and the filters, so this component fixes those first.

This component is for research data. A somatic call list is not a clinical report; it carries no clinical interpretation and no treatment advice. Clinical use needs a validated pipeline and a qualified reviewer.

## Version compatibility

Written for GATK 4.5 or later (Mutect2, FilterMutectCalls, GetPileupSummaries, CalculateContamination, LearnReadOrientationModel), Strelka2 2.9.x, DeepSomatic 1.7 or later, bcftools 1.19 or later. The commands follow each tool's documentation and were not run in this build; check each `--help` on the installed version.

## Inputs to settle first

1. **Aligned, duplicate-marked, base-recalibrated reads** for tumour and matched normal against one reference build, with read groups that carry distinct sample names. Say which build and which contigs.
2. **A panel of normals** built from normals sequenced with the same kit, instrument and pipeline (at least 40 samples is the usual advice; a public gnomAD-derived PoN is a weaker stand-in). A PoN removes recurrent technical artefacts; it cannot remove artefacts of a different library prep.
3. **A germline resource** (the gnomAD allele-frequency VCF for the build) so common germline variants are not called somatic in tumour-only mode.
4. **Target intervals** for exome and panel data, with padding of 100 bases.
5. **The fraction of tumour cells and the depth** you expect; calls below roughly 5 percent allele fraction need depth above 500x and a duplex or UMI design to be trusted.

## Tumour with matched normal

```bash
gatk Mutect2 -R REF.fa -I tumour.bam -I normal.bam -normal NORMAL_SAMPLE_NAME \
  --germline-resource af-only-gnomad.vcf.gz --panel-of-normals pon.vcf.gz \
  --f1r2-tar-gz f1r2.tar.gz -L targets.interval_list -O unfiltered.vcf.gz
gatk LearnReadOrientationModel -I f1r2.tar.gz -O read-orientation-model.tar.gz
gatk GetPileupSummaries -I tumour.bam -V common_biallelic.vcf.gz -L common_biallelic.vcf.gz -O tumour.pileups.table
gatk GetPileupSummaries -I normal.bam -V common_biallelic.vcf.gz -L common_biallelic.vcf.gz -O normal.pileups.table
gatk CalculateContamination -I tumour.pileups.table -matched normal.pileups.table -O contamination.table --tumor-segmentation segments.table
gatk FilterMutectCalls -R REF.fa -V unfiltered.vcf.gz --contamination-table contamination.table \
  --tumor-segmentation segments.table --ob-priors read-orientation-model.tar.gz -O filtered.vcf.gz
```

Keep records whose FILTER is `PASS`; read the filter names of the rest before discarding them. The orientation-bias model matters most for FFPE and oxidised samples (G to T and C to A artefacts).

## Tumour only

Without a normal, germline variants are the main error. Use the germline resource and a PoN, drop variants at gnomAD population frequency above 0.0001 unless they are known hotspots, say in the report that calls are tumour-only, and never report a variant as somatic without that qualifier. Rare germline variants will remain in the list.

## Second caller and consensus

Run a second, differently built caller on the same BAMs: Strelka2 (`configureStrelkaSomaticWorkflow.py` then `runWorkflow.py`), or DeepSomatic for a learned model. Use the intersection for a high-precision list and the union with a flag for sensitivity; record which caller made each call. Normalise and decompose multi-allelic records with `bcftools norm -m -any -f REF.fa` before comparing callers, or the same variant will look different in each file.

## Clonal haematopoiesis (CHIP)

A variant at 1 to 30 percent allele fraction in blood in genes such as DNMT3A, TET2, ASXL1, JAK2 and TP53 in a person with a tumour may be CHIP rather than tumour. In tumour-normal pairs with a blood normal, the CHIP variant appears in both samples with a similar allele fraction and is removed as germline-like; in tumour-only data it stays. Compare with the normal, annotate CHIP-gene hotspots, and say which calls could be CHIP.

## Failure modes

- A normal that contains tumour (a contaminated normal) removes real somatic calls. Check the allele fraction of tumour calls in the normal.
- A PoN built on a different capture kit leaves kit-specific artefacts in place.
- Skipping the orientation and contamination filters is the commonest cause of a long list of low-fraction G to T calls.
- Strand-biased or position-clustered calls at the ends of reads are artefacts; inspect a few in IGV before trusting a new pipeline.
- Hypermutated tumours (mismatch-repair deficiency, POLE) overwhelm panel-based filters; do not force the same thresholds on them.

## Related skills

- `variant-calling-filtering-best-practices`, `variant-calling-normalization` and `variant-calling-annotation` handle the steps after calling.
- `variant-calling-structural-variant-calling` covers rearrangements.
- `cancer-genomics-somatic-signatures`, `cancer-genomics-tumor-mutational-burden` and `cancer-genomics-msi-detection` start from a clean somatic call set.
- `workflows-somatic-variant-pipeline` is the end-to-end pipeline that links these steps.

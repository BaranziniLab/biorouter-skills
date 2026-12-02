---
name: population-genetics-local-ancestry-and-ibd
description: Infer local ancestry along each genome (RFMix, FLARE, Gnomix) and identity-by-descent segments between people (hap-ibd, ibd-ne, IBIS, GERMLINE-style methods), and use both responsibly. Covers phased input, reference panel choice, admixture time, segment length cut-offs, relatedness limits, and privacy of kinship output. Use for admixed cohorts, ancestry-aware association testing and relatedness structure.
license: Apache-2.0
tool_type: cli
primary_tool: flare
user-invocable: false
metadata:
  version: "1.3.0"
  origin: "in-house"
  credit: "Made by the Baranzini Lab (Wanjun Gu, UCSF)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Local ancestry and identity by descent

Local ancestry assigns each genomic segment of an admixed person to a source population. IBD finds long segments two people share because of recent common ancestry. Both start from phased genotypes, and both give wrong answers when the reference panel or the phasing is a poor fit.

## Version compatibility

Written for FLARE 0.5, RFMix v2.03, hap-ibd 1.0 and ibd-ne 05May22 (Java tools), Beagle 5.4 for phasing and bcftools 1.19. The commands follow each tool's documentation and were not run in this build; check each tool's usage message.

## Prepare

1. **One build, one panel.** Study and reference data on the same build, same strand and the same variants after intersection. Report how many variants remain.
2. **Phasing.** Phase the study samples (Beagle 5.4: `java -jar beagle.jar gt=study.vcf.gz ref=ref.vcf.gz map=plink.GRCh38.map out=phased impute=false`), with a genetic map for the build. Local ancestry and IBD depend on phase quality; report the phasing method and, if available, the switch error from trios.
3. **Reference panel for local ancestry.** Choose source populations that match the admixture (for example African, European and Indigenous American components for many Latin American cohorts) with at least 100 haplotypes per source when you can; a missing source gets absorbed by the nearest one. Remove close relatives from the panel and from each other.
4. **Cleaning.** Drop variants with low call rate and high missingness, and keep a common-variant set (MAF above 0.01 in the panel).

## Local ancestry

- **FLARE**: `java -jar flare.jar ref=ref.vcf.gz ref-panel=panel.map gt=study.phased.vcf.gz map=plink.map out=flare nthreads=8`. It returns per-haplotype ancestry calls with probabilities and, optionally, estimates of global ancestry proportions and admixture times.
- **RFMix v2**: `rfmix -f study.vcf.gz -r ref.vcf.gz -m sample_map.txt -g genetic_map.txt --chromosome=22 -o rfmix`. Gives per-window posterior calls; tune the window and the number of generations since admixture.
- Report calls with their posterior probability and drop calls below a stated threshold (0.9 is typical). Report the admixture time estimate with its interval, not a point.
- Use cases: ancestry-specific effect sizes in an admixed cohort (include local ancestry as a covariate or use a joint model), admixture mapping, and checking global ancestry used as a covariate.

## IBD

- **hap-ibd**: `java -jar hap-ibd.jar gt=phased.vcf.gz map=plink.map out=ibd min-seed=2.0 min-output=2.0` with lengths in centimorgans. `ibd-ne` then estimates recent effective population size from the segment length distribution.
- **IBIS** works on unphased data for relatedness segments when phasing is not available.
- Choose the length cut-off by the question: segments above about 5 cM are rarely false in a well-phased panel, and shorter segments reflect older relatedness but include many false positives.
- Segments are shared when a recent ancestor exists; total IBD length gives relatedness, a pattern of one or two segments suggests the type of relation. Say how a pair's kinship was inferred; do not name a relationship from IBD alone.

## Privacy

IBD and kinship output is identifying. A table of pairs with shared lengths can reveal relatives, and local ancestry calls are sensitive. Keep both inside the study's data-use limits: do not post them, do not send them to a public service, and share only aggregates (counts, group-level tract-length summaries) unless consent covers more. This component runs offline.

## Failure modes

- A reference panel with a missing source population, so one ancestry is inflated in all samples.
- Unphased data given to a phased method.
- Using IBD cut-offs in base pairs rather than centimorgans, or a genetic map from another build.
- Long segments from the centromere or other low-recombination regions counted as IBD.
- Reporting ancestry fractions of an individual from local ancestry without the global model's uncertainty.

## Related skills

- `population-genetics-population-structure` for global ancestry and PCA, `population-genetics-linkage-disequilibrium`, `population-genetics-selection-statistics` (ancestry-specific selection), `population-genetics-association-testing` (ancestry covariates) and `phasing-imputation` components for phasing.
- `population-genetics-demographic-inference` for models that use the same segments.

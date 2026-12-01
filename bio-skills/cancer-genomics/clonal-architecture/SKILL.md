---
name: cancer-genomics-clonal-architecture
description: Infers the clonal structure of a tumour from somatic mutation allele counts, copy number and purity, using PyClone-VI for multi-sample clustering and MOBSTER for tail-aware single-sample clustering. Use when turning variant read counts into cancer cell fractions, building the PyClone-VI input table from mutation, segment and purity files, choosing between PyClone-VI and MOBSTER, deciding how many clusters the depth supports, telling a neutral tail from a subclone, or deciding whether a driver is clonal. Not for calling the mutations (see variant-calling), estimating purity and ploidy (see copy-number), building a full phylogeny, or deciding what a subclone means for treatment.
license: Apache-2.0
tool_type: mixed
primary_tool: PyClone-VI
user-invocable: false
metadata:
  version: "1.0.0"
  origin: "in-house"
  credit: "Made by the Baranzini Lab (Wanjun Gu, UCSF)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

## Version Compatibility

Clustering results depend on the copy-number calls, the purity estimate and the sequencing depth, so record all three with every result.

- CLI: `pyclone-vi --help`, then `pyclone-vi fit --help` to confirm the options of the installed version
- R: `packageVersion("mobster")` then `?mobster_fit`

Research use only. A subclone found here is an inference from bulk sequencing, not a measured cell population.

# Clonal Architecture

**"Which mutations are clonal and which belong to subclones?"** -> Gather allele counts, the copy number at each mutation and the tumour purity, convert counts into cancer cell fractions (CCF), cluster mutations that share a CCF, then check that the clusters are supported by the depth you have.

## Why the raw allele fraction is not enough

A variant allele fraction (VAF) mixes four things: the fraction of cells carrying the mutation, the copy number at that locus in tumour and in normal cells, how many copies carry the mutation, and the purity of the sample. Two mutations present in every tumour cell can sit at VAF 0.5 and 0.33 because one is on a gained segment. A cluster built on VAF alone splits one clone in two and merges real subclones.

For one mutation the cancer cell fraction is

`CCF = VAF * (purity * CN_tumour + (1 - purity) * CN_normal) / (purity * multiplicity)`

where `multiplicity` is the number of copies that carry the mutation (at least 1, at most the major copy number). The multiplicity is unknown in bulk data, so tools either infer it or assume the simplest value. A CCF clearly above 1 usually means the multiplicity or the copy number is wrong, not that more than all the cells carry the mutation.

## Choose the method

| Situation | Method | Why |
|-----------|--------|-----|
| Two or more samples from one patient (regions, time points) | PyClone-VI | Uses the pattern of CCF across samples, which separates subclones that one sample cannot |
| One sample, good depth, a question about subclones versus a neutral tail | MOBSTER | Models the VAF distribution as Beta clusters plus a power-law tail that neutral evolution leaves in the low VAF range, so the tail is not mistaken for subclones |
| One sample, copy-number neutral regions only | Either, restricted to those mutations | Removes the multiplicity question |
| Low depth (under about 50x per mutation) | Report clonal versus subclonal at most | Binomial noise at low depth makes cluster positions unstable |

PyClone-VI is a variational approximation of the PyClone model, so it is fast and scales to many mutations. It needs allele counts, copy number and purity per mutation per sample.

## Build the PyClone-VI input

One row per mutation per sample, tab separated, with these columns: `mutation_id`, `sample_id`, `ref_counts`, `alt_counts`, `major_cn`, `minor_cn`, `normal_cn`, `tumour_content`. A mutation must appear in every sample you want clustered together, with the same `mutation_id`, including samples where it has zero alternate reads.

`examples/build_pyclone_input.py` builds that table from three plain files (mutation counts, allele-specific copy-number segments, a purity table) and can also write a first-pass CCF table for a sanity check. It drops mutations that fall in no segment or on the sex chromosomes and says how many, because those choices change the clusters.

## Fit and read the clusters

```bash
pyclone-vi fit -i pyclone_input.tsv -o fit.h5 -c 40 -d beta-binomial -r 10
pyclone-vi write-results-file -i fit.h5 -o clusters.tsv
```

`-c` is the maximum number of clusters the model may use (it prunes unused ones), `-d` the density (use `beta-binomial` when read counts are overdispersed, which is common) and `-r` the number of random restarts. Compare restarts: if the cluster count or the main cluster positions move between restarts, the data do not support that resolution.

Read the output in this order:

1. **Cluster sizes.** A cluster with only a few mutations is not a subclone you can believe. Look for a minimum of roughly ten mutations before interpreting one.
2. **Cluster CCF per sample.** One cluster near CCF 1 in every sample is the clonal cluster. A cluster that is high in one sample and low in another is a branch.
3. **Drivers.** Place known driver mutations (see driver-gene-detection) in their clusters. A driver in the clonal cluster is early. A driver only in a subclone is a late or branch event.
4. **Depth.** Mean depth at the clustered mutations should be in the hundreds for a small subclone to be visible. State the depth with the result.

## MOBSTER for one sample

MOBSTER fits a mixture of Beta distributions for clones plus a Pareto (power-law) tail for neutral subclonal mutations, then compares models with different numbers of clones with and without the tail. Use it on copy-number neutral, diploid mutations of one sample, and treat a fitted tail as the default explanation for a spread of low-VAF mutations before calling it a subclone.

```r
library(mobster)
fit <- mobster_fit(data.frame(VAF = vaf_values), K = 1:3, samples = 5, init = "peaks",
                   tail = c(TRUE, FALSE), seed = 1)
best <- fit$best
```

Check the arguments against `?mobster_fit` for the installed version, because its interface has changed between releases. The `data` frame needs a `VAF` column and, for a multi-karyotype fit, a `karyotype` column.

## Common mistakes

- Clustering raw VAF across segments with different copy number.
- Using a purity from a different sample, or from a segmentation that disagrees with the one used for copy number.
- Reading a CCF above 1 as meaningful instead of fixing multiplicity and copy number.
- Reporting subclones from a single low-depth sample.
- Treating the number of clusters as a measurement. It depends on depth, prior and restarts.
- Forgetting that mutations lost to copy-number loss or sitting in a lost allele are invisible in the later sample.

## Related skills

- copy-number/allele-specific-copy-number - Purity, ploidy and major and minor copy number for the input
- copy-number/subclonal-copy-number - Clonal structure of copy-number events
- cancer-genomics/driver-gene-detection - Which clusters carry drivers
- cancer-genomics/somatic-signatures - Signatures that change between clones
- cancer-genomics/gene-fusion-detection - Fusions as clonal markers
- liquid-biopsy/liquid-biopsy-ctdna-mutation-detection - Tracking clones in plasma
- variant-calling/somatic-variant-calling - Producing the calls (when installed)

## References

- Gillis S, Roth A. PyClone-VI: scalable inference of clonal population structures using whole genome data. BMC Bioinformatics 21, 571 (2020).
- Caravagna G et al. Subclonal reconstruction of tumors by using machine learning and population genetics. Nature Genetics 52, 898 (2020). The MOBSTER method.
- Williams MJ et al. Identification of neutral tumor evolution across cancer types. Nature Genetics 48, 238 (2016). The neutral tail in the VAF distribution.

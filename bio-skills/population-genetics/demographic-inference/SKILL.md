---
name: population-genetics-demographic-inference
description: Infer population size history, splits and migration from genetic variation with PSMC and MSMC2 (single genomes or a few), SMC++ (many unphased genomes), the site frequency spectrum with dadi or moments, and Relate or tsinfer for genealogies. Covers mutation rate and generation time, masking, model comparison and the uncertainty to report. Use for population size trajectories, split times and migration questions.
license: Apache-2.0
tool_type: mixed
primary_tool: msmc2
user-invocable: false
metadata:
  version: "1.3.0"
  origin: "in-house"
  credit: "Made by the Baranzini Lab (Wanjun Gu, UCSF)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Demographic inference

A demographic model turns genetic variation into a history: how large a population was, when two populations separated, how much migration there was. The numbers depend on the mutation rate and generation time you assume, and a good fit is not proof that the model is right.

## Version compatibility

Written for MSMC2 2.1.x, PSMC 0.6.5, SMC++ 1.15, dadi 2.3, moments 1.1 and Relate 1.2. The command shapes follow each tool's documentation and were not run in this build; read each tool's help before use.

## Choose the method by the data and the question

| Data | Question | Method |
|---|---|---|
| One diploid genome | population size history | PSMC |
| 1 to 8 phased haplotypes | size history and recent split timing | MSMC2 |
| Many unphased genomes | size history, split time | SMC++ |
| Many samples, several populations | split, migration, size change in a model you choose | dadi or moments on the site frequency spectrum |
| Many samples, a genealogy | local trees, ages of alleles | Relate or tsinfer and tsdate |

Single-genome methods (PSMC, MSMC2) see old history well and the last few thousand years poorly; frequency-spectrum methods see recent history better with many samples.

## Inputs

1. **Callability masks.** Say where the genome was callable (coverage within a range, mappability above a threshold) and give that mask to the tool; a short callable fraction drags the inferred mutation density. MSMC2 uses per-sample and mappability mask files (`--mask` style inputs generated with the `bamCaller.py` helper and `generate_multihetsep.py`).
2. **Phasing for MSMC2.** Phased haplotypes for any cross-population analysis; unphased input only for single genomes.
3. **Mutation rate and generation time.** State them, with the source. Human values of about 1.25e-8 per base per generation (germline pedigree estimates) and 25 to 29 years per generation are common, and the choice scales every time and size in the output. Show results for at least two plausible mutation rates, or say that all times are conditional on one.
4. **Sample choice.** Unrelated individuals, a single population per run unless the method is cross-population, and a statement on coverage (PSMC needs about 18x or more per genome for stable calls).

## Running

- **PSMC**: `fq2psmcfa` on a consensus, then `psmc -N25 -t15 -r5 -p "4+25*2+4+6" -o out.psmc in.psmcfa`, with 100 bootstraps from `splitfa` to get the interval; plot with `psmc_plot.pl -u MUTRATE -g GENTIME`.
- **MSMC2**: `msmc2 -t 8 -p 1*2+25*1+1*2+1*3 -o out input1.txt input2.txt`; for cross-population analysis compute the relative cross-coalescence rate and report the time at which it reaches 0.5, with block-bootstrap intervals.
- **SMC++**: `smc++ vcf2smc` per chromosome and sample set, then `smc++ estimate MUTRATE data/*.smc.gz`, `smc++ plot`; use `--timepoints` and a spline to avoid noise.
- **dadi and moments**: build the site frequency spectrum with a stated projection and folding, define a model (`dadi.Demographics2D.split_mig` is the standard split-with-migration), fit from several random starting points, and compare models by log-likelihood or AIC. Fit with at least 10 starting points and report whether the best fits agree.
- **Relate**: needs a recombination map and a mutation rate; produces trees whose uncertainty must be sampled.

## Report

- The mutation rate, generation time, mask and sample list.
- Intervals from bootstraps, not point curves.
- Model comparison: the models tried, their fits, and why one was chosen.
- What the model cannot say: archaic admixture, structure within a sampled population and selection can all look like size changes.

## Failure modes

- Population structure read as a size change: a structured population produces a signal like a bottleneck.
- Reporting very recent or very ancient parts of a curve that the method cannot see.
- Comparing curves from different mutation rates or masks.
- A good fit treated as evidence of the true history; several histories fit one spectrum.
- Phasing errors inflating recent coalescence in MSMC2.
- Treating a curve as a person-level result; keep it at the population level.

## Related skills

- `population-genetics-local-ancestry-and-ibd` for tract and segment methods that also inform recent history.
- `population-genetics-population-structure`, `population-genetics-selection-statistics`, `population-genetics-scikit-allel-analysis` (spectrum computation) and `phylogenetics` components for gene trees.

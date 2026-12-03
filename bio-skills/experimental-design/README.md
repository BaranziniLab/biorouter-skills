# experimental-design

## Overview

Skills for designing genomics experiments so that statistical inference is valid by construction: choosing the experimental unit, randomizing and blocking, balancing technical variation, powering the study, sizing the sample, and controlling error rates across thousands of tests. The category covers the discovery/high-dimensional-omics regime (FDR, genes/peaks/cells); for the confirmatory/regulated-trial regime (FWER, closed testing, regulated sample size) see clinical-biostatistics.

**Tool type:** r and python | **Primary tools:** designit, RNASeqPower, ssizeRNA, qvalue, sva, pydoe

## Skills

| Skill | Description |
|-------|-------------|
| randomization-blocking | Experimental unit, pseudoreplication, randomization, blocking, factorial/split-plot/nested designs |
| batch-design | Balancing technical variation against biology; no-rescue theorem; correction-method choice; SVA detection |
| power-analysis | Power and sample size for omics: per-gene negative-binomial power, ssizeRNA sample size, pilot dispersions, simulation, depth-vs-replicate, donors-vs-cells, post-hoc-power fallacy (merged with sample-size) |
| multiple-testing | FDR vs FWER; BH/BY dependence; q-value/pi0; local FDR; IHW; independent filtering; GWAS threshold |
| doe-designs | DOE matrices (factorial, fractional, Plackett-Burman, central composite, Box-Behnken, Latin hypercube) and allocation schedules (simple, block, stratified, cluster); seeds from secrets.randbits, new files only, no rows printed |
| prospective-experiment-plan | A plan written before any data exist: estimand, unit, endpoint, controls, allocation, stopping rules, analysis plan, sample size from stated assumptions, with a review list of design faults |
| planning-next-experiments | What to run after a first round: what the results establish, decision-relevant uncertainty, ranked follow-ups and outcomes fixed in advance |
| ablation-sensitivity-register | A register of ablation and sensitivity runs: one change at a time, failed runs recorded, more than one dataset, seeds and rules fixed first |

## Example Prompts

- "What is my experimental unit, and is my n the number of mice or the number of cells?"
- "Help me assign 24 samples to 3 sequencing batches so batch is orthogonal to condition."
- "All my tumors were sequenced in one run and normals in another; can ComBat fix this?"
- "How many biological replicates for RNA-seq to detect 1.5-fold changes at 80% power, FDR 0.05?"
- "Should I sequence deeper or add samples on a fixed budget?"
- "How many donors versus cells for a scRNA-seq disease-versus-control comparison?"
- "Should I use BH, BY, or q-value when my test statistics are correlated?"
- "Use IHW with mean expression to gain power over plain Benjamini-Hochberg."
- "A reviewer says my study is underpowered because observed power was 0.3; how do I respond?"
- "Is it valid to filter out low-count genes before testing to boost power?"
- "Generate a 2^(4-1) fractional factorial for four culture factors and randomize the run order."
- "Write a prospective plan for this experiment and list anything that would stop it from answering the question."
- "Our pilot gave an odd result; which experiment should we run next, and what would count as a positive or a negative?"
- "Keep a register of the ablations for this pipeline so that every claim names the run behind it."

## Requirements

```r
# R/Bioconductor
install.packages('BiocManager')
BiocManager::install(c('RNASeqPower', 'ssizeRNA', 'PROPER', 'qvalue', 'IHW', 'sva', 'RUVSeq', 'OSAT', 'limma', 'edgeR', 'DESeq2'))

# CRAN
install.packages(c('designit', 'lme4', 'lmerTest', 'pwr'))

# powsimR for scRNA-seq power (GitHub; pin a commit)
# remotes::install_github('bvieth/powsimR')
```

```bash
# Python equivalents
pip install statsmodels scipy numpy pandas
```

The DOE scripts in `doe-designs` use a separate, hash-locked environment:

```bash
python3 -m venv .venv-design
.venv-design/bin/python -m pip install --require-hashes -r doe-designs/requirements.txt
```

## Related Skills

- **biosecurity-dual-use-screening** - First-call gate: any design touching a harmful biological agent stops there
- **ml-experiment-campaign** - Plans compute campaigns for computational and ML methods
- **robustness-and-sensitivity-analysis** - How fragile one estimate is to its assumptions and analyst choices
- **clinical-biostatistics** - Confirmatory/regulated-trial power, sample size, and multiplicity (FWER, closed testing)
- **differential-expression** - Runs the DE test and executes batch correction (ComBat-seq, RUVSeq, SVA)
- **single-cell** - scRNA-seq preprocessing, pseudobulk aggregation, and batch integration
- **machine-learning** - Model validation and data leakage, of which batch confounding is one source
- **read-qc** - Quality control that verifies an experiment's design succeeded

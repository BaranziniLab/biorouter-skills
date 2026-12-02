---
name: pathway-activity-inference
description: Infer pathway and transcription-factor activity per sample or cell from expression with decoupler, using the PROGENy pathway model and the CollecTRI transcription-factor network. Covers choosing a network and a method (ULM, MLM, consensus), input scaling, minimum targets, single-cell sparsity, contrasts, and what an activity score does and does not say. Use when you want activities per sample, not enrichment of a gene list.
license: Apache-2.0
tool_type: python
primary_tool: decoupler
user-invocable: false
metadata:
  version: "1.3.0"
  origin: "in-house"
  credit: "Made by the Baranzini Lab (Wanjun Gu, UCSF)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Pathway and transcription-factor activity inference

Enrichment asks whether a gene set is over-represented in a list. Activity inference asks how strongly a signature (a pathway's response genes, a transcription factor's targets) is expressed in each sample, using weighted prior knowledge. Both depend on the resource more than on the method.

## Version compatibility

Written for decoupler 1.8 and later in the 1.x line (`decoupler` imported as `dc`; the 2.x API renames several functions, so read the installed version's help first) with PROGENy and CollecTRI retrieved through `dc.get_progeny` and `dc.get_collectri`, which download from OmniPath. The calls follow the documentation and were not run in this build.

## Choose the resource

- **PROGENy** (pathway response genes): 14 pathways, each with weights for the genes that respond to perturbation of the pathway (not the genes in the pathway). It suits the question "which signalling responses are on". Use the top 100 responsive genes per pathway (the default) unless you have a reason.
- **CollecTRI** (transcription-factor regulons): signed transcription-factor to target links collected from several resources. It suits the question "which transcription-factor programmes are on".
- Both are for human, with a mouse version where the package provides one; say which organism and which version of the resource.

## Run

```python
import decoupler as dc
net = dc.get_progeny(organism="human", top=100)          # or dc.get_collectri(organism="human")
# mat: samples x genes, log-normalised; a z-scored or logFC matrix is used for contrasts
acts, pvals = dc.run_ulm(mat=mat, net=net, source="source", target="target", weight="weight", verbose=True, use_raw=False)
```

- **Univariate linear model (ULM)** fits one regression per source on the expression of its targets. The slope-based score (a t value) is the activity. It is fast and robust in single-cell data.
- **Multivariate linear model (MLM)** fits all sources at once and separates overlapping regulons; use it when transcription factors share targets, and check for collinearity.
- **Consensus** (`dc.decouple` then `dc.cons`) combines methods; report the methods used.
- Set a minimum number of targets per source (`min_n`, 5 is common) and report the sources dropped.

## Input

1. Use gene symbols that match the network. Count the targets found per source.
2. For samples: log-normalised expression, or a contrast vector (log fold change or a moderated t) to get one activity per source for a contrast.
3. For single cells: use log-normalised data with `use_raw=False`; sparse data gives noisy per-cell activities, so average over cell types or aggregate to pseudobulk first when you can (see `single-cell-pseudobulk-differential-state`).
4. Do not scale each gene across samples if you also want effect sizes to be comparable; say which you did.

## Reading the activity

- An activity is a statistic about target expression. It is not protein activity, phosphorylation or binding. A transcription factor with a high score may have unchanged protein activity if its targets respond to another factor.
- Compare scores between groups with the same tests you would use for any measured quantity, and correct for the number of sources tested.
- Check one or two scores against known biology (a treatment that should activate a pathway) before interpreting the rest.
- A score near zero can be a source with few measured targets; show `n_targets`.

## Failure modes

- Using the wrong organism's network, or symbols from another build.
- Interpreting differences in PROGENy scores between cell types that differ in baseline expression.
- Running on raw counts.
- Reading a CollecTRI score as proof that the transcription factor is expressed; check the factor's own expression.
- Reporting hundreds of nominal results without correction.

## Related skills

- `pathway-python-enrichment` and `pathway-gsea` for enrichment questions.
- `gene-regulatory-networks` components for inferring networks from your own data instead of using a prior.
- `single-cell-cell-communication` for ligand and receptor activity.
- `pathway-enrichment-visualization` for plots.

Resources: PROGENy (Schubert et al., Nature Communications 2018), CollecTRI (Mueller-Dott et al., Nucleic Acids Research 2023), decoupler (Badia-i-Mompel et al., Bioinformatics Advances 2022). The component is written from the package documentation; no text or code was taken.

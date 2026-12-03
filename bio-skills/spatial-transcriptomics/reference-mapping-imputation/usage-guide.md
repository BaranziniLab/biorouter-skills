# Reference Mapping and Gene Imputation - Usage Guide

## Overview

This skill maps an annotated single-cell reference onto imaging spatial data (Xenium, MERFISH, CosMx) to place cells, transfer labels and predict genes the panel did not measure. Its core is the validation: genes are held out before any training, and the mapping is judged on those genes and against a plain cluster-mean baseline, never on its training score.

Predicted expression is inference. It is research use only.

## Quick Start

Tell your AI agent what you want to do:
- "Predict genes my Xenium panel did not measure from this scRNA-seq reference"
- "Is this mapping any good? Judge it on held-out genes"
- "Compare Tangram cells and clusters modes fairly"
- "Do I need mapping, or is label transfer enough?"

## What you need

An annotated single-cell reference and the spatial data from the same species, tissue and condition, with a cell-type label column on the reference, and the same gene naming in both. Counts or normalised values as the chosen method requires.

## What it produces

- `split.json`: the train and held-out gene lists, written before training
- the predicted table and the mapping, in a per-run folder with `params.json`
- `heldout.json` and `heldout_genes.csv`: per-gene similarity between measured and predicted expression, and how often the mapping beats the baseline

## Run the scripts

```bash
python3 -I "$SKILL_DIR/scripts/self_test.py"
python3 -I "$SKILL_DIR/scripts/estimate_cost.py" --reference-cells 100000 --spatial-units 50000 --reference-genes 30000 --mapped-genes 500
```

The self-test uses invented data. The scripts read only the files you name and use no network.

## Tips

- Check cost before cells mode, projection and cross-validation. The script asks above 8 GB.
- Never install a package called `tangram`; the right one is `tangram-sc`.
- Do not test imputed genes for spatial variability or differential expression as if they were measured.
- If the mapping does not beat the baseline, say so and use label transfer.

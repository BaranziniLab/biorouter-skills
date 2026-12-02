# Spatial Panel Design - Usage Guide

## Overview

This skill plans a targeted gene panel for an imaging spatial platform, or the custom add-on to a vendor base panel. It starts from the platform, organism, tissue, size and questions, builds candidates from a matched single-cell reference, allocates genes by how hard each type is to separate, and tests the result on held-out reference cells against random panels of the same size. A provenance audit stops a panel whose stated reasons name a source or a validation that no table holds.

It is a planning aid for research. The vendor's designer decides what can be made.

## Quick Start

Tell your AI agent what you want to do:
- "Design a 100-gene add-on for a Xenium human liver panel for hepatocyte, cholangiocyte, endothelial, Kupffer and stellate cells"
- "Check this draft 300-gene mouse brain panel before I send it to the vendor"
- "Which cell types will my panel fail to separate?"
- "Why does this panel say a gene is validated?"

## What you will be asked

Platform and chemistry, FFPE or fresh frozen, organism, tissue and condition, the panel size, whether a vendor base panel is used, mandatory genes, and the questions the panel must answer. Your answers are written to `panel_request.json` in the run folder.

## What it produces

- `panel.csv`: gene, category, one flag column per source, and a reason written from those columns
- `audit.json`: the result of `panel_audit.py`
- `recovery.json`: per-type recall on held-out reference cells and the comparison with random panels
- a swap list, and a plain gene list for the vendor designer

## Run the scripts

```bash
python3 -I "$SKILL_DIR/scripts/self_test.py"
python3 -I "$SKILL_DIR/scripts/panel_audit.py" --panel examples/invented_panel.csv --n 12 \
    --require-categories examples/invented_categories.txt
```

The example panel is invented. Both scripts read only the files you name and use no network.

## Privacy

Lookups of gene lists, tissues or disease names in outside services leave the machine. In a private chat the skill uses local reference files and says which lookups it skipped. Expression matrices and sample metadata are never uploaded to design a panel.

## Tips

- A panel that passes the size check can still fail to separate two close types. Run the recovery step.
- Give rare and closely related types more genes than their abundance suggests.
- Write the reason column from the source columns, never from memory.
- Check the vendor designer for current limits before fixing N.

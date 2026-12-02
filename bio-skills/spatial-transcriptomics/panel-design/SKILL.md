---
name: spatial-transcriptomics-panel-design
description: "Designs a targeted gene panel for an imaging spatial platform (Xenium, MERFISH, CosMx and similar) or a custom add-on to a vendor base panel: intake of platform, organism, tissue, size N and the questions the panel must answer; a matched single-cell reference first, catalogs and literature only as priors; allocation by how hard each type is to separate, not by abundance; a constraints pass for expression ceiling, probe designability and ortholog mapping; a held-out recovery check against random panels of the same size; and a provenance audit that fails when a stated reason names a source or a validation no table holds. Use before ordering a panel, when a panel must hit exactly N genes with every major cell type covered, or when checking a draft panel before it goes to a vendor designer. For labelling cells after the data exist see cell-annotation; for marker ranking see markers-annotation; for what a skewed panel does to normalisation see spatial-preprocessing."
license: Apache-2.0 AND MIT
tool_type: python
primary_tool: panel_audit.py
user-invocable: false
metadata:
  version: "1.3.0"
  origin: "adapted"
  credit: "Adapted from SpatialAgent by Genentech, Inc. (MIT)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Spatial Panel Design

**"Which N genes should we put on the panel?"** -> Fix the platform and the questions, pick a matched single-cell reference, generate and constrain candidates, allocate by separability, test recovery on held-out reference cells, and audit that every stated reason is backed by a table.

Research planning only. A panel is chosen before any data exist, and the vendor's own designer has the last word on what can be made. This skill never orders anything and never states a platform limit as fact.

## Governing principle

A panel is the instrument. Whatever is not on it cannot be seen, an absent gene is not a zero, and the panel's composition skews every gene-count normalisation downstream (see spatial-preprocessing). So the panel can only answer the questions it was designed for, and the design has to be judged on separating the cell types and states that matter, not on how many genes were counted.

## Intake before any lookup

Ask, and write the answers into `panel_request.json` in the run folder:

| Question | Why it matters |
|----------|----------------|
| Platform and chemistry, FFPE or fresh frozen | Sets size limits, probe rules and the expression ceiling. Check the vendor's current designer; do not quote limits from memory. |
| Organism, tissue, disease or condition | Chooses the reference and the symbol convention. |
| Panel size N, and whether a vendor base panel is used | With a base panel only the add-on is designed. |
| Mandatory genes | Counted inside N and never swapped out. |
| The questions | Cell types to separate, states, pathways, ligand-receptor pairs. A pair needs both partners on the panel. |

## Workflow

1. **Reference first.** Pick a single-cell reference matched on organism, tissue and condition (for example from a CELLxGENE Census query through the census extension). Refuse a reference whose tissue does not match, and say which one was refused. With no usable reference, say so and continue from catalogs labelled as weaker evidence.
2. **Candidates from the reference.** One-versus-rest markers per type with a specificity filter and a detection-rate filter (see markers-annotation), then a data-driven selector for the remainder (geneBasis, PERSIST, SpaPROS or NS-Forest; check the installed version and cite the paper you rely on). Catalogs (PanglaoDB, CellMarker 2.0, CellGuide) and literature add or confirm candidates and are never the only evidence for one.
3. **Allocate by difficulty.** Give every target type at least two or three specific markers, more to types that the reference confuses with a neighbour, plus pan-lineage anchors, and keep a budget for the state and pathway genes the questions need. Do not give more genes to a type merely because it is abundant: abundant types are easy to call, rare and closely related types are not.
4. **Constraints pass.** Drop or flag genes that are expressed too highly for the chemistry, too short or too paralogous to design a probe (keratin, haemoglobin, immunoglobulin and similar families), or missing from the organism's annotation. Convert between human and mouse through an orthology table with its release recorded, never by changing letter case.
5. **Evaluate recovery.** On reference cells held out from candidate selection, restrict to the panel genes and measure per-type recall and the confusion between close types, then compare with random panels of the same size. `scripts/panel_recovery.py` does this on a cells-by-genes table. Swap genes for the weakest type and repeat until it is acceptable, or say why it cannot be.
6. **Build the table by joining, then audit.** `panel.csv` is assembled by joining the tool output tables, one flag column per source, and the `reason` column is written from those columns. Run `scripts/panel_audit.py` before the panel is saved or sent anywhere. It fails when the size is not exactly N, a symbol repeats, a category has too few genes, or a reason names a source or a validation whose column is empty.
7. **Hand over.** `panel.csv`, the recovery report, the swap list and a plain gene list for the vendor designer.

## Scripts

```bash
python3 -I "$SKILL_DIR/scripts/panel_audit.py" --panel panel.csv --n 100 \
    --min-per-category 3 --require-categories categories.txt --out audit.json
python3 -I "$SKILL_DIR/scripts/panel_recovery.py" --cells reference_panel_genes.csv \
    --label-column cell_type --panel panel.csv --random-panels 50 --seed 1 --out recovery.json
```

`SKILL_DIR` is the absolute directory Biorouter lists for this skill. Both scripts read only the files you name, use no network and write only the `--out` path, refusing to overwrite it. Both exit 0 on a pass and 1 on a failure; 2 means a usage error. `panel.csv` columns: `gene`, `category`, one `src_*` column per source (1 or 0), optional `validated_expression` (1 or 0) and `reason`.

## What leaves the machine

Gene lists, tissues and disease names sent to Enrichr, ARCHS4, PubMed or an embedding service leave the machine. That is a choice for the person, not a default: in a private chat use local references and local catalog files and say which lookups were skipped. Never upload an expression matrix or sample metadata to build a panel. Do not bundle the PanglaoDB or CellMarker files; they carry their own terms.

## Common failures

| Failure | Cause | What to do |
|---------|-------|------------|
| Panel passes the count and still cannot separate two types | Quota by abundance, no recovery test | Run step 5; add markers for the confused pair |
| A reason says "validated in tissue X" and no validation was run | Reason written freehand | Rebuild it from the table; the audit rejects it |
| A rare type has no markers | Bulk tissue validation removed them (a Kupffer cell or pericyte marker is rarely a bulk top gene) | Validate rare-type markers on the reference, not on bulk tissue |
| Genes absent from the vendor designer | Case-changed mouse or human symbols, retired names | Use the orthology table and the vendor's current annotation |
| One very highly expressed gene crowds the readout | Expression ceiling ignored | Check the ceiling in step 4 before swapping it in |
| Empty reference result | Wrong organism field or a tissue name the reference does not use | Check organism spelling per source and retry; do not fall back silently to the model's memory |

## Related Skills

- single-cell/markers-annotation: one-versus-rest marker ranking with specificity filters
- single-cell/cell-annotation: labelling the cells once data exist
- spatial-transcriptomics/spatial-preprocessing: how a targeted panel skews normalisation
- spatial-transcriptomics/reference-mapping-imputation: predicting genes the panel did not measure
- claim-evidence-integrity: checks that a stated claim is backed by its cited source

## References

- Genentech, Inc. SpatialAgent (MIT), the outline of exact size, per-type allocation, several marker sources and a per-gene reason, at commit 521ea0374451.
- Missarova et al. 2021, geneBasis, Genome Biology.
- Covert et al. 2023, PERSIST, Nature Communications.
- Kuemmerle et al. 2024, SpaPROS, Nature Methods.
- Aevermann et al. 2021, NS-Forest, Genome Research.

These are named from a review of the method literature and not re-read here: verify each against the publisher before quoting it.

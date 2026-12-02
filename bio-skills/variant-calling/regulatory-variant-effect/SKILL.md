---
name: variant-calling-regulatory-variant-effect
description: Plan a sequence-model prediction of how a non-coding variant changes regulatory activity (expression, accessibility, histone marks, splicing) with a model such as AlphaGenome, and read the result with the model's limits in view. The service is used only from a public-tier chat, on public variants, with the key kept in Biorouter's secret store. Use for catalogued or published variants, never for a person's own variants.
license: Apache-2.0
tool_type: python
primary_tool: alphagenome
user-invocable: false
metadata:
  version: "1.3.0"
  origin: "ideas-derived"
  credit: "Made by the Baranzini Lab (Wanjun Gu, UCSF), with ideas from Science Skills (google-deepmind) (Google LLC)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Regulatory variant effect prediction

Sequence-to-function models predict tracks (RNA-seq, DNase, ATAC, histone marks, transcription-factor binding, splice sites, contact maps) for a reference and an alternate sequence, and the difference is the predicted effect. This is a hypothesis generator. It does not say a variant is pathogenic.

## Hard rules

1. **Public tier only.** The AlphaGenome service is run by a third party and receives the variant. Use it only from a chat that is classified Public. A Private chat cannot use it, and a chat's tier cannot be lowered, so do not start one for this purpose from a Private chat.
2. **Public variants only.** The variants must be published or catalogued ones (a paper's table, ClinVar, gnomAD, GWAS Catalog). Never send a person's, a patient's or a cohort's variants. If the person cannot say where a variant came from, stop.
3. **The key lives in the secret store.** The API key is stored in Biorouter's secret store and exported as `ALPHAGENOME_API_KEY` for the run. Never write it in a command, a file, a notebook or the chat; never print it.
4. **Terms.** The service is for non-commercial use under its own terms; read the current terms and the service's own client documentation (the address and the client version change) before the first run.

## The bundled gate

`scripts/variant_gate.py` checks these rules and prints the plan. It sends nothing and never prints the key:

```bash
python3 -I "$SKILL_DIR/scripts/variant_gate.py" --variant chr22:36201698:A\>C --length 1MB --public-variants --public-tier-chat
```

Variants are on hg38, one-based, written `chrN:POS:REF>ALT`. The windows are 2KB, 16KB, 128KB, 512KB and 1MB; use the smallest window that holds the gene and its likely enhancers, since distal effects need the larger ones. The gate refuses more than 25 variants, a variant listed twice, a missing key and either missing confirmation. Passing the gate is not permission: the two flags state facts that you have checked, not facts the script can check.

## Running and reading a prediction

1. Use the official `alphagenome` Python client with the plan from the gate. Ask for the tissue or cell type by ontology term (UBERON, CL, EFO), not by guess, and name the term in every figure and sentence.
2. Request the recommended variant scorers for the modality you care about (RNA-seq, ATAC, DNase, CAGE, splice sites and usage, polyadenylation, ChIP for transcription factors or histones, contact maps). Report the raw score and the quantile score; the quantile says how unusual the score is among common variants, which is how to compare across modalities.
3. State the model's limits next to the result. It predicts from sequence in a 1 MB window: it does not see the person's other variants, other chromosomes, trans effects or the cell's state. A negative result in a tissue the model was not trained on, or for a gene with weak baseline expression, means nothing. Known weak spots include very distal enhancers, effects that depend on the cell context, and noncoding RNAs.
4. A predicted effect is a prioritisation, not evidence of function. Pair it with population frequency, conservation, the experimental data on the locus, and (for a disease question) the evidence that the gene matters in that tissue.

## What not to claim

- Do not call a variant "damaging" or "benign" from a score.
- Do not rank people's variants. Do not use the output as a clinical result.
- Do not compare scores across different windows, scorers or model versions without saying so; record the model version with each result.

## Related skills

- `database-access-regulatory-element-databases` and `database-access-ucsc-genome-browser-api` give experimental and conservation context for the same locus.
- `database-access-tissue-expression-atlases` says whether the gene is expressed in the tissue at all.
- `variant-calling-annotation` and `clinical-databases-variant-prioritization` handle annotation and ranking of variants from a person's own data, offline.

Method ideas follow the published AlphaGenome documentation and Google DeepMind's science-skills notes on interpretation; no text or code was taken.

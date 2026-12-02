---
name: structural-biology-protein-language-models
description: Use protein language models (ESM-2 and related checkpoints) to extract per-residue and per-sequence embeddings, pool them correctly, score missense variants zero-shot with masked-marginal log-likelihood ratios, and size memory before a run. Use when a protein sequence task benefits from learned representations rather than alignment or motif rules, or when a variant needs a model-based effect score and no precomputed score exists.
license: Apache-2.0
tool_type: python
primary_tool: esm
user-invocable: false
metadata:
  version: "1.3.0"
  origin: "in-house"
  credit: "Made by the Baranzini Lab (Wanjun Gu, UCSF)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

## Version Compatibility

The commands below were not run against a live checkpoint when this guide was written, because the models need a download of hundreds of megabytes to many gigabytes. The numpy helpers in `examples/plm_scoring_utils.py` were run on invented data. Before using a model call, confirm which package is installed and what it exposes:

- `pip show fair-esm esm transformers` shows which of the three is present. They are different projects: `fair-esm` is the archived Meta package that serves ESM-1b, ESM-2 and ESMFold; `esm` is the newer EvolutionaryScale package (ESM3 and ESM C) with a different API; `transformers` hosts ESM-2 under names such as `facebook/esm2_t33_650M_UR50D`.
- Licences differ by checkpoint. Read the licence on the exact checkpoint you will use before a commercial or redistributed use.
- Record the package name, its version, the checkpoint name and the layer you read, in the same file as the scores.

# Protein Language Models

Use this skill for protein sequence representation and zero-shot variant ranking with ESM-style masked language models. A language model gives a learned prior over sequences. It does not give structure, mechanism or a clinical call.

## Gate checks

- The sequence uses the 20 standard amino acids. Treat `X`, `B`, `Z`, `U`, `O` and lowercase letters as a decision, not a default: drop the record, mask the position, or map it, and write down which.
- Length fits the model. The reference scripts for ESM-1b and ESM-2 truncate at 1022 residues. A longer protein needs windowing, and a windowed score depends on where the window sits, so say so in the report.
- Isoform, species and the numbering convention are written down. Variant positions count from the first residue of the supplied sequence, one-based, unless the report says otherwise.
- An embedding is justified against an alignment-based baseline for the same task. For a close homologue family an alignment, a profile or a structure often does as well.
- GPU or CPU memory is sized before a batch run (see the sizing section).

## Tokens, residue offset and pooling

The ESM batch converter adds a start token `<cls>` before the sequence and an end token `<eos>` after it, then pads. For a sequence of length L the representation tensor has L + 2 token positions (plus padding in a batch).

- Residue i (one-based) sits at token index i. Index 0 is `<cls>` and index L + 1 is `<eos>`. Reading index i - 1 is the classic off-by-one that shifts every per-residue feature by one residue and still looks plausible.
- Per-residue features: take token indices 1 to L and drop the rest.
- Per-sequence features: mean-pool over token indices 1 to L, excluding `<cls>`, `<eos>` and padding. Mean pooling is the usual default. Do not rely on the `<cls>` vector as a sequence summary without testing it on your task.
- Layer choice: the last layer is the usual default, and intermediate layers are often better for property prediction. Choose the layer by validation on held-out sequences, not by habit.
- Split downstream tasks by sequence similarity (for example, cluster at 30 percent identity with MMseqs2 and split by cluster). A random split across homologues inflates every embedding result.

## Zero-shot missense scoring

Masked-marginal scoring (Meier and colleagues, 2021) masks the mutated position, reads the model's log probabilities there, and scores the substitution as

    score = log p(mutant amino acid) - log p(wild-type amino acid)

at that masked position. A negative score means the model finds the mutant less likely than the wild type. For several substitutions in one protein the usual approximation sums the single-position scores, which ignores interactions between positions.

- Masked marginals need one forward pass per scored position. The cheaper wild-type-marginal variant reads all positions from one pass on the unmasked sequence. It is faster and usually somewhat worse, so say which you used.
- The score is a log-likelihood ratio in the units of one model, one checkpoint and one scoring rule. It is not a probability and not comparable across models.
- Check that the wild-type residue in the variant matches the sequence at that position before scoring. A mismatch means the numbering or isoform is wrong, and the score is meaningless.

## Calibration

- Rank within a protein before comparing across proteins. Raw scores sit on different scales for different genes, so a pooled threshold is not safe without per-gene normalization.
- Calibrate against controls from the same setting: deep mutational scanning data for the protein (report Spearman rank correlation), or curated pathogenic and benign variants for the gene or family (report AUROC and the number of controls).
- A published threshold applies to the model, the scoring rule and the benchmark it was set on. Do not carry a cutoff from one checkpoint to another.
- Report the fraction of controls the model ranks correctly alongside the headline metric, and note any control that may have been in the model's training data.
- For known human missense variants, precomputed scores such as AlphaMissense (Cheng and colleagues, 2023) may answer the question without running a model. Read the terms of the release before use, and prefer a precomputed score over a fresh run when both exist and the question is the same.

## Sizing memory before a run

Weight memory is parameter count times bytes per parameter. ESM-2 checkpoints have roughly 8 million, 35 million, 150 million, 650 million, 3 billion and 15 billion parameters.

| Checkpoint size | Weights in fp32 | Weights in fp16 or bf16 |
|---|---|---|
| 650 million | about 2.6 GB | about 1.3 GB |
| 3 billion | about 12 GB | about 6 GB |
| 15 billion | about 60 GB | about 30 GB |

Activations come on top. They grow with batch size and sequence length, and attention memory grows with the square of the length unless the code uses fused attention. Treat the table as the floor and run one batch of the longest sequence at batch size one before launching a campaign. `memory_estimate_gb` in `examples/plm_scoring_utils.py` gives the weight figure.

## Workflow

1. Validate FASTA input, apply the gate checks and record every record you drop or change.
2. Choose the checkpoint from the task and the memory budget, and write its name down.
3. Extract per-residue or pooled embeddings with the offset rules above, or score variants with a stated rule.
4. Calibrate on controls from the same protein or family, with a similarity-aware split for any trained downstream model.
5. Save the package version, checkpoint, layer, pooling rule, scoring rule and a seed if anything was sampled.

## Reporting rules

- Do not present embeddings or scores as mechanistic proof.
- Say whether scores are zero-shot, fine-tuned, or a supervised model trained on embeddings.
- Keep residue numbering traceable to the input sequence and to the isoform.
- A variant score is evidence to rank candidates. It is not a clinical classification, and it does not replace functional data.

## Example

`examples/plm_scoring_utils.py` holds numpy helpers for the parts that are easy to get wrong: the residue offset, masked pooling, masked-marginal scoring from a log-probability table, per-gene normalization, rank metrics and the weight-memory estimate. Run `python3 -I examples/plm_scoring_utils.py --selftest` to check them on invented data. Producing the log-probability table needs a model and a checkpoint, which this guide does not run.

## Related skills

- `structural-biology/modern-structure-prediction` for structure prediction, including ESMFold.
- `structural-biology/alphafold-predictions` for retrieving AlphaFold models and confidence scores.
- `sequence-io` for reading and writing the FASTA input.
- `comparative-genomics/ortholog-inference` for family and ortholog context behind a score.
- `alignment` for alignment-based baselines to compare an embedding against.

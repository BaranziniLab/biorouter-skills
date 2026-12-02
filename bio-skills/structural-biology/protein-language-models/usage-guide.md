# Protein Language Models Usage Guide

Example prompts:

- "Generate ESM-2 embeddings for these protein sequences, mean-pool them without the start and end tokens, and cluster them."
- "Score these missense variants with masked-marginal log-likelihood ratios, check the wild-type residue at each position, and keep the numbering traceable."
- "Calibrate the variant scores against the deep mutational scanning data for this protein and report the rank correlation."
- "Use embeddings as features for a protein function classifier, with a split by sequence cluster so homologues stay on one side."
- "How much GPU memory do I need to embed 5,000 sequences with the 3 billion parameter ESM-2 model?"

The agent will document the package and its version, the checkpoint, the layer, the pooling rule, the scoring rule and the compute used. It will not present a score as a clinical classification, and it will check for a precomputed score before running a model on a known human missense variant.

For the numpy helpers behind the offset, pooling, scoring and memory steps, see `examples/plm_scoring_utils.py`. Its self test runs on invented data with `python3 -I examples/plm_scoring_utils.py --selftest`.

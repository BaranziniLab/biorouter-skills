# Geneformer input contract

Adapted in new wording from the Geneformer skill of OpenBioMed by Pharmolix (MIT licence). Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.

The pinned OpenBioMed skill describes the workflow below. Check the documentation for the Geneformer version you plan to use before relying on argument names.

## Execution limits

Run only commands and workflow steps the user explicitly asks you to run. Leave cloning the model repository, installing the package and executing Geneformer code to the user even when they request execution. For a request to explain, plan or draft a script, provide the requested material without executing it.

If asked for a script, use the documented interfaces for the intended version. Direct the user to the installation instructions for a project environment with pinned versions. [Geneformer documentation](https://geneformer.readthedocs.io/en/latest/), [model repository](https://huggingface.co/ctheodoris/Geneformer).

| Step | What it needs | What it gives |
|------|---------------|---------------|
| Tokenise (`TranscriptomeTokenizer`) | Raw-count scRNA-seq as `.loom` or `.h5ad`, with every detected gene kept (no feature selection), a gene attribute `ensembl_id` (not symbols) and a cell attribute `n_counts` | A tokenised `.dataset`; optional metadata columns can be carried through |
| Classify (`Classifier`, `MTLClassifier`) | A tokenised `.dataset`, not an AnnData object | Fine-tuned cell-state, cell-type or gene classifiers, with evaluation; `MTLClassifier` is the multitask cell classifier |
| Embed (`EmbExtractor`) | Tokenised data and a model of the matching type | CLS, cell or gene embeddings (`emb_mode` of `cls`, `cell` or `gene`); state embeddings that a later perturbation run can use |
| Perturb in silico (`InSilicoPerturber`) | Tokenised data, a model type and an embedding mode. Define start and goal cell states when modelling movement toward a goal. | Modelled perturbation effects, which can be ranked by movement toward a specified goal state |

## Rules

- Tokenisation is the first workflow step when a Geneformer `.dataset` is unavailable. The classifier and perturbation interfaces use tokenised input.
- Never give the tokeniser a feature-selected matrix, and never give it gene symbols where `ensembl_id` is expected.
- A tokenised `.dataset` is not an AnnData object; do not pass one where the other is expected.
- For a perturbation task, state the model type, the embedding mode and any start and goal cell states used in the analysis.
- Describe in silico perturbation results as model predictions. Identify any goal-directed ranking as a model output.
- For same-tissue label transfer, follow the guidance on zero-shot embeddings. [Reference mapping](../SKILL.md#zero-shot-foundation-model-embedding-as-a-mapper).

## Credit

OpenBioMed, Copyright (c) 2023 Pharmolix, MIT licence. [Upstream licence](../../LICENSE-UPSTREAM), [source and author credits](../../PROVENANCE.md).

The Geneformer material bundled here is documentation only. Geneformer is the work of its authors at the [model repository](https://huggingface.co/ctheodoris/Geneformer).

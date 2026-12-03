# Geneformer input contract

Adapted, in new wording, from the Geneformer skill of OpenBioMed by Pharmolix (MIT licence; see `LICENSE-UPSTREAM`). Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.

Geneformer is a transformer pretrained on single-cell transcriptomes. These are the facts the official documentation fixes for its workflow. The documentation moves between versions, so check the installed version's documentation before relying on any argument name.

| Step | What it needs | What it gives |
|------|---------------|---------------|
| Tokenise (`TranscriptomeTokenizer`) | Raw-count scRNA-seq as `.loom` or `.h5ad`, with every detected gene kept (no feature selection), a gene attribute `ensembl_id` (not symbols) and a cell attribute `n_counts` | A tokenised `.dataset`; optional metadata columns can be carried through |
| Classify (`Classifier`, `MTLClassifier`) | A tokenised `.dataset`, not an AnnData object | Fine-tuned cell-state, cell-type or gene classifiers, with evaluation; `MTLClassifier` is the multitask cell classifier |
| Embed (`EmbExtractor`) | Tokenised data and a model of the matching type | CLS, cell or gene embeddings (`emb_mode` of `cls`, `cell` or `gene`); state embeddings that a later perturbation run can use |
| Perturb in silico (`InSilicoPerturber`) | Tokenised data, a model type, an embedding mode and explicit start and goal cell states | A ranking of perturbations by movement toward the goal state |

## Rules

- Tokenise first, unless a Geneformer `.dataset` already exists. Do not go straight to the classifier or perturbation interfaces.
- Never give the tokeniser a feature-selected matrix, and never give it gene symbols where `ensembl_id` is expected.
- A tokenised `.dataset` is not an AnnData object; do not pass one where the other is expected.
- For any perturbation task, state the model type, the embedding mode and the start and goal cell states before running it.
- In silico perturbation is a model's counterfactual, not an experiment. Report it as a ranking from a model.
- Zero-shot embeddings are not a default for same-tissue label transfer: see the zero-shot foundation-model pitfall in `SKILL.md`.

## What the agent does and does not run

Nothing from the Geneformer project is bundled here: no code, no model files and no data. The official documentation installs it by cloning the model repository from Hugging Face and running a package install, which executes third-party code. The agent does not run that install, a clone of that repository or any script from it. It writes the person a script against the documented interface, names the official documentation and install path, and leaves installing it, in a project environment the person chooses and with the resolved versions pinned, to the person. The model repository's own terms apply to its model files.

## Credit

OpenBioMed, Copyright (c) 2023 Pharmolix, MIT licence. Geneformer is the work of its authors at the model repository.

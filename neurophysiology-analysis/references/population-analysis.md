# Neural population analysis

Written for Biorouter. The choice of methods and the reporting checklist follow the neural population
analysis guide of the NeuroAIHub collection (MIT, see `LICENSE-UPSTREAM`), rewritten, with its
procedures corrected against the primary methods and the dPCA toolbox. That upstream guide declares
itself AI-generated and unchecked, so every number below is either a planning heuristic or a
statement to confirm in the installed software. Spike sorting and curation come first: see
`neuropixels-analysis.md` and `spike-curation-records.md`. Calcium imaging populations are
handled by `neuroimaging-analysis`.

## Privacy rule for human recordings

Recordings from people (intracranial arrays, Neuropixels or single units recorded in surgery) are health
data. Work on them only in a chat bound to a private model. Refer to sessions by a study code.
Never print an NWB file's `subject`, experimenter or free-text session fields, and do not send
recordings, latents or embeddings to a web viewer or notebook service. Heavy fits go to `ucsf-hpc`, not a
public cloud notebook. Results are research measurements, never a clinical reading of one person.
Animal recordings follow the lab's approved protocol (see `animal-pose-optogenetics.md`).

## Choose a method by the question

| Question | Method | Note |
| --- | --- | --- |
| Dominant co-variation across the population | PCA | Start here; condition-averaged or single-trial |
| Smooth single-trial latent trajectories | Factor analysis, then GPFA | Needs single-trial data, not PSTH averages |
| How much variance each task variable owns | dPCA | Needs a balanced factorial design |
| Rotational structure in trajectories | jPCA | Needs controls against structure that simpler models also produce |
| Picture of the population in 2D or 3D | t-SNE or UMAP | Illustration only; distances and axes carry no meaning |

Single-neuron tuning questions are a different analysis. A population with well-tuned neurons still has
population geometry that single-neuron plots miss.

## Preprocessing

- Bin spikes into counts or rates and write the bin size in the record.
- Firing-rate normalisation is a trade-off, not a rule. Z-scoring gives every neuron the same weight,
  which suits decoding and imaging traces but lets a weak, noisy neuron count as much as a strong one.
  Soft normalisation divides by the neuron's range plus a constant so weak neurons are not inflated.
  A square-root transform stabilises variance for count data. Pick one for a stated reason and report
  the constant.
- For condition-structure questions, subtract the cross-condition mean first so PCA looks at what
  differs between conditions.

## Dimensionality

- Do not choose components by a fixed share of variance such as 90 percent: it measures noise as
  well as signal.
- Parallel analysis: compare each eigenvalue with the distribution of eigenvalues from many shuffled
  copies of the data (shuffle each neuron's activity independently), and count components above a stated
  percentile of that null. Say how the data were shuffled and how many copies were used.
- Cross-validated reconstruction must be done over trials or time, never by projecting a different set
  of neurons onto components fitted on other neurons (the components live in the fitted neurons'
  space, so that cannot be computed). Fit on training trials, score variance captured or reconstruction
  error on held-out trials. A bi-cross-validation that holds out a block of neurons and a block of
  trials together is another valid design; state which one was used.
- For GPFA, select the number of latents by cross-validation with a stated split: fit all parameters on
  training trials; on held-out trials infer the latents from all neurons but one, predict that neuron,
  and average the held-out log-likelihood. A model fitted without a neuron has no loading for it and
  cannot predict it.
- Treat unit and trial minimums as planning heuristics with reasons, not thresholds. State how many
  neurons, trials per condition and trial duration the result rests on, and show stability by
  subsampling neurons or trials.

## dPCA

The toolbox of Kobak and colleagues is the reference. Confirm the following in the installed version
and report its version:

- The train-test split holds out one trial per condition.
- The regularisation grid is relative to the total variance of the data; choose it by the toolbox's
  cross-validation, not by a range quoted from a guide.
- Significance testing is by shuffles of the labels with a classification-based statistic; a
  component counts as significant only when it beats the best shuffled score. Report the number of
  shuffles and splits used (the defaults are large).
- Report the marginalisation shares (stimulus, decision, time, interaction).

## jPCA and visualisation

jPCA fits a skew-symmetric dynamics matrix to reduced trajectories. A rotation found in real data must
be compared with what simpler structure, such as a time-varying mean, would produce. Do not use an
unsourced R-squared cut-off. Embeddings from t-SNE or UMAP stay illustrations: no
distance, cluster-count or dimensionality claim comes from them.

## Software and compute

- Name packages without install commands, use the skill's pinned environment, and ask the person
  before adding a package. Do not download code from a lab web page without the person's go-ahead.
- Shuffle tests multiply fitting cost. Estimate the cost on one fit first; send large runs to
  `ucsf-hpc`.
- Decoding from neural features belongs to `scientific-machine-learning`; keep cross-validation
  folds free of trials from the same session when generalisation across sessions is the claim.

## Report checklist

Number of neurons and how they were selected; recording method; bin size; normalisation and constant;
method and why; dimensionality method, its split or shuffle design and the result; for GPFA, bin size,
latent count and timescales; for dPCA, the toolbox version, the split, the shuffle and split counts and
the significance rule; trials per condition; variance explained; software versions; random seeds.

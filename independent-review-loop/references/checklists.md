# Review checklists

Candidates for the brief, not a full audit. Choose the ones that could change the answer to the question the reviewer was asked, and tell it which. Each item is pass, fail (a finding, with severity by consequence) or note.

## A. Data integrity and leakage

- Data are split before any step that learns from them: scaling, feature selection, imputation, tuning.
- Nothing from the held-out data reaches training. No feature is unavailable at the time of use.
- Preprocessing is fit on training data and applied to the rest. Cross-validation folds are made before any transformation.
- Time ordering is respected. Repeated measures, patients, families or batches do not cross the split.
- Duplicates are removed before the split. Class balance is reported and handled.

## B. Claims against evidence

- Every quantitative claim traces to a computation or a source the reviewer opened.
- A significance claim names the test, the statistic, the p-value and an effect size.
- Causal language is justified by the design. Association is not worded as cause.
- A comparative claim names the baseline and the metric. A generalization claim stays inside the data and domain studied.
- Negative results and limits are stated, not minimized.

## C. Statistical validity

- The test fits the data type and the pairing. Assumptions were checked.
- Multiple testing is handled when more than one hypothesis is tested. Sample size supports the test.
- Effect sizes and intervals are given for the key estimates.
- Signs of selective reporting: a post hoc hypothesis, many tests with little correction, outcomes dropped without a stated reason. Deviations from a prespecified plan are named.

## D. Method soundness

- The method fits the question. Controls and baselines are adequate. Confounders are named and handled.
- The validation strategy suits the claim. Seeds, versions and parameters are recorded so the run can be repeated.
- The limitations are real ones, not boilerplate. Each step in the pipeline earns its place.

## E. Logical consistency

- Conclusions follow from the results. No section contradicts another.
- Figures and tables match the text. The methods describe what the code does.
- The assumptions stated are satisfied by the data.

## F. Training and compute configuration

Use only when a training or tuning configuration is part of the artifact.

- Learning rate, batch size and number of steps are in a sensible range for the model and the memory available, and the choice is justified.
- Evaluation runs during training, not only at the end. Checkpoints exist so a failure can be recovered.
- The data format matches what the framework expects. A reward function, if there is one, matches the real objective.

## G. Output integrity for computed predictions

Use when the work reports numbers produced by scripts or tools: scores, affinities, estimates, simulations.

- A manifest or log records each script run with its arguments and output path, and the raw output files exist and can be read.
- Every number in the report traces to a specific output file. A number with no source is a critical finding: it may be fabricated.
- No calibration, rescaling or correction was applied after the fact unless the tool itself did it. Fields named like "calibrated" or "adjusted" that no tool output contains are suspect.
- Variation across methods is plausible. Several methods with large known error that agree to within a small margin is suspicious.
- A point estimate fits its uncertainty. A tiny stated error beside an interval that spans orders of magnitude is a contradiction.
- The organism, structure or dataset used is the one the request named. Check the header or the metadata.
- Approximate methods are described as approximations.
- A prediction made after the true value was in view is labelled as not blind.

## H. Silent degradation

- A fallback or default replaced a failed step without being reported. An error was caught and ignored.
- A reduced dataset, a skipped file or an empty result was treated as a success.
- A tool or database that was unavailable was replaced by remembered values.
- A pass, a green status or a "completed" summary was taken for evidence that the analysis is right.

# Question type to design family

Classify the question before choosing a method. The same dataset supports different kinds of claims, and the wording of the claim has to match the design.

| The person wants to | Kind of question | Design family | Start with | Claim language that fits |
|---|---|---|---|---|
| Know how common something is, or how groups differ | Description | Descriptive statistics, design-based estimates, with weights if the sample is a survey | `exploratory-data-analysis`, `survey-weights-complex-samples` | "is associated with", "differs by"; never "causes" |
| Predict an outcome for new cases | Prediction | Supervised learning with a held-out test set or backtest; no causal reading of coefficients | `statistical-modeling-bayes`, `scientific-machine-learning`, `general-time-series-forecasting` for time series | "predicts", with performance on data not used to fit |
| Learn the effect of a treatment or exposure on average | Causal, average effect | Randomised trial, or a design that makes the comparison credible: adjustment, matching, instrumental variables, difference in differences, regression discontinuity, synthetic control, target trial emulation | `causal-identification-gates`, then `econometrics-toolkit` or `target-trial-emulation` | "effect of", only as far as the design's assumptions are defended |
| Learn who benefits more or less, or who to treat | Causal, heterogeneous effect and policy | Machine-learning causal estimators with calibration checks and a policy rule | `causal-heterogeneity-policy-learning` | "effect varies by", "targeting would raise"; state the estimand and the uncertainty |
| Learn why: through what route | Mediation | Mediation designs with their extra assumptions | `causal-identification-gates` first; genetic instruments go to `causal-genomics` | "consistent with", with the extra assumptions named |
| Measure a concept that is not observed directly | Measurement | Scale development, factor models, item response models | `psychometrics-sem-measurement` | "the scale measures", with reliability and validity evidence |
| Measure a concept from text | Measurement from text | Dictionaries, classifiers, topic models, or model annotation, each checked against human labels | `social-science-text-as-data`; for interviews `qualitative-thematic-analysis` | "the measure captures", with agreement shown |
| Forecast a series | Forecasting | Time-series models with rolling-origin backtests | `general-time-series-forecasting` | "forecast", with interval coverage checked |
| Understand experiences or meanings | Qualitative | Thematic, framework or content analysis | `qualitative-thematic-analysis` | Themes, not prevalence |
| Combine many studies | Evidence synthesis | Systematic review and meta-analysis | `systematic-review-prisma` | Pooled estimate with heterogeneity |
| Check whether a published result holds | Replication | Reproduce, then re-estimate with the stated changes | `replication-package-audit` | "reproduces", "does not reproduce", with the numbers |

## How to use it

1. Put the question in one sentence and pick the row. If two rows fit, ask which claim the person is trying to defend; the stronger claim sets the design.
2. If the person wants a causal claim from data that only support description or prediction, say so before any model is fitted, and offer the strongest honest wording or the design that would be needed.
3. Write the chosen family into the Design row of the passport, with the assumptions the claim rests on.
4. A project can have more than one question. Give each its own passport rows rather than blending them.

Biomedical or omics questions go to the Biomedical bundles first (for example `clinical-biostatistics`, `single-cell`, `differential-expression`), and the row above is used for what remains.

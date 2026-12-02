# Routing by passport stage

The stage passport in `SKILL.md` has eight rows. This table says which skill does the work for each stage, what to ask it for, and what the router expects back before it moves on. Load a skill only when its stage is active; do not load them all up front.

If a named skill is not installed, say so and carry on with the closest installed one (the last column), or tell the person what is missing. Do not pretend a check was run by a skill that was not there.

| Stage | Skill | Ask it for | Hand back to the passport | If it is not installed |
|---|---|---|---|---|
| Scope | `scientific-research`; `science-superpowers` `framing-research-questions` | A one-sentence question, the estimand, population, unit and outcome | Scope row complete | Write the five items yourself and confirm them with the person |
| Data | `exploratory-data-analysis` | Profile of the file, missingness, leakage and outlier audit, with identifiers redacted | Data row: sample construction, exclusions, missingness | Count rows and missing values yourself and record them |
| Data | `research-data-cleaning` | Documented, replayable cleaning steps with a row count before and after each | Data row: provenance and exclusions | Keep a plain log of each filter and join with its row counts |
| Data | `scientific-data-engineering` | Storage format, chunking and engine when the data outgrow memory | Data row: where the data live and how they are read | Subsample or use `exploratory-data-analysis` for a first look |
| Design | `causal-identification-gates` | Whether the design supports the causal claim, the assumptions, the designs rejected | Design row | Not optional for a causal claim: stop and say the gate is missing |
| Design | `target-trial-emulation` | Observational comparison of treatments set out as the trial that was not run | Design row: protocol elements | State eligibility, treatment strategies, assignment, follow-up and estimand by hand |
| Design | `science-superpowers` `preregistering-analysis` | A written plan fixed before the data are looked at | Design row: plan and its date | Write the plan in the project notes and date it |
| Variables | `causal-identification-gates` | Bad controls, mediators, colliders and timing | Variables row | As Design |
| Variables | `psychometrics-sem-measurement` | Validity and reliability when a variable is a latent score | Variables row: how the score is built | Report the item list and the scoring rule |
| Estimation | `econometrics-toolkit` | Regression, panel, difference in differences, event study, instrumental variables, regression discontinuity, synthetic control, with the right standard errors | Estimation row | Name the estimator and the clustering level and justify them |
| Estimation | `statistical-modeling-bayes` | Model choice, checking, priors and power for GLMs, mixed models and Bayesian models | Estimation row | As above |
| Estimation | `survey-weights-complex-samples` | Design-based inference with weights, strata and clusters | Estimation row: design variables used | Say that weights were not applied and what that changes |
| Estimation | `general-time-series-forecasting` | Forecasting with backtests and leakage checks | Estimation row: backtest scheme | Use a rolling-origin split yourself |
| Estimation | `causal-heterogeneity-policy-learning` | The sole route for double machine learning, causal forests, meta-learners, CATE and policy learning, for an average or a heterogeneous effect | Estimation row: nuisance models, cross-fitting, inference | Do not substitute another skill; tell the person the route is missing |
| Text as a measure | `social-science-text-as-data` | Measuring a concept in a text collection, validated against human labels | Variables row: the measure and its validation | Hand-code a sample and report agreement |
| Text as a measure | `qualitative-thematic-analysis` | Coding and themes from interviews and open answers | Variables or Claims row: codebook, agreement | Keep a codebook and a coding log |
| Robustness | `robustness-and-sensitivity-analysis` | Checks tied to the design risk: confounding bounds, placebos, specification curves, honest inference after a search | Robustness row | Run at least one check per named design risk and list what was not run |
| Claims | `claim-evidence-integrity` | A map from each claim to the output that supports it, and citation checks | Claims row | Build the map by hand |
| Reproducibility | `replication-package-audit` | A clean-run entry point, paths, seeds, environment, paper-to-output check | Reproducibility row | Re-run the master script in a fresh folder yourself |
| Reporting | `empirical-paper-submission-rr`, `scientific-manuscript-writing`, `economics-paper-writing` | Submission package, manuscript text, economics-style writing | The deliverable | Draft from the passport; say which writing skill was unavailable |

Reporting starts only when the passport has no fatal gap. A Design or Estimation gap sends the work back to that stage even when the manuscript is half written.

## Order and parallel work

Stages mostly run in the order of the table, because each builds on the one before: Data before Design checks that need the sample, Design before Estimation, Estimation before Robustness, Robustness before Reporting. Two exceptions are worth using:

- The pre-registration plan can be written as soon as Scope and Design are fixed and before any outcome is examined.
- Independent reviews of finished work (identification, robustness, reproducibility) can run side by side, because none feeds the next.

Several estimators from the Estimation row can sit in one project (for example a baseline regression and a machine-learning estimate of the same effect). Give each its own row in the specification tracker.

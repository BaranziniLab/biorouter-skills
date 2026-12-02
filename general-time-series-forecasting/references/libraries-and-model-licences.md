# Libraries and model licences

Choose a package for the job, then record its licence. A licence note here is a pointer: confirm it on the package page or model card at the version you pin, because licences and model terms change between releases.

## Packages

| Package | Good for | Code licence |
|---|---|---|
| statsforecast (Nixtla) | fast classical models (ETS, ARIMA, Theta, intermittent methods) over many series; conformal intervals | Apache-2.0 |
| neuralforecast (Nixtla) | global neural forecasters (NBEATS, NHITS, transformer variants) trained on many series | Apache-2.0 |
| hierarchicalforecast (Nixtla) | reconciliation (bottom-up, MinT and others) and its evaluation | Apache-2.0 |
| sktime | one interface over many forecasters, pipelines, time-series classification, and proper temporal cross-validation | BSD-3-Clause |
| darts (Unit8) | one interface over classical, deep and regression forecasters, with covariates, backtesting and probabilistic output | Apache-2.0 |
| aeon | time-series classification, regression, clustering, anomaly, segmentation, similarity; an experimental forecasting module | BSD-3-Clause |
| statsmodels, scikit-learn, LightGBM | ARIMA and ETS reference implementations; lag-feature regression and boosting | BSD-3-Clause for the first two; check LightGBM |
| Prophet | additive trend, seasonality and holiday models for business series | MIT |

The Apache-2.0 and BSD-3-Clause rows are the licences named when this skill was rebuilt. Confirm every row at install time; "check LightGBM" means exactly that.

## Code licence and weight licence are different

A foundation model has at least three licences to read: the code that runs it, the weights you download, and the terms of the data it was trained on. They need not match.

- TimesFM 2.5 weights are Apache-2.0. TimesFM 3.0 code is Apache-2.0 but its downloaded weights are under a non-commercial licence that excludes production use; Google Cloud service use has separate terms. See `foundation-models.md`.
- A research-only or non-commercial weight licence usually rules out a hospital's operational use, a paid service, and a product, and may rule out a funded project that has commercial partners. Ask before building on it.
- A permissive licence on the model card does not settle patient-data rules. Never send identifiable patient data to a hosted forecasting API without an approved agreement; an offline model run on an approved machine avoids that question.

## What to record in the report

Package name and exact version, Python and library versions that matter (NumPy, PyTorch), checkpoint name and immutable revision, the licence of code and weights as read on the date of use, hardware, random seeds, and the commands that reran the backtest.

## Choosing, briefly

1. Start with `scripts/backtest.py` baselines and statsforecast or statsmodels for the classical family.
2. Add a gradient-boosted model on lag and calendar features for panels.
3. Add a global neural model only with many series and enough history for it to learn from.
4. Add a pretrained model as a candidate for short, new or cold-start series; compare on the same cutoffs.
5. Reconcile if the series form a hierarchy.
6. Stop adding models when the gain over the best simple method is inside the noise of the backtest.

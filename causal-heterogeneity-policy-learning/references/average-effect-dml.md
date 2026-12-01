# Average-effect DML, high-dimensional controls and cross-fitting

> Adapted for Biorouter from the causal-ml references of James-Traina/compound-science
> (MIT, Copyright (c) 2026 James Traina), commit 1ddb81fffbd95656322eed3577bee2080135d1af:
> `high-dim-cross-fitting.md` and `connections-traditional.md`. The text is rewritten; the
> procedures, the pitfalls table idea and the connections to OLS, IV and the lasso are
> theirs. See `LICENSE-UPSTREAM`. The runnable code, `scripts/average_effect_dml.py`, is adapted from the
> same files.

Use this page when the question is "what is the average effect of D on Y, given many
candidate controls", before any talk of who benefits. Heterogeneity and policy steps are in
`SKILL.md`.

## Which estimator

| Situation | Estimator | Why |
| --- | --- | --- |
| Many candidate controls, a sparse truth, one treatment | Post-double-selection lasso (PDS) | Valid inference on the treatment coefficient after selecting controls |
| Many controls, effects of controls may be dense or nonlinear | DML with cross-fitting and flexible nuisance learners | Orthogonal score tolerates slowly converging nuisance fits |
| Treatment is endogenous and you have an instrument | DML for the partially linear IV model (PLIV) | Same cross-fitting, with the instrument residualised too |
| Many weak or numerous instruments | Lasso selection of instruments, then 2SLS | Plain 2SLS is biased when instruments grow with n |

## Post-double-selection lasso

Selecting controls by predicting the outcome alone, then running OLS, gives invalid
inference on the treatment: a control that predicts treatment strongly but the outcome only
weakly is dropped, and the confounding comes back.

1. Lasso the outcome on the controls. Keep the selected set S1.
2. Lasso the treatment on the controls. Keep the selected set S2.
3. Take the union S = S1 and S2.
4. Run OLS of the outcome on the treatment and the controls in S, with
   heteroskedasticity-robust errors.

The union is the point. Variables that predict treatment control confounding; variables
that predict the outcome tighten the estimate.

Practical notes:

- Prefer the theory-based penalty (R `hdm::rlassoEffect` and `rlassoEffects`) for formal
  inference. Cross-validated lasso, as in the script, is tuned for prediction and has no
  matching guarantee, so treat it as a screening check.
- Never penalise the treatment coefficient itself: one lasso of the outcome on treatment and
  controls together shrinks the effect toward zero.
- Do not add treatment-by-covariate terms to the treatment lasso; they are determined by the
  treatment.
- PDS expects few controls to matter. If you expect many small effects, use DML with ridge,
  elastic net or forests as nuisance learners.

Checks before reporting:

- Read the selected set. Variables tied to both outcome and treatment should be in it.
- Vary the penalty by half and double. The selected set should not change drastically.
- Compare with OLS on all controls. A large gap means overfitting or real nonlinearity.
- Confirm treatment still varies after partialling out the selected controls.

| Pitfall | Consequence | Fix |
| --- | --- | --- |
| Cross-validated lasso with no union step | Post-selection bias | Always take the union |
| One lasso on outcome with treatment inside | Treatment shrunk toward zero | Use PDS or DML |
| Penalty chosen for prediction | Inference not backed by theory | Use the theory-based penalty |
| p much larger than n and a dense truth | Noise variables enter | Check stability; use ridge-type nuisances in DML |

## Cross-fitting for the partially linear model

The model is Y = theta D + g(X) + e, with D = m(X) + v.

If the same rows train a nuisance model and then enter the effect estimate, the nuisance
error contaminates the estimate at first order. Cross-fitting breaks that link:

1. Split the rows into K folds (keep each patient, site or family inside one fold).
2. For each fold, fit the outcome model and the treatment model on the other folds.
3. Predict the held-out fold and store the residuals W = Y minus the outcome prediction
   and V = D minus the treatment prediction. Every row gets one out-of-fold residual.
4. Estimate theta as sum(V W) / sum(V squared), the no-intercept regression of W on V.
5. Standard error from the influence function: psi = V (W minus theta V), variance
   mean(psi squared) / mean(V squared) squared / n.

Choosing K: K = 5 is the default and trains each nuisance model on 80% of the data; K = 10
suits large samples; K = 2 is too thin; leave-one-out has no benefit and is slow.

Repeat the whole procedure with several seeds and report the median. A large spread across
repetitions says the nuisance learners are unstable or the sample is too small.

Always report out-of-fold R squared for both nuisance models. A treatment model that
predicts treatment almost perfectly means overlap has failed.

## Connections worth running as checks

- **DML reduces to OLS when the nuisances are linear.** With linear outcome and treatment
  models, partialling out is the Frisch-Waugh-Lovell theorem, so DML matches the OLS
  coefficient on D with all controls up to cross-fitting noise (fold-wise fits differ from a
  full-sample fit, so a small nonzero gap is normal; on invented data with 1,500 rows and 60
  controls it was about 0.004 against a standard error near 0.03). Run it (`linear_check` in the
  script). A gap well beyond the standard error points to a coding error. DML earns its place only when the nuisances are nonlinear.
- **DML with an instrument.** For Y = theta D + g(X) + e with an instrument Z, partial X out
  of Y, D and Z, then instrument the residualised treatment with the residualised
  instrument. DoubleML for Python and R implements this as the partially linear IV model
  (`DoubleMLPLIV`); it needs a third learner for E[Z given X].
- **Instrumental forests** (`grf::instrumental_forest`) extend a local instrumental-variable
  estimate to heterogeneous effects across covariates; see the main skill for CATE steps.
- **Many instruments.** With many candidate instruments, lasso-based selection followed by
  2SLS (`hdm::rlassoIV`) addresses the many-instruments bias of 2SLS. Report the number
  selected and the first-stage strength.
- **Stata.** The `ddml` package (Ahrens, Hansen, Schaffer and Wiemann) runs cross-fitted
  DML in Stata, including the partially linear and interactive models and the IV variant,
  with several learners stacked. Use it when the rest of the project is in Stata; the
  compound-science source does not cover it, so check its own documentation for options.

## What this page does not do

It does not establish that the design identifies the effect. Run
`causal-identification-gates` first: no estimator here repairs unmeasured confounding.

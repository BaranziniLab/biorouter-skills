# Decomposing disparities: Oaxaca-Blinder, Kitagawa and Gelbach

Written for Biorouter from the published methods named below; no upstream text is
used. `scripts/decompositions.py` implements all three with NumPy, and
`python3 -I scripts/decompositions.py --selftest` checks, on invented data, that
each one adds up exactly to the quantity it splits.

These are accounting identities. They say how a gap is distributed across
characteristics, not what caused it. The "unexplained" share is what the included
variables do not account for; it is not evidence of discrimination or of any
mechanism, and it changes when variables are added.

## Which one

| Question | Method |
| --- | --- |
| How much of the mean gap between two groups is due to different average characteristics, and how much to different returns to them? | Oaxaca-Blinder |
| How much of the difference between two overall rates is due to different group composition, and how much to different rates within groups? | Kitagawa |
| When I add controls, how much of the change in my coefficient is due to each added variable? | Gelbach |
| The outcome is binary or a count | Nonlinear decompositions (Fairlie for logit and probit); say so, the linear identity does not carry over |
| The gap is across the whole distribution, not the mean | Distributional decompositions (DiNardo-Fortin-Lemieux reweighting, recentered influence function) |

## Oaxaca-Blinder

Fit the outcome on the covariates in each group. With group means `xbar`, and
coefficients `b_A`, `b_B`, the mean gap is exactly

- two-fold: `(xbar_A - xbar_B) b*` (explained) plus
  `xbar_A (b_A - b*) + xbar_B (b* - b_B)` (unexplained), where `b*` is the
  non-discriminatory benchmark; or
- three-fold: endowments `(xbar_A - xbar_B) b_B`, coefficients `xbar_B (b_A - b_B)`,
  and the interaction `(xbar_A - xbar_B)(b_A - b_B)`.

The answer depends on the choice of `b*`. Report the reference (group B's
coefficients, group A's, or a pooled regression), and prefer a pooled regression
that includes a group indicator (Jann 2008; Fortin 2008) when no group is the
natural benchmark; show a second reference as a check, because the split moves. 
This is the index-number problem, not an estimation error.

For categorical covariates, the split of the unexplained part across categories
changes with the choice of omitted category. Use deviation-contrast (sum-to-zero)
coding for the detailed split, or report the detailed split only for continuous
variables. Standard errors need the sampling variation of both the means and the
coefficients (Jann's Stata `oaxaca`, R `oaxaca`); a point decomposition alone
carries no uncertainty.

## Kitagawa

For categories `c` with group shares `w` and category rates `r`, the gap between
overall rates is exactly

`sum_c (w_Ac - w_Bc) rbar_c + sum_c wbar_c (r_Ac - r_Bc)`

with `rbar_c` and `wbar_c` the average of the two groups' values. The first term
is composition and the second is rate; the symmetric averaging removes the
arbitrary choice of which group is the standard. Report both by category so the
reader sees where the gap sits. Example: if two groups have the same rates but
different age structure, the whole gap is composition.

## Gelbach

Run a base model of `y` on `X1` and a full model on `X1` and `X2`. The change in
the base coefficients is exactly the sum over added variables of
`Gamma_k * b2_k`, where `Gamma_k` is the coefficient from regressing added variable
`k` on `X1`, and `b2_k` its coefficient in the full model. The contribution of each
added variable does not depend on the order in which variables are added, which
is why this is preferred to adding controls one at a time and reading the
differences. Group the added variables into blocks (say, education, occupation,
region) and report the block contributions with standard errors (Stata
`b1x2`, R packages that implement Gelbach's conditional decomposition).

## Reporting

State the outcome, the groups, the sample, the reference or the order-invariant
method, the variables (and the blocks) included, standard errors, and what the
decomposition cannot say. If the covariates include things that are themselves
consequences of the disparity (occupation as a result of discrimination), the
"explained" part already contains the mechanism; say so.

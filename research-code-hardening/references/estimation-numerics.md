<!-- Adapted for Biorouter from the numerical-auditor agent of James-Traina/compound-science (agents/review/numerical-auditor.md, commit 1ddb81fffbd9), MIT. Changes: sections 1 to 7 are restated in new words, regrouped and extended with tests to write; the agent's prompt, output format and sections 8 and 9 are not used. See LICENSE-UPSTREAM. -->

# Estimation numerics

Part of `research-code-hardening`. This guide is for code that fits models, optimises, simulates or integrates. The failures here are silent: the code returns a number, and it is wrong in the fourth digit, or the standard error is wrong, or the optimiser stopped early. A crash is better than a wrong answer that looks right. Each item names the failure it prevents.

## 1. Floating-point stability

- **Catastrophic cancellation.** `E[X^2] - E[X]^2` loses all precision when the variance is small compared with the squared mean. Centre first, or use a one-pass method (Welford's algorithm).
- **Log of a sum of exponentials.** `np.log(np.sum(np.exp(x)))` overflows once an element exceeds about 709 (double precision) and underflows to `-inf` below about -745. Use `scipy.special.logsumexp`, which subtracts the maximum first. Known-answer test: `logsumexp([1000, 1000])` is `1000 + log(2)`.
- **Probabilities in log space.** A product of many densities underflows to 0. Sum log-densities (`norm.logpdf`), never multiply densities.
- **`log1p` and `expm1`.** Use `log1p(x)` for `log(1 + x)` and `expm1(x)` for `exp(x) - 1` when `x` is small.
- **Softmax.** `exp(v) / sum(exp(v))` overflows for large `v`; use `scipy.special.softmax` or subtract the maximum.
- **Clipping hides a failure.** Clipping a probability away from 0 and 1 before a log is acceptable to avoid `-inf` from round-off. A negative share or probability is not round-off: it means an upstream step failed (a contraction that diverged, a solver that did not converge). Raise an error; do not clip it.
- **Summation.** Add many numbers with `math.fsum` or pairwise summation (numpy's `sum` is pairwise), and compare a float32 total with a float64 one.

## 2. Linear algebra

- **Solve, do not invert.** `np.linalg.solve(A, b)` is faster and more accurate than `np.linalg.inv(A) @ b`. Where a decomposition is needed, ask for it (`cho_factor` raises `LinAlgError` when the matrix is not positive definite).
- **Conditioning.** The condition number tells how many digits can be lost: about `log10(cond)` of the roughly 16 a double holds. Check `np.linalg.cond(X)` for a design matrix. The normal-equations matrix `X'X` has the square of `X`'s condition number, so checking `X'X` is already late; a QR or SVD least-squares routine (`np.linalg.lstsq`, `scipy.linalg.lstsq`) avoids forming it. As a rough guide, a condition number above 1e10 leaves about six digits, and one near 1e16 means the matrix is numerically singular.
- **Near collinearity** inflates standard errors and makes them unstable: check variance inflation factors and the rank (`np.linalg.matrix_rank`), and decide whether to drop or regularise. Pivoted QR (`scipy.linalg.qr(X, pivoting=True)`) shows which columns are redundant.
- **Hessian-based standard errors.** At the minimum of a negative log-likelihood the Hessian must be positive definite. Check its eigenvalues are all positive and well away from zero before inverting it for standard errors; an indefinite Hessian means the optimiser stopped at a saddle or on a boundary, and the standard errors are meaningless. Check it is symmetric: `max(abs(H - H.T)) / max(abs(H))` should be tiny.

## 3. Optimisers and convergence

- **Read the success flag.** `result = minimize(f, x0)` followed by `result.x` ignores `result.success` and `result.message`. Assert on them, or branch on them.
- **Scale the tolerances to the problem.** A tolerance of 1e-8 on an objective of order 1e6 asks for more than double precision gives; the same tolerance on an objective of order 1e-6 stops immediately. Rescale the parameters and the objective to order one where you can.
- **Iteration limits.** A default limit of 100 iterations is often too low for a nonlinear model. When the limit is hit, that is a failure, not a result.
- **Multiple starts.** A non-convex objective needs several starting values. Run a grid or random starts, keep every local optimum found, report how many converged to the best one, and take the best. A single start that "worked" proves nothing about the others.
- **Trace the objective.** For a minimisation it should not increase from step to step; cycling or divergence shows in the trace. Keep the trace when a run misbehaves.
- **Confirm the answer at the optimum.** The gradient should be near zero relative to its scale, and the objective should not improve when you start from the answer with a different algorithm.

## 4. Gradients

- **Check an analytic gradient against finite differences** at several random points (`scipy.optimize.check_grad`, or a hand-written comparison). A relative error much above 1e-5 means one of them is wrong.
- **Step sizes.** For a central difference the step that balances truncation and round-off is about `eps^(1/3) * max(|x|, 1)`, around 6e-6 in double precision; for a forward difference about `eps^(1/2) * max(|x|, 1)`, around 1.5e-8. A fixed step regardless of the parameter's scale is a defect. The complex-step derivative (`imag(f(x + ih)) / h` with a tiny `h`) avoids subtraction and works for functions that accept complex input.
- **Numerical Hessians amplify error.** Prefer an analytic or automatic-differentiation Hessian, and test it the same way.

## 5. Integration and simulation

- **Quadrature.** Match the rule to the integrand (Gauss-Hermite against a normal density, Gauss-Legendre on a bounded smooth integrand) and check convergence by doubling the number of nodes: the answer should not move beyond the tolerance. An integral truncated at a finite bound needs the tail checked.
- **Simulated integrals** (Monte Carlo, quasi-Monte Carlo draws): run with the planned number of draws and with several times more, and compare. Report the simulation error. A low-discrepancy sequence has lower error but is not random, so treat its error differently.
- **Random streams.** Independent, recorded and local, as in `determinism.md`. Spawn child streams from one `SeedSequence`; adding the replication index to a seed can create overlapping streams.

## 6. Scale

Project each computation to the real size before trusting a small test: a million rows (memory and time), ten thousand replications (accumulated round-off, runtime), fifty parameters (a 50 by 50 Hessian, harder search), and parallel execution (stream independence, order of reductions).

## Tests to write

- Known-answer tests for the stable forms (`logsumexp`, `softmax`, `log1p`) at the values where the naive forms fail.
- A fit on synthetic data with a known truth (`recovery-and-coverage.md`), plus a test that a deliberately non-convergent problem (too few iterations) raises, not returns.
- A multi-start test that the best objective value from the starts equals the one the final answer reports.
- A gradient check at several points, and an eigenvalue check of the Hessian at the reported optimum.

## What to report

The condition numbers, the convergence status of every fit and how many starts agreed, the largest gradient error, the integration settings that were checked for convergence, and each place where a failure now raises an error where it used to return a number.

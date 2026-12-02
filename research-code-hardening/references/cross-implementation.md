<!-- Adapted for Biorouter from the cross-language replication protocol of James-Traina/compound-science (commit 1ddb81fffbd9, MIT) and the replication tolerances of hsantanna88/clo-author (commit 142c9f7d5e71, MIT). Changes: rewritten in new words with a tolerance table and a parity table. See LICENSE-UPSTREAM. -->

# Cross-implementation verification

Part of `research-code-hardening`. One of the strongest checks on a result is to get it a second way: the same estimand, computed by independent code, ideally in another language or package. If the two agree within a tolerance fixed beforehand, a bug that is particular to one of them is unlikely to survive. If they disagree, one of them is wrong, or they were not computing the same thing, and both outcomes are worth knowing before a paper depends on the number.

Agreement does not show that the model is right, that the data were cleaned correctly (if both read the same cleaned file), or that a shared misreading of the protocol is absent. It rules out defects in the implementation.

## When to do it

- After writing a non-trivial estimator, an optimiser or a simulation.
- Before submitting results to a journal or a collaborator.
- When a number is surprising and the sanity checks are inconclusive.
- When porting code to a new language or version: the port is the second implementation (see `code-modernization`'s `references/translation-parity.md`).

## Protocol

1. **Leave the original code alone.** Write the second implementation as a separate script, for example `replication/replicate_core.R` beside `analysis/estimate.py`.
2. **Replicate the core estimand only**: the main table, five to ten numbers, not the whole pipeline.
3. **Same data, different code.** Both read the same cleaned file, so any difference comes from the code. Separately, a second person or a second pipeline reading the raw data tests the cleaning.
4. **Fix the tolerances before you look.** Write them down, with the reason, in the replication script or a configuration file. Suggested starting points for a deterministic estimator, to be tightened or loosened with a stated reason:

| Quantity | Starting tolerance | Why |
|---|---|---|
| Sample size, counts of rows, groups, events | exact match | a difference means the data were handled differently |
| Point estimates | relative 1e-6 (for a simulation-based or iterative estimator, as many digits as its own convergence tolerance and Monte Carlo error allow) | linear-algebra backends and optimiser defaults differ in the low digits |
| Standard errors | relative 1e-4 | the small-sample and clustering corrections differ between packages |
| p-values | agree on significance at 0.01, 0.05 and 0.10; flag any pair that straddles a threshold | a p-value of 0.049 against 0.051 is a difference of convention, but a person should look |
| Fit statistics (log-likelihood, AIC, R squared) | relative 1e-6, with the definition checked | the constant terms and the degrees of freedom differ by package |

5. **Classify each difference**, so nothing is waved through:
   - `EXACT`: identical (integers, labels).
   - `NUMERICAL`: within the declared tolerance.
   - `EQUIVALENT`: different by a documented convention, such as two finite-sample corrections for the same variance estimator (HC1 against HC3). Name the convention and show that the numbers agree when it is aligned.
   - `DISCREPANT`: unexplained. Stop and investigate before going on.
6. **Print the table** of both values, the difference and the class for every quantity. `code-modernization` ships `scripts/parity_table.py`, which builds it from two CSV files.

## What usually explains a discrepancy

Look here first: different defaults for missing values, a different variance estimator or degrees-of-freedom correction, a different reference level for a factor, a different convergence criterion or optimiser, a different treatment of ties or weights, a different random-number stream, and a different sample because one tool dropped rows the other kept. `code-modernization`'s `references/translation-parity.md` lists the ones that bite between Stata, R and Python.

## Test it

Make the replication part of the test suite for the estimand, and break it on purpose: perturb one input, or change one option in the second implementation, and watch the comparison fail. A parity check that has never failed is not a check.

## What to report

The estimand replicated, the two implementations with their versions and options, the tolerances and why, the table with each class, and every `EQUIVALENT` difference with the convention that explains it. State what the agreement does not cover.

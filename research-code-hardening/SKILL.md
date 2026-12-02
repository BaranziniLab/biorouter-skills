---
name: research-code-hardening
description: "Use when research or scientific code must be shown correct before its numbers are relied on, as in a paper. Triggers: harden this code, is this numerically correct, golden test, regression baseline, known analytic result, tolerance, float equality, numerical stability, seeds and determinism, input validation, recovery of known parameters, cross-implementation check, does a rerun give the same answer."
license: Apache-2.0 AND BSD-3-Clause AND MIT
user-invocable: true
metadata:
  version: "1.1.0"
  origin: "adapted"
  upstream: "uw-ssec/savvy/plugins/ai-research-workflows/skills/hardening-research-code@dcfafa2439acd27826389a84db8a16ec2e169cca"
  credit: "Adapted from savvy by UW-SSEC, University of Washington (BSD-3-Clause) and 5 more."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

<!-- Adapted for Biorouter from uw-ssec/savvy (plugins/ai-research-workflows/skills/hardening-research-code, commit dcfafa2439ac), BSD-3-Clause. The criteria table, the tolerance rule, the workflow and the red flags follow that skill and are changed for Biorouter; the guides under references/ add Biorouter's own sections and adapt further sources named in PROVENANCE.md. See LICENSE-UPSTREAM. -->

# Research Code Hardening

Make research code trustworthy: state what "correct" means, test it, and show each test can fail. Default mode: direct. Make the changes and report them; switch to proposing each test and tolerance first when the user asks, or when a change would alter scientific results.

Not for pytest or testthat mechanics (the `python-testing` skill of scientific-python-development and `r-testthat` of r-package-development), for checking that a finished package reruns and reproduces a paper (`replication-package-audit`), or for checking a claim against the numbers behind it (`verifying-results-before-claiming` in science-superpowers).

## Iron Law: a regression baseline is not a correctness check

Pinned outputs prove only that behaviour has not changed. Before pinning, check whether an analytic, reference, published or invariant criterion (table below) is reasonably derivable, and test against it first. Label every pinned value that was not checked against an independent reference `UNVERIFIED`, in the test and in its data file, and tell the user it shows no change, not correctness. Recovering known parameters from synthetic data checks the method, not the pinned values.

## Quick reference: correctness criteria

| Criterion | Example | Test shape |
|---|---|---|
| Analytic or closed form | on-bin sine gives one nonzero one-sided bin | exact expected value |
| Reference implementation | numpy, scipy, a second language | same input, both outputs, stated tolerance |
| Published result | a paper's table | reproduce within its stated error |
| Invariant or property | probabilities in [0, 1] summing to 1; counts are integers | many inputs plus edge cases |
| Recovery | simulate with known parameters, fit, compare | bias, coverage, interval width |
| Stability | shuffled order, float32 against float64, thread count | bounded, numbers reported |
| Regression (fallback) | current outputs | pinned, `UNVERIFIED` unless verified |

## Tolerances

Never use exact float equality:

```python
assert abs(result - expected) <= atol + rtol * abs(expected)
```

Derive the bound from the numerics. Start at `atol` of about `N * eps * scale` (N accumulating operations; for a sum, scale is the sum of absolute values, not the size of the result), and widen it only for a documented reason such as solver tolerance, truncation error or stochastic variance. Justify every bound in the test, including `atol` values and near-zero thresholds. **Never tune a tolerance to make a failing test pass.**

## Workflow

1. **Pick criteria** and state each in its test's docstring. Read `references/techniques.md` first.
2. **Check what goes in.** Validate inputs at the boundary and write a contract for each pipeline stage's output (`references/input-validation-and-contracts.md`). Run `scripts/science_lint.py` over the code for the numerical and reproducibility patterns that are cheap to find.
3. **Write one small test per criterion**, on observable outputs, across inputs that break numerics: even and odd sizes, float32, empty and single-row inputs, all-equal values, missing data.
4. **Run, then see each test fail.** Perturb the expected value or the input, watch it go red, restore, watch it go green. A test never seen to fail proves nothing.
5. **A test that fails on the current code is a finding**, not a test to loosen. Report the criterion with expected and actual values, and note the defect in the test's docstring. Fix the code only when the cause is clear and in scope; otherwise leave the test failing, marked as an expected failure with the reason, and ask. Say whether results already produced are affected.
6. **Report** the tolerances, where reference data lives, pass or fail, the seen-to-fail evidence, the perturbation numbers and every `UNVERIFIED` baseline.

## Guides

Open the one the code needs. Each ends with what to report.

| When the code | Read |
|---|---|
| reads files, tables or arguments, or hands results from one step to the next | `references/input-validation-and-contracts.md` |
| fills in a default when data is missing, or catches an error and carries on | `references/silent-degradation.md` |
| gives a different answer on a rerun, another machine, or with more threads | `references/determinism.md` |
| estimates something and you want to know whether the estimate and its interval can be believed | `references/recovery-and-coverage.md` |
| handles genomic coordinates, identifiers, counts, p-values or other biomedical quantities | `references/biomedical-invariants.md` |
| fits a model, optimises, inverts a matrix or sums small probabilities | `references/estimation-numerics.md` |
| has a second implementation to agree with, or is being ported | `references/cross-implementation.md` |
| must run on someone else's machine, on data you have not seen | `references/rerunnable-code.md` |
| is about to change how a result is computed, and you want to know what moves | `references/dry-run-before-change.md` |

`scripts/science_lint.py` is a standard-library Python 3 linter for Python research code; run it as `python3 -I scripts/science_lint.py path/to/code`. It reports patterns that are often wrong (exact float comparison, global random state, a matrix inverse, a product of densities or a log of summed exponentials, an optimiser result used where no success flag is ever read, a bare `except`, `log(1 + x)` and `fillna(0)`) and leaves the question of correctness to the tests. `scripts/recovery_demo.py` is a worked example of recovery and coverage on invented data, and `scripts/contract_check.py` checks a table against a small JSON contract.

## Red flags: stop, you may be locking in a wrong result

| Thought | Reality |
|---|---|
| "Looks plausible, I will pin it" | Check a reference, or label it `UNVERIFIED`. |
| "It has been right for years" | Untested is not verified. |
| "`==` is fine, same machine" | CI and the next person are not the same machine. |
| "Widen rtol so CI passes" | A bound fitted to the result hides the bug. Derive it. |
| "The missing values just become zero" | Never tested and tested normal are different states. See `references/silent-degradation.md`. |
| "I set the seed, so it is reproducible" | One seed in one library, one thread count and one machine. See `references/determinism.md`. |
| "The two languages agree, so both are right" | Only if the inputs, the options and the tolerance were the same. See `references/cross-implementation.md`. |

## Limits

Passing tests show that the stated criteria hold, not that the science is right. The independent reference is usually derived by the same agent that writes the tests, so a person should read each stated criterion and its derivation before a baseline is relied on.

## Related skills

- `python-testing` and `r-testthat`: the mechanics of the tests this skill decides on.
- `replication-package-audit`: audits a finished package before release; this skill makes the code robust while it is written.
- `verifying-results-before-claiming` (science-superpowers) and `superpowers`: the habits of checking a result before saying it is done.
- `code-modernization`: moves legacy code to a new language or version and proves the behaviour unchanged; its `references/translation-parity.md` is the table to fill when two implementations must agree.

# Proof audit rubric

> **What this is.** The rubric behind Verify and Audit modes: one verdict vocabulary, a two-axis severity scale, a 21-category issue taxonomy, the attacks a verifier runs, side-condition checklists for common theorems, a rule for how many independent verifiers to run, and four biomedical worked examples whose numbers are checked by `scripts/rubric_examples.py`.
> **Status:** Current.
> **Audience:** the agent checking a proof, and any subagent briefed as a verifier.

It merges three sources into one text: the competition-proof verifier patterns and adversarial prompts of the math-olympiad plugin (Apache-2.0, Anthropic), the issue taxonomy, severity scale, side-condition table and counterexample strategies of the proof-checker skill of ARIS (MIT, wanshuiyin), and the mathematical checker brief of K-Dense BYOK (MIT). The wording is new. Sources and licences are in `LICENSE-UPSTREAM` and `PROVENANCE.md`.

One count is corrected from the source. The ARIS skill says its taxonomy has 20 categories, and its table lists 21 (7 + 6 + 6 + 2). This rubric has 21.

## One verdict vocabulary

Every verifier and every judge uses these words, and no others.

| Level | Verdicts |
|---|---|
| One verifier, one result | `CORRECT` (no failure found after a real attempt), `GAP` (it may be true, and the text does not establish it), `INCORRECT` (false as written) |
| A whole proof | `PROVED AS STATED`, `PROVED AFTER REPAIR` (name the repair), `NOT PROVED` (name the first step that fails) |

The older words map as follows: HOLDS is CORRECT; HOLE FOUND is GAP or INCORRECT by whether a counterexample exists; UNCLEAR is a GAP whose cause is notation. A verifier that cannot decide says GAP and names what it could not follow. It never says CORRECT because a proof is confidently written. A well-written proof of a false claim looks exactly like that, so the step you cannot quite follow is the one to press hardest.

## Severity, on two axes

**Status of the step.** `INVALID` (false as written: a counterexample or a contradiction exists), `UNJUSTIFIED` (may be true, not established), `UNDERSTATED` (true only after strengthening the hypotheses), `OVERSTATED` (true only after weakening the conclusion), `UNCLEAR` (ambiguous notation or a drifting definition).

**Impact.** `GLOBAL` (breaks the main theorem or its core chain), `LOCAL` (a side result), `COSMETIC` (exposition).

| Label | Meaning |
|---|---|
| FATAL | INVALID and GLOBAL |
| CRITICAL | INVALID and LOCAL, or UNJUSTIFIED and GLOBAL |
| MAJOR | UNJUSTIFIED and LOCAL, or UNDERSTATED or OVERSTATED and GLOBAL |
| MINOR | Clarity, notation or bookkeeping that changes no claim |

A proof passes the gate when no FATAL or CRITICAL finding is open, every theorem has explicit hypotheses and every interchange in its proof is justified, every big-O and little-o statement declares what it is uniform over, and a counterexample search was run on every key lemma (record the attempts even when none succeeds).

## The 21 categories

**Logic and structure.** `UNJUSTIFIED_ASSERTION` (a claim with no proof or reference). `UNPROVEN_SUBCLAIM` ("clearly" or "it follows" hiding a real lemma). `QUANTIFIER_ERROR` (wrong order of for-all and there-exists, or a missing "for all sufficiently small"). `IMPLICATION_REVERSAL` (A implies B used as B implies A, or an equivalence with one direction). `CASE_INCOMPLETE` (a boundary or degenerate case missed). `CIRCULAR_DEPENDENCY` (a lemma uses a result that depends on it, including through a corollary). `LOGICAL_GAP` (a step the preceding text does not support).

**Analysis and measure theory.** `ILLEGAL_INTERCHANGE` (a limit, expectation, sum, derivative or integral swapped without a theorem). `NONUNIFORM_CONVERGENCE` (pointwise used as uniform). `MISSING_DOMINATION` (dominated convergence cited with no dominating function). `INTEGRABILITY_GAP` (a moment used and never assumed). `REGULARITY_GAP` (differentiability, Lipschitz or convexity used and not established). `STOCHASTIC_MODE_CONFUSION` (almost sure, in probability, in L2 and in distribution mixed).

**Model and parameter tracking.** `MISSING_DERIVATION` (a quantity used and never derived). `HIDDEN_ASSUMPTION` (a condition the proof uses and the theorem omits). `INSUFFICIENT_ASSUMPTION` (the hypotheses admit a counterexample). `DIMENSION_TRACKING` (dependence on d, n or K not explicit). `NORMALIZATION_MISMATCH` (scalings or coordinates differ between steps). `CONSTANT_DEPENDENCE_HIDDEN` (a "universal" constant that depends on parameters).

**Scope and claims.** `SCOPE_OVERCLAIM` (the conclusion is wider than the proof). `REFERENCE_MISMATCH` (a cited theorem's hypotheses are not checked where it is used).

## The attacks

Run these on every load-bearing step. Each is a question with a concrete way to answer it.

1. **Specialize to the famous case.** Strip the argument to the properties it actually uses and find the most famous object that has exactly those. Re-run the argument on it. If it now proves something open or false (a bound for all Dirichlet series that would give a famous conjecture for the zeta function), the proof is silently using a property that object lacks. Find the step where it stops working.
2. **Check the hypotheses from scratch.** Write the cited theorem's hypotheses verbatim and re-derive each for the case at hand. "Entire of order at most one" is not "analytic in a full disk around the origin"; "bounded" is not "bounded on the line".
3. **Check the boundary of a continued bound.** If a divergent sum is bounded by an analytically continued function, evaluate that function at the boundary of the range. A pole there means the sum diverges whatever the continuation does elsewhere.
4. **Same words, different theorem.** Compare what the proof needs (pointwise, for all x, with what uniformity) with what the cited result gives (averaged, almost everywhere, asymptotic). Sometimes the weaker form is enough and closes the gap; sometimes the gap is real.
5. **Test past the first nontrivial block.** Ask what makes the small cases easy and find where that degeneracy ends. A pattern verified only for m up to 3, where every block is 1 by 2 and rank one is forced, says nothing about m = 4.
6. **Substitute the chain's own identities.** If a reduction ends at "it suffices to bound X", replace X using the identities the chain itself proved. If you recover the original claim, the reduction went in a circle.
7. **Compare derived and base obstructions.** When one obstruction kills three approaches, compute the disputed property on the original object before any reduction. The obstruction may live in the proxy.
8. **Compute the mean first.** Before accepting that a sum of n terms is "too hard because the absolute values add up to n", compute the mean of the terms over the varying parameter. If equidistribution forces it to zero, the target is a fluctuation sum of order the square root of n, and half the problem falls.
9. **Find the formula's scope.** For an identity used in the proof, trace it to where it was proved and check that the standing assumptions there still hold at the point of use.
10. **Count quantifiers before diagonalizing.** A witness that must be certified against all machines in a class is a for-all statement; your diagonalizer sits one level higher than you think.
11. **Extract the general lemma from a one-line step, and break it.** State the most general claim the step implicitly uses and try the smallest counterexample, two elements or a 2 by 2 matrix. If the general lemma is false but the instance is true, there is structure the proof never invoked, and the real proof goes through it. Rank is not a function of the support alone: the matrices with all entries 1, and with entries 1, 1, 1, -1, have the same support and ranks 1 and 2.
12. **Quantifier direction on domain size.** Shrinking the domain under a for-all drops obligations and makes the statement weaker; shrinking it under a there-exists drops witnesses and makes it stronger. Say the statement aloud with its quantifier before calling one "stronger".
13. **The easiest-reading trap.** Write two or three readings of the claim, rank them by difficulty and name the one the proof addressed. A hard problem that falls in three lines is a warning. Also check for "an object" against "all objects", and possibility against necessity.

The upstream skill text and its model tier table call this list 12 patterns, while the pattern file says 13 and lists 13. All 13 are kept above.

### The verifier brief

Give a verifier exactly: the claim as stated, and the clean text under review. Not the reasoning that produced the text, not another verifier's verdict, and not the author's account of where the difficulty is. Tell it:

> You are trying to break this, not grade it. Assume the author is strong and made one subtle error that a sympathetic reader would pass over. Attack each step. Is every inequality in the claimed direction, tested on a small case in your head? Is every "clearly", "obviously", "it follows" actually clear, since these words often mark the spot where the author convinced themselves of something false? Does every cited theorem's hypothesis hold, and is each quantifier the right one? At each "without loss of generality", is generality kept or is the hard case thrown away? Does the argument use a property of a generic object that the specific one lacks? Then run attacks 1, 6, 11 and 13 above. You have no tools; do not claim to have computed anything.

It returns, in this form:

```
VERDICT: CORRECT | GAP | INCORRECT
CONFIDENCE: high | medium | low
STEP: the exact step (quote it), or for CORRECT the step you tried hardest to break
CATEGORY: one of the 21, or none
SEVERITY: FATAL | CRITICAL | MAJOR | MINOR, or none
WHY: what breaks, or why the step held
```

For a fix to a flagged one-line lemma, give the reviser the binary: the general lemma is false (with the counterexample), so either something specific to this case saves the instance, and that structure is the real proof, or the claim fails at a named case. "The original proof is fine" is not available.

## Reviewer role for a derivation

A derivation (an equation chain, a variance formula, a limiting argument) is checked by a reviewer with a different brief from the proof verifier, adapted from the mathematical-checker brief of K-Dense BYOK (MIT). Give the reviewer this role:

> You are a mathematical correctness checker. Identify definitions, domains and unstated assumptions before checking each step. Verify the algebra, the calculus, the probability statements, the approximations, the units, the sign conventions, the boundary and limiting cases, and the conditions for existence and uniqueness. Cross-check symbolically or numerically on small examples when that helps. Quote the exact equation or step you examined. When a step fails, give the first invalid step and a minimal counterexample or a corrected expression. Say what you did not check.

It returns the same verdict vocabulary, and every claim of "checked numerically" names the exact computation it ran. A derivation is not PROVED because every step passed once; it is PROVED when the steps the result depends on were checked from the text by a reviewer that did not write them.

## Clean before you verify

A verifier that reads the author's reasoning is biased toward agreeing, because a long chain of thought reads as support even for a false conclusion. Before verifying, strip the reasoning, the false starts, "let me try" and "wait" prose and any backtracking, and keep the problem, the method and the clean final argument. A solver never verifies its own solution. Each verifier starts fresh and is told nothing about how others voted, since "three others confirmed this" biases a fourth.

## How many verifiers

A panel needs a number to confirm and a number to refute. With c confirmations needed and f refutations needed, the panel never needs more than c + f - 1 verifiers: among that many votes, either c confirm or f refute, whatever they say (the pigeonhole bound). Stop launching verifiers as soon as either threshold is met, and stop once the remaining votes cannot change the outcome.

- A reviewer of the strength of the author: c = 4, f = 2, panel of 5. One flaky verifier does not kill a correct proof; two independent dissents are a real signal.
- A noticeably noisier reviewer (a smaller or faster model than the one that wrote the proof): raise the refute threshold, for example c = 5, f = 3, panel of 7, so that two confused verifiers do not reject a correct proof. Do not lower f to 1 for any reviewer; a single dissent is worth reading and is not a verdict.

Two refutations that name the same step are one finding with two witnesses. A dissent with a checked counterexample is decisive on its own.

## Side conditions

When a proof invokes one of these, require every listed condition to be verified at the point of use.

| Result | Conditions to check |
|---|---|
| Dominated convergence | Pointwise convergence almost everywhere, and one integrable dominating function |
| Monotone convergence | Monotone and non-negative |
| Fubini or Tonelli | Product measurability, and integrability (Fubini) or non-negativity (Tonelli) |
| Differentiating under an integral (Leibniz) | Continuity of the integrand and a dominating function for its derivative |
| Implicit function theorem | Continuous differentiability and a non-singular Jacobian |
| Taylor with remainder | Enough differentiability, and the form of the remainder |
| Jensen | Convexity of the function and integrability |
| Cauchy-Schwarz | The right inner product space and integrability of both factors |
| Weyl or Davis-Kahan | Symmetry or Hermiticity, and the perturbation bound's conditions |
| Delta method | Differentiability of the function at the limit and a limit law for the estimator |
| Slutsky | One sequence converges in distribution and the other to a constant |
| Uniform convergence of an M-estimator's criterion | Compact parameter space or an envelope, continuity, a unique maximizer |
| Likelihood ratio asymptotics (Wilks) | True value in the interior of the parameter space, identifiable parameters, regular model |
| Analytic continuation | A connected domain and the conditions of the identity theorem |
| Without loss of generality | The claimed symmetry holds and the reduction can be reversed. Prove the reduction; no free WLOG |
| Identification assumptions | Each is stated in population terms, and the rank or order condition is checked, not asserted |

Also keep, for every asymptotic statement, the order of limits and what it is uniform over, and for every constant what it depends on.

## The counterexample search

For each critical or major finding, and for every key lemma that introduces a bound, a uniqueness or identifiability claim, a positive-definiteness or convexity claim, a uniform-in-parameter claim or an upgrade of convergence mode, try these: collapse the dimension (d = 1 or 2, two groups, small n); degenerate cases (singular covariance, a tiny weight, identical components); extremal distributions (a two-point law, a bounded non-sub-Gaussian law, heavy tails); parameter scalings that make a neglected term dominate; and a numeric search over a small domain. Label a counterexample "found" only if it is checked exactly. Otherwise write "candidate, unverified". Log every attempt.

## Four biomedical examples

Each is the shape of a real error, with numbers that `scripts/rubric_examples.py` verifies.

1. **A parameter that enters only through a product, and a variance that ignores clustering.** A model says the mean response is a times b times dose, and a proof claims the maximum likelihood estimate of a is consistent because "the Jacobian has full rank". With (a, b) = (2, 3) and (a, b) = (3, 2) the mean is identical at every dose, so only the product 6 is identified, the Jacobian has rank one at every point, and consistency of a fails (category `INSUFFICIENT_ASSUMPTION`, severity FATAL for any claim about a alone). Separately, a proof for the mean of G clusters of m patients that reports the variance as sigma squared over n treats patients as independent. With m = 20 and intra-cluster correlation 0.05 the variance is larger by the factor 1 + (m - 1) times rho, which is 1.95, so the stated interval is too narrow by about 28 percent in half-width (`HIDDEN_ASSUMPTION`, MAJOR).
2. **A likelihood ratio test at a variance-component boundary.** To test whether the between-subject variance in a random-intercept model is zero, a proof applies Wilks' theorem and refers the statistic to chi-square with one degree of freedom. The true value is on the boundary of the parameter space, so the hypothesis of the theorem fails (`HIDDEN_ASSUMPTION`). The asymptotic null law is an equal mixture of a point mass at zero and chi-square with one degree of freedom, so the tail probability is half the usual one. A statistic of 2.706 gives p = 0.10 against chi-square(1) and p = 0.05 under the mixture, which moves the conclusion across the conventional line.
3. **In probability is not almost surely.** A proof of a claim about "all large n at once" (a confidence sequence that stays on one side of zero from some point on, a stopping rule that never fires again) uses an estimator that converges in probability. Take independent indicators with success probability 1 over n. They converge to zero in probability, yet the chance of no success among indices 1001 to 100,000 is 1000 over 100,000, which is 0.01, and the product telescopes to 0 as the range grows, so successes occur infinitely often with probability one (the second Borel-Cantelli lemma) and there is no almost sure limit (`STOCHASTIC_MODE_CONFUSION`, GLOBAL for such a claim).
4. **The non-collapsible odds ratio.** A proof says that because treatment is randomized, the marginal odds ratio equals the covariate-adjusted odds ratio. Take a balanced binary prognostic covariate with control risks 0.1 and 0.5 and a conditional odds ratio of exactly 2 in both strata. The marginal control risk is 0.3, the marginal treated risk is 0.424, and the marginal odds ratio is 1.72, not 2. There is no confounding; the odds ratio is simply not collapsible (`HIDDEN_ASSUMPTION`, with the repair "state which estimand, conditional or marginal, the theorem is about").

## The verdict report

Order findings by severity. For each: the quoted step, the category, the severity, why it fails, and a repair if one is clear (marked as changing the theorem if it adds a hypothesis). Close with the proof-level verdict and, under it, a paragraph separating what is proved, what is assumed and what is open. If the acceptance gate is not met after the allowed rounds, write an unrecoverable report: the smallest set of blocking findings, the salvage options ranked (weaken the claim, strengthen the hypotheses, add lemmas, restructure), which parts are reusable, and the next step for the author. Do not declare success the evidence does not support.

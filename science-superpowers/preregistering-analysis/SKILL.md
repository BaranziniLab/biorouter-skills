---
name: preregistering-analysis
description: "Use before running any confirmatory analysis or looking at outcome data, when testing a hypothesis, computing a p-value, or about to claim an effect - locks predictions and decision rules before results are seen"
license: Apache-2.0 AND MIT
user-invocable: true
metadata:
  version: "1.1.0"
  origin: "adapted"
  upstream: "K-Dense-AI/science-superpowers/skills/preregistering-analysis@0374bdf82c2372bdf1667e3c762146c3a29215f5"
  credit: "Adapted from science-superpowers by K-Dense, Inc. (MIT) and 3 more."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

<!-- Adapted for Biorouter from K-Dense-AI/science-superpowers (skills/preregistering-analysis, commit 0374bdf82c23), MIT. Changes: dispatcher and subagent-orchestration skills dropped; references to them and Claude Code tool names replaced with Biorouter equivalents. See LICENSE-UPSTREAM. -->
<!-- 1.1.0 additions adapted from hsantanna88/clo-author (skills strategize, MIT), brycewang-stanford/p-hacking-skills (skill 07-phack-immunization, MIT) and K-Dense-AI/k-dense-byok (plan-schema.ts and docs/lab-notebook.md, MIT), rewritten in Biorouter's words; the registry notes, the equivalence-test rule and dry_run_example.py are Biorouter's own. See LICENSE-UPSTREAM and PROVENANCE.md. -->

# Pre-Registering the Analysis

## Overview

Write down the hypotheses, the exact analysis, the directional predictions, and the decision rules — and freeze them — *before* you look at the outcomes. Then run exactly that.

**Core principle:** If you decided the analysis after seeing the data, you cannot tell whether the data shaped the answer. A prediction is only evidence if it was made before the result.

**Violating the letter of this rule is violating the spirit of this rule.**

This is the pre-registration discipline — the science analog of test-driven development. In TDD you write the test before the code so you know the test tests something. Here you write the prediction before the result so you know the result confirms something.

## The Iron Law

```
NO CONFIRMATORY CLAIM WITHOUT A PRE-REGISTERED PREDICTION FIRST
```

Looked at the outcomes before locking the analysis? That analysis is now **exploratory**. You cannot relabel it confirmatory. To make a confirmatory claim, pre-register and test on data you have not yet used.

**No exceptions:**
- Don't "lightly" reorder the analysis after a peek
- Don't add the covariate that "obviously" should be there once you saw the result
- Don't move the cutoff to where it "works"
- Don't keep an unregistered analysis and call it confirmatory because "it would have been my prediction anyway"

Looked? It's exploratory. Period.

## When to Use

**Always, before:**
- Any hypothesis test you intend to report as confirmatory
- Any p-value, confidence interval, or effect estimate that will support a claim
- Loading or plotting the outcome variable in a way that reveals the relationship you'll test

**Exploratory work is allowed and valuable** — but it must be *labeled* exploratory and never dressed up as confirmation. Exploratory findings are hypotheses for the next pre-registration.

**Exceptions (decide with your human partner):**
- Purely descriptive reporting with no inferential claim
- Pure method development on simulated data
- Re-analysis of already-public results
- Feasibility mode, if your human partner opted into it (`establishing-feasibility-first`) — registration is **deferred to the exit gate, not cancelled**, and nothing produced before it may be claimed as confirmatory

## Don't Register Over Runs That Have Never Happened

A registration whose configurations have never executed is not protection — it is rework waiting to happen. Before freezing, confirm:

- Every configuration in the plan has run at least once, or is known to be runnable from a **measured** point (not an extrapolation)
- Every acceptance criterion has been observed on a real run of the pipeline it judges. Writing "error decreases monotonically" for a pipeline you have never executed is writing a pass/fail rule for behavior you have not seen
- The cheapest run that could falsify your prediction has been executed

That last one matters most. If a run costing seconds could disconfirm the prediction you are about to freeze, run it first. A validation benchmark on different data or a different geometry cannot contaminate the confirmatory test — it is a separate measurement — so there is no rigor argument for freezing before it. Freezing a prediction that a cheap run would have falsified costs a re-registration and buys nothing.

Where feasibility is genuinely unknown, that is the signal to offer feasibility mode rather than freeze early.

Thinking "I'll just check the result first, then pre-register"? Stop. That's the rationalization this skill exists to stop.

## Lock — Execute — Separate

```dot
digraph prereg_cycle {
    rankdir=LR;
    lock [label="LOCK\nhypotheses, analysis,\npredictions, decision rules", shape=box, style=filled, fillcolor="#ffcccc"];
    falsifiable [label="Disconfirming\nresult specified?", shape=diamond];
    freeze [label="FREEZE\ncommit + timestamp", shape=box];
    execute [label="EXECUTE\nexactly as registered", shape=box, style=filled, fillcolor="#ccffcc"];
    separate [label="SEPARATE\nlabel anything else\nexploratory", shape=box, style=filled, fillcolor="#ccccff"];

    lock -> falsifiable;
    falsifiable -> freeze [label="yes"];
    falsifiable -> lock [label="no - unfalsifiable,\nreframe"];
    freeze -> execute;
    execute -> separate;
}
```

### LOCK — Write the prediction before the result

Specify, in writing:
- **Hypotheses:** H0 and a directional H1 where justified
- **The primary analysis:** the one model/test, the exact variables, transformations, covariates, exclusions
- **The prediction:** what you expect, with direction (and magnitude if the survey gave you one)
- **The decision rule:** the exact result that confirms vs. disconfirms — e.g., "confirm H1 if the coefficient on `exposure` is positive with p < .005 in the pre-specified model"
- **Stopping rule:** the sample size is fixed in advance; you will not peek-and-extend
- **Multiplicity plan:** how many tests, and the correction (so you don't harvest one "significant" result from twenty)
- **Secondary/exploratory analyses:** listed and labeled as such

### Verify it is falsifiable — the "watch it fail" step

A registration is only real if some possible result would disconfirm the prediction. State that result explicitly. If no result could disconfirm it, the prediction is unfalsifiable — reframe before freezing. This mirrors verifying a test fails for the right reason before trusting it.

### FREEZE — Make the timestamp real

Write the pre-registration to `docs/science-superpowers/preregistrations/YYYY-MM-DD-<topic>.md`, then freeze it with `prereg.sh` (it ships in this skill's folder), **before** touching outcomes:

```bash
# Biorouter prints "Skill directory: <path>" when it loads this skill. That folder holds prereg.sh.
# From another skill in this bundle, the same file is <Package root>/preregistering-analysis/prereg.sh,
# where Package root is the path Biorouter printed when it loaded that skill.
<Skill directory>/prereg.sh freeze \
    docs/science-superpowers/preregistrations/YYYY-MM-DD-<topic>.md \
    data/raw/<raw-data-file>...
```

The freeze commit is your timestamp: it proves the prediction preceded the result. Passing the raw data files records their checksums, so post-freeze data edits are detectable. If the script is unavailable, commit the registration alone — its first-ever commit, message `prereg-freeze: <path>` — and never touch the file again; `audit` derives everything from git history.

**A local freeze is not an external preregistration.** `prereg.sh freeze` makes a timestamp inside your own repository, which you control. It shows your own history, and it is worth having, but nobody outside can check that the repository was not rewritten, and a freeze does not prove that you had not seen the data. Say "frozen locally" in reports. Write "preregistered" only when a registry record exists (see Choose a Registry below) and give its identifier.

**A freeze is a claim the repo must be able to prove.** `prereg.sh audit` verifies from git history that the registration was never edited after its first commit, that no output was committed at-or-before the freeze, and that frozen data checksums still match. A registration commit that merely *precedes* the results proves nothing if the file changed afterward — "frozen" means unchanged since, and only the audit shows that.

### EXECUTE — Run exactly what you registered

Run the pre-registered analysis unchanged. Resist every "while I'm here" addition. The discipline of `designing-the-analysis` and the validation-on-known-data steps apply here.

### SEPARATE — Confirmatory vs. exploratory, always distinguishable

Anything you do that was not registered — a follow-up, a subgroup, a different model — is exploratory. Report it under an "Exploratory" heading. Exploratory results are leads, not conclusions.

## What the Registration Must Say About Intent and Data

Four fields turn a registration from a list of choices into a record someone can audit. Put them in every registration, and write "unknown" or "not applicable" instead of leaving one blank. A silent blank looks the same as an omission.

**Intent.** `confirmatory` or `exploratory`. A confirmatory registration states predictions and decision rules. An exploratory one says it will generate hypotheses and makes no claim to test them.

**Prior data exposure.** What you or the team have already seen of the data this plan will use, at one of four levels:

| Level | Means |
|---|---|
| `none` | Nobody on the team has looked at any file of these data |
| `metadata-only` | Structure, variable names, counts, missingness and provenance were inspected; no outcome and no outcome-by-predictor relationship |
| `outcomes-inspected` | Outcome values, or a relationship you will test, were seen. Say what and how (a plot, a summary table, a pilot model) |
| `unknown` | You cannot say, for example an inherited dataset or a public one that others have analysed |

Only `none` and `metadata-only` support a confirmatory claim. With `outcomes-inspected` or `unknown`, the honest label is exploratory, or a split design where the confirmatory half is untouched (see below).

**QC criteria.** The data-quality rules fixed now: what counts as a failed sample, an implausible value, an excluded site, and what is done about missing data. QC decided after you see the outcome is a researcher degree of freedom. Write them as rules a second person could apply, with thresholds.

**Deviation ledger.** An empty table in the registration, filled in later in a separate file (see Deviations below). The registration says that the ledger exists and where it lives.

## Choose a Registry

A local freeze fits any work. An external registry makes the record public and independent. Pick by the kind of study, and check the registry's own current rules, because they change.

| Study | Registry | Notes |
|---|---|---|
| A trial, or an observational study of people | ClinicalTrials.gov | A registry record before the first participant is enrolled is required by many journals (the ICMJE policy) and by law for some trials. Check which applies |
| A systematic review with a health outcome | PROSPERO | Register the protocol before screening or extraction begins; a review already underway at registration is flagged as such |
| Almost anything else, including observational and computational studies | OSF Registries | Offers a general preregistration form and a form for registered reports. For a dataset that already exists, use the **secondary data** form (Van den Akker et al., 2021), which asks what you have already seen and how, which is exactly the "prior data exposure" field above |

An animal study has its own registries; a methods or machine-learning study with a held-out set can register the evaluation protocol on OSF. A registry record gets an identifier and a date that cannot be edited quietly. Cite the identifier in the report. Never write "preregistered" for work whose record was made after the outcomes were seen. For secondary data the claim is narrower, "registered before analysis, with the stated prior exposure", and that narrower statement is the honest one.

## Decision Rules: Supported, Falsified, Inconclusive

A rule with two outcomes (significant, not significant) hides the third. Write three, fixed before the data:

- **Supported:** the interval for the effect lies on the predicted side of zero **and** the estimate is at least the smallest effect size of interest.
- **Falsified:** the interval lies entirely inside the range of effects too small to matter, so the data are equivalent to no effect of interest.
- **Inconclusive:** neither. The data cannot separate a meaningful effect from none. Say so and do not describe it as "no effect".

**State the smallest effect size of interest (SESOI) and why.** It comes from a clinical or practical threshold, a cost-benefit argument, or the smallest effect your design could detect (Lakens, Scheel and Isager, 2018). A SESOI with no justification, or one chosen to make the test pass, gives a registration nobody can falsify. Never justify it after seeing the estimate.

**Test for equivalence, not for a missing difference.** Falsifying needs a positive test that the effect is smaller than the SESOI, usually two one-sided tests (TOST) at the registered alpha, which is the same as checking that the 1 - 2 x alpha interval sits inside the bounds. A non-significant difference test cannot do this. It may only mean the study was too small.

**Say what the primary model does with the rule.** Include the exact estimator, the interval method and the multiplicity plan, so the rule can be applied mechanically.

## Register the Analysis Code Against Simulated Data

A rule that has never run can fail in ways you will only find after the freeze. Before freezing:

1. Write the analysis as a function and the decision rule as a function. Commit them under `analysis/` (not under a results path), in a commit of their own **before** you write the registration file. `prereg.sh freeze` needs the registration to have no earlier history and commits it alone.
2. Write a simulator for **invented** data with a known true effect: one run at no effect, one at the SESOI, one at a clearly larger effect.
3. Run the registered analysis and rule on the simulations, many times with a recorded seed. Check that the false "supported" rate under no effect stays at or below the registered alpha, that a large effect is supported often enough, and that the rule returns one of the three verdicts every time.
4. Fix the rule, the sample size or the SESOI now if the check fails. After the freeze this is a deviation.
5. Keep simulation outputs out of the results paths, which `prereg.sh audit` treats as outcomes (`results`, `outputs`, `figures`, `reports`, `derived`). Put them in `analysis/dryrun/` or do not commit them.

`dry_run_example.py` in this folder is a runnable pattern. It uses only the standard library, simulates two groups with a known difference, applies a three-verdict rule with a SESOI and prints the verdict shares for three true effects. Run it to see the shape, then replace its analysis and simulator with yours:

```bash
python3 <Skill directory>/dry_run_example.py
```

## Protect the Confirmation With a Split or a Blind

If you must explore before you confirm, build the protection into the design:

- **Hold-out confirmation.** Lock a confirmation sample and open it once, for the single analysis exploration chose. Explore freely in the other part. The confirmation must be fresh. If you pool the exploration part back in, you have exploration and a confirmation that is half exploration. State the inference doctrine (for example the clustering level and the standard-error type) in the registration, because a doctrine picked by the exploration step also biases the test.
- **Blinded analysis.** Analyse with the exposure or group labels permuted, fix every analytic choice, then unblind. Whatever you decided under blinding is pre-specified.
- **Count the forks.** If you will present several specifications, register the list and the correction. A set of defensible alternatives named in advance turns each robustness check into a commitment.

## Deviations

You will deviate. Plans meet data. What matters is that nobody can mistake a deviation for the plan.

**Never edit the frozen file.** Open a separate ledger at `docs/science-superpowers/deviations/YYYY-MM-DD-<topic>.md`. It must live outside `docs/science-superpowers/preregistrations/`, because `prereg.sh audit` reads every file in that folder as a registration and will fail on a file that keeps changing. Record each deviation as one row, appended:

| # | Date and time | Registered item (section and line) | What changed | Why | Outcomes seen before this change? | Effect on the claim |
|---|---|---|---|---|---|---|
| 1 | 2026-03-04 14:10 | Primary analysis: model | Added `site` as a random intercept | Model would not converge | No (convergence failure at fit time; no estimate read) | Analysis stays confirmatory, change reported |

The column that decides the label is the **timing**: did you see outcomes, or a result that depends on them, before the change? If yes, the affected analysis is exploratory, whatever the registration said. If no, it can stay confirmatory with the deviation reported. When in doubt, say it is exploratory. Report the ledger with the results, in full, including deviations that look trivial.

## Registered Reports

For a study where the result may be hard to publish whichever way it falls, a registered report moves the journal's decision before the result. Stage 1: submit the question, the design and the analysis plan, reviewed before data are collected or analysed, and the journal accepts or rejects in principle. Stage 2: after you run the registered plan, the report is judged on whether you followed it and whether the conclusions follow the data, not on whether the result is significant. Everything in this skill is also what a stage 1 protocol needs. Some journals take registered reports for secondary-data analysis too; check the journal's own policy.


## Pre-Registration Template

```markdown
# Pre-registration: <topic>

**Frozen at commit:** <stamped by prereg.sh freeze>
**Question doc:** docs/science-superpowers/questions/<...>
**Analysis plan:** docs/science-superpowers/plans/<...>
**Registry record (if any):** <registry and identifier, or "none: local freeze only">

## Intent and prior data exposure
- Intent: <confirmatory | exploratory>
- Prior data exposure: <none | metadata-only | outcomes-inspected | unknown>, with what was seen and how: <...>
- Datasets (versions, checksums): <...>

## QC criteria (fixed now)
- Exclusions and failed-sample rules, with thresholds: <...>
- Implausible-value and missing-data rules: <...>

## Hypotheses
- H0: <...>
- H1 (directional): <...>

## Primary analysis (exact)
- Model/test: <e.g., OLS: outcome ~ exposure + age + site>
- Variables & operationalizations: <...>
- Transformations: <...>
- Inclusion/exclusion criteria: <fixed now>
- Covariates: <fixed now>

## Prediction
- Direction: <sign>
- Expected magnitude (from prior work): <effect size + source, if available>

## Decision rule
- SESOI and why: <value, with its justification>
- Supported if: <interval and SESOI criterion>
- Falsified if: <equivalence test (TOST) at alpha ..., bounds ...>
- Inconclusive otherwise: reported as such, never as "no effect"
- Analysis code and dry run: <path under analysis/, seed, simulated error rates>

## Sample size & stopping
- N (fixed): <...> ; Power: <...> at alpha <...> for effect <...>
- No optional stopping. No peeking-and-extending.

## Multiplicity
- Number of confirmatory tests: <...>
- Correction: <e.g., Bonferroni / pre-specified primary only>

## Secondary & exploratory (labeled)
- <listed; reported separately, never as confirmatory>

## Deviation ledger
- Kept in: docs/science-superpowers/deviations/<this file's name>. Rows record date and time, the registered item, what changed, why, and whether outcomes had been seen.
- A deviation made after outcomes were seen renders the affected analysis exploratory.
```

## Why Order Matters

**"I'll just look at the data first, then write the prediction"**

A prediction written after seeing the result always "fits." That is HARKing — Hypothesizing After Results are Known. It feels like insight; it is circular. The data cannot test a hypothesis it generated.

**"I'll try a few specifications and report the one that works"**

That is p-hacking / the garden of forking paths. With enough analytic choices, a "significant" result is almost guaranteed by chance. Pre-specifying the one analysis removes the forking.

**"I'll keep collecting until it's significant"**

Optional stopping inflates false positives dramatically. Fix N in advance, or use a pre-specified sequential design with proper corrections.

**"Re-deriving the analysis with TDD-style discipline is wasteful, I already saw the answer"**

Sunk cost. The peeked analysis is exploratory — that's not waste, it's a lead. The cost of relabeling it "confirmatory" is a result you cannot trust and a finding that won't replicate.

**"Pre-registration is dogmatic; pragmatism means adapting to what the data shows"**

Pre-registration IS pragmatic: it is the difference between a finding that replicates and one that evaporates. Adapting to what the data shows is exactly the bias it prevents. Adapt in the *next* study, with a *new* pre-registration.

## Common Rationalizations

| Excuse | Reality |
|--------|---------|
| "Too simple to pre-register" | Simple analyses have forking paths too. Locking takes minutes. |
| "I'll register after a quick look" | A look makes it exploratory. The look is the violation. |
| "This covariate obviously belongs" | Add it to the registration *before* seeing the result, or it's a researcher degree of freedom. |
| "The cutoff that works is the right one" | Choosing a cutoff by its result is p-hacking. Fix it first. |
| "It would have been my prediction anyway" | Then writing it down first cost nothing. You didn't, so it's exploratory. |
| "Just one more specification" | One more fork. Pre-specify the primary; label the rest exploratory. |
| "Deleting the peeked analysis is wasteful" | Don't delete it — relabel it exploratory. Don't promote it to confirmatory. |
| "Stopping early since it's already significant" | Optional stopping inflates false positives. Honor the fixed N. |
| "I'll freeze now and find out later if it runs" | A registration over unrunnable configurations is rework. Measure feasibility first. |
| "Running the benchmark first would contaminate my prediction" | A validation benchmark is not the confirmatory test. Run it; an informed prediction beats a falsified one. |

## Red Flags - STOP and Re-frame

- Looking at the outcome distribution / the relationship before the registration is frozen
- Choosing the test, covariates, exclusions, or cutoff after seeing results
- Adding analyses because the first wasn't significant
- Extending the sample because p was "almost there"
- Reporting an unregistered result as confirmatory
- "It's about the spirit, this peek doesn't really count"
- "This is different because..."

**All of these mean: that analysis is exploratory. Pre-register a fresh confirmatory test on unused data.**

## Sources for the Methods Above

- Lakens D, Scheel AM, Isager PM. Equivalence testing for psychological research: a tutorial. *Advances in Methods and Practices in Psychological Science* 2018;1(2):259-269.
- Van den Akker OR, Weston S, Campbell L, et al. Preregistration of secondary data analysis: a template and tutorial. *Meta-Psychology* 2021;5.
- Hulley SB, Cummings SR, Browner WS, Grady DG, Newman TB. *Designing Clinical Research*. Lippincott Williams & Wilkins.
- Adda J, Decker C, Ottaviani M. P-hacking in clinical trials and how incentives shape the distribution of results across phases. *PNAS* 2020;117(24):13386-13392 (the hold-out freshness point).

## Statistical Fallacies Reference

When specifying the analysis and decision rules, read @statistical-fallacies.md to avoid the traps pre-registration is designed to prevent: p-hacking, HARKing, the garden of forking paths, optional stopping, multiple comparisons, data leakage, overfitting, and p-value misinterpretation.

## Verification Checklist

Before executing:

- [ ] Hypotheses written, with a directional H1 where justified
- [ ] The primary analysis fully specified (model, variables, transforms, exclusions, covariates)
- [ ] A disconfirming result is stated explicitly (it is falsifiable)
- [ ] The decision rule is exact and result-independent
- [ ] Sample size fixed; no optional stopping
- [ ] Multiplicity handled
- [ ] Exploratory analyses listed and labeled
- [ ] Intent, prior data exposure and QC criteria written; none left blank
- [ ] SESOI stated with its reason; supported, falsified and inconclusive each defined; equivalence test named
- [ ] Analysis code run on simulated data and the error rates checked, before the freeze
- [ ] Registry chosen (or "local freeze only" stated); the report will not say "preregistered" without a record
- [ ] Deviation ledger created outside the preregistrations folder
- [ ] Pre-registration frozen with `prereg.sh freeze` (or an equivalent lone first commit) BEFORE any outcome was observed
- [ ] `prereg.sh audit` passes — and it is re-run before any confirmatory claim is reported

Can't check all boxes? You're not ready for a confirmatory claim.

## The Bottom Line

```
Confirmatory claim → prediction was registered and frozen first
Otherwise → it's exploratory, label it so
```

No exceptions without your human partner's permission.

## Handoff

Once frozen, set up the workspace and execute: use `executing-analysis`. It invokes `setting-up-reproducible-analysis` first.

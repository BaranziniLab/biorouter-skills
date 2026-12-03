---
name: causal-identification-gates
description: Gate a causal design before estimation or interpretation. Walks the design (randomized trial, observational adjustment, IV, RDD, DiD, staggered adoption, synthetic control, interrupted time series, matching, shift-share, DML, survival) through ordered checks with an early stop, records each answer as pass, caveat or fail, and says what causal wording the evidence allows. Use when someone asks whether a design supports causal language, what could go wrong in a causal analysis, or which biases and assumptions apply.
user-invocable: true
license: Apache-2.0 AND MIT
metadata:
  version: "1.2.0"
  origin: "adapted"
  credit: "Adapted from everyday-causal-skills by Robson Tigre (MIT) and 4 more."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Causal Identification Gates

Use this skill before fitting or interpreting a causal model, and when someone asks whether a design
supports causal language. The deliverable is a design gate: pass, caveated pass, or fail with the
remediation, and the wording the evidence allows. It decides whether the design can bear a causal
claim. It does not fit the model, measure how fragile the estimate is, or write the study protocol.

## How a gate runs

1. **Ask before recommending.** Get the estimand in one sentence, who or what is treated and when,
   what the comparison group is, and why the treatment varies. If the person already described a design,
   say what you think it is at once, then ask the one question that decides between the credible designs.
   Explain why each question matters.
2. **Pick the design or designs** from `references/design-checklists.md`. Name the credible alternatives
   and the observable feature that separates them (a threshold, panel timing, an instrument, random
   assignment).
3. **Run the phases in order and stop early.** Phase 1: the claim is well posed. Phase 2: the core
   assumption of the design. Phase 3: diagnostics and robustness. A failed phase 2 item ends the
   review: list it as the required remediation instead of running diagnostics on a broken design.
4. **Record each answer** with `scripts/gate_record.py` (below), with one line of evidence per item.
5. **Check the untestable assumptions with the person** using the protocol in `references/assumptions.md`.
   Do not enter a pass on silence.
6. **Hand over** the verdict, the allowed wording, and where the work goes next.

## The universal gate

Before any causal language:

- Estimand: ATE, ATT, LATE, hazard ratio, risk difference, odds ratio, direct or mediated effect, CATE.
- Source of variation in the treatment or exposure.
- Timing: exposure before outcome, covariates before exposure, no post-treatment controls unless
  the estimand is a controlled direct effect.
- Comparison group, with overlap (positivity).
- Unit of inference and clustering.
- Identifying assumptions written down, marked testable or untestable.

## Which design

| Situation | Design id | Core question |
|---|---|---|
| Random assignment | `rct` | Does the analysis follow the assignment? |
| Treatment observed, adjustment for confounders | `observational` | Is the adjustment set justified, and is anything unmeasured left? |
| Instrument for an endogenous exposure | `iv` | Why does it affect the outcome only through the exposure, and is it strong enough for valid inference? |
| One treatment date, comparison group | `did` | What makes the paths parallel without treatment? |
| Units treated at different dates | `staggered_did` | Are already-treated units kept out of the comparison? |
| Threshold on a score | `rdd` | Can anyone steer the score across the cutoff? |
| One treated unit, many donors | `scm` | Is the pre-period fit close and the donor pool clean? |
| One series, known intervention date | `its` | What else happened then? |
| Matching or weighting on observables | `matching` | What does it leave unmeasured? |
| Shocks times exposure shares | `shift_share` | Are the shares or the shocks exogenous? |
| Machine-learning nuisance models | `dml` | Is there an identification argument before the learner? |
| Time to event | `survival` | Is time zero aligned, and is censoring uninformative? |

A study can use several designs. Check the primary one completely before the next.

## Recording the gate

`scripts/gate_record.py` stores the answers as `pass`, `caveat` or `fail` with a one-line note, and
returns the verdict. It lists only the designs and items pinned inside it and refuses anything else, it
runs no program and opens no network connection, and it reads and writes only the one `.json` file you
name.

```bash
python3 scripts/gate_record.py designs
python3 scripts/gate_record.py items iv observational
python3 scripts/gate_record.py init gate.json --design iv
python3 scripts/gate_record.py record gate.json iv_exclusion caveat --note "rainfall may reach yield through pests"
python3 scripts/gate_record.py summary gate.json
```

Verdicts: `fail` (an item failed; phase 3 items are then not evaluated), `incomplete` (nothing failed
but items are open: no causal wording yet), `caveated pass` (state each caveat beside the claim) and
`pass`. A pass means the item was checked and not refuted. It never proves an untestable assumption.
Run the script's tests from the skill folder with `python3 -I -m unittest discover -s tests`.

## Red flags that fail the gate

- A post-treatment variable is adjusted for and no direct effect is the estimand.
- Staggered treatment with plain two-way fixed effects as the only estimator, which uses
  already-treated units as controls.
- An instrument defended only by a first-stage F statistic, or by "F above 10". The rule is not that.
- Parallel trends defended only by a non-significant pre-trend test.
- A high-order global polynomial as the main regression discontinuity estimate.
- Matching or weighting reported with no balance table and no overlap check.
- A machine-learning model of the outcome that never defines the causal contrast.
- Time zero that differs between arms, or exposure defined by something after the start of follow-up.

## Routes: where each question goes

| If the work is | Go to |
|---|---|
| Comparing treatments in health records or registries as an observational study | `target-trial-emulation` |
| Mendelian randomisation, mediation, genetic instruments | `causal-genomics` |
| Estimators, standard errors, software for a named design | `econometrics-toolkit` |
| Effect heterogeneity, forests, policy learning | `causal-heterogeneity-policy-learning` |
| How far an assumption can be wrong, E-values, placebo and specification curves | `robustness-and-sensitivity-analysis` |
| Randomised trial analysis and protocols | `clinical-biostatistics` |

## Output format

Return:

1. `Design`: chosen design or designs and why.
2. `Estimand`: the exact causal quantity.
3. `Gate`: pass, caveated pass, incomplete or fail, with the item list from the script.
4. `Required diagnostics`: concrete checks still to run, in phase order.
5. `Allowed language`: causal, causal with stated caveats, associational, or descriptive.
6. `Next action`: one command, model, plot or data check, and the skill it goes to.

## References

- `references/design-checklists.md`: each design in phase order, with what counts as a failure.
- `references/biases.md`: immortal time, prevalent user, confounding by indication, collider and
  index-event bias, M-bias, the Table 2 fallacy, post-treatment selection, and the design fix for each.
- `references/assumptions.md`: functional form, support, monotonicity, point and set identification,
  the checkpoint protocol for untestable assumptions, what a refutation result means, triangulation and
  falsification tests.
- `references/dag-in-code.md`: causal graphs in dagitty and DoWhy, and what never to put in them.

## Privacy

This skill never needs record-level data. Work from the design description, the data dictionary and
summary diagnostics. If the study uses identifiable data, keep the records where they are and bring back
only counts and test results that follow the site's small-cell rules.

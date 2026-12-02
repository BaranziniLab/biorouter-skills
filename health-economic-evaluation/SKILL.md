---
name: health-economic-evaluation
description: "Plan, build, check and report health economic evaluations: cost-effectiveness, cost-utility and budget-impact analyses built as decision trees, Markov cohort models, microsimulation or discrete-event models, with deterministic and probabilistic sensitivity analysis, cost-effectiveness plane, acceptability curves, net monetary benefit, value of information (EVPI, EVPPI), validation and CHEERS 2022 reporting. Use when asked for an ICER, QALYs, a cost-effectiveness model, a PSA, a CEAC, a health technology assessment, or a CHEERS checklist. Research use only, never a coverage or treatment decision."
license: Apache-2.0
user-invocable: true
metadata:
  version: "1.0.0"
  origin: "ideas-derived"
  credit: "Made by the Baranzini Lab (Wanjun Gu, UCSF), with ideas from medsci-skills (Aperivue)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Health Economic Evaluation

This skill takes a choice between options (adopt, reimburse or treat) and walks it from the
decision problem to a reported, checked analysis. The ratio at the end is simple arithmetic. What
decides whether an evaluation can be trusted is everything before it: the perspective, the
comparators, the model structure, where each input came from, and how uncertainty was carried
through. So the work here is mostly the model, the inputs and the sensitivity suite.

It is for research and planning. It does not decide coverage or care for a person, and every number
in an example here is invented.

## Ground rules

- **Every input has a source or is labelled an assumption.** Never invent a probability, cost,
  utility or effect size to make a model run. When a value is missing, say so, mark it as an
  assumption, give a plausible range and test it in the sensitivity analysis.
- **Patient-level data stay on the person's machine.** Work from summary inputs, or run code
  locally on the data. Do not paste identifiable records into the chat.
- **State the question before the model.** Write the decision problem first (see the guide below).
  A model built before the question is usually rebuilt.
- **Two models of one problem disagree for a reason.** When a second tool gives a different answer,
  find the cause before choosing one.
- **A point ICER alone is not a conclusion.** Report net benefit or the acceptability curve at the
  threshold that applies, with the uncertainty, and say what the threshold is.

## Choose the path

| Question | Where to go |
| --- | --- |
| What exactly is being decided, for whom, from whose point of view, over what horizon | `references/decision-problem.md` |
| Which model type fits, and how to lay it out | `references/model-choice.md` |
| Where transition probabilities, costs and utilities come from, and how to convert them | `references/inputs.md` |
| One-way, scenario and probabilistic analysis, the plane, CEAC, net benefit, the efficient frontier | `references/uncertainty-analysis.md` |
| Is more research worth its cost (EVPI, EVPPI, EVSI) | `references/value-of-information.md` |
| Does the model work, and is it believable | `references/validation.md` |
| Writing it up, and the 28 CHEERS 2022 items | `references/reporting-cheers-2022.md` |
| Which R or Python tool to use, and what to install | `references/tools.md` |
| Trial-based costs and outcomes, budget impact, cost-benefit and cost-minimisation | `references/other-designs.md` |

## Core quantities

- **Incremental cost** (change in cost) and **incremental effect** (change in QALYs or natural
  units) when a new option is set against the alternative. The **ICER** is their ratio.
- With three or more options, sort by cost, drop strategies that are dominated (costlier and less
  effective) or extendedly dominated, then compute ICERs step by step along the efficient frontier.
- **Net monetary benefit** for a given value per QALY, lambda, is lambda times effect minus
  cost. **Net health benefit** is effect minus cost divided by lambda. Net benefit is linear and
  has no quadrant ambiguity, so it is the right scale for probabilistic summaries, regression and
  value-of-information work.
- A **QALY** is time spent in a health state multiplied by that state's preference-based utility,
  where dead is 0 and full health is 1, from a named instrument and a stated value set for the
  relevant country.
- A negative ICER is not a number to report. The sign of the ratio does not say whether the option
  is cheaper and better or costlier and worse. Say which quadrant the result is in.

## The working loop

1. Write the decision problem and the reference case choices (perspective, horizon, discount rate,
   comparators, outcome). Record each choice and why.
2. Pick the model type and draw the structure (states, events, transitions) before any code.
3. Build the input table: value, distribution, source and quality, for every parameter.
4. Build the model with the checks in `references/validation.md` in place from the start (rows sum
   to one, extreme-value tests, a hand calculation of one cycle).
5. Run the base case, then deterministic analysis to find the drivers, then scenarios for
   structural choices.
6. Run the probabilistic analysis. Check convergence of the mean net benefit, then report the plane
   and the CEAC.
7. If the decision is close, estimate value of information to see whether more evidence is worth
   getting.
8. Validate and report to CHEERS 2022. Share code and the input table so others can rerun it.

## Bundled script and example

`scripts/markov_cohort_psa.py` is a standard-library Python template for a three-state cohort
model (Well, Sick, Dead) with discounting, half-cycle correction, one-way analysis, probabilistic
analysis, the CEAC and EVPI. `assets/example_model.json` holds invented inputs for it.
All state costs (including `cost_drug_per_year`) and utilities are annual values: the script
multiplies each by the cycle length in years, so changing the cycle length does not change the
yearly price. A one-off cost such as `cost_treatment_start` is added once. To use a per-cycle price,
multiply it by cycles per year first.

```
python3 -I scripts/markov_cohort_psa.py selftest
python3 -I scripts/markov_cohort_psa.py run assets/example_model.json
python3 -I scripts/markov_cohort_psa.py dsa assets/example_model.json
python3 -I scripts/markov_cohort_psa.py psa assets/example_model.json --draws 2000 --seed 7
```

Treat it as a teaching template and a cross-check, not as a validated model for a real decision.
Copy it, change the states and parameters, and keep `selftest` passing. It needs no extra packages
and makes no network calls.

## Existing packages

`heemod`, `hesim` and `dampack` are R packages published under the GNU General Public License. This
skill names them and shows how to use them as tools the person installs. It does not copy or
bundle their code, and the guidance here is written fresh. See `references/tools.md`.

## Related skills

- `simulation-optimization` builds discrete-event simulations of queues and resources with SimPy
  and does multi-objective optimisation. Use it for a clinic or laboratory throughput model. Use
  this skill when the model's output is cost and health outcome for a decision.
- `clinical-biostatistics` covers trial statistics, survival analysis, effect measures and sample
  size. Use it to estimate a treatment effect or fit a survival curve that becomes an input here.
- `mathematical-modelling` (planned) covers multi-criteria decision analysis and general modelling.
  This skill is for cost and QALY models with probabilistic and value-of-information analysis.
- `econometrics-toolkit` covers regression-based causal and panel estimation. Use it for effect
  estimates from observational data. Use this skill to turn effects into a decision model.
- `claim-evidence-integrity` can check that each reported number traces to a source.

## Provenance

Made by the Baranzini Lab (Wanjun Gu, UCSF). The methods taught are from the published literature
named in the references files, and each is credited there.

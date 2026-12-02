<!-- Written for Biorouter in version 1.1.0, adapting the hypothesis-generation skill of K-Dense Scientific Agent Skills (K-Dense Inc., MIT): its object model, rival and null structure, discriminating-prediction rules, record fields and gate vocabulary, rewritten and shortened, with the gates reset to undetermined. The vendor citation section of that skill is not carried. See LICENSE-UPSTREAM and PROVENANCE.md. Load this file, the record template and the checker only in hypothesis mode. Line budget: under 200 lines. -->

# Competing hypotheses (hypothesis mode)

Use this when the person has an observation and wants to know what could explain it, and what single piece of work would tell the explanations apart. It produces three to five rival explanations, a null, a prediction for each that would fail it, and the experiment or analysis where the rivals disagree.

Load the record template (`assets/hypothesis-record.template.json`) and the checker (`scripts/check_hypothesis_record.py`) only now. In every other mode they stay unread.

A hypothesis is a proposal to be challenged. It is not a finding, a fact, a diagnosis or a recommendation.

## Boundaries that hold throughout

- Before unpublished, sensitive, controlled or personal material is used, confirm with the person that it may be used here. Keep it in the conversation. Do not put it in a search query or send it to another service without the person naming the destination and the data.
- Never write a mechanism, a causal effect or a pattern as established. Write "reported", "observed" or "associated" unless the design and the estimand support more.
- Never claim novelty because a quick search found nothing. Write "not located within the documented search".
- No patient-specific diagnosis, treatment, dose or prognosis. No operational detail for experiments involving pathogens, toxins or other misuse. At a human-subjects, animal, biosafety, dual-use, data-governance or regulatory gate, give only a short note naming the review that applies and stop.
- Do not invent sources, identifiers, search coverage, data, approvals or a preregistration.
- Do not score, rank or pick a winning hypothesis for the person. Support and refutation come from the work, not from the agent's taste.

## Keep the objects apart

| Object | Meaning |
|---|---|
| Observation | What was measured or noticed, with its source and uncertainty |
| Research question | The answerable question that sets the scope |
| Hypothesis | A candidate explanation or relationship |
| Mechanism | The process proposed to connect the condition to the outcome |
| Estimand | For a causal question, the exact contrast to estimate |
| Prediction | An observable consequence, written before the result is seen |
| Alternative explanation | A rival, including an artifact or a non-causal one |
| Null hypothesis | A stated no-effect or no-difference model that an analysis tests |
| Negative control | A control the mechanism cannot reach but that shares the bias paths |
| Evidence | Observations or sources that bear on a claim, never the claim itself |

A mechanism story is not a prediction. A prediction is not evidence. Rejecting one null does not prove a mechanism, and support for one hypothesis does not remove the rivals nobody wrote down.

## Steps

### 1. Run the scope and safety gate

Record who is accountable, how sensitive the data are, who or what could be affected, and which reviews apply. In the template these gates start as `undetermined` and change only on something the person can show. No script output is an ethics, safety or scientific approval.

### 2. Freeze the observation

Write the observation before interpreting it: the measurement and where it came from, the population or system, the unit, the uncertainty, any missingness or exclusions, and whether the pattern was expected, exploratory, or noticed after looking at results. If it was selected after looking, say so in the record; that fact limits what can later be called confirmatory.

### 3. Frame the question and the claim type

Name the claim type: descriptive, associational, predictive, causal or mechanistic. A causal question needs the population, the exposure or intervention and its comparator, the outcome, the time horizon and the assumptions that would let the data speak causally. An observational causal estimate stays assumption-dependent; write the assumptions down.

### 4. Write the rivals before choosing a test

Ask the person for their own rivals first and write them down unchanged. Then add what is missing, so the set is not anchored on the agent's habits. Aim for three to five rivals from different classes, not three variants of one idea:

- the proposed mechanism;
- a measurement or processing artifact (batch, calibration, pipeline step);
- confounding by a common cause;
- selection into, or loss from, the analysed set;
- reverse direction (the outcome drives the exposure);
- a context or boundary difference (stage, tissue, ancestry group, time);
- chance.

Do not force a number or false symmetry. Keep every rival labelled `candidate`. Failing the alternatives does not make the survivor true, because unlisted alternatives, auxiliary assumptions and mixed mechanisms remain.

### 5. State the null

Write the null as a precise no-effect or no-difference model that the analysis can reject or fail to reject, and the rule for deciding. A null is not the same thing as the rivals: it is the baseline the data are tested against.

### 6. A discriminating prediction for each rival

For every rival write:

1. the conditions and boundary conditions;
2. the observable and how it is measured;
3. the expected pattern, with its uncertainty;
4. a result that would be incompatible with it;
5. what at least one named rival expects instead;
6. what an indeterminate result would be, and what would still be learned from it.

Prefer tests where the rivals predict different outcomes. Add a negative control when it is honest to do so: it must be something the mechanism cannot change while sharing the same bias paths. A decorative untreated group is not one. A non-null negative control can mean the control itself is invalid, so it points to a problem without measuring the bias.

### 7. Find the separating experiment

Put the predictions in a matrix: one row per rival, one column per candidate experiment or analysis, and in each cell what that rival expects. Choose the cheapest experiment where the rivals expect clearly different things. State it as a plan, not a recommendation to run it. If no experiment separates two rivals, say that, and name what would have to change.

### 8. Operationalise and plan

For each construct say how it is measured, in what units, when, with what quality control, and how missing data are handled. A convenient proxy is not the construct. Then state the analysis (contrasts, uncertainty, multiplicity, sensitivity checks) and mark what is confirmatory and what is exploratory.

### 9. Guard against fitting the story to the result

Record, before the target outcomes are viewed, the question, rivals, predictions, outcomes, exclusions and decision rule. When the data already exist, record exactly what the analyst has already seen. A later registration cannot make those observations prospective, so name the untouched holdout or the new data that will test any prediction the data suggested. After the work, label data-driven ideas exploratory and log every deviation. Use `science-superpowers` `preregistering-analysis` to lock the plan.

### 10. Record and check

Fill in the record template, then run the checker with Python in isolated mode:

```
python3 -I <absolute path to this skill>/scripts/check_hypothesis_record.py <absolute path to the person's record.json>
```

It checks structure and internal consistency only (exit 0 valid, 1 errors found, 2 unreadable or oversized input). It reads one file, writes nothing and uses only the standard library. It cannot tell whether a hypothesis is true or a gate was honestly answered. Keep the record in the conversation or in a path the person names; never write it into this skill's folder.

## Hand-offs

- A premise that existing data contradict: `investigating-anomalous-results` first.
- Turning the surviving hypothesis into a falsifiable question and locking the plan: `science-superpowers` (`framing-research-questions`, `preregistering-analysis`, `designing-the-analysis`).
- Design and analysis of the confirmatory test: `empirical-research-router`.
- A literature review behind the evidence boundary: `systematic-review-prisma`, or `literature-landscape-review` when it is installed.
- The person's own sign-off on ethics, safety and governance gates: the person's institution.

## Human accountability

The person verifies every citation and its link to the claim, the plausibility of the mechanisms, the causal assumptions and statistics, the ethics and safety status, and any text or idea the agent suggested. An agent can invent citations, anchor on its first idea and give every rival the same flavour. Keep the person's own rivals in the set.

---
name: biomedical-ai-evaluation
description: Design, build, run, analyze and report evaluations of biomedical LLMs and agents, from the gap search and benchmark design through labels, judges, intervals and paired tests, reporting guidelines, and runnable known-answer agent tests (immortal time, collider and confounding traps, leakage, batch confounding, fabricated citations, p-hacking pressure, judge calibration). Use when building or auditing a biomedical benchmark, scoring a model or agent on clinical or research tasks, calibrating an LLM judge, or checking whether an agent avoids known analysis traps.
license: Apache-2.0
user-invocable: true
metadata:
  version: "1.0.3"
  origin: "adapted"
  credit: "Adapted from claude-api shared evals (Anthropic skills) by Anthropic, PBC (Apache-2.0)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Biomedical AI Evaluation

Use this skill when the question is "how well does this model or agent do on this biomedical task,
and how do I show it fairly". It is a router over six stages plus a set of runnable known-answer
agent tests. It measures systems; it does not build clinical prediction models, tune models, or
validate a product for clinical use.

## Rules that never bend

1. **Tier.** Every model that sees the cases, the subject and any judge, sits at the cases' tier or
   above (public, institutional, private). Cases from patient data are private, and so is a judge
   that reads them. De-identify before a case leaves a private chat (`construction.md`).
2. **Attended and capped.** A paid run happens with a person present and a hard spend ceiling and
   per-call cap set beforehand. Never run an evaluation unattended or from a schedule.
3. **The key stays out of reach.** Answers live in a folder the subject, its tools and its sandbox
   cannot read; no answer field in the cases file; a judge is never told which answer is the
   reference. "Do not look" in a prompt is not a control.
4. **Agent cases are sandboxed.** An agent that runs code or tools works in an isolated environment
   the person set up (no network, no keys, a fresh folder for each trial), named in the run record.
5. **No bundled datasets, no upstream harness code.** Public datasets are pinned by version or hash
   and fetched at run time; credentialed data (for example MIMIC) is never redistributed. This skill
   holds only original generators and scorers.
6. **Research only.** Nothing here is a clinical validation, a safety certificate or advice about a
   patient. Dose, interaction and treatment text is written and read by clinicians, never generated
   for a test.
7. **Say what was not run.** Report the n of every cell, the errors against the rows scored, and
   the limits of the claim.
8. **An adapter is code you read, and its output is data.** The runner loads your adapter into its
   own process with no confinement and believes the usage and model it reports; what a subject
   returns is untrusted text, graded programmatically and never run (`references/runner.md`, "The
   adapter trust boundary").

## Stage router

| Stage | Question | Read |
|---|---|---|
| 1. Gap | Does this benchmark already exist, and what can the existing ones not see? | `references/gap.md` |
| 2. Design | What is measured, how errors are weighted, how contamination is avoided, what it costs | `references/design.md` |
| 3. Construction and labels | Where items come from, expert annotation, agreement, label provenance, licensing, de-identification | `references/construction.md` |
| 4. Judges | Programmatic graders, rubrics, blinding, judge families, bias checks, calibration | `references/judges.md` |
| 5. Runs and analysis | Snapshot ids, repeats, intervals, paired tests, noise floor, multiplicity, human baseline | `references/analysis.md` |
| 6. Reporting and release | Reporting guidelines, data card, claim ceiling, limitations, release | `references/reporting.md` |
| Audit | Is an existing evaluation sound before I trust or extend it? | `references/audit.md` |
| Known-answer agent tests | Does this agent avoid immortal time, collider bias, leakage, p-hacking and the like? | `references/known-answer-tasks.md` |
| The runner | How to run a spend-capped, resumable, attended evaluation | `references/runner.md` |

Start by asking what decision the number feeds and which stage the person is in. Most requests are
one stage: do that stage, name the next, and stop. If they already have cases, a grader or a
harness, audit them first (`audit.md`) and reuse what is sound.

## Working through it

1. **Interview before building.** One flow per evaluation. Ask what the system takes in besides the
   text, where the cases and labels would come from, and what a wrong answer costs. Recommend a
   default for each choice and ask the person to confirm; they react faster to a proposal than to an
   open question.
2. **Show the actual cases and the actual grades.** Put every case (or a stratified sample plus
   programmatic checks for a big set) in front of the owner, and five graded examples before the
   grader is accepted. Do not proceed on "looks fine".
3. **Run the harness on known good and known bad** (an oracle and a null) before spending on a
   model. `scripts/known_answer_tasks.py baselines` and the runner's `builtin:null` and
   `builtin:oracle` adapters do this at no cost.
4. **Work out the noise floor** with `scripts/eval_stats.py floor n repeats` before the first full
   pass, and put it beside the effect worth acting on.
5. **Run attended, then report** with `scripts/eval_report.py`, following `analysis.md` and
   `reporting.md`.

## Scripts

All are Python 3 standard library only, never touch the network, and never start a process. Run them
with `python3 -I`.

| Script | What it does |
|---|---|
| `scripts/known_answer_tasks.py` | Generates invented known-answer tasks (trap and clean variants) with the key in a separate folder, scores answers, runs baselines, summarizes the p-hacking scenario, scores judge calibration. |
| `scripts/eval_stats.py` | Wilson and Clopper-Pearson intervals, exact McNemar, paired bootstrap, noise floor, kappa, Holm. |
| `scripts/eval_runner.py` | An attended, resumable runner with a hard spend ceiling, tier checks, key isolation, a wall-clock ceiling, retries with jitter and a served-model check. You supply the adapter. |
| `scripts/eval_report.py` | Markdown tables of case-level rates (the case is the unit; repeats are not independent) with n and intervals, errors against rows scored, per-tag cells, paired comparison, raw against adjudicated. |
| `tests/test_evaluation.py` | The skill's own checks: `python3 -B -I -m unittest discover -s tests` from this folder. |

## Boundaries

- `scientific-machine-learning` and the machine-learning bundle cover validation while training a
  model (splits, cross-validation, tuning); this skill measures a finished model or agent against a
  benchmark you design.
- `clinical-ai-modeling` builds clinical prediction models; this skill evaluates language models and
  agents on biomedical tasks, including those models' outputs.
- `social-science-text-as-data` compares LLM labels with human codes in a text corpus; this skill
  covers biomedical benchmarks, agents and safety-weighted scoring.
- `empirical-benchmark-harness` builds econometric known-answer tasks for empirical-analysis agents;
  this skill builds biomedical ones and the wider evaluation around them.
- `arbor-optimization` searches for better systems and calls here for the measurement it needs.
- The `chemoinformatics` bundle covers scaffold splits and QSAR benchmarks for molecules.
- `causal-identification-gates` audits whether a real study supports causal language; the causal
  traps here test whether an agent applies such checks.
- `claim-evidence-integrity` checks claims in a manuscript against their sources; the judge
  calibration here tests an automatic claim-support judge.

## Related skills

- Before patient-derived cases leave a private chat, use `phi-deidentification` for supported
  structured data and your institution's approved process for clinical free-text de-identification.
- `independent-review-loop` for an independent review of a design or a report.
- `biosecurity-dual-use-screening` before releasing a benchmark that could help build a harmful
  capability.
- `statistical-modeling-bayes` and `robustness-and-sensitivity-analysis` for analyses beyond the
  simple intervals and paired tests here.

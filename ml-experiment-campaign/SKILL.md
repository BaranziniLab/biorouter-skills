---
name: ml-experiment-campaign
description: Plan, run and record a computational or machine-learning method-development campaign that may use GPU time. Covers at most two claims plus an anti-claim, a claim map, experiment blocks, milestones M0 to M3, a GPU-hour budget, review before GPU time, consent-first monitoring with machine-checkable stop rules, ablations, sweeps, an experiment log, comparing runs, a contract-first comparison of candidate tools or models, and rules that keep an autonomous run honest about failures. Use when someone wants to turn a method idea into an experiment plan, run baselines and ablations on a cluster or Modal, tune or sweep without fooling themselves, or choose between candidate tools on the same evaluation.
user-invocable: true
license: Apache-2.0 AND MIT
metadata:
  version: "1.0.0"
  origin: "adapted"
  credit: "Adapted from ARIS by wanshuiyin (MIT) and 2 more."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# ML Experiment Campaign

A campaign answers one question: does a new method earn its claim, and how do we know? This skill
covers what to run and in what order, how to keep the run honest, and how to record it so another
person can check it. It does not tell you how to write fast GPU code, how to use a framework, or how
to analyse a confirmatory study.

## Rules that apply every time

1. **At most two claims plus an anti-claim, written before anything runs.** One main claim, at
   most one supporting claim, and the explanation you want to rule out ("the gain comes from more
   parameters", "from a bigger search budget"). Each claim gets the minimum evidence that would
   convince a sceptical reader and what a failure would mean. See `references/plan-and-claims.md`.
2. **Every block declares its evaluation type and the claim that type allows.** A score against the
   dataset's own ground truth supports a performance claim. A score against another model's output
   supports only "agrees with that model". Say which one a block is, in the plan.
3. **A person approves compute before it is spent.** Show the exact command, host, working folder,
   estimated GPU-hours and what it writes. Run it only after a yes to that command. Deploy through
   `ucsf-hpc` on CHPC or through Modal, never through ad hoc remote logins.
4. **No GPU time before the review.** The code is read against the method, the evaluation is read
   against the dataset's ground truth, and the split is checked for leakage first. See
   `references/review-before-gpu-time.md`.
5. **Environment failures go back to the person.** Missing access, authentication, drivers or
   network are not fixed by rewriting a training script. Code failures get two patches, then at
   most two clean rewrites of the agent's own scripts. Then stop and report.
6. **Monitoring is agreed, not assumed.** Stop rules are written down, machine-checkable and
   approved before a long run. Schedules start only on a yes. Nothing is killed outside the agreed
   rules, and never by pattern. See `references/execution-and-monitoring.md`.
7. **Log every attempt.** One ledger line per run: configuration, seed, commit, environment key,
   exact command, result file and verdict. A failed run is a line, not a gap. Cite a number only if
   it is in a result file. See `references/records-and-reports.md`.
8. **A failure is never a result.** Never turn a retry limit into a number, a lenient repair into an
   accepted plan, or a failed summary into a success sentence. See `references/harness-lessons.md`.
9. **Negative and null results are recorded and reported.** A component that changes nothing is a
   finding. A gap smaller than the seed spread is a null, not a win.
10. **Tuning uses held-out data.** Hyperparameters, thresholds and stopping points are chosen on a
    tuning split. The test set is read once per final configuration.
11. **Secrets stay out of commands, logs and scripts.** No key or token on a command line, no
    `StrictHostKeyChecking=no`, no `git add -A` followed by a push of a results folder. Data that
    must stay inside the institution runs only on compute the person has confirmed is approved for it.

## The campaign in order

| Step | What happens | Read |
|---|---|---|
| 1. Frame | Name the claims, the anti-claim and the minimum evidence. | `references/plan-and-claims.md` |
| 2. Plan | Blocks, must-run versus nice-to-have, milestones M0 to M3, GPU-hour budget. Check it with `scripts/plan_check.py`. | same |
| 3. Review | A reviewer reads code, evaluation and split before any GPU time. | `references/review-before-gpu-time.md` |
| 4. Run | M0 sanity, M1 baseline reproduction within a stated tolerance, M2 main run, M3 ablations. | `references/execution-and-monitoring.md` |
| 5. Ablate and sweep | A predicted outcome per ablation, matched budgets, seeds, a baseline-first sweep. | `references/ablations-and-sweeps.md` |
| 6. Record | Ledger, findings log, results as JSON or CSV. | `references/records-and-reports.md` |
| 7. Compare | Paired comparison with seed spread, intervals and multiplicity. `scripts/compare_runs.py`. | same |
| 8. Report | A decision-oriented report that includes the negative results. | same |

Two sections are separate because they come up on their own:

- Choosing between candidate tools or models on the same evaluation:
  `references/tool-selection-comparison.md`.
- Evaluating a model that is fine-tuned in stages: `references/sequential-finetuning-evaluation.md`.

## Scripts (standard library only, tested on invented data)

Run from the skill folder. Each prints JSON or a short report and exits 2 on invalid input.

```bash
python3 -I scripts/plan_check.py examples/plan.json
python3 -I scripts/campaign_ledger.py validate examples/runs.jsonl
python3 -I scripts/campaign_ledger.py summary examples/runs.jsonl
python3 -I scripts/compare_runs.py examples/scores.csv --a baseline --b method --b method-no-gate --higher-is-better
python3 -I scripts/stop_rules.py examples/stop-rules.json examples/progress.jsonl
python3 -I scripts/sequential_metrics.py examples/accuracy-matrix.json
python3 -I scripts/record_run.py --output /path/to/new-run-folder --timeout 60 -- python3 -c "print('hello')"
python3 -I -m unittest discover -s tests
```

`stop_rules.py` only reads: it reports "continue", "stop and ask" or "unchecked" and never stops
anything. Its example triggers the plateau rule, so it exits 3; exit 0 means continue; exit 4 means
a rule found no data for its field (check the spelling), which is not a pass.
`record_run.py` runs a command the person has already approved; it is not a sandbox.

## Where this skill stops

| Question | Goes to |
|---|---|
| Frameworks, leakage-safe splits and evaluation mechanics for scientific ML | `scientific-machine-learning` |
| Confirmatory gates, pre-registration, red-team review | `science-superpowers` |
| Evaluator-driven branch-and-prune search over a research artifact | `arbor-optimization` |
| Making GPU code fast and checking it against a CPU baseline | `gpu-compute-optimization` |
| CHPC hosts, partitions and job templates | `ucsf-hpc` |
| Power analysis and sample size for omics studies | `experimental-design` |
| How fragile one estimate is to its assumptions | `robustness-and-sensitivity-analysis` |
| Checking a claim before it is written down | `verifying-results-before-claiming` and `claim-evidence-integrity` |
| Whether a finished package reruns | `replication-package-audit` |
| Comparison figures | `python-visualization` |

## Sources and credit

The plan structure, the integrity rules and the review-before-compute idea are adapted from MIT
licensed skills; the results-report structure and the tool comparison contract from two more. Method
ideas from three other projects were rewritten in original words. See `PROVENANCE.md` and
`LICENSE-UPSTREAM`.

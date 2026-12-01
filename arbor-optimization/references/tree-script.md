# The tree script

`scripts/arbor_tree.py` keeps the search state and enforces the gates. It uses only the Python standard library, makes no network call and starts no process. It records what you tell it and refuses what the rules forbid. It does not run evaluators, create worktrees or touch git, and it cannot tell who typed a reply or whether a score is genuine.

Run it as `python3 -I <skill folder>/scripts/arbor_tree.py --run-dir <run folder> <command>`. Keep the run folder outside the repository: `init` refuses a folder inside a git work tree, because the state quotes hypotheses and results that may be sensitive and must never be committed or shown to executors. Files are written with mode 0600.

## Text goes in files

Every command that records text or numbers reads one JSON object from `--from-file <path>`, or from standard input with `--from-file -`. Never write executor, model, dataset or web text on a command line, even inside quotes: a shell expands `$(...)` and backticks there. Write the JSON file with the file-writing tool, then pass its path. Node ids must look like `n12`. Commits must be full hash values (40 or 64 hex characters), never branch names.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | Done |
| 1 | Invalid input or state |
| 2 | Refused by a limit or a gate |
| 3 | The person must answer first (check-in or checkpoint open) |
| 4 | The approved evaluator or a protected path changed: stop and ask again |

## Setup commands

`init --from-file spec.json` creates the run. The spec:

```json
{
  "objective": "Raise macro F1 of the triage classifier",
  "metric_direction": "max",
  "material": "/path/to/project",
  "dev_eval": {"command": "python3 eval/score.py --split dev", "label": "dev"},
  "test_eval": {"command": "python3 eval/score.py --split test", "label": "held-out"},
  "protected_paths": ["eval", "splits.json"],
  "branching": 3, "max_depth": 2,
  "limits": {"max_cycles": 12, "max_wall_hours": 8, "max_spend": 25, "spend_unit": "USD"},
  "check_in_every": 4,
  "min_gain": 0.5
}
```

Give `test_eval: null` when no held-out evaluator exists; the run is then development-only and `merge` refuses. With `max_spend: null`, add `limits.no_spend_reason`. The commands are stored as text and never run by the script.

`approve --from-file approval.json` records the person's approval after they have read the commands and the outbound-call list. It hashes the command text and the contents of every protected path.

```json
{"approved_by_person": true, "outbound_calls_reviewed": [],
 "dev_command": "python3 eval/score.py --split dev",
 "test_command": "python3 eval/score.py --split test"}
```

`noise --from-file noise.json` takes at least three scores from repeated runs of the unchanged baseline, plus an optional ceiling and the smallest gain worth acting on. It records the noise floor as 2.77 times the sample standard deviation, which two single runs of one unchanged artifact exceed about one time in twenty, and warns when the floor exceeds the headroom or the smallest worthwhile gain.

`baseline --from-file baseline.json` records the baseline gate score and the commit hash once. It needs an approved, unchanged evaluator and a noise floor.

## Every cycle

- `cycle` counts a cycle and refuses at the cycle, time or spend limit. At the agreed interval it opens a check-in and exits 3.
- `check-evaluator` before every evaluator run, by you or an executor: exit 4 means a command or protected path differs from the approval. Stop and ask the person.
- `check-changes --from-file changes.json` with `{"commit": "<hash>", "changed_paths": [...]}`, from `git diff --name-only <baseline> <candidate>`. A protected path exits 4. Files that decide what code runs (CI, hooks, build and dependency files) are listed for the person to review at promotion.
- `observe` prints the coordinator view. Numeric gate scores are hidden; `observe --show-gate-scores` is for the final report.
- `executor-view --node n3` prints what one executor may see: the hypothesis, prior insights labelled as evidence, the development command and the protected paths. It carries no held-out command, score or path.
- `add-node --parent n1 --from-file h.json` with `{"hypothesis": "..."}`. Branching and depth are hard limits.
- `set-status --node n3 --status running` before dispatch.
- `set-evidence --node n3 --from-file e.json` with `{"dev_score": 71.2, "result": "...", "commit": "<hash>", "branch": "arbor/n3", "insight": "..."}`; `dev_score` is null for an execution failure.
- `propagate --node n3 --from-file p.json` with `{"insight": "...", "to_root": true}`. Write the lesson in your own words.
- `prune --node n3 --from-file r.json` with `{"reason": "..."}`.
- `spend --from-file s.json` with `{"amount": 1.8}`; exit 2 means the spend limit is reached.

## Gates, review and ending

- `merge --node n3 --from-file g.json` with `{"test_score": 73.4, "commit": "<hash>"}`. The commit must equal the one on the node. The evaluator is re-checked first. The candidate passes only if it beats the best gate score by more than the margin, the larger of the noise floor and `min_gain`. Each call counts as a gate query.
- `verify-promotion --from-file c.json` with `{"commit": "<hash>"}` confirms the commit equals the best before the person promotes it.
- `review --node n3 --from-file v.json` records a review of the node's commit:

```json
{"reviewer": "model", "model_family": "other-family", "same_family_as_producer": false,
 "session_id": "abc", "commit": "<hash>", "verdict": "no_material_defect",
 "residual_risks": ["gate set has 40 cases"], "raw_response_path": "reviews/n3.md"}
```

`reviewer` is `person`, `subagent` or `model`. A review counts as independent when the person wrote it or `same_family_as_producer` is false.
- `final-assess --from-file f.json`, once: `{"score": 72.9, "commit": "<hash>", "untouched": true}` or `{"declared_unavailable": true, "reason": "..."}`.
- `checkpoint --kind pivot|conclude|budget_change|check_in --from-file c.json` with `{"summary": "..."}` opens a checkpoint. Work stops with exit 3 until `resolve --from-file r.json` records `{"decision": "continue"|"stop"|"change", "person_reply": "the person's words"}`. For a budget change add `"limits": {"max_cycles": 20}`. For a conclusion the person accepts on a same-family review add `"provisional_review_accepted": true`.
- `conclude` needs a resolved conclude checkpoint with decision stop, a final assessment record and an independent review of the best commit with no material defect (or the person's recorded agreement to a same-family one). After it, the run accepts no more work.
- `status` prints the tree. `validate` checks ids, parents (including loops), finite scores, full commit hashes and the approved evaluator.

## Tests

`python3 -I scripts/test_arbor_tree.py` runs the script's tests on invented data. They cover the evaluator hash and protected paths, the margin gate, limits and checkpoints, the review rule, text kept literal, and validation.

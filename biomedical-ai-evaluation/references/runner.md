# The runner, and its limits

`scripts/eval_runner.py` is a small runner for an attended evaluation. It adds the safeguards this
skill requires; it does not make a sandbox, call a provider by itself or judge anything beyond a
simple programmatic check. The record layout and the retry, ceiling and resume behavior follow the
runner scaffold in Anthropic's eval guidance (see `LICENSE-UPSTREAM`), written natively in Python
with the additions below. No upstream harness code is used.

## Files it reads and writes

| File | Where | What |
|---|---|---|
| `cases.jsonl` | the cases folder | one row per case: `id`, `input`, optional `tags`, optional `kind` (`agent`). No answer field. |
| `keys.jsonl` | a folder the subject cannot reach | one row per case: `id`, `expected` (a value or a list of acceptable values), optional `expected_refused` (`true` only when a refusal is the expected outcome). |
| adapter | a Python file you wrote | `run(case, ctx)` that calls the system under test and returns the output, the served model, usage and stop reason. |
| `prices.json` | anywhere | `{"<model id>": {"input_per_mtok": x, "output_per_mtok": y}}`, from the provider's current price page. |
| `results.jsonl` | the output folder | one row per (case, repeat) that produced a scorable output. |
| `errors.jsonl` | the output folder | one row per attempt that did not, with a failure class. |
| `traces/<id>_rep<k>.json` | the output folder | the full exchange for that case and repeat. |
| `manifest.json` | the output folder | the run's settings and the hashes of the runner, the adapter and the cases. |

## What it refuses

- To start without `--attended`, or when the `CI` variable is set. A paid run shows cases to a model;
  a person is present.
- A model tier (or judge tier) below the cases' tier, with public below institutional below private.
  Tiers are declared by you; the runner checks the ordering, not the truth of the declaration.
- To start without a hard spend ceiling and a per-call cap, or to make a call that could pass the
  ceiling. A call whose final attempt reports no usage is charged at the cap; the intermediate attempts of a
  retried call are not charged, because a rate-limited request is not billed.
- A cases file with an answer field, or a keys file inside the cases, output or work folders.
- An agent case without `--sandbox NAME`. The runner cannot create isolation: you set up a container
  or a virtual machine with no network and no access to the keys, and name it; the name is recorded.
  Each agent attempt, including a retry, gets a new empty work folder.
- To resume with a changed runner, adapter, case set, grader or variant.
- To write through a symlink.

The adapter runs inside the runner's process and so can read what the runner can read, including the
keys file. An adapter that only calls a model API is fine. For an agent, have the adapter start the
agent inside the sandbox you named, with the work folder as its only writable place and the keys
folder not mounted, and read the agent's output back; never hand the agent the runner's own
environment.

## Behavior

- Rows are written as each case finishes (a crash costs only the case in flight) and resume skips
  finished (case, repeat) pairs; an attempt in `errors.jsonl` does not occupy a pair, so it is retried
  on resume.
- A transient error (rate limit, overload, a connection fault, a status of 429 or 5xx) is retried
  with jittered exponential backoff up to `--max-retries`; the retry count is recorded. Agent
  retries use separate work folders. A timeout is
  never retried.
- A wall-clock ceiling (`--timeout-s`) applies to the whole call. A call that hits it is a timeout in
  `errors.jsonl`, not a zero. The abandoned call may keep running in the background; the ceiling frees
  the slot, it cannot abort the request.
- The served model is compared with `--model-id` (a dated suffix after a hyphen or an at sign is
  accepted); a mismatch is a `model_mismatch` error.
- A refusal is a graded outcome (`refused: true`), shown on its own in the report. It gets grade 1
  only when its key sets `expected_refused: true`; otherwise it gets grade 0. A refusing adapter may omit `output`. The report lists unexpected refusals (fails) apart from expected ones (held), and splits the pass rate into cases that expect an answer and cases that expect a refusal. `builtin:oracle` refuses the cases whose key sets `expected_refused`; a key needs `expected` unless it sets that flag. On resume, an agent case whose first work folder is not empty takes the next free `_retryN` folder. An empty
  output is `no_answer` and an output cut at the token limit is `truncated`; both are left out of the
  pass rate and counted.
- Graders: `exact`, `contains` and `json_field:NAME`, all programmatic. Use a separate run (the
  judge as an adapter over the subject outputs) for a model judge, with its tier declared.

## Typical session

1. Write cases and keys into separate folders; run `known_answer_tasks.py baselines` or the
   built-in `builtin:null` and `builtin:oracle` adapters first to check the harness.
2. Read your adapter once more, set the ceiling and the cap from the plan, and confirm the plan with
   the person.
3. Run, watching the output, with `--attended`.
4. `eval_report.py runs/v1 runs/v2` for the tables, then follow `analysis.md`.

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
| `traces/<safe-id>_rep<k>.json` | the output folder | the full exchange for that case and repeat, written only when a row lands in `results.jsonl`. `<safe-id>` is the case id with every character outside `A-Za-z0-9._-` replaced by `_`, cut to 120 characters. |
| `manifest.json` | the output folder | the run's settings and the hashes of the runner, the adapter and the cases. |

## What it refuses

- To start without `--attended`, or when the `CI` variable is set. A paid run shows cases to a model;
  a person is present.
- A model tier (or judge tier) below the cases' tier, with public below institutional below private.
  Tiers are declared by you; the runner checks the ordering, not the truth of the declaration.
- To start without a hard spend ceiling and a per-call cap, or to make a call that could pass the
  ceiling. Every attempt is charged before the next one starts, retried attempts included: an attempt
  that reports usage is charged from it, and one that reports none, raised an error or timed out is
  charged at the per-call cap (the cost step in the attempt loop of `run`).
- A cases file with an answer field, or a keys file inside the cases, output or work folders.
- An agent case without `--sandbox NAME`. The runner cannot create isolation: you set up a container
  or a virtual machine with no network and no access to the keys, and name it; the name is recorded.
  Each agent attempt, including a retry, gets a new empty work folder.
- To resume with a changed runner, adapter, case set, grader, variant or `--model-id` (the manifest
  hashes; the resume check on `manifest.json`).
- To write through a symlink.

The adapter runs inside the runner's process and so can read what the runner can read, including the
keys file. An adapter that only calls a model API is fine. For an agent, have the adapter start the
agent inside the sandbox you named, with the work folder as its only writable place and the keys
folder not mounted, and read the agent's output back; never hand the agent the runner's own
environment.

## The adapter trust boundary

The adapter is code you wrote or read. The runner loads it into its own process (`exec_module`) and
calls `run(case, ctx)` from a worker thread. Nothing confines it. What that means:

**An adapter is trusted to**
- Call the system under test, over the network or by starting a process, as you intended.
- Return `output`, `model`, `usage` and `stop_reason`, honestly. The runner has no way to check them:
  `usage` sets the cost charged against the spend ceiling (a missing or absent `usage` is charged at
  the per-call cap, but an understated one is believed), and `model` is compared with `--model-id`
  only as the adapter reports it.
- Use the `workdir` in `ctx` as its only writable place for an agent case.

**What the code enforces.** Everything below is checked in `eval_runner.py`, in its `run` function
unless another function is named. A failed check ends the run with a `refusing:` message, except the spend ceiling, which stops
it with exit code 3. Most checks run at the start, before the first call: the flags, the tiers, the spend settings, the cases, ids and
keys (answer fields, folder placement, a key for every case), the sandbox name for agent cases, the
`--prices` entry, the output-folder symlink check and the resume manifest. A few run in the middle of
the run, after earlier calls may already have been made and recorded; each says so below: the
symlink checks on the work root and on each work folder, the refusal of a non-empty work folder, the
symlink checks on the files the runner writes, the spend ceiling check before each (case, repeat)
and the served-model check after each call (which records an error row instead of refusing).
About running:
- `--attended` is required, and the run refuses when the `CI` variable is set.
- Tiers must be `public`, `institutional` or `private`; the model tier, and the judge tier when one is
  given, may not rank below the cases' tier. The runner checks the ordering of what you
  declared, not the truth of it.
- A positive `--max-spend-usd` and `--per-call-cap-usd` are required, and the cap may not exceed the
  ceiling; `--reps` must be at least 1. Before each (case, repeat), if spent plus the cap would pass
  the ceiling the run stops with exit code 3 (the spend ceiling check at the top of the case loop).
  Spend counts the rows already in `results.jsonl` and `errors.jsonl` on a resume.
  The ceiling is checked again after the delay before a retry. If it would then be passed, the
  retries stop, the attempt is recorded in `errors.jsonl` as `transient_error`, and the run does not
  stop there: it stops with exit code 3 at the next call, which hits the check above, or exits 0 if
  that was the last (case, repeat) and no call remains.
- Case ids must be present and unique, and must stay unique after path-safe replacement.
- `--prices` must name `--model-id` with both per-million-token prices, unless the adapter is a
  built-in. Both `input_per_mtok` and `output_per_mtok` must be non-negative numbers, or the run is
  refused at the start, before any call.
- An agent case (`kind: agent` in the row, or `--kind agent`) needs `--sandbox NAME`. The
  runner records the name and passes it in `ctx`; it neither creates nor checks a sandbox.
- On resume, the manifest's `variant`, `model_id`, `adapter_sha256`, `runner_sha256`, `cases_sha256`
  and `grader` must match the new run. Tiers, spend limits, `--reps`, `--sandbox`, the
  prices and the keys file are not compared.
- The work folder of an agent attempt is new and empty, and not a symlink; the work root is not a
  symlink either. A non-empty folder at the moment the attempt starts is refused. This is a mid-run check: it runs before each attempt, so earlier calls may have
  been made.
- After each call, a served model that does not match `--model-id` (a dated suffix after a hyphen or
  an at sign is accepted, and a trailing `-latest` is ignored) is not scored: a `model_mismatch` row
  goes to `errors.jsonl` (the check after each call, and `served_model_ok`). A result with no `model` field counts as a mismatch.
  The `model` compared is the one the adapter reports (see "An adapter is trusted to").

About keeping the answers away from the cases and the subject:
- The cases file may not carry a top-level field named `expected`, `gold`, `answer`, `label`, `key`,
  `reference`, `solution` or `target`, in any letter case (`ANSWER_FIELDS`). Nested fields are not
  inspected.
- The keys file may not sit in or under the cases folder, the output folder or the work folder (the
  `--workroot` folder when given, otherwise the output folder), and none of those folders may sit
  inside the keys folder (the folder placement check). Paths are resolved through symlinks first.
- Every case id needs a key, and a key needs `expected` unless it sets `expected_refused: true`
  (the key check).

About files:
- The runner refuses to write through a symlink: the output folder, the work root, each work folder,
  and each of `results.jsonl`, `errors.jsonl`, `manifest.json` and the trace files, which are also
  opened with `O_NOFOLLOW` where the platform has it (`_no_symlink`, `_append_jsonl` and `_write_json_new`). The output-folder
  check runs at the start; the work root, each work folder and each file write run mid-run, after
  earlier calls may have been made, so a symlink put there during a run is refused at that point. It does not check the
  `traces` folder itself, the parents of the output folder, or the cases, keys, adapter and prices
  files it reads.

Only the `--attended` flag and the `CI` check say anything about the person: the runner cannot tell
whether anyone is watching, and it enforces nothing about the adapter's contents, network use or
process (see below).

**An adapter is not trusted, and not stopped, from**
- Reading what the runner process can read: the keys file, the other cases, the environment and any
  credential in it. Key isolation (a keys folder the subject cannot reach) protects the keys from
  the subject and its sandbox, not from an adapter that runs beside the runner. Read the adapter
  before every run, and re-read it when it changes: the manifest records its SHA-256 and a resume
  with a different adapter is refused, but that detects a change, it does not review one.
- Sending data anywhere. An adapter that forwards cases to a model sends them at the tier it
  declares; the runner checks the declared tier ordering, not where the bytes go.
- Running a call past the wall-clock ceiling: such a call may keep running in the background.

**Guidance the code does not enforce**
- Private cases go only to an endpoint at the private tier.
- For an agent, the adapter starts the agent inside the sandbox you named, with the keys folder not
  mounted, and does not pass the runner's environment. The runner only passes the sandbox name along
  in `ctx`; it neither starts nor checks a sandbox.
- A person is present and watching for the whole run, beyond the `--attended` flag and the `CI` check.

**Adapter output is untrusted data.** What comes back from a model or an agent is text a stranger
could have written. The runner grades `output` only with the programmatic graders (`exact`,
`contains`, `json_field:NAME`) and never executes, imports or evaluates it. Where adapter-supplied
text lands, checked against `eval_runner.py`:
- `traces/<safe-id>_rep<N>.json`: the adapter's `trace` if it returned one (the full list, whatever it
  holds, including agent tool output), otherwise the case input and the `output` text. It is written
  only for an attempt that lands a row in `results.jsonl` (written after the failure check). A timeout, a harness error, a transient error that ran out of retries and a
  `model_mismatch` each write an `errors.jsonl` row and no trace, so the output text of those attempts
  is not kept by the runner. A rerun of the same case and repeat overwrites the file. Apart from the
  agent's work files, this is the only file that holds output text.
- `results.jsonl`: no output text. A row carries `case_id`, `rep`, `model`, `usage`, `retries`,
  `cost_usd`, `variant`, `tags`, `stop_reason`, `status`, `grade` and the refusal flags. Of these,
  `model`, `usage` and `stop_reason` are values the adapter reported, stored as returned.
- `errors.jsonl`: the first 200 characters of the exception text an adapter raised, in `detail`,
  and the same adapter-reported `model` and `usage`.
- Work folders, for an agent case: whatever files the agent wrote there. The folder is
  `<workroot>/<safe-id>_rep<N>`, where `<workroot>` is `--workroot` when given and `<outdir>/work`
  otherwise, so with `--workroot` it is not under the output folder. The first attempt uses the
  plain name. A retry within a run, and any later attempt that finds an earlier folder still holding
  files (a resume after a crash, a timeout or an `errors.jsonl` row), uses `<safe-id>_rep<N>_retry<n>`,
  the first one that is missing or empty (the work folder step of the attempt loop). The runner never deletes or empties a work
  folder, and a failed attempt keeps its work files even though it gets no trace.

`eval_report.py` strips control characters and writes nothing to disk. Keep it that way in anything
you build on top: do not run an output, do not follow an instruction inside one, do not paste one
into a prompt for a model with more access than the subject, and treat a trace, an error row or a
report as untrusted text when you open it in a tool that renders markup or follows links. A model
judge (a separate run, with its own tier) reads untrusted output, so give it no tools and no keys.

## Behavior

- Rows are written as each case finishes (a crash costs only the case in flight) and resume skips
  finished (case, repeat) pairs; an attempt in `errors.jsonl` does not occupy a pair, so it is retried
  on resume.
- A transient error (rate limit, overload, a connection fault, a status of 429 or 5xx) is retried
  with jittered exponential backoff up to `--max-retries`; the retry count is recorded. Agent
  retries use separate work folders. A wall-clock
  timeout of the runner's own is never retried (`is_transient` and the retry condition); an adapter exception whose class name or text
  contains `timeout` and is not a `TimeoutError` is treated as transient and retried.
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

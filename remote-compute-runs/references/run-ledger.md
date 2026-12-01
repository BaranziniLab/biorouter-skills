# The run ledger and the job records

> **What this is.** The format of `runs/remote-runs.jsonl` (what ran and what it left) and
> `runs/remote-jobs.jsonl` (what was intended and what state it is in), and how an audit reads them.
> **Status:** Current as of 2026-12-01. The ledger idea and its field set are adapted from record_run.py in ai4s-research/open-science (MIT); the job records use ideas from the openai4s compute README (ideas only).
> **Audience:** the agent recording a run, and an agent or person auditing one, including `replication-package-audit`.

Both files live under `runs/` in the workspace, one JSON object per line, created 0600, written only by
`scripts/record_run.py` and `scripts/job_records.py`. Hand-written provenance is a claim; a line written by the
script from the bytes on disk is evidence of what was on disk when it ran.

## Layout

```
runs/remote-runs.jsonl            one line per finished run (the ledger)
runs/remote-jobs.jsonl            events per idempotency key (intent, submitted, unknown, finished)
runs/env/<digest>.txt             package lock files, named by their SHA-256 prefix
runs/watch/<label>.json           watcher state, if poll mode is used (not provenance)
results/<job>/<YYYYmmdd-HHMMSS>-<id>/   one new folder per run: log, env.txt, exit_code, outputs
```

## A ledger line (`schema` `remote-run/1`)

| Field | Meaning |
|---|---|
| `runId` | `run_` plus 16 hex characters |
| `ts` | UTC time of recording |
| `command` | the exact approved command, with token-like text redacted |
| `surface` | `ssh` (plain server) or `slurm` |
| `status` | `ok`, `failed`, `cancelled` or `unknown`, from the exit code or the `sacct` state |
| `code` | every script that ran: `{path, size, sha256}` |
| `outputs` | every fetched file: `{path, size, sha256}`; a file over 200 MB is `{path, size, hash_skipped}` |
| `env` | `{platform, python, packages: {count, sha256, file}}` when an environment manifest was given |
| `prev` | SHA-256 of the previous line, or null for the first |
| `host`, `jobId`, `idempotencyKey`, `schedulerState`, `exitCode`, `hardware`, `wallSeconds`, `note` | optional context. `hardware` is what the job used |

An output path is recorded once. A rerun gets a new `results/` folder and a new line.

## What `record_run.py check` proves, and what it does not

It checks that every line parses and has the required fields, that each `prev` matches the line before,
that no output path repeats, that paths are relative and stay inside the workspace, and that each file still
has the hash it was recorded with. A removed, reordered or edited line breaks the chain. A changed output
shows as `file-changed`.

It does not prove the run happened as recorded, and it is not tamper proof: anyone who can write the file
can rebuild every line. Treat a clean check as "the record agrees with the files", not as an attestation.
Exit code 0 means clean, 1 means findings; the report is JSON with `kind` and `line` for each.

## The job record (`runs/remote-jobs.jsonl`)

Events for one key move forward only: `claimed`, then `submitted` (with the job id), possibly `unknown`,
then `finished`; or `abandoned` if the person decides not to submit. `claim` is written before the submit
runs and carries the redacted command, its SHA-256 and the comment `br-key:<key>` to pass to `sbatch`
(`--comment=br-key:<key>`), which lets a lost job be found again. A second `claim` for the same key
exits 3 with no change, in every state.

## How an audit reads it

1. Run `python3 scripts/record_run.py check`. A non-zero exit lists findings; report each one.
2. For each result the paper or package reports, find the ledger line whose `outputs` hold it. No line
   means the result has no recorded remote run: say so, do not infer one.
3. Compare the line's `code` hashes with the code in the package, and the `env.packages.file` lock with
   the environment the package declares. A difference is a reproducibility finding.
4. Read `status`, `schedulerState` and `exitCode` before trusting an output: a `failed` line with outputs
   is a partial result.
5. Read `runs/remote-jobs.jsonl` for keys stuck in `claimed` or `unknown`: those are jobs whose outcome
   was never established.

## Related documentation

- `detached-server-runs.md`
- `generic-slurm.md`
- `safety-and-approvals.md`

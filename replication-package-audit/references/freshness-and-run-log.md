# Agent-follows-doc, freshness, orphans and the run log

Four checks that catch the failures a package passes in the author's hands and fails in a stranger's. The first needs a fresh agent, the second runs `scripts/check_freshness.py`, the third and fourth use `scripts/run_log.py`.

## 1. Agent-follows-doc

The README is the contract. A fresh agent, with no memory of the project and no access to the author's notes, follows only the README.

1. Start a new agent (Biorouter's `subagent` tool when it is offered, or a new chat). Give it the package root and the instruction: "Follow the README exactly, in order. Run only the commands it documents, verbatim. Do not fill a gap from your own knowledge; stop and write it down." Give it the sandbox and approval from `rerun-step.md`; this step executes code.
2. It writes a divergence log, one row per divergence: step, what the README says, what happened, and the kind: *missing step*, *command failed*, *undocumented file or variable*, *different output*, *needs a credential or service the README does not name*, *runtime far from the stated one*.
3. You read the log. Every row is a finding. Do not repair the README during the audit; list the fix.

If no fresh agent is available, read the README yourself as a first-time user and say that the check was done by reading, not by running.

## 2. Output freshness

An output older than something it depends on is suspect.

- A file in an output folder (`output/`, `results/`, `tables/`, `figures/`) older than the newest script or the newest raw input is *possibly stale*. The script cannot know which script made which file, so treat the list as a place to look.
- A Quarto or Jupyter freeze cache (`_freeze/<source>/`) older than its `.qmd` source is *stale*, and a source with no cache is *unexecuted*. A rendered page built from a stale cache shows numbers the current code did not produce.
- A figure or table the paper includes that is older than the code in its own folder is the same finding, found a different way.

Reasons to expect a stale file: a script edited after the last run, a data refresh, copy edits to numbers in a generated file, a different machine's copy overwriting a newer one.

## 3. Orphans, both directions

- *Orphan output*: a file in an output folder that no script, README or output map mentions. Either the script that made it was deleted, or it was made by hand.
- *Dangling target*: a path a script says it writes (or the README says exists) that is not on disk.

A script that builds names at run time (a loop over models) will look like both. Ask the author before calling it a defect. A hand-made file in the output folder is the more serious case: report it, because the pipeline then cannot regenerate the paper.

## 4. Append-only run log

Each end-to-end run adds one line to `output/logs/run-log.jsonl`. Nothing in the file is ever edited or removed; a wrong entry is followed by a corrected one. A line holds:

| Field | Content |
|---|---|
| `time` | UTC time of the run, ISO 8601 |
| `run_id` | short unique id |
| `command` | the exact command |
| `exit` | exit status |
| `seed` | the master seed, or the seeds per worker (below) |
| `env` | the interpreter and key package versions, or a lockfile hash |
| `inputs` | each input file with its SHA-256 |
| `steps` | each script with its status |
| `counts` | row counts (below) |
| `invalidates` | `run_id`s this run replaces, with the reason (an input hash changed, a script changed) |
| `prev` | SHA-256 of the previous line's exact bytes, excluding the newline separator |

`python3 -I scripts/run_log.py append` writes a line with `prev` filled in, and `python3 -I scripts/run_log.py check <log> --root <package root>` checks the chain, flags unordered times, and compares each recorded input hash with the file as it is now. A changed input marks every later output that depends on it as needing a rerun.

The chain check detects edits or deletions that leave a broken link in the retained log. A valid prefix still passes after trailing entries are removed, and someone who can rewrite the log can recompute all its links. To verify the log against a trusted version, save the SHA-256 of its final line's exact bytes (excluding the newline) separately and compare it with the final line of the version under audit.

**Log N at every filter and join.** For each step that drops, adds or merges rows, record the count before and after, with the reason: `{"step": "02_clean.R:filter_age", "before": 5000, "after": 4812, "why": "age >= 18"}`. A join whose output has more rows than its left side duplicated keys; a filter that removes more than expected, or a regression whose N is smaller than the last logged count, dropped missing values silently. The counts are what let the paper's N be reconstructed.

## 5. Hidden dependencies and seed streams

Look for what the author's machine supplies and the README does not:

- Environment variables read in code (`os.environ`, `Sys.getenv`, `$DATA_DIR`), tokens and keys, locale or timezone settings that change sorting or dates, tools on the author's PATH, a LaTeX or system library.
- Manual steps: "open the file and delete two rows", interactive prompts, copy and paste between tools, data geocoded by hand.
- External services: authenticated APIs, scraping, database connections, cloud storage. A service that has changed or closed makes the package unrunnable even with perfect code.
- Implicit order: scripts that need an earlier script's file but are not linked to it in the workflow manager, shared temporary files, caches assumed to exist.

For randomness: every stochastic call has a seed set in code, from one documented master seed. Parallel work has one stream per worker, derived from the master seed (NumPy `SeedSequence(master).spawn(n)`, R `parallel::clusterSetRNGStream`, `future` with `seed = TRUE`), not the same seed in every worker and not a clock. Unseeded bootstrap or simulation code means the paper's intervals cannot be reproduced; report it as a finding even when a rerun happens to agree.

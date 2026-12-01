# Boundaries with neighbouring skills, and credits

> **What this is.** Where this skill stops and the next one starts, what was adapted from which source, and
> what was taken only as an idea.
> **Status:** Current as of 2026-12-01.
> **Audience:** the agent choosing between skills, and a reviewer checking provenance.

## Neighbouring skills

| Skill | It covers | This skill covers |
|---|---|---|
| `ucsf-hpc` | UCSF CoreHPC (CHPC): hosts, bastion and login nodes, storage mounts, partitions, modules, UCSF-specific templates and pitfalls | The lifecycle that is the same on any Slurm cluster: probe, plan, approve, submit, watch, fetch, record. For UCSF jobs use both: `ucsf-hpc` for the site facts, this skill for the run. UCSF CoreHPC (CHPC) is the Slurm cluster; Wynton is a Grid Engine cluster and neither skill covers it |
| `gpu-compute-optimization` | Making code fast on a GPU (RAPIDS, CuPy, Numba, profiling) | Getting a GPU job onto a machine, watching it and recording it |
| `workflow-management` | Pipeline engines and their logic (Nextflow, Snakemake, targets) | Running and watching the jobs they submit; its logs are read here only for progress and a final marker |
| `replication-package-audit` | Checking reporting and reproducibility of a finished package | Producing the ledger it reads (`run-ledger.md`, "How an audit reads it") |
| `ml-experiment-campaign` (when installed) | What to run and how to design the sweep | Running the sweep's jobs and recording them |
| `python-scripting`, `r-scripting` | House style of the code that runs | Nothing about the code itself; the environment it ran in is recorded by the manifest |

The memory a job can use depends on its allocation, not on the hardware label of the node; read the request
and `sacct`, not a node's catalogue figure.

## Credits and licences

| Source | Taken | Licence |
|---|---|---|
| ai4s-research/open-science at 44b66dda, runtime/skills/core/remote-compute (SKILL.md, record_run.py), by The Open Science Desktop Contributors (AI4S Workbench) | the detached-run pattern, the environment manifest, immutable fetched result folders, and the shape of a run ledger written by a script; `record_run.py` is adapted and extended | MIT, Copyright (c) 2026 AI4S Workbench contributors |
| glebis/claude-skills at 6ad40256, skills/job-babysitter (SKILL.md, references/playbook.md, scripts/watch_job.py), by Gleb Kalinin | the watcher's plateau idea, the verdict statuses, the per-job-type completion notes and the recovery table; `watch_job.py` is adapted and rewritten with the review's required changes | MIT, Copyright (c) 2025-2026 Gleb Kalinin |
| PKU-YuanGroup/OpenAI4S at c93d46ad, openai4s/compute/README.md, by the openai4s contributors | ideas only, in original wording: a job record written before the submit, an idempotency key, an unknown job that is reconciled and never resubmitted, one terminal state per job, a checksum manifest of fetched files. No text or code was taken | MIT, Copyright (c) 2026 openai4s contributors |

The remote-compute-ssh skills of OpenAI4S and of wisp are vendor-derived copies and stay ideas only: they were not read for this skill and nothing was taken from them.
Everything else in this skill was written for Biorouter by the Baranzini Lab (Wanjun Gu, UCSF). Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.

## Related documentation

- `generic-slurm.md`
- `run-ledger.md`
- `../LICENSE-UPSTREAM`

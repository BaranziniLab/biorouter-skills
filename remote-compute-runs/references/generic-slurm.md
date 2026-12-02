# Generic Slurm

> **What this is.** The parts of using a Slurm cluster that are the same at every site: probing it, writing
> batch scripts, arrays, dependencies, checkpoint and requeue, containers, accounting and log paths.
> **Status:** Current as of 2026-12-01. Written from general knowledge of the Slurm command-line tools, not from a live cluster. Every flag is described in the Slurm manual pages; confirm each on the cluster with `sbatch --help` and `man sacct`. The scripts in this skill were tested only against fake scheduler output. The detached-run lifecycle is adapted in part from ai4s-research/open-science (MIT).
> **Audience:** the agent planning, submitting and reading Slurm jobs for a person.

Site names, partitions, modules, mount points and quotas are not here. Read them from the cluster, or
use the site's skill (`ucsf-hpc` for UCSF CoreHPC (CHPC)). Grid Engine clusters such as Wynton are not
covered.

## Probe before planning

Everything in this list is read-only and may run unasked on the host the person named.

| Question | Command |
|---|---|
| What are the partitions, time limits, node states? | `sinfo -o '%P %a %l %D %t %G'` |
| One partition in full | `scontrol show partition <name>` |
| One node's CPUs, memory, GPUs | `scontrol show node <node>` |
| What can this account use? | `sacctmgr -n -P show assoc user=$USER format=account,partition,qos` (may be refused at some sites) |
| What is the person's queue now? | `squeue -u $USER -o '%i %P %j %T %M %l %r'` |
| What software is there? | `module avail <name>`, `module spider <name>` |
| Which Slurm version? | `sbatch --version` |
| What does the login node look like? | `uname -sm; nproc; free -h` (never run compute on it) |

A GPU check on a compute node is an `srun` and so a real allocation. It needs its own approval, and it should
be short: `srun -p <partition> --gres=gpu:1 --time=00:02:00 nvidia-smi -L`. Say what it will queue behind
before running it. Use the numbers you read for the request (CPUs, memory, GPUs, time); a number copied from
documentation or from a similar job is a guess.

## The log path rule (`%u` and `%j`, never `$USER`)

Slurm reads `#SBATCH` lines before any shell runs, so `$USER`, `$HOME` and backticks are **not expanded**
there. A path such as `--output=/mnt/home/$USER/logs/%x_%j.out` fails or lands in a folder literally named
`$USER`. Use the filename patterns Slurm expands:

| Pattern | Meaning |
|---|---|
| `%u` | user name |
| `%x` | job name |
| `%j` | job id |
| `%A` and `%a` | array master job id and array task id |
| `%N` | node name (in a filename; in `--array` a trailing `%N` means a concurrency limit, see below) |

The folder must exist before `sbatch`; Slurm does not create it. A relative path is relative to the
directory `sbatch` was run from. Without `%j` every run writes over the last. In an array `%j` is each task's own job id, so it does not collide; `%x_%A_%a` is the clearer convention because it groups tasks by array.
`scripts/lint_sbatch.py` checks all of this.

## Templates

`templates/array.sbatch`, `templates/checkpoint-requeue.sbatch` and `templates/apptainer.sbatch` hold a
`<value>` wherever a number depends on the cluster. Fill each from the probe. Start every script with
`set -euo pipefail` and put every `#SBATCH` line above the first command. Run `lint_sbatch.py` before
asking for approval, and show the person the script text that will be submitted.

For an ordinary job the header is: job name, partition, CPUs per task, memory, `--time`, and a log path
with `%j`. Add `--gres=gpu:<n>` only for a GPU job, `--account` only if the person names one or the cluster
rejects the default, and nothing about nodes, exclusive use or mail unless asked.

## Arrays and the concurrency limit

```
#SBATCH --array=0-99%10
```

runs 100 tasks and never more than 10 at once. Always give the `%N` limit: an unlimited array can fill the
queue, the shared disk or the license server. Each task reads `SLURM_ARRAY_TASK_ID` and picks its own row
of a parameter table (see `templates/array.sbatch`). Rules that save reruns:

- Judge a task finished by what it produced (a marker file written last), not by the job state alone.
- Rerun only failed indices: `sbatch --array=3,17,41%5 job.sbatch` after listing them with
  `sacct -j <id> -X -P -n -o JobID,State | grep -v COMPLETED`.
- `scancel <arrayid>` ends every task of the array; `scancel <arrayid>_<n>` ends one. Name which one in the approval.
- A sweep summary is built from `sacct`, one row per task: state, elapsed, memory, exit code.

## Dependencies

```
jid=$(sbatch --parsable prep.sbatch)
sbatch --dependency=afterok:${jid} --kill-on-invalid-dep=yes fit.sbatch
```

`afterok` starts the second job only if the first (every task, for an array) ended with exit code 0.
`afterany` starts after it ends either way, `afternotok` only after a failure (use it for cleanup or
notice jobs), `aftercorr` pairs array tasks one to one, and `singleton` allows one job of a name at a time.
Without `--kill-on-invalid-dep=yes` a dependent whose parent failed stays pending forever with reason
`DependencyNeverSatisfied`; the watcher reports that as a held job. Cancelling it is the person's
decision, one exact id.

Each `sbatch` is its own approved command. When several are chained, list them all in order before the
first one runs, record each id with `job_records.py submitted`, and give every job its own key.

## Checkpoint and requeue

Use it for long jobs on partitions that preempt, or whose walltime is shorter than the work.

- `#SBATCH --requeue` allows Slurm to restart the job. `#SBATCH --signal=B:USR1@300` sends `USR1` to
  the batch shell 300 seconds before the walltime limit. It is a walltime warning only: Slurm does not
  send it ahead of a preemption.
- A preempted job is handled by the site's own preempt mode and `GraceTime`: Slurm sends `SIGCONT` and
  `SIGTERM`, then kills the job when the grace period ends. To save on preemption the script must also trap
  `TERM`, and the grace period may be short. Ask the person, or read `scontrol show partition <name>`, to
  confirm what the site does (requeue, cancel or suspend) before relying on it.
- The script traps the signals, asks the program to save, and runs `scontrol requeue $SLURM_JOB_ID`.
  `templates/checkpoint-requeue.sbatch` shows the shape, including a bound on restarts using
  `SLURM_RESTART_COUNT` so a job that always fails does not loop.
- The program writes its checkpoint to a temporary file and renames it, so a kill during the save leaves the
  last good checkpoint. It resumes from the newest one at start.
- A requeued job keeps its job id and its log; with `--open-mode=append` the log is not truncated on restart.

## Apptainer and other containers

Containers are the most repeatable way to carry an environment to a cluster. Pull the image once, from a
login or data-transfer node if that is where the site allows it, pin it by digest
(`docker://<repo>/<image>@sha256:<digest>`), keep the `.sif` file in a project folder, and never pull inside a
job. In the job: `module load <apptainer module>`, then
`apptainer exec --cleanenv --bind <project>:/work --pwd /work <image.sif> <command>`; add `--nv` for NVIDIA
GPUs. Record the image path and digest in the environment manifest. Some sites call the program `singularity`.

## Environments without containers

Load modules inside the script (not only in the interactive shell), print `module list` into the manifest,
and create conda or virtual environments in a project or scratch folder named for the job. Install from a
lock file. A package installed ad hoc on the login node and not recorded is not reproducible.

## Accounting

```
sacct -j <id> -X -P -n -o JobID,JobName,State,ExitCode,Elapsed,AllocCPUS,ReqMem
sacct -j <id> -P -n -o JobID,State,MaxRSS,MaxVMSize,Elapsed
```

`-X` keeps allocations only (one row per job or task), the second form shows steps and their peak memory.
`State` is what to quote: `COMPLETED` with `0:0` is success; `FAILED`, `TIMEOUT`, `OUT_OF_MEMORY`,
`NODE_FAIL`, `CANCELLED by <uid>` and `PREEMPTED` are not. `squeue` forgets a finished job within minutes
and answers an error for it, so go to `sacct`. Some sites do not keep accounting; if `sacct` returns nothing
for a job that left the queue, its state is unknown, which is a finding, not a success.

After a run, use `MaxRSS` and `Elapsed` to size the next request: memory with about 20 percent headroom, time
with about 30 percent.

## Common pitfalls

| Symptom | Likely cause | What to do |
|---|---|---|
| Job fails at once with no log | the log folder did not exist, or the path used `$USER` | `mkdir -p` the folder; use `%u`, `%x`, `%j`; lint the script |
| `Invalid account or account/partition combination` | wrong or missing `--account` or partition | read the associations (probe table); ask the person |
| Pending with `ReqNodeNotAvail` | node down or reserved | read `scontrol show reservation` and `sinfo -R`; wait or change the request, with approval |
| Pending with `DependencyNeverSatisfied` | the parent failed and `--kill-on-invalid-dep` was not set | person decides: cancel that one id |
| Killed with `OUT_OF_MEMORY` | memory request too small | read `MaxRSS`; resubmit as a new key with more memory, after approval |
| `TIMEOUT` | walltime too short | checkpoint and requeue, or a longer `--time`; a new key |
| Array tasks overwrite each other's logs | the log path has no `%j`, `%A` or `%a` (a fixed name) | add `%A_%a` (or `%j`) |
| GPU not visible in the job | no `--gres`, or the wrong partition | request it; print `nvidia-smi -L` at the top of the job |
| `module: command not found` in the job | module setup not sourced in a non-login shell | add the site's module init line or use `#!/bin/bash -l`, per the site's documentation |
| Everything slow on the login node | compute run there | stop and move it to a job, with the person's yes |
| A job that finished OK has no output | wrong working directory | `cd "$SLURM_SUBMIT_DIR"` at the top; write outputs to absolute project paths |

## Related documentation

- `detached-server-runs.md`
- `long-job-monitoring.md`
- `safety-and-approvals.md`
- `boundaries.md`

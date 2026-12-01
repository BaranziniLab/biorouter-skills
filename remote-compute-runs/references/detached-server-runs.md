# Detached runs on a plain server

> **What this is.** How to run, track, fetch and record a long job on a server with no scheduler,
> reached over ssh.
> **Status:** Current as of 2026-12-01. Adapted in part from the remote-compute skill of ai4s-research/open-science (MIT); see `LICENSE-UPSTREAM`.
> **Audience:** the agent running a job on a lab server, a workstation or a cloud machine the person owns.

A long job must outlive the ssh connection, so it is started detached inside its own job folder, and
everything about it is read back from files in that folder. Shell variables do not survive between
separate ssh calls, so write each literal path into every command.

## 1. Reach the machine

- Use an alias from the person's `~/.ssh/config` or one they name. Every ssh call is
  `ssh -o BatchMode=yes -o ConnectTimeout=15 -- <alias> '<one command>'`. Add `-F <file>` only when the
  person gives a config file for this work.
- A host that needs a password or a one-time code on every new connection cannot be driven in batch
  mode. Ask the person to open a shared connection in their own terminal (an ssh session with
  `ControlMaster` and `ControlPersist`) and say when it is up. Never ask for the code.
- `Permission denied`, `Host key verification failed` and `Connection timed out` each stop the work.
  Report which one and what the person can do. Do not retry in a loop and do not loosen a setting.

## 2. Probe before you plan

Read-only, one call:

```
ssh -o BatchMode=yes -- <alias> 'uname -sm; nproc; free -h 2>/dev/null || vm_stat | head -4; df -h . | tail -1; nvidia-smi --query-gpu=name,memory.total,memory.used --format=csv,noheader 2>/dev/null; python3 -V 2>&1'
```

Pick the machine by the job's needs: a GPU job needs a listed GPU with free memory, a CPU job needs
free cores and memory. If several fit or none clearly does, ask which. Use the numbers you read, not the
numbers in a settings file or a README. If the machine is shared, also look at what is already running
(`ps -eo user,pcpu,pmem,etime,args --sort=-pcpu | head -8`) and tell the person before adding load.

## 3. The job folder

One new folder per run, named for the job and the start time, on the machine:
`jobs/<job-name>-<YYYYmmdd-HHMMSS>`. The launch template refuses a folder that already has a `pid` file.
Copy the inputs and the script into it. Ask first for anything over about 100 MB, and for any data that
carries restricted information (rule 7 in `SKILL.md`).

The script is written in the workspace first, so it is versioned and its text is what the person
approved. Its first line after `set -eu` writes the environment manifest, so the software that
actually ran is a recorded fact:

```
bash env-manifest.sh > env.txt
```

`templates/env-manifest.sh` never stops the job. It writes the Python version, platform, host, kernel,
CPU count, GPU names, loaded modules on a scheduler node, and the full `pip freeze` after a
`--- pip freeze ---` marker, which is the format `record_run.py` reads.

## 4. Launch it detached

After the person approves the exact command, claim the job key, copy `detached-run.sh`,
`env-manifest.sh` and `run.sh` into the job folder, and start it:

```
ssh -o BatchMode=yes -- <alias> 'bash jobs/<job>/detached-run.sh jobs/<job> run.sh'
```

It prints the process id. The folder then holds:

| File | Meaning |
|---|---|
| `pid` | process id of the wrapper that runs the script |
| `pidstart` | the start time `ps` reports for that pid, so a reused pid is not mistaken for the run |
| `log` | everything the script printed, output and errors |
| `exit_code` | the script's exit status, written last and moved into place whole |

Report the pid and the folder. Then run `job_records.py submitted --job-id <pid>`; the record keeps the pid
as the job id for a plain server.

## 5. Track it

```
python3 scripts/watch_job.py poll --label fit --remote-dir jobs/<job> --via-ssh <alias> --state runs/watch/fit.json --log-kind training
```

It prints `running`, or a final `exited`, `plateaued`, `needs-attention` or `gave-up`. `exited` with
outcome `success` means an `exit_code` file holding 0. A gone process with no `exit_code` file is
`needs-attention`: the wrapper was killed, and nothing says the script finished. Do not assume
success from a process that is no longer there. Rules for how often to look are in `long-job-monitoring.md`.

## 6. Cancel

Only a run you started, or a pid and folder the person names. Show the process first
(`plan_command.py stop-process --pid <pid> --host <alias>` prints the read-only `ps` line to show), confirm
the user, start time and command match the run, then run the one printed command after approval. It
asks one process to end with SIGTERM. A run that starts child processes may leave them; look with
`ps` afterwards and ask before touching anything else.

## 7. Fetch the outputs into a new folder

List the job folder first (`ls -la`), then copy each file by name into a folder that does not exist yet:

```
results/<job>/<YYYYmmdd-HHMMSS>-<pid>/
```

Fetch `log`, `env.txt`, `exit_code` and every result file. Do not fetch with a wildcard you have not
looked at, and never fetch into a folder an earlier run already recorded: the ledger refuses a path it
has seen. Leave the remote folder alone; deleting it is a separate request.

## 8. Record the run

```
python3 scripts/record_run.py record --surface ssh --command "bash jobs/<job>/detached-run.sh jobs/<job> run.sh" \
  --host <alias> --job-id <pid> --key <key> --status ok --exit-code 0 \
  --hardware "what the job used, not what the machine has" \
  --code run.sh --code <each helper script it called> \
  --output results/<job>/<stamp>/out.csv --env-file results/<job>/<stamp>/env.txt
```

Pass every script that ran, not only the wrapper, and every output file you fetched. Use
`--status failed` for a non-zero exit code. The helper refuses a missing file, a path outside the
workspace, a link and an output path that an earlier run recorded.

## Related documentation

- `generic-slurm.md`
- `long-job-monitoring.md`
- `run-ledger.md`
- `safety-and-approvals.md`

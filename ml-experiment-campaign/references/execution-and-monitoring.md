# Execution and monitoring

## Order of runs

Run in milestone order. M0 first, alone and small, so that setup bugs show up in minutes. Do not
queue the full suite until M0 passes. Reuse the project's existing code and extend it; do not write
a second copy of a training script.

## Where it runs

- **UCSF CHPC.** Use `ucsf-hpc` for hosts, partitions, storage and job templates, and its section on
  working safely from an agent. This skill adds what to run, not how to reach the cluster.
- **Modal.** Show an estimate of cost before a run. The person sets the account spending limit in
  Modal's own settings; an agent does not set or raise it. Modal scales to zero after a run, so
  there is nothing to shut down, but check that nothing is left running.
- **Anywhere else.** Ask the person where the run should go. Do not improvise a remote login.

## Approval of exact commands

Before anything is submitted, show: the command, the host, the working folder, the number of GPUs
and walltime or cost, the files it will write, and what it will overwrite (nothing, by default).
Run it only after a yes to that command. A yes to a plan is not a yes to every command in it.
Submitting a job, copying data to or from a remote host, deleting files and creating or changing
environments in a shared place are separate approvals.

Keep secrets out of all of it: no key, token or password in a command line, script, log or ledger
entry, no `StrictHostKeyChecking=no`, and no `git add -A` and push of a folder that holds results,
checkpoints or credentials. Add the named files, review what is staged, then commit.

## When something fails

Sort the failure before reacting.

| Kind | Examples | What to do |
|---|---|---|
| Environment | no access, authentication or two-factor prompt, no network, missing driver, module missing, quota full, partition unavailable | Stop and give it back to the person with the exact error. Do not rewrite the training script to get around it. |
| Code | traceback in the agent's own script, wrong shape, out of memory from a batch size, NaN | Read the error and the log. Make one targeted patch. A second patch if the first did not fix the same failure. |
| Plan or data | the baseline cannot be reproduced, the metric looks wrong, a split is leaky | Stop. The plan or the data is wrong, and no amount of patching fixes that. |

Code failures get **two patches**, then **one or two clean rewrites** of the agent's own scripts
from the plan. A third patch on top of two wrong ones is usually worse than a fresh start. Delete
only files the agent created for the attempt. Never delete the plan, the ledger, the person's
source, collected data or results. If the budget of attempts is spent, or two clean rewrites fail
the same way, stop and report every attempt and its error. Two identical failures after a clean
rewrite usually mean the plan or the environment is wrong, and the report should say so.

A failed run is a ledger line with verdict `failed` and the last error. It is never a number.

## Runs that take too long

Flag any run that passes twice its estimate. Report it and ask whether to continue, extend the
estimate or stop. Do not let the next milestone start on the assumption that it will finish.

## Monitoring with consent first

Long runs need watching, and watching can go wrong in two ways: a run that quietly burns budget, and
an agent that stops things the person wanted kept. The defaults below avoid both.

1. **Agree the stop rules first**, in writing, before the run starts. Each rule must be checkable by
   a script from a log or a result file: a non-finite loss, no improvement over a stated number of
   evaluations, elapsed time past twice the estimate, GPU-hours past the cap, a metric under a
   floor. "Stop if it looks bad" is not a rule.
2. **Schedules start only on a yes.** A repeating check (a loop, a cron job, a scheduled task) is
   created only after the person agrees to it, with its interval and what each check may do. Checks
   at least a minute apart, with a maximum total wait.
3. **A check reads and reports.** It reads the log and the queue, runs the stop-rule script, and
   writes a line. `scripts/stop_rules.py` does the evaluation and never stops anything.
   A rule that finds no values for its field is reported as no_data and the run as "unchecked"
   (exit 4). That is not "continue": fix the field name or the log, and tell the person the guard
   was not armed. Only a rule with after_step whose step has not been reached is "pending".
4. **No autonomous kill outside the agreed rules.** When a rule fires, the default is to report and
   ask. If the person has agreed in advance that a specific rule may cancel a specific job, cancel
   that one job by its exact id. Never cancel by user, by name pattern or with a wildcard, and never
   end processes by name.
5. **Notify inside the session.** Do not send messages elsewhere unless the person set that up.
6. **Statuses.** A run is one of: running, finished, exited with an error, plateaued, needs
   attention, or abandoned by agreement. "Finished" means the result file exists and parses, not
   only that the process ended.

Before reading a surprising metric, read the raw log. Check whether the baseline got the same
configuration and whether anything is still running before concluding anything.

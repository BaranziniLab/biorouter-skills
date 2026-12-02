# Harness lessons for autonomous runs

These rules apply when an agent, a script or a pipeline runs part of the campaign without a person
watching each step. Each one closes a way a run can report success it did not have.

## 1. A retry limit is a failure, never a result

When a step is retried and the limit is reached, the step has failed. Record it as failed, keep the
last error, and stop the steps that depend on it. Do not return the error text as if it were the
step's output, a default value, a zero, or the previous successful result.

The shape to avoid: a coding step that gives up after its retries and passes a message such as
"task failed after N attempts" to the writing step, which then writes around it. A downstream step
must receive a typed outcome (`ok`, `failed`, `not_run`) and refuse to proceed on anything other
than `ok`.

Check: make one step fail on purpose and confirm that the ledger shows `failed`, the report names
it, and no later number depends on it.

## 2. A lenient repair is not an accepted plan

Parse structured output strictly first. If a repair is needed (stripping code fences, removing
control characters, closing a bracket), the repaired object is accepted only if it passes the full
schema: every required field, every item, correct types and non-empty values. A plan with missing
or truncated items is rejected and the step is asked again or reported as failed.

Never let a parser that "succeeds on whatever it can read" stand in for validation, and never run a
partial plan as though it were complete. Record that a repair happened, so a run that needed three
repairs is not indistinguishable from one that needed none.

Check: feed a truncated plan to the pipeline and confirm that it is rejected, not run.

## 3. No canned success sentence

When a summary, analysis or report call fails, the output says it failed. Do not substitute a fixed
sentence such as "all experiments completed successfully" or an empty summary that looks normal.
Build every summary from the result files at the time of writing, and let the step fail visibly if
the files are missing or do not parse.

Check: remove a result file and confirm the summary step fails or lists the file as missing.

## 4. Numbers that later text depends on live in files

Any figure that a later step will cite (a score, a count, a confidence interval) is written to a
result file by the run that produced it, with its path and hash in the ledger. Later steps read the
file. They do not rely on a number remembered from earlier in the conversation, which can be
dropped, summarised wrongly or invented when the context is shortened.

After a long session or a context reset, reread the files before writing anything that cites them.

Check: pick three numbers from a draft report and trace each to a file and a ledger line.

## 5. Related habits

- **Typed stop reasons.** A run ends with a reason: finished, failed, cancelled, out of budget.
  Report the reason, not only that it ended.
- **No silent fallbacks.** A fallback model, dataset or setting is used only if it is logged next
  to the result it produced, and a result from a fallback is not mixed with results from the
  planned setting.
- **Cancellation is real.** When a person stops a run, nothing further is started on its behalf.
- **Check the configuration before the loop.** Missing settings are reported before the first step,
  not after twenty minutes of compute.

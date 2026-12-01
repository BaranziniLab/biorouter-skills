# Long-run discipline

> **What this is.** Rules for a research task that runs long, across many steps, subagents, sessions or an unattended stretch. Adapted from the ARIS shared references (resumable runs, fan-out pattern, output composition, external cadence, acceptance gate and the research brief and contract templates). Credits and licence are in `PROVENANCE.md` and `LICENSE-UPSTREAM`.
> **Load when:** the work will outlast one sitting, uses subagents, runs on a schedule, or produces more than one file.

## 1. Done is not verified

Keep a short ledger of phases (the stages of the routing table, or finer). Each phase has one status:

| Status | Meaning | Who may set it |
|---|---|---|
| pending | not started | anyone |
| running | in progress | the executor |
| failed | the executor hit an error | the executor |
| done | the executor says the artifact is written | the executor |
| verified | a check outside the executor's own say-so passed | a deterministic check (a test, a re-computation, a citation resolver) or a reviewer that is not the executor, with the check or reviewer named |
| skipped | does not apply, by a decision the person made | the person |

"Done" is a report of execution. "Verified" is a verdict. An executor may mark its own work done, never verified. A phase that is done but not verified is re-checked on resume, not skipped. Record the check's name and where its output is (a file path or run id), so the verdict can be audited later.

**Resume at the first phase that is not verified or skipped.** Do not restart from the top, and do not trust a "done" left by a crashed run.

A loop, a scheduler or a heartbeat may drive a run forward. None of them may declare a phase good enough.

## 2. One canonical report

Each project has one canonical deliverable, owned by the orchestrator (this skill). Sub-skills and subagents hand their findings to it; they do not scatter overlapping summary files.

- **Standalone is the default.** A skill run on its own writes its own files as it documents.
- **Composed mode needs an explicit signal.** When this skill calls another and wants its output folded into the canonical report, say so in the call ("fold into the report at `<path>`"). The mere presence of an old report file on disk is never the signal. Never guess.
- In composed mode the sub-skill returns its unique findings for inlining and deletes any scratch file once the content is in the report. Keep reusable artifacts (a script, a results table); drop disposable scratch (launcher logs, smoke files).
- Keep audit trails where they belong (review traces, ledgers) and cite their paths from the report instead of copying them in.
- Do not create an index file for a handful of files; it is one more thing to keep in sync.

## 3. The research brief and the active-idea contract

For a long run, write two short files once and read them again after any reset or context compaction.

**Research brief** (the person's input, one or two pages): the problem; background, what has been tried and what failed; constraints (compute, time, data access, target venue); what the person is looking for; domain knowledge; non-goals; existing results, negative ones too. Long notes go in separate files that the brief links to by path.

**Active-idea contract** (the current idea only, so a fresh session does not load every discarded candidate): the one-paragraph idea and why it was chosen over the others; the core claims, each with what would refute it; the method in two or three paragraphs; the data, baselines and metrics; the current results table, filled in as runs finish; key decisions with reasons; known limits; a status checklist. Update it as results arrive. The person confirms any change of the active idea.

## 4. Breadth with read-only leaves

When a stage needs breadth (many sources to read, many candidate explanations, many sections to draft), you may fan the *generation* out to subagents.

- **Subagents generate; they never judge.** A leaf may enumerate, retrieve, extract, draft and propose. It may not rank its own candidates, call one best, assert novelty or soundness, or decide the work is finished. The verdict stays with the person or a separate reviewer.
- **Leaves are read-only.** No delegation to further agents, no shell, no file edits. If the host cannot restrict a subagent that tightly, run the shards one after another, each in a fresh context, rather than use a more capable worker.
- **Freeze the unit list first** (every source, section or candidate to cover), then split it into a bounded number of shards, run in waves of limited concurrency, each with a turn limit. A failed or malformed shard gets one sequential retry by the orchestrator, not a replacement agent.
- **Coverage receipt.** After collection, write one record: shards planned, completed and failed; units planned, covered and uncovered; and `coverage_complete`, computed from those counts and not judged. It proves what was read, never how good it is. Uncovered units are reported to the person as gaps.
- **Mechanical merging is fine** (de-duplicating by DOI or PMID, clustering, sorting by a stated field). Anything that decides quality is not.
- If the fan-out degrades to a sequential pass, the sequential pass still only generates. Letting it also pick the winner because "there is no orchestrator" is self-acquittal.

## 5. Heartbeats and schedules

An overnight or recurring job (through the Biorouter scheduler, created only on the person's yes, naming cadence, subject and model) may wake on a timer, check whether a phase has stalled, and nudge it forward. A heartbeat **may redirect, never acquit**: it can say "keep going" or "this stalled, here is the last good state", never "good enough". Write a heartbeat file first thing in each iteration so a silent death is visible. A stalled run is reported to the person with its last verified phase. A run that needs a decision stops and waits for it; it does not end on a question and does not choose for the person.

## 6. Reset boundaries

After a context reset or a new session, rebuild from the files, not from memory: the brief, the active-idea contract, the ledger and the decision log (`decision-log.md`). Say in the first message which parts came from files. A fresh pass over the final deliverable never relies on an earlier pass.

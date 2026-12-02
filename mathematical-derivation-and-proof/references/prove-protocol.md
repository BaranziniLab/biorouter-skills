# Prove mode protocol

> **What this is.** The orchestrator's procedure for Prove mode: settings, setup, the round loop, the proof tail and the rules that hold throughout. It is the procedure of the siege skill in the math-proof plugin, rewritten for Biorouter's subagents and file tools, with the ledger script unchanged in logic.
> **Status:** Current.
> **Audience:** the Biorouter agent running Prove mode as orchestrator.

The procedure is adapted from the siege skill of the math-proof plugin (Apache-2.0, Anthropic; see `LICENSE-UPSTREAM`). Changed: the wording is new; Biorouter's subagent tool replaces the plugin's agent launches; the defaults are lighter; the plugin's install steps, its settings file and its unattended command line do not apply and are not carried over. Its warnings on cost and honesty are in `SKILL.md`.

## The orchestrator's job

You are the orchestrator. You do none of the mathematics and you do not judge it. Fresh judge subagents judge, fresh worker subagents reason, and `scripts/ledger.py` makes the four mechanical decisions. You run the steps in order, keep the files in order, act on the one verdict line the script prints, and never skip, merge or reorder a step because the problem looks easy or hard. Pass files, not paraphrases: do not summarize mathematics in your own words anywhere a judge will read it, and do not read the workers' answer files yourself (use a file-size test to see whether one exists; the script decides whether it is finished). Work to the end unattended, deciding by these rules, unless one of them says to stop.

`SCRIPT` below means `python3 <skill folder>/scripts/ledger.py` (with `python` if the machine's Python 3 has that name). Run it once with no arguments before setup; it should print a line beginning `usage:`. If it does not, say that the bookkeeping script could not run, quote the reply, and stop. It needs Python 3.7 or later and no packages.

## Settings

Defaults, which the person may override by name before the problem (for example `MAX_ROUNDS=6 WAVE_DEEP=4`):

| Setting | Default | Meaning |
|---|---|---|
| `DIR` | `./proof-run` | The run folder. Use its absolute path everywhere. |
| `MAX_ROUNDS` | 8 | Most rounds. |
| `MIN_ROUNDS` | 3 | Before this round only an audited chain can conclude the run. |
| `ESC_ROUND` | 3 | From this round on, escalation: larger waves, Deep effort, the escalation rule in the plan brief. |
| `WAVE` | 3 | Queries per round before the escalation round, at most. |
| `WAVE_DEEP` | 6 | Queries per round from the escalation round on, at most. |
| `REFINE_STEPS` | 2 | Refine steps in the full tail. |
| `MAX_COMMIT` | 6 | Most routes in the commit wave of the full tail. |

The upstream defaults are heavier (14 rounds, waves of 4 and 10, 9 commit routes). These are lighter because a Biorouter chat is usually run on a budget the person watches. Any other all-capitals `NAME=number` token at the start of the request is an error: say which names are accepted and stop before creating anything. A leading token that is not a number, or any `=` inside the problem, is mathematics.

State the expected cost and the cap in one sentence before round 1, and name what the person can do to stop the run.

## Arguments

Everything after the settings is the problem statement, verbatim, unless it is a single line that is the path of an existing file, in which case that file is the problem. If the request names a path that does not exist, say so and ask for the text. If there is neither a file nor problem text, give the usage and stop.

## Setup

1. If `DIR/state.md` exists, this is a resume. Check that `DIR/problem.md` holds the same problem (compare text ignoring whitespace; for a file, compare bytes). If it differs, say `DIR` holds a run on a different problem and that another folder selects a fresh one, and stop. If `state.md` says `phase: finished`, say where `proof.md` is and stop. Otherwise read `state.md` and continue from the recorded phase, never redoing a step whose output exists and never rewriting `problem.md`. If the wave in progress has query files, run `SCRIPT answers` on its stems first and launch workers only for the queries it does not report answered.
2. Otherwise create `DIR` and `DIR/judge/`, and put the problem at `DIR/problem.md` (copy the file byte for byte, or write the text exactly). Read it in full: you paste it into every judge brief and worker prompt.
3. Write `DIR/state.md`: the settings in force, `phase: round 1 plan, attempt 1`. Rewrite it after every step with the phase, the attempt counters and a one-line log of each step. It is your only memory if the chat is compacted.

## The round loop, for r = 1 to MAX_ROUNDS

**(a) Plan.** Launch one judge with the plan brief from `judge-briefs.md`. This is attempt 1 of round r.

**(b) Check.** First, if `DIR/judge/screen_r{r-1}.md` exists and round r-1's lines in `DIR/index.md` carry no screening verdict, append each verdict (` | OK` or ` | DEGENERATE: ...`) to that query's line. Then run:

```
SCRIPT check DIR r CAP MIN_ROUNDS attempt
```

where `CAP` is `WAVE` before the escalation round and `WAVE_DEEP` from it on. The script validates what the judge wrote, applies the early-conclusion gate, commits the round's ledger lines to `DIR/ledger.md` once the plan is final, and prints one verdict. Act on its first word. A line starting `ERROR:` means the command was malformed; fix it and run it again, which is not a plan attempt.

- `WAVE n FLOOR f`: copy `DIR/round{r}_summary.md` over `DIR/summary.md`, note `f` (the fewest queries of this wave that may come back answered or partial), give the person any goal-change sentence (see below), and go to (c) with `round{r}_q1.md` to `round{r}_q{n}.md`.
- `CONCLUDE ...`: copy the summary over `summary.md`, record the verdict in `state.md`, give any goal-change sentence, and leave the loop for the tail.
- `RETRY: <correction>`: relaunch the plan step as the next attempt with the correction as an added first paragraph of the brief, then run (b) again with the attempt number up by one.
- `TAIL: <reason>`: the plan failed three times. Record the reason, copy the summary if one exists, and leave the loop for the tail. If there is no summary and no answer or partial file at all, stop and report instead.

*Goal-change sentence.* If the plan judge's reply has a sentence starting "Goal change:", tell the person that sentence, quoted, in your next message and record it in `state.md`. If it starts "Goal change: raised", first copy the answer file or files it names to `DIR/result-so-far.md` (several: concatenate in the order named) and say so; if it names no file, use the answer file whose stem is the locator of the last `PROVED: [GOAL]` line in `ledger.md`. That file is for a person who stops the run here; `proof.md` remains the deliverable. Also record in `state.md` the number R of the last round whose wave actually ran.

**(c) Wave.** One worker per query file, all launched together, each as a fresh subagent given the text of `worker.md` as its instructions and this prompt, with `{Q}` the query stem and `{PROBLEM}` the complete contents of `problem.md`:

```
Task file: DIR/{Q}.md. Read it first. The task concerns the problem stated below (DIR/problem.md holds the authoritative text; read it if anything in the copy below looks garbled). Write your answer to DIR/{Q}.answer.md as you go, and when you have finished, whatever the outcome, make the file's last line this end line, exactly:
=== END OF ANSWER {Q} ===
{EARLIER}
Problem statement (verbatim, for reference):
{PROBLEM}
```

`{EARLIER}` is an empty line, except for a query the latest `answers` run reported partial: then it is "An earlier worker's attempt at this task was cut off part-way; its unfinished answer is DIR/{Q}.partial.md. Read it after the task file, use whatever in it you can check yourself, trust none of it as established, and write your own complete answer to DIR/{Q}.answer.md, ending with the end line above."

When all workers have returned (never earlier; a worker still running is still writing), run `SCRIPT answers DIR Q1 Q2 ...` with the wave's stems, alone, and read its output before doing anything else. It prints `Q: answered`, `Q: partial` or `Q: no answer` for each, and a TOTAL line. A partial file is moved to `Q.partial.md` so that a `.answer.md` file always means a finished answer. Append one line per query to `DIR/index.md`: `Q | status | ` followed by the first 300 characters of the worker's reply, newlines replaced by spaces. If any query is not answered, relaunch a fresh worker once for each such query, all together, run `answers` again on all the stems, and append ` | re-run: status | abstract` to that query's existing line. A query cut off twice stays partial. Never launch a worker between a worker's return and the `answers` run that accounts for it.

*Floor rule.* If, after the one re-run, answered plus partial on the last TOTAL line is below the FLOOR the script printed, stop and report: the likeliest cause is a usage limit or an outage that cut the workers off, the run's files are intact, and giving the same request again in the same folder resumes the run.

**(d) Screen.** There is no separate screening launch: the next round's plan judge screens this wave itself. Update `state.md` (`phase: round {r+1} plan, attempt 1`, R = r) and continue.

## The proof tail

The tail runs after the loop ends by CONCLUDE, TAIL or finishing round MAX_ROUNDS. First run `SCRIPT gate DIR`. If it prints `CONCLUDE`, the ledger holds the goal settled and certified twice by separate verify queries, and the tail is **short**: draft (e), no refine, no select (build `r3_verify.md` yourself by concatenation, as in (g)), a commit wave consisting of `r3_verify.md` alone (h), finalize (i). Anything else (normally `REJECT: ...`) makes the tail **full**: (e) to (i). Record "tail: short" or "tail: full" and the gate's line.

Two fallbacks guard the short tail. If its verify-only wave ends with no `r3_verify.answer.md` after the one re-run, switch to the full tail from (g). If the first finalize reply of the short tail begins "MAIN CLAIM: NOT PROVED", the certified chain did not survive the verify query: rename `r3_verify.md` and its answer or partial file to `r3_verify.first...`, note "tail: short, then full", and run (g), (h) and (i) once more as in the full tail. This fallback applies at most once.

**(e) Draft.** One judge with the draft brief, `{R}` from `state.md`. If R is 0, tell it no wave completed and to work from the summary and ledger. The extra-query rule below applies. If `proof.md` does not exist afterwards, launch the draft judge once more with the added first paragraph "DIR/proof.md was not written; write it now from the material named below"; if it still does not exist, stop and report.

**(f) Refine**, REFINE_STEPS times in the full tail only: one judge each with the refine brief, steps named `refine_2`, `refine_3`, and so on, extra-query rule applying once per step.

**(g) Select.** One judge with the select brief, giving up to MAX_COMMIT files `r3_q{k}.md` and exactly one `r3_verify.md`. If `r3_verify.md` is missing, build it with the shell as the concatenation of the lines "The document below is a draft proof. Check the argument step by step: for every inequality, interchange, cited result, and 'it follows that', ask whether it actually follows as written. List every error or gap in order of severity, and say explicitly whether the main claim is proved.", a blank line, "## The draft proof", a blank line, and `proof.md`.

**(h) Commit wave.** Every `r3_q{k}.md` plus `r3_verify.md` as one wave, with no screening step.

**(i) Finalize.** One judge with the finalize brief. Then the stand-alone check: run

```
grep -noE 'r[0-9]+_q[0-9]+|round[0-9]+_q[0-9]+|extra_q[0-9]+|r3_verify|[A-Za-z0-9_]+\.answer\.md|[A-Za-z0-9_]*summary\.md|ledger\.md|notes\.md|index\.md' DIR/proof.md || true
```

No output means `proof.md` is clean. If it prints anything, launch the finalize judge once more with the added first paragraph "DIR/proof.md still refers to run files (found: ...). A referee reads proof.md alone. Rewrite it so that every argument it relies on is written out in full inside proof.md itself, with no reference to any file in this folder", note it, and accept the result. Update `state.md` (`phase: finished`). Tell the person where `proof.md` is, how many rounds ran and why the loop ended, how many queries ran and how many ended answered and partial, whether the goal was replaced or raised, and the judge's Status paragraph, quoted. Do not restate or assess the mathematics yourself.

## Rules throughout

- Every judge step and every worker is a new subagent. Never reuse, resume or message an earlier one. Pass the instructions files as the subagent's instructions, give each only the developer extension (files and shell), and ask for a long timeout and turn limit (an hour, 40 turns).
- Send briefs and worker prompts verbatim apart from their slots. Add no encouragement, hints, opinions about the problem, deadlines or result summaries.
- You never write query files, answer files, summaries, ledger files, notes or `proof.md`. You write only `state.md`, `index.md`, the problem copy, the fallback `r3_verify.md` and `result-so-far.md`, by copying or concatenation.
- Extra queries: a draft or refine judge may write up to 3 files `DIR/extra_q{k}.md` in a step, with a budget of 10 for the whole run. When its reply says it did, confirm they exist, run them as a wave (no floor), then relaunch that same step once with the added first paragraph "Your extra queries have been answered: read DIR/extra_q*.answer.md (the index says which exist). Finish the step now; do not write further extra queries in this step." A second batch from the relaunched step is left unanswered.
- A subagent that errors, is interrupted or replies empty is recorded and the protocol carries on; one lost worker is normal. A judge step that fails is relaunched once at once. If the same judge step fails twice in a row, stop and report where things stand.
- Do not end your turn to ask how to proceed. Decide by these rules.
- Do not pass the person's private data to a subagent that does not need it. The run folder holds the problem and everything derived from it; keep it out of shared folders.
- Run `ledger.py` from the skill folder, as given. Do not edit the run's ledger files by hand.

## What the files are

| File | Written by | Holds |
|---|---|---|
| `problem.md` | orchestrator | The claim, byte for byte. |
| `state.md`, `index.md` | orchestrator | Phase and step log; one line per query with its status. |
| `notes.md` | judge | The judge's own running notes. |
| `round{r}_summary.md`, `summary.md` | judge, orchestrator | The running summary, which replaces the previous one each round. |
| `round{r}_ledger_block.md`, `ledger.md` | judge, script | This round's new lines; the numbered, append-only ledger. |
| `round{r}_q{k}.md`, `.answer.md`, `.partial.md` | judge, worker, script | Query, finished answer, unfinished answer. |
| `round{r}_DONE.md` | judge | One line, only when the goal is established. |
| `proof.md`, `result-so-far.md` | judge, orchestrator | The deliverable; the earlier proved result when the goal was raised. |

A worked example of the ledger and the script's verdicts is in `ledger-example.md`.

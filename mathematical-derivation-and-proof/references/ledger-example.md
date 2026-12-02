# A worked ledger example

> **What this is.** A small invented run of Prove mode's ledger script, so the file names, the line forms and the verdicts can be seen once. The claim is a toy (the sum of the first n odd numbers is n squared); a real run uses the same files.
> **Status:** Current. Every command and output below was produced by `scripts/ledger.py` on these exact files.
> **Audience:** the orchestrating agent, and anyone checking a run.

## Round 1: plan, check, wave

The judge writes a summary, a ledger block and two query files. The block opens the goal:

```
OPEN: [GOAL] The sum of the first n odd numbers is n^2 (locator round1_plan)
```

Each query begins with the line `kind: attempt`, and at least half the wave must. The orchestrator runs `ledger.py check DIR 1 3 3 1` (round 1, at most 3 queries, MIN_ROUNDS 3, attempt 1):

```
WAVE 2 FLOOR 1 (ledger +1, kind=attempt 2/2)
```

One worker finishes (its last line is `=== END OF ANSWER round1_q1 ===`) and one is cut off. `ledger.py answers DIR round1_q1 round1_q2` prints:

```
round1_q1: answered
round1_q2: partial
TOTAL (2 queries): answered 1, partial 1, no answer 0
```

The cut-off file has been moved to `round1_q2.partial.md`.

## Round 2: the goal is proved and audited twice

The plan judge reads `round1_q1.answer.md`, finds a complete induction proof, and writes this block, in which each audit names its query and cites entry 2, the goal line, which will be numbered 2 after round 1's line:

```
PROVED: [GOAL] The sum of the first n odd numbers is n^2 (locator round1_q1)
PROVED: [AUDIT] Verify query checked the induction in entry 2 line by line, no gap (locator round2_q1)
PROVED: [AUDIT] Second verify query checked the induction in entry 2, no gap (locator round2_q2)
```

After the two verify workers answer, `ledger.py gate DIR` prints `CONCLUDE`, and the assembled `ledger.md` reads:

```
1. OPEN: [GOAL] The sum of the first n odd numbers is n^2 (locator round1_plan)
2. PROVED: [GOAL] The sum of the first n odd numbers is n^2 (locator round1_q1)
3. PROVED: [AUDIT] Verify query checked the induction in entry 2 line by line, no gap (locator round2_q1)
4. PROVED: [AUDIT] Second verify query checked the induction in entry 2, no gap (locator round2_q2)
```

The gate requires three things: the newest `[GOAL]` line must be PROVED or REFUTED; two `[AUDIT]` lines must cite that line (or one it cites) as `entry N` or `#N`, at least one citing the goal line itself; and each audit must name a locator whose answer file exists, the two coming from different queries. A bare "L2" never counts as a citation.

## Retracting

If a later verify finds a gap, the judge appends `RETRACT 2: the induction step assumes n >= 1 but the claim includes n = 0` and a new OPEN `[GOAL]` line. Lines are never edited or deleted.

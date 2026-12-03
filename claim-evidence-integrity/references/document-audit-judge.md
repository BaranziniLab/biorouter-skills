# Document audit judge

A judged review of a long document (a white paper, report, protocol or manuscript draft) for
overclaims, inconsistent numbers, a buried lede, thin limitations and audience fit. It complements
the deterministic checks: it finds what a script cannot, and it is tested before it is trusted.
Adapted from the whitepaper-audit skill of glebis/claude-skills (MIT, Copyright (c) 2025-2026 Gleb
Kalinin): the severity rubric, the calibration rules, the fresh-context rule and the idea of a
planted-defect evaluation, rewritten for Biorouter with new test documents. See `LICENSE-UPSTREAM`.

## 1. Fresh context, no extensions

The judge is a Biorouter subagent started with no extensions, in a new context, that has not seen
the document before and was not the author of it. It reads the document and this brief, nothing
else. Never judge a document you wrote in the same context, and never send it to another model
through a shell command; use the subagent the app provides.

## 2. Severity and confidence

| Severity | Meaning |
| --- | --- |
| P0 | Breaks trust: a claim stated as fact that the document does not support; the same quantity with two values; missing or hollow limitations in a document with empirical claims; the core finding absent from the abstract |
| P1 | Breaks comprehension: jargon or acronyms undefined for the stated audience; uncertainty missing on small-n results; a load-bearing section pitched wrongly for the audience |
| P2 | Polish: tone, length, formatting, minor flow |

Calibration rules, all binding:

1. Every finding carries a verbatim quote and a location. A finding without both is dropped.
2. The judge has no retrieval. It may say a claim is unsupported within the document, internally
   inconsistent, or needs verification. It never says a claim is false about the outside world.
3. No P0 at low confidence. A low-confidence high-impact finding is reported one level lower and
   says "verify".
4. An empty list, with the summary line, is a valid result. Do not invent findings.
5. Duplicates are merged. Each finding carries a concrete suggested edit, not "improve clarity".

## 3. The prompt

Give the judge the document path, the stated audience (ask the person if it is not stated) and
this output schema. Ask for a JSON list only:

```json
{"check_id": "inconsistent-number", "lane": "judge", "severity": "P0", "confidence": "high",
 "location": "Discussion", "evidence_quote": "<verbatim excerpt>",
 "rationale": "<one or two sentences>", "suggested_fix": "<a concrete edit>"}
```

Check ids to use: `buried-lede`, `unsupported-claim`, `inconsistent-number`, `uncertainty-reported`,
`limitations-present`, `marketing-tone`, `jargon-undefined`, `acronym-undefined`,
`audience-fit`, `consistent-units`, `disclosure`, `currency`. The last array element is a summary
object with `check_id` `summary` holding a two-sentence assessment and the top three priorities.

Procedure for the judge: find the document's single most important claim and check that it is in
the abstract; list every number and compare repeated quantities; look for hype and for claims
stated as fact with no support; walk the audience's reading and mark where they would stall; then
delete any finding lacking a quote.

## 4. Merge and report

Merge the judge's findings with any deterministic findings (broken links, undefined acronyms found
by a script), sort P0 to P2 then by confidence, and write a report: the verdict, a table of
findings (id, severity, confidence, location, fix), then the details. Recommend; do not edit unless
the person asks. After edits, run the whole audit again and report which findings cleared.

## 5. Test the judge before trusting it

A judge is only as good as its record on known answers. This skill ships a planted-defect
document, a clean control and a scorer:

```bash
python3 "$SKILL_DIR/scripts/score_judge_eval.py" \
  --doc "$SKILL_DIR/assets/judge-eval/planted.md" \
  --key "$SKILL_DIR/assets/judge-eval/planted.key.json" --findings judge_output.json
```

Give the judge `assets/judge-eval/planted.md` and `clean-control.md` (the keys are separate files
it must not read) and score each output. The pass criteria: every planted P0 found at P0 with an
accepted check id and the right section; at least 80 percent of planted P1 and P2; evidence quotes
that appear in the document; no P0 at low confidence; and on the clean control zero P0, at most
one P1 and three P2. Re-run after any change to the prompt. Record the date, model and result in
the report you hand over.

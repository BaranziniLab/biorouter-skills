# Evidence levels and the reviewable format

A report that calls every inconsistency suspected misconduct is of no use. Most findings are rounding slips, missing details and ambiguous captions. A few are serious. Levels say how much the evidence supports without saying why, and they tell the reader what would settle it. Use the lowest level the evidence honestly supports.

**The level marker.** Every finding file has one line that is exactly `Level: N` (N from 1 to 4), and the report's headline is one such line under "Severity headline". `scripts/check_audit.py` reads only this spelling and reports any other as an error, so a finding cannot be missed because it was written differently.

## The four levels

**Level 1. Inconsistent, could be benign.** A small anomaly that may well be a typo, a format difference, a rounding artefact or a disclosed reuse. Examples: the text and a caption disagree on n by one; one missing catalogue number; a p that disagrees with its statistic by a little; two panels that look alike where the resemblance is plausibly biological; a compression artefact that looks like a splice. Record the location, what was seen, why it may be benign and what would resolve it. Ask for the missing piece. Do not escalate.

**Level 2. Anomalous, requires explanation.** A clear deviation from what is expected, with evidence on disk that anyone can reproduce. Examples: a caption n that differs from every other mention; a GRIM failure on data that are confirmed whole numbers; a control panel that is identical across two figures with different stated conditions and no disclosure; a bar chart with no points on a small sample where the spread would change the conclusion. Record the exact location, what is inconsistent and what the authors should explain. Expect a formal reply.

**Level 3. Cannot be resolved with the available materials.** The anomaly is strong, but only raw materials would settle it. Examples: two panels share pixel-level features after a transformation and the source files are needed; a key statistic cannot be reproduced from the supplement and per-replicate values are needed; a data table has a repeated-digit pattern that no ordinary process in the file explains. Record the observation and the specific raw data, file or experiment needed. Pause pending raw data.

**Level 4. Consistent with manipulation or a serious error and requires formal review.** Strong evidence that is very difficult to explain benignly, where a reasonable reviewer would expect a formal look. Examples: a panel pixel-identical to one in the same group's earlier paper describing a different experiment; splice marks at lane edges with a background discontinuity and no disclosure of cropping; recomputed source values that differ from the reported ones by more than any rounding can explain. Record the strongest evidence, the transformation parameters, the closest benign reading and why it does not fit. Even here the report does not say what happened. Whether to consult an editor or an integrity office is the person's decision, and the audit does not initiate it.

## Severity is not a vote

Twelve Level 1 findings are a careless paper. One Level 4 finding is a different problem. The report's headline is the **maximum** level present, not the average and not the sum.

## What every finding must contain

1. The paper identifier (DOI, arXiv id, or "supplied by the person").
2. The location: section, paragraph and page for text; figure, panel and box for images; table and cell for tables.
3. A pointer to the source artefact in the run folder.
4. What was observed, concretely: pixel boxes, line numbers, exact numbers.
5. Why this would not happen under normal conditions.
6. For an image: the transformation (flip, rotation, crop, scale, brightness) with parameters where known.
7. For a number: the recomputation, with formula, inputs, result and reported value, and the rounding allowance.
8. The closest benign explanation and what does or does not support it.
9. The requested raw data: what the authors, or whoever holds it, would supply to resolve it. For Level 2 and above this is the most useful field for the person reading, and the gate fails a finding at that level without it.
10. The level, with a short reason why it is not one lower or higher.

A finding with no source pointer and no requested raw data is not reviewable. Leave it out of the report.

## Language

- Level 1: inconsistent, ambiguous, warrants clarification.
- Level 2: anomalous, requires explanation, not supported by adjacent evidence.
- Level 3: cannot be resolved with the available materials, requires the following raw data.
- Level 4: consistent with manipulation or a serious error, requires formal review.

Never write that something is fraudulent, fabricated, falsified or intentional, and never guess at a person's reasons or conduct. Those are determinations for an institutional process. The gate fails any file that uses them.

## Table

| Level | Trigger | Action for the person to consider |
|---|---|---|
| 1 | Minor inconsistency, plausibly benign | Note it, ask for clarification |
| 2 | Clear deviation, internal evidence is enough | Ask the authors for an explanation and the raw data |
| 3 | Strong anomaly, raw data needed | Wait for the raw data, then decide whether anything goes further |
| 4 | Evidence very hard to explain benignly | Decide whether to consult the journal or an integrity office |

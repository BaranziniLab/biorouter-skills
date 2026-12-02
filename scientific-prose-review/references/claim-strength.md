# Claim strength and edit preservation

Read this when you apply or check a revision, or when a word in the text changes how strongly the author claims something. The script `scripts/check_edit_preserves.py` implements the checks below; this file says what they mean and what to do with a finding.

A language edit may change how a sentence reads. It may not change what the author is entitled to say. Two kinds of change break that rule: a protected token that moved (a number, a citation, a label, a formula), and a claim that got stronger.

## What the script compares

It reads the original and the edited text and compares these items as counts, so moving a sentence is not a change.

| Category | What counts | Level of a difference |
|---|---|---|
| numbers | every numeric token, with its unit or percent sign; thousands separators and minus signs are normalized | error |
| comparators | `p < 0.05`, `n = 612`, and phrases such as "at least 50", "more than 3", "up to 10", "about 40" | error |
| citations | LaTeX keys (`\cite`, `\citep`, `\parencite` and kin), Pandoc keys (`[@key]`), numeric brackets (`[1-3]` equals `[1, 2, 3]`), author-year parentheticals | error |
| references | `\ref`, `\eqref`, `\cref`, `\label`, `{#fig:x}` anchors, and plain labels such as "Figure 2", "Fig. 2", "Table S3", "Section 2.3" | error |
| math | inline and display math, compared with spacing ignored | error |
| protected | terms you name with `--protect`, counted exactly | error |
| negations | not, n't, no, never, without, fail to, lack of and similar words | warning |
| hedges | may, might, could, possibly, likely, suggest, appear, tend to, putative and similar words | warning |
| intensifiers | strongly, markedly, clearly, robustly, substantially, significantly, always and similar words | warning |
| claim | the ladder below, sentence by sentence | upgrade is an error, downgrade a warning |

Each difference is reported as added, dropped or changed, with the line in each file. Run `python3 -I check_edit_preserves.py --help` for the options.

### What the script cannot see

It does not read meaning. It will not catch a swapped subject, a reversed comparison written in words ("higher" for "lower"), a citation that moved to a different sentence, a number written as a word ("three" for "four"), a limitation that was cut, or an interpretation presented as a result. A clean run is necessary, not sufficient: read the edit for those every time.

## The ladder

Claim strength is ordered. A revision may stay on a rung or move down; it may not move up on its own.

| Rung | Name | Typical cues |
|---|---|---|
| 1 | tentative | consistent with, compatible with, suggests, hints at, raises the possibility |
| 2 | association | is associated with, correlates with, is related to, is linked to, co-occurs with |
| 3 | prediction | predicts, is prognostic for, indicates that |
| 4 | contribution | contributes to, plays a role in, is involved in, is implicated in, influences |
| 5 | effect | affects, leads to, results in, drives, induces, promotes, mediates, raises, improves, prevents |
| 6 | causation or demonstration | causes, is causal for, demonstrates that, proves, establishes that, shows that, is responsible for, determines |

The order is a convention and fields differ. "Shows that" is routine for a measured result and a strong claim for a mechanism, and the script cannot tell which; it reports the move and you decide. Descriptive verbs of change (increased, decreased) are not on the ladder, because they usually report what was measured. Transitive forms (raises, lowers, prevents) are, because they usually state what a factor does.

A hedge lowers a claim within its rung: "may cause" sits below "causes". Dropping a hedge is therefore an upgrade even when the cue word stays the same. "These data suggest that X is associated with Y" becoming "X is associated with Y" is a silent upgrade.

### What the evidence must support

Use this when you decide whether to offer a stronger wording as an option. Never apply it yourself.

| Rung | The wording needs |
|---|---|
| 1 | an observation the author can point to |
| 2 | a measured relationship, with the design stated (cross-sectional, cohort, case-control) |
| 3 | a prediction tested on data the model did not fit, with its performance reported |
| 4 | evidence that the factor takes part in the outcome, such as a mediation analysis, a dose-response or a perturbation |
| 5 | a design that supports an effect: randomization, a natural experiment, or a perturbation with a control |
| 6 | the design for rung 5 plus a mechanism or replication the author already reports |

## Reading a finding

| Finding | What to do |
|---|---|
| numbers, comparators, citations, references, math, protected: changed, dropped or added | restore the original token, unless the author asked for the change. If the change is a correction, say so in the change list and let the author confirm |
| claim: upgraded | restore the original rung and hedge. If the stronger wording reads better, offer it as an option and name the evidence it needs (table above) |
| claim: added (a new sentence with a claim cue) | check that the sentence states what the author already said. Remove it, or turn it into a question for the author |
| claim: downgraded | confirm that the weaker wording was intended. A cut that also drops a limitation or a result is a content change, not a style change |
| negations or hedges: dropped | restore them. The edit may have turned "did not differ" into "differed" |
| negations or hedges: added | confirm that the author means the softer or negated claim |
| intensifiers: added | take the word out unless the author used it elsewhere for the same result. "Strongly linked" says more than "linked" |
| intensifiers: dropped | confirm the author wanted the softer wording; "significantly" may be a statistical term the sentence needs |

The script does not skip quotations, code or tables, so a change there is reported too; a quotation from another author should not have been edited at all. Pass `--skip-references` to leave the reference list out, since a revision of the prose does not touch it.

## Exit status

| Code | Meaning |
|---|---|
| 0 | nothing tracked differs |
| 1 | at least one error-level finding |
| 2 | usage or file error |
| 3 | only warning-level findings |

Treat 1 and 3 as "read before accepting the edit". Treat 2 as "the check did not run", never as a pass.

## Source

The ladder and the two tiers of what an edit must preserve (exact tokens, then meaning) are adapted from the preservation rules of the sci-ssci-polishing skill in Yila-AI's Awesome Research Skills (Apache-2.0), rewritten and extended for Biorouter. See `LICENSE-UPSTREAM`.

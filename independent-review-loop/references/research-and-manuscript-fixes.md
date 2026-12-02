# Fix rules for research and manuscript modes

## Research mode: what counts as a fix

The reviewer's job is to find what is wrong. Yours is to repair it honestly, and a fix that makes a reviewer comfortable and the work less true is not a fix.

Legitimate fixes:

- **Narrow the claim** to what the evidence supports: the population, the effect size, the word "causes" down to "is associated with".
- **Run a sensitivity analysis** and report it in full, whichever way it comes out, next to the original result.
- **State a limitation** where the work cannot be repaired, in the text where a reader will meet it.
- **Correct an error**: a wrong number, a leaking split, a mismatched label, a missing control that already exists.

Rules around them:

- An analysis added after review is exploratory unless it was preregistered or fixed in the written plan before the data were seen. Label it as exploratory and report it beside the original, never in place of it.
- Record every attempt in the ledger, including ones that did not help.
- Never tune thresholds, exclusions, models, seeds, subsets or outcomes until the reviewer is satisfied. A change to the analysis made after seeing a finding is a post hoc change and is reported as one.
- Before you tell the reviewer that a concern cannot be addressed, try the two legitimate routes above (narrowing, then a stated limitation), then concede narrowly and say what damage remains.
- Never invent a source. A citation you add is checked with the reference verifier in `claim-evidence-integrity` before it stays.
- Include the negative results and the failed attempts. Do not hide a weakness to raise a score.
- Extra compute or external data a fix would need is flagged for the person, not assumed.

## Manuscript mode

The reviewer is a referee. The loop revises the text so that claims match evidence and the prose is clear. It never changes what the work found.

- **Calibrate in both directions.** Narrow a claim only where its scope or strength goes beyond the evidence. Do not add hedges to a supported result. Flag stacked hedges, self-defence ("we do not claim") and limitation text outside the limitations section as writing defects to remove. Keep a scope qualifier that makes a claim true.
- **Tone fixes never change facts.** Numbers, sample sizes, cite keys, reference labels, inline math, negations and the strength of each claim stay as they are unless a finding about the evidence says otherwise and the person agrees.
- **Edit preservation.** After every round's fixes, compare the original and the edited text. When the edit-preservation check in `scientific-prose-review` is installed (its `scripts/check_edit_preserves.py`), run it by its absolute path and report what it lists as added, dropped or changed: numbers, cite keys, reference labels, inline math, negations and hedges. Until it is installed, make the same comparison by hand and say that you did.
- **Frozen parts.** The person may freeze sections, files, tables or numbers. Check each proposed edit against that list before applying it. A fix that touches a frozen part is not applied. It is recorded as rejected by the freeze, the finding stays open and the person is told at the next checkpoint.
- **Citations.** Add none from memory. Verify each with the reference verifier in `claim-evidence-integrity`, and mark one you cannot verify as unverified.

At the end, run `claim-evidence-integrity` on the final text, as the main skill says.

# Editing mode: cleaning an existing draft

Use this when someone hands over a draft (a paper section, an abstract, a rebuttal, a report) and wants the machine-writing patterns taken out. It adapts the audit-then-rewrite process of AIScientists-Dev's academic text editor (MIT), in Biorouter's own words, with the preservation check of the scientific-prose-review skill.

## Before you start

1. Note the document type (paper, abstract, report, proposal, lay text) and the venue or reader. A proposal follows the boundary in SKILL.md section 6.
2. Ask for a writing sample only if the person wants their own voice matched (see "Voice matching"). Otherwise write clean, plain, venue-appropriate prose.
3. Save the original text unchanged. Every check below compares against it.
4. Never edit a quotation, a reference list, a figure legend's data, code, or an AI-use disclosure statement.

## Step 1: Audit, without editing

Return a table before you touch the text:

| Location | Pattern | Tier | Proposed fix |
|---|---|---|---|
| Para 2, sentence 1 | significance inflation ("a pivotal step") | P1 | state what the step changes, with the number |

Add a short list of every empirical claim and its evidence status: backed by a number, table, figure or citation in the text; backed elsewhere (say where); or not backed. A verb stronger than its evidence is a P0 finding. If the person asked for detect only, stop here.

## Step 2: Edit with paragraph parity

- Same structure. If the draft has five paragraphs, the edit has five, in the same order, covering the same ground. Do not merge, drop or add a paragraph, and do not add a new claim.
- Every number, unit, statistic, citation key, gene, drug and assay name, equation, hedge and stated limitation survives. Change the words around a claim, never the claim.
- Replace a vague claim with the specific one only when the specific fact is in the draft or the author gave it to you.
- Leave a technical term alone when it names a defined thing (SKILL.md section 3).
- Use the dash rule: no em dash as punctuation; offer a comma, colon, parentheses or a new sentence.

### Placeholders, not inventions

When a fix needs a fact the draft does not give, write a visible placeholder and list it for the author:

- `[effect size and interval from Table 3]` in place of "a large effect"
- `[citation needed: source for the prevalence figure]` in place of "studies show"
- `[comparator]` where "better" has no baseline

Never fill the gap with a plausible number, a made-up reference or a guessed sample size. A placeholder the author sees is a better edit than a fluent sentence that is wrong.

## Step 3: Check the edit against the original

Run the shared script from the scientific-prose-review skill, by its absolute path in the installed skills folder:

```
python3 -I <skills folder>/scientific-prose-review/scripts/check_edit_preserves.py ORIGINAL EDITED
```

Add `--protect TERM` for each gene, drug, assay or other term whose count must not change, and `--skip-references` when the file ends in a reference list. Exit code 0 means clean, 1 means errors, 2 means it did not run, 3 means warnings only. Read every finding:

- A number, citation, reference label or equation added or dropped is an error to fix, not to explain away.
- A hedge dropped or a claim-strength upgrade is a meaning change. Restore the original unless the author asked for it.
- If the script is not installed or cannot run, say so plainly and do the same comparison by hand, line by line, and label the result "checked by hand".

The script finds changes in tokens and cue words. It cannot see a reversed comparison written in words, a swapped subject, or a citation moved to a different sentence, so read the changed sentences yourself too.

## Step 4: Report

Return the cleaned text, then a change log grouped by pattern:

- Patterns removed, with a count per pattern (for example "significance inflation: 4; filler transitions: 7; clause-stacked sentences split: 3").
- Claims softened or given an evidence pointer, and any left unbacked for the author.
- Placeholders inserted, as a list.
- Technical terms deliberately kept.
- The check result: the script's exit code and findings, or "checked by hand".
- A statement that numbers, equations and citations are unchanged, made only when the check supports it.

## Voice matching (optional)

If the author gives one or two of their own earlier papers, read a sample and note sentence rhythm, how they open sections, where they hedge, their notation and recurring phrasings, and match those habits. Match the habits, not the sentences: never copy a sentence from their writing into the edit, and never present the result as a sample of theirs. With no sample, use the venue's register: terse and results-first for a methods venue, more expository for a general-science journal.

## What editing mode never does

- It never changes or hides a disclosure of AI use. If the venue requires one and the draft has none, tell the author it is theirs to add.
- It never tunes text to lower a detector's score or checks it against a detector.
- It never invents evidence, funding, partners, letters or preliminary results.

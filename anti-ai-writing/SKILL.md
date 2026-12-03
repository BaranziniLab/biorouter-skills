---
name: anti-ai-writing
description: "Finds and removes the stock patterns that make prose read as machine-written, in articles, summaries, reports and scientific text. Use it before writing prose, and whenever someone asks to tighten, de-pad, or clean up a draft that sounds generic, inflated, over-hedged or over-claimed. It has two modes: detect only (report what it finds, change nothing) and rewrite (edit a draft with an audit first, equal paragraph structure, a change log, and a check that no number, citation or hedge moved). Technical senses of common words (robust regression, statistically significant, pivotal trial) are left alone, and the author's required AI-use disclosure is never touched. Not for grant strategy or peer review of the science."
license: Apache-2.0 AND MIT
user-invocable: true
metadata:
  version: "1.2.0"
  origin: "adapted"
  credit: "Adapted from academic text editor by AIScientists-Dev (MIT) and 1 more."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

<!-- Adapted for Biorouter in part from the academic text editor skill of AIScientists-Dev (MIT, its Layers 1 to 3 and 5, Process and Output) and glebis/claude-skills de-ai (MIT, its diagnosis levels, register table and stop rules), rewritten in Biorouter's own words with the changes stated in LICENSE-UPSTREAM. The detect and rewrite modes, the severity tiers by density, the technical-term exemption, the dash rule and the grant-proposal boundary are written for Biorouter by the Baranzini Lab. See LICENSE-UPSTREAM. -->

# Anti-AI Writing

Machine-written prose has recognizable habits: inflated importance, hollow verbs, padding, claims without a source, and a smooth sameness. This skill finds those habits and removes them. It is a writing-quality tool. It is never a verdict on who wrote a text, and it has no goal of passing a detector.

## What this skill will not do

- It does not aim at an AI-detector score, and it never sends text to a detector or a rewriting service.
- It never removes or hides an AI-use disclosure. Journals, funders and institutions that require one are owed it, and writing it is the author's duty. If a draft has a disclosure statement, leave it exactly as written. For what to say and where, see `authorship_ai_confidentiality.md` in the scientific-manuscript-writing skill.
- It never invents. When the draft lacks a number, a source or a detail, mark the gap (`[number from Table 2]`, `[citation needed]`) and ask the author. See "Placeholders, not inventions" in `references/editing-mode.md`.
- It never reads or writes the clipboard.
- Finding a pattern is a signal, not proof of AI authorship. People write on autopilot and in a second language, and produce the same shapes. Do not use a finding to accuse anyone.

## Choose a mode

| Mode | Say | What happens |
|---|---|---|
| **Detect only** | "scan", "audit only", "list the machine-writing habits in this" | Report findings by severity with the quoted text. Change nothing. |
| **Rewrite** | "clean this up", "tighten", "rewrite", or a draft with no instruction | Audit first, then edit, then check, as in `references/editing-mode.md`. |
| **Before writing** | Loaded while you write new prose | Use sections 1 to 3 as a checklist while drafting, so the text starts clean. |

If the person does not say, rewrite a short passage and detect-only a long one, and say which you did.

## 1. Severity by density

A single instance of a stock word is weak evidence. Count instances in the passage and rank by how much they cost the reader.

| Tier | What it is | Action |
|---|---|---|
| **P0, fix always** | Anything that misleads or leaves a trace of the tool: an invented or unsourced specific, "studies show" with no study, a verb stronger than the evidence ("proves", "demonstrates" for one observational study), a chatbot leftover ("As an AI", a knowledge-cutoff remark, a bracketed prompt, a placeholder left in) | Fix, or flag for the author when the fix needs facts you do not have |
| **P1, fix when it repeats** | Patterns that signal padding: inflated significance, hollow verbs for "is", "not just X but Y", filler transitions, formulaic openers, present-participle tails, vague attribution, clause-stacked sentences | Fix when 3 or more instances of one family appear in about 500 words, or 5 or more across families. A lone instance is usually fine |
| **P2, polish** | Single stock words, a lone triad, a tidy closing line, legacy markers (below), em dashes | Report in a full audit only. Do not rewrite a paragraph for a P2 alone |

Report P0 and P1 on a quick pass, all three tiers on a full audit.

### Legacy markers

Some indicators were common in older model output and are much rarer now. They still help find old unedited text, but a clean text proves nothing, and their absence is not a pass.

- Brochure language ("nestled", "breathtaking", "rich cultural heritage", "commitment to excellence").
- The 2023 vocabulary spike ("delve", "tapestry", "testament to", "intricate", "meticulous", "underscore").
- A closing section that only restates the opening, and a "Challenges and Future Prospects" block added by habit.
- Knowledge-cutoff remarks.

Rank these P2 unless they pile up (P1) or sit beside an invented claim (P0). Do not spend a rewrite on them when the text is otherwise specific and sourced.

## 2. The patterns

### Inflated importance and empty emphasis (P1)

Cut words that say something matters instead of showing it: "pivotal", "crucial", "groundbreaking", "paves the way", "opens new avenues", "sheds light on", "of paramount importance". State what the work did or changed, with the number. "This work removes one failure of earlier methods: drift over long runs (Section 4)."

### Hollow verbs and fake analysis (P1)

"Serves as", "stands as", "marks", "represents", "boasts" usually mean "is" or "has". A trailing participle ("..., highlighting the importance of X", "..., reflecting a broader trend") gestures at a point and does not make it. State the point or cut the tail.

### Structural habits (P1)

- "Not just X, but also Y" answering a claim nobody made. Make the point directly.
- A triad used for rhythm when two or four items are the true count.
- "Despite recent advances, X faces challenges" as a formula. Name the challenge.
- Elegant variation: three names for one thing in one paragraph. In scientific text a changed name reads as a changed thing, so keep one term per concept.
- A section that ends on vague optimism, or restates what was just said.
- Filler transitions ("Additionally", "Moreover", "It is worth noting that", "In conclusion") opening consecutive sentences. Let the logic carry, or state the logical relation ("because", "but", "so").
- Sentences that stack three or four clauses with "which", "that", "while". Split them: one idea each.

### Sourcing and specificity (P0 when invented, P1 when vague)

- Never write "researchers say", "studies show", "experts argue" without the study. Name the paper and year or cut the claim.
- Replace vague magnitude ("a large improvement") with the number, the unit and the comparator.
- Hedging by vagueness ("somewhat", "relatively", "to some extent"): quantify or cut. Keep evidence-tied hedges (see section 3).

### Voice checks before you finish (P1)

Did the text open by defining the topic, address "the reader" in a non-conversational document, defend itself in advance, end with a summary the format did not require, or add a disclaimer nobody asked for? Remove those.

## 3. What to keep: technical terms and honest hedges

Many words on any stock-word list are ordinary technical terms. Do not flag or change a word when it names a defined thing or a stated test.

| Keep | Because |
|---|---|
| robust regression, robust standard errors, robustness check | a defined method |
| statistically significant at a stated test and threshold | a result, not praise |
| pivotal trial, comprehensive metabolic panel, comprehensive geriatric assessment | the standard name |
| fitness landscape, adaptive landscape, epigenomic landscape | a term of the field |
| dynamic range, dynamic contrast-enhanced, dynamic programming | a defined property |
| key-value store, key residue, vital signs | a technical sense |
| experimental paradigm, drug synergy (with its reference model), microbial ecosystem | a term of art with a stated referent |
| "serves as the negative control", "marks the cell type" (marker genes, histone marks) | a literal role |

The test: can the word be replaced by a plain term without losing a defined meaning? If not, keep it. When in doubt, ask the author. A flagged word in a quotation, a title, a gene or drug name, a reference or code is left alone.

Also keep, in scientific text:

- Hedges tied to evidence ("suggests", "is consistent with", "may indicate", "we hypothesize"). Never turn "suggests" into "shows" to sound firmer; that adds an over-claim.
- Passive voice where the actor is irrelevant ("Reads were trimmed with the default adapter list").
- "We" in first-person plural, defined terms, named methods, equations and symbols.
- Every number, unit, dose, statistic, citation key, gene, drug and assay name, and every stated limitation. Edit the wording around them, never the claim.

For biomedical before and after pairs and the register of a paper, see `references/academic-register.md`.

## 4. The dash rule

Do not use the em dash (U+2014) as punctuation, and do not recommend one. Where a draft has one, offer a comma, a colon, parentheses, or a new sentence, whichever keeps the meaning, and let the author choose. Leave dashes inside quotations, numeric ranges and compound terms (the en dash in a range such as "5 to 10", the hyphen in "well-known") alone. This is the same rule as in the scientific-prose-review skill, so a draft edited by both is held to one standard.

To list the dashes in a file for review, search for the two code points with a plain pattern search (for example `rg -n '\x{2014}|\x{2013}' file.md`) and read each hit; do not run a blanket replace, because a range, a quotation or a code comment may be correct. How often em dashes appear says something about style and nothing reliable about who wrote the text.

## 5. Editing a draft (rewrite mode)

Follow `references/editing-mode.md`. In short:

1. **Audit before editing.** List each finding with its location, tier and the proposed fix, and each empirical claim with its evidence status. Do not edit yet.
2. **Edit in place with paragraph parity.** Same structure, the same number of paragraphs, every claim, number and citation preserved.
3. **Check.** Run the edit-preservation script from the scientific-prose-review skill on the original and the edit, and read the findings.
4. **Report.** Return the text and a change log by pattern, with what was left alone and why.

For a short text, the six-level diagnosis and register table in `references/rewrite-workflow.md` apply as the working method; it also holds the stop rules for when to ask first. For a draft in Russian or German, see `references/other-languages.md`.

## 6. Boundaries with neighbouring skills

- **scientific-prose-review** line-edits for clarity and concision whoever wrote the text, and owns the edit-preservation script used here. This skill removes AI patterns. The dash rule is shared.
- **grant-funding-strategy** plans and reviews proposals against a funding call. In a proposal, vision and ambition words are the genre: keep "long-term goal", "transformative" or "pioneering" when a named footing backs them (preliminary data, a prior result, a collaborator, a staged plan), and flag them when it does not. Do not flatten a proposal's vision to paper-style caution, and do not invent footing.
- **claim-evidence-integrity** checks that a claim matches its source and numbers. This skill only finds claims with no source named and passes them to the author.
- **manuscript-peer-review** judges the science as a referee. This skill never judges the science.
- **scientific-manuscript-writing** plans the argument and structure of a paper. This skill cleans the sentences.
- **plain-language-science-communication** sets reader and limits for lay texts.

## 7. Pre-submission checklist

```
[ ] No invented specifics; every gap is a placeholder the author can see
[ ] No claim with a vague source ("studies show") left unnamed
[ ] No verb stronger than its evidence
[ ] P1 families under the density threshold, or each instance is justified
[ ] No chatbot leftovers, cutoff remarks or bracketed prompts
[ ] Technical senses of flagged words kept
[ ] No em dash used as punctuation
[ ] Numbers, units, citations, hedges and limitations unchanged (script run on a rewrite)
[ ] AI-use disclosure, if the draft has one, untouched
[ ] Same number of paragraphs as the original
```

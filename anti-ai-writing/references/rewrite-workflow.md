# Rewrite workflow, register table and stop rules

This is the working method for rewriting a short text. It adapts the diagnosis levels, register table and stop rules of the de-ai workflow in glebis/claude-skills (MIT, Gleb Kalinin), rewritten for Biorouter and changed so that a scientific text keeps every fact. Its stock "make it less predictable" and "allow imperfection" steps are not used: they trade accuracy for a different surface, and they have no place in research writing.

## Phase 1: Context

Ask only what changes the edit, and skip the questions when the text and request already answer them:

- Who reads it, and why was it written (inform, persuade, document, report)?
- What must stay exactly as written (facts, citations, terms, a required phrasing)?
- May the structure change, or only the sentences?

## Phase 2: Diagnose at six levels

| Level | Look for |
|---|---|
| Structure | Paragraphs of uniform length, symmetrical sections, list after list, a summary after every section |
| Sentence | Uniform length and complexity, no short sentence anywhere, three clauses chained by "which" and "while" |
| Words | Stock vocabulary and filler (SKILL.md section 2), after the technical-term exemption |
| Voice | Flat confidence everywhere, no place where the author commits or doubts |
| Argument | Meta-signposting ("here is the key point"), a question answered at once, a false either-or, over-explaining |
| Sourcing | Claims with no source, magnitudes with no number, verbs stronger than the evidence |

Record findings by level before editing. The sourcing level is where P0 problems live.

## Phase 3: Rewrite

For each finding, apply the smallest edit that removes the pattern and keeps the fact: say the plain thing, split the long sentence, replace the vague claim with the specific one the draft already holds, cut the signpost. Vary sentence length because the content calls for it (a short sentence for a short fact), not as a disguise. Do not add opinion, humour, first-person asides or "personality" to scientific text. For research writing, neutral and precise is the natural voice.

## Phase 4: Register table

Match how hard you edit to the kind of text.

| Register | How to edit | What stays fixed |
|---|---|---|
| Scientific paper, abstract, rebuttal | Remove padding, signposts and filler; split stacked sentences; give claims their number or source | Every number, unit, dose, statistic, citation, gene, drug and assay name; every hedge and limitation; defined terms; equations. Change wording, never claims |
| Technical or methods text | Cut stylistic tells only | Terminology and exact procedure, parameters and versions |
| Clinical or regulatory text | Report patterns and propose edits; make none that touch a dose, threshold, contraindication or eligibility rule without the author | All of the above, plus warnings and required statements |
| Grant proposal | Keep vision and ambition words that a named footing backs; fix vague importance and unbacked ambition | Preliminary data, aims, budgets, the team's real record |
| Report, memo, lay text | Cut padding and brochure language; allow a plainer, warmer voice if the author wants it | Facts and figures |
| Essay or opinion | A stronger voice is allowed here, because the author owns the opinion | The author's actual positions |

## Phase 5: Re-run the checklist

Read the result against the SKILL.md checklist, then run the edit-preservation script (editing-mode.md, step 3). If the new text still trips a P1 family at its threshold, edit again once. If the text is already clean, say so and make only minor edits, or none.

## Stop rules: ask first, do not guess

Stop and ask the author when:

- A change could alter meaning: quote the sentence and the two readings ("This could mean the rate fell or that the count fell; which?").
- A technical term would be replaced: ask "Keep 'X' or use another word?" The default is to keep it.
- The text is too generic to edit without inventing detail: ask two or three targeted questions, or insert placeholders.
- The language is unclear or mixed: ask which language to edit in.
- A statement looks like a required disclosure, a warning, a consent line or a legal statement: leave it and say you left it.

## Output

Default: the revised text, then the short change log from editing-mode.md. If the text already reads as careful human writing, say that and list only the minor edits.

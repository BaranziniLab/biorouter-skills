<!-- Biorouter addition: written for this skill, not part of sciwrite. -->

# Polish mode

Polish mode edits the language of a draft and returns revised text, not a
report. Use it when the author asks to "polish", "fix the wording", "tighten
this" or "make it read well" and wants the result back. It runs the same
passes as a review, but it applies the changes it can make safely and turns
everything else into proposals.

## The two classes of edit

Every edit belongs to one of two classes, and the class decides what you do.

**Class 1, safe edits.** The meaning, the strength of every claim and every
fact are exactly what the author wrote. Make these directly:

- grammar, agreement, articles, plurals, tense slips, punctuation
- word order and a plainer word for the same thing
- cutting clutter that adds no content ("in order to" to "to")
- resurrecting a smothered verb, when the actor and the object stay the same
- a clearer pronoun reference ("This shows" to "This gap shows")
- consistent spelling variety and a term already defined by the author

**Class 2, meaning-risk edits.** Anything that could change what the text
claims, how strongly it claims it, who did what, or how a reader would weigh
the evidence. Never make these silently. Leave the author's text in place and
write the change as a proposal with the original, the proposed wording, and
one line saying what might change. The table below lists the usual cases.

| The edit | Why it can change meaning |
|---|---|
| Changing a verb of strength ("suggests", "shows", "causes", "may") | Alters how strongly the claim is made |
| Removing or adding a qualifier ("in this cohort", "approximately", "often") | Widens or narrows the claim |
| Turning passive into active when the actor is unclear | Names an actor the text did not name |
| Merging or splitting sentences that carry a condition or a contrast | A condition can attach to the wrong clause |
| Moving a modifier or a negation | Changes what it applies to |
| Replacing a technical term with a plainer word | The two may not mean the same |
| Changing a number, unit, range, sign or p value, even to fix a typo | A typo and a result look alike |
| Deleting a sentence, a hedge or a limitation | Removes content |
| Reordering clauses that give a sequence or a cause | Changes the implied order |
| Anything in a quotation, an equation, a citation or a protocol step | Not the editor's text |

When you cannot tell which class an edit falls in, it is Class 2.

## Before you edit: the lock list

Read the passage once and write down what must come out unchanged: every
number with its unit, p value and interval, every citation key or reference
number, every quotation, every name of a method, gene, dataset or software,
every defined abbreviation, and every equation and label. After editing,
compare against the list. Where a script is available in this folder
(`scripts/check_edit_preserves.py`), run it on the original and the edited
text; otherwise do the comparison by reading both versions side by side.

## Defaults

- **Light touch first.** Prefer the small edit to the large one, and no edit to
  a small one. If the author's sentence is clear, leave it.
- **No new content.** Add no result, number, citation, method name, mechanism
  or comparison. Where the text lacks something, leave a placeholder such as
  [main result] or [citation needed] and say so.
- **Keep the voice.** If the author hedges, keep the hedge. If the author uses
  the first person, keep it.
- **Structure is not polish.** If the problem is the order of ideas, say so and
  offer a reverse outline instead of rewriting sentences.
- **Keep the author's spelling variety**, and leave quotations alone.

## What you return

1. The polished text, with every Class 1 edit applied and every Class 2 edit
   left as the author wrote it.
2. A proposals list: each Class 2 edit with its location, the original, the
   proposed wording, and a one-line reason that names what might change.
3. A short change log, grouped by kind (clutter, verbs, grammar, terminology),
   with counts. The author should be able to see what happened without
   reading every line.
4. One line confirming that the lock list was checked, and what it covered.

If the author wants to accept proposals one at a time in an editor, use apply
mode (see apply-mode.md).

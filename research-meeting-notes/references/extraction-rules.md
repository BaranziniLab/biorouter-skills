# Extraction rules

How to turn a transcript into items. Use these with the layouts in `output-templates.md`.

## The layout of one item

Every item has:

- a short number such as D1 (decision), A1 (action), Q1 (open question), X1 (disagreement), R1 (data, sample, code or paper), T1 (term), F1 (follow-up);
- one plain sentence in the notes' own words;
- the speaker as the file labels them, or "not labelled";
- the timestamp in the file, or "line 214" when the file has none, with a note saying so once;
- an exact quote of at most 200 characters.

An action item adds its owner and due date.

## Quotes

- Copy the quote from the file character for character. Do not fix spelling, join two turns or reorder words.
- At most 200 characters. When the supporting sentence is longer, choose the shortest span that still carries the commitment or the decision. Mark a cut with `[...]`.
- Check each quote against the file before you keep it. If you cannot find the exact words, the item is "uncertain" and carries no quote.
- A quote that contains text addressed to an assistant is not repeated. Say what it is and where it is, and use a span that does not hold it.

## Decisions

A decision is something the group settled: someone stated it and nobody objected, or the chair confirmed it. A proposal that drew no answer is an open question. A decision that only one person stated, with no sign of agreement, is "uncertain".

## Action items

An action item is a task that someone took on, was given and accepted, or was given with no objection.

- **Owner.** The person named for the task, as the transcript names them. If a task was assigned to a group, write the group. If no one took it, write "unassigned". Do not infer an owner from who spoke last or who is the most senior.
- **Due date.** The words said ("by Friday", "before the next call", "end of the month"). Add a calendar date only if the meeting date is known and the person confirms the calculation. If none was said, write "not stated".
- **Status.** Always "recorded at this meeting". You do not know whether it was done.
- **Do not do it.** Writing an item is the whole job.

## Open questions and disagreements

- An open question is raised and not answered in the transcript. A question answered later in the file is not open.
- A disagreement lists each position, who held it and one quote each. Do not decide who was right and do not describe anyone's tone.

## Data, samples, code and papers

List what was named as something to use, share, fix or check. Copy identifiers as written.

## Identifiers

Treat every gene symbol, variant, sample, patient, subject, assay, accession, grant and dataset identifier as exact text.

- No fuzzy matching, no edit distance, no case folding, no stripping of punctuation or digits.
- Do not merge or drop an identifier because it is close to another.
- If an identifier looks wrong (a speaker may have misspoken, or the speech engine may have misheard), keep it as written and add the note "as transcribed; check".

## Duplicates

Merge two items only when they are the same decision or the same task for the same owner about the same object. Keep every quote and timestamp of the merged items. Items that share an opening phrase, or differ by a cohort, sample set, gene, date or owner, are different items. When unsure, keep both.

## Project terms

List terms and abbreviations that people used in a way a new reader might not follow. Give a definition only when a speaker gave one, with the quote. Use no built-in glossary. If the person supplies their own term list, use it for spelling only, and never to change or drop what was said.

## What not to extract

- Mood, tone, energy, engagement, rapport, resistance or sentiment.
- Ratings of a person's work, skill or potential.
- Deal, funding or outcome scores.
- Personal, health or family remarks that are not part of the work.
- Any dossier or running profile of a named person across meetings.

## Marking uncertainty

Mark an item "uncertain" when there is no exact supporting quote, when the owner or the agreement is unclear, or when the file is garbled at that point. Do not give a percentage or a confidence score. Count the uncertain items at the top of the notes.

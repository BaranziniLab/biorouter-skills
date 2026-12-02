# Accessibility and the final check

Plain text is only plain if everyone can get to it. Build access in as you write, then run the check at the end.

## Text and structure

- **Headings in order** (one title, then second-level sections), so a screen reader can move through them. Do not pick a heading level for its size.
- **Short paragraphs and lists** where the content is a list.
- **Links that say where they go.** "Read the paper in the journal", not "click here".
- **Write out acronyms** the first time and use as few as you can.
- **Dates and numbers in one style** through the text.
- **Language set** on web and document files when the format allows it.
- **A text version** of anything that is a graphic, a PDF scan or an image of text.

## Figures and alt text

Alt text says what the figure shows and why it matters, in one or two sentences.

- Say the point: "Bar chart. Falls were less common with the programme, 12 out of 100 people compared with 20 out of 100."
- Do not start with "image of" or "chart of".
- Give the numbers if the figure's message depends on them, or put them in a nearby table.
- Decorative images get empty alt text.
- A complex figure gets a short alt text and a longer description in the text or a table.
- Never put information only in colour. Use labels, patterns or direct text as well.
- Check contrast between text and background.

## Plain tables

- A header row and, if needed, a header column.
- No merged cells, no empty cells used for layout, no nested tables.
- A caption or lead-in sentence that says what the table shows.
- Units in the header, and the same number of decimal places in a column.
- If a table has more than a few rows and columns, ask whether a short list of sentences would work better for this reader.

## People-first and fair wording

- Name people before conditions: "people with diabetes", not "diabetics". Some communities prefer identity-first wording, such as "autistic people" or "Deaf people". Follow how the group describes itself and check with its members when you can.
- Do not describe a group only by its deficits or its risk. Say what the study found about the group and what it did not examine.
- Check that a title or lead sentence does not blame a group for a result. Put the finding on the exposure or the system, as the paper does.
- Say who was left out of the study. A summary that is silent on who was missing reads as if the result holds for everyone.
- Pick example people, places and comparisons that the intended readers will recognise and would not find stereotyped.
- Terms change. If you are unsure of the current preferred term for a group, say so in the hand-back and ask the author or the community contact.

## Audio and video

- Captions on any video, and a transcript.
- Describe key visual information in the voice-over.
- Do not rely on sound or motion alone.

## Translation and cultural fit

- Plain language in English does not become plain language in another by machine translation. Use a qualified translator for health content and check with members of the group.
- Test examples and analogies with the group. A familiar comparison in one place may mean nothing elsewhere.

## Final check

Run these in order and fix what they find.

1. **Claim table complete.** Every claim in the text has a row; no row is missing a source location.
2. **No new numbers.** `number_trace.py` lists nothing unexplained. Each derived number is marked and shows its inputs.
3. **Evidence-strength match.** Each verb fits the design (see `uncertainty-and-causal-language.md`).
4. **Limits present.** The design, who was studied and the main limit are in the first third of the text.
5. **No advice.** No "you should", no dose, no diagnosis, no safety verdict. A line to the care team is present for patient text.
6. **Reading level.** `readability_check.py` is at or under the target, or the reason it cannot be is noted. For patients and communities, plan a read-back with a few people.
7. **Accessibility.** Headings, links, alt text, tables and contrast are as above.
8. **Names and quotes.** No invented quote or source, no identifiable participant, and a named person has approved each quote.
9. **Fair wording.** People-first or group-preferred terms, and the people left out of the study are named.
10. **Format verified.** The venue's current rules were read, or the draft says "format not verified".
11. **Approvals listed.** The hand-back says who must read it: the corresponding author, the press office, a clinician, a community board.

Say plainly in the hand-back what the checks cannot see: whether readers understood, whether the claims match the paper's meaning, and whether the venue's rules have changed.

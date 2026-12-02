# Talk assurance and deck polish

Use this when a talk or deck must be right, not only well designed: a conference oral, a defense, a grant panel, an anonymous submission, or any deck whose numbers and claims someone will check. It adds a script and Q&A, claim and number checks across slides, notes and script, an anonymity scan, notes integrity, and a per-slide polish pass. The structure is adapted from the paper-slides, paper-talk and slides-polish skills in ARIS (wanshuiyin, MIT) and the deck checker in anthropics/financial-services (Apache-2.0); the checks and the script `scripts/deck_tools.py` are written for Biorouter (see Credits).

Set `SKILL_DIR` to the skill directory. `deck_tools.py` uses only the Python standard library, reads `.pptx` directly and needs no python-pptx and no PyMuPDF: `python3 -I "$SKILL_DIR/scientific-slides/scripts/deck_tools.py" <command> DECK`.

## Pick the assurance level

| Level | Do | Use when |
|---|---|---|
| draft | outline, deck, notes, script | a practice talk |
| polished | draft plus the per-slide polish pass | a lab meeting, a workshop, a default conference talk |
| checked | polished plus the claim, number, citation and anonymity checks and the export check | a top-venue oral, a defense, an anonymous submission, a clinical or regulatory audience |

The level sets which checks run, not how carefully each one is done. Say the level you ran in the final report. Never call a deck "checked" if any check below was skipped or could not run.

## Rules that hold at every level

1. The source paper or thesis is read-only.
2. The original deck is never edited. Polish writes a new versioned copy (`talk_v2.pptx`), and the original stays as the rollback.
3. Speaker notes are byte-stable through polish. Compare them before and after (below).
4. No new content. Every slide word, note, script line, number, citation, name and result is either in the source or supplied by the person. Polish changes size, position, spacing and wording only to shorten it, never to add a claim.
5. Slides are not added, dropped or reordered unless the person says so.
6. A style reference (a deck or paper whose look you were shown) guides weight and rhythm. Never copy its prose, titles or notes.
7. The reviewer of a deck is a different agent from the one who built it, and starts from the files.
8. Anonymity fails closed: if a fix would put a real title, count, link or name where a placeholder stands, stop and ask.

## Outline first

Agree the outline before building. Per slide: a title that states the point (a claim, not a topic), one idea, short fragments rather than sentences, the figure or equation, the seconds budgeted, a transition cue, and a one to three sentence note seed. Slide counts by length: a 3 to 5 minute poster talk 5 to 8 slides; 5 to 8 minutes 8 to 12; 15 to 20 minutes 15 to 22; 30 to 45 minutes 25 to 40. A figure slide gives the figure at least 60 percent of the area. Open with the problem, not "In this paper we". Body text 20 pt or larger, titles 28 pt or larger, footnotes 14 pt or larger, and page numbers no larger than 16 pt.

### Action titles and a titles-only storyline

An action title is a short sentence with a verb and the result: "Drug X cut relapse by 40 percent in the validation cohort", not "Results". After drafting, read the titles alone, in order. They should tell the whole argument. Run `deck_tools.py titles DECK`: it lists every title and flags a missing one, a repeat, a title under four words (usually a topic label) and one over twenty. The flags are prompts for a person, not a verdict. A short title can be right ("Aims") on a section slide; a long one can be the claim.

## Script and Q&A

Write `TALK_SCRIPT.md` as the full text to read aloud, one section per slide with a time range and the transition cue, then a time budget table (slide, topic, seconds, cumulative) that adds up to the allotted minutes. Speaker notes are short reminders; the script is the manuscript for rehearsal. Both stay inside the source: if the paper does not say it, the script does not say it.

Then write the questions this audience is likely to ask about the main result, and answer each from the paper with the comparison, figure or assumption that supports it. A theory seminar asks about assumptions and proof steps; a clinical audience asks about the cohort, missing data and generalisation. Add the three hardest questions, including one about a limitation the paper admits. Mark any answer the paper cannot support as "not in the paper" and tell the person.

## Checks across slides, notes and script

Claims hide in what is spoken. Check all three texts, not only the slides.

1. **Claim audit.** List every claim on the slides, in the notes and in the script, with the source location. Run `claim-evidence-integrity` on the list. Verdict per claim: PASS, WARN, FAIL, NOT_APPLICABLE, BLOCKED (could not check), ERROR (the check broke). Only PASS and NOT_APPLICABLE count. A FAIL, BLOCKED or ERROR on any claim means the deck is not "checked".
2. **Citations.** Every citation on a slide is in the paper's reference list, and each one resolves (DOI or publisher page). Do not add a citation the paper does not have.
3. **Numbers across slides.** `deck_tools.py numbers DECK` groups the numbers by the words just before them and prints each label that has two different values. Treat the output as candidates: read both slides. Then check by hand what the tool cannot: totals add up, percentages match their counts, a growth rate matches its two end points, one unit style and one decimal convention throughout, and the period (a year, a cohort, a time point) is labelled each time. No finding is a result to report ("no number inconsistencies found"), not a pass for the numbers themselves.
4. **Narrative against data.** For each trend word on a slide ("declining", "doubled", "consistently better") look at the chart or table it sits next to and confirm it points that way. Check plausibility: a "leading" claim against the share the numbers imply. Someone edits a chart and forgets the sentence; this finds it.
5. **Stale text.** `deck_tools.py scan DECK --bad "old project name,TODO,placeholder"` searches every XML part (slides, notes, layouts, masters, charts, SmartArt, picture alt text, hyperlink targets, section names, document and custom properties) and lists the binary parts it cannot read (pictures, embedded workbooks), which you check by eye. Add the previous talk's title, an old date, an old collaborator and any placeholder to the list.
6. **Anonymity.** For an anonymous venue, scan slides, notes and script for the real paper title, author names beyond the speaker block, institution names, submission counts and links that would identify the work. Placeholders stay placeholders ("Withheld for anonymous review").
7. **Export.** The rendered PDF has the slide count of the deck, the declared aspect ratio, no blank slide, and the notes survived (next section).

Report in three severities. Critical: a number mismatch, a calculation error, a wrong name, title or date, a claim the data contradicts. Important: a missing source on a chart, an inconsistent term, an unsupported claim. Minor: spacing, date format, orphan words. Lead with the criticals; if there are none, say so.

## Notes integrity

Before polishing, run `deck_tools.py notes-hash DECK_ORIGINAL` and keep the output, or just compare afterwards:

```bash
python3 -I "$SKILL_DIR/scientific-slides/scripts/deck_tools.py" notes-compare talk.pptx talk_v2.pptx
```

It prints "notes identical on all N slides" or names the slides that differ, and exits 1 on a difference. A changed note is a content edit; restore it or ask.

## The polish pass, slide by slide

Render the deck (LibreOffice: `soffice --headless --convert-to pdf talk_v2.pptx`, then `pdftoppm -r 150 -png talk_v2.pdf page`), view a contact sheet (`python3 -I "$SKILL_DIR/scientific-slides/scripts/contact_sheet.py" page*.png sheet.png`) for rhythm and consistency, then open the risky slides full size. Review each slide against the reference look. Per slide, fix only layout and legibility:

- A title that wraps into the body: raise the frame and move what is below it, not shrink the font.
- A bullet that leaves one word alone on a line: widen its frame and narrow its neighbour, or cut a word.
- A picture resized on one side only is stretched: keep the aspect ratio (height equals width times pixel height over pixel width).
- A banner is a filled rectangle behind the text, not coloured text.
- Text near the slide edge stays inside the slide; PowerPoint clips what is off the edge without a warning.
- A page number never grows to fill a gap.
- An italic that "leaks" into the rest of a paragraph came from a run that was not closed; fix the run.
- A wide dash in a title can collapse its spaces; put real spaces around it, or avoid it.
- Chinese, Japanese and Korean text needs an East Asian font set on the run (for example PingFang SC on macOS, Microsoft YaHei on Windows). Without one the characters fall back to a Latin font and show as boxes. Check the delivery machine has the font or embed it.
- A curved arrow is not a primitive in many tools; two straight connectors or a freeform curve do the job, and the approximation is noted in the changelog.

Do these through `office-powerpoint` or BiorOffice. When the only change is a text replacement, `deck_tools.py replace` in `template-decks.md` keeps run formatting. After the pass, re-render, re-check, and write a short changelog: each slide, what changed, what you left alone and why.

Goal after the pass: no blocker left, at most two slides marked "needs work", every one named in the report.

## Final report

Level run, files with their paths (the original, the versioned deck, the PDF, notes, script), slide count and time budget against the target, one line per check with its verdict, open warnings, and what was not checked. Say "checked" only when every check ran and none is FAIL, BLOCKED or ERROR.

## Credits

Adapted from the paper-slides, paper-talk and slides-polish skills in Auto-claude-code-research-in-sleep (ARIS) by wanshuiyin (MIT, Copyright (c) 2026 wanshuiyin): the assurance levels, the rules that hold at every level, the script and Q&A layout, the audit across slides, notes and script, notes byte-stability, the anonymity placeholder discipline and the polish pitfalls. The number, narrative and severity checks are adapted from the ib-check-deck skill in anthropics/financial-services (Apache-2.0; authors Nicholas Lin and Vinitra Rangan, Anthropic); its number script was rewritten. The action-title idea follows Gabberflast's academic-pptx-skill (ideas only, original wording). Licences and changes: `../../LICENSE-UPSTREAM`.

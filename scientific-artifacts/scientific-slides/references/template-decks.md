# Template-matched decks and deck QA

Use this when a deck must follow a supplied PowerPoint template (a university, lab, company or event template) or an existing deck, and stay editable. The template is the design; your job is to fill it faithfully. The approach is adapted from the thesis-defense-pptx skill by zouchenzhen (Apache-2.0); the code in `scripts/deck_tools.py` is new and does not use python-pptx or PyMuPDF. The three PowerShell scripts of that skill (cloning, exporting and overflow-inspecting through PowerPoint automation) are not included: build and inspect the file through `office-powerpoint` or the BiorOffice extension.

For checks that apply to any deck, see `talk-assurance.md`. Run `deck_tools.py` as `python3 -I "$SKILL_DIR/scientific-slides/scripts/deck_tools.py" <command> ...`.

## Rules

1. Never edit the template or the original deck. Work on a versioned copy (`talk_v1.pptx`, then `talk_v2.pptx`). `deck_tools.py replace` refuses to write over its input or over any existing file.
2. The template is the source of truth for cover, colours, fonts, sizes, navigation, card styles, logos and slide proportions. Do not redesign unless the person asks.
3. Read the source first (thesis, paper, figures, tables, captions, an old deck). Do not build from a topic or title alone when source files exist.
4. Figures come from an allow-list: the figures the source document cites, plus any image the person approves by name. Do not carry over a picture from the template or an old deck because it looks relevant.
5. Reuse the template's own slides and replace their content, rather than building from blank slides.
6. Keep the template's text sizes. When text does not fit, shorten it, split the slide, or use a larger layout the template already has. Change a size only locally and only when the template gives no readable fit.
7. The result is an editable `.pptx` with real text, never only images, a PDF or an outline.
8. Say what you could not check. Fonts that are not installed here, a renderer that differs from PowerPoint, and a template that would not open are all findings.

## Steps

1. **Inputs.** The source (path or files), the template, optionally an old deck, the output folder and the file name.
2. **Inventory the template.** Render it to images (`soffice --headless --convert-to pdf template.pptx`, then `pdftoppm -r 100 -png`), and make a contact sheet (`scripts/contact_sheet.py`). Note the cover, contents, navigation, section, body, figure, summary and closing slides, plus fonts, sizes, colours and spacing. Run `deck_tools.py dump template.pptx` to see every shape's name and exact text and each slide's notes.
3. **Source inventory.** From the source, list the figures it cites (with captions), the headline facts (problem, method, set-up, baselines, metrics, key results, limits, next steps) and the numbers with where each comes from. This is the allow-list and the fact list.
4. **Plan the sequence.** Typical order for a defense: cover, contents, background, problem, work summary, method, set-up, results, comparison, robustness, limits and next steps, summary, thanks (12 to 16 slides for an undergraduate defense unless told otherwise). Reuse a template slide more than once where a pattern repeats. Write which template slide each deck slide comes from.
5. **Make the skeleton.** Duplicate the chosen template slides, in order, into the new copy through `office-powerpoint` or BiorOffice. Open it once to confirm it is valid.
6. **Dump before you replace.** `deck_tools.py dump talk_v1.pptx`. Copy the exact strings you will replace from the dump. Template strings differ from how they look: a long dash against a short one, half-width against full-width quotes, a trailing space, a phrase split across runs. Do not retype from a screenshot.
7. **Replace text, guarded.** Write a map file:

   ```json
   [{"slide": 4, "old": "Project overview text exactly as in the dump", "new": "The new text"}]
   ```

   ```bash
   python3 -I "$SKILL_DIR/scientific-slides/scripts/deck_tools.py" replace talk_v1.pptx talk_v2.pptx --map map.json
   ```

   Each entry must match exactly one paragraph on the stated slide, or nothing is written. The new text goes into the first run of the paragraph, so its font, size, colour and bold are kept, and the paragraph's other runs are removed. A paragraph with a field (a slide number, a date) or a line break is refused for hand editing. All other parts of the file are copied unchanged, and the command stops and removes the new file if any speaker note changed.
8. **Pictures, tables and shapes** are replaced through the office skill or BiorOffice, keeping the position and size of the old one, and each inserted picture is checked against the allow-list. Dense tables carry headline metrics only; the rest goes in the notes or is left out.
9. **Dump again** and compare with your intent. A missed replacement is cheaper to find here than after an export.
10. **Quality gate.**
    - `deck_tools.py scan talk_v2.pptx --bad "<old project name>,<old date>,TODO,placeholder,<template example names>"`. It searches every XML part (slides, notes, layouts, masters, charts, SmartArt, alt text, hyperlinks, section names, properties) and lists the binary parts it cannot read, because a stale name often sits in a master or the notes.
    - `deck_tools.py titles talk_v2.pptx` and `numbers` as in `talk-assurance.md`.
    - Contents, navigation labels and any static footer or page-number text agree with the final slide order; the active item in the navigation uses the template's active style.
    - Render to images. Look at the contact sheet for rhythm, then open each dense, figure and results slide at full size. Check text crossing a card border, text clipped at an edge, text that shrank because the slide was overfilled, a picture with the wrong aspect ratio, a stale template picture, and overlapping navigation labels.
    - Chinese, Japanese or Korean text: each run names an East Asian font that exists on the machine that will present, or the font is embedded. The usual failure is a fallback to a serif Latin font or boxes.
    - The slide count equals the plan, and the deck opens without a repair prompt in the presenter's PowerPoint.
11. **Fix and repeat** until a full pass is clean. Fix by shortening text first, then a manual line break, and only then a frame resize the template visibly allows.
12. **Report.** The output path, the slide count, what changed, each check you ran with its result, and what you could not check or need the person to confirm (a font, a name, a date).

## Fix patterns

- A crowded card: shorten the phrases, split the sentence, or move detail into the notes.
- A long English identifier breaks the layout: add spaces around its separators or break it over two lines.
- Contents or navigation order changed: update both together.
- An unreadable figure: crop less, enlarge it, or replace it with a simplified version made from the source.
- Overflow measured by a program is a warning, not a verdict: mixed-script text gives conservative widths. Believe the rendered image.

## Credits

Adapted from thesis-defense-pptx-skill by zouchenzhen (Apache-2.0, Copyright 2026 zouchenzhen) at commit 7cf83b6: the operating principles, the template-first workflow, the quality gate, the dump-before-replace loop and the guarded replacement idea. The PowerShell scripts, the PyMuPDF dependency and the Python helpers were not taken; `deck_tools.py` is new code. The notice file travels as `../../LICENSE-UPSTREAM`.

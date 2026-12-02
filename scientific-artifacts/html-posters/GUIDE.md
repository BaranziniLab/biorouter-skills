# HTML posters, measured to a print PDF

A research poster written as one HTML and CSS file, laid out for an exact print size, checked by measurement, and exported as a one-page PDF. Use it when the venue takes a PDF at a stated size and nobody needs to edit the poster in PowerPoint. The method is adapted from the paper-poster-html skill in ARIS (see Credits); the gate script is new code written for Biorouter.

Set `SKILL_DIR` to the skill directory Biorouter lists. Run scripts as `python3 -I "$SKILL_DIR/html-posters/scripts/<name>.py"`.

## Which poster route

| The poster | Route |
|---|---|
| The venue states a format | Follow it. PDF at a stated size: this guide. A PowerPoint file: `../pptx-posters/GUIDE.md`. A LaTeX file: `../latex-posters/GUIDE.md`. |
| No format is stated | Ask who must edit it afterwards. Co-authors who work in PowerPoint: `pptx-posters`. A PDF only, and you want measured alignment: this guide. Someone already writes LaTeX: `latex-posters`. |
| A talk, not a poster | `../scientific-slides/` |

## What needs the person's consent

Ask before each of these, say what it is and roughly how big, and carry on without it if the answer is no:

- Installing Playwright (`python3 -m pip install playwright`) and its Chromium (a download of a few hundred megabytes). The cheaper path is the Chrome the person already has: run the gates with `--channel chrome` and install nothing else.
- Downloading MathJax (`tex-svg.js`) once into `poster_html/assets/mathjax/`. Never point the poster at a CDN: the source gate fails any remote address, because the print render must not depend on a network. If the person says no, set equations as images or as plain text.
- Any figure, logo or QR code obtained from the web. A QR code is made offline (`qrencode` or the Python `qrcode` package), never through a QR web service.

Nothing else here needs the network except looking up the venue's poster instructions.

## The one rule that matters most

A gate that could not run has not passed. Each gate ends as PASS, FAIL or NOT_RUN, and the poster is finished only when all five are PASS. A missing browser, a missing PDF tool, a crash and a gate skipped after `--fail-fast` are all NOT_RUN. The script exits 0 only for all PASS, 1 when any gate failed, 3 when nothing failed but something did not run. Never report a poster as verified on exit 3, and never report "no failures" when a gate was not run. `GATE_REPORT.json` lists each gate's status and the names of the ones that did not pass.

## Workflow

### 0. Venue spec, tools, state

1. Look up the venue's poster instructions on its own site, today. Record the width, height, orientation, font floor, logo and anonymity rules and file format, with the page address and the date you read it, in `poster_html/POSTER_STATE.json`. Specs change every year; never reuse a remembered size. If no instructions can be found, say so, ask the person for the size, and mark the poster "size not confirmed".
2. Check which of these exist: Chrome or Playwright Chromium, and Poppler (`pdfinfo`, `pdftoppm`) or `pypdfium2`. If the person says no to the downloads above and no browser exists, you can write the content plan and the scaffold, but label the result "not print verified" and do not hand over a final PDF.
3. Confirm the venue spec table and the layout with the person before building.

### 1. Content plan and claim audit

Read the paper's source (LaTeX if there is any, otherwise the PDF). Write `POSTER_CONTENT_PLAN.md`: the title as a claim, the three to five headline numbers, the method in a few lines, the main results and what each figure shows, the takeaways, and which card of which column holds each. Words on a standard poster: 550 to 850 outside tables, captions and the author line; a dense one up to 1050 if it uses compact structure (an equation breakdown, a method strip, a claim and evidence table). Under 500 reads as sparse. Prefer structure to prose, bullets of about eight words, and never invent an algorithm the paper does not state.

Then audit every claim. Give a fresh reviewer (a different agent from the one who wrote the poster) only the paths to the plan and the paper source, and ask for a table:

| Claim on the poster | Where in the paper | The paper says | Verdict |
|---|---|---|---|

Verdicts: OK, NUMERIC-MISMATCH, OVERCLAIM, MISSING-PRECONDITION, NOT-IN-PAPER, SCOPE-NARROWED. Save it as `CLAIM_EVIDENCE.md`. Fix every row that is not OK, or record it as a trade-off the person accepted. Run the audit again on the final text, because polishing adds new claims.

### 2. Real figures with provenance

The poster shows the paper's own figures. Prefer vector files from the paper source. From a PDF, render the page with `pdftoppm -r 300 -f N -l N -png paper.pdf page` (or `pypdfium2`), crop the region with Pillow, and let the person confirm each crop. Every figure gets a row in `FIGURE_MANIFEST.json` (see `assets/figure_manifest_template.json` in this folder): the source document, page, box, resolution and the SHA-256 of the file. Mark the image `<img data-source="paper" data-asset-id="fig1">`. At least two paper figures are required; a theory-only paper may waive that with `--waive-figure-count`, only after the person agrees. Do not draw a decorative figure to fill space. Figures take roughly 14 to 22 percent of the body; sibling figures that tell one story belong in one card.

Never change a figure's content, scale, or axes. A cropped or recoloured figure is stated in the caption.

### 3. Scaffold and tokens

Copy `$SKILL_DIR/html-posters/assets/poster_template.html` to `poster_html/poster.html`. Set `@page { size: W H }` and `.poster { width; height }` to the same venue values. Colours live only in the `:root` block: one accent, one highlight and neutrals (`$SKILL_DIR/html-posters/assets/tokens_generic.json`). Rows use `fr` units, so the columns end together by construction; fit the text to the card, do not stretch the card. Body text is 24 pt or larger at print size; check the venue's font floor.

### 4. Measure, then fix, in a loop

```bash
python3 -I "$SKILL_DIR/html-posters/scripts/run_gates.py" poster_html/poster.html \
  --tokens "$SKILL_DIR/html-posters/assets/tokens_generic.json" --manifest poster_html/FIGURE_MANIFEST.json --channel chrome
```

The five gates run in this order, and all of them report, so you see the whole list of problems at once:

| Gate | What it checks |
|---|---|
| source | one `.poster`, an `@page` size with a unit, `data-role` column, card and footer elements, no remote address in a loaded resource (img, script, link, source, CSS `url()`, `image-set()` or `@import`, in any letter case; an ordinary `<a href>` paper link is allowed), every referenced file present, including local CSS `url()` targets, no TODO or leftover `\ref{` |
| style | no colour written outside `:root` (hex of 3, 4, 6 or 8 digits, `rgb()`, `hsl()`, `oklch()` and similar, or a colour name), no inline style, no colour in an SVG or HTML presentation attribute (`fill`, `stroke`, `color`, `bgcolor` and similar; use `currentColor` or a CSS class), no `:root` colour outside the token pack, at most 12 colours. Without `--tokens` the pack check cannot run, so this gate is NOT_RUN |
| assets | each paper figure is in the manifest with page and resolution, its file hash matches, at least two figures |
| measure | print-emulated in a browser: column bottoms within 5 px, gap above the footer 30 to 50 px, poster box equal to the page size within 2 px, no clipped text, no math error |
| pdf | one page, the page size matches `@page` within 0.5 percent, 20 MB or less |

The limits are starting values from ARIS; set them with `--max-spread`, `--min-gap`, `--max-gap`, `--max-mb` for a very small or very large canvas. Do not move to a visual review while any gate is FAIL or NOT_RUN. Balance a short column with content from the paper, never with empty space.

`python3 -I run_gates.py --self-test` runs the gate logic on invented measurements and prints one line per case. `--geometry-json` with `--allow-supplied-geometry` checks measurements made elsewhere; the measure gate is then NOT_RUN whatever the numbers say (a failing set of numbers is still FAIL), the report records `evidence: supplied` and `logic_status`, and the script exits 3. Without the second flag the gate is NOT_RUN too. A poster is verified only when the browser measured it.

### 5. Visual review, with a closed list of fixes

Render and look at it yourself: `pdftoppm -r 100 -png poster_preview.pdf review`, plus two or three crops at higher resolution (the banner, one column, the equations). Score design, craft, function and originality, then list at most three issues per round. Each fix must be one of these and nothing else:

1. Change a value in `:root`.
2. Add, swap or remove a whole card or component already in the template.
3. Rebalance content between cards, using text from the paper.
4. Change the template or the canvas.
5. Fix a figure: re-crop it, or pick a clearer one from the same paper.

Not allowed: new inline styles, new hex values, hand-drawn decorative graphics, per-element font sizes. A new kind of component is not made inside this loop; stop and ask the person. Three rounds at most. If it is still weak, change the template or the content, not the paint.

Hard caps on the score: under two real paper figures, 3; clipped content or unreadable math, 4; four or more hue families, 4; large empty areas, 5; a figure or number not in the paper, 3.

### 6. Independent final review, then verify

A reviewer who did not build the poster reads `poster.html`, the PDF, the paper source, `GATE_REPORT.json` and `CLAIM_EVIDENCE.md`, and checks the final text for overclaims, leftover markup, remote addresses, and whether the headline numbers read from two metres. It reports; it does not edit. Any fix goes back through step 4.

Finish with `run_gates.py` once more, exit code 0, and report the PDF path, the spread and gap numbers, the gate table, any waiver the person accepted, and what was not checked.

## Files this makes

```
poster_html/
  poster.html            the source of truth
  poster_preview.pdf     print-emulated PDF
  GATE_REPORT.json       the gate ledger
  POSTER_STATE.json      venue spec with source and date, decisions, round count
  POSTER_CONTENT_PLAN.md
  CLAIM_EVIDENCE.md
  FIGURE_MANIFEST.json
  assets/                figures, logos, qr, mathjax (only if the person agreed)
```

Record the person's design choices in `POSTER_STATE.json` and read them before any later "improvement", so a deliberate choice is not undone.

## Credits and licences

The workflow, the order of the gates, the closed list of fixes, the claim audit and the figure-area bands are adapted from the paper-poster-html skill in Auto-claude-code-research-in-sleep (ARIS) by wanshuiyin, MIT, Copyright (c) 2026 wanshuiyin. That skill's measurement approach comes from posterly by Ruishuo Chen (MIT, Copyright (c) 2026 Ruishuo Chen), which ARIS vendors under its own notice; both notices are in `../LICENSE-UPSTREAM`. Only ARIS's copies at commit da5ccc2 were read. posterly's own repository changed licence in June 2026 and was not read or used. The gate script, the template and the token file are new for Biorouter; the false pass in ARIS's orchestrator, where a gate that could not run counted as skipped and not as failed, is fixed here by the NOT_RUN rule above. ARIS's PDF reading used PyMuPDF, which is under the AGPL; this guide uses Poppler or pypdfium2 instead.

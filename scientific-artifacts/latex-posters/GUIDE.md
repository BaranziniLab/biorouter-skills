# LaTeX posters

Use this when the poster is written in LaTeX: the venue asks for a LaTeX source, the lab already works in Beamer, or the figures and equations come straight from a LaTeX paper. For a PDF poster measured against a print size, see `../html-posters/GUIDE.md`; for one editable PowerPoint slide, see `../pptx-posters/GUIDE.md`.

These files were moved here from the `research-evaluation-venues` skill, which still covers choosing a venue and reading its rules.

- `references/posters_guidelines.md`: poster sizes, layout, type sizes, colour, accessibility and the main LaTeX poster packages (beamerposter, tikzposter, baposter), with the dates each package preamble was last compiled.
- `assets/beamerposter_academic.tex`: a venue-neutral beamerposter scaffold. Compile it with `pdflatex -no-shell-escape beamerposter_academic.tex`. It is a writing scaffold, not an event template.

## Steps

1. Read the event's poster instructions today and write down the size, orientation, file format and upload deadline, with the page address and the date. Never reuse a remembered size.
2. Copy the scaffold to your working folder and set the dimensions to the event's values. beamerposter takes centimetres for custom sizes. Do not rescale after setting type.
3. Fill the content from the paper, with the paper's own figures. Every number comes from the paper; keep a table of poster claim, paper location and the paper's words, as in `../html-posters/GUIDE.md` step 1.
4. Make any QR code offline (`qrcode` package or `qrencode`), not through a web service.
5. Compile, export the PDF, and look at it at the final print size. Check text size at reading distance, contrast, colour-independent encodings and a logical reading order.
6. Have someone who did not build it read the PDF against the paper before it is printed.

Layout and type-size numbers in the guidelines are design heuristics, not rules of any venue. The venue's own instructions win.

## Credits

Moved from the venue-templates guide adapted from Scientific Agent Skills by K-Dense Inc. (MIT, Copyright (c) 2025 K-Dense Inc.), commit ec59a29. The licence text is in `../LICENSE-UPSTREAM`.

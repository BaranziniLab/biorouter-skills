# The build gate and the page-by-page check

> **What this is.** What each gate in `build_gate.py` proves and does not prove, the known-answer fixtures behind it, and the render check that works with or without a model that can see.
> **Status:** Current.
> **Audience:** the agent about to say a manuscript "builds" or "is ready".

`build_gate.py PROJECT --main main.tex [--engine ...] [--max-pages N] [--max-mb 10] [--residue] [--json]`

Each gate ends **PASS**, **FAIL** or **NOT_RUN**. The overall result is PASS only if all six are PASS. Exit codes: 0 PASS, 1 any FAIL,
3 no FAIL but something did not run. A gate that could not run is never counted as a pass.

| Gate | Proves | Does not prove |
|---|---|---|
| build | the sandboxed build ran and wrote a PDF | that the PDF is right |
| log | no errors, undefined references or citations, multiply defined labels, unsettled labels, and no overfull box beyond policy | that warnings you accepted are harmless |
| pages | the page count and the file size are within your limits (`--max-pages`, `--max-mb`) | that the count follows the venue's rule: some venues exclude references or the appendix, and IEEE venues include them, so count against the venue's rule yourself |
| fonts | every font in the PDF is embedded (`pdffonts`) | that the fonts are the ones the venue requires |
| text | no `??` or `[?]` printed, and with `--residue` no `TODO`, `FIXME`, `XXX`, `[VERIFY]`, lorem ipsum, `0.XX` or `XX%` in the PDF text | that the numbers are the right ones (`claim-evidence-integrity`) |
| render | every page rasterises and none is blank; it reports words and images per page | that figures are correct, legible or the right figure |

## Page-by-page check, with or without a model that sees

The render gate is the fallback that needs no vision: it rasterises each page at low resolution, fails a page with no ink, and
prints the words per page and the images per page. Use it to catch an empty page, a figure that did not load (a page with
words and no image where one is expected), and a runaway page count.

When a person or a vision-capable model can look, do this too, for a handful of pages and for the first page that shows each
figure and table:

1. Rasterise the pages at readable size outside the gate (`pdftoppm -r 80 -png build/main.pdf pg`, in a scratch folder).
2. Check, per page: figure labels readable, no overlaps, no text running into a margin, tables aligned with consistent
   decimals, no orphaned heading at the foot of a page, each figure near its first mention.
3. State what you looked at ("pages 1 to 3 and the pages with figures") and what you did not. Without a model that can see an image,
   say the visual review was not done; do not describe a page you did not look at.

## Known-answer fixtures

`tests/fixtures/latex-clean` is a small LaTeX project that exercises what real papers do: a `\graphicspath`, an image named
without its extension, `natbib` with a `.bib`, an `\input`ed section, a numbered equation, a labelled figure. Its build must pass
all six gates with one page and the text "42" and "Smith" in the PDF. `tests/fixtures/latex-flawed` carries one of every pre-flight
defect and the test lists exactly which codes must fire. `tests/fixtures/typst-project` is an idiomatic Typst project the static
check must pass; a real Typst build is reported NOT_RUN where `typst` is not installed.
Run them: `python3 -W error -I tests/test_scripts.py` from the skill folder; the summary says how many tests were skipped, and a skipped
test is not a passed one.

## Before you say it is ready

- All six gates PASS, or each NOT_RUN is named with its cause.
- The pre-flight has no FAIL and the WARNs are listed for the person.
- For blind review: the anonymity sweep has no FAIL and no unexplained NOT_CHECKED.
- Residue (P10, and `--residue`) is clear or handed to `claim-evidence-integrity`.
- A person has looked at the rendered pages, or you have said they have not.

## Related documentation

- `source-preflight.md`
- `anonymity-and-resubmission.md`
- `build-and-logs.md`

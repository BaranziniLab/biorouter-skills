# Source pre-flight

> **What this is.** The static checks `preflight.py` runs on a LaTeX project, with the reason for each.
> **Status:** Current.
> **Audience:** the agent checking a manuscript before a build or a submission.

`preflight.py PROJECT --main main.tex [--style natbib|biblatex|numeric|plain] [--column-width-in 3.3]` reads the
`.tex` and `.bib` files, follows `\input` and `\include`, and never runs TeX or changes a file. It makes no
network call. Levels: FAIL blocks a submission, WARN is for the person to decide, INFO is housekeeping.

| Code | Finds | Why it matters |
|---|---|---|
| P01 | a plain space before `\cite`, `\ref`, `\eqref`, `\cref` | the line can break between a word and its number; write `word~\cite{k}` |
| P02 | citation commands from different families mixed, or not the family the venue style needs (`--style`) | `\cite`, natbib's `\citep` and biblatex's `\parencite` are not interchangeable |
| P03 | a numbered equation that nothing refers to | an unreferenced number is noise; use `\nonumber` or refer to it |
| P04 | a figure that appears before its first mention, or is never mentioned | readers should meet a figure after being told to look at it |
| P05 | a label whose prefix does not match what holds it (`fig:`, `tab:`, `eq:`, `sec:`, `thm:`) or that sits in a starred environment | prefixes catch a label on the wrong object |
| P06 | a duplicate label (FAIL) or a `\ref` to no label (FAIL) | produces `??` in the PDF |
| P07 | a `\cite` key not in the `.bib` (FAIL), an uncited `.bib` entry (INFO), an entry missing required fields or with author "Anonymous" (WARN) | a bibliography that does not match the text |
| P08 | two theorem-like blocks that start alike but differ | a restatement (in an appendix) that drifted from the original |
| P09 | an image that is not found (FAIL), a raster file whose name suggests a plot, a raster under the minimum resolution at its printed width, an `.svg` that pdfLaTeX cannot read | missing figures and low resolution |
| P10 | placeholders and sample numbers: `TODO`, `FIXME`, `XXX`, `[VERIFY]`, `\todo{}`, `lorem ipsum`, `0.XX`, `XX%`, `N = XX`, red text | leftover residue (FAIL) |
| P11 | an `\input` target that does not exist | the build will stop |
| P12 | an absolute or parent-folder path in `\input`, `\includegraphics`, `\bibliography` | breaks on the submission system and may show the author's folder names |

## Using the results

- Report FAIL first, then WARN. Fix typesetting findings (P01, P05, P11, P12, P02) when the person has asked for fixes; they
  are mechanical.
- **P10 residue belongs to `claim-evidence-integrity`.** The script finds `0.XX`; it does not decide the number. Hand
  those lines over and do not fill them in.
- **P07 completeness against Crossref, PubMed or DBLP** needs the network. The script does not do it. With
  `--lookup-list out.txt` it writes the entries worth checking (key, DOI, title) to a new file. Run the lookup only with
  the person's consent, send the titles and DOIs and nothing else, and record the mismatches rather than
  silently rewriting the `.bib`. Building or repairing the `.bib` is `citation-library-management`'s work.
- **Pruning the bibliography.** `--prune-bib pruned.bib` writes a copy without uncited entries. It refuses to overwrite
  a file. Offer it; do not replace the person's `.bib`. Some entries are cited from figure scripts or supplements.
- **Raster images** (P09): plots and charts belong in vector form (PDF, or SVG converted to PDF) so they stay sharp; micrographs and
  photographs are raster, at the venue's stated resolution (commonly 300 dpi or more at final size). Pass `--column-width-in` so
  `width=0.5\linewidth` becomes inches.
- **Theorem restatements** (P08): compare by eye. Tools like `thm-restate` avoid the problem by repeating the original text.

## What this does not check

It does not resolve macros, so a citation written through a custom command is not seen. It does not judge
whether a cited paper supports its sentence (`claim-evidence-integrity`), the venue's page or format rules
(`research-evaluation-venues`), or the quality of the figures. A clean pre-flight means these twelve checks found
nothing, not that the paper is ready.

## Related documentation

- `build-and-logs.md`
- `anonymity-and-resubmission.md`

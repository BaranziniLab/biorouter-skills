# Building, engines and reading the log

> **What this is.** Which engine and bibliography tool to use, and how to read a failed build.
> **Status:** Current.
> **Audience:** the agent diagnosing a build.

All builds are sandboxed (`sandboxed-builds.md`). `build_gate.py` runs `latexmk`, which repeats the passes
until the references settle.

## Choosing the engine

| The paper uses | Engine | `--engine` |
|---|---|---|
| Plain Latin text, `inputenc`, Type 1 fonts | pdfLaTeX | `pdflatex` (default) |
| `fontspec`, `\setmainfont`, OpenType fonts, Unicode math (`unicode-math`) | XeLaTeX or LuaLaTeX | `xelatex` or `lualatex` |
| Chinese, Japanese or Korean text (`xeCJK`, `ctex`, `luatexja`) | XeLaTeX (`ctex`, `xeCJK`) or LuaLaTeX (`luatexja`) | `xelatex` or `lualatex` |
| A venue class that says "pdfLaTeX only" | pdfLaTeX | `pdflatex` |

If a log says `fontspec` "requires XeTeX or LuaTeX", change the engine; do not edit the paper. Do not change
the engine of a paper that already builds under another one unless the person asks: line breaks and page
counts move. When a venue states its engine, that decides.

## Bibliography tool

| The preamble loads | Tool | Notes |
|---|---|---|
| `natbib`, `\bibliographystyle{...}`, `\bibliography{refs}` | BibTeX | `latexmk` runs it |
| `biblatex` with the default backend | Biber | `latexmk` runs it after it sees the `.bcf` file |
| `biblatex` with `backend=bibtex` | BibTeX | rare; the log says which |

Mixing the families (`\citep` with `biblatex`, or `\parencite` with `natbib`) is a pre-flight warning (P02).
Many journals want the generated `.bbl` file in the upload, and arXiv needs it: keep the `.bbl` from
the last good build and check it is current.

## Reading the log

`build_gate.py` reads the `.log` and turns it into findings. In the order to fix them:

1. **Errors** (lines beginning `!`, or `file:line:` with `-file-line-error`). The first error is usually the
   cause; later ones cascade. `Undefined control sequence` is a missing package or a typo. `File 'x.sty' not found`
   is a missing package: copy it into the project, or ask the person to install it.
2. **Undefined references and citations.** Run the build again once; if they remain, the label or key does not
   exist (the pre-flight names it, P06 and P07). `There were undefined references` at the end means they are unsettled.
3. **Missing files** (images, `\input`). The pre-flight finds these before the build (P09, P11).
4. **Multiply defined labels** (P06).
5. **Overfull and underfull boxes**, by the policy below.
6. **Missing glyphs** (`Missing character: There is no ... in font`): the font lacks a symbol; use another font or a
   math or text command for it.

Do not hide warnings with `\hbadness` or `\hfuzz` to make a log quiet. Report them.

## Overfull policy by size and by place

`build_gate.py --allow-overfull-pt 20` (the default) applies this. The file is tracked from the log's
opening and closing parentheses, so a finding names where it happened.

| Where and how big | Result |
|---|---|
| Under 1 pt | ignored (invisible) |
| Running text, 1 to 20 pt | WARN: report it with file and lines |
| Running text, over 20 pt | FAIL: text sticks into the margin; reword, add `\sloppy` for that paragraph, or break the line |
| Bibliography, a table, or a URL, up to three times the limit | WARN: long URLs and wide tables are common; allow `\url` breaks or resize |
| Bibliography, a table, or a URL, beyond that | FAIL |

A limit is the person's to set. Pass a larger `--allow-overfull-pt` only when they say so.

## When the build is stuck

After two attempts at the same error, stop and report: the error, the file and line, what you tried. Do not
keep rewriting the paper until it compiles. A package conflict, an encoding problem or a macro the person
defined are theirs to decide.

## Related documentation

- `source-preflight.md`
- `build-gate-and-render-check.md`
- `sandboxed-builds.md`

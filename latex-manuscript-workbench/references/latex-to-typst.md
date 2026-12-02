# Converting LaTeX to Typst

> **What this is.** How `latex2typst.py` converts an article-class paper, what it leaves for you, and the mapping tables to finish by hand.
> **Status:** Current.
> **Audience:** the agent moving a paper from LaTeX to Typst.

Decide first whether to convert: see "Limits worth knowing" in `typst-authoring.md`. Pandoc can also convert LaTeX to Typst; it is a
separate tool the person installs, and it must be run in its sandboxed mode (`--sandbox`) on untrusted input.

## The converter

`latex2typst.py main.tex -o main.typ --project .` writes a new file (it refuses to overwrite). It converts:
the preamble's page size, margins, font size and column setting; title, author and date; the abstract; sections to `=` headings
(unnumbered ones to `#heading(numbering: none)`); labels and references; citations; bold, italic, monospace and underline;
itemize, enumerate and description lists; inline and display math, including `align`, matrices, cases and a symbol table; figures
with `\includegraphics`; simple tables (with booktabs rules); footnotes, links, verbatim blocks and the bibliography.

Everything else stays as a comment `/* TODO(latex2typst): ... */` at the place it occurred, and the command lists
what was left. **Nothing is dropped silently.** `--strict` exits 1 when anything is left.

Guards built into it (each one a mistake naive converters make):

| LaTeX | Typst | Why |
|---|---|---|
| `Figure~\ref{fig:a}` | `@fig:a` | Typst writes "Figure 1" itself; keeping the word prints it twice |
| `\ref{x}s` (letters right after) | `#ref(<x>)s` | `@xs` would be read as a label named `xs` |
| `$ab$` | `$a b$` | letters in a row are one name in Typst math |
| `a@b.org` in text | `a\@b.org` | `@` starts a reference |
| `\cite[p.~5]{k}` | `@k[p.~5]` | the supplement |
| `\citet{k}` | `#cite(<k>, form: "prose")` | author-in-text |
| `\eqref{e}` | `@e` | prints "Equation (1)" when numbering is `"(1)"`; the word is part of it |
| `\section{A}\label{x}` | `= A <x>` | the label sits on the same line |
| `\includegraphics{plot}` | `image("figures/plot.png")` | Typst needs the extension; it searches the project, and leaves a TODO if none |

## What you finish by hand

Read the TODO list and the compiled result page by page. These are on the list every time:

- **Macros** (`\newcommand`, `\DeclareMathOperator`): write a Typst function or show rule.
- **Packages** with no equivalent, document classes other than `article` and `report` (a journal class needs a Typst template).
- **TikZ and pgfplots**: redraw with CeTZ, or export the figure to PDF in LaTeX and `image()` it.
- **multicolumn and multirow**: `table.cell(colspan: 2)`, `table.cell(rowspan: 2)`.
- **Subfigures**: `#grid(columns: 2, ...)` inside a `#figure`.
- **The bibliography style**: LaTeX `plain` or `plainnat` are not CSL names; choose a CSL style the venue accepts.
- **Theorems**: define a counter and a function (the `ctheorems` package does this); the converter does not.
- **`\pageref`**, custom counters, `\ifthenelse` and other programmed LaTeX.

## Mapping tables

| LaTeX | Typst |
|---|---|
| `\documentclass[12pt,a4paper]{article}` | `#set page(paper: "a4")`, `#set text(size: 12pt)` |
| `\usepackage[margin=1in]{geometry}` | `#set page(margin: 1in)` |
| `\usepackage{fontspec}`, `\setmainfont{X}` | `#set text(font: "X")` |
| `amsmath`, `amssymb`, `graphicx`, `hyperref` | built in |
| `booktabs` | `table.hline()` and `table(stroke: ...)` |
| `natbib`, `biblatex` | `#bibliography(...)`, `@key` |
| `cleveref` | `@label` with set supplements |
| `listings`, `minted` | raw blocks ```` ```lang ```` |
| `setspace` | `#set par(leading: ...)` |
| `tikz`, `pgfplots` | CeTZ (`@preview/cetz`) |
| `\textbf{x}`, `\emph{x}`, `\texttt{x}` | `#strong[x]`, `#emph[x]`, `#raw("x")` |
| `\footnote{x}` | `#footnote[x]` |
| `\url{u}`, `\href{u}{t}` | `#link("u")`, `#link("u")[t]` |

| Math LaTeX | Typst |
|---|---|
| `\frac{a}{b}` | `frac(a, b)` or `a/b` |
| `\sqrt[n]{x}` | `root(n, x)` |
| `\sum_{i=1}^{n}` | `sum_(i=1)^n` |
| `\mathbb{R}`, `\mathcal{L}`, `\mathbf{x}` | `RR`, `cal(L)`, `bold(x)` |
| `\mathrm{d}x`, `\text{if}` | `upright(d) x`, `"if"` |
| `\le`, `\ge`, `\ne`, `\to`, `\Rightarrow` | `<=`, `>=`, `!=`, `->`, `=>` |
| `\cdot`, `\times`, `\infty`, `\partial` | `dot`, `times`, `infinity`, `partial` |
| `\left( ... \right)` | `( ... )` (delimiters scale by themselves; use `lr(...)` to force) |
| `pmatrix` | `mat(delim: "(", a, b; c, d)` |
| `cases` | `cases(a, b)` |

## After converting

1. `typst_check.py` on the folder; then a real build (`build_gate.py --engine typst`) when `typst` is installed.
2. Compare the PDF with the LaTeX one page by page: page count, figure and equation numbers, citations.
3. Keep the LaTeX source. The conversion is a new file.

## Related documentation

- `typst-authoring.md`
- `build-gate-and-render-check.md`

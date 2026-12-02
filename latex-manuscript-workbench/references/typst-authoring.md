# Writing and building a Typst manuscript

> **What this is.** A short working guide to Typst for a paper, with the checks this skill runs. Written from the Typst documentation at version 0.15.1.
> **Status:** Current.
> **Audience:** the agent writing or repairing a `.typ` project.

Typst is a typesetting system with a single small compiler. A document is markup with code embedded after `#`. Read the
current documentation at typst.app/docs for anything not here; versions change functions.

## The shape of a paper

```typ
#set page(paper: "a4", margin: 2.5cm, numbering: "1")
#set text(font: "New Computer Modern", size: 11pt)
#set par(justify: true)
#set heading(numbering: "1.1")
#set math.equation(numbering: "(1)")

= Introduction <sec:intro>
Text with a citation @smith2020, a figure @fig:plot and an equation @eq:answer.

#figure(image("figures/plot.png", width: 50%), caption: [A square.]) <fig:plot>

$ x = 42 $ <eq:answer>

#bibliography("refs.bib", style: "ieee")
```

- **Rules.** `#set` changes defaults for what follows; `#show` rewrites how an element is drawn. They replace the preamble.
- **Labels and references.** A label `<name>` goes right after what it names. `@name` refers to a label or a bibliography key and
  writes the supplement itself ("Figure 1", "Equation (1)"). So write `@fig:plot`, not `Figure @fig:plot`. If a reference is
  followed by letters (`@fig:plots`), write `#ref(<fig:plot>)s`.
- **Citations.** `@key` or `#cite(<key>)`. Prose form: `#cite(<key>, form: "prose")`. A page or note: `@key[p. 5]`.
  Styles use CSL; the compiler ships over 80, and any CSL file works (`style: "my-style.csl"`).
- **Bibliography.** `#bibliography("refs.bib")` reads BibTeX or the YAML Hayagriva format.
- **Math.** Between `$ ... $`. Letters in a row are one name: `ab` is a variable called `ab`, so write `a b`. A multi-letter word
  in quotes is text: `"for all"`. Fractions `a/b` or `frac(a, b)`; subscripts `x_i`; groups with parentheses `x_(i j)`.
- **Tables.** `#table(columns: 3, [A], [B], [C], ...)`; rules with `table.hline()`. Put it in `#figure(table(...), caption: [..])`
  to number and label it.
- **Packages.** `#import "@preview/name:0.1.0": fn`. They download on first use and are cached. The sandboxed build has no network,
  so a package must already be in a local package folder; downloading it is the person's step, and it needs their consent.
- **Look of a LaTeX paper.** Wide margins, justified text, tighter lines, the New Computer Modern font and lighter math:
  `#set par(leading: 0.55em, spacing: 0.55em, first-line-indent: 1.8em, justify: true)`,
  `#set text(font: "New Computer Modern")`, `#show math.equation: set text(weight: "regular")`. The Typst documentation's
  "for LaTeX users" guide lists the starting values.

## Checks and the build

1. `typst_check.py PROJECT` is static. It finds unbalanced brackets, an `@name` that points at no label or bibliography key
   (T02), a missing image, data or bibliography file (T03, T04), an `@preview` import without a full version (T05), and a
   label defined twice (T06). It reads text; it does not run Typst.
2. `build_gate.py PROJECT --main main.typ --engine typst` builds through the sandbox and runs the PDF checks. If the `typst`
   program is not installed the gate says `NOT_RUN`. The static check passing is not a build.
3. Fonts: Typst uses installed fonts and its own embedded ones. A named font that is missing falls back silently; read the
   compiler's warnings, and use `typst fonts` to list what is available.

## Limits worth knowing

- Fewer plotting and diagram options than TikZ and pgfplots; the CeTZ package covers a lot. For data plots, draw in R or Python and place a vector PDF or SVG.
- Journals accept a LaTeX or Word file far more often than Typst. Check before choosing it for a submission. A conversion in
  the other direction is not offered here.
- Page margins change only through `#set page`, which breaks the page.
- Every venue-specific class (Nature, IEEE, Elsevier, Springer) is LaTeX. Look for a maintained Typst template in the Typst
  package universe, read its licence, and do not copy a publisher's class into a Typst file.

## Related documentation

- `latex-to-typst.md`
- `build-gate-and-render-check.md`

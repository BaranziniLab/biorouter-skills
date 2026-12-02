#set page(paper: "a4", margin: 1in)
#set text(size: 11pt)
#set par(justify: true)
#set heading(numbering: "1.1")
/* TODO(latex2typst): package tikz has no automatic equivalent */
#set math.equation(numbering: "(1)")

#align(center)[
  #text(size: 17pt, weight: "bold")[Known Answer Paper] \
  Jane Roe, John Poe \
  March 2026
]

#align(center)[#strong[Abstract]]
#block(inset: (x: 2em))[We show that $x=42$.]

= Introduction <sec:intro>
The answer is 42~@smith2020 as in #cite(<jones2021>, form: "prose") and @smith2020[p.~5]. See @fig:plot and @eq:ans.
This is #strong[bold], #emph[italic], #raw("code") and 50% of 3\_4 costs \$5.

- First item
- Second with $alpha_i^2$

$ frac(a, b) = sum_(i=1)^(n) alpha_i x_i <= infinity, quad RR $ <eq:ans>

#figure(
  image("figures/plot.png", width: 50%),
  caption: [A square.],
) <fig:plot>

#figure(
  table(
    columns: 3,
    align: (left, center, right),
    table.hline(),
    [A],
    [B],
    [C],
    table.hline(),
    [1],
    [2],
    [3],
    table.hline(),
  ),
  caption: [Numbers.],
  kind: table,
) <tab:n>

/* TODO(latex2typst): \foo{...} */bar

#bibliography("refs.bib") // LaTeX style plain: choose a CSL style

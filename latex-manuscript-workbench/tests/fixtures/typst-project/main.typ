#set page(paper: "a4", margin: 2.5cm)
#set text(font: "New Computer Modern", size: 11pt)
#set par(justify: true)
#set heading(numbering: "1.1")

= Known answer <sec:intro>
The known answer is 42 @smith2020. @fig:plot shows the result and @eq:answer states it.

#figure(
  image("figures/plot.png", width: 50%),
  caption: [A square.],
) <fig:plot>

#set math.equation(numbering: "(1)")
$ x = 42 $ <eq:answer>

#bibliography("refs.bib", style: "ieee")

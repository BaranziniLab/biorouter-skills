# Annotation plan

A plan for marking up a paper someone will study later, written as a file the person or a tool
applies. Writing into a library or a PDF is a change to the person's files: show the plan first, and
apply it only when they say so. This skill makes no library call itself; hand an approved plan to
the reference manager's own tooling (see `citation-library-management`).

## Plan format

One JSON Lines file, one annotation per line:

```json
{"page": 1, "kind": "box", "role": "context", "comment": "CONTEXT: ..."}
{"page": 3, "kind": "highlight", "text": "exact words from the page", "role": "method", "comment": "METHOD: ..."}
```

- `page` is the PDF page index counted from 1, never the printed page label.
- `text` is taken from the extracted text of that page and kept short enough to match exactly once. A
  phrase that does not match is shortened or replaced, never forced.
- Preview before writing: list each annotation with the text it matched, and look at the rendered
  region of every figure box. Writing the same plan twice duplicates annotations, so say whether a
  re-run adds only what is missing or replaces.

## Roles, and one colour per role

| Role | Marks | Colour |
|---|---|---|
| context | the field, defined terms, the problem's history, in a box near the title | orange |
| summary | a box over the abstract in four parts: the problem, the method with its actual numbers, the results in order, and the takeaway with its limits | magenta |
| claim | a central claim or the big idea | yellow |
| method | a design, data or method choice | blue |
| finding | a result or evidence | green |
| limit | a limitation, caveat or overreach | red |
| figure | one box per lettered panel | purple |

The colours are the person's to change; the roles are what the note refers to. State the scheme once
in the reading note.

## Figures and tables

- Give each lettered panel (3A, 3B) its own box rather than boxing the whole figure. Split an
  unlettered figure at its natural joins. A table takes a single box whose comment explains the columns
  and flags the rows that matter.
- Open each comment with its tag, `FIG 3B |` or `TABLE 1 |`. Then say what the axes and units are and
  what a single point or bar stands for, point to the thing worth seeing and quote its figures, name the
  panel it should be read beside, and record any place the text and the panel disagree.
- Describe a figure only after viewing the rendered page. Zoom into a panel to read axis values and
  which curve is which before writing about it. Text extracted from a figure is unreliable.

## How many and how written

A full paper takes roughly 25 to 50 body highlights. Mark the claim the paper stands on, the choices
in its design, every finding that carries the argument, each limit the authors admit, and any sentence
that claims more than the data do. A comment adds something the sentence lacks (why it matters, what
it links to, what to doubt) and never restates it. Plain words,
defined terms, numbers as the paper states them, capitals only for the single phrase that is the point.

## The reading note that goes with it

Add the reading note (`reading-note.md`) as the item's note, with a first line of
`Author Year, Journal volume:pages. Title.` and the colour scheme at the end. Keep the labels and the
locator mode of the note; an annotation comment carries the same `[Paper]`, `[Analysis]` distinction
in its first words.

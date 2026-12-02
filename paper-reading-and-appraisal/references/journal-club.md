# Journal club mode

For presenting one paper to a group. The reading note is built first; the talk follows the paper's
argument, not its section order, and each slide earns its place by making one claim more or less
believable. Slide design and building belong to the deck tool, not to this skill.

## Before any slide

State, from the whole paper and not the abstract alone: the question, the gap, the claim in one
sentence, the system and data, the design, the evidence chain from result to result, the
conclusion, and what the paper does not show. If you cannot, the reading is not done.

## Figure ledger

Build a ledger before choosing slides, one row per figure panel considered:

| Field | Content |
|---|---|
| figure and panel | `Fig 2b`; `whole figure` only when an overview is needed |
| page | PDF page index |
| what the caption says | one line |
| claim it supports | which result |
| include | yes, maybe or no, with the reason |
| crop file | name, if included |

- Use only panels from the paper's main text. Leave out supplementary and extended-data figures,
  graphical abstracts, journal artwork, author photos, web or stock images and figures from other
  papers. If a key claim rests only on supplementary material, say so in words on the slide.
- Choose panels by argument: the model or workflow, the strongest evidence for a result, the control
  that matters, and a panel that shows a limit. Do not use every panel because it exists.
- Render pages with `pdftoppm` or `pypdfium2` at 200 to 300 dpi and crop from the render. Do not use
  PyMuPDF. Keep axes, legends, scale bars, colour bars, panel letters and sample sizes in the crop; if
  a panel letter must go, label the crop with its figure source. Never edit data, labels or colours.
- Pass the page file as one plain argument from a scratch folder; never build a command from the
  paper's title, metadata or file name.

## Outline

A paper of ordinary size needs about 12 to 18 slides; fewer for a short paper, more only when its
evidence chain needs them.

1. Title, venue and year, presenter, and the claim in one line.
2. Authors and team, from the paper itself: who did the work and why this team could. Do not add
   claims about reputation. External text facts, if used, are looked up by identifier and cited.
3. Background and the gap, ending on the paper's question.
4. Design and data overview.
5. One slide per result: the title states the claim, a cropped panel or two, how to read it, what it
   supports, and a locator label such as `Fig. 3b`. Speaker notes hold the set-up and the caveat.
6. The integrated model or conclusion.
7. Strengths and limitations, specific to this paper, with the appraisal lens named.
8. Two to four discussion questions for the group.

## Hand-off

Give the deck tool the outline, the figure ledger and the crop files. Build the deck through the
BiorOffice extension when it is installed, or the person's own slide tool; do not add a deck builder
to `scientific-artifacts`. Check afterwards that every image is a main-text crop, each result slide is
titled by its claim, and the slide count fits the talk.

## Slides that carry another person's unpublished work

A journal club on an unpublished manuscript is not this mode: it is `manuscript-peer-review`, and the
content stays on a private model.

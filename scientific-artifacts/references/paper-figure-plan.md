# Paper figure plan

Decide which figures a paper needs, in what order and with what job, before drawing any of them. Do this once the claims are settled and before the figures are built. It extends the exhibit map in `SKILL.md` section 2.

## 1. List the main figures

One row per main figure. If a row has no message, the figure is not ready to be drawn, and if two rows share a message, one of them is supporting material.

| Figure | Role (hook, overview, main result, validation, mechanism, limitation) | One-sentence message | Exhibit-map row | First-citing paragraph | Placed in (main text, supplement, slide, poster) |
|---|---|---|---|---|---|

- The message is a statement the data can support, written as a sentence with a verb. "Cohort selection" is a topic; "Of 1,000 records, 700 met every criterion" is a message.
- The first-citing paragraph is where the text first points to the figure. A figure no paragraph needs goes to the supplement or is cut.
- Keep the figure count small. A reader scans the figures before the text, so the first figure and the overview schematic carry most of the first impression.

## 2. Choose the hook figure

The first figure earns the reader's attention. Pick one option and say why.

| Option | Use when | Avoid when |
|---|---|---|
| A concrete, de-identified case followed through the method | The method's value shows on one worked example | The example is a person who could be identified, or is not typical of the data |
| A mechanism contrast (the usual approach beside the new one) | The advance is a change in how a step works | The contrast needs a straw-man baseline nobody uses |
| A headline teaser of the result | The gain is large and holds on held-out data | The result is small, fragile or only seen in development data |

Never put a teaser on page one that the results section cannot back up.

## 3. Choose the overview schematic

| Option | Use when |
|---|---|
| Pipeline (left to right) | The contribution is a sequence of steps |
| System (components and what they exchange) | The contribution is an architecture with several parts |
| Layered (stack, bottom up) | The contribution adds one layer to a known stack |

Box names equal the Methods headings, one to one and in the same order. Mark the new part with the focal style and nothing else. Specify it with `../schematic-spec/GUIDE.md`.

## 4. Keep the set coherent

- Same palette, same meaning of each colour, same line weights and the same type size in every figure at final width.
- The method of interest is the same colour everywhere it appears.
- Panel letters and numbering follow the order the text cites them.
- A term has one name across figures, captions and text.

## 5. Hand off

- Plots from data: `python-visualization` or `ggplot-visualization`; multi-panel assembly: `data-visualization/multipanel-figures`.
- Schematics and diagrams: `../schematic-spec/GUIDE.md`, `../diagram-design/GUIDE.md`.
- Finished files: `figure-qa` for journal specifications, then `claim-evidence-integrity` on every number in the figure and its caption.

## Origin

Original to Biorouter. The idea of planning a paper's figures by role (a hook, an overview, the results) comes from figure-design guidance published by HKUSTDial in Supervisor-Skills (a non-commercial, share-alike licence); no wording was taken from it, so this file is not covered by that licence.

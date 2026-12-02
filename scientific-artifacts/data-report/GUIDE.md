<!-- Adapted for Biorouter from glebis/claude-skills tufte-report at 6ad40256 (MIT, Copyright (c) 2025-2026 Gleb Kalinin; see ../LICENSE-UPSTREAM): its block catalogue, design tokens, scope limits and chart guidance, rewritten here. Not taken: scripts/serve.py and its preview-server guide (a live-reload web server), the web-font and Chart.js CDN loading, and the skill's own example data. -->

# Data report

A standalone data report: one HTML file that answers one question with a few figures, tables and short prose, in an editorial layout. Use it when the report has to travel as a file someone opens in a browser. For a figure or dashboard shown inside the chat, use the Auto Visualiser (`render_dashboard`); for a Quarto or R Markdown report, use `reporting/quarto-authoring` or `reporting/rmarkdown-reports`; for a manuscript table, `reporting/publication-tables`.

The generator here is `scripts/build_report.py`. It reads a JSON file of validated numbers and writes the page itself. It does not pass the data through Pandoc (Pandoc's `--sandbox` limits what readers and writers may open, but it does not limit filters or PDF production and it does not stop a document from reading an image it names, so it is not relied on here), it starts no server and it never loads a script, font or image from the web. The page has no script at all, a Content Security Policy that forbids every network request, no links except in-page anchors, and charts drawn as inline SVG with a text description of the values.

## 1. Ask before building

1. What data do you have, and is any of it from patient-level records? (This sets `meta.patient_level_source`.)
2. What is the one question the report answers? It becomes the title line and decides what stays.
3. How many sections? At most eight.
4. Who opens it and where (email, shared drive, a website)? Anything that leaves the institution needs the data owner's approval first.

## 2. Limits that keep it readable

- One primary question. Each section answers one sub-question.
- At most eight sections, and at most two kinds of chart in a section (a primary chart and one supporting chart or table).
- At most three series per chart (use small multiples for more), and each series has a name. Line or bar only. No pie, donut, radar or 3D chart.
- Every chart has a one-sentence caption and a y-axis label with units. Two charts never sit back to back: put prose or a table between them.
- The state line under each heading is one sentence of under 20 words that states the conclusion with a number ("Median wait fell from 40 to 31 minutes"), not the topic.
- Every KPI names its source. A number with no source does not go on the page.
- No claim of a relationship the report did not compute. Report r = 0.10, not "a strong link".
- No decoration: no animation, no gradients that carry no data.

## 3. Colour and type

Three colours at most per chart, each one meaning something: `primary` blue (#0072B2), `secondary` vermilion (#D55E00), `tertiary` green (#009E73), from the Okabe and Ito colour-vision-safe set. Status uses a left rule in red, amber or green plus the words, never colour alone. Prose is a serif stack, numbers a monospace stack with tabular figures so columns align. Both are system fonts, so the page renders the same offline.

## 4. The data file

`assets/example-report.json` is a complete invented example. Shape:

```
meta:     title, question, generated (a month or year), sources [text], patient_level_source (true or false), subtitle?
kpis[]:   label, value (number or text), source, unit?, status? (red|amber|green), sparkline? [numbers], context?, n?
sections[] (1 to 8): title, state_line, blocks[]
blocks:   { type, caption?, data }
```

Block types and their `data`:

| Type | Data | Notes |
|---|---|---|
| `trend-chart` | `chart_type` (line or bar), `labels`, `datasets` [{label, values, color?, counts?}], `counts?`, `y_label`, `title?` | Up to three series; the third line is dashed |
| `strip-chart` | `rows` [{label, value, note?}], `counts?`, `max_value?`, `value_label?`, `color?` | Ranked or periodic bars |
| `heatmap` | `labels`, `series` [{week, values}], `max_value?`, `color?`, `counts?` | A grid with the number in each cell |
| `correlation-matrix` | `variables`, `matrix` (square, -1 to 1) | Blue positive, vermilion negative |
| `data-table` | `columns` [{key, header, align?, type?, counts?, measure?}], `counts?`, `rows` | A column of `type: sparkline` takes a list of numbers; a row may set `highlight` |
| `narrative` | `content`, `style` (body, aside or flyout) | `**bold**` only; an `aside` after a chart sits beside it |

Put `"counts": true` in the block's `data` (a `trend-chart`, `strip-chart`, `heatmap` or `data-table`) when its values are counts, so the small-cell rule applies to every value in it. A `trend-chart` dataset or a `data-table` column may carry its own `counts` flag instead, and a table column keyed `n` or `count` is always checked. A count must be a number: a count given as text is refused. A whole number with nine or more digits in a table cell or KPI value is refused as a possible identifier; set `"measure": true` on a table column that really holds such a measure. Text is escaped: write plain text, not HTML.

Compose each section as chart, aside, table, aside. Use flyouts rarely, for a method note or an action.

## 5. Build and check

```bash
cd "$SKILL_DIR/data-report"
python3 -I scripts/build_report.py report.json -o report.html
python3 -I scripts/build_report.py --self-test
```

The build fails, and writes nothing, when a limit above is broken, a number is missing or not finite, a series has the wrong number of values, or a patient-level rule fires. It refuses to overwrite an existing output. Exit 1 means the data broke a rule (the messages say where), 2 a usage error. Then open the HTML in a browser and look at it at desktop and phone width, and at print.

## 6. Patient-level sources

Set `patient_level_source` to `true` whenever any figure came from patient-level records. Then the generator refuses:

- a count below the small-cell minimum (default 11, set with `--min-cell`) in any count field, table column named n or count, KPI `n`, or any block marked `counts`;
- a full date in any text (coarsen to month or year);
- text shaped like an identifier (a long digit run, an email, a phone number, a record number or a social security number shape);
- any link or URL scheme.

Suppress or merge a small cell in the analysis, not on the page: hiding a value with CSS, a collapsed section or a zero-height row leaves it in the file. The page carries aggregates only. These rules catch common slips; they do not make a dataset de-identified, and they do not replace the data owner's review. For anything clinical, say that the report is for research use and is not a clinical record.

## 7. Hand back

The HTML file, the JSON it was built from (kept with the analysis that produced the numbers), the exact command, and what you looked at in the browser. Run `claim-evidence-integrity` on the numbers and sentences when the report supports a decision.

## Related

- `../SKILL.md` for the artifact contract and exhibit map
- The built-in Auto Visualiser for charts inside the chat

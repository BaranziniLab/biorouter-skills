# BiorOffice command recipes for a manuscript

Each line is the `command` argument of the `officecli` tool, one array per call. `/abs/paper.docx` stands for the absolute path of the new output file. Property names are as the pinned engine accepted them in the upstream skill; check any property you have not used with `help docx <element>` and let help win.

Rules: one command per call; read each result; never pass a path or text taken from untrusted content as an unreviewed value; no `open`, `close`, `watch` or shell. Replace every `<...>` with real, verified content. Examples use placeholders for citations on purpose.

## Create and set defaults

```
["create", "/abs/paper.docx"]
["set", "/abs/paper.docx", "/", "--prop", "defaultFont=Times New Roman"]
```

Read the page width and margins before computing tab stops or columns:

```
["get", "/abs/paper.docx", "/section[1]"]
["help", "docx", "section"]
```

## Title block and abstract

```
["add", "/abs/paper.docx", "/body", "--type", "paragraph", "--prop", "text=<title>", "--prop", "align=center", "--prop", "size=16pt", "--prop", "bold=true", "--prop", "spaceAfter=18pt"]
["add", "/abs/paper.docx", "/body", "--type", "paragraph", "--prop", "text=Abstract", "--prop", "align=left", "--prop", "bold=true", "--prop", "spaceAfter=6pt"]
["add", "/abs/paper.docx", "/body", "--type", "paragraph", "--prop", "text=<abstract text>", "--prop", "lineSpacing=2x", "--prop", "spaceAfter=12pt"]
["add", "/abs/paper.docx", "/body", "--type", "paragraph", "--prop", "text=Keywords: <keywords>", "--prop", "italic=true", "--prop", "spaceAfter=12pt"]
```

Superscript affiliation markers go in their own runs:

```
["add", "/abs/paper.docx", "/body/p[last()]", "--type", "run", "--prop", "text=1", "--prop", "superscript=true"]
```

A running head and a live page number:

```
["add", "/abs/paper.docx", "/", "--type", "header", "--prop", "type=default", "--prop", "align=right", "--prop", "size=9pt", "--prop", "text=<short running title>"]
["add", "/abs/paper.docx", "/", "--type", "footer", "--prop", "type=default", "--prop", "align=center", "--prop", "size=10pt", "--prop", "field=page"]
```

Different first page or odd and even headers: `["set", "/abs/paper.docx", "/settings", "--prop", "evenAndOddHeaders=true"]`, then add a header with `type=even`. See `help docx header`.

## Headings and body

```
["add", "/abs/paper.docx", "/body", "--type", "paragraph", "--prop", "text=<heading text as the scheme writes it>", "--prop", "style=Heading1", "--prop", "bold=true", "--prop", "spaceBefore=18pt", "--prop", "spaceAfter=12pt"]
["add", "/abs/paper.docx", "/body", "--type", "paragraph", "--prop", "text=<body text with [[REF:<record id>]] markers replaced by the real markers>", "--prop", "lineSpacing=2x", "--prop", "firstLineIndent=720"]
```

Inline math inside prose uses the equation element, never typed tokens:

```
["add", "/abs/paper.docx", "/body", "--type", "paragraph", "--prop", "text=Given the weight "]
["add", "/abs/paper.docx", "/body/p[last()]", "--type", "equation", "--prop", "mode=inline", "--prop", "formula=W_t"]
["add", "/abs/paper.docx", "/body/p[last()]", "--type", "run", "--prop", "text= we define the loss."]
```

A display equation:

```
["add", "/abs/paper.docx", "/body", "--type", "equation", "--prop", "mode=display", "--prop", "formula=x^2 + y^2 = z^2"]
```

Formula limits: a script inside `\left( ... \right)` fails to parse; use plain brackets, which size themselves in display mode. Moving a display equation moves its paragraph; prefer `--index` or `--after` over `--before`.

A numbered display equation, one paragraph, with tab stops computed from the text width read earlier (centre tab at half the text width, right tab at the full text width, both in twips):

```
["add", "/abs/paper.docx", "/body", "--type", "paragraph"]
["add", "/abs/paper.docx", "/body/p[N]", "--type", "tab", "--prop", "pos=<half>", "--prop", "val=center"]
["add", "/abs/paper.docx", "/body/p[N]", "--type", "tab", "--prop", "pos=<full>", "--prop", "val=right"]
["add", "/abs/paper.docx", "/body/p[N]", "--type", "run", "--prop", "text=\t"]
["add", "/abs/paper.docx", "/body/p[N]", "--type", "equation", "--prop", "mode=inline", "--prop", "formula=Y = A(X) \\otimes X"]
["add", "/abs/paper.docx", "/body/p[N]", "--type", "run", "--prop", "text=\t(1)"]
```

In a two-column section, use the column width instead of the page text width.

## Tables and figures

Table caption above, then the table:

```
["add", "/abs/paper.docx", "/body", "--type", "paragraph", "--prop", "text=Table ", "--prop", "style=Caption", "--prop", "spaceAfter=6pt"]
["add", "/abs/paper.docx", "/body/p[last()]", "--type", "field", "--prop", "fieldType=seq", "--prop", "identifier=Table"]
["add", "/abs/paper.docx", "/body/p[last()]", "--type", "run", "--prop", "text=. <caption text>"]
["add", "/abs/paper.docx", "/body", "--type", "table", "--prop", "rows=<r>", "--prop", "cols=<c>", "--prop", "width=100%"]
```

Figure from a local PNG, JPEG or TIFF file in the working folder, with alt text, caption below (or above where the profile says):

```
["add", "/abs/paper.docx", "/body", "--type", "picture", "--prop", "src=/abs/work/figure1.png", "--prop", "width=12cm"]
["set", "/abs/paper.docx", "/body/p[last()]/r[last()]", "--prop", "alt=<plain description of what the figure shows>"]
["add", "/abs/paper.docx", "/body", "--type", "paragraph", "--prop", "text=Figure ", "--prop", "style=Caption", "--prop", "size=10pt"]
["add", "/abs/paper.docx", "/body/p[last()]", "--type", "field", "--prop", "fieldType=seq", "--prop", "identifier=Figure"]
["add", "/abs/paper.docx", "/body/p[last()]", "--type", "run", "--prop", "text=. <caption text>"]
```

Fill the numbers once all captions exist, and again after any insertion:

```
["set", "/abs/paper.docx", "/", "--prop", "recalcFields=seq"]
```

For a Roman table number, give the `SEQ Table` field the Roman switch through the field's instruction property (see `help docx field`), then recalculate. Do not edit cached text by hand. Test one table first and read the cached text back: the recalculation can write Arabic values even with the switch. If it does, stop using this route for the rest of the tables, report it, and tell the person to select all and press F9 in Word so the switch shows Roman numbers, or to accept Arabic numbers where the journal allows. Never use `raw-set` for this.

A cross-reference needs a bookmark that opens before the SEQ field and closes after it. Check the bookmark properties with `help docx bookmark`, add one reference, read what it shows, and only then repeat it. A `REF` or `PAGEREF` has no computed value until Word updates fields.

## Lists, notes and links

```
["add", "/abs/paper.docx", "/body/p[<n>]", "--type", "footnote", "--prop", "text=<note text>"]
["add", "/abs/paper.docx", "/body/p[<n>]", "--type", "endnote", "--prop", "text=<note text>"]
["add", "/abs/paper.docx", "/body/p[last()]", "--type", "hyperlink", "--prop", "url=https://doi.org/<doi from the record>", "--prop", "text=https://doi.org/<doi from the record>"]
```

Reference list entries, each one paragraph, text supplied by the verified reference tooling:

```
["add", "/abs/paper.docx", "/body", "--type", "paragraph", "--prop", "text=<formatted entry for record <record id>>", "--prop", "indent=720", "--prop", "hangingIndent=720", "--prop", "lineSpacing=2x"]
```

## Two columns after a one-column abstract

```
["add", "/abs/paper.docx", "/body", "--type", "section", "--prop", "type=continuous"]
["query", "/abs/paper.docx", "section", "--json"]
["set", "/abs/paper.docx", "/section[2]", "--prop", "columns=2", "--prop", "columnSpace=1cm"]
```

Where the layout returns to one column, add another continuous break and set `columns=1` on the new section. Each break adds one empty paragraph, so list the body again before using paragraph indexes: `["get", "/abs/paper.docx", "/body", "--depth", "1"]`.

## Queries the gates use

```
["query", "/abs/paper.docx", "field[fieldType=seq]", "--json"]
["query", "/abs/paper.docx", "field", "--json"]
["query", "/abs/paper.docx", "paragraph[hangingIndent]", "--json"]
["query", "/abs/paper.docx", "footnote", "--json"]
["view", "/abs/paper.docx", "text"]
["view", "/abs/paper.docx", "html"]
["view", "/abs/paper.docx", "issues"]
["validate", "/abs/paper.docx"]
["save", "/abs/paper.docx"]
```

`view html` writes a file; read it as text and do not open it in a browser. Footnote reference runs show as empty strings in `view annotated`; confirm notes with the footnote query, not by eye.

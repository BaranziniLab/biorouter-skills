# The checks, and what they mean

> **What this is.** What each audit check looks at, how serious a failure is, and what only a person can judge.
> **Status:** Current.
> **Audience:** the agent running the audit and the person reading its report.

The standards behind the checks are Section 508 (which points to WCAG 2.0 Level AA for electronic documents), WCAG 2.1 and PDF/UA (ISO 14289) for the structure of an accessible PDF. The audit measures a subset of the file's technical features. Passing every check is not conformance, and the report says so.

## Must fix

| Check | What it looks at | Fixed by |
|---|---|---|
| `document_title` | A title is set and is not a file name | `apply_fixes.py` (with the person's title) |
| `language` | The document language is set and is a language tag | `apply_fixes.py` |
| `display_doc_title` | The viewer shows the title instead of the file name | `apply_fixes.py` |
| `tagged_pdf`, `structure_tree` | The file is marked tagged and has a structure tree | the source document or Acrobat; not this skill |
| `figure_alt_text` | Every `Figure` element has alt text | `apply_fixes.py` for tagged files |
| `scanned_pages` | A page that holds images but no text needs OCR first | OCR, then tagging; not this skill |

## Should fix

| Check | What it looks at | Fixed by |
|---|---|---|
| `headings` | Heading levels in order, a first H1, one H1 | the source document; tag editing in Acrobat |
| `tables` | A table has header cells (`TH`) | the source document; Acrobat's table editor |
| `lists` | A list is made of list items | the source document |
| `links` | A link has a description that is not "click here" or a bare address, and sits in the structure tree | the source document; Acrobat |
| `fonts_embedded` | Fonts are embedded, so text maps to characters | re-export with fonts embedded |
| `xmp_title` | XMP metadata carries the same title (PDF/UA wants it) | `apply_fixes.py` |
| `bookmarks` | A file over 20 pages has bookmarks | the source document's heading styles |

## Informational

`pdfua_claim` reports whether the file claims PDF/UA. The claim is not validated here, and an unvalidated claim is not evidence. `author` and `subject` are optional. They are embedded in the file and show in file properties, so only add them when the person wants them.

## Needs a person

| Judgment | Why a script cannot make it |
|---|---|
| Reading order | The audit lists the tag order per page, never whether it matches what a reader should hear. Listen with a screen reader, or step through Acrobat's Reading Order view. For a poster, check that the columns read in the order the author means. |
| Alt text quality | Alt text should say what the figure conveys in context: for a chart, the trend and the takeaway, not "bar chart". Two sentences at most. A figure whose full content is in the caption can have short alt text that points to it. |
| Decorative figures | A figure that adds nothing for a reader is marked as an artifact, which is a choice about the author's intent. |
| Colour contrast | Text against background needs enough contrast (WCAG 4.5 to 1 for body text), and no meaning may rest on colour alone. |
| Link destinations | Where a link goes. The scripts never fetch a link. |
| Form fields | Labels and tab order. |
| Maths and chemistry | Equations in a paper need a text alternative or tagged maths; check them by hand. |

## Related documentation

- [remediation-paths.md](remediation-paths.md)
- [verification.md](verification.md)

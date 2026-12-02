# Conversion integrity

A conversion changes the container of a document, never its content. Use this when a manuscript, report or slide text moves between Markdown, DOCX, LaTeX and PDF, or when a tool rewrites a file to fit a template.

## Rules

1. The converter never edits content. It does not shorten a sentence, merge a section, drop a caption or reword to make a page limit. If the result is too long, report it and let the author decide.
2. Count before and after, and compare. Convert only when the source file is kept unchanged beside the output.
3. Strip build markers (comments, tracked-change tags, placeholder tokens) only after the checks below pass, and say what was stripped.
4. A check that could not run is reported as not run. Never count it as passed.

## Checks

| Check | How | Fails when |
|---|---|---|
| Word count | Count words of body text in source and output, excluding headers, footers and the reference list | They differ by more than the converter's known list or hyphenation noise (state the tolerance used) |
| Section count and titles | List headings in both, in order | A heading is missing, renamed or reordered |
| Tables | Count tables, rows and columns, and compare every cell of numeric columns | A table is missing, split or has a changed value |
| Figures | Count figure files and figure references, and compare each caption | A figure is missing, unreferenced or has a different caption |
| Equations | Count display equations, and render both | A formula is dropped or turned into an image of different content |
| Citations | Count in-text citations and reference-list entries | Either count differs, or a citation key shows unresolved (`?`, `[1]` placeholder) |
| Cross-references | Resolve every figure, table and section reference | A reference reads "Figure ??" or points to the wrong item |
| Links and footnotes | Count both | A footnote is lost or merged |

Run the comparison on extracted text from both files, not by eye. For a PDF output, extract the text with a PDF text tool and compare, then render the pages and look at them.

## Report

State the source and output files, the commands run, each check with its two counts, anything that could not be checked, and anything stripped. If a check fails, deliver nothing as final.

## Related

- `SKILL.md` for the artifact contract and exhibit map
- `claim-evidence-integrity` for numbers and citations after conversion

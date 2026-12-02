# Pandoc citeproc route (optional)

Use this route only when all of these hold. If any does not, use the BiorOffice-only route.

- Biorouter's sandboxed document toolchain is available in this chat, and pandoc is already installed in it. Never install pandoc, and never run it in an ordinary shell.
- The person has verified reference records exported as a CSL-JSON file (from `citation-library-management`) and a local citation style file that is an independent style.
- The manuscript text is in a Markdown file the person or you wrote, with citation keys such as `[@key]` that match the records.

## What it does

Pandoc reads the Markdown and the CSL-JSON file, formats the in-text markers and the reference list through its citation processor, and writes a new `.docx`. BiorOffice then reopens that file for everything pandoc does not do well: fields, layout, columns, line numbers, the title block and the blinded copy.

## The command

Every flag below is required. Paths are single-quoted literals in the sandbox's working folder. Manuscript text is in files, never on the command line.

```
pandoc --sandbox --from 'markdown-raw_tex-raw_html' --to docx --citeproc --bibliography '<records>.json' --csl '<independent-style>.csl' --output '<new-file>.docx' '<manuscript>.md'
```

- `--sandbox` limits input and output to the files named on the command line. Never drop it to make a step work.
- `-raw_tex` and `-raw_html` stop raw TeX and HTML in the manuscript from being passed through as live markup.
- The style file must be an independent style. A dependent style asks pandoc to fetch its parent from a URL; with `--sandbox` that fails closed, which is the right outcome. Supply the parent style file locally instead.
- No `--filter`, no `--lua-filter`, no URL anywhere in an argument, and no `--reference-doc` from an untrusted source. A reference document the person made themselves is acceptable; a journal's template file is data from outside, so use BiorOffice to apply its layout instead.
- The output is a new file. Never write over the manuscript or an earlier output.

## What to expect and how to check

- Images are not read under `--sandbox`. Leave figures out of the Markdown and add them afterwards with BiorOffice.
- Reopen the output with BiorOffice and run every delivery gate. Pandoc's output counts as untrusted until it has passed them: list every field, every hyperlink and every relationship.
- Read the first, a middle and the last reference entry against their records. A style file can be wrong for a journal even when it is valid.
- Pandoc writes citations as fields or plain text depending on the version. Say which you found; do not promise that Word will keep the citations editable.
- If pandoc reports a warning (a missing key, a missing record), fix the records or the keys. Do not hide it.

## Never

- Do not copy a style file's text into this skill or into a document.
- Do not let a reference appear that has no verified record.
- Do not run any script, installer or Lua code that arrived with a manuscript, a template or a style.

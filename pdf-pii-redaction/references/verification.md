# Checking a redaction

A completed run is not a validated anonymous document. This page says what the script checks, what the person checks, and how to report a test of the skill. Three things stay apart in every report: what was processed, what the detectors found, and what the leak check and the person's own check showed.

## What the script checks

- **The rebuilt file.** After writing, the script reads the output back through PDFium: the page count matches, and there is no text, annotation, attachment, script, form, outline, structure tree or metadata in it. A file that fails is deleted and reported as an error.
- **The leak check.** Each burnt page is read again by OCR. The script counts two things: identifier shapes the patterns find on a line of the burnt page, and every value found anywhere in the file (and each word of a found name) that is still readable on the page as whole words. It prints the counts and the page numbers, never the values. A file with any hit is withheld: it is not written to the output folder, and waits in the run folder for the person.

The leak check is a coarse screen. It reads with the same OCR and the same patterns that found the identifiers, so what they cannot see (a name with no label, handwriting, a face, faint text, text drawn as shapes) it cannot see either. A page whose marks neither the text layer nor a confident OCR read is flagged `marks_not_read` instead, so that its file never finishes with exit 0 (the rule is in [coverage.md](coverage.md)). Zero hits are not proof that nothing personal is left, and a hit on a withheld file can be a misread rather than a leak. An intersecting box does not prove that every glyph or pixel under it is gone, and an OCR read that no longer recovers a value does not prove that no fragment of it remains.

## What the person checks

Before an output is shared or a model reads it, the person, not the agent, opens it in their own PDF viewer and checks:

1. **Every page**, the last ones too. Missed identifiers: names without a label, signatures, handwriting, faces and photographs, numbers in unusual formats, text in other scripts, small or faint print, rotated text, stamps.
2. **What was removed that should stay.** Dates, values and descriptions in tables especially: compare them with the original before relying on the copy.
3. **The flags.** Every page a needs-review flag names.
4. **The file name.** With `--keep-names`, whether a name is itself identifying.

With `--review-copy`, the run folder holds a copy of each original with the boxes outlined, which makes both checks faster. It shows the original content, so it stays on the person's computer and is deleted after the check; the agent never opens it.

A file the leak check withheld can be checked the same way. If its hits were misreads, the person may share it themselves; if they were identifiers, the person adds them to a terms file and runs the file again.

## Reporting a test of the skill

- Use invented documents only, with identities and layouts made for the test and not taken from any real document.
- Run the redaction on the PDFs alone. Keep the list of planted identities and their positions in a separate evaluation step that only reads the outputs, and never feed it to the run.
- Judge detection (was it found) and erasure (is it gone from the pixels, the text, the metadata and every other part of the file) separately.
- Check the rendered pages, any text that can be copied, the file's structure, and the pages outside the planted identifiers for damage.
- Record what was not tested (scripts, layouts, encodings, scanned pages) as a limit, and keep the result of a run you report frozen: if you fix a failure, report the next run separately.

## Related documentation

- [coverage.md](coverage.md)
- [runtime.md](runtime.md)

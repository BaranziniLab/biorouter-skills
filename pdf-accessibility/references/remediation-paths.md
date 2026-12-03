# Remediation paths

> **What this is.** Which route to take for each kind of PDF, and why most fixes belong in the source document.
> **Status:** Current.
> **Audience:** the agent choosing a route and the person who will make the fix.

A PDF is accessible mainly because of its tags, and the best tags come from the program that made it. Fix the source when the person has it; use Acrobat's tagging when they do not; apply this skill's metadata fixes in either case.

## Which route

| What the audit shows | Route |
|---|---|
| Tagged, with a few failures (title, language, alt text) | Run `apply_fixes.py`; check the rest by hand |
| No structure tree, text present | Re-export from the source with tags on (see below), or run Acrobat Pro's Accessibility, Autotag Document, review the tags, save, then audit again and apply the metadata fixes |
| Pages that hold only images | OCR the file first (Acrobat's Scan and OCR, or the person's own tool), then tag; the OCR text needs a proofread |
| Not marked tagged but a tree exists | Open the file in Acrobat and check why; do not set the flag by script |
| Encrypted | The scripts refuse it. The person removes the restrictions on their own authority and supplies a new file |

This skill does not generate a structure tree. A tag tree written by a script has to bind every tagged piece of content to the right element, keep real content out of the "artifact" bin and survive a validator; getting that wrong hides text from screen readers while the file claims to be tagged. Autotag in Acrobat or the source application does that work better, and a person then reviews it.

## Fixing the source

- **Word and PowerPoint**: use the built-in heading styles, give every picture alt text in the program, mark decorations as decorative, give tables a header row, then export or save as PDF with the "document structure tags for accessibility" option on. The Accessibility Checker in the program finds most problems before export.
- **LaTeX**: tagging is available in recent releases through the `\DocumentMetadata` command with tagging switched on, and is still maturing. Check the result with the audit; many papers will still need Acrobat for tag fixes. Set the title and language in the metadata, and give each figure alt text.
- **Google Docs**: use heading styles and alt text; the PDF download carries tags.
- **Posters and slide decks**: a poster made in PowerPoint exports well when each text box is a placeholder with a reading order set in the Selection Pane. A poster built from loose text boxes in a design tool rarely tags well; export the text-heavy parts from the office application.
- **Course material**: remediate a document once, at the source, and keep the source. Re-remediating exports each term wastes the work.

## Redaction and de-identification

Personal identifiers come out first, then accessibility is fixed. A fix made before a redaction writes descriptions into the file's hidden fields (subject, alt text, link text, bookmarks) that a later visible redaction does not touch.

`pdf-pii-redaction` rebuilds a PDF from page images, so its output has no text and no tags: it is a set of pictures, and this skill's audit will call every page a scanned page. An accessible redacted file therefore means redacting in the source document (or the text) and exporting a tagged PDF afterwards, or OCR and tagging of the redacted pictures followed by a careful proofread. Never skip the proofread of OCR text on a redacted file.

## What to say about legal status

An accessibility audit is not legal advice and the scripts cannot certify conformance with Section 508, the ADA or WCAG. Name the standard the person's institution uses, say what was checked and what was not, and point to their accessibility office for a conformance decision.

## Related documentation

- [checklist.md](checklist.md)
- [verification.md](verification.md)

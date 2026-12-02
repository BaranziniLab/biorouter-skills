# Blind-review residue scan

> Written for Biorouter by the Baranzini Lab. The checklist of places where author identity survives was shaped by a submission-package verifier in Imbad0202's academic-research-skills-codex (CC BY-NC 4.0, commit d300ddc). Only the idea of the checks was taken, and the code here is original.

A double-blind venue asks for a copy with nothing that names the authors. The usual leaks are in the file and not in the prose. `scripts/blind_residue_scan.py` reads the files you name and reports what it observes. It runs offline with the standard library and writes nothing.

## What it reads

| Check | Where it looks |
|---|---|
| PDF Info author | the `/Author` entry, in the file and inside inflated streams (older saved revisions can hold a different value) |
| PDF XMP | `dc:creator`, `dc:contributor` and `pdf:Author` in each XMP packet |
| DOCX properties | `dc:creator` and `lastModifiedBy` in `docProps/core.xml`, `Company` and `Manager` in `docProps/app.xml` |
| DOCX revisions and comments | the author of every tracked insertion, deletion and move, and every comment author and initials, in every Word part, including the `author` and `userId` values in `word/people.xml` |
| Acknowledgements | a heading for acknowledgements in the text |
| Self-citation phrasing | phrases such as "our previous work" or "we previously showed" |
| Author names | names you pass with `--names`, in the text (deleted text, headers, footers, footnotes and comments included for a DOCX) and in the file name |
| Blind copy present | with `--double-blind`, that a separate anonymized file was named and differs from the identified one |

Placeholders such as "Anonymous" and "Author" count as clean. Add others with `--allow`.

## Three statuses, never merged

- **found**: the file shows something that could identify an author. The report quotes it.
- **clean**: the check ran and saw nothing.
- **not_checked**: the check could not run, and the report says why. Examples: no names were supplied, the file is an encrypted PDF, a part of a DOCX declares a DTD (refused, because a DTD can make a small file expand without bound), an archive expands past the limits, or text was asked of a PDF (page text is not read from PDFs; scan the DOCX or LaTeX source).

A `not_checked` is never a pass. The exit status is 0 only when every check ran and saw nothing, 1 for any finding, 3 when nothing was found but something was not checked, and 2 for a usage or input error.

## Safety limits

The scanner never extracts an archive to disk. It refuses an archive with more than 2,000 entries, an entry that expands more than 200 times, or more than 200 MB in total. It reads no part above 25 MB and inflates no PDF stream above 20 MB. Any XML part with a document type declaration is refused. A file above 100 MB is not read.

## What a clean report does not show

It does not show that the manuscript is anonymous. It does not read page text of a PDF, images, figures, supplementary files, data repositories, code links, preprints that carry the same title, or the way the text refers to datasets and software that only the authors could name. A person reads the blind copy as a reviewer would before it goes out.

## Fixing what it finds

- Remove personal data with the editor's own tool (in Word, Document Inspector), accept or delete tracked changes and comments, then save a new copy and scan again.
- Export the PDF from the cleaned source, set the PDF's author field empty, and scan the PDF.
- Move the acknowledgements and funding statement to the title page or cover letter that reviewers do not see, if the venue allows.
- Rewrite self-citations in the third person ("Roe et al. showed", not "we showed"), and keep the citation in the list, because removing it hides evidence.
- Name the files by manuscript title and version, not by author.

## Checking page and word limits

`scripts/declared_limits_check.py` compares a manuscript with limits you copied from the venue's instructions, and only those. Run it with `--limits limits.json`. Keys: `abstract_words_max`, `main_words_max`, `title_chars_max`, `keywords_max` and `pages_max` (a PDF). It never supplies a limit itself, and a misspelt key is an error. A limit it cannot measure is `not_checked`.

## Self test

`python3 -I scripts/selftest_venue_tools.py` builds invented files in a temporary folder and checks both tools, including the refusals. It makes no network call.

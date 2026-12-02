# Blinded copy and clean copy

A blinded copy removes what could identify the authors or the institutions for peer review. Build it from the finished clean copy, as a new file, and check every place below. If a place cannot be cleared with a typed command, stop and tell the person to clear it with Word's Document Inspector on this one copy. Never fall back to `raw-set`.

## What to read and clear

| Place | How to read it | Notes |
|---|---|---|
| Title page, author list, affiliations, correspondence, funding and acknowledgments text | `view text` | follow the journal's rules on which statements move to a separate file |
| Core properties (author, last modified by, company, manager, title) | `get` on the document root, `help docx document` | the engine's own default author names are not the person's, and still must be cleared |
| Comments: author names and initials | `query comment --json` | also check `word/people.xml` through `raw` for emails or directory ids |
| Tracked changes: author names | `query` for revisions | accept or reject as the person decides before blinding |
| Headers and footers | `view text`, `get` on header and footer paths | running heads often carry names |
| Footnotes and endnotes | `query footnote`, `query endnote` | self-citations written in the first person |
| Fields that reveal identity | `query field --json` | `AUTHOR`, `USERNAME`, `LASTSAVEDBY`, `FILENAME`, `DOCPROPERTY` |
| Document template path in the settings | `raw` on the settings part | a user folder name can sit there |
| Custom properties and app properties | `raw` on the properties parts | company, manager, template, custom keys |
| Alt text and image properties | `get` on each picture | alt text must describe the image, not name a lab |
| Image metadata | check the image files before embedding | EXIF and XMP can hold names and places |
| File name | the output path | name the file for the journal's format, not the author |
| Text in the body | `view text` | "our previous work", lab names, ethics board names, grant numbers, local place names |

## Three copies

- Clean copy: the version for the journal system or the person's records.
- Blinded copy: as above. Report each place checked and what it held. Report places you could not check.
- Revision pair: when the person is revising after review, a copy with tracked changes and a clean copy, plus a changes list for the response letter, which belongs to `scientific-manuscript-writing`.

Never claim a copy is anonymous. Say what was checked, and what the person should confirm in Word's Document Inspector.

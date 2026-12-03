# Anonymity for blind review, and resubmission traps

> **What this is.** What `anonymity_sweep.py` checks, what it cannot, and the mistakes that expose an author or carry an old version into a resubmission.
> **Status:** Current.
> **Audience:** the agent preparing a double-blind submission or a revised resubmission.

## The sweep

`anonymity_sweep.py PROJECT --pdf build/main.pdf --name "Jane Roe" --name Roe --affiliation "Example University" --email jane@example.org`

The person supplies the names, affiliations and emails. The script does not guess them, does not read git
history and sends nothing anywhere. It reports FAIL (the author is named), WARN (could identify) and, separately,
**NOT_CHECKED** for a check it could not make (no names given, no PDF given). A sweep with NOT_CHECKED lines is
not a clean sweep, and the summary line does not say "clean" when any exist.

Pass each surname as its own `--name`: a name part under four letters is not matched on its own.

| Code | Finds |
|---|---|
| A01 | a source comment that names the author (comments stay in the files you upload) |
| A02 | the author's name or an affiliation in the text |
| A03 | `\author`, `\affil`, `\email`, `\thanks`, `\orcid` still filled in |
| A04 | an acknowledgements, funding or `\thanks` block in the anonymized source |
| A05 | self-citation phrasing ("our previous work", "we previously showed") |
| A06 | a repository or archive link (GitHub, OSF, Zenodo) that may identify the authors |
| A07 | a bibliography entry whose author is "Anonymous" |
| A08 | the author's name in a file name |
| A09 | build by-products that carry paths and user names (`.synctex.gz`, `.fls`, `.fdb_latexmk`), a `.git` folder |
| A10 | PDF `Author`, `Creator`, `Producer`, `Title`, `Subject` or `Keywords` fields, and XMP creator fields |

## What it cannot see

- Identity in the **figures** (a logo in a plot, a slide master, an institution's colours), in embedded image
  metadata (EXIF), and in **supplementary files** you did not pass. Look at them.
- **Self-citation** that is the only way to say something. Write "Roe et al. showed" as "Roe et al. [12]" in third
  person, or follow the venue's rule; a person decides.
- Whether the PDF's text names someone: read the rendered pages (`build-gate-and-render-check.md`).
- Names in the repository history, branches or issue trackers behind a link.

## Anonymized variant

Keep the identified version and the anonymized one apart: two folders, or one source with a switch that is
off in the submitted build (`\newif\ifanon` and a documented change). A switch left on in the wrong build is
a common leak; run the sweep on the build you will upload, not on the source you believe you changed. If
the venue's class has a `review` option, use it; do not simulate it by hand.

## Resubmission isolation traps

A resubmission goes to a fresh set of eyes or a second round to the same ones. These are the ways an old
version, a reviewer reply or an author's identity ends up in the new files.

1. **Build in a fresh copy.** Stale `.aux`, `.bbl` and `.out` from the last round can keep removed citations or
   old numbers alive. Copy the source to a clean folder (not `build/`), or run `latexmk -C` inside the sandbox
   first, then build once.
2. **Check the `.bbl` is current.** Journals and arXiv often want it. Rebuild after the last `.bib` change.
3. **Tracked-change and marked-up files.** A `latexdiff` output, `\textcolor{red}` edits, `\todo` notes, `changes`
   package markup or a `response.tex` must not be in the file set sent as the clean manuscript. The pre-flight
   flags red text and `\todo` (P10).
4. **A reviewer-response file in the same folder** will be zipped with the source if you upload the folder.
   Keep the response letter outside the manuscript folder.
5. **Previous submission identifiers.** A manuscript number, a preprint link or "Revised from" line in a
   comment, a title page or the PDF metadata. The sweep reads comments and metadata; read the title page.
6. **Absolute paths** in `\input` or `\includegraphics` (P12) show the author's folders and fail elsewhere.
7. **Editing the anonymized file by hand after the sweep.** Run the sweep again on the final PDF.
8. **Supplementary material built from a different source tree** often has its own metadata and author block.
   Sweep it with the same names.
9. **A diff that exposes the earlier version.** A `latexdiff` PDF compares against a submitted PDF; share it only
   where the venue asks for a marked-up copy (`revision-diff.md`).

## Related documentation

- `revision-diff.md`
- `build-gate-and-render-check.md`

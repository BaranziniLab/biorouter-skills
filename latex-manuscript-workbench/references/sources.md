# Sources

> **What this is.** What this skill drew on, at which commit, under which licence, and what was only an idea.
> **Status:** Current.
> **Audience:** maintainers and anyone checking credit.

Upstream material was read as data, at the pins below, in empty folders; no upstream code was run. The scripts are new code written
for Biorouter. Full licence texts and copyright lines are in `LICENSE-UPSTREAM`; the structured record is in `PROVENANCE.md`.

## Adapted (text rewritten in Biorouter's words)

| Source | Pin | Licence | Used for |
|---|---|---|---|
| ARIS, `skills/paper-compile`, `skills/overleaf-sync`, `tools/overleaf_audit.sh` (wanshuiyin) | `da5ccc2a` | MIT | the build loop and its checks (`build-and-logs.md`, the log gate); the pull, push and divergence rules and the token rule (`overleaf-sync.md`); the idea of a token-pattern scan (`overleaf_guard.py scan`, written fresh) |
| christopherkenny/skills, `skills/latex-to-typst/` (the sibling `latex-to-quarto` was not read) | `46829385` | MIT | the LaTeX to Typst mapping tables and workflow (`latex-to-typst.md`); the converter is new code |
| typst/typst, `docs/content/guides/for-latex-users.typ` | `2a5eb389` | Apache-2.0 | the Typst guidance in `typst-authoring.md` (the package table, "LaTeX look" settings and limits) |

## Ideas only, in original wording, no text taken

| Source | Licence | Idea |
|---|---|---|
| jihe520/MathModelAgent, `skills/6verity`, `skills/typst-author` | no licence, custom non-commercial notice | that a Typst authoring route and a verification pass belong together |
| HKUSTDial/Supervisor-Skills, `skills/pre-submission-reviewer` (LaTeX dimension) | CC BY-NC-SA 4.0 | that LaTeX hygiene checks belong before submission |

## Refused

- K-Dense `latex-posters`, and its infographics skills: no per-skill licence field and authorship not confirmed, so nothing was taken. Poster work is in `scientific-artifacts`.
- Any publisher class, style or bibliography file: see `templates-and-licences.md`.

## What was checked against what

- The sandbox's read and write limits were checked on macOS 26 by running a hostile paper (shell escape, a write outside the build
  folder, a read of a file in the home folder) with and without the sandbox: without it the private file's text reached the PDF.
- TeX Live (latexmk, pdflatex, bibtex) was run on invented fixtures in the sandbox. The Typst compiler was not available when this
  skill was written, so Typst output is checked by the static check and by a known-answer comparison written from the Typst
  documentation, not by a compile. A person with `typst` installed should compile the converter's fixture once.

## Related documentation

- `templates-and-licences.md`

<!-- Biorouter addition: written for this skill, not part of sciwrite.
     scripts/apply_conflict_markers.py is adapted from the pseudo-merge skill
     in christopherkenny/skills (MIT); see LICENSE-UPSTREAM. -->

# Apply mode

Apply mode writes a review's suggested edits into the author's own file as
git conflict markers, so each one can be accepted or rejected on its own in
an editor's merge view or with git. Use it when the author says "apply these",
"put the edits in my file" or "let me accept them one by one".

## Rules

1. **Work on a copy, or on a clean tree.** The script writes
   `<name>.edits.<ext>` beside the source by default and leaves the source
   alone. It changes the source itself only with `--in-place`, and only when
   the file sits in a git work tree with no uncommitted changes to it, so
   `git checkout` can bring the original back. Do not change the author's
   file any other way. Tell the author which file will be written before you
   run it.
2. **Only accepted or listed edits.** Apply the pairs the author asked for.
   If the report holds both safe edits and proposals (see polish-mode.md),
   say which ones you are applying and apply no more.
3. **One edit, one block.** Each Original and Recommended pair becomes one
   block. A block always wraps whole lines: if the edit is in the middle of a
   line, the block holds that whole line before and after.
4. **Never inside code, equations or comments.** The script skips fenced code,
   display math, LaTeX math environments, shortcodes and comments. A percent
   sign starts a comment only in a TeX source (`.tex`, `.sty`, `.cls`); in
   Markdown or plain text it is ordinary text. It refuses
   a source that already has conflict markers.
5. **Report what did not match.** An edit whose original text is not in the
   file is reported as unmatched, with its text. Do not guess where it goes.
   An edit whose text is in the file but whose line already belongs to an
   earlier edit is reported as overlapping, not unmatched: a block wraps whole
   lines, so only one edit can land on a line. Tell the author, who can apply
   that edit by hand after resolving the first block, or run the script again
   once it is resolved.
6. **Check before you hand over.** Run the marker count against the number of
   edits applied, and confirm that resolving every block as "original"
   gives back the source exactly (the script's own test does this). Line
   endings are kept: a Windows (CRLF) file comes back with CRLF, markers
   included. A file that mixes CRLF and LF lines is refused, because one
   kind cannot be kept without changing the other.

## Report format it reads

Either form works, one pair per finding:

```
**Original:** The results shows that mice gained weight.
**Recommended:** The results show that mice gained weight.
```

```
- Original: "The results shows that mice gained weight."
- Revision: "The results show that mice gained weight."
```

A value may continue over several lines. The Reason or Why line is ignored.
Quote the original exactly as it appears in the source, including any LaTeX or
Markdown markup, so it can be found.

## Run it

```
python3 -I scripts/apply_conflict_markers.py REPORT.md SOURCE.md
python3 -I scripts/apply_conflict_markers.py REPORT.md SOURCE.md --section sec-methods
python3 -I scripts/apply_conflict_markers.py REPORT.md SOURCE.md --dry-run
```

`--section` takes a Quarto-style `{#label}` or the exact heading text and
limits the edits to that section. The script prints a short JSON summary:
pairs in the report, blocks written, unmatched originals, originals skipped because an earlier edit took
their line (`overlapping`), originals found
only inside code, math or comments (`skipped_protected`), matches left
outside the section, and the file written.

## What the author sees

```
<<<<<<< original
The results shows that mice gained weight.
=======
The results show that mice gained weight.
>>>>>>> proposed
```

"original" keeps the author's text and "proposed" takes the edit. The author
resolves each block with the editor's accept buttons, or by deleting the
marker lines and the side they do not want. When every block is resolved, no
marker line may remain; say so in the hand-over.

<!-- Added in 1.1.0 (story and structure track). Adapted in part from ai4s-research/ai4s-skills paper-writer references (MIT); see LICENSE-UPSTREAM. -->
# LaTeX build and layout gate

Run this before telling the person a LaTeX manuscript is ready for their review. It checks the
build and the layout. It does not check the science; the evidence audits in SKILL.md do that.
When the latex-manuscript-workbench skill is installed, it owns the detailed LaTeX procedure and this
file is the short gate.

## Work in small saved steps

LaTeX projects are big. Write each section to its own file as soon as it is drafted, append each
bibliography entry as soon as it is verified, and rebuild after each step. The files are the record;
the chat is not. A failed step then costs one section.

## Hard gates (all must pass)

1. **Clean build.** Delete the auxiliary files and build from scratch with the venue's engine and
   bibliography tool. The output file exists and is not empty.
2. **No undefined citations or references.** The log has none. Fix the missing key or label, never
   the warning text.
3. **Overfull boxes are a remediation loop.** List the widest, find the cause (an unwrapped table
   or figure, a long unbreakable token), fix it, rebuild until none remain. A very small box
   from a microtype adjustment may be left.
4. **Citation order follows the venue style.** Numbered styles number references by first
   citation. Never write citation numbers or object numbers into prose or captions by hand.
5. **Floats follow the text.** A figure or table appears after the paragraph that introduces it,
   in order of first mention, not collected at the end of a section.
6. **Every figure and table is cited, and every cited label exists.**
7. **No placeholder, sample or simulated number in the text or tables.** Search for template
   placeholders, "lorem", "TODO", "XX", and numbers that came from a sample or simulated run. A
   simulated number needs a disclosure in the caption, and a simulated comparison is never shown as
   a win.
8. **Tables are wrapped in floats with captions and labels.** A bare tabular block is not allowed.

## Soft checks

- Captions are complete sentences with units, n and what the error bars are.
- Table and figure text is legible at the print size.
- References have complete fields; no entry is invented.
- The compiled file's page count and anonymisation match the venue's current instructions as the
  author states them.

## Report

Return the gate results as a list: each gate, pass or fail, and for each failure the file and
line. State what was not run (for example, no LaTeX engine installed).

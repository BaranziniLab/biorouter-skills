# Cleaning a table into a new copy

> **What this is.** The rules for the clean-up phase: what to detect, what to ask, and what never to do to the person's workbook.
> **Status:** Current.
> **Audience:** whoever runs the spreadsheet-audit skill.

Adapted from the clean-data-xls skill of Anthropic's financial-services repository (Apache-2.0), changed to write a copy and to refuse the repairs that damage a workbook.

## What it detects

| Issue | Looks like |
|---|---|
| Whitespace | leading or trailing spaces, doubled spaces |
| Non-printing characters | control characters, non-breaking spaces |
| Mojibake | text such as `cafÃ©` from a wrong encoding |
| Casing | `usa`, `USA`, `Usa` in a categorical column |
| Number as text | `$1,200`, `1,200` or ` 17 ` stored as text |
| Percent text | `45%` stored as text (a decision, never automatic) |
| Dates | several formats in one column, or date cells beside date text |
| Identifier-like text | `00123` with leading zeros: reported, never converted |
| Mixed types | a column that is mostly one type with a few of another |
| Blanks | gaps in a mostly full column |
| Errors | error cells, which are not carried into the copy |
| Duplicates | exact duplicate rows after the approved fixes |

## Rules

1. **Scope** is a file path, a sheet number and an optional typed range. The first row is the header unless told otherwise.
2. **Propose first.** Show column, issue, count and proposed fix. Change nothing before the person answers.
3. **One category at a time.** Ask for a decision on each category in turn, then run the copy once with the approved set. Say how many cells changed per category. A sample of before and after values is shown only in a private chat, and only when asked.
4. **Never edit the source.** Not in place, not by saving over it. The command refuses an output path that equals the source, sits outside the approved folder or already exists.
5. **Never insert or delete a row or column in the source.** A library edit of that kind does not rewrite the references that pointed past it: formulas, defined names, chart ranges, validation and conditional formats then point at the wrong cells with no error shown. Helper columns and the cleaned table live in the new workbook. Duplicates are dropped only from the copy and listed.
6. **Write text as typed text.** A string that starts with `=` becomes a live formula in many libraries, and the text `#N/A` becomes an error cell that poisons every sum. The new workbook is built so that cannot happen, and the command re-reads it and removes it if it holds a formula or an error cell.
7. **Say what the copy loses.** Formulas become stored values; formatting, validation, charts, names, links, comments, macros and other sheets are not carried; date cells are written as ISO text. The Read me sheet of the copy says so too.
8. **A deliverable meant for sharing or de-identified** is built from the cleaned table as a new workbook, never from the source with cells removed.
9. **Overwriting an original value** in the copy needs an explicit request, an encoding repair included.

## Related documentation

- `formula-checks.md`
- `report-and-independence.md`

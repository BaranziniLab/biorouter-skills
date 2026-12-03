# Formula and workbook checks

> **What this is.** The check list behind the audit, with what the command reports and what a person or model has to read.
> **Status:** Current.
> **Audience:** whoever runs the spreadsheet-audit skill.

Adapted from the audit-xls skill of Anthropic's financial-services repository (Apache-2.0), rewritten for research workbooks.

## Checks the command runs

| Check | What it looks for | Severity |
|---|---|---|
| Error cells | `#REF!`, `#VALUE!`, `#N/A`, `#DIV/0!`, `#NAME?` stored in a cell | Critical |
| Broken reference | `#REF!` inside a formula, or a sheet name that is not in the workbook | Critical |
| Hardcode in formula | a number typed into a formula, such as `=A1*1.05`; 0, 1 and 2 are ignored as structure | Warning with a decimal, else Info |
| Inconsistent formula | a formula that differs from both neighbours in its row or column, which agree with each other | Warning |
| Pasted-over formula | a typed number between two cells that carry the same formula | Warning |
| Off-by-one range | a SUM, AVERAGE, MIN, MAX or COUNT over one column that stops next to another number in that column | Warning |
| Circular reference | a cell that depends on itself, directly or through others; Critical when iteration is off | Critical or Warning |
| External reference | a formula that points into another workbook | Warning |
| Hidden content | hidden sheets, rows and columns, and what hides in them | Info or Warning |
| Not computed | a formula with no stored result | Critical, and the audit is "not verified" |

The off-by-one and pasted-over checks are heuristics. They point to a cell to look at; they do not prove a mistake.

## Checks you do by reading

Look at the formulas the command pointed to, and at these, which need meaning:

- **Unit and scale mismatches**: thousands mixed with millions, a rate in percent next to a rate as a fraction, a dose in mg beside one in mcg.
- **Percent stored as a whole number**: 5 where 0.05 was meant.
- **Sign convention**: outflows positive in one block and negative in another.
- **Denominators**: a rate built from the wrong population, a mean of means, a total that adds subtotals twice.
- **Labels and headers** that no longer match the numbers under them.
- **Dates**: inconsistent formats or a mix of date and text in one column.

Read cell contents only with `--allow-values` and the person's say-so. In a public chat, ask the person to describe the structure instead.

## Link and connection findings

Report type and count only. A link target can be a network path that makes the operating system send credentials to a stranger's server, a web address whose request tells its owner the file was opened, or a local file that belongs to someone else. Judge "broken" inside the workbook.

## Related documentation

- `model-integrity.md`
- `report-and-independence.md`

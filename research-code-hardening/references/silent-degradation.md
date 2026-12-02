<!-- Adapted for Biorouter from the silent-degradation safety review (SECURITY-AUDIT.md) of ClawBio/ClawBio (commit aff1e26a51ef), MIT. Changes: the patterns are generalised from four genomic skills into a checklist for any analysis code, and rewritten in new words. See LICENSE-UPSTREAM. -->

# Silent degradation

Part of `research-code-hardening`. The most dangerous research code does not crash. It meets missing data, an unknown value or a failed step and carries on, quietly reporting that everything is fine. The cure is one design rule: **keep "tested and found normal" apart from "never tested".** Missing data must come out as missing, never as the value that means nothing is wrong.

## The pattern

A published safety review of a set of genomic analysis skills found the same failure again and again. A missing genotype was read as the reference genotype. A sample whose population label was unknown still earned a representation score. A failed command-line tool became a warning, and a missing output file became an empty table that read as "none found". Each of these under-reports risk and over-reports normality, and none of them raises an error.

## Checklist

Go through every function that reads data, looks something up, divides, or calls another program.

| Pattern | Why it is dangerous | Do this instead |
|---|---|---|
| A missing input becomes the neutral value (zero, the reference allele, "normal", an empty list) | Absence is reported as a finding | Carry a distinct missing state (`None`, `NaN`, `NOT_TESTED`) through to the report |
| A dictionary `.get(key, default)` or a spreadsheet lookup with a quiet default | Hides that the key was absent | Look the key up without a default, or test for it and say what was absent |
| A lookup that falls back to "unknown, assume fine" | The unmapped case is the one you most need to see | Return `indeterminate` or `unmapped`, and count how many |
| `try` and `except` that return a plausible result | A failure turns into an answer | Catch the narrowest error, and re-raise or return an explicit failure |
| A division guard that returns 0 (or 1) when the denominator is 0 | Invents a value | Return `NaN` and let later steps use the `nan`-aware statistic |
| An empty table treated as "zero hits" | A failed step looks the same as a clean result | Check that the step ran and its output file exists before counting; an empty result from a failed step is a failure |
| A failed subprocess logged as a warning | The pipeline goes on with nothing | Check the exit code, and make the failure fatal for steps the result depends on |
| An output path returned when the file was never written | The next stage reads a phantom | Verify the file exists and is non-empty before returning its path |
| An unrecognised file format parsed anyway, or read as the common one | Columns shift by one | Refuse a format you cannot identify |
| A field index that defaults to the first position when the field name is absent | Reads the wrong field | Look up by name, and fail when it is absent |
| Rows excluded from a denominator because they were missing | Scores drift toward the common case | State the coverage with the result, as in "3 of 5 sites tested" |
| Zero usable inputs still produces a full report | The report looks complete | Stop with a non-zero exit and say that nothing was analysed |

## Report states, not only values

A result that depends on tests that were not all run should say so beside the number. Use three outcomes, never two:

1. the analysis ran and gives this result;
2. the analysis failed, with a visible banner and the reason;
3. the analysis was skipped on purpose, with a note saying who skipped it and why.

Put the coverage (how much of the input was usable) in the header of the report, and refuse to render a report when the coverage is zero.

## Test it

For each function you changed, add a test that feeds it the missing case and asserts that the output is the missing state, not the neutral one: an empty file, a file with the key column absent, a sample with no calls, a command that exits non-zero. Then see the test fail against the old code, as the workflow in `SKILL.md` asks.

## What to report

The functions that defaulted to a neutral value, what each returns now, the tests that pin the missing state, and the places where you could not tell from the code what the right missing state is, which a person should decide.

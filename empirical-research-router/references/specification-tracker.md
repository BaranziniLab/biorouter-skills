# Specification tracker and triage order

## The tracker

When a project has more than one specification, give each its own row. A single "estimation done" line hides which variant still lacks standard errors or checks.

| Specification | Estimated | Inference | Robustness | Tabled | Reviewed | Open issue |
|---|---|---|---|---|---|---|
| S1 baseline | yes | yes | partial | yes | yes | none |
| S2 instrumental variable | yes | yes | no | yes | no | first stage not shown |
| S3 machine-learning estimate | yes | no | no | no | no | cross-fitting seed not saved |

Use one of four marks in each cell: `yes`, `partial`, `no`, or `n/a`, and write what is missing in the last column in a few words ("SE not clustered", "no placebo", "table not rebuilt after refit"). Keep one specification marked primary, chosen before results are compared, so the tracker cannot be read as a menu of results to pick from. Every specification stays in the table whatever it shows.

Fill it from evidence (see `resume-from-file-evidence.md`), not from memory, and update it when a specification changes: a refit invalidates the Inference, Robustness, Tabled and Reviewed cells of that row.

Keep the tracker in the project notes. It holds names and statuses only; no patient-level values.

## Triage order

When several problems are open, for example from a review of the design, a numerical check and a referee, fix them in this order, because an earlier fix can change everything after it.

1. Correctness: wrong answers. An identification failure, a coding error, an unstable computation, a leak between training and test data.
2. Inference: right estimate, wrong uncertainty. Standard errors at the wrong level, wrong intervals, unadjusted multiple tests.
3. Robustness: sensitivity to specification and sample choices.
4. Presentation: tables, figures, wording.
5. Documentation: replication package, comments, README.

After a correctness fix, re-check every later stage for the affected specifications before moving on. If a fix at level 1 or 2 changes the estimate, the robustness and presentation work already done on it is void.

## Dependency rules

- No robustness checks before the baseline estimate runs and its design has passed the identification gate.
- No standard errors reported before the clustering or sampling structure is settled.
- No simulation study before the data-generating process is checked against the model it is meant to test.
- No replication package before the results are final.
- Independent reviews of finished work can run together; a step whose input is another step's output cannot.

## Handoff note

At each change of stage write a short note in the project notes:

```
Phase: estimation
Done: baseline and IV estimated, tables built
Open: IV first stage weak (F below the usual threshold); cluster level to confirm
Next: robustness-and-sensitivity-analysis for S1; hold S2 until the instrument is reviewed
Can run together: reproducibility check and robustness for S1
```

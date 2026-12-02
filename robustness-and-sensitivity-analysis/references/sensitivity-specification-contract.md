# The sensitivity-specification contract

A named, reusable component of this skill: a way to run a person's own analysis script under 2 to
16 pre-declared specifications, keep every outcome, and summarise them descriptively. It is
adapted from the robustness workflow of K-Dense BYOK (MIT; see `LICENSE-UPSTREAM`). Its remote
upload and paid-compute path is **not** adopted: run it on the person's own machine or on
institutional compute, so private data never leaves.

## When to use it

When the sensitivity question is "does this estimate change under these defensible alternatives?"
and the analysis can be a script that takes parameters. Do not use it to search for significance.

## The specification file

```json
{
  "schemaVersion": 1,
  "design": "Observational cohort, adjusted difference in a continuous outcome",
  "metric": "adjusted difference", "unit": "score units", "nullValue": 0,
  "script": "analysis.py",
  "specifications": [
    {"key": "primary", "label": "...", "risk": "measured confounding",
     "rationale": "...", "seed": 7, "parameters": {"adjust_confounder": true}, "primary": true},
    {"key": "trimmed", "label": "...", "risk": "influential outliers",
     "rationale": "...", "seed": 7, "parameters": {"trim_outliers": true}}
  ]
}
```

Rules, enforced by `scripts/spec_contract.py validate`:

- **2 to 16 specifications.** Fewer is not a sensitivity analysis; more is a search.
- **Each one is tied to a design risk and a rationale.** `risk` names what could be wrong with the
  design (measured confounding, outcome definition, an influential cluster, exposure timing).
  Each is a defensible alternative, not a try at significance.
- **Exactly one is marked `primary`**, decided before any run.
- Keys are lowercase (`^[a-z][a-z0-9_-]{0,39}$`) and unique; each has an integer seed from 0 to
  2147483647 and a `parameters` object (at most 8000 characters, 8 levels deep). All specifications
  share one metric, one unit and one null value, so the numbers are comparable.

## The script's side

Called as `python3 SCRIPT --spec SPEC.json --output RESULT.json`. The spec file it receives has
`schemaVersion`, `key`, `seed`, `metric`, `unit`, `nullValue` and `parameters`. It must seed every
random library from `seed`, read nothing it was not given, and write:

```json
{"schemaVersion": 1, "metric": "adjusted difference", "unit": "score units",
 "estimate": 0.31, "qc": "pass",
 "interval": {"low": 0.12, "high": 0.50, "level": 0.95},
 "sampleSize": 600, "notes": "..."}
```

`qc` is `pass`, `warn` or `fail`. `estimate` must be a finite number for `pass` and `warn`; a
`fail` may omit it. A script that fabricates a number to avoid failing breaks the whole analysis:
a failed specification is reported as failed.

## Running and summarising

```bash
python3 -I scripts/spec_contract.py validate specs.json
python3 -I scripts/spec_contract.py run specs.json --out run1      # runs each, writes run1/summary.json
python3 -I scripts/spec_contract.py summarize specs.json --results run1/results
```

`run` calls the script once per specification with a timeout (600 seconds by default), writes each
outcome and log to disk and never drops a failure. `summarize` reads whatever result files exist.

## What the summary says, and does not say

- **Every specification appears**, in file order, with status `pass`, `warn`, `fail`, `missing`,
  `malformed` or `mismatch` (a result whose metric or unit differs from the file) and a reason.
- The **range, median and sign counts use QC-pass results only**, and the primary's rank in that
  list is given. Warnings are shown but not summarised.
- It is **descriptive sensitivity, not a vote**. Counting how many specifications are significant
  is not inference, and agreement of specifications that share data is not replication.
- The summary has no "best" field on purpose. If asked for the most favourable specification,
  report the table.
- If the primary has no QC-pass result, say that before describing the others.

## Limits

The script remains responsible for the estimand, the method and honest failure reporting. The
runner does not sandbox it. Run it only if it is the person's own code, and review it first if it
came from elsewhere.

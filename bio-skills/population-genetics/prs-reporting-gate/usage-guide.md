# PRS reporting gate: usage guide

Written for Biorouter. Research use only; the gate never allows an absolute risk or a clinical use.

## When to use it

A polygenic score has been computed for one person and someone is about to read a percentile, a decile or a "high, average or low" label. Run the gate first. Do not use it to choose a score, to infer ancestry or to compute anything.

## A worked run on invented evidence

```bash
python3 -I "$SKILL_DIR/scripts/prs_reporting_gate.py" --input "$SKILL_DIR/examples/raw_only_intermediate_ancestry.json"
```

The invented person sits between two reference groups, so the placement fails (R7), no evaluation in a single group can be matched (R8), the evaluation cohort partly overlaps the development data (R9), there is no reference distribution (R11) and the sensitivity of the percentile is unknown (R12). The status is RAW_ONLY: the raw score may be shown, the percentile may not, and `what_would_change_result` lists what each failed rule needs.

`abstain_sparse_genotype.json` stops at ABSTAIN (an unestablished build and a computable score that does not track the published one). `supported.json` passes every rule. Run `python3 -I "$SKILL_DIR/scripts/self_test.py"` to see the rule boundaries tested on invented data; it prints PASS.

## Collecting the evidence

| Evidence | Where it comes from |
|---|---|
| `score.weight_type`, `sex_specific` | the score's publication or its PGS Catalog record |
| `genotype.build` | the genotype file's header, checked against the scoring file |
| `harmonisation.*` | the scoring tool's own log (matched, located and mismatched variants) and a correlation of the reduced score with the complete score in a reference panel of the placed group |
| `ancestry.*` | the placement step, for example PCA projected onto a 1000 Genomes reference |
| `evaluation.units` | the Catalog's evaluation records; keep only single-ancestry units, and keep the interval and the null for each metric |
| `overlap.*` | the score's publication (cohorts used for discovery, training and tuning) against the evaluation cohort and against the person's source cohort |
| `reference.*` | the reference distribution step; `sensitive` is true when the percentile changes between equally defensible references |

Where a field is not known, write `null`. A null never passes.

## What to tell the person

Say the status, what may be shown, the first reason and what would change it. For RAW_ONLY and ABSTAIN say that the missing percentile is not reassurance. Do not discuss disease probability, screening or treatment from a polygenic score.

## Related documentation

- `SKILL.md`
- `references/score-audit.md`

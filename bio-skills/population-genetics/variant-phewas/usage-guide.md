# Variant PheWAS: usage guide

Written for Biorouter. Research use only.

## A worked run on invented records

```bash
python3 -I "$SKILL_DIR/scripts/orient_and_compare.py" --input "$SKILL_DIR/examples/invented_records.json"
```

The invented file has three fictional datasets, A, B and C, and one variant with effect allele T. What the output shows:

- Outcome `ICD10:X10` replicates between A and B (both p below 0.05 divided by the number of outcomes they share, same sign).
- In dataset B the record for `ICD10:X10` is stored with the alleles swapped, so its beta is negated before the comparison and `allele_flip_applied` is set.
- Dataset C pools dataset A's participants, so the pair A and C is listed as `not_independent` and gets no verdict.
- With three or more datasets and no shared participants, the output also holds `all_biobanks`, one verdict per outcome all datasets carry, with its own threshold. In this example A and C share participants, so it says `computed: false`.
- `ICD10:X30` in dataset B is `dataset_unreachable`: it is reported as not read, never as a null.
- The self-test also covers a swapped A/T or C/G record, whose direction is withheld.

Run `python3 -I "$SKILL_DIR/scripts/self_test.py"`; it prints PASS after checking each rule at its boundary.

## Input schema (`variant-phewas.input.v1`)

| Field | Meaning |
|---|---|
| `variant.ref`, `variant.alt` | the effect variant; the effect allele is `alt` |
| `datasets[].id` | a short label |
| `datasets[].samples` | participant groups the dataset is computed from; two datasets sharing a group are not independent |
| `datasets[].catalog` | the outcome keys the dataset's catalog carries; this sets the replication denominator. A key whose record has status `source_file_not_readable` stays in the catalog and is left out of every denominator by the script |
| `datasets[].records[]` | `outcome_key`, `status`, and for `ok` and `low_confidence` rows `ref`, `alt`, `beta`, `se`, `p` |

An `ok` or `low_confidence` record needs ref, alt, beta, se and p. Every other status needs only the key and the status. A record whose key is not in the dataset's catalog, or two records for one key, make the input invalid.

## Before a live lookup

Follow "Before anything leaves the machine" in SKILL.md: say what will be sent, ask, and in a Private chat run only a published rsID or a variant the person confirms is not private.

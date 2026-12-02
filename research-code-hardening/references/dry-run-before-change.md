<!-- Adapted for Biorouter from the dry-run-a-risky-change skill of different-ai/openwork (.opencode/skills/dry-run-a-risky-change/SKILL.md, commit de0f88b56ee7), MIT. Changes: rewritten for research code; the product-specific database tools, billing examples and workflow are left out. See LICENSE-UPSTREAM. -->

# Dry run before a risky change

Part of `research-code-hardening`. A test shows that a rule does what you meant. It does not show which existing results the rule moves. Before changing how a published or shared number is computed (a cohort definition, an exclusion rule, a model, a normalisation, a dependency upgrade, a code translation), work through three questions in order, and stop at the first one that settles the matter:

1. **What changes?** Every output that differs before and after.
2. **Does it look right?** The real tables and figures, on inputs shaped like the ones affected.
3. **Does it behave right on the real data?** Only when the first two cannot say.

## Level 1: a read-only before and after

Run the old and the new computation on the same inputs, write nothing to the real store, and compare.

1. Name the smallest set of inputs the rule reads (the columns, the cohort, the parameters).
2. Compute the **before** result with the current code and the **after** result with the change, on every unit the rule can touch: every sample, patient, gene, variant, site or model.
3. Report only the units that differ, plus those at or near a new threshold. A count of units that changed is the headline; the list is the evidence.
4. Keep the comparison script. It is the pre-merge check and it can run again after the next change.

Pitfalls that give wrong answers: comparing values that were stored as text (so `"40" < "5"`), comparing floats exactly instead of within the tolerance the result needs, running the old and new code on different data snapshots, and counting a unit that changed only in the last digit as changed.

## Level 2: production-shaped data, invented

Reproduce each shape of affected unit with invented data and drive the real code and the real reports. List the distinct shapes the first level found (for example: a sample with missing covariates, a patient at the age cutoff, a gene that maps twice) and seed one example of each. Look at the actual outputs.

## Level 3: real data, exceptional

Use it only when neither of the first two settles the question, for instance a migration whose effect depends on the data, or behaviour at real volume. Get the owner's agreement first, and say what data is involved. Work on a copy, with read-only access, in the environment the data's rules permit. Print aggregates and pass or fail, never rows.

## Confidentiality

Real identifiers, record counts small enough to identify someone, and clinical values stay out of branches, commits, test fixtures, screenshots, pull requests, issues and logs that others can read. Describe affected units generically ("one patient near the age cutoff") and keep the identifying detail in the conversation with the person who owns the data. Use invented data for anything that is committed. This follows the same rule as `phi-deidentification`: treat real clinical data as restricted by default.

## Before the change merges

The change description states the rule, the comparison that was run, the units it moves, the steps that must happen first (re-run a downstream analysis, update a reference table, tell the people who use the number), and the rollback.

## What to report

The before and after comparison with counts, the shapes of unit that moved, the decisions a person must make because a unit moved, and the steps and rollback.

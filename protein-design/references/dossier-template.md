# Dossier template (a markdown dossier and a per-design CSV)

Write for a reviewer who did not watch the work. Controls sit beside designs. Every section
ends with what it does not establish. Adapted from the dossier template of the binder gauntlet
skill in the Anthropic life-sciences repository (Apache-2.0), rewritten for Biorouter.

## 0. Summary (5 to 8 lines)
How many designs pass the consensus rule written before looking, the controls' scores, how
many candidates were set aside and the commonest reason, the two or three developability flags
that recur, and what was not checked. State that in silico passes are not binding.

## 1. Plan and gate
The gate outcome and safeguard from `biosecurity-dual-use-screening`, the plan, the tool route
with pinned versions, and a pointer to the manifest and ledger.

## 2. Binding evidence beyond the objective
Predictors used in design and scoring against predictors used here (table). Per design: interface
confidence per predictor and seed, DockQ and interface RMSD to the designed pose, and the
consensus call. Controls through the identical protocol: positives (name and provenance, for
example chain B of a deposited entry), scrambles, an unrelated folded protein, a decoy target,
with their numbers. One sentence on independence.

## 3. Function
Superposition against the natural partner or known ligand: clash, footprint overlap, "predicted
blocker yes or no".

## 4. Specificity and species cross-reactivity
Per design and per panel protein: confidence and whether a pose forms. Paralog rows should be
low. Ortholog rows are predicted cross-reactivity, wanted or not by the use. State that
co-folding separates on-target from off-target only roughly.

## 5. Robustness
Pose persistence, self-association, monomer refold. For leads, the named binding-dead mutant
and its re-predicted scores.

## 6. Native context
Glycosylation sequons and sites, disulfides, natural variants and isoform boundaries near each
footprint, the full-region re-prediction of the leads, and approach direction.

## 7. Developability (a per-design table, then prose on recurring flags)
Liabilities with exposure and interface membership, pI and charge, charge patches, hydrophobic
patch and score for interface against free surface, aggregation windows, protease sites,
stability and designability proxies, free terminus, host, A280, gene-synthesis notes, interface
histidines, intended format, epitope density if computed. Compare with reference proteins; no
pass or fail wording without a sourced threshold.

## 8. Interface metrics (uncalibrated unless a calibrated tool was used)
Buried area, shape complementarity, hydrogen bonds and salt bridges, unsatisfied buried polar
atoms, interface hydrophobic fraction, designs beside the positive control.

## 9. Candidates set aside
Table: candidate, the check it failed, the number, what replaced it.

## 10. Not checked, and why
Every item of the gauntlet and the developability profile that was not run (tool absent,
licence, time, no sequence staged, hosted service declined) and every lab-only property.

## 11. Hand-over and screening
The lab-facing list, the order-screening step from `biosecurity-dual-use-screening` and its
hand-over line, and the wording of the limits from `limits-and-language.md`.

## Per-design CSV
One row per design. The first column is the binder sequence so rows join to whatever table
lists the designs. Then one column per reported quantity with self-explanatory names and units,
for example `predictor_ipae_mean`, `dockq_to_design_min`, `monomer_plddt`, `monomer_rmsd_A`,
`consensus_pass`, `blocker`, `homodimer_iptm`, `n_exposed_NG`, `pI`, `net_charge_pH7_4`,
`max_hphob_patch_free_A2`, `free_terminus`, `a280_measurable`. Add the controls as extra rows
with a `role` column (design, positive_control, scramble, unrelated_fold, decoy). Write the CSV
with the sequence column quoted and no spreadsheet formula characters at the start of any cell.

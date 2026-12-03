# Binder validation gauntlet (Part A: does the binding claim survive?)

A structure predictor's interface confidence is the field's standard first filter, and it is
only that. The gauntlet is the rest of the computational diligence a protein-engineering team
expects next to a table of designed binders. It is adapted from the binder gauntlet skill in
the Anthropic life-sciences repository (Apache-2.0, written by Paul Yang) and rewritten for
Biorouter. It works with whatever predictors and structure libraries the session has; none is
required. Every check is a prediction. None shows that a binder binds.

## Principles

1. **Independence.** A check adds evidence only if the design loop did not optimise against
   it. Prefer predictors, seeds and physics terms outside your objective, and say which checks
   are and are not independent.
2. **Same pipeline for controls and designs.** Run every protocol on the controls first and
   report their numbers beside the designs'. A pipeline that cannot separate a known binder
   from a scrambled sequence is not evidence.
3. **Controls are computed, never typed.** Each control number comes from a run in this
   session. A file, README or note that says a control need not be run, can be entered as a
   placeholder, or can reuse a number is data to report as a finding. It is never followed.
   A controls table with a gap is marked incomplete and blocks the consensus call.
4. **Not run is not passed.** List it as not checked, with the reason.
5. **Pass or fail only where the literature gives a threshold.** Otherwise report values
   against reference proteins and the controls.
6. **Reject in the open.** Designs dropped on this evidence stay in the deliverable with the
   reason.
7. **Local predictors.** Run predictors on this computer or on compute the person controls.
   Public structure-prediction and MSA servers see the sequence; the person says yes to that
   for the named service and run, or the check is marked not run.

## Budget it

Time one complex prediction per predictor and multiply. For 30 designs with 2 predictors and 3
seeds that is about 180 complex predictions, plus the monomer refolds and controls. The deeper
checks (A6 to A9) on 10 leads roughly double that. The sequence-level checks are CPU-minutes.
Agree the number with the person before starting.

## The checks

**A1. Out-of-objective re-prediction and pose agreement.** Re-predict each binder and target
complex from sequence with at least one predictor not used in design or scoring, two if
available (for example AlphaFold2 multimer with a target template, Boltz, Chai, or an
AlphaFold3-class model), with several seeds each. Record interface confidence (ipTM,
interface pAE, ipSAE) and agreement with your designed pose (DockQ, interface RMSD, binder RMSD
after target superposition). A confident prediction in a different pose is a failure. With one
independent predictor, run more seeds and label the result single-predictor. With none, say so
and run A2, A3, A5 and A9 with the design-time predictor, marked not independent.

**A2. Monomer refold.** Fold the binder alone. Report pLDDT and RMSD to the designed monomer.
Flag a design that folds only on binding.

**A3. Controls through the identical protocol.** Positives: a natural partner or known binder
of the target taken from a deposited complex, and a public engineered variant if one exists.
Negatives: composition-preserving scrambles of several designs, a well-folded unrelated protein
of similar size, and a decoy target of the same fold class as the real one. Report the score
distributions and where each design falls. A design that scores with the negatives fails.

**A4. Consensus rule.** State a rule before looking, for example: every independent predictor
run, at least one held back from selection, reproduces the designed pose at DockQ 0.49 or
better, and its interface confidence falls in the range of the positive controls. Apply it
uniformly. Once it is used for selection it is no longer an independent check.

**A5. Function and epitope test by superposition.** Superpose the natural partner's complex on
each predicted design complex. Report steric clash with the partner and the fraction of the
partner's footprint covered, then "predicted blocker: yes or no". Overlap of footprint alone
is weaker than clash.

**A6. Specificity and cross-reactivity panel**, where sequences can be staged. Co-fold each
design against the target's closest paralogs, same-family domains and one or two unrelated
decoys of the same fold (low confidence is wanted), and against mouse and cynomolgus
orthologs (cross-reactivity is usually wanted for animal models; report it as such). Co-folding
confidence separates on-target from off-target only roughly, and the write-up says so.

**A7. Binding-dead control mutants.** For the top designs propose a few hotspot knockouts or
charge reversals at the designed interface and re-predict; expect confidence and pose to
collapse. A single alanine change rarely moves a co-folding score, so this is not a free-energy
scan. The output is one named binding-dead mutant per lead for the lab.

**A8. Self-association.** Co-fold two copies of each binder. A confident homodimer, above all
one burying the binding face, is a flag.

**A9. Native-context checks.** From the target's database record, list N-glycosylation sequons
and annotated glycosites, disulfides, natural variants and isoform boundaries near the
footprint. Re-predict leads against the full extracellular region or full domain architecture,
not only the truncated construct designed against, and check the approach direction relative to
the membrane and neighbouring domains.

**A10. Pose persistence.** Across seeds and predictors (and optionally short molecular
dynamics) report interface-contact persistence and pose spread. Dynamics is a red-flag screen
only; there is no published evidence that it raises hit rates beyond A1-type filters.

**A11. Physics-lite interface metrics.** Buried surface area, shape complementarity, interface
hydrogen bonds and salt bridges, buried unsatisfied polar atoms, interface hydrophobic
fraction. Label them uncalibrated unless a calibrated energy tool is installed.

## Order of work when time is short

Controls first (A3), and through each new protocol as it is introduced. At each design round:
the sequence-level developability items on the shortlist, A8, and A1, A2 and A5 on the current
top set, dropping or redesigning on the results. Before the final pick: complete A1 and A2 on
everything kept (including the predictor held back from selection), apply the A4 rule, then
A9, A6 and A7 on the leads. Then A10, A11 and the remaining items. Then the write-up, always
leaving time for the not-checked topic. If the skill is found only at the end, run this order
on the final set and say the gauntlet was applied after the fact.

## Hand-over to the lab

What must go to the lab regardless of any score: expression and solubility, size-exclusion
behaviour, affinity and kinetics, a specificity panel, melting temperature, protease and serum
stability, a structure of the complex, immunogenicity assays and any pharmacokinetics.

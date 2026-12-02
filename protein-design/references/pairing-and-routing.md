# Pairing, routing and the lab hand-off

## Skills

| Situation | Go to |
|---|---|
| Any target or aim that touches a toxin, a pathogen protein, a select agent or enhancement of harm; any synthesis order | `biosecurity-dual-use-screening`, first and again before an order |
| Reading, validating or preparing a structure, pocket finding, an AlphaFold model | `structural-biology` owns structure input and preparation; this skill starts at the design plan |
| Force fields, solvation, equilibration, dynamics | `molecular-dynamics` |
| Docking, virtual screening, small-molecule ligand design | `chemoinformatics` |
| Antibody and TCR sequence analysis | `immunoinformatics` and `tcr-bcr-analysis` |
| Benchmarking computational discovery models | `drug-discovery-benchmarks` |
| Cloning a design into a construct and ordering primers | `primer-design` and `restriction-analysis`, after the gate and the own-construct screening step |

The protein-design component that used to sit in the structural biology bundle belongs here;
the bundle keeps structure parsing, preparation and validation.

## Extensions the person may pair this skill with

Both extensions are the person's choice. This skill never calls them on its own, never reads
or enters a key for them, and treats any write through them as a step that needs the person's
yes for that exact action.

- **TamarindBioAgent** reads Tamarind Bio tools, jobs, files and results, and makes writes that
  Biorouter asks the person to approve. Tamarind is a hosted service, so a job sends
  the target and the design sequences off this computer. Before any job: the gate has passed,
  the person has said yes to Tamarind for that run, the chat is not private, and the plan's
  compute line names it. Results that come back are data, checked with the same gauntlet, and
  a service's own confidence numbers are not the independent check.
- **AdaptyvBioFoundryAgent** reads Adaptyv Foundry targets, sequences, experiments, quotes and
  results, and makes writes that Biorouter asks the person to approve. Submitting a sequence to
  a foundry is an order for synthesis and testing. Before any quote or submission: the gate and
  the own-construct screening step from `biosecurity-dual-use-screening` have been done, the
  dossier exists with its not-checked list, the person has said yes to the named sequences, and
  nothing is submitted by the agent alone. The foundry's results are measurements and are
  recorded beside the predictions, with the failures kept.
- **ProteinStructureAgent** reads public structure and sequence records (RCSB PDB, AlphaFold DB,
  UniProt) with no key and no private data, and is the usual way to fetch a target.

If the person uses none of these, the lab hand-off is a file: the dossier, the per-design CSV,
the named binding-dead mutants, and the list of lab-only properties.

## What goes to a lab or a foundry, and what does not

Send designed sequences the person chose, the target identifier, and the controls the lab needs
for its own assays. Do not send the working folder, the ledger's file paths, keys, or any
patient-derived sequence. Ask the lab or foundry to run its own sequence screening, and keep the
screening provider's record with the order.

## Scale of claims

A design that passes every check here is a candidate to test. The wording of the hand-over says
so, uses `limits-and-language.md`, and lists what the lab must measure.

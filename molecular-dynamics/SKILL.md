---
name: molecular-dynamics
description: Plan, run and check classical molecular dynamics of proteins, nucleic acids, ligands and membranes in explicit solvent with OpenMM or GROMACS, and analyse trajectories with MDAnalysis. Covers system build, minimisation, NVT and NPT equilibration, production, RMSD, RMSF, contacts and hydrogen bonds, and the replicate and convergence checks that decide whether a result can be reported. Flags force-field XML as running code. Use for MD setup, equilibration, production runs, trajectory analysis, or reviewing whether a simulation supports a claim. Not for free-energy calculations, structure repair, docking or materials MD.
user-invocable: true
license: Apache-2.0 AND MIT
metadata:
  version: "1.2.0"
  origin: "adapted"
  credit: "Adapted from Scientific Agent Skills by K-Dense Inc. (MIT)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Molecular Dynamics

A trajectory shows what one force field did to one starting structure in the time you ran. It is
not an experiment. This skill builds the simulation so that it can be reproduced, then checks
whether the numbers drawn from it are supported before anyone writes a sentence about them.

## Scope and neighbours

Starts at a **protonated, repaired structure** and ends at an analysed, replicated trajectory.

| Need | Go to |
| --- | --- |
| Missing residues and atoms, alternate locations, protonation states, a repaired and validated starting structure | `structural-biology` (its `structure-preparation` component). This skill takes its output. |
| Binding free energies, relative free energies, alchemical or enhanced-sampling methods | `chemoinformatics` (its `free-energy-calculations` component). A plain trajectory here does not give a binding free energy. |
| Crystal structures, phase diagrams, CALPHAD | `materials-informatics`. |
| Cluster or GPU runs on Wynton | `ucsf-hpc`. |
| Plots of results | `python-visualization`, then `figure-qa`. |
| Writing the claim up against its evidence | `claim-evidence-integrity`. |

**Materials MD is out of scope.** LAMMPS, ASE and machine-learned interatomic potentials for
crystals, alloys and glasses are not covered here and no skill in this set runs them. This skill
is for biomolecular and small-molecule systems in classical force fields. If asked for a materials
simulation, say so, and help only with the structure side through `materials-informatics`.

If the extensions are installed, `proteinstructureagent` reads RCSB PDB, AlphaFold DB and UniProt
records, `chemoinformaticsagent` handles descriptors and standardisation, and
`rowanmolecularmodelingagent` and `tamarindbioagent` submit cloud jobs. Use one only when the
person wants that service; none is needed for a local run.

## Intake

Ask for, or infer and state:

1. The **question**: stability, a conformational change, a binding mode, a mutation effect, an
   ensemble, or a method check. The question sets the length and the number of replicates.
2. The **system**: protein, nucleic acid, ligand, membrane, ions, cofactors, and where the starting
   structure came from (PDB id, AlphaFold model, docking pose). A docking pose is a hypothesis.
3. **Force field, water model, ligand parameters, protonation**. State all four together; they are
   not interchangeable between families.
4. **Engine and hardware**: OpenMM (Python, easiest to script and review) or GROMACS (fast on
   clusters, large community protocols). Compute budget and the queue.
5. The **deliverable**: protocol, command plan, analysis code, a review of someone else's run.

## Workflow

1. **Build.** Assign the force field, solvate with at least 1.0 nm of padding, neutralise and add
   salt. OpenMM: `references/openmm-workflow.md`. GROMACS: `references/gromacs-essentials.md`.
2. **Minimise** until forces are finite and below tolerance. A finite energy does not show the
   structure is sound.
3. **Equilibrate in stages**: NVT with the thermostat on, then NPT with the barostat on. Check
   temperature, density (or box volume), potential energy and the structure's own RMSD against the
   start. Use restraints on the solute heavy atoms during early stages when the starting structure
   is crystal-like, and release them in steps.
4. **Run production** from several independent starts (see the next section) with different random
   seeds, not one long run.
5. **Analyse** with MDAnalysis or the engine's tools after making molecules whole and removing
   the periodic jumps from a separate copy. `references/mdanalysis-analysis.md`.
6. **Check convergence and replicates** before reporting. `references/convergence-and-replicates.md`
   and `scripts/convergence_check.py`.

## Replicates and convergence come first

- Run at least **three independent replicates** (different velocities seeds; where the question
  allows, different equilibrated starts). One trajectory is an anecdote.
- Discard equilibration explicitly, and say how many frames.
- Report the autocorrelation time and the **effective number of independent samples**, not the
  frame count. Frames written every 10 ps from a process with a 5 ns correlation time are not
  independent.
- Use block averaging or the autocorrelation-corrected error for a mean, and the spread **between**
  replicates for the uncertainty you report.
- Check the first half against the second half of each run for drift.
- RMSD that plateaus shows the structure stopped moving away from the start, not that
  conformational space was sampled.

`python3 scripts/convergence_check.py --demo` shows the output on invented data; point it at one
column per replicate from your own analysis.

## Force-field XML and topology files are code

OpenMM force-field XML can carry `<Script>` elements, and OpenMM runs them when the force field is
loaded or a system is created. A force field, residue template or ligand parameter file from a
third party is therefore **executable input**, like a Python file.

- Prefer the force fields shipped inside the installed OpenMM, at a recorded version.
- For anything else, open the XML and search for `<Script` before loading it, and read what
  it does. Do not load an XML file from an unreviewed repository, web page or chat attachment.
- Treat OpenMM state XML and `System` XML the same way until you have read them; prefer to rebuild
  the system from the inputs.
- GROMACS `.top` and `.itp` files can `#include` other files and set preprocessor defines; read the
  include list and keep includes inside the project folder.
- Run builds in a fresh environment with versions pinned, never as an administrator, and keep
  downloaded parameter sets away from folders with credentials.

## Quality gates

Do not state a conclusion unless the report gives:

1. Engine and version, force field and water model, ligand parameter method, box, ion
   concentration, timestep, constraints, thermostat, barostat, and cutoffs.
2. Number of replicates, their length, seeds, and the frames discarded.
3. The convergence evidence above, with uncertainty across replicates.
4. The distinction between **exploratory dynamics** (what happened) and **thermodynamic claims**
   (how favourable). Population histograms and -RT log p surfaces need equilibrated, unbiased,
   replicated sampling; a binding affinity needs a free-energy method.
5. Anything unvalidated: ligand charges, protonation guesses, missing loops left out.
6. A rerunnable record: input files, command lines, a pinned environment, and checksums of the
   outputs used.

## Output shape

Return: system summary, setup plan with every parameter named, commands or code, analysis plan,
expected artifacts, the convergence evidence required, and the validation risks. For a review of
someone else's run, return findings against the gates above in order of how much each could
change the conclusion.

## Guides in this skill

| Guide | Covers |
| --- | --- |
| `references/openmm-workflow.md` | OpenMM build, minimisation, NVT, NPT and production, force-field choices, PDBFixer and OpenFF notes |
| `references/gromacs-essentials.md` | The GROMACS pipeline from `pdb2gmx` to `mdrun`, minimal `.mdp` files, trajectory clean-up and tools |
| `references/mdanalysis-analysis.md` | Loading, selections, RMSD, RMSF, radius of gyration, contacts, hydrogen bonds, PCA, population surfaces |
| `references/convergence-and-replicates.md` | Block averaging, autocorrelation, effective samples, replicate design, what to report |
| `scripts/convergence_check.py` | Block averaging, autocorrelation, drift and replicate comparison, numpy only |

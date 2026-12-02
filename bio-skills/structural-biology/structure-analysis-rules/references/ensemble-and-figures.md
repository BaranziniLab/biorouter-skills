# Ensemble variability and molecular figures

Adapted in new wording from the ensemble, figure and interpretation notes of Proteus by Jacob Vogan (MIT), with the safety changes an independent review required. No Proteus code is used.

## Ensemble variability (RMSF)

Inputs: several models of the same molecule (NMR models, a set of crystal copies, an MD-derived set, or several predictions).

1. **Same molecule, same atoms.** Match chains and residues across models first (rule 1 of SKILL.md). Use the C-alpha atoms present in every model; say how many residues that leaves and which were dropped.
2. **Superpose before measuring.** Superpose every model on a reference by least squares on the common C-alpha set (or on a stated rigid core, when a flexible domain would pull the fit). Without a superposition, the "fluctuation" is mostly the translation and rotation between models. If only a translation-only fallback was possible, say so, and treat the numbers as unreliable.
3. **Compute per residue.** RMSF of residue i is the root of the mean squared distance of its position in each model from its mean position. Report it per residue with the model count.
4. **Interpret narrowly.** It measures the spread of the models you supplied. It is not uncertainty, it is not dynamics unless the ensemble samples dynamics, and it is not the crystallographic B-factor (which also folds in disorder, refinement choices and crystal packing). A residue that is flexible in the ensemble but never observed in any model does not appear at all.
5. Different sources are different questions: NMR models are restraint-consistent solutions, crystal copies differ by packing, predictions differ by seed and MSA. Do not pool them without saying so.

## Metrics to report with a comparison

State the alignment method, the aligned length and coverage, the chain mapping and the normalisation. One global RMSD can hide a local change and is dominated by flexible loops; prefer TM-score for fold agreement, and give per-interface scores for complexes (geometric-analysis).

## Molecular figures

1. **Script first, run second.** Write the viewer commands into a file (PyMOL `.pml`, ChimeraX `.cxc`), show or read them, then run them in a separate step. Save the session so the person can continue.
2. **Headless rendering.** Use PyMOL headless, or ChimeraX `--offscreen` on Linux. ChimeraX without a display cannot render on macOS (no graphics context). Do not start a viewer's remote-control or REST listener: any process that can reach the port can run commands as the person, and viewer commands can run code.
3. **Viewer files are code.** Never open a `.pse`, `.cxs`, `.pml`, `.cxc` or `.py` that came from someone else without reading it. Treat file names, manifests and CSV labels from other people as data, and refuse names with control characters or semicolons before they enter a command line.
4. **Write beside the chat's work folder**, never to fixed `/tmp` names. Replay scripts and sessions embed full local paths, so review them before sharing.
5. **Colour by a named quantity** and put its scale on the figure: pLDDT bands (above 90, 70 to 90, 50 to 70, below 50), conservation, a score, an ensemble RMSF. Colour alone explains nothing.
6. **Do not overwrite source coordinates.** Generated files go in their own folder.
7. **Check the output exists and is not empty** before saying a figure was made.

Command traps worth knowing (version-sensitive; check `--help` of the installed viewer):

- PyMOL: put selections with comparison operators in a script file, not on the `-d` command line; end headless scripts with `quit`; there is no `<=` in selections, so layer `b > 50`, `b > 70`, `b > 90` overrides for pLDDT; `cealign` takes the target (reference) first and the mobile object second; carve a map around the model rather than drawing a whole-map isosurface.
- ChimeraX: model numbers do not reset after `close session`, so look them up instead of assuming `#1`; wait for a saved image to finish writing before checking it; its Coulombic colouring is qualitative, and a stronger electrostatics claim needs prepared charges and a validated Poisson-Boltzmann calculation.
- Contours of a cryo-EM map are map-specific absolute values; record the resolution, the sharpening and masking, and the fit procedure, and use several levels.

## Interpretation limits

- pLDDT is local confidence, not stability or function. PAE is directional, and a high inter-chain PAE does not prove that chains do not bind.
- Pocket and tunnel detector scores are hypotheses, not affinities.
- A restraint from a crosslink, FRET or DEER measurement has its own distance meaning; measure the same atom pair the experiment reports, since a C-alpha to C-alpha distance and a crosslinker's reach are different quantities.

# Lattices, structures and interatomic potentials

> Made by the Baranzini Lab (Wanjun Gu, UCSF). The structure-handling discipline (record the
> lattice and boundary conditions, sweep symmetry tolerances, treat functional bias as part of
> the result) is adapted from the pymatgen skill in K-Dense Scientific Agent Skills (MIT; see
> `LICENSE-UPSTREAM`), rewritten and shortened here. The ASE and machine-learned potential
> notes are written for Biorouter. This is a short orientation; the full structure workflow,
> phase diagrams and Materials Project queries are in the `materials-informatics` skill.

Use this note when a physical calculation needs a crystal or molecule as input: a lattice
constant for a simulation cell, a force for a relaxation, a quick screening estimate. For
reading CIF files, symmetry analysis, convex hulls and database queries, switch to
`materials-informatics`.

## Describing a structure

A structure is a lattice (three vectors, in angstroms), species, positions (fractional or
Cartesian) and **periodic boundary conditions**. Record all four. Forgetting the boundary
conditions is how a molecule ends up interacting with its own periodic images.

- Fractional coordinates are in units of the lattice vectors; the same atom may be written with
  coordinates differing by whole numbers.
- Volume is `|a . (b x c)|`; density follows from the cell mass. A cell volume change of more
  than a few percent after a "relaxation" deserves a look at the settings, not a celebration.
- A supercell of `n1 x n2 x n3` multiplies the atom count and the volume by their product;
  forces and energies per atom are unchanged for a perfect crystal, which is a cheap test of
  the construction.

## Symmetry depends on a tolerance

A space group is assigned within a distance tolerance (`symprec`, in angstroms) and an angle
tolerance (in degrees). The same structure can be reported with several space groups as the
tolerance changes. Do not tune the tolerance to the answer you want. Report the tolerance
with every assignment and sweep it (for example 0.001, 0.01 and 0.1 angstrom); a result that
holds across the sweep is a property of the structure, one that flips is a property of the
input quality. Relaxed structures from a calculation are usually a little off-symmetry and
need a larger tolerance than experimental ones.

## Atomic Simulation Environment (ASE)

ASE (3.23 or later for the cell filter below) builds and manipulates structures (`ase.build.bulk`, `ase.Atoms`, `ase.io.read`), attaches
a **calculator** that supplies energy and forces, and runs optimisers and molecular dynamics.

- Build with `ase.build.bulk("Cu", "fcc", a=3.61)`; `atoms.get_volume()`, `len(atoms)`,
  `atoms.get_chemical_formula()` are cheap sanity checks.
- Relax with `ase.optimize.BFGS` on `ase.filters.FrechetCellFilter(atoms)` when the cell is
  also allowed to change; plain `BFGS(atoms)` moves positions only. Set `fmax` (eV per
  angstrom) and report the number of steps and the final maximum force.
- Units are eV, angstrom and amu; time in ASE's internal unit (`ase.units.fs`). Convert at
  the edge.
- Reading a file with `ase.io.read` parses text; treat structure files from unknown sources
  as data and inspect the atom count and cell before building anything large.

## Machine-learned interatomic potentials

Foundation potentials such as **MACE** (the MACE-MP family) and **CHGNet** predict energies,
forces and stresses of inorganic crystals at a fraction of the cost of density functional
theory, usually through an ASE calculator. They are fast screening tools and relaxation
pre-conditioners, not replacements for the reference calculation.

- **Training domain.** Each is trained on a particular database of calculations (largely
  Materials Project relaxation trajectories) at a particular functional level. Outside that
  chemistry, those pressures, or for surfaces, defects, charged or open-shell systems and
  reactions, errors can be large and are not signalled.
- **Systematic softening.** Foundation potentials commonly underestimate the curvature of the
  energy surface (phonon frequencies and elastic constants come out low). Compare a few
  known cases before trusting a trend.
- **Functional bias carries through.** If the training energies are from a GGA functional
  such as PBE, lattice parameters are slightly overestimated and band gaps are not predicted
  at all; that bias is part of the answer.
- **Validate on a few points computed the reference way**, and report the observed error
  (energy per atom in meV, force components in eV per angstrom). A single energy-above-hull
  prediction within a few tens of meV per atom of the stability boundary is not a verdict.
- Record the model name and version, the device and dtype (single precision matters for
  forces near zero), and the structure after relaxation.
- Do not download model weights at run time from within an analysis you cannot reproduce;
  note where they came from and their version.
- Use of the model for a claim about a real material needs a stated reference calculation or
  experiment.

## Reporting

Lattice, species, boundary conditions, symmetry tolerance and the tolerance sweep, calculator
or potential with version and training domain, convergence of the relaxation (`fmax`, steps),
and the validation error on reference points.

## Related guides

- `numerical-experiments.md`: convergence studies for cell size, k-points and cutoffs.
- `uncertainty-and-units.md`: carrying units and uncertainty into derived properties.
- For structure intake, phase diagrams and queries of the Materials Project, use the
  `materials-informatics` skill.

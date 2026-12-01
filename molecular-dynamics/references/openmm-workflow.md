# OpenMM workflow

> The code in this guide is adapted from the K-Dense Scientific Agent Skills `molecular-dynamics`
> skill (MIT, Copyright (c) 2025 K-Dense Inc.; see `LICENSE-UPSTREAM`), taken at commit
> c21d13b. K-Dense reviewed it against OpenMM 8.6.1. It was not re-run in the build of this
> skill because OpenMM was not installed there; check each function against the OpenMM version you
> install, and run a short test on a small system first. Wording, order and the safety notes are
> Biorouter's.

## Environment

Use a dedicated, pinned environment.

```bash
uv venv --python 3.12 .venv-md
uv pip install --python .venv-md/bin/python "openmm==8.6.1" "MDAnalysis==2.10.0" numpy matplotlib pandas
# Windows: .venv-md/Scripts/python.exe
```

PDBFixer and the OpenFF toolkit are separate installs (conda-forge is the supported route for
OpenFF; a bare `pip install` does not bring its chemistry backends). Record the versions you solved.

## Before you build

The functions below assume a structure that already went through preparation. Check the biological
assembly, alternate locations, missing loops and termini, protonation, disulfides, ligands and
cofactors first (`structural-biology`, `structure-preparation`). Choose a force field, water model,
ion set and ligand method that were validated together for the system. AMBER14 with TIP3P-FB, used
below, is a working example, not a recommendation for every system. Current OpenMM also bundles
`amber19-all.xml` and `charmm36_2024.xml` (with its own water file). Generic TIP3P and CHARMM-modified TIP3P
are not the same. Intrinsically disordered proteins are especially sensitive to the protein-water
balance. Four-site and five-site waters need extra particles and a matching `Modeller` water model.

**Force-field XML runs code.** Load only XML shipped with OpenMM, or XML you opened and searched for
`<Script` first. See `SKILL.md`.

## 1. Build the system

```python
from openmm.app import *
from openmm import *
from openmm.unit import *

def prepare_system_from_pdb(pdb_file, forcefield_name="amber14-all.xml",
                            water_model="amber14/tip3pfb.xml", ph=7.0):
    """Return (modeller, system) for a cleaned, repaired PDB file."""
    pdb = PDBFile(pdb_file)
    forcefield = ForceField(forcefield_name, water_model)
    modeller = Modeller(pdb.topology, pdb.positions)
    modeller.addHydrogens(forcefield, pH=ph)
    # Three-site geometry serves TIP3P-FB; the XML supplies its parameters.
    # 1.0 nm padding, 0.15 M salt, then neutralise.
    modeller.addSolvent(forcefield, model="tip3p", padding=1.0*nanometer,
                        ionicStrength=0.15*molar, neutralize=True)
    print(f"System: {modeller.topology.getNumAtoms()} atoms, "
          f"{modeller.topology.getNumResidues()} residues")
    system = forcefield.createSystem(
        modeller.topology,
        nonbondedMethod=PME,
        nonbondedCutoff=1.0*nanometer,
        constraints=HBonds,      # constrains bonds to hydrogen only
        rigidWater=True,
        ewaldErrorTolerance=0.0005,
    )
    return modeller, system
```

`addHydrogens(pH=...)` is a model choice, not a pKa calculation. Look at histidines, catalytic
groups, metal sites, disulfides and termini by eye.

## 2. Minimise

```python
def minimize_energy(modeller, system, output_pdb="minimized.pdb",
                    max_iterations=1000, tolerance=10.0, platform_name=None):
    """Minimise to remove clashes; returns the Simulation."""
    integrator = LangevinMiddleIntegrator(300*kelvin, 1/picosecond, 0.002*picoseconds)
    platform = Platform.getPlatformByName(platform_name) if platform_name else None
    simulation = Simulation(modeller.topology, system, integrator, platform)
    simulation.context.setPositions(modeller.positions)
    print("Initial energy:", simulation.context.getState(getEnergy=True).getPotentialEnergy())
    simulation.minimizeEnergy(tolerance=tolerance*kilojoules_per_mole/nanometer,
                              maxIterations=max_iterations)
    state = simulation.context.getState(getEnergy=True, getPositions=True)
    print("Minimized energy:", state.getPotentialEnergy())
    with open(output_pdb, "w") as f:
        PDBFile.writeFile(simulation.topology, state.getPositions(), f)
    return simulation
```

A registered GPU plugin does not prove a working device or driver; name the platform you tested
(`CPU`, `CUDA`, `OpenCL`, `Metal`) and record it.

## 3. NVT equilibration

```python
def run_nvt_equilibration(simulation, n_steps=50000, temperature=300,
                          report_interval=1000, output_prefix="nvt"):
    """Constant N, V, T. 50000 steps at 2 fs is 100 ps."""
    if any("Barostat" in type(f).__name__ and f.getFrequency() > 0
           for f in simulation.system.getForces()):
        raise ValueError("NVT requires all barostats disabled or absent")
    simulation.integrator.setTemperature(temperature*kelvin)
    simulation.context.setVelocitiesToTemperature(temperature*kelvin)
    simulation.reporters = [
        StateDataReporter(f"{output_prefix}_log.txt", report_interval, step=True,
                          potentialEnergy=True, kineticEnergy=True, temperature=True,
                          volume=True, speed=True),
        DCDReporter(f"{output_prefix}_traj.dcd", report_interval),
    ]
    simulation.step(n_steps)
    return simulation
```

This example is unrestrained. To restrain solute heavy atoms during early equilibration, add the
restraint force to the `System` before the `Simulation`'s Context is created (or call
`context.reinitialize(preserveState=True)` after adding it) and release it in stages.

## 4. NPT equilibration and production

Call this first with an equilibration prefix, inspect density, energy, structure and replicate
stability, then call it again with a production prefix. The default length is an example, not an
equilibration or convergence criterion.

```python
def run_npt_production(simulation, n_steps=500000, temperature=300, pressure=1.0,
                       report_interval=5000, output_prefix="npt"):
    """Constant N, P, T. 500000 steps at 2 fs is 1 ns."""
    simulation.integrator.setTemperature(temperature*kelvin)
    system = simulation.system
    barostats = [f for f in system.getForces() if "Barostat" in type(f).__name__]
    if not system.usesPeriodicBoundaryConditions():
        raise ValueError("NPT requires a periodic system")
    if not barostats:
        system.addForce(MonteCarloBarostat(pressure*bar, temperature*kelvin, 25))
        simulation.context.reinitialize(preserveState=True)
    elif len(barostats) != 1 or not isinstance(barostats[0], MonteCarloBarostat):
        raise ValueError("This example supports one isotropic MonteCarloBarostat")
    else:
        barostats[0].setDefaultPressure(pressure*bar)
        barostats[0].setDefaultTemperature(temperature*kelvin)
        barostats[0].setFrequency(25)
    simulation.context.setParameter(MonteCarloBarostat.Pressure(), pressure)
    simulation.context.setParameter(MonteCarloBarostat.Temperature(), temperature)
    simulation.reporters = [
        StateDataReporter(f"{output_prefix}_log.txt", report_interval, step=True,
                          potentialEnergy=True, temperature=True, density=True, speed=True),
        DCDReporter(f"{output_prefix}_traj.dcd", report_interval),
        CheckpointReporter(f"{output_prefix}_checkpoint.chk", 50000),
    ]
    simulation.step(n_steps)
    simulation.saveCheckpoint(f"{output_prefix}_checkpoint.chk")
    simulation.saveState(f"{output_prefix}_state.xml")
    return simulation
```

For independent replicates, set a different seed for each run before the velocities are drawn
(`integrator.setRandomNumberSeed(seed)`, then `setVelocitiesToTemperature(T, seed)`), and write each
replicate to its own prefix and folder.

## Timestep and restarts

- 2 fs with constrained hydrogen bonds is a starting choice. Larger steps or hydrogen-mass
  repartitioning need a stability and observable check for that system.
- Use per-frame box vectors for periodic distances. Make molecules whole for structural
  observables using trusted bond topology.
- Checkpoints depend on the platform, hardware and OpenMM version. State XML is more portable but
  does not keep all internal random-generator state. Test a restart of the setup you actually run.
- Save topology and atom order, the `System` and integrator XML, force-field file names and
  versions, seeds, platform and precision, and the analysis selections.

## PDBFixer, conservative use

PDBFixer proposes missing residues from `SEQRES` and replaces modified residues, but neither
establishes the construct that was studied. `removeHeterogens(True)` keeps water and removes
ligands, ions and cofactors, so it is not general protein-ligand preparation. This version adds
missing atoms and hydrogens and does not invent loops or delete heterogens:

```python
from pdbfixer import PDBFixer
from openmm.app import PDBFile

def fix_pdb(input_pdb, output_pdb, ph=7.0):
    fixer = PDBFixer(filename=input_pdb)
    fixer.findMissingResidues()
    print("Missing residue proposals:", fixer.missingResidues)
    fixer.missingResidues = {}  # policy: do not invent absent loops or termini
    fixer.findNonstandardResidues()
    print("Nonstandard residues retained:", fixer.nonstandardResidues)
    fixer.findMissingAtoms()
    fixer.addMissingAtoms()
    fixer.addMissingHydrogens(ph)
    with open(output_pdb, "w") as handle:
        PDBFile.writeFile(fixer.topology, fixer.positions, handle, keepIds=True)
    return output_pdb
```

## Ligands

AMBER protein XML does not parameterise arbitrary ligands. Use a reviewed GAFF2 or OpenFF route
with explicit stereochemistry, protonation, bond orders, atom mapping and charge method. An OpenFF
`Interchange` built for a ligand alone is not a protein-ligand system, and independent OpenMM
`System` objects must not be concatenated by hand. A conformer generated from a SMILES string is
not the bound pose. Record the force-field release (for example `openff-2.3.0.offxml`) and the
charge method, and do not swap in older charges silently.

```python
from openff.toolkit import Molecule, ForceField as OFFForceField

def parameterize_ligand(smiles, ff_name="openff-2.3.0.offxml"):
    """Illustrative ligand-only parameterisation; needs the charge backend installed."""
    mol = Molecule.from_smiles(smiles)  # undefined stereochemistry raises by default
    mol.generate_conformers(n_conformers=1)
    return OFFForceField(ff_name).create_interchange(mol.to_topology())
```

## Official documentation

- [OpenMM user guide, running simulations](https://docs.openmm.org/latest/userguide/application/02_running_sims.html)
- [Modeller](https://docs.openmm.org/latest/api-python/generated/openmm.app.modeller.Modeller.html)
- [Simulation](https://docs.openmm.org/latest/api-python/generated/openmm.app.simulation.Simulation.html)
- [MonteCarloBarostat](https://docs.openmm.org/latest/api-python/generated/openmm.openmm.MonteCarloBarostat.html)
- [PDBFixer](https://github.com/openmm/pdbfixer)
- [OpenFF toolkit installation](https://docs.openforcefield.org/projects/toolkit/en/stable/installation.html)

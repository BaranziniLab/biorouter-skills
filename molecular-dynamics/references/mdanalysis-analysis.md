# Trajectory analysis with MDAnalysis

> Adapted from the K-Dense Scientific Agent Skills `molecular-dynamics` skill
> (`SKILL.md` and `references/mdanalysis_analysis.md`; MIT, Copyright (c) 2025 K-Dense Inc.; see
> `LICENSE-UPSTREAM`), taken at commit c21d13b, where it was reviewed against MDAnalysis 2.10.0.
> The code was not re-run in the build of this skill because MDAnalysis was not installed there.
> The wording is Biorouter's, the gromacs and convergence links are new, and the
> frequency-of-writing and replicate notes are added.

Check these first: the topology has **exactly the atoms and order** of the trajectory (use the
solvated `minimized.pdb`, not the dry input), the box vectors are present per frame, and the time
unit is understood. MDAnalysis reports lengths in angstroms and time in picoseconds. OpenMM bare
coordinates are in nanometres. Read the actual timestamps; do not infer time from the frame number.

## Load

```python
import MDAnalysis as mda
import numpy as np
from MDAnalysis.analysis import rms, align, contacts

def load_trajectory(topology_file, trajectory_file):
    u = mda.Universe(topology_file, trajectory_file)
    print(f"{u.atoms.n_atoms} atoms, {u.trajectory.n_frames} frames")
    print(f"time {u.trajectory[0].time:g} to {u.trajectory[-1].time:g} ps, dt {u.trajectory.dt} ps")
    u.trajectory[0]
    return u
```

## Selections

```python
protein  = u.select_atoms("protein")
calpha   = u.select_atoms("protein and name CA")
ligand   = u.select_atoms("resname LIG")          # use the residue name in YOUR topology
site     = u.select_atoms("protein and around 5.0 resname LIG", updating=True)
```

`protein` relies on recognised residue names. Use `resindex` and a saved identity map when
residue numbers repeat across chains. Geometric selections use the periodic box by default.

## Make molecules whole, then align a separate copy

Distances in a periodic box need the box. Structural observables (RMSD, RMSF, radius of gyration)
need molecules that are whole. Rotating coordinates but not the box breaks periodic contacts, so
keep one copy for each purpose.

```python
aligned = u.copy()
aligned.trajectory[0]
align.AlignTraj(aligned, aligned, select="backbone", in_memory=True).run()
```

## RMSD

```python
R = rms.RMSD(u, select="backbone", ref_frame=0)   # does its own fit
R.run()
rmsd = R.results.rmsd      # columns: frame, time (ps), RMSD (angstrom)
```

State the reference frame, the selection and the fit. RMSD against the first frame after
equilibration is a measure of drift from that frame. It does not show the system sampled the
accessible states.

## RMSF

```python
atoms = aligned.select_atoms("protein and name CA")
F = rms.RMSF(atoms).run(start=0)
per_atom = F.results.rmsf   # angstrom, indexed within `atoms`
```

RMSF does not align; align a copy first. Use a window after equilibration and compare windows or
replicates. A multi-atom selection gives atomic, not centre-of-mass, fluctuations.

## Radius of gyration

```python
prot = aligned.select_atoms("protein")        # must be whole; needs valid masses
rg = np.array([prot.radius_of_gyration() for ts in aligned.trajectory])
```

## Protein-ligand contacts

```python
from MDAnalysis.lib.distances import distance_array

def residue_contacts(u, protein_sel="protein", ligand_sel="resname LIG",
                     radius=4.5, start_frame=0, periodic=True):
    """Per analysed frame, the set of protein residues with any atom within `radius` angstrom."""
    protein, ligand = u.select_atoms(protein_sel), u.select_atoms(ligand_sel)
    if not len(protein) or not len(ligand):
        raise ValueError("Protein and ligand selections must both be nonempty")
    if not np.isfinite(radius) or radius <= 0:
        raise ValueError("radius must be finite and positive")
    frames = []
    for ts in u.trajectory[start_frame:]:
        if periodic and (ts.dimensions is None or not np.all(np.isfinite(ts.dimensions))
                         or np.any(ts.dimensions[:3] <= 0)):
            raise ValueError("Periodic contacts require valid frame box dimensions")
        d = distance_array(protein.positions, ligand.positions,
                           box=ts.dimensions if periodic else None)
        hit = contacts.contact_matrix(d, radius)
        residues = set()
        for i in range(hit.shape[0]):
            if hit[i].any():
                r = protein[i].residue
                residues.add((r.ix, r.segid, r.resid, r.resname))
        frames.append(residues)
    return frames
```

Hydrogen atoms are included unless you select heavy atoms. Report the cutoff. Occupancy of a
contact over a replicate is a fraction of frames, and its uncertainty comes from the replicates.

## Hydrogen bonds

```python
from MDAnalysis.analysis.hydrogenbonds import HydrogenBondAnalysis

hb = HydrogenBondAnalysis(
    u,
    donors_sel="protein and name N",
    hydrogens_sel="protein and name H HN",
    acceptors_sel="protein and name O",
    d_a_cutoff=3.0,
    d_h_a_angle_cutoff=150,
)
hb.run()
per_frame = hb.count_by_time()      # one count per analysed frame, zeros included
```

The selection above is a backbone example; adapt the names to your topology. The result table has
one row per bond occurrence, not one per frame.

## PCA and population surfaces

```python
from MDAnalysis.analysis import pca
p = pca.PCA(aligned, select="backbone", align=False).run()
proj = p.transform(aligned.select_atoms("backbone"), n_components=3)
```

Fit and project the same aligned coordinates. A `-RT ln p` surface of a projected coordinate is
relative and coordinate dependent. It needs equilibrated, unbiased, replicated sampling at one
temperature, empty bins are unsampled and not barriers, and it is not a binding free energy. Report
block or replicate uncertainty.

```python
def free_energy_surface(x, y, bins=50, T=300.0):
    """Relative -kT ln P(x, y) in kJ/mol on a histogram; unsampled bins are NaN."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    if x.ndim != 1 or y.shape != x.shape or len(x) < 2:
        raise ValueError("x and y must be equal-length 1D arrays with at least two samples")
    if not (np.all(np.isfinite(x)) and np.all(np.isfinite(y)) and np.isfinite(T) and T > 0):
        raise ValueError("coordinates must be finite and T positive")
    kT = 0.00831446261815324 * T
    H, xe, ye = np.histogram2d(x, y, bins=bins, density=True)
    with np.errstate(divide="ignore"):
        fes = -kT * np.log(np.where(H > 0, H, np.nan))
    return fes - np.nanmin(fes), xe, ye
```

## Sending the result to the convergence check

Write one column per replicate (RMSD, Rg, a distance, a contact occupancy per frame) to a text
file and run `scripts/convergence_check.py` on the set. `R.results.rmsd[:, 2]` is the RMSD column.

```python
np.savetxt("rmsd_rep1.dat", np.c_[R.results.rmsd[:, 1], R.results.rmsd[:, 2]])
```

## Speed

`in_memory=True` for `AlignTraj` when RAM allows, a frame slice (`R.run(start=100, stop=1000, step=10)`),
and minimal selections. Check `get_supported_backends()` of a class before assuming it can run in
parallel. Slicing is not a streaming guarantee: PCA still builds a full covariance matrix.

## Documentation

- [MDAnalysis RMSD and RMSF](https://docs.mdanalysis.org/2.10.0/documentation_pages/analysis/rms.html)
- [Alignment](https://docs.mdanalysis.org/2.10.0/documentation_pages/analysis/align.html)
- [Hydrogen bonds](https://docs.mdanalysis.org/2.10.0/documentation_pages/analysis/hydrogenbonds.html)
- [Distances and periodic boxes](https://docs.mdanalysis.org/2.10.0/documentation_pages/lib/distances.html)

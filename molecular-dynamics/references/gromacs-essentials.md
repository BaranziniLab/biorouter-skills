# GROMACS essentials

Written for Biorouter from the public GROMACS manual and common practice; no upstream text is
copied. Check every option against the manual of the version you run (`gmx --version`), because
defaults and recommended settings change between releases and between force fields.
GROMACS needs a separate install and is usually run on a cluster (`ucsf-hpc`).

## The pipeline

Start from a repaired, protonated structure (`structure-preparation`).

```bash
# 1. Topology: choose the force field and water model by name, interactively or with -ff and -water
gmx pdb2gmx -f protein.pdb -o processed.gro -p topol.top -ff amber99sb-ildn -water tip3p -ignh

# 2. Box: at least 1.0 nm between the solute and any box face
gmx editconf -f processed.gro -o boxed.gro -c -d 1.0 -bt dodecahedron

# 3. Solvate, then neutralise and add salt
gmx solvate -cp boxed.gro -cs spc216.gro -o solv.gro -p topol.top
gmx grompp -f ions.mdp -c solv.gro -p topol.top -o ions.tpr
gmx genion -s ions.tpr -o solv_ions.gro -p topol.top -pname NA -nname CL -neutral -conc 0.15

# 4. Minimise
gmx grompp -f em.mdp -c solv_ions.gro -p topol.top -o em.tpr
gmx mdrun -deffnm em

# 5. NVT, then NPT, then production
gmx grompp -f nvt.mdp -c em.gro -r em.gro -p topol.top -o nvt.tpr
gmx mdrun -deffnm nvt
gmx grompp -f npt.mdp -c nvt.gro -r nvt.gro -t nvt.cpt -p topol.top -o npt.tpr
gmx mdrun -deffnm npt
gmx grompp -f md.mdp -c npt.gro -t npt.cpt -p topol.top -o md_0.tpr
gmx mdrun -deffnm md_0
```

`-ignh` discards the structure's hydrogens and rebuilds them from the force field, so it silently
overrides protonation states you chose in preparation. Leave it off if you set them deliberately.
Do not pass `-maxwarn` to get past a `grompp` warning until you have read the warning.

## Minimal `.mdp` files

Values below are common starting points for an AMBER-family protein in TIP3P water. They are
**force-field specific**: CHARMM36, for example, wants its own cutoffs and a force-switch for van
der Waals, and a ligand parameter set brings its own recommendations. Take cutoffs and
constraints from the force field's documentation.

Minimisation (`em.mdp`):

```text
integrator    = steep
emtol         = 1000.0
emstep        = 0.01
nsteps        = 50000
cutoff-scheme = Verlet
coulombtype   = PME
rcoulomb      = 1.0
rvdw          = 1.0
pbc           = xyz
```

NVT with position restraints on the solute (`nvt.mdp`; add `define = -DPOSRES`, and make sure the
topology includes the restraint file):

```text
define        = -DPOSRES
integrator    = md
dt            = 0.002
nsteps        = 50000
cutoff-scheme = Verlet
coulombtype   = PME
rcoulomb      = 1.0
rvdw          = 1.0
constraints   = h-bonds
constraint-algorithm = lincs
tcoupl        = V-rescale
tc-grps       = Protein Non-Protein
tau-t         = 0.1 0.1
ref-t         = 300 300
gen-vel       = yes
gen-temp      = 300
gen-seed      = -1
pbc           = xyz
nstxout-compressed = 5000
```

NPT equilibration (`npt.mdp`): the NVT file with `gen-vel = no`, `continuation = yes`, and
`pcoupl = C-rescale` (GROMACS 2021 and later), `pcoupltype = isotropic`, `tau-p = 2.0`,
`ref-p = 1.0`, `compressibility = 4.5e-5`.

Production (`md.mdp`): the NPT file without `define = -DPOSRES`, `pcoupl = Parrinello-Rahman` (or
keep `C-rescale` if you prefer it throughout), a long `nsteps`, and `nstenergy` and
`nstxout-compressed` set so frames are written often enough for the analysis you plan, while
keeping the files manageable. `gen-seed = -1` draws a random seed in the equilibration; for
replicates, give each its own seed or its own equilibration.

Do not run production from a trajectory whose `grompp` notes you did not read.

## Check before you believe it

```bash
gmx energy -f npt.edr -o density.xvg        # choose Density; check it settles
gmx energy -f nvt.edr -o temperature.xvg    # choose Temperature
gmx check -f md_0.xtc                        # frame count, time step, box
```

## Clean the trajectory for analysis

Work on a copy; keep the raw `.xtc` and `.tpr`.

```bash
# make molecules whole across periodic boundaries, then centre and fit
echo "Protein System" | gmx trjconv -s md_0.tpr -f md_0.xtc -o whole.xtc -pbc mol -center
echo "Backbone System" | gmx trjconv -s md_0.tpr -f whole.xtc -o fit.xtc -fit rot+trans
```

Use `-pbc nojump` only after the molecules are whole.

## Common analyses

```bash
gmx rms  -s md_0.tpr -f fit.xtc -o rmsd.xvg -tu ns     # choose Backbone for fit and output
gmx rmsf -s md_0.tpr -f fit.xtc -o rmsf.xvg -res       # per-residue fluctuation
gmx gyrate -s md_0.tpr -f whole.xtc -o gyrate.xvg
gmx hbond -s md_0.tpr -f fit.xtc -num hbnum.xvg        # name and options differ across versions
gmx distance -s md_0.tpr -f whole.xtc -select 'cog of group 1 plus cog of group 2' -oall dist.xvg
```

Select groups with an index file (`gmx make_ndx`) so the choice is written down. `.xvg` files are
plain text; the convergence script reads them directly (`--column` picks the value column, and
lines starting with `#` or `@` are skipped).

## Reproducibility record

Keep the `.mdp` files, the `.tpr` of each stage, `topol.top` and its includes, the `gmx --version`
output, the command lines, the seeds, and the md5 or sha256 of the files an analysis used. A
`.tpr` carries the full input and can restart or reproduce a run on the same build.

## Official documentation

- [GROMACS manual](https://manual.gromacs.org/)
- [GROMACS user guide: running simulations and `.mdp` options](https://manual.gromacs.org/current/user-guide/mdp-options.html)

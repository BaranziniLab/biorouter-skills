# Mesh and wall treatment

## What y+ is

The dimensionless wall distance `y+ = y * u_tau / nu`, where `y` is the distance from the wall to the first cell centre, `nu` the kinematic viscosity and `u_tau = sqrt(tau_w / rho)` the friction velocity. It says where the first cell lies in the boundary layer, which fixes which wall treatment is legitimate.

| y+ of the first cell centre | Region | Wall treatment |
|---|---|---|
| about 1 or below | viscous sublayer | resolve the wall: low-Reynolds models (k-omega SST, for example), no wall function |
| about 5 to 30 | buffer layer | avoid: wall functions are unreliable here and resolved walls are not resolved |
| about 30 to 300 | log layer | standard wall functions |
| above 300 | outside the usual log range | check the model's stated limits; the usual log law may no longer hold |

The ranges are conventional and depend on the model and Reynolds number; read your solver's documentation for the model you picked. Modern solvers offer blended or automatic wall treatments that tolerate any y+; they reduce the penalty of a poor choice, they do not remove it, and they should not be an excuse to leave y+ unchecked.

## Plan the first cell before meshing

`scripts/yplus.py` estimates the first-cell distance from a flat-plate or pipe skin-friction correlation:

```
python3 scripts/yplus.py plate --U 10 --L 0.5 --nu 1.5e-5 --yplus 1
python3 scripts/yplus.py pipe  --U 2   --D 0.05 --nu 1e-6 --yplus 30
```

It returns the Reynolds number, the skin-friction coefficient, the friction velocity, the distance to the first cell centre and the first cell height (twice the centre distance). Notes:

- A correlation gives the wall shear for an attached boundary layer on a flat plate or in a smooth pipe. Separation, strong pressure gradients, curvature, roughness and unsteadiness change it; the real y+ comes from the solution.
- **After the run**, plot y+ on every wall and report its range and mean. Local values vary a lot (low near stagnation and separation, high in accelerating flow). Re-mesh where it lands in the buffer layer if the wall treatment needs it.
- Wall-shear-related outputs (wall shear stress, heat flux, skin friction) need the wall-resolved treatment or a demonstrated insensitivity; wall functions model the shear.

## Boundary-layer mesh

- Use prism or hexahedral layers aligned with the wall; stretch them smoothly (a growth ratio of about 1.1 to 1.2) and match the last layer's thickness to the adjacent core cell so there is no jump in size.
- For a wall-resolved case, aim for at least 10 to 20 layers inside the boundary layer and 10 or more inside y+ of 30.
- Check the layers survive in corners, at curvature and at thin gaps; collapsed layers are a frequent source of bad cells.
- The first-cell height is set by the target y+; the total layer thickness by the boundary-layer thickness estimate for your Reynolds number.

## Mesh quality

Report the worst and the typical values of non-orthogonality, skewness, aspect ratio and cell volume ratio for the mesh, against the limits your solver's guide states. A few bad cells can dominate a result. Keep the same quality across the three meshes in a grid-convergence study.

## Turbulence model choice

| Need | Reasonable start | Cautions |
|---|---|---|
| attached external or internal flow, forces | k-omega SST, with y+ near 1 or a blended wall treatment | struggles with strong separation and transition |
| industrial flow, wall functions on a coarse mesh | realizable k-epsilon or SST | k-epsilon is weak in adverse pressure gradients |
| transition and low Reynolds number | transition models (for example gamma-Re-theta SST), or LES | sensitive to inlet turbulence and mesh |
| unsteady, separated, mixing, acoustics | LES or hybrid RANS-LES | needs resolved inertial range, a suitable subgrid model and long averaging; check the fraction of resolved energy |
| fundamental turbulence statistics | DNS | cost grows steeply with Reynolds number |
| transitional pulsatile flow in a stenosis or aneurysm | resolved SST or LES; see `hemodynamics.md` | transitional behaviour is common and models disagree |

Do not choose a model because it is the default; choose it for what the flow does, and test a second one on the quantity of interest.

## Time step

- Explicit or compressible schemes: set the Courant number from the stability limit of the scheme.
- Implicit incompressible schemes: choose the step to resolve the shortest physical time scale (vortex shedding, the cardiac upstroke, the forcing period), and run a time-step study.
- Report the Courant numbers reached, the inner iterations per step and the residual at the end of each step.

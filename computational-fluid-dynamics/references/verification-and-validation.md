# Verification and validation

Verification asks whether the equations are solved correctly. Validation asks whether the equations are the right ones for the purpose. Do them in that order; a validation comparison made with an unverified solution tells you little.

## Code verification

- Compare with an analytic solution that exercises the same terms (Poiseuille and Couette flow, Taylor-Green vortex, Blasius boundary layer, the lid-driven cavity benchmark) or with the method of manufactured solutions, and show the error falling at the scheme's formal order under refinement.
- For a widely used solver, the code's own verification record counts; still run one benchmark in your configuration, because a boundary condition, turbulence model or scheme you selected may not be the one that was tested.

## Iterative convergence

A falling residual is not convergence. Check, in this order: residuals at the level you set and not stalling; quantities of interest flat over the last stretch of iterations (monitor them, do not infer them from residuals); global balances closed (inlet minus outlet mass flow as a share of the inflow, energy balance for thermal cases); and, for unsteady runs, statistically steady or periodic behaviour demonstrated by repeating windows. Report how many orders of magnitude the residuals fell and what the imbalance is.

## Solution verification: grid convergence index

Use at least three systematically refined grids with a refinement ratio of at least 1.3, refining everywhere (including the boundary layer) by a constant factor and keeping the same cell type, not three unrelated meshes. Use the same discretisation, models and iterative convergence on each. The procedure of Celik, Ghia, Roache, Freitas, Coleman and Raad (J. Fluids Eng. 130(7), 078001, 2008), implemented in `scripts/gci.py`:

1. Representative grid size `h`: the cube root of the domain volume over the cell count in 3-D (square root of area over cells in 2-D), or a size you define; state it. `gci.representative_size` computes this.
2. Pick a scalar or a profile value at a fixed point as the variable phi. Collect phi on the fine, medium and coarse grids. Do a separate study for each quantity of interest; a force can converge while a wall shear stress has not.
3. Compute the differences between grids and the ratio of coarse-medium to medium-fine. A positive ratio is monotone convergence. A negative ratio is oscillatory, where the index is not reliable; add a grid or report the spread.
4. The observed order of accuracy p follows from the ratio and the two refinement ratios, solved iteratively. Compare p with the scheme's formal order; a large mismatch means the grids are probably not in the asymptotic range or something else (a boundary condition, a limiter, a singularity) limits the order.
5. The extrapolated value and the fine-grid index `GCI = Fs * relative difference / (r^p - 1)` with a safety factor Fs of 1.25 for three grids. Report phi on the fine grid together with its GCI as a relative uncertainty, and the extrapolated value.
6. Check the asymptotic range: the coarse-pair GCI divided by `r^p` times the fine-pair GCI should be near 1.

Do not report a grid-convergence index when the study has two grids (use Fs of 3 and say the order is assumed, or do not claim convergence), when phi barely changes to the printed digits (the result may be grid independent, or insensitive: say which), or when the three values oscillate.

Limits to keep in mind: the index estimates the discretisation error of one quantity on one case; it is not a bound on all errors, it does not include iterative or round-off error, and it assumes smooth convergence of a smooth solution. A singular geometry (a sharp corner) and shock capturing both break the assumed order.

For time-dependent runs repeat the idea with three time steps at fixed mesh, then for the combined space-time error.

## Validation uncertainty: ASME V&V 20

ASME V&V 20 (the standard for verification and validation in computational fluid dynamics and heat transfer, 2009 edition) compares a simulation value S with an experimental value D and works with the comparison error `E = S - D`. Its validation uncertainty combines three parts:

```
u_val = sqrt(u_num^2 + u_input^2 + u_D^2)
```

- `u_num`: numerical uncertainty, from the grid convergence study (and the time step study, and iterative convergence). If you read the GCI with Fs of 1.25 as a 95 percent bound, `u_num = GCI / 2`; write that assumption down.
- `u_input`: uncertainty from the inputs to the simulation (fluid properties, boundary values, geometry tolerances), propagated by sensitivity or sampling runs.
- `u_D`: uncertainty of the experimental value, including its measurement and repeatability.

The model error `delta_model` lies in `E +/- k * u_val`, with k about 2 for a 95 percent interval if the combined distribution is roughly normal. Then:

- If `|E| > k * u_val`, a model error is resolved: the physics, a boundary condition or a model constant is likely at fault, and refining the mesh further will not help.
- If `|E| <= k * u_val`, the comparison cannot separate model error from the uncertainties; that is agreement within noise, not proof of a correct model. Reduce the largest term (`verification.validation_comparison` names it) before claiming more.

State the validation domain: the range of conditions (Reynolds number, geometry, boundary conditions) over which the comparison was made. A good comparison at one Reynolds number says little about another.

## Medical devices and clinical use

For computational models that support decisions about medical devices, ASME V&V 40 gives a risk-informed credibility framework: define the question of interest and the context of use, rate the model's influence and the decision consequence, and set credibility goals for each of verification, validation and uncertainty quantification accordingly. Research hemodynamics for publication is below that bar; a model used in a regulatory or clinical context needs it, and a human expert sign-off.

## Reporting

For each quantity of interest: grid sizes and counts, phi on each grid, the order, the extrapolated value and GCI, the iterative convergence level, time-step sensitivity, the input uncertainties considered, the experimental uncertainty, the comparison error and its interval, the validation domain, and every deviation from the procedure.

## References

- Celik, I. B., Ghia, U., Roache, P. J., Freitas, C. J., Coleman, H., Raad, P. E. Procedure for estimation and reporting of uncertainty due to discretization in CFD applications. Journal of Fluids Engineering 130(7), 078001 (2008).
- Roache, P. J. Perspective: a method for uniform reporting of grid refinement studies. Journal of Fluids Engineering 116, 405-413 (1994).
- ASME V&V 20-2009, Standard for Verification and Validation in Computational Fluid Dynamics and Heat Transfer.
- ASME V&V 40-2018, Assessing Credibility of Computational Modeling through Verification and Validation: Application to Medical Devices.

# Numerical experiments

> Made by the Baranzini Lab (Wanjun Gu, UCSF). The model contract and the sweep-every-cutoff
> rule below are adapted from the QuTiP skill in K-Dense Scientific Agent Skills (MIT; see
> `LICENSE-UPSTREAM`), generalised from quantum simulation to any numerical experiment. The
> rest is written for Biorouter. Examples were run with NumPy and SciPy and use invented
> numbers.

A numerical result is a claim about a model, a method and a machine. This guide covers
solving differential equations, finding roots, knowing when floating-point arithmetic is the
problem, and proving by a convergence study that the number would not change if you worked
harder. Units and uncertainty are in `uncertainty-and-units.md`; exact algebra is in `sympy.md`.

## The experiment contract

Write these down before running, and keep them with the result:

1. **Equations and units.** The model in symbols, every parameter with its unit, and the
   convention that is easy to mix up (angular frequency or cyclic frequency, a rate or its
   square root, hbar set to one or not).
2. **Valid state.** What must hold for any admissible answer: a norm, a trace, a conserved
   energy, a non-negative concentration. Check it on the output, not only on the input.
3. **Approximations.** Each one stated where it is used: rotating wave, linearisation, a
   neglected term, a symmetry that cut the problem down.
4. **Numerics.** Method, tolerances, step or grid, random seed and sample count, and the
   library versions. A seed that is not recorded cannot be repeated.
5. **Artificial cutoffs.** Every number that exists only because a computer is finite: grid
   spacing, domain size, basis size, truncation order, time window, solver tolerance, number
   of trajectories. Each needs a sweep (see "Convergence studies").

## Ordinary differential equations

Use `scipy.integrate.solve_ivp`. Always read `sol.status` and `sol.message`; a run that did
not finish returns normally.

| Situation | Method | Why |
| --- | --- | --- |
| Smooth, not stiff, moderate accuracy | `RK45` | Cheap, dense output |
| Smooth, not stiff, tight accuracy (rtol below 1e-8) | `DOP853` | Higher order |
| Stiff (fast decaying modes beside slow dynamics) | `Radau` or `BDF` | Implicit, stable at large steps |
| Unknown, switching between regimes | `LSODA` | Switches itself |

Defaults (`rtol=1e-3`, `atol=1e-6`) are loose. Set `rtol` for the relative accuracy you need
and `atol` per component to the size at which that component stops mattering; with variables of
very different scale, a single scalar `atol` silently ignores the small ones.

**Recognising stiffness.** The solution is smooth but an explicit method takes a huge number of
steps because stability, not accuracy, limits the step. Test: run `RK45` and `Radau` on the same
problem. On the invented linear problem `y' = -1000 (y - cos t)` over `t` in 0 to 10 with
`rtol=1e-8`, `atol=1e-10`, the function-evaluation counts were:

| Method | Evaluations |
| --- | --- |
| RK45 | 44,234 |
| DOP853 | 25,790 |
| Radau | 2,109 |
| BDF | 962 |
| LSODA | 671 |

A count that large for a smooth curve is the signal. Supply `jac` (or `jac_sparsity` for a large
system) to the implicit methods; finite-difference Jacobians cost evaluations and add noise.

**Events** end or mark a run on a condition: pass functions `event(t, y)` that cross zero, set
`event.terminal = True` to stop and `event.direction = +1` or `-1` to count one crossing
direction only. Event times are located inside a step by root finding on the dense output, so
they are accurate to the solver tolerance, not to the output grid. A narrow pulse or switch can
fall wholly between steps; set `max_step` below half its width and then halve it again to check
the result does not move.

**Check the physics, not only the tolerance.** Track a conserved quantity or an invariant
(energy of a Hamiltonian system, mass in a closed reaction network, norm of a state). A drift
that grows with time while the tolerance is met means the method is wrong for the problem,
for example a non-symplectic method on a long orbit.

`t_eval` only chooses output points; it does not change the steps taken. For stochastic
equations, report the seed, the number of paths and the standard error of every average.

## Root finding

- **One variable, a bracket you trust:** `scipy.optimize.brentq` or `root_scalar(method="brentq")`.
  It cannot fail to converge once `f(a)` and `f(b)` have opposite signs, which makes it the
  default. Tighten `xtol` and `rtol` together; `xtol` alone is absolute.
- **Derivative available, good starting guess:** Newton or `root_scalar(method="newton")`. It
  can leap to another root or diverge; always confirm with the residual.
- **Several variables:** `scipy.optimize.root` (`hybr`, or `lm` for least squares). Scale the
  variables so they are of order one, and give a Jacobian if you can.
- **Always check** `|f(root)|` against what the problem tolerates, and sample the function
  over the interval for other roots, especially near double roots where the sign does not
  change and bracketing methods find nothing.
- **A small residual is not a small error.** For `f` with slope `s` at the root, a residual
  `r` means an error near `r / s`. A shallow slope or a repeated root makes the error much
  larger than the residual; this is the conditioning of the root, and it is why tiny
  perturbations of polynomial coefficients can move roots by a lot.

## Conditioning and floating-point error

Double precision carries about 16 decimal digits (`np.finfo(float).eps` is 2.22e-16). Three
distinct things go wrong, and they need different cures.

1. **Ill-conditioned problem.** The answer is sensitive to small input changes, whatever the
   algorithm. The condition number `kappa` multiplies the relative input error: a linear
   system with `kappa = 1e9` can lose nine digits. The 8 by 8 Vandermonde matrix
   `np.vander(np.arange(1, 9))` has `np.linalg.cond` of about 9.5e8. Diagnose with
   `np.linalg.cond`, singular values, or by perturbing inputs by 1e-10 and watching outputs.
   Cure: reformulate (a better basis such as orthogonal polynomials), rescale, or accept and
   report the lost digits.
2. **Unstable algorithm.** A well-conditioned problem solved in a way that amplifies rounding.
   Cure: a stable method. Solve `A x = b` with `np.linalg.solve`, never by forming `inv(A) @ b`;
   use QR or SVD for least squares, not the normal equations when `kappa` is large.
3. **Cancellation.** Subtracting nearly equal numbers discards leading digits. At `x = 1e-8`,
   `(1 - cos x) / x**2` evaluates to 0.0 in double precision, but the true value is 0.5; the
   rewrite `2 sin(x/2)**2 / x**2` returns 0.5. Use `np.log1p`, `np.expm1`, `np.hypot`, the
   half-angle forms, and `math.fsum` for long sums. Sum numbers of very different size from
   small to large, or use compensated summation.

Other habits: never test floats for equality (use `np.isclose` with both tolerances, or a
scale you can justify); compare against an exact or high-precision value for a small case
(`sympy` rationals, `mpmath`); and run the same calculation in single precision to see how
much of the answer is rounding noise.

## Convergence studies

A result is not trustworthy until it has stopped changing as the artificial cutoffs are
tightened. For each cutoff:

1. Change one cutoff at a time over at least three levels, with a constant ratio for step-like
   quantities (halve the step each time). Keep everything else fixed.
2. Record the quantity you will report at each level, not only a norm of the error.
3. Compute the **observed order**. With errors `e` at steps `h` and `h/2`,
   `p = log2(e_h / e_{h/2})`. With three levels and no exact answer,
   `p = log(d12 / d23) / log(r)` where `d12` and `d23` are successive differences and `r` the
   ratio. Compare `p` with the method's theoretical order. A mismatch is information: a
   non-smooth input, a bug, or a regime not yet asymptotic.
4. **Richardson extrapolation** estimates the limit: `v_inf = v_fine + (v_fine - v_coarse) /
   (r**p - 1)`. Report it as an estimate and report the gap to the finest value as the
   numerical uncertainty.
5. Stop only when the change between the last two levels is below the accuracy you claimed,
   and say so.

A worked check: integrating `y' = -y`, `y(0) = 1` to `t = 1` with classical fourth-order
Runge-Kutta in 10, 20, 40 and 80 steps gave errors 3.3e-7, 2.0e-8, 1.2e-9 and 7.6e-11, so
observed orders of 4.06, 4.03 and 4.02, as the method promises. Forward Euler on the same
problem gave orders of 1.03, 1.02 and 1.01. `scripts/convergence_order.py` computes these from a
CSV of step size and value:

```bash
python3 scripts/convergence_order.py study.csv --exact 0.36787944117144233
```

The script reads the file you name, runs no model, prints JSON, and says so when the
differences change sign or the refinement ratio is not constant (the study is then not in the
asymptotic range and the order means nothing).

**Truncation sweeps** are the same idea for a basis rather than a step. A harmonic oscillator
or cavity mode kept to `N` levels, a Fourier series cut at `K` terms, or a domain cut at
`L` all need `N`, `K` or `L` raised until the reported observable stops moving, and the
**largest basis amplitude** (population of the top level, the last coefficient) checked as a
direct warning: if the top state carries weight, the cut is too low. For trajectories and
Monte Carlo, vary the sample count, report the standard error `s / sqrt(n)`, and repeat with
a different seed; the two runs should differ by about one standard error.

## Reporting checklist

- The contract above, with versions of Python, NumPy and SciPy.
- Solver status, tolerances, and the evaluation count.
- Each cutoff, the levels tried, the observed order and the final change.
- The invariant checked and its drift.
- What was not varied and why.

## Related guides

- `uncertainty-and-units.md`: propagating input uncertainty through the result, and Monte
  Carlo propagation.
- `sympy.md`: exact solutions to compare with; `lambdify` for fast numerical versions.
- `signals-and-spectra.md`: sampling and resolution limits that act like cutoffs.
- For quantum-system solvers (`sesolve`, `mesolve`) route to `quantum-scientific-computing`.

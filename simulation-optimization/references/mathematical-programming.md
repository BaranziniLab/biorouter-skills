# Mathematical programming

Linear, mixed-integer, constraint-programming and smooth nonlinear problems, written down
precisely, solved with an exact method where one exists, and checked afterwards without
trusting what the solver said about itself. Use this guide before reaching for the
evolutionary methods in `pymoo.md`: when a problem fits an exact solver, an exact answer
with a proof of optimality beats a heuristic with a nice-looking front.

Code blocks marked `python` run as written with Python 3, NumPy and SciPy 1.9 or later
(`milp` and the `ineqlin.marginals` fields need it). Blocks whose first line says "not run
here" use a library that was not installed when this guide was written; check their calls
against the version you have.

## 1. Pick the method from the structure

| Structure | First choice | Notes |
| --- | --- | --- |
| Linear objective, linear constraints, continuous variables | `scipy.optimize.linprog(method="highs")` | Exact, gives duals. |
| Linear, some variables integer or yes/no | `scipy.optimize.milp` (HiGHS), or Pyomo or PuLP with a MIP solver | Reports a gap; read it. |
| Scheduling, assignment, sequencing, logical rules, all-integer data | OR-Tools CP-SAT | Integer coefficients only; scale decimals. |
| Smooth objective, smooth constraints, few variables | `scipy.optimize.minimize` (`SLSQP` or `trust-constr`) with several starts | Finds a local answer. |
| Non-smooth, noisy, simulation-based, or expensive evaluations | `black-box-sweep-loop.md`, `bayesian-optimization.md`, or `pymoo.md` | No proof of optimality. |
| Several competing objectives | `pymoo.md`, or a weighted or epsilon-constraint LP or MILP | Normalise objectives first. |

If the problem is a convex program with a library of its own (quadratic, second-order cone),
say so and use that library; this guide does not cover it.

## 2. Write the formulation register first

Before any code, write the register below into the working notes or the report, and get the
person to confirm it. Most wrong answers from a solver are correct answers to a different
problem than the one the person had.

| Item | What to record |
| --- | --- |
| Decision variables | Name, meaning, **unit**, lower and upper bound, continuous or integer, and where each bound comes from (instrument limit, budget, protocol, physical law) |
| Objective | minimise or maximise, the quantity, its unit, and whether it is a sum of terms with different scales |
| Constraints | Name, sense (at most, at least, equal), left-hand side in words, right-hand side with unit and source |
| Data | Every coefficient and where it came from (measured, assumed, quoted); the date and version of the data |
| Assumptions | Linearity, divisibility, certainty of the data, what is left out on purpose |
| Expected behaviour | What the person already knows must hold (a bound they expect to bind, a sign they expect) |
| Failure plan | What an infeasible or unbounded result would mean for this problem |

Units are not decoration. Mixing millilitres with microlitres or dollars with thousands of
dollars across constraints is the commonest source of an answer that is optimal and wrong.
When the coefficients differ by more than about six orders of magnitude, rescale the model
(choose units so typical values are near 1) before solving; badly scaled models give
numerical trouble that a status flag hides.

Normalise multi-term objectives before adding them: a cost in dollars and an error in percent
are not on one scale, and the larger number will silently dominate the sum.

## 3. Solver conventions that cause wrong answers

### SciPy

- `minimize`, `linprog` and `milp` all **minimise**. To maximise, negate the objective and
  negate the reported value back.
- `minimize` with `{"type": "ineq", "fun": g}` means `g(x) >= 0`. A capacity limit
  `load <= 40` is `fun = lambda x: 40 - load(x)`. Writing it as `load(x) - 40` flips it, and
  the solver then reports success with a solution that breaks the limit (worked example in
  section 5).
- `linprog` takes `A_ub @ x <= b_ub`; an at-least constraint is multiplied by -1. Default
  bounds are `(0, None)`, so negative values are excluded unless you set bounds.
- `res.success` is true only for status 0 (`linprog`, `milp`). For `milp`, status 1 means a
  time or node limit stopped the run and `res.x` may still hold a feasible point that is not
  proven optimal. Read `res.mip_gap` and `res.mip_dual_bound`.
- HiGHS stops at a relative MIP gap that is not zero by default (1e-4 in current releases).
  Set `options={"mip_rel_gap": 0}` when a proof matters, and `time_limit` always.
- `minimize` is a local method. `success=True` means it satisfied its own stopping rule, not
  that the point is feasible for your meaning of the constraints or globally best.

### OR-Tools CP-SAT

- Variables and coefficients are integers. Multiply decimals by a power of ten and divide
  after; record the scale in the register.
- Status names: `OPTIMAL` (proven), `FEASIBLE` (an incumbent, not proven, usually a time
  limit), `INFEASIBLE`, `MODEL_INVALID`, `UNKNOWN`. Treat `FEASIBLE` as a candidate to report
  with `BestObjectiveBound()` beside `ObjectiveValue()`.
- With several workers the search order varies. For a reproducible run set one worker and a
  random seed; for the final answer, rerun with the default workers and compare.

### HiGHS directly, Pyomo and PuLP

- Pyomo and PuLP are modelling layers. Check the **termination condition** reported by the
  underlying solver (in Pyomo `results.solver.termination_condition`, compared with
  `TerminationCondition.optimal`; in PuLP `pulp.LpStatus[prob.status]`), then read variable
  values and audit them. In Pyomo a variable keeps its initial value if no solution was
  loaded, so a stale number can look like an answer. Some PuLP and solver pairs report a
  time-limited incumbent as optimal; read the solver log for the gap.
- Name every constraint. An unnamed constraint cannot be reported in an audit or traced to
  the register.
- Fix the solver and its version in the report; presolve and tolerances differ between
  releases and can change which of several equal optima you get.

## 4. Integer variables

- **Rounding an LP answer is not a method.** The rounded point may break a constraint or be
  far from the integer optimum. Solve as a MILP, or if you round, repair and re-audit.
- Keep big-M constants as small as the data justify. A needlessly large M weakens the
  relaxation and invites tolerance errors where an "off" variable takes a tiny nonzero value.
- Prefer solver indicator or logical constraints (CP-SAT, Pyomo `Disjunction` or indicator
  support in your solver) to hand-made big-M when available.
- After solving, round the integer variables to the nearest integer **and re-audit**: a value
  of 2.9999999 in the solver is 3, but any constraint computed from the unrounded value may
  differ in the last digits. The audit script checks integrality within 1e-6.
- Symmetric models (identical machines, identical samples) have many equal optima and slow
  proofs; break the symmetry with an ordering constraint.
- A tight time limit with a large gap is a result: report the gap, do not call it optimal.

## 5. Audit after every solve, whatever the status says

The solver's status flag describes the solver's own stopping rule. It does not tell you the
model matches the register, that the constraints have the right sign, that the unit
conversions are right, or that rounding left the point feasible. After **every** solve:

1. Take the returned variable values only. Ignore the status for the audit.
2. Recompute each bound, each integrality requirement and each constraint left-hand side
   from the register and the data, in code written separately from the model-building code
   where possible (a second implementation catches a sign error the first one repeats).
3. Report for every constraint: value, bound, slack, and whether it is active. A constraint
   the person expected to bind that has large slack points to a data or sign error.
4. Recompute the objective and compare it with the solver's number.
5. Compare the objective with the solver's best bound or a relaxation bound and report the
   gap.
6. Then, and only then, report the status as one line of context.

`scripts/post_solve_audit.py` does steps 2 to 5 for linear problems from a JSON file and exits
with status 1 on any violation. The worked example below shows why it exists: a sign mistake
that the solver reports as a success.

```python
import numpy as np
from scipy.optimize import minimize

# Intended problem: maximise x0 + x1 with x0 + x1 <= 4 and each variable in [0, 3].
# Mistake: the constraint was written as "x0 + x1 - 4 >= 0", the wrong way round.
res = minimize(lambda x: -(x[0] + x[1]), x0=[0.1, 0.1], method="SLSQP",
               bounds=[(0, 3), (0, 3)],
               constraints=[{"type": "ineq", "fun": lambda x: x[0] + x[1] - 4}])
print("solver says success =", res.success, "x =", np.round(res.x, 6))
load = res.x.sum()
print("capacity check: load", round(load, 6), "limit 4 ->", "VIOLATED" if load > 4 + 1e-6 else "ok")
assert res.success and load > 4 + 1e-6   # success flag true, constraint broken
```

The fix is `lambda x: 4 - x[0] - x[1]`, and the habit is the audit: substitute a few boundary
points into every constraint before trusting the sign.

## 6. A linear program, solved and audited

```python
import numpy as np
from scipy.optimize import linprog

# Two reagents x (mL of A) and y (mL of B). Minimise cost; protein >= 8 units, volume <= 10 mL.
cost = np.array([4.0, 3.0])                       # dollars per mL
A_ub = np.array([[-2.0, -1.0], [1.0, 1.0]])       # protein row is negated (at-least becomes at-most)
b_ub = np.array([-8.0, 10.0])
res = linprog(cost, A_ub=A_ub, b_ub=b_ub, bounds=[(0, None)] * 2, method="highs")
x = res.x
protein = 2 * x[0] + 1 * x[1]
volume = x[0] + x[1]
print("status", res.status, "x", np.round(x, 6), "cost", round(res.fun, 6))
print("protein", protein, ">= 8:", protein >= 8 - 1e-9, "| volume", volume, "<= 10:", volume <= 10 + 1e-9)
assert abs(cost @ x - res.fun) < 1e-9 and protein >= 8 - 1e-9 and volume <= 10 + 1e-9
```

## 7. Duals, reduced costs and ranging (linear programs)

For a minimisation LP solved with HiGHS, SciPy returns `res.ineqlin.marginals`,
`res.eqlin.marginals` and `res.lower.marginals` or `res.upper.marginals` (reduced costs). A
marginal is the rate of change of the optimal objective per unit change of that constraint's
right-hand side, **at the current basis**. Three cautions:

- **Check the sign convention by perturbation** rather than from memory: nudge the
  right-hand side, re-solve, divide the objective change by the nudge, compare. The block
  below does it.
- A dual is valid only inside its **range**: past a basis change the rate changes. SciPy does
  not return ranging information; get it by re-solving over a grid of right-hand-side values
  and looking for the kinks, or from `highspy` or a solver that reports ranging.
- Degenerate problems can have more than one valid dual vector. Do not read a business
  conclusion from a dual of a degenerate solution without a second look.

```python
import numpy as np
from scipy.optimize import linprog

cost = np.array([4.0, 3.0])
A_ub = np.array([[-2.0, -1.0], [1.0, 1.0]])

def solve(protein_needed):
    return linprog(cost, A_ub=A_ub, b_ub=[-protein_needed, 10.0], bounds=[(0, None)] * 2, method="highs")

base = solve(8.0)
shadow = base.ineqlin.marginals[0]          # d cost / d (right-hand side of the protein row)
step = 0.01
numeric = (solve(8.0 - step).fun - base.fun) / step   # the right-hand side is -protein_needed, so it rises by +step
print("reported", shadow, "by perturbation", round(numeric, 6))
assert abs(shadow - numeric) < 1e-6
# ranging by re-solving: the rate of cost against protein need changes where the basis changes
for need in (2, 4, 8, 12, 16, 20):
    r = solve(float(need))
    print(need, "feasible" if r.status == 0 else "infeasible", None if r.status else round(r.fun, 3))
```

Reduced cost of a variable at its bound is how much the objective would worsen per unit if
the variable were forced off that bound. A zero reduced cost on a nonbasic variable signals
an alternative optimum.

## 8. Heuristic credibility

An evolutionary or annealing run that returns a good-looking number has shown only that
the number is achievable. To say it is near-optimal you need evidence.

1. **Many seeded runs.** Run at least 20 seeds (more for hard problems) and report the best,
   the median and the spread, not the best alone. Fix and record the seeds.
2. **A reference.** Compare with an exact optimum on a small instance of the same structure,
   or with a bound from the LP relaxation or a dual bound. Report the gap to the bound.
3. **Check stability.** If the best value moves when seeds change by more than the
   difference you care about, the search has not converged; give it more budget or change
   the method before reporting.
4. **Never write "globally optimal" for a heuristic result** without a proof or an exact
   cross-check.

```python
import numpy as np
from scipy.optimize import differential_evolution

def rastrigin(x):                      # known global minimum 0 at the origin, many local minima
    x = np.asarray(x)
    return 10 * len(x) + np.sum(x ** 2 - 10 * np.cos(2 * np.pi * x))

bounds = [(-5.12, 5.12)] * 4
vals = [differential_evolution(rastrigin, bounds, seed=s, maxiter=400, tol=1e-10, polish=True).fun
        for s in range(20)]
vals = np.array(vals)
print("best", vals.min().round(8), "median", np.median(vals).round(8), "worst", vals.max().round(4))
print("runs within 1e-6 of the known optimum:", int((vals < 1e-6).sum()), "of", len(vals))
```

If only some seeds reach the known optimum, one seed would have misled you. On a real
problem with no known optimum, solve a scaled-down version exactly and use that to judge
the method.

## 9. Metamorphic checks

A metamorphic check changes the problem in a way whose effect on the answer is known, and
tests that the effect shows up. They catch sign, unit and data-order errors that no single
run can reveal. Cheap ones to run on any linear or integer model:

- Multiply the objective by 2: same solution, objective doubled.
- Permute the order of variables and constraints: same objective value.
- Loosen one constraint: the optimum cannot get worse. Tighten it: it cannot get better.
- Add a constraint that the current solution already satisfies: same optimum.
- Convert a unit (mL to uL in one constraint and its coefficients): same solution after
  converting back.
- Remove a variable from the model by fixing it at zero: the optimum cannot improve.

```python
import numpy as np
from scipy.optimize import linprog

cost = np.array([4.0, 3.0])
A = np.array([[-2.0, -1.0], [1.0, 1.0]])
b = np.array([-8.0, 10.0])
solve = lambda c, A, b: linprog(c, A_ub=A, b_ub=b, bounds=[(0, None)] * 2, method="highs")
base = solve(cost, A, b)
assert abs(solve(2 * cost, A, b).fun - 2 * base.fun) < 1e-9                       # objective scaling
perm = [1, 0]
assert abs(solve(cost[perm], A[:, perm], b).fun - base.fun) < 1e-9                # variable order
assert solve(cost, A, np.array([-8.0, 12.0])).fun <= base.fun + 1e-9              # loosen volume
assert solve(cost, A, np.array([-9.0, 10.0])).fun >= base.fun - 1e-9              # tighten protein
print("metamorphic checks passed, objective", round(base.fun, 6))
```

## 10. A small integer program and its exact answer

```python
import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds

# Choose whole numbers of two sample batches to maximise yield 5a + 4b under two limits.
c = -np.array([5.0, 4.0])                             # milp minimises, so negate to maximise
A = np.array([[6.0, 4.0], [1.0, 2.0]])
res = milp(c, integrality=np.ones(2), bounds=Bounds([0, 0], [10, 10]),
           constraints=LinearConstraint(A, -np.inf, np.array([24.0, 6.0])),
           options={"mip_rel_gap": 0, "time_limit": 30})
a = np.round(res.x)
print("status", res.status, "x", a, "yield", -res.fun, "gap", res.mip_gap)
assert np.all(A @ a <= np.array([24.0, 6.0]) + 1e-9) and abs(5 * a[0] + 4 * a[1] + res.fun) < 1e-9
```

The LP relaxation of this problem has a larger yield than the integer optimum; that
difference is the price of integrality and is the benchmark a heuristic must be judged
against.

## 11. Report

State the register, the solver and version, the tolerances and time limit, the status, the
gap, the audit table (every constraint with slack and active flag), the seeds used for any
heuristic, the metamorphic checks run, and the limits of the model. Say plainly which
numbers are proven and which are candidates.

## Scope

Library behaviour described here follows the public documentation of SciPy (BSD-3-Clause),
OR-Tools (Apache-2.0), HiGHS (MIT), Pyomo (BSD-3-Clause) and PuLP; the text and code are
written for Biorouter. Route simulation-based or noisy objectives to
`black-box-sweep-loop.md` and `bayesian-optimization.md`, and the multi-criteria decision
framing to `mathematical-modelling` when it is installed.

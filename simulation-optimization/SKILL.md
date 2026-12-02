---
name: simulation-optimization
description: Simulate queues, resources and processes with SimPy, and optimise with the right tool for the problem: mathematical programming (linear, integer, constraint and smooth nonlinear problems with SciPy, HiGHS, OR-Tools, Pyomo, PuLP and an audit that never trusts the solver status), global sensitivity analysis (Sobol and Morris with SALib), Bayesian and surrogate optimisation (BoTorch, Ax, with a person approving each physical experiment), multi-objective evolutionary search with pymoo, and logged black-box parameter sweeps with held-out checks. Use for clinic, lab or pipeline throughput and waiting times, capacity and scheduling, which inputs matter, tuning an expensive experiment or program, or choosing among Pareto trade-offs.
user-invocable: true
license: Apache-2.0 AND MIT
metadata:
  version: "1.2.0"
  origin: "adapted"
  upstream: "K-Dense-AI/scientific-agent-skills@ec59a29a03d5c40f73ab40878df04860bc00e876 (skills/simpy, skills/pymoo); wanshuiyin/Auto-claude-code-research-in-sleep@da5ccc2a6bdf560631c0236c4902797a5a30c37a (skills/dse-loop)"
  credit: "Adapted from Scientific Agent Skills by K-Dense Inc. (MIT, Apache-2.0) and 1 more."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Simulation and Optimization

Three related jobs live here: **simulating** a system too complex for a formula (patients
through a clinic, samples through a sequencing core, jobs through a cluster); **optimising**
a design, schedule or experiment; and **finding out which inputs matter** before spending
effort on the wrong ones. The guides under `references/` cover each, and say which exact
method to try before a heuristic.

## Choose the path

| Question | Use | Guide |
| --- | --- | --- |
| How long will people or samples wait, how busy are resources, what if we add a machine or change a schedule | Discrete-event simulation with SimPy | `references/simpy.md` |
| Linear or integer allocation, scheduling, blending, assignment, with constraints | Mathematical programming: `linprog`, `milp`, CP-SAT, Pyomo, PuLP; audit after every solve | `references/mathematical-programming.md` |
| Smooth objective with a handful of variables | `minimize` with several starts, then the audit | `references/mathematical-programming.md` |
| Which inputs of a model drive its output, and how much | Morris screening, then Sobol indices | `references/global-sensitivity-analysis.md` |
| Best settings of an expensive experiment or simulation, tens of evaluations | Bayesian optimisation (BoTorch, Ax) | `references/bayesian-optimization.md` |
| The next experiment in a closed loop with a laboratory | Ask, person approves, run, tell; plan the physical steps with `laboratory-automation-planning` | `references/bayesian-optimization.md`, section 4 |
| Tune the settings of a program or pipeline with a short grid, with a trail | Logged black-box sweep with replicates and a held-out check | `references/black-box-sweep-loop.md` |
| Best trade-offs between two or three objectives | NSGA-II or MOEA/D in pymoo, then a decision step | `references/pymoo.md` |
| Four or more objectives | NSGA-III or MOEA/D with reference directions | `references/pymoo/references/algorithms.md` |
| Optimising a simulated system | Simulation inside the loop, with replications per evaluation | `simpy.md` with the optimisation guide that fits |

Prefer a closed form or an exact solver when one exists: an M/M/c queue with stable arrivals
has formulas, and a linear program has exact solvers with proofs of optimality. Simulation,
surrogates and evolutionary search are for problems that formulas and convex solvers cannot
handle, and they never prove optimality.

## Route elsewhere

| Need | Skill |
| --- | --- |
| Time-evolving biological or chemical systems written as differential equations (ODE, PDE, stochastic kinetics): fitting, identifiability, simulation | `mechanistic-dynamic-modeling` |
| Multi-criteria decision analysis, scoring and ranking options, general mathematical modelling of a problem statement | `mathematical-modelling` (when installed) |
| Writing the laboratory protocol, plate layout, liquid-handling steps and safety for the experiments an optimiser proposes | `laboratory-automation-planning` |
| Choosing a design to estimate effects (factorial, response surface), power and replication | `experimental-design` |
| Branch-and-prune improvement of a research artefact, prompt or analysis plan | `arbor-optimization` |
| Fluid and other continuum physics | `computational-fluid-dynamics` |
| Forecasting arrivals or demand to feed a simulation | `general-time-series-forecasting` |

If a named skill is not installed, say so to the person and continue with the guide here.

## Building a simulation that can be trusted

1. **Write the conceptual model first**: entities, resources, the sequence of activities, the
   decision rules (priority, routing), and what is measured. Get the person to confirm it
   before coding.
2. **Fit inputs to data.** Arrival and service-time distributions come from observed data
   (check fit, do not default to exponential); document the source and period.
3. **Verify, then validate.** Verification: the code does what the conceptual model says
   (trace a few entities with `references/simpy/scripts/event_trace_summary.py`). Validation:
   simulated outputs match a real period the inputs were not fitted on.
4. **Warm-up and run length.** Discard a warm-up period for steady-state questions, chosen
   from a plot of the output over time, and run long enough that the interval width is
   acceptable.
5. **Independent replications.** Run many replications with different seeds and report means
   with confidence intervals across replications
   (`references/simpy/scripts/replication_runner.py`). One run is an anecdote.
6. **Compare scenarios with common random numbers** so differences reflect the change, not the
   noise.

## Optimising without fooling yourself

- **Write the register first**: variables with units and bounds, objective with direction,
  constraints with sources. Get it confirmed (`references/mathematical-programming.md`,
  section 2).
- **Audit every solution against the problem as written, never from the solver's status.**
  A status of "success" means the solver stopped by its own rule; it does not mean the
  constraints have the right sign, the units agree or the point is feasible. Recompute bounds,
  integrality, every constraint and the objective, and report slack and the optimality gap
  (`scripts/post_solve_audit.py`).
- **Say what is proven.** An exact solver with a closed gap proves optimality; a heuristic, a
  surrogate or a sweep does not. Heuristic results need many seeded runs and a comparison
  with an exact or relaxation bound before any claim of being near-optimal.
- **State constraints as constraints**, not as arbitrary penalties, and normalise
  objectives before comparing or weighting them.
- **Check convergence** with a running metric (hypervolume or IGD for fronts, interval width
  for sensitivity indices) rather than a fixed number of generations or samples.
- **Tune on one set, report on another.** Hold out data, scenarios or seeds that the search
  never saw, and report the held-out result.
- **Decision-making is a separate step.** A Pareto front is not an answer; choose with the
  person using stated preferences, a knee point or compromise programming
  (`references/pymoo/scripts/decision_making_example.py`).
- **Anything physical needs a person.** An optimiser proposes; it never starts an instrument,
  a dispense or an order. The person who runs the experiment approves each batch before
  it starts (`references/bayesian-optimization.md`, section 4).

## In Biorouter

Run models and scripts with the Developer shell; the guides ship runnable examples and
validators:

| Script | Does |
| --- | --- |
| `scripts/post_solve_audit.py` | Rechecks a claimed linear solution against bounds, integrality and every constraint; ignores the solver status; exit status 1 on any violation |
| `scripts/sweep_loop.py` | Resumable logged sweep of a command-line program with a tested parser, replicates and a held-out check |
| `scripts/sobol_indices.py` | Sobol first- and total-order indices with bootstrap intervals and a convergence table (NumPy) |
| `scripts/ask_tell_bo.py` | Ask, approve, tell Bayesian optimisation loop that refuses a result for an unapproved proposal and records failed or withdrawn runs (NumPy) |
| `references/simpy/scripts/validate_simulation_config.py`, `references/pymoo/scripts/multi_objective_example.py` | SimPy and pymoo checks and examples |

Each script has a `selftest` command and prints its usage with no arguments. Many replications
or expensive evaluations parallelise well on UCSF CoreHPC (CHPC) through `ucsf-hpc`. Results and fronts go
through `python-visualization`. A sweep or an optimisation run starts only after the person
has approved the plan: the command, the parameters and ranges, the data, the budget and
where outputs go.

## Guides in this skill

| Guide | Covers |
| --- | --- |
| `references/simpy.md` | Environment and events, processes, interrupts, shared resources, monitoring, real-time runs, replications, testing |
| `references/pymoo.md` | Problem definitions, algorithm selection, constraints, operators, benchmarks, parallelisation, visualisation, decision making |
| `references/mathematical-programming.md` | Formulation register, solver conventions (SciPy, HiGHS, OR-Tools, Pyomo, PuLP), integer handling, post-solve audit, heuristic credibility, metamorphic checks, LP duals and ranging |
| `references/global-sensitivity-analysis.md` | Morris screening, Sobol indices, sample sizes, convergence, dummy-input check, reporting |
| `references/bayesian-optimization.md` | Gaussian-process surrogates, acquisition, BoTorch and Ax, closed-loop experiment selection with person approval of each physical step |
| `references/black-box-sweep-loop.md` | Baseline-first parameter sweep with a tested parser, run log, resume, replicates, held-out tuning and safety rules (adapted from ARIS dse-loop) |

## Credits

Written for Biorouter. The SimPy and pymoo guides are adapted from K-Dense Scientific Agent
Skills; the black-box sweep guide is adapted from the dse-loop skill of ARIS (wanshuiyin).
See `LICENSE-UPSTREAM` and `PROVENANCE.md`.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.

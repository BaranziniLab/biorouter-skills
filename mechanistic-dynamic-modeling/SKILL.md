---
name: mechanistic-dynamic-modeling
description: "Build, run, fit and check mechanistic dynamic models of biological and epidemic systems: ODE reaction kinetics (SBML and Antimony through Tellurium and libRoadRunner), compartmental epidemic models (SIR, SEIR, age and group structure, R0 from the next-generation matrix, interventions), stochastic simulation (Gillespie, tau-leaping) and agent-based models, parameter estimation with multi-start fitting and held-out windows, structural and practical identifiability by profile likelihood, global sensitivity analysis (Sobol, Morris), simulation-based inference, and honest reporting. Use for rate constants, time courses, outbreak dynamics, extinction and replicate questions, and when a fitted parameter may not be determined by the data. Not for flux balance analysis, PK/PD concentration data, discrete-event queues or pathogen genomics."
user-invocable: true
license: Apache-2.0 AND MIT
compatibility: "Python 3.12 or later with numpy 2.5.5 and scipy 1.18.1 for the checking scripts (pinned in each script header; run with uv or python3 -I). The Tellurium helper needs Python 3.11 with Tellurium 2.2.13.1, libRoadRunner 2.10.0, Antimony 3.2.0, python-libsbml, python-libsedml and python-libcombine, installed once from PyPI. SALib, sbi, pyABC and Brian2 are named as tools a person may install; nothing here installs them."
allowed-tools: Read Write Edit Bash
metadata:
  version: "1.0.0"
  origin: "adapted"
  credit: "Adapted from Scientific Agent Skills by K-Dense Inc. (MIT)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Mechanistic dynamic modeling

Source adaptation: the Tellurium workflow, reference page and helper script are adapted from K-Dense's `tellurium` skill (MIT, K-Dense Inc.). The rest is written for Biorouter. See `PROVENANCE.md` and `LICENSE-UPSTREAM`.

A mechanistic model says how a system changes: states, the rules that move them, and the numbers in those rules. This skill takes a model from a stated question to a result a reader can trust: write the model down, simulate it with evidence the numerics converged, fit it, ask whether the data can determine its parameters, and report what it does and does not show. A smooth curve proves nothing. The checks are the product.

## Where this skill ends

| Request | Go to |
| --- | --- |
| Steady-state flux, genome-scale metabolic reconstruction, FBA, gene essentiality | `systems-biology` (constraint-based). Rate laws, time courses and kinetic constants come here. |
| Concentration-time data from a drug, NCA, exposure-response, dosing | `pharmacometrics-pkpd` when it is installed. Never a dose for a person. General ODE systems come here. |
| Queues, resources, discrete-event simulation, optimisation and Bayesian optimisation | `simulation-optimization` |
| Pathogen genomes, phylodynamics, transmission trees, surveillance typing | `epidemiological-genomics`. Dynamics of counts and compartments come here. |
| Units, symbolic algebra, error propagation | `physical-science-computing`, for the algebra around any model here |
| Generic mixed models and Bayesian regression | `statistical-modeling-bayes` |
| Applied formulation of a modelling problem (choosing between model types, MCDA) | `mathematical-modelling` when it is installed |

## Rules that come first

1. **Published model code is untrusted code.** A ModelDB archive, a benchmark repository, a supplement or a shared notebook can run programs. Unpack it into a fresh empty folder, run `scripts/preflight_untrusted.py` on it, read every file the run will execute, and show the person what each does before anything compiles or runs. Details in `references/safety-and-data.md`.
2. **Refuse a Brian2 import when untrusted preferences or code are present.** Brian2 evaluates a preferences file from the working folder and from `~/.brian` when it is imported. Run `scripts/preflight_untrusted.py FOLDER --brian2` first; on a refusal, move the settings into the script and review or remove the files.
3. **Load only serialised files this project wrote.** No `pickle`, `joblib`, `cloudpickle` or `torch.load` on a posterior, model or data file from anyone else; `yaml.safe_load`; `numpy.load(allow_pickle=False)`.
4. **pyABC runs on its single-core sampler only.** A Redis, Dask or multicore sampler needs the person's go-ahead and a loopback or authenticated server.
5. **Classify human data before loading it.** Ask whether the observations come from people. For human data read headers locally without echoing them, print aggregates (counts, summary statistics) rather than rows or metadata, and stop for anything identifiable until the person says how to proceed. Counts and de-identified tables only reach the conversation.
6. **Say the budget before a long run.** Number of simulations, step, duration, workers, wall time, memory and disk, and wait for the person above a stated threshold. Long runs stay visible and cancellable.
7. **Never clip a negative concentration, drop a failed run, interpolate over missing data, or revise a prior after seeing results without saying so.** Each is a finding, not a repair.

## Workflow

1. **Specify** the model before any code: question, states with units, rules, parameters with sources, initial and boundary conditions, conservation laws. Fill `assets/model-spec-template.md`. See `references/model-specification.md`.
2. **Simulate** with a solver that suits the problem, then show convergence: tighten tolerances and compare, run a second solver, check conservation and non-negativity. `scripts/check_ode_run.py`. See `references/simulation-and-solvers.md`. For SBML and Antimony models use Tellurium (`references/tellurium-experiments.md`, `scripts/kinetic_experiment.py`).
3. **Epidemics:** `references/compartmental-epidemics.md` and `scripts/epidemic.py` (R0 from the next-generation matrix, SIR and SEIR runs, an intervention window, the final-size check).
4. **Stochastic and agent-based:** `references/stochastic-and-agent-based.md` and `scripts/stochastic.py` (exact Gillespie, binomial tau-leaping, a small agent-based model, seeds spawned from one master seed, replicate counts).
5. **Estimate** parameters: a written problem definition, many seeded starts, separate fitting and validation windows. `references/parameter-estimation.md`.
6. **Check identifiability** before reading any estimate: `scripts/profile_likelihood.py` reports structural and practical problems and profile intervals. `references/identifiability.md`.
7. **Sensitivity:** screen with Morris, apportion with Sobol, double the sample to show the ranking holds. `scripts/sensitivity.py` and `references/global-sensitivity-analysis.md`. Use SALib where it is installed.
8. **Simulation-based inference** when the likelihood is out of reach: `references/simulation-based-inference.md`.
9. **Report** with `references/reporting.md` and `assets/report-checklist.md`.

## Scripts

All run with `python3 -I` from this folder, read invented or person-supplied JSON and CSV, write data to stdout and findings to stderr, and exit 0 (clean), 1 (a finding) or 2 (unusable input). Examples sit in `assets/examples/`. Two of them are built to raise findings and so exit 1: `profile-scaled-decay.json` (a structural identifiability failure) and `profile-biexp.json` (a practical one).

| Script | Does | Example |
| --- | --- | --- |
| `check_ode_run.py` | Three solvers, three tolerance levels, conservation, non-negativity, stiffness hint | `python3 -I scripts/check_ode_run.py assets/examples/ode-sir.json` |
| `epidemic.py` | `r0` from F and V or group contacts; `simulate` SIR or SEIR with an intervention and a final-size check | `python3 -I scripts/epidemic.py r0 assets/examples/ngm-two-groups.json` |
| `stochastic.py` | Gillespie, tau-leaping, agent-based; early-extinction share against the branching-process value | `python3 -I scripts/stochastic.py assets/examples/stochastic-seir.json --method ssa` |
| `profile_likelihood.py` | Multi-start fit, sensitivity ranks, profile intervals, held-out window | `python3 -I scripts/profile_likelihood.py assets/examples/profile-biexp.json --data assets/examples/biexp-observations.csv` |
| `sensitivity.py` | Sobol design, analysis with bootstrap intervals, Morris, self-tests with known answers | `python3 -I scripts/sensitivity.py selftest ishigami` |
| `preflight_untrusted.py` | Lists what in a folder would run code, and the Brian2 verdict | `python3 -I scripts/preflight_untrusted.py unpacked-model --brian2` |
| `kinetic_experiment.py` | Tellurium: SBML or Antimony, perturbed scenarios, SED-ML, COMBINE archive and replay (needs the Tellurium stack) | see `references/tellurium-experiments.md` |
| `check_first_order.py` | Compares a Tellurium output folder with the closed form | `python3 -I scripts/check_first_order.py out --k 0.2` |
| `test_dynamics.py` | The tests of all of the above | `python3 -I scripts/test_dynamics.py` |

The built-in models in `_dyn.py` (first-order decay, SIR, SEIR, Lotka-Volterra, Robertson) exist so the checks can be tried and tested. For the person's own model, write a short script that imports `_dyn.integrate` and the helpers, or run the model elsewhere and use the file-based paths (`sensitivity.py design` and `analyse`).

## What to hand back

A short results note with the question, the model in one paragraph, what the convergence, identifiability and sensitivity checks found (including the ones that failed), the parameters with their status (fixed, estimated and identified, estimated and not identified), the scenario results with uncertainty, the seeds and software versions, and the limits. Findings from a script are reported as findings. Do not turn "R0 is 2.8" into a forecast or a recommendation; this skill supports research on models, not decisions about people or populations.

## Limits

The scripts check numerics and bookkeeping. They cannot tell whether a model is a good description of a real system, and a fit that is identifiable is not thereby true. Parameter ranges for sensitivity analysis and priors for inference are assumptions and are reported as such. The Tellurium helper was not run in the environment where this skill was written (the stack was not installed); its changes from the upstream are small and covered by tests that need no Tellurium. Run its reference example once after installing the stack and compare with `scripts/check_first_order.py`.

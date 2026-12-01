# Tellurium kinetic experiments

Adapted from K-Dense's `tellurium` skill (MIT, K-Dense Inc.); see `PROVENANCE.md` and `LICENSE-UPSTREAM`. The helper `scripts/kinetic_experiment.py` is that skill's script with a small input gate added.

## What the helper does

For a local SBML or Antimony model and a JSON experiment it:

1. reads the model and runs the libSBML consistency checks (errors stop the run, warnings stay in the report);
2. applies each named scenario, which sets constant global parameters, to a fresh clone of the model, so no scenario inherits another's final state;
3. integrates each scenario with CVODE (stiff, uniform output) at the stated tolerances;
4. writes one CSV per scenario, the exact SBML of each scenario, a SED-ML experiment, a COMBINE archive, and `report.json`;
5. replays the archive it just wrote and compares every output value with the direct run.

The scope is deterministic concentration trajectories. Amount-only species, rate-rule models, zero-dimensional compartments, delays, stochastic counts, event-rich models and external SBML references are outside what the helper has been checked for, and the helper rejects the first three.

## Install

```bash
uv venv --python 3.11 kinetic-env
uv pip install --python kinetic-env/bin/python tellurium==2.2.13.1 libroadrunner==2.10.0 \
  antimony==3.2.0 python-libsbml==5.21.2 python-libsedml==2.0.34 python-libcombine==0.2.20
```

This is the only network step, and it installs published wheels into a project environment. Ask the person before running it. Headless runs set `MPLBACKEND=Agg`.

## Run the reference example

`assets/first-order.ant` is the closed reaction A to B in a constant 1-litre compartment with A = 1 and B = 0 mol/L and k = 0.2 per second. `assets/experiment.json` runs the baseline and k = 0.4 per second from 0 to 10 seconds.

```bash
MPLBACKEND=Agg kinetic-env/bin/python scripts/kinetic_experiment.py \
  --model assets/first-order.ant --format antimony --experiment assets/experiment.json \
  --output kinetic-reference
python3 -I scripts/check_first_order.py kinetic-reference --k 0.2 --k-scenario double_k=0.4 --a0 1
```

Output folders must be new. The second command compares the CSVs with the closed form `A(t) = exp(-k t)`, `B(t) = 1 - A(t)`, computed without Tellurium. The upstream reports agreement within 2e-8 on its test stack; run it on yours and keep the output of the check.

## Experiment JSON

Exactly these keys, and a repeated key is an error:

| Key | Meaning |
| --- | --- |
| `end_time` | positive end of integration in the model's time unit; start is zero |
| `points` | samples including both endpoints, an integer of at least 2 |
| `relative_tolerance` | positive CVODE relative tolerance |
| `absolute_tolerance` | positive scalar adjustment factor for state tolerances (see below) |
| `species` | non-empty list of unique SBML species ids, reported as concentrations |
| `scenarios` | named mappings of constant global parameter ids to numbers; must include `baseline: {}` |

A scenario may change only a constant global parameter with no initial assignment, because setting a number there would not necessarily implement the change asked for. Changes to initial values, volumes, assignment rules or time-varying inputs are model edits and need their own checks.

## Things the numbers can hide

- **The absolute tolerance is a factor, not a bound.** The upstream reports, from its reading of the RoadRunner 2.10.0 source, that the scalar `absolute_tolerance` scales the tolerance vector over state amounts (a species at zero uses its compartment size). It is not a fixed concentration error. The report records the initial vector. For states on very different scales, an explicit tolerance vector workflow is needed beyond this helper.
- **Rate-rule models are rejected** because, the upstream reports, in 2.10.0 the tolerance vector and the state vector can order rate-rule variables and species differently, so a tolerance can land on the wrong state, and a replay would reproduce the same defect.
- **Replay proves reproducibility, not truth.** A zero replay difference says the archive represents the experiment that was run. It does not say the model is right, the parameters were measured, the solver agrees with another simulator, or the parameters are identifiable.
- **Check tolerance sensitivity.** Repeat a case that matters at stricter tolerances and compare the quantities you will report.
- **Conserved totals depend on the system.** A closed constant-volume A to B model conserves volume times (A + B). In an open or variable-volume model the concentration sum is not conserved, so choose invariants from the stoichiometry.

## What to deliver

The archive, `report.json` (versions, checksums, parameters, units, validation findings, minimum concentrations, replay differences), the source model, the experiment file and the CSVs, with the exact package versions. Warnings stay in the report.

## Primary documentation

- Tellurium: https://tellurium.readthedocs.io/en/latest/tellurium_methods.html
- Antimony: https://tellurium.readthedocs.io/en/latest/antimony.html
- SED-ML Level 1 Version 3 specification: https://sed-ml.org/documents/sed-ml-L1V3.pdf
- RoadRunner CVODE integrator source (release 2.10.0): https://github.com/sys-bio/roadrunner/blob/v2.10.0/source/CVODEIntegrator.cpp

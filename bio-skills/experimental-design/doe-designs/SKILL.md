---
name: experimental-design-doe-designs
description: Builds the design matrix and the allocation schedule for a planned experiment, in real units, with seeds that nobody has to guess. Covers full and two-level factorials, fractional factorials and Plackett-Burman screens, central composite and Box-Behnken response surfaces, Latin hypercubes for computer experiments, and simple, permuted-block, stratified and cluster allocation, plus the mistakes that make a design uninterpretable (pseudoreplication, confounded run order, aliasing, optimising without curvature). Ships two Python scripts on a hash-locked pydoe environment that write new files only and never print schedule rows. Use when choosing among designs, screening many factors, optimising a response, laying out plates or batches, or randomising units or clusters to arms. Sample size: power-analysis. Omics batches: batch-design.
license: Apache-2.0 AND MIT
tool_type: python
primary_tool: pydoe
user-invocable: false
metadata:
  version: "1.3.0"
  origin: "adapted"
  credit: "Adapted from Scientific Agent Skills by K-Dense Inc. (MIT)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# DOE designs and allocation schedules

**"How should I set up this experiment?"** -> Name the question, the unit that is randomised and the response first. Pick the design from the table. Generate the matrix or schedule with the scripts, keep the seed file away from the people who run the experiment, and match the analysis to the design afterwards.

This component generates layouts. It does not size a study (use `power-analysis`), correct batches after the fact (differential expression), or run anything on people. Randomisation for a real clinical trial belongs in the trial's validated randomisation system with allocation concealment; the scripts here are for planning and for laboratory and computational work.

## Stop first: biosafety and dual use

If the factors or conditions involve a pathogen, toxin, select agent, enhanced transmissibility or virulence, a protein or sequence design that could add function to a harmful agent, or a synthesis order, do not build a design here. Route the request to `biosecurity-dual-use-screening` and stop until that skill has been used and the biosafety office has answered. A design matrix that varies conditions for such work is itself part of the work.

## Pick the design

| Question | Design | Function | Watch for |
|---|---|---|---|
| A few fixed conditions, units independent | Completely randomised or randomised block | `simple_randomization`, `block_randomization` | Small n makes simple allocation lopsided |
| All main effects and interactions of 2 to 5 factors | Two-level full factorial, 2^k | `two_level_factorial` | Run count doubles with each factor |
| Levels that are not two, or categorical | Full factorial on named levels | `full_factorial` | Run count is the product of level counts |
| Screen 5 or more factors cheaply | Fractional factorial or Plackett-Burman | `fractional_factorial`, `plackett_burman` | Aliasing: a main effect can be confounded with an interaction |
| Find the optimum, curvature matters | Central composite or Box-Behnken | `central_composite`, `box_behnken` | Circumscribed axial points leave the stated range; one centre run gives no pure error |
| Explore a simulation or model over a continuous space | Latin hypercube | `latin_hypercube` | Space-filling, not an effects design |
| Groups are treated, not individuals | Cluster randomisation | `cluster_randomization` | Analyse with the clustering; members are not independent |
| Balance a known prognostic factor | Stratified permuted blocks | `stratified_block_randomization` | Balance is exact only in complete blocks |

Deeper guidance: `references/factorial_and_doe.md` (resolution, aliasing, response surfaces), `references/randomization_and_blocking.md` (randomisation, blinding, plate layout), `references/design_types.md` (crossover, split-plot, Latin square, nested, pseudoreplication), `references/sequential_and_adaptive.md` (interim looks and alpha spending).

## Set up the environment

The scripts need numpy, pandas and pydoe 1.5.0. Install from the hash-locked file so that nothing but the pinned wheels can arrive:

```bash
python3 -m venv .venv-design
.venv-design/bin/python -m pip install --require-hashes -r requirements.txt
```

On Windows the interpreter is `.venv-design\Scripts\python.exe`. Record `python`, `numpy`, `pandas` and `pydoe` versions with every schedule (the scripts write them to the sidecar file); a seed alone does not promise the same output after a package upgrade.

pydoe also ships a regression-matrix helper that evaluates strings with `eval`. Never call it, never import `pydoe.utils`, and never hand a design string from a person, a model or a file to anything but the wrappers here. The wrappers check the fractional-factorial generator (letters and spaces only) before pydoe sees it, and `tests/test_doe_scripts.py` fails if the scripts import the helper or call `eval`.

## Generate a layout

Seeds are drawn with `secrets.randbits(64)` unless you pass one, and the seed used is kept in the result's `attrs` and in the sidecar file. A seed typed into a script, a prompt or a chat is a seed the enrolling staff can read.

```bash
# Allocation schedule from a JSON spec; writes sched.csv and sched.csv.meta.json (seed, versions), prints counts only
python3 -I scripts/randomization.py make --spec spec.json --out sched.csv

# DOE matrix in real units with a randomised run order
python3 -I scripts/doe_designs.py make --spec design.json --out runs.csv

# Both scripts: a demo on invented factors, counts only
python3 -I scripts/doe_designs.py demo
python3 -I scripts/randomization.py demo
```

Spec examples:

```json
{"method": "block", "n": 60, "arms": ["treatment", "control"], "ratio": [1, 1], "block_size": 6}
{"kind": "fractional_factorial", "factors": {"A": [-1, 1], "B": [-1, 1], "C": [-1, 1], "D": [-1, 1]}, "generator": "a b c abc"}
```

Rules the scripts enforce, and that you keep when you edit them:

- Output files are created new, owner-only, and never overwritten. Choose a fresh name per version of a plan.
- No schedule row, run order or seed is printed. The command prints how many rows were written and where.
- Do not paste a schedule into a chat or a log. Send the person who runs the work only the rows they need, in the order they run them.
- The seed sidecar is part of the allocation. Store it where the people who recruit, treat or measure cannot read it.

In Python, import the functions from `scripts/` and call them directly; every function returns a DataFrame whose `attrs["seed"]` is the seed used.

## Before the design is final

1. Check each factor's real minimum and maximum in the output. Circumscribed central composite designs exceed the stated range; if the range is a physical limit, use `face="inscribed"` or `"faced"` and recheck. Do not clip rows.
2. Count centre or replicate runs that estimate pure error; the default of one centre run estimates none.
3. Read the alias structure of any fractional design before saying a factor has no effect.
4. The wrappers shuffle globally. For split plots, plates or a design run in separate batches, keep block labels and randomise only inside the permitted structure.
5. Get n from `power-analysis`, and match the analysis model to the blocks, strata, clusters and nesting.
6. For a computational campaign rather than a laboratory design, use `ml-experiment-campaign`; for how fragile the final estimate is, `robustness-and-sensitivity-analysis`.

## Mistakes that cannot be repaired in analysis

Pseudoreplication (cells are not mice); treatment confounded with day, plate, operator or position; convenience assignment instead of a seeded schedule; no concurrent control; batch aligned with condition; all controls on a plate edge; ignored aliasing; a two-level design used to chase an interior optimum.

## Sources

Adapted from K-Dense Inc., Scientific Agent Skills, `skills/experimental-design` at c21d13b3 (MIT; Timothy Kassis is the commit author of the folder). pydoe 1.5.0 (BSD-3-Clause) is a dependency installed by the user, not shipped here. See `LICENSE-UPSTREAM` and `PROVENANCE.md`.

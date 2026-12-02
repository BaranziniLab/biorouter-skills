<!-- Added in 1.1.0 (story and structure track). Adapted in part from yuan1z0825/nature-skills (Apache-2.0) and ai4s-research/ai4s-skills (MIT); see LICENSE-UPSTREAM. -->
# Methods, tool and benchmark papers

Use this for a paper whose contribution is a procedure, model, software or benchmark. The
evidence rules in SKILL.md still apply: no number, version, baseline setting or comparison
appears that the person has not verified.

## Abstract shapes

Pick one and fill it from the claim registry.

1. **Problem, gap, method, result, implication.** Best when the gap is the story.
2. **Task, approach, evidence, boundary.** Best for tools: name what it is for, what it did
   against which baselines, and where it stops working.
3. **Observation-driven.** Start from a finding that motivated the design, then the method and
   the confirmation.

Include at least one quantitative or comparative result with its uncertainty. The last sentence
states a boundary, not a promise.

## Plan the method section from the pipeline figure

Draw (or have the person supply) the pipeline figure first. Then give each module one
subsection with the same three parts:

- **Motivation:** the obstacle this module answers (link back to the skeleton).
- **Design:** what it does, with inputs, outputs, parameters and defaults as actually used.
- **Advantage:** why it helps, with the claim ID of the result that shows it. If no result
  shows it, delete the advantage sentence.

Methods say what was done. Software versions, seeds, hardware and data splits come from the
run record, never from memory.

## Experiments and ablation package

- State the question each experiment answers ("To test whether the calibration step matters,
  we removed it").
- Fair baselines: same data, same preprocessing, same tuning budget. Say how each baseline was
  tuned and by whom. A baseline run with default settings against a tuned method is reported
  as such.
- Ablation: remove or replace one component at a time and report all outcomes, including the
  ones that did not move.
- Report variability across seeds, folds or resamples, not a single best run.
- Name the failure region: inputs where the method is worse than the baseline.

## Benchmark tables

- Best value in each column marked with bold plus a symbol or a note, never colour alone.
- Units, denominators, split name and number of runs in the caption.
- Report significance only for comparisons that were planned. A table with bold on every row
  that "wins" by a margin inside the run-to-run spread overstates the result.
- If numbers come from simulated, placeholder or illustrative runs, the caption says so, and
  no bold or "outperforms" wording is used.

## Related work positioning

Position against the closest methods first, by the assumptions they make and the limits they
state, in the authors' own words. Say where each prior method is better. Do not rank prior work
by omission.

## Limitations: scope versus defect

Triage each limitation:

- **Scope limit:** the method is not designed for this regime (state it, no apology).
- **Defect:** the method is designed for this regime and fails there (state it with the
  evidence, and say whether it blocks the central claim).

Keep both in the main text when they change how the result should be read.

## Statistical-methods papers

For a simulation-based comparison of statistical methods, plan the study with the ADEMP
structure (aims, data-generating mechanisms, estimands, methods, performance measures), after
Morris, White and Crowther, "Using simulation studies to evaluate statistical methods", Statistics
in Medicine 2019. Report Monte Carlo error alongside every performance measure.

## Handoffs

Figures for the pipeline and results: `figure-plan.md`, then the python-visualization or
ggplot-visualization skill to draw, and figure-qa to check. LaTeX build: `build-gate.md`.

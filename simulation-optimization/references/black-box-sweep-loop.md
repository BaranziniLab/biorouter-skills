# Black-box sweep loop

> Adapted from the `dse-loop` skill of ARIS (Auto-claude-code-research-in-sleep) by
> wanshuiyin, MIT licence, at commit da5ccc2a. See `LICENSE-UPSTREAM` and `PROVENANCE.md`.
> The procedure was rewritten for Biorouter: the hardware-design framing and agent-tool
> frontmatter were removed, the safety rules, constants, phases, log, state, stop rules and
> report were kept in outline and reworded, and replicates, held-out tuning, a noise-aware
> improvement rule and a tested parser were added.

Tune the settings of a program you can run but cannot write down as a formula: a simulation,
an analysis pipeline, a compiler or solver option set, an assay-analysis script, a
bioinformatics tool with knobs. The loop runs a baseline first, tries settings one design at
a time, logs every run, resumes after an interruption, and checks the winner on data the
search never saw.

Use it when each run is seconds to hours, the parameter space is small enough to grid or
sweep coordinate by coordinate (a few parameters, a few values each), and you want a trail a
reviewer can read. For many parameters or runs that cost days, use `bayesian-optimization.md`.
For problems with structure a solver can use, use `mathematical-programming.md`.

A sweep that decides which inputs matter is `global-sensitivity-analysis.md`.

Do not wrap this loop in a scheduler or a repeat command. It already loops internally until a
stop rule fires, and a second timer only duplicates it.

## Safety rules, read first

The loop runs a program many times without asking each time, so the limits are set once, up
front, and are not negotiable inside the loop. **Never:**

- run anything with elevated privileges;
- delete anything recursively, or delete any file you did not create in this sweep;
- overwrite a source or data file you have not read, or edit the program under test while it
  is being tuned (change settings through arguments, a config file the sweep owns, or an
  environment variable);
- push, reset, force or otherwise rewrite version control;
- stop a process you did not start;
- send data outside the machine, or run the program on data the person did not name.

If a step needs any of these, stop and report. The person approves the **run plan once**:
the exact command, the parameters and values, the metric and how it is read, the budget,
and where outputs go. Within that plan the loop runs without asking at each iteration;
anything outside the plan (a new parameter, a larger range, a new input file) is a new
approval.

## Constants (set them in the plan)

| Constant | Default | Meaning |
| --- | --- | --- |
| wall-clock limit | 2 hours | Stop starting new designs after this. Check before each design. |
| maximum designs | 30 | Hard cap on distinct parameter settings tried (not counting replicates). |
| patience | 8 | Stop if this many consecutive designs bring no improvement. |
| objective | minimize | `minimize` or `maximize` the metric. |
| minimum improvement | 0 | A new best must beat the old by more than this (set from the noise, see below). |
| replicates | 3 | Seeds per design. Use more if the program is noisy. |
| per-run time limit | 60 s | A run past this is killed and logged as a timeout. |

## Phase 0: parse the task and prepare

1. **Write the plan.** Record the program and its command line, the parameters with their
   candidate values, the metric and how to read it from the output, hard constraints
   (a run that breaks one is never a "best"), the budget, and the success criterion that
   would end the search early.
2. **Infer missing ranges from the code, and show them.** If the person names parameters but
   not values, read the program or its config to find defaults, types and any documented
   limits, then propose values with the reasoning in a table the person can review.
   Start with three to five values per parameter, and write the table to the working
   folder (`inferred_params.md`) before running anything.

   | Kind of parameter | Starting values |
   | --- | --- |
   | Sizes and counts that double (cache, buffer, batch, k-mer) | Powers of 2 around the default |
   | Small integers (threads, passes) | The default and one or two steps either side, up to the machine limit |
   | Thresholds and rates that span orders of magnitude | Five values on a log scale around the default |
   | Time limits and depths | Geometric steps (10, 30, 60, 120, 300) |
   | Flags and enumerations | Every option the program documents |

   If the best value ends on the edge of its list, extend the list by one step in that
   direction, log the extension, and tell the person; do not extend silently without a
   record.
3. **Create the working folder** (`sweep_out/` by default) holding:
   - `sweep_log.csv`: one row per run (design, phase, split, seed, parameters, status,
     metric, feasibility, seconds);
   - `outputs/`: the full raw output of every run, named by run id;
   - `summary.json` and `REPORT.md`: the result;
   - `inferred_params.md` if ranges were inferred.
4. **Write a parser and test it before using it.** Extract the metric with a script or a
   pattern, never by eye. Test it on text you wrote by hand with known answers, and on text
   with **no** metric, which must fail rather than return a number. Then test it on the real
   baseline output. A parser that returns a number for garbage will report improvements that
   are not there.
5. **Run the baseline first**, with the same seeds and splits the search will use, and record
   it. Everything is compared with it. If the baseline fails or is infeasible, fix the
   program, the parser or the baseline before searching.

## Phase 1: survey

Pick a handful of well-spread designs (a coarse grid or a Latin hypercube) and run them to
see which parameters move the metric. Rank parameters by how much the metric changes, and
spend the rest of the budget on the ones that matter. If more than a few parameters are in
play, screen first with `global-sensitivity-analysis.md`.

## Phase 2: directed search

Choose the approach that fits the space:

| Space | Approach |
| --- | --- |
| Up to three parameters | Finer grid around the best region from the survey |
| More than three parameters | Coordinate descent: vary one parameter over its values holding the others at the current best, then the next, and repeat until a full pass finds no gain |
| Categorical or yes/no | Enumerate the promising combinations |
| Continuous | Bisection or golden-section between the best neighbours |
| Two or more metrics | Keep the non-dominated set and explore along it; see `pymoo.md` for the decision step |

For each design: pick it from what the log shows (never one already logged), run every
replicate, parse, log, update the best, and check the stop rules. A design is "failed" if any
of its replicates crashes, times out, cannot be parsed or breaks a constraint, and a failed
design is never the best however good its remaining numbers look.

**Noise-aware improvement.** Take the mean over replicates as the design's value. Measure the
spread of the baseline across its seeds. Set the minimum improvement near that spread, so a
design that beats the best by less than noise does not reset patience or become the new best.

## Phase 3: refine

If the search converged and budget remains: try one step either side of the best on each
parameter; check which parameters can be relaxed with no loss (cheaper, simpler settings);
and look at designs that nearly break a constraint.

## Phase 4: check on held-out data, then report

Tuning picks the settings that did best on the data it saw, which flatters them. So the
search uses **tuning splits** (inputs, datasets, seeds, or simulated scenarios) and, after it
stops, the baseline and the best design are rerun on **held-out splits** the search never
touched. Report both. A gain that shrinks or vanishes on held-out data is overfitting to the
tuning splits, and the honest result is the held-out one.

`REPORT.md` contains: the task and dates; the objective and direction; baseline and best
with replicate means and spread, on tuning and held-out splits; the best configuration beside
the baseline; the trajectory (every design with its mean, in order, best marked); a
sensitivity note per parameter; the Pareto set if there were two metrics; the stopping reason;
and recommendations including what to try next. Plot convergence (best so far against design
number) when a plotting library is available.

## Resume

Everything the loop needs to resume is in the log. On restart it reads `sweep_log.csv`,
treats any (parameters, split, seed) already there as done, and carries on, so an interrupted
run or a closed session loses nothing and never repeats a logged run. If you also keep a
separate state file, treat the log as the authority when they disagree.

## Key rules

- **Log every run**, including crashes, timeouts and constraint violations. The log is the
  record.
- **Never repeat an identical configuration.** Check the log first.
- **Respect the wall clock.** Check elapsed time before starting each design; if the next
  one would run past it, stop and report.
- **Parse metrics with code**, never by reading logs.
- **Keep raw outputs** of every run.
- **A constraint violation is never an improvement.**
- **A crash is data.** Log the error and continue. If the same crash recurs for three
  different designs in a row, suspect the harness (the command, the parser, the
  environment), not the parameters: stop and report instead of burning the budget.
- **If you replace a broken parser or run script, re-validate comparability before resuming.**
  Re-parse one completed run's saved output with the new parser and confirm it reproduces
  that row of the log. If it does not, fix the parser, or re-parse and flag every affected
  row. Never mix two parsing rules in one log.
- **Stay inside the plan.** New parameters, wider ranges, new data or a different program are
  a new plan and a new approval.

## The script

`scripts/sweep_loop.py` implements the core of this procedure (not the survey phase) for a command-line program, from a JSON
config: a tested parser, the baseline first, coordinate descent over small lists, replicates,
the log and resume, a noise-aware improvement rule, the three-crash stop, and the held-out
check. It runs the program from an argument list without a shell, with a time limit, and
refuses argument values with characters outside letters, digits, `_`, `.`, `+` and `-`. It
deletes nothing. Standard library only.

```bash
python3 -I scripts/sweep_loop.py selftest         # toy program, crash handling, resume, held-out
python3 -I scripts/sweep_loop.py run config.json  # your sweep
```

A config for a program that prints `metric=<number>` looks like this (placeholders in
braces are filled from the parameters, the seed and the split):

```json
{
  "name": "my-sweep",
  "command": ["python3", "-I", "analysis.py", "--threshold", "{threshold}", "--window", "{window}",
              "--seed", "{seed}", "--data", "{split}"],
  "metric_regex": "^metric=(-?[0-9.eE+-]+)$",
  "parser_samples": [{"text": "metric=0.82", "expect": 0.82}],
  "objective": "maximize",
  "parameters": {"threshold": [0.01, 0.05, 0.1], "window": [5, 10, 20]},
  "baseline": {"threshold": 0.05, "window": 10},
  "seeds": [11, 12, 13],
  "tune_splits": ["cohort_a", "cohort_b"],
  "heldout_splits": ["cohort_c"],
  "timeout_s": 600, "max_designs": 25, "patience": 6, "min_delta": 0.005,
  "wall_clock_s": 7200, "workdir": "sweep_out"
}
```

Splits are names substituted into the command (a data file stem, a scenario id). The script
does not read your data; the program does.

## Worked uses in research

| Problem | Parameters | Metric |
| --- | --- | --- |
| Variant caller or aligner settings on a truth set | Quality thresholds, window sizes, seed lengths | F1 on tuning samples, checked on held-out samples |
| Segmentation or peak-calling pipeline | Smoothing, threshold, minimum size | Dice or recall at fixed precision on held-out images or runs |
| Simulation of a clinic or core facility | Staffing, batch size, scheduling rule | Mean waiting time over replicates (see `simpy.md`) |
| Solver or compiler options for a job that runs nightly | Presolve, threads, heuristics, optimisation level | Wall-clock time at the same objective value |
| Model training knobs | Learning rate, regularisation, window | Validation metric, checked on a separate test set |

## Scope

Adapted procedure and wording are Biorouter's; the structure of the loop (safety rules,
constants, phases, log, stop rules, recovery and report) follows the upstream skill named at
the top. Nothing is run by the skill itself; the person approves the plan.

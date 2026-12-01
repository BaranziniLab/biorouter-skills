<!-- Adapted for Biorouter from two sources, both MIT, read at their pinned commits.
     (1) statsclaw/statsclaw, skills/simulation-study/SKILL.md at 3de2edfdb763a6549701d04ed7f97c1df0ea8822;
         Copyright (c) 2026 Tianzhu Qin and Yiqing Xu; sole author of the file Tianzhu Qin.
     (2) Data-Wise/claude-plugins, statistical-research/skills/implementation/simulation-architect/SKILL.md at
         f0c8935b994f0ee2cb7be385a838d17b28a55337; Copyright (c) 2025 Data-Wise; commit author Davood Tofighi.
     Licence texts are in LICENSE-UPSTREAM at the skill root. Changes: rewritten in Biorouter's words around the ADEMP
     reporting structure of Morris, White and Crowther (2019); the StatsClaw agent pipeline and trigger phrases were not
     taken; the Data-Wise errors in its replication table, MCSE formulas and seeding were corrected (listed below);
     the code is new and runs on invented data. -->

# Simulation studies in the ADEMP layout

A simulation study answers "how does this method behave when the truth is known?". It earns trust
the way an experiment does: a plan written before the run, a design that can show the method failing,
numbers that carry their own uncertainty, and a record that lets someone repeat it. The structure is
ADEMP from Morris, White and Crowther (2019), *Using simulation studies to evaluate statistical methods*,
Statistics in Medicine 38:2074-2102.

`scripts/ademp_simulation.py` is a complete small study (OLS slope with a model-based and a robust
standard error, three error structures, two sample sizes) on invented data. Run it, read its table,
then adapt it. For power calculations of designs rather than methods, see `references/statistical-power.md`
(and `experimental-design` for omics count data, whose power rests on dispersion and depth, not on a normal
approximation).

## The five parts

| Part | The question | Write down before running |
| --- | --- | --- |
| **A**ims | What decision will the results inform? | One or two questions, each answerable by a table or figure |
| **D**ata-generating mechanisms | How are the datasets made? | Every parameter, distribution, sample size and the reason for each scenario; a null scenario; a scenario where the method's assumption fails |
| **E**stimands | What is each method trying to estimate? | The target as a number under the mechanism, on its scale (a conditional odds ratio is not a marginal one) |
| **M**ethods | What is compared? | Each method as an algorithm and software version, a benchmark that should do well, and what counts as a failure to fit |
| **P**erformance measures | How is "good" judged? | The measures below, the number of replications chosen for a target precision, and how failures are counted |

Write this as a short protocol first and keep it with the code. Report every scenario you planned, including
the ones where the method does badly; picking scenarios afterwards to flatter a method is the main way
simulation studies mislead.

## Design advice that earns its keep

1. **Include a null.** A true effect of zero is the only scenario that shows the type I error rate.
2. **Include misspecification** you care about (skewed errors, unequal variances, clustering, an omitted
   confounder), since a method that wins only when its assumptions hold has not been tested.
3. **Vary what drives difficulty** (sample size, effect size, correlation, sparsity), and keep the grid small
   enough that every cell gets enough replications. Use a factorial grid for a few factors; use a few designed
   scenarios when factors are many.
4. **Write the data-generating code from a written specification, not from the estimator's code.** If the same
   person reads the estimator and writes the generator, a misunderstanding of the model appears on both sides
   and the study passes. When two agents or two people are available, give the generator specification to one and
   the estimator to the other (the idea of independent pipelines in StatsClaw's simulation workflow).
5. **Check the generator itself**: simulate a very large sample and confirm that known quantities (means, the
   estimand, correlations) come out as designed.
6. **Check the method against a known answer** before the big run: with a very large n and no noise, it should
   recover the truth.
7. **Watch the time**: estimate the total cost from a pilot of 20 replications and say so when a grid will run
   for more than about an hour.

## Performance measures and their Monte Carlo standard errors

Each measure is itself an estimate from B replications and must be reported with its Monte Carlo standard
error (MCSE). With `theta_hat_i` the estimate in replication i, `theta` the truth, `se_i` the reported standard
error, and `err_i = theta_hat_i - theta`:

| Measure | Estimate | MCSE |
| --- | --- | --- |
| Bias | mean of `err_i` | `sd(theta_hat) / sqrt(B)` |
| Empirical SE | `sd(theta_hat)` | `empSE / sqrt(2 (B - 1))` (normal approximation) |
| Mean model SE | `sqrt(mean(se_i^2))` | `sqrt( var(se_i^2) / (4 B modSE^2) )` |
| Coverage of a 95% interval | share of intervals containing `theta` | `sqrt(p (1 - p) / B)` |
| Rejection rate (type I error or power) | share of tests rejecting | `sqrt(p (1 - p) / B)` |
| Mean squared error | mean of `err_i^2` | `sqrt( sum((err_i^2 - MSE)^2) / (B (B - 1)) )` |

The ratio of the mean model SE to the empirical SE tells you whether the method's own uncertainty is honest.
Use the script's `summarize()` as the reference implementation of these formulas.

### How many replications

Choose B from the precision you need, not from habit. For a proportion near `p`, `B = p (1 - p) / MCSE^2`:

| Target MCSE of a coverage near 0.95 | Replications |
| --- | --- |
| 0.010 | 475 |
| 0.005 | 1,900 |
| 0.0025 | 7,600 |
| 0.001 | 47,500 |

`python3 -I scripts/ademp_simulation.py --reps-needed 0.95 0.005` prints the row you want. For a continuous
measure, `B = (sd / target MCSE)^2`, from a pilot. Judge a coverage or type I error result against the nominal
value plus or minus about two MCSEs, never against a fixed band such as 0.93 to 0.97 that was chosen without
reference to B: with 100 replications the MCSE of coverage is 0.022, so 0.93 and 0.97 are both within noise of
0.95; with 10,000 it is 0.002, and 0.94 is a real shortfall.

## Seeding: a stream per replication, fixed before the work starts

- **One master seed, spawned.** In Python, `np.random.SeedSequence(master).spawn(n_scenarios)`, then
  `.spawn(B)` from each scenario's child; give each replication its own generator
  (`np.random.default_rng(child)`). The script does this and a test checks that the whole table is identical
  for one and for two worker processes.
- **In R**, `RNGkind("L'Ecuyer-CMRG")`, then build the list of streams in advance with `nextRNGStream()` and
  assign the stream at the start of each replication, so the results do not depend on the number of cores.
  `scripts/seeding_demo.R` runs and checks this. (`future.apply` and `furrr` do the same with
  `future.seed = TRUE` and `furrr_options(seed = TRUE)`.)
- **Never** use `seed + i` for replication i or `master + scenario * B + i` for scenario and replication:
  adjacent integer seeds are not guaranteed to be independent for every generator, and two studies with nearby
  master seeds then share replications. **Never** call `set.seed()` once before a parallel loop and assume the
  workers inherit independent streams; they do not, and the table changes with the core count.
- Record the master seed, the package versions (`sessionInfo()` or `pip freeze`), and the hardware, in the
  output file next to the results.

## Failures, convergence and honest reporting

- A replication where the method fails to run, does not converge or returns no standard error is a result.
  Count failures per method and scenario and show the count in the table; do not silently drop them or redraw
  until the method works. Say how performance would look under a reasonable rule for failures (counted as
  rejecting, or imputed with the null) when the rate is not trivial.
- Report all scenarios and all methods you planned, including the ones where your method loses.
- Do not relax an acceptance criterion after seeing the results. Set the criteria in the protocol.
- Save the full per-replication results, not only the summary, so that new measures can be computed later.
- Checkpoint long runs per scenario, and write the seed and the scenario with each checkpoint.

## Presenting the results

A table of the measures with MCSEs for the main scenarios, plus figures that make comparisons visible: a
nested loop plot or a faceted plot of bias, coverage and the SE ratio against n and the other drivers, with
MCSE bands, a log scale for MSE or the relative measures when they span orders of magnitude, and methods
side by side. Give the DGM in a table so a reader can rebuild it. A short results sentence quotes numbers:
"Coverage of the 95% interval was <p> (MCSE <m>) for the classical standard error and <p2> (MCSE <m2>) for the
robust one at n = <n> under heteroskedastic errors."

## What was corrected from the sources

Items found in the Data-Wise simulation-architect text and the StatsClaw skill that would have misled:

1. **The replication table was off by a factor of two.** It listed the MCSE of a 95% coverage as about
   1.4% for 1,000 replications, 1.0% for 2,000, 0.4% for 10,000 and 0.2% for 50,000. The formula gives
   0.69%, 0.49%, 0.22% and 0.10%. (The same source's other line, 0.007 at 1,000, was right.)
2. **The MCSE of a root mean squared error was written `rmse / sqrt(2 B)`.** That is not a derived
   formula; report the MCSE of the MSE as in the table above, and of the RMSE by the delta method
   (`MCSE(MSE) / (2 RMSE)`) if needed.
3. **Seeding.** The template set a seed once and then ran scenarios in a `foreach` loop on workers, which does
   not give reproducible or independent streams. StatsClaw's per-scenario rule, `master + (scenario - 1) * R +
   replication`, made adjacent integer seeds and let two masters overlap. Both are replaced by the spawned
   streams above.
4. **Fixed acceptance bands** (coverage in 0.93 to 0.97 whatever B) are replaced by nominal value plus or minus about
   two MCSEs.
5. **Intervals used 1.96 for every n.** A method whose interval is built on a t distribution should be judged
   with the matching interval; the script uses t quantiles with the residual degrees of freedom.
6. **"Coverage exactly at nominal is suspicious"** is not a defect to chase. Nominal coverage is what a
   correct method gives, up to an MCSE. What to check instead is whether the scenarios could have shown a
   failure, which is what the null and the misspecified scenarios are for.
7. **The recommended replication minima** (for example 1,000 for coverage) depend on the precision wanted and
   are replaced by the MCSE-driven rule.

## References

- Morris TP, White IR, Crowther MJ (2019). Using simulation studies to evaluate statistical methods.
  Statistics in Medicine 38:2074-2102. https://doi.org/10.1002/sim.8086
- Burton A, Altman DG, Royston P, Holder RL (2006). The design of simulation studies in medical statistics.
  Statistics in Medicine 25:4279-4292.
- L'Ecuyer P, Simard R, Chen EJ, Kelton WD (2002). An object-oriented random-number package with many long
  streams and substreams. Operations Research 50:1073-1075.
- NumPy documentation, `SeedSequence.spawn` and parallel random number generation.

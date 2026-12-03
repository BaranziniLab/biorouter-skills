# Replicating a published estimate

Use this when the question is "can I get the paper's number?" and the package, if one exists, is not yours: a published hazard ratio, a regression coefficient, a prevalence, a pooled estimate. It is written for method and data you may or may not have. The aim is an honest verdict, not agreement.

This is original guidance for Biorouter. It borrows only the general idea of staging a replication and of freezing the target before running; no text is copied from a replication project.

Data stay where their approval says. Run everything locally and under the rerun rules in `rerun-step.md`. If the data are patient-level or restricted, nothing from them is pasted into a chat, a prompt or a public place, and you work from aggregates and code. This is a research check, not clinical advice: a replicated estimate says the computation holds, not that a treatment works.

## 1. Target ledger (before anything runs)

Write it down and do not edit it afterwards. One row per target number:

| Field | Content |
|---|---|
| `target_id` | `T1`, `T2`, ... |
| `claim` | the sentence, quoted, with the table, figure or page |
| `quantity` | what it is: a hazard ratio, an odds ratio, a mean difference, a proportion, N |
| `scale` | as printed: ratio or log ratio, percent or proportion, per-unit or per-SD |
| `value`, `interval` | as printed, with the printed decimals and the interval's level |
| `population`, `model`, `adjustment` | as the methods text states them |
| `tolerance` | the difference you will accept, and why (see section 5) |
| `data` | the dataset, version and access route; what you do not have |

If the paper gives no interval, say so and choose the tolerance from the printed precision.

## 2. Methods text over code

Read the methods section and the supplement first and write what they say. Then read any released code. Where they disagree, the paper states the method and the code shows what was run: record both, and report the disagreement as a finding. A replication that follows the code and ignores the text proves the code runs; one that follows the text asks whether the method is described well enough to repeat. Do both when both exist, and label which one a result belongs to.

Record every choice the text leaves open (the handling of ties, the reference level, the time origin, the covariate coding, the software and its version) as an assumption, and keep a short list of the ones that could move the result.

## 3. Exclusion by exclusion N reconstruction

Rebuild the analysis sample step by step from the flow the paper gives (a flow diagram, a methods list, a supplement table):

| Step | Rule as stated | N the paper reports | N you get | Gap |
|---|---|---|---|---|

Start at the source population and apply each exclusion in the paper's order, logging the count before and after (the run log's `counts`). Stop at the first step whose N differs and diagnose it before going on: a different date window, an inclusive versus exclusive cut, a definition that changed between data releases, a deduplication rule. A final N that matches by accident, with different steps on the way, does not count as matching. Report where the first gap opens and how large it is.

## 4. Run the estimate

Fit the model the methods describe, on the reconstructed sample, with the stated adjustment. Keep the fitted object and the exact call. Then compute the quantities the paper prints from the raw fit, not from a rounded copy.

Diagnostics that explain most disagreements:

- **Hazard ratio versus log hazard ratio.** Software prints the coefficient (log scale); papers print its exponential. Check that you compare like with like, and that an interval is exponentiated end by end, not by adding and subtracting on the ratio scale.
- **Clustering and the variance estimator.** The same coefficients with robust, clustered or model-based standard errors give different intervals. Find the clustering unit the methods name (patient, site, family) and try the others to see which one the printed interval implies.
- **Reference level and coding.** A factor's baseline, a per-unit versus per-SD scale, a centred variable, a spline's knots.
- **Ties and time origin** in survival models; the censoring rule; the follow-up window.
- **Weights, imputation and sample restriction** the text mentions in one sentence.
- **Software and version.** A default that changed between versions (a package's handling of ties, of missing values, of the convergence rule).

Change one thing at a time and keep the table of what changed. A change made because it brings the number closer is a new analysis, listed as exploratory, and the verdict below does not include it.

## 5. Tolerance table

Fix these before running, and write the reason:

| Quantity | Tolerance |
|---|---|
| N and counts | exact; a gap is a finding with its step |
| A ratio (HR, OR, RR) | the printed value must be what the raw estimate rounds to at the printed decimals; a gap of one unit in the last printed place is "within rounding" |
| A coefficient | same rule, on the printed scale |
| An interval | each end rounds to the printed end; a clustered versus robust difference is named, not absorbed |
| A proportion or mean | rounding at the printed decimals |
| A p value | agreement in the order of magnitude and in which side of a stated threshold it falls; do not require equal digits |
| A figure | the plotted data, not the pixels |

A stochastic method (bootstrap, MCMC, cross-validation) gets a tolerance from its own spread over the stated number of seeds, not from one run.

## 6. Verdict

One per target, then one overall:

- `REPLICATED`: the canonical path (the paper's stated method on its stated sample) gives each target within the tolerance table.
- `PARTIAL`: some targets replicate and others do not, or the estimate replicates on a different N, or only under a choice the methods text did not state. List which, and what the departure was.
- `FAILED`: the stated method on a reconstructed sample does not give the number, after the diagnostics above, and no stated choice closes the gap. Say what you tried.
- `UNTESTABLE`: the data or a needed piece of the method is not available. Say which.

Never write `REPLICATED` for a result obtained by a change made after seeing the target. Report the first gap, the size of every gap, the assumptions made, and what the authors could clarify. A `FAILED` replication is a finding about the paper's description or the data, not an accusation; send questions to the authors in neutral words, with the table, not with the verdict.

# Method-comparison and ablation figures

Use this page when a figure has to say which method does best, or what each part of a method contributes. The two questions look alike and want different figures.

| The reader asks | Draw | Because |
|---|---|---|
| Which method is best on each benchmark or dataset? | A benchmark strip: one row per method, one panel per benchmark | Position on a shared axis is read more accurately than bar height or color |
| What does each component add to the full method? | An ablation figure: signed differences from the full model, with intervals | The claim is a difference, so the difference is what gets drawn |
| Neither, and the reader needs the exact numbers | A table | More than about eight variants, or numbers that will be quoted, read better in a table |

The statistics live in `scripts/figure_recipes.py` (interval helpers that count independent units, a paired interval, a lightness ramp, a Pareto front). Figures go through `scripts/figure_export.py`, which refuses to overwrite and can write a fact sheet beside each file (see "Figure fact sheet" in `SKILL.md`). The page for model evaluation figures is `model-evaluation-figures.md`; for a leaderboard layout read the `model_comparison_leaderboard` exemplar of the clinical-biostatistics make-figures component of the bio-skills bundle, which describes what that figure must show; this page is the drawing side of it.

## Decide before drawing

1. **One claim per figure**, written as a sentence: "Method X is at least as good as Y on all three tasks" or "Removing component Z costs about 3 points". If the intervals cannot support the sentence, change the sentence, not the figure.
2. **The independent unit.** Say what was resampled: a data split, a seed, a donor, an animal, a patient. Cells in a donor, wells in a plate and folds that share patients are not independent units. Average repeated rows to one value per unit first (`aggregate_units`), then compute intervals over units. State n as the number of units, never the number of rows.
3. **One named uncertainty per figure.** Standard deviation, standard error, a 95% t interval and a bootstrap percentile interval are different quantities. Pick one, name it in the caption with n and the unit ("95% t interval across 5 splits"), and use it on every panel.
4. **Paired or unpaired.** When methods were scored on the same splits, seeds or subjects, the comparison is paired and the interval belongs to the per-unit differences (`paired_diff_ci`). Two overlapping per-method intervals do not mean a paired difference is indistinguishable from zero, and non-overlap is not required for a real difference. For scores from repeated random splits or cross-validation folds, pass `resample_sizes=(n_train, n_test)` to widen the interval by the Nadeau and Bengio correction, because the folds share data.
5. **The sample size is not the figure's business.** Report n. Do not advise running more animals, recruiting more participants or adding seeds to separate two methods; the number of units for animal and human work is set by the approved protocol and a power analysis.

## The configuration table is the source of truth

Keep one small table of the methods or variants: name, role, order, marker. The figure script reads names, order and colors from it, so a method is never retyped in plotting code and the legend, the table in the paper and the fact sheet cannot disagree. The runnable example below reads such a table from a string; in a project it is a CSV beside the figure script.

| Role | Meaning | Encoding |
|---|---|---|
| reference | The untuned baseline or the full model | Grey, drawn once |
| comparator | Other methods | One muted hue, distinguished by marker and direct label |
| interest | The method the paper is about | The one saturated color on the figure |

Color roles carry meaning. Use one saturated color for the method of interest and keep it for that method in every figure of the paper. Where order means something (components kept, training budget, dose), use a lightness ramp of one hue with the lightest tint for the smallest value (`lightness_ramp`), and say so in the legend title. For unordered categories use distinct hues from a color-blind-safe palette and add markers or direct labels, since color alone is not an accessible encoding (`color_palettes.md`).

## Benchmark strip

- **Bars start at zero, or use points with intervals.** A bar's length promises a zero baseline, so a bar axis cut at 0.55 turns a 0.4-point gap into a long bar. Accuracy, counts and rates can honestly use bars from zero. When the interesting range is narrow, draw points with intervals on a labelled non-zero axis instead.
- **The metric and its direction are in the axis label**: "Accuracy (higher is better)", "Error (lower is better)". A colorbar is an axis and gets the same.
- **Same method order in every panel**, matching the legend and the paper's table. Do not re-sort per panel.
- **Share the axis when panels share a metric.** Two panels of one metric on silently different ranges invite false comparisons.
- **One shared legend or direct labels**, not one legend per panel.
- **Ticks only at evaluated values** when the x axis is a setting that was run at specific values (components kept: 1, 2, 4, 8). A line between two evaluated points is a guide to the eye, not a measurement of the points between them; say so, and never extend it past the last evaluated value.
- **Design at final print width.** Build the figure at the size it will be printed (about 89 mm for one column, 183 mm for two in many journals; confirm the exact journal with `export_plan.py` and the live author guide) so 6 to 8 point text stays 6 to 8 points. Rescaling a large canvas shrinks the text with it.
- **Do not crown a method the intervals do not separate.** Bold, a star, the saturated color or the word "best" belong to a result the paired differences support. If the paired interval against the runner-up contains zero, the honest caption says "not separated".
- **Emphasis honesty.** Show every pre-specified benchmark and metric, including those where the method of interest loses. Order benchmarks by a stated rule (difficulty, size, the paper's table), not by where the method wins.

## Ablation figure

- Draw **the full model once**, as a reference line at zero (or at its own value), not as a bar repeated in every group.
- Draw **signed differences from the full model** with an interval of the difference, sorted by effect or in the order the components are described in Methods.
- Use **paired differences on shared splits**: the variant and the full model are scored on the same units, so use `paired_diff_ci`. An ablation reported from one seed has no interval; say "single seed" and do not draw whiskers that imply otherwise.
- **State the unit of the difference** and keep it everywhere: absolute accuracy points, relative percent and log ratio are different things, and a delta axis labelled "%" that holds absolute differences is a common error. Write "Accuracy minus full model (absolute)".
- **A variant whose interval contains zero reads "no detectable effect at this n"**, not "no effect". Color only the separated variants.
- **Interaction ablations** (removing two components together) belong beside the single removals, with the sum of the single effects marked, so the reader can see whether the effects add.
- **Matched budget.** If variants were tuned, say that every variant received the same tuning budget and the same data splits, and how many seeds were run.

## Runnable example

The script below uses invented numbers. It builds a benchmark strip and an ablation figure, exports each with a fact sheet, and runs offline. Run it from the skill directory with the pinned command in `SKILL.md`.

```python
"""Method comparison and ablation figures on invented data."""
import csv
import io
from pathlib import Path
import sys

import numpy as np
import matplotlib.pyplot as plt

skill_root = Path.cwd()  # run from the skill directory
sys.path[:0] = [str(skill_root / "scripts"), str(skill_root / "assets")]
Path("outputs").mkdir(exist_ok=True)

from color_palettes import OKABE_ITO
from figure_export import export_figure
from figure_recipes import mean_ci, paired_diff_ci
from style_presets import style_context

# 1. The configuration table is the source of truth. Names, order, role and
#    marker come from it; the figure code never retypes a method name.
CONFIG = """name,role,order,marker
Baseline (untuned),reference,0,s
Method A,comparator,1,^
Method B,comparator,2,v
Ours,interest,3,o
"""
configs = sorted(csv.DictReader(io.StringIO(CONFIG)), key=lambda r: int(r["order"]))
ROLE_COLOR = {  # one saturated colour for the method of interest
    "reference": "#7F7F7F",
    "comparator": OKABE_ITO["sky_blue"],
    "interest": OKABE_ITO["vermillion"],
}

# 2. Invented scores: 5 shared splits (the independent unit), 3 benchmarks.
rng = np.random.default_rng(20261201)
benchmarks = ["Task 1", "Task 2", "Task 3"]
split_effect = rng.normal(0, 0.012, size=(5, len(benchmarks)))  # shared by every method
level = {"Baseline (untuned)": 0.62, "Method A": 0.70, "Method B": 0.71, "Ours": 0.73}
scores = {
    c["name"]: level[c["name"]] + split_effect + rng.normal(0, 0.004, size=(5, 3))
    for c in configs
}  # shape (splits, benchmarks)

# 3. Benchmark strip: points with 95 % intervals, never bars from a cut axis.
mm = 1 / 25.4
with style_context("default", palette_name="okabe_ito_on_white"):
    fig, axes = plt.subplots(
        1, len(benchmarks), figsize=(183 * mm, 62 * mm), sharex=True, sharey=True, layout="constrained"
    )
    for j, ax in enumerate(axes):
        for row, c in enumerate(configs):
            mean, lo, hi = mean_ci(scores[c["name"]][:, j])
            color = ROLE_COLOR[c["role"]]
            ax.errorbar(
                mean, row, xerr=[mean - lo, hi - mean], fmt=c["marker"],
                color=color, capsize=2, label=c["name"] if j == 0 else None,
            )
        ax.set_title(benchmarks[j], fontsize=8)
        ax.set_xlabel("Accuracy (higher is better)")
    axes[0].set_yticks(range(len(configs)), [c["name"] for c in configs])
    axes[0].invert_yaxis()  # shared y: this flips every panel
    export_figure(
        fig, "outputs/benchmark_strip", formats=["pdf", "png"], dpi=300, overwrite=True,
        write_facts=True,
        facts={
            "claim": "Ours is highest on every task (invented data).",
            "uncertainty": "95% t interval across splits",
            "n": 5, "unit_of_replication": "split",
            "notes": ["Interval is of each method's mean, not of a difference."],
        },
    )
    plt.close(fig)

# 4. Ablation: the full model once, signed paired deltas with intervals.
variants = {
    "w/o component X": level["Ours"] - 0.030,
    "w/o component Y": level["Ours"] - 0.004,
    "w/o component Z": level["Ours"] - 0.012,
}
full = scores["Ours"].mean(axis=1)                       # one value per split
abl = {k: full - (level["Ours"] - v) + rng.normal(0, 0.004, 5) for k, v in variants.items()}
rows = []
for name, values in abl.items():
    delta, lo, hi = paired_diff_ci(values, full)          # same splits: paired
    rows.append((name, delta, lo, hi))
rows.sort(key=lambda r: r[1])

with style_context("default", palette_name="okabe_ito_on_white"):
    fig, ax = plt.subplots(figsize=(89 * mm, 55 * mm), layout="constrained")
    ax.axvline(0, color="#7F7F7F", lw=0.8)               # the full model, drawn once
    for y, (name, delta, lo, hi) in enumerate(rows):
        separated = hi < 0 or lo > 0
        color = OKABE_ITO["vermillion"] if separated else "#7F7F7F"
        ax.errorbar(delta, y, xerr=[[delta - lo], [hi - delta]], fmt="o", color=color, capsize=2)
        ax.annotate(f"{delta:+.3f}", (hi, y), xytext=(4, 0), textcoords="offset points",
                    va="center", fontsize=6.5, color=color)
    ax.set_yticks(range(len(rows)), [r[0] for r in rows])
    ax.set_xlabel("Accuracy minus full model (absolute)")
    ax.margins(x=0.25)
    export_figure(
        fig, "outputs/ablation_deltas", formats=["pdf", "png"], dpi=300, overwrite=True,
        write_facts=True,
        facts={"claim": "Removing component X costs the most (invented data).",
               "uncertainty": "95% t interval of the paired per-split difference",
               "n": 5, "unit_of_replication": "split"},
    )
    plt.close(fig)
print("wrote outputs/benchmark_strip.* and outputs/ablation_deltas.*")
```

## Checklist

- [ ] The claim is one sentence and the intervals support it.
- [ ] The independent unit is named, rows were aggregated to it, and n counts units.
- [ ] One uncertainty is named in the caption; paired data use the interval of the differences.
- [ ] Bars start at zero, or points carry intervals on a labelled axis.
- [ ] Metric direction is in every axis label; the delta unit is stated.
- [ ] One saturated color for the method of interest, grey for the reference, ramps only where order means something.
- [ ] Same method order in every panel and in the legend; the full model appears once.
- [ ] Ticks sit at evaluated values; lines between them are described as guides.
- [ ] No "best" or bold on a difference the interval does not separate.
- [ ] Labels use study codes, not names, record numbers, dates or sample identifiers that map to a person (de-identify first with `phi-deidentification`).
- [ ] The fact sheet beside the export holds the displayed values, n and the unit.

## Related pages

- `model-evaluation-figures.md` for ROC, parity, Taylor, split audits, search and SHAP figures.
- `chart-selection.md` for paired before-and-after, shared-scale heatmaps and radar caveats.
- `figure-qa` checks the rendered file; `claim-evidence-integrity` compares the paper's sentences with the fact sheet.
- For the test that goes with a paired binary outcome, see McNemar's test in the test-selection guide of `statistical-modeling-bayes`.

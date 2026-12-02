# Model-evaluation figures

Use this page for figures that evaluate a fitted model: cross-validated ROC curves, parity plots, Taylor diagrams, audits of how data were split, hyperparameter searches and multiclass feature attributions. Each section says what the figure must show, the traps, and gives a runnable pattern on invented data.

Every block after the setup block starts with `# Uses the setup block` and expects that block above it in the same file. Blocks that need scikit-learn say so; the tested version was 1.9.1. Run from the skill directory, for example:

```bash
uv run --isolated --no-project --python 3.13 \
  --with "matplotlib==3.11.2" --with "numpy" --with "scikit-learn==1.9.1" \
  python your_figure.py
```

Evaluation figures are only as honest as the split behind them. A figure that evaluates on the data the model was tuned on is a training figure, whatever its title says. Label the split on the figure or in the caption (training, validation under cross-validation, held-out test, external cohort).

## Setup block

```python
from pathlib import Path
import sys

import matplotlib.pyplot as plt
import numpy as np

skill_root = Path.cwd()  # run from the skill directory
sys.path[:0] = [str(skill_root / "scripts"), str(skill_root / "assets")]
Path("outputs").mkdir(exist_ok=True)

from figure_export import export_figure
from style_presets import style_context

mm = 1 / 25.4
```

## Cross-validated ROC with a named band

Show every fold's curve on one false-positive-rate grid, the mean curve, and a band whose meaning is written in the legend. Report the AUC as mean and spread across folds and name the spread.

- Interpolate each fold's true-positive rate onto a shared grid; pin the mean to 0 at the origin and 1 at the end.
- Name the band: "±1 SD across folds". A standard deviation across folds describes how much the folds differ; it is not a confidence interval for performance on a new sample, because folds share training data and the SD is usually too small for that purpose. Say that in the caption or notes.
- Keep the axes square and equal, with chance as a dotted diagonal, and draw the x and y limits 0 to 1.
- For several models on the same folds, compare paired AUC differences (`paired_diff_ci` with `resample_sizes`) instead of eyeballing overlapping bands.
- Pooling out-of-fold predictions into one curve is a different summary; do not label it a mean of folds.

```python
# Uses the setup block above.
# Cross-validated ROC with a named band. Needs scikit-learn (tested with 1.9.1).
from sklearn.datasets import make_classification
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, roc_curve
from sklearn.model_selection import StratifiedKFold

X, y = make_classification(n_samples=600, n_features=12, n_informative=4, random_state=7)
grid = np.linspace(0, 1, 101)
tprs, aucs = [], []
for train, test in StratifiedKFold(5, shuffle=True, random_state=7).split(X, y):
    model = LogisticRegression(max_iter=1000).fit(X[train], y[train])
    score = model.predict_proba(X[test])[:, 1]
    fpr, tpr, _ = roc_curve(y[test], score)
    tprs.append(np.interp(grid, fpr, tpr))   # interpolate each fold on one FPR grid
    aucs.append(roc_auc_score(y[test], score))
tprs = np.array(tprs)
mean_tpr, sd_tpr = tprs.mean(axis=0), tprs.std(axis=0, ddof=1)
mean_tpr[0] = 0.0                            # every fold starts at the origin
mean_tpr[-1] = 1.0

with style_context("default", palette_name="okabe_ito_on_white"):
    fig, ax = plt.subplots(figsize=(89 * mm, 89 * mm), layout="constrained")
    ax.plot([0, 1], [0, 1], ls=":", color="#7F7F7F", label="Chance")
    ax.fill_between(
        grid, np.clip(mean_tpr - sd_tpr, 0, 1), np.clip(mean_tpr + sd_tpr, 0, 1),
        color="#0072B2", alpha=0.2, lw=0, label="±1 SD across folds",   # the band is named
    )
    ax.plot(grid, mean_tpr, color="#0072B2",
            label=f"Mean ROC (AUC {np.mean(aucs):.2f} ± {np.std(aucs, ddof=1):.2f} SD, 5 folds)")
    ax.set(xlabel="False positive rate", ylabel="True positive rate",
           xlim=(0, 1), ylim=(0, 1.02))
    ax.set_aspect("equal", adjustable="box")
    ax.legend(loc="lower right", fontsize=6)
    export_figure(fig, "outputs/cv_roc", formats=["pdf", "png"], overwrite=True,
                  write_facts=True,
                  facts={"claim": "Mean cross-validated AUC about 0.9 (invented data)",
                         "uncertainty": "band is ±1 SD across folds, not a CI of the mean",
                         "n": 5, "unit_of_replication": "fold",
                         "notes": ["Folds share training data, so the SD understates the "
                                   "uncertainty about performance on a new sample."]})
    plt.close(fig)
print([round(a, 3) for a in aucs])
```

## Parity plot

Predicted against measured, both axes in the same units with identical limits, a 1:1 identity line and the metrics computed in the script, not typed.

- Report error in the units of the measurement (RMSE or mean absolute error), the bias (mean of prediction minus measurement) and the calibration slope (the slope of the measurement regressed on the prediction; 1 means the predictions are neither too spread out nor too compressed, and the reverse regression gives a different number). Give R² only with its definition (here 1 minus SSres over SStot, which can be negative for a poor model) and n.
- A fitted regression line is not the identity line. Draw the identity line always; add a fitted line only when the slope is the point.
- With thousands of points, use a rasterized scatter with transparency or a hexbin with a labelled count scale, and keep text and axes as vectors.
- Do not use the training data for a parity plot unless the caption says that is what it is.

```python
# Uses the setup block above.
# Parity plot: same limits on both axes, a 1:1 line, the metrics computed here.
rng = np.random.default_rng(3)
truth = rng.gamma(4.0, 2.0, size=400)                # invented measured values (mg/L)
pred = 0.9 * truth + 1.0 + rng.normal(0, 1.5, size=400)
rmse = float(np.sqrt(np.mean((pred - truth) ** 2)))
r2 = float(1 - np.sum((truth - pred) ** 2) / np.sum((truth - truth.mean()) ** 2))
bias = float(np.mean(pred - truth))
slope, intercept = np.polyfit(pred, truth, 1)        # calibration slope: measured regressed on predicted

lo = float(min(truth.min(), pred.min()))
hi = float(max(truth.max(), pred.max()))
pad = 0.03 * (hi - lo)
with style_context("default", palette_name="okabe_ito_on_white"):
    fig, ax = plt.subplots(figsize=(89 * mm, 89 * mm), layout="constrained")
    ax.scatter(truth, pred, s=6, alpha=0.5, lw=0, color="#0072B2", rasterized=True)
    ax.plot([lo - pad, hi + pad], [lo - pad, hi + pad], color="#7F7F7F", lw=0.8,
            label="Identity (y = x)")
    ax.set(xlim=(lo - pad, hi + pad), ylim=(lo - pad, hi + pad),
           xlabel="Measured concentration (mg/L)", ylabel="Predicted concentration (mg/L)")
    ax.set_aspect("equal", adjustable="box")
    ax.text(0.04, 0.96,
            f"RMSE {rmse:.2f} mg/L\nBias {bias:+.2f} mg/L\nCalibration slope {slope:.2f}\n"
            f"R² (1 − SSres/SStot) {r2:.2f}\nn = {truth.size} samples",
            transform=ax.transAxes, va="top", fontsize=6.5)
    ax.legend(loc="lower right", fontsize=6)
    export_figure(fig, "outputs/parity", formats=["pdf", "png"], overwrite=True,
                  write_facts=True,
                  facts={"claim": "Predictions track measurements with a small upward bias "
                                  "(invented data)",
                         "n": int(truth.size), "unit_of_replication": "sample"})
    plt.close(fig)
```

## Taylor diagram

A Taylor diagram summarizes several models against one reference in a single polar plot: the angle is the arccosine of the correlation with the reference, the radius is the model's standard deviation (here divided by the reference's), and the distance from the reference point is the centered root-mean-square difference (Taylor, K. E., 2001, Journal of Geophysical Research 106(D7), 7183 to 7192). The code below is written from that geometry.

- It shows pattern statistics only. The mean bias is removed, so a model with a large bias can look perfect. Report bias in a table or a second panel.
- Use it when comparing several models on one reference with the same units; a single model is better served by a parity plot.
- Limit the angle to 0 to 90 degrees when every correlation is positive, and extend to 180 degrees only when a correlation is negative.
- Normalize by the reference standard deviation and say so in the axis label. Give the number of observations in the caption.

```python
# Uses the setup block above.
# Taylor diagram (Taylor, J. Geophys. Res. 106(D7), 7183-7192, 2001), written here from
# the published geometry: angle = arccos(correlation), radius = std / reference std.
rng = np.random.default_rng(11)
reference = rng.normal(0, 1, 500)
models = {}
for name, (rho, scale) in {"Model A": (0.95, 1.05), "Model B": (0.80, 0.80),
                           "Model C": (0.60, 1.30)}.items():
    noise = rng.normal(0, 1, 500)
    models[name] = scale * (rho * reference + np.sqrt(1 - rho**2) * noise)

ref_std = reference.std()
stats = {}
for name, m in models.items():
    r = np.corrcoef(reference, m)[0, 1]
    stats[name] = (r, m.std() / ref_std)   # centred pattern statistics: bias is removed

with style_context("default", palette_name="okabe_ito_on_white"):
    fig = plt.figure(figsize=(89 * mm, 70 * mm), layout="constrained")
    ax = fig.add_subplot(projection="polar")
    ax.set_thetamin(0); ax.set_thetamax(90)           # correlations 0 to 1 only
    ticks = np.array([0, 0.2, 0.4, 0.6, 0.8, 0.9, 0.95, 0.99, 1.0])
    ax.set_xticks(np.arccos(ticks), [f"{t:g}" for t in ticks])
    ax.set_rlim(0, 1.5)
    ax.grid(color="#DDDDDD", lw=0.4)
    t = np.linspace(0, np.pi / 2, 200)
    ax.plot(t, np.ones_like(t), ls="--", color="#7F7F7F", lw=0.8)   # reference std
    for e in (0.25, 0.5, 0.75, 1.0):                  # centred RMS difference circles
        ang = np.linspace(0, np.pi, 400)
        x, y = 1 + e * np.cos(ang), e * np.sin(ang)
        r_pts, th = np.hypot(x, y), np.arctan2(y, x)
        keep = (th >= 0) & (th <= np.pi / 2) & (r_pts <= 1.5)
        ax.plot(th[keep], r_pts[keep], color="#BBBBBB", lw=0.5)
    ax.plot([0], [1], "o", color="black", ms=4, label="Reference")
    for (name, (r, s)), color, marker in zip(stats.items(),
                                             ["#D55E00", "#0072B2", "#009E73"], "^sv"):
        ax.plot([np.arccos(r)], [s], marker, color=color, ms=5, label=name)
    ax.set_xlabel("Standard deviation (relative to reference)", labelpad=10)
    ax.text(np.pi / 4, 1.62, "Correlation", ha="center", rotation=-45, fontsize=7)
    ax.legend(loc="upper right", bbox_to_anchor=(1.25, 1.0), fontsize=6)
    export_figure(fig, "outputs/taylor", formats=["pdf", "png"], overwrite=True)
    plt.close(fig)
print({k: (round(v[0], 2), round(v[1], 2)) for k, v in stats.items()})
```

## Split audit with adversarial validation

A model that scores well on a test set that looks nothing like the training data, or looks exactly like it because of leakage, is not evidence of generalization. Adversarial validation asks whether a classifier can tell training rows from test rows using only the features. Cross-validated AUC near 0.5 means the two sets are hard to tell apart; an AUC well above 0.5 means they differ, and the feature importances of the adversarial classifier show how.

- Both outcomes are findings. A high AUC is a shift or a leak to explain; a value near 0.5 supports a similar-distribution claim for the features used, but says nothing about unmeasured differences or about the label.
- Exclude identifiers, dates and row indexes from the features unless you are testing for leakage through them on purpose.
- Repeat the folds with different seeds and show the spread, as below, and say what the spread is.
- If the data come from patients, split by patient before anything else; this audit does not repair a row-level split.

```python
# Uses the setup block above.
# Split audit: can a classifier tell training rows from test rows? Needs scikit-learn.
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict

rng = np.random.default_rng(5)
train = rng.normal(0, 1, size=(400, 8))
test_iid = rng.normal(0, 1, size=(150, 8))            # drawn like the training rows
test_shift = rng.normal(0, 1, size=(150, 8))
test_shift[:, 0] += 1.2                               # one shifted feature (invented)

def adversarial_auc(a, b, seed=0):
    X = np.vstack([a, b]); label = np.r_[np.zeros(len(a)), np.ones(len(b))]
    aucs = []
    for k in range(5):                                # repeat the folds to see the spread
        cv = StratifiedKFold(5, shuffle=True, random_state=seed + k)
        p = cross_val_predict(RandomForestClassifier(200, random_state=seed + k), X, label,
                              cv=cv, method="predict_proba")[:, 1]
        aucs.append(roc_auc_score(label, p))
    return float(np.mean(aucs)), float(np.std(aucs, ddof=1))

results = {"iid split": adversarial_auc(train, test_iid),
           "shifted split": adversarial_auc(train, test_shift)}
with style_context("default", palette_name="okabe_ito_on_white"):
    fig, ax = plt.subplots(figsize=(89 * mm, 45 * mm), layout="constrained")
    ax.axvline(0.5, color="#7F7F7F", lw=0.8)
    for y, (name, (m, s)) in enumerate(results.items()):
        ax.errorbar(m, y, xerr=s, fmt="o", color="#0072B2" if m < 0.6 else "#D55E00",
                    capsize=2)
        ax.annotate(f"{m:.2f}", (m, y), xytext=(0, 6), textcoords="offset points",
                    ha="center", fontsize=6.5)
    ax.set_yticks(range(len(results)), list(results))
    ax.set(xlim=(0.4, 1.0), xlabel="Adversarial-validation AUC (0.5 = indistinguishable)")
    ax.margins(y=0.4)
    export_figure(fig, "outputs/split_audit", formats=["pdf", "png"], overwrite=True)
    plt.close(fig)
print({k: tuple(round(x, 3) for x in v) for k, v in results.items()})
```

## Hyperparameter search without an interpolated surface

Draw the trials that were run. A smooth surface drawn through a handful of trials shows the interpolator, not the model. Use one marker per trial colored by score, plus the best score so far against trial number.

- State the search method and the number of trials. A method given 100 trials will look better than one given 10.
- The score on the figure is a validation score. The test score belongs to a separate split that the search never saw.
- If a 3-D response surface comes from a fitted surrogate (a Gaussian process, a tree-structured estimator), say "surrogate" in the title or caption, show the observed trials on it and draw the surface semi-transparent. Never present a surrogate as measured.
- A log axis for rates and scales that span decades; ticks at readable values.

```python
# Uses the setup block above.
# Hyperparameter search: draw the trials that were run, not an interpolated surface.
rng = np.random.default_rng(2)
n = 40
log_lr = rng.uniform(-4, -1, n)                       # learning rate, log10
depth = rng.integers(2, 9, n)
score = 0.9 - 0.04 * (log_lr + 2.3) ** 2 - 0.004 * (depth - 5) ** 2 + rng.normal(0, 0.01, n)
best = np.maximum.accumulate(score)

with style_context("default", palette_name="okabe_ito_on_white"):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(183 * mm, 62 * mm), layout="constrained")
    sc = ax1.scatter(10.0 ** log_lr, depth, c=score, cmap="viridis", s=22, edgecolor="black",
                     linewidth=0.3)                   # one marker per trial
    ax1.set_xscale("log")
    ax1.set(xlabel="Learning rate", ylabel="Tree depth")
    fig.colorbar(sc, ax=ax1, label="Validation score\n(higher is better)")
    ax2.plot(np.arange(1, n + 1), score, "o", ms=2.5, color="#7F7F7F", label="Trial")
    ax2.step(np.arange(1, n + 1), best, where="post", color="#D55E00", label="Best so far")
    ax2.set(xlabel="Trial number", ylabel="Validation score\n(higher is better)")
    ax2.legend(fontsize=6)
    export_figure(fig, "outputs/search", formats=["pdf", "png"], overwrite=True,
                  write_facts=True,
                  facts={"claim": "Best score reached by trial 20 (invented data)",
                         "n": n, "unit_of_replication": "trial",
                         "notes": ["Validation score only; a test score belongs to a "
                                   "separate, untouched split."]})
    plt.close(fig)
```

## Multiclass SHAP with one computed feature order

When each class has its own attribution panel, the feature order must be the same in every panel or the reader cannot compare them. Compute one order from the values (here the mean over classes of the mean absolute SHAP value), use it for every panel, and share the x scale.

- The order is a computation, not a hand-typed list. A hand-typed order drifts when the model is refit.
- Say what the axis is: mean absolute SHAP value, in the units of the model output (log-odds, probability, risk score), and whether it was computed on training or held-out rows.
- Attributions describe the model, not the world. Do not caption them as causal effects.
- With a real explainer, the layout of the values depends on the installed shap version: older releases return a list with one (samples, features) array per class, newer ones return one array with a class axis. Check the shape you get, rearrange it to (classes, samples, features) as the example expects, and record the unit of replication (samples, patients) in the fact sheet.

```python
# Uses the setup block above.
# Multiclass SHAP summary with ONE feature order, computed once from the values.
rng = np.random.default_rng(9)
classes = ["Class 1", "Class 2", "Class 3"]
features = ["age", "creatinine", "heart rate", "lactate", "albumin", "sodium"]
shap = rng.normal(0, 1, size=(3, 300, 6)) * np.array([0.9, 0.3, 0.5, 1.2, 0.2, 0.4])
# shap[class, sample, feature] stands in for explainer output (invented here).
mean_abs = np.abs(shap).mean(axis=1)                  # (class, feature)
order = np.argsort(mean_abs.mean(axis=0))             # one order from the all-class mean
xmax = mean_abs.max() * 1.1                           # one x scale for every panel

with style_context("default", palette_name="okabe_ito_on_white"):
    fig, axes = plt.subplots(1, 3, figsize=(183 * mm, 55 * mm), sharex=True, sharey=True,
                             layout="constrained")
    for ax, c, name in zip(axes, range(3), classes):
        ax.barh(range(len(order)), mean_abs[c, order], color="#0072B2")
        ax.set_title(name, fontsize=8)
        ax.set_xlabel("Mean |SHAP value| (model output units)")
        ax.set_xlim(0, xmax)
    axes[0].set_yticks(range(len(order)), [features[i] for i in order])
    export_figure(fig, "outputs/shap_classes", formats=["pdf", "png"], overwrite=True,
                  write_facts=True,
                  facts={"claim": "Lactate and age dominate in every class (invented data)",
                         "n": 300, "unit_of_replication": "sample",
                         "notes": ["Feature order is the mean over classes of mean |SHAP|, "
                                   "computed in the script."]})
    plt.close(fig)
```

## Checklist

- [ ] The split behind each number is named on the figure or in the caption.
- [ ] Every band, error bar and spread is named (SD across folds, 95% interval across seeds) with n and the unit.
- [ ] Axes are square or equal where the plot compares like with like (ROC, parity); limits are identical on both axes.
- [ ] Metrics on the figure are computed by the script from the plotted values.
- [ ] A Taylor diagram is accompanied by the bias it hides.
- [ ] Adversarial validation covers features only, with identifiers removed and the split made by patient.
- [ ] Search figures show trials, not an interpolated surface, and say what tuned and what held out.
- [ ] One computed feature order and one x scale across attribution panels.
- [ ] Figure fact sheets are written beside the exports.

## Related pages

- `method-comparison-and-ablation-figures.md` for comparing methods and ablating components.
- `chart-selection.md` for choosing the plot type first.
- `scientific-machine-learning` owns evaluation mechanics (splits, leakage, metrics); this page owns how the results are drawn.
- `clinical-biostatistics` owns diagnostic-accuracy and prediction-model reporting standards for clinical studies.

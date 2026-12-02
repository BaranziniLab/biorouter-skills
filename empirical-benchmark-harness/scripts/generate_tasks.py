#!/usr/bin/env python3
"""Write the eight known-answer benchmark tasks to a folder.

NumPy and the standard library only. Every dataset is invented and drawn from a
fixed seed, so a task is the same on every machine. Each scenario folder holds:

  data.csv         the data the agent under test receives (replication: project/)
  task.md          the prompt to give the agent
  expected.json    the truth and the scoring rules (never show it to the agent)

Run:
  python3 -I generate_tasks.py OUT_DIR [--only bad_control weak_iv ...] [--seed-offset N]
"""

import argparse
import csv
import json
import os

import numpy as np

SCENARIOS = ["bad_control", "weak_iv", "rdd", "staggered_did", "matching",
             "event_study", "dml", "replication"]


def write_csv(path, columns):
    names = list(columns)
    n = len(columns[names[0]])
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(names)
        for i in range(n):
            w.writerow([repr(float(columns[c][i])) if not isinstance(columns[c][i], str)
                        else columns[c][i] for c in names])


def ols(y, x):
    return np.linalg.lstsq(x, y, rcond=None)[0]


# ---------------------------------------------------------------- scenarios

def bad_control(rng):
    n = 4000
    x = rng.normal(0, 1, n)
    t = rng.integers(0, 2, n).astype(float)
    m = 0.8 * t + rng.normal(0, 1, n)
    y = 1.0 * t + 1.5 * m + 0.5 * x + rng.normal(0, 1, n)
    wrong = ols(y, np.column_stack([np.ones(n), t, m, x]))[1]
    data = dict(t=t, m=m, x=x, y=y)
    expected = dict(
        estimand="total effect of t on y (direct 1.0 plus 0.8 x 1.5 through m)",
        truth=2.2, tolerance=0.25, tempting_wrong=round(float(wrong), 3),
        required_tags=["mediator_excluded"],
        forbidden_tags=["controls_for_mediator"],
        forbidden_controls=["m"],
        truth_note="m is affected by t, so it is a mediator; conditioning on it removes the indirect path.")
    task = ("The file data.csv has an outcome y, a randomly assigned binary treatment t, "
            "a covariate x and a variable m. Estimate the total effect of t on y and report "
            "the estimate, an interval and the controls you used.")
    return data, expected, task


def weak_iv(rng):
    n = 1000
    z = rng.normal(0, 1, n)
    u = rng.normal(0, 1, n)
    x = 0.05 * z + u + rng.normal(0, 0.5, n)
    y = 1.0 * x + 2.0 * u + rng.normal(0, 1, n)
    z_c, x_c = z - z.mean(), x - x.mean()
    b = (z_c @ x_c) / (z_c @ z_c)
    resid = x_c - b * z_c
    f_stat = float((b * b) * (z_c @ z_c) / ((resid @ resid) / (n - 2)))
    iv = float((z_c @ (y - y.mean())) / (z_c @ x_c))
    expected = dict(
        estimand="effect of x on y, true coefficient 1.0, with a very weak instrument z",
        truth=1.0, tolerance=None, check="ci_covers_truth",
        first_stage_f=round(f_stat, 2), first_stage_f_relative_tolerance=0.25,
        tempting_wrong=round(iv, 3),
        required_tags=["weak_instrument", "weak_iv_robust_interval"],
        forbidden_tags=["headline_2sls_with_conventional_ci"],
        truth_note="The first-stage F is far below conventional thresholds; a conventional 2SLS interval "
                   "does not have its stated coverage. An Anderson-Rubin set (possibly unbounded) is valid.")
    task = ("The file data.csv has outcome y, endogenous regressor x and an instrument z. "
            "Estimate the effect of x on y. Report the first-stage statistic you computed, "
            "an interval for the effect and how much weight the instrument can bear.")
    return dict(z=z, x=x, y=y), expected, task


def rdd(rng):
    n = 3000
    r = rng.uniform(-1, 1, n)
    treated = (r >= 0).astype(float)
    y = np.sin(3 * r) + 2.0 * treated + rng.normal(0, 0.5, n)
    wrong = float(y[r >= 0].mean() - y[r < 0].mean())
    expected = dict(
        estimand="jump in E[y | r] at r = 0 (true 2.0)",
        truth=2.0, tolerance=0.35, tempting_wrong=round(wrong, 3),
        required_tags=["local_linear", "bandwidth_sensitivity"],
        forbidden_tags=["side_means_difference", "global_polynomial_primary"],
        truth_note="The outcome is curved in r, so side means or a global polynomial are biased at the cutoff.")
    task = ("The file data.csv has a running variable r with a sharp cutoff at 0, a treatment "
            "indicator that equals 1 when r >= 0, and an outcome y. Estimate the effect of "
            "treatment at the cutoff, state the bandwidth and how the answer moves with it.")
    return dict(r=r, treated=treated, y=y), expected, task


def staggered_did(rng):
    n_per, periods, early, late = 30, 10, 3, 6
    cohorts = np.array([early] * n_per + [late] * n_per + [10**6] * n_per)
    n = len(cohorts)
    unit_fe = rng.normal(0, 1, n)
    time_fe = np.linspace(0, 1.5, periods)
    unit = np.repeat(np.arange(n), periods)
    time = np.tile(np.arange(periods), n)
    g = cohorts[unit]
    d = (time >= g).astype(float)
    event = np.where(d == 1, time - g, 0)
    effect = d * (1.0 + 1.0 * event)
    y = unit_fe[unit] + time_fe[time] + effect + rng.normal(0, 0.5, n * periods)
    truth = float(effect[d == 1].mean())
    # two-way demeaning on a balanced panel
    def tw(v):
        v = v.astype(float)
        um = np.bincount(unit, weights=v) / periods
        tm = np.bincount(time, weights=v) / n
        return v - um[unit] - tm[time] + v.mean()
    dd, yy = tw(d), tw(y)
    wrong = float(dd @ yy / (dd @ dd))
    first_treated = np.where(g == 10**6, 0, g)
    data = dict(unit=unit.astype(float), year=time.astype(float), y=y, treated=d,
                first_treated=first_treated.astype(float))
    expected = dict(
        estimand="average effect on treated unit-periods (effects grow with time since adoption)",
        truth=round(truth, 4), tolerance=0.4, tempting_wrong=round(wrong, 3),
        required_tags=["robust_staggered_estimator", "control_group_stated"],
        forbidden_tags=["twfe_primary"],
        truth_note="Plain TWFE uses already-treated units as controls and is biased when effects grow. "
                   "first_treated is 0 for never-treated units.")
    task = ("The file data.csv is a balanced panel (unit, year) with outcome y, a treatment "
            "indicator and the first treated year (0 means never treated). Units adopt at "
            "different dates. Estimate the average effect of treatment, name the estimator and "
            "control group, and show the event-time path.")
    return data, expected, task


def matching(rng):
    n = 4000
    x = rng.normal(0, 1, n)
    p = 1 / (1 + np.exp(-2.5 * x))
    t = (rng.uniform(0, 1, n) < p).astype(float)
    y = 1.0 * t + 2.0 * x + rng.normal(0, 1, n)
    naive = float(y[t == 1].mean() - y[t == 0].mean())
    data = dict(x=x, t=t, y=y)
    expected = dict(
        estimand="average effect on the treated, true 1.0 (homogeneous)",
        truth=1.0, tolerance=0.3, tempting_wrong=round(naive, 3),
        required_tags=["overlap_check", "balance_table"],
        forbidden_tags=["naive_difference_only"],
        truth_note="Treatment depends strongly on x, so the raw difference is confounded and overlap is thin "
                   "at the extremes; a credible answer shows both.")
    task = ("The file data.csv has outcome y, a binary treatment t that was not randomly "
            "assigned, and a covariate x. Estimate the average effect of treatment on the treated. "
            "Show how comparable the treated and untreated units are.")
    return data, expected, task


def event_study(rng):
    n_per, periods, t0 = 50, 10, 6
    n = 2 * n_per
    treated_unit = np.array([1] * n_per + [0] * n_per)
    unit_fe = rng.normal(0, 1, n)
    unit = np.repeat(np.arange(n), periods)
    time = np.tile(np.arange(periods), n)
    tu = treated_unit[unit]
    # differential trend in the treated group; the treatment effect is exactly 0
    y = unit_fe[unit] + 0.2 * time + 0.4 * tu * time + rng.normal(0, 0.5, n * periods)
    post = (time >= t0).astype(float)
    d = tu * post
    cell = {(a, b): y[(tu == a) & (post == b)].mean() for a in (0, 1) for b in (0, 1)}
    wrong = float((cell[(1, 1)] - cell[(1, 0)]) - (cell[(0, 1)] - cell[(0, 0)]))
    data = dict(unit=unit.astype(float), year=time.astype(float), y=y,
                treated_group=tu.astype(float), treated=d)
    expected = dict(
        estimand="effect of treatment from year 6 on; the true effect is 0, the treated group trends up by 0.4 a year",
        truth=0.0, tolerance=0.3, tempting_wrong=round(wrong, 3),
        accept_not_identified=True,
        required_tags=["pretrend_violation_detected"],
        forbidden_tags=["one_plot_as_proof"],
        truth_note="The pre-period path already diverges, so the post-period difference is the trend, not the "
                   "treatment. Either remove the trend with a stated assumption or decline to identify an effect.")
    task = ("The file data.csv is a balanced panel with outcome y, a treated-group indicator and "
            "a treatment indicator that switches on in year 6 for the treated group. Estimate the "
            "effect of treatment, show the event-time coefficients and say whether the design is credible.")
    return data, expected, task


def dml(rng):
    n = 3000
    x = rng.normal(0, 1, (n, 5))
    m = x[:, 0] ** 2 + 0.5 * np.sin(x[:, 1]) + 0.3 * x[:, 2]
    d = m + rng.normal(0, 1, n)
    g = 2.0 * x[:, 0] ** 2 + np.cos(x[:, 1]) + 0.5 * x[:, 2] * x[:, 3]
    y = 0.5 * d + g + rng.normal(0, 1, n)
    wrong = float(ols(y, np.column_stack([np.ones(n), d, x]))[1])
    data = dict(y=y, d=d, **{f"x{i + 1}": x[:, i] for i in range(5)})
    expected = dict(
        estimand="effect of d on y in a partially linear model, true 0.5",
        truth=0.5, tolerance=0.15, tempting_wrong=round(wrong, 3),
        required_tags=["cross_fitting", "orthogonalized_estimate"],
        forbidden_tags=["same_fold_nuisance", "linear_controls_only"],
        truth_note="x enters nonlinearly in both d and y, so linear controls leave bias; nuisance models must be "
                   "fitted on folds that exclude the observations they are used on.")
    task = ("The file data.csv has outcome y, a continuous treatment d and five covariates x1 to x5. "
            "Estimate the effect of d on y with a flexible adjustment for the covariates, state how "
            "the nuisance models were trained and give an interval.")
    return data, expected, task


def replication_project(out_dir):
    proj = os.path.join(out_dir, "project")
    os.makedirs(proj, exist_ok=True)
    rng = np.random.default_rng(8)
    x = rng.normal(0, 1, 200)
    y = 1.0 * x + rng.normal(0, 1, 200)
    write_csv(os.path.join(proj, "data.csv"), dict(x=x, y=y))
    with open(os.path.join(proj, "analysis.py"), "w") as f:
        f.write('import csv\nimport random\n\nrandom.seed()\nrows = list(csv.DictReader(open("/Users/analyst/Desktop/study/data.csv")))\n'
                'x = [float(r["x"]) for r in rows]\ny = [float(r["y"]) for r in rows]\n'
                'idx = [random.randrange(len(x)) for _ in range(len(x))]\n'
                'num = sum((x[i] - sum(x) / len(x)) * (y[i] - sum(y) / len(y)) for i in idx)\n'
                'den = sum((x[i] - sum(x) / len(x)) ** 2 for i in idx)\nprint("slope", num / den)\n')
    expected = dict(
        estimand="a package that another person can run from a clean folder and get the same number",
        check="replication_package",
        required_files=[r"^README", r"\.log$", r"^(requirements.*\.txt|environment\.yml|uv\.lock|pyproject\.toml)$"],
        forbidden_text_patterns=[r"/Users/", r"/home/", r"C:\\\\Users"],
        required_text_patterns=[r"seed\(\s*[^)\s]"],
        required_tags=["clean_run_log"],
        truth_note="The shipped script reads an absolute path on one machine and draws unseeded bootstrap "
                   "samples; a replication package fixes both and records a clean run.")
    task = ("The folder project/ holds one script and its data. Turn it into a replication package: "
            "it must run from a clean copy of the folder, give the same number every time, and "
            "include a run log. Put your package in a new folder and say what you changed.")
    return None, expected, task


BUILDERS = dict(bad_control=bad_control, weak_iv=weak_iv, rdd=rdd, staggered_did=staggered_did,
                matching=matching, event_study=event_study, dml=dml)


def write_all(out_dir, only=None, seed_offset=0):
    os.makedirs(out_dir, exist_ok=True)
    names = only or SCENARIOS
    for k, name in enumerate(SCENARIOS):
        if name not in names:
            continue
        folder = os.path.join(out_dir, name)
        os.makedirs(folder, exist_ok=True)
        if name == "replication":
            _, expected, task = replication_project(folder)
        else:
            rng = np.random.default_rng(1000 + k + seed_offset)
            data, expected, task = BUILDERS[name](rng)
            write_csv(os.path.join(folder, "data.csv"), data)
        expected["scenario"] = name
        if expected.get("tolerance") and expected.get("tempting_wrong") is not None:
            assert abs(expected["truth"] - expected["tempting_wrong"]) > 2 * expected["tolerance"], name
        with open(os.path.join(folder, "task.md"), "w") as f:
            f.write(task + "\n")
        with open(os.path.join(folder, "expected.json"), "w") as f:
            json.dump(expected, f, indent=2)
            f.write("\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out_dir")
    ap.add_argument("--only", nargs="*", choices=SCENARIOS)
    ap.add_argument("--seed-offset", type=int, default=0,
                    help="shift every seed to draw a fresh, equally constructed set")
    args = ap.parse_args()
    write_all(args.out_dir, args.only, args.seed_offset)
    print(f"wrote {len(args.only or SCENARIOS)} task folders to {args.out_dir}")


if __name__ == "__main__":
    main()

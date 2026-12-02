#!/usr/bin/env python3
"""A resumable, logged sweep of a black-box program over a small parameter grid.

Baseline first, a parser that is tested before it is trusted, every run written to
a CSV log, replicates with fixed seeds, resume from the log, and a final check on
held-out splits. The program is run without a shell, from an argument list the
person wrote, with a time limit per run. Nothing is deleted. Standard library only.

Usage:
  python3 -I sweep_loop.py run config.json
  python3 -I sweep_loop.py selftest

Config (JSON), with placeholders {name} in the command filled from the parameters,
{seed} and {split}:
  {
    "name": "toy",
    "command": ["python3", "-I", "toy.py", "--a", "{a}", "--b", "{b}",
                "--seed", "{seed}", "--split", "{split}"],
    "metric_regex": "^metric=(-?[0-9.eE+-]+)$",
    "feasible_regex": "^feasible=yes$",        (optional; absent means always feasible)
    "parser_samples": [{"text": "metric=1.5", "expect": 1.5}],
    "objective": "minimize",
    "parameters": {"a": [1, 2, 3], "b": [0.1, 0.5]},
    "baseline": {"a": 2, "b": 0.5},
    "seeds": [11, 12, 13],
    "tune_splits": ["tune"],
    "heldout_splits": ["heldout"],
    "timeout_s": 60,
    "max_designs": 30,
    "patience": 8,
    "min_delta": 0.0,
    "wall_clock_s": 7200,
    "workdir": "sweep_out",
    "cwd": "."                                  (optional; where the program runs)
  }
"""
import csv
import json
import math
import os
import re
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

SAFE_VALUE = re.compile(r"^[A-Za-z0-9_.+\-]+$")
FIELDS = ["run_id", "design_id", "phase", "split", "seed", "params", "status", "metric", "feasible", "seconds"]


def load_config(path):
    with open(path, encoding="utf-8") as fh:
        cfg = json.load(fh)
    for key in ("command", "metric_regex", "objective", "parameters", "baseline", "seeds", "tune_splits", "heldout_splits"):
        if key not in cfg:
            raise SystemExit(f"config error: missing '{key}'")
    if cfg["objective"] not in ("minimize", "maximize"):
        raise SystemExit("config error: objective must be minimize or maximize")
    if not cfg.get("parser_samples"):
        raise SystemExit("config error: parser_samples is required (the parser is tested before any run)")
    names = set(cfg["parameters"]) | {"seed", "split"}
    for part in cfg["command"]:
        for ph in re.findall(r"\{(\w+)\}", part):
            if ph not in names:
                raise SystemExit(f"config error: command uses unknown placeholder {{{ph}}}")
    for p, vals in cfg["parameters"].items():
        if p not in cfg["baseline"]:
            raise SystemExit(f"config error: baseline has no value for '{p}'")
        if cfg["baseline"][p] not in vals:
            raise SystemExit(f"config error: baseline value for '{p}' is not in its list")
    return cfg


def parse_metric(text, regex):
    m = re.search(regex, text, re.MULTILINE)
    if not m:
        return None
    try:
        v = float(m.group(1))
    except (ValueError, IndexError):
        return None
    return v if math.isfinite(v) else None


def test_parser(cfg):
    for s in cfg["parser_samples"]:
        got = parse_metric(s["text"], cfg["metric_regex"])
        if got is None or abs(got - s["expect"]) > 1e-12:
            raise SystemExit(f"parser test failed on {s['text']!r}: got {got}, expected {s['expect']}")
    if parse_metric("no metric here", cfg["metric_regex"]) is not None:
        raise SystemExit("parser test failed: it returned a number for text with no metric")


def design_key(params):
    return json.dumps(params, sort_keys=True)


class Log:
    def __init__(self, path):
        self.path = Path(path)
        self.rows = []
        if self.path.exists():
            with open(self.path, newline="", encoding="utf-8") as fh:
                self.rows = list(csv.DictReader(fh))
        else:
            with open(self.path, "w", newline="", encoding="utf-8") as fh:
                csv.DictWriter(fh, FIELDS).writeheader()

    def done(self, params, split, seed):
        k = design_key(params)
        return next((r for r in self.rows if r["params"] == k and r["split"] == split and r["seed"] == str(seed)), None)

    def add(self, row):
        row = {f: row.get(f, "") for f in FIELDS}
        with open(self.path, "a", newline="", encoding="utf-8") as fh:
            csv.DictWriter(fh, FIELDS).writerow(row)
        self.rows.append({k: str(v) for k, v in row.items()})


def run_once(cfg, params, split, seed, out_dir, run_id):
    values = {**{k: str(v) for k, v in params.items()}, "seed": str(seed), "split": str(split)}
    for k, v in values.items():
        if not SAFE_VALUE.match(v):
            raise SystemExit(f"value {v!r} for {k} has characters outside A-Z a-z 0-9 _ . + -")
    argv = [re.sub(r"\{(\w+)\}", lambda m: values[m.group(1)], part) for part in cfg["command"]]
    t0 = time.time()
    try:
        proc = subprocess.run(argv, capture_output=True, text=True, timeout=cfg.get("timeout_s", 60),
                              cwd=cfg.get("cwd") or None)
        out = proc.stdout + ("\n--- stderr ---\n" + proc.stderr if proc.stderr else "")
        code = proc.returncode
        status = "ok" if code == 0 else f"exit_{code}"
    except subprocess.TimeoutExpired as e:
        out = (e.stdout.decode() if isinstance(e.stdout, bytes) else (e.stdout or "")) + "\n[timed out]"
        status = "timeout"
    (out_dir / f"{run_id}.txt").write_text(out, encoding="utf-8")
    metric, feasible = None, "yes"
    if status == "ok":
        metric = parse_metric(out, cfg["metric_regex"])
        if metric is None:
            status = "unparsed"
        if cfg.get("feasible_regex"):
            feasible = "yes" if re.search(cfg["feasible_regex"], out, re.MULTILINE) else "no"
    return status, metric, feasible, round(time.time() - t0, 3)


def evaluate(cfg, log, out_dir, params, design_id, phase, splits):
    """Run every seed on every split not already in the log.

    Return (mean, [values], failed, crashed). failed is true for any crash, timeout, parse
    failure or constraint violation. crashed is true only for a run that points at the harness
    (a non-ok status); a constraint violation is a design that is simply not an improvement.
    """
    vals, failed, crashed = [], False, False
    for split in splits:
        for seed in cfg["seeds"]:
            row = log.done(params, split, seed)
            if row is None:
                run_id = f"r{len(log.rows):05d}"
                status, metric, feasible, secs = run_once(cfg, params, split, seed, out_dir, run_id)
                row = dict(run_id=run_id, design_id=design_id, phase=phase, split=split, seed=seed,
                           params=design_key(params), status=status,
                           metric="" if metric is None else repr(metric), feasible=feasible, seconds=secs)
                log.add(row)
            if row["status"] != "ok":
                failed = crashed = True
            elif row["feasible"] != "yes" or row["metric"] == "":
                failed = True
            else:
                vals.append(float(row["metric"]))
    return (statistics.fmean(vals) if vals and not failed else None), vals, failed, crashed


def better(cfg, new, old, min_delta):
    if old is None:
        return new is not None
    if new is None:
        return False
    return new < old - min_delta if cfg["objective"] == "minimize" else new > old + min_delta


def sweep(cfg_path):
    cfg = load_config(cfg_path)
    test_parser(cfg)
    work = Path(cfg.get("workdir", "sweep_out"))
    out_dir = work / "outputs"
    out_dir.mkdir(parents=True, exist_ok=True)
    log = Log(work / "sweep_log.csv")
    start = time.time()

    # Step 0: the baseline, first, on the tuning splits.
    base = dict(cfg["baseline"])
    best, best_val = dict(base), None
    base_mean, base_vals, base_failed, _ = evaluate(cfg, log, out_dir, base, 0, "baseline", cfg["tune_splits"])
    if base_failed or base_mean is None:
        raise SystemExit("baseline failed or was infeasible; fix the program, the parser or the baseline before searching")
    best_val = base_mean
    seen = {design_key(base)}
    designs, since_gain, crashes, stop = 0, 0, 0, "grid exhausted"

    def over_budget():
        if time.time() - start > cfg.get("wall_clock_s", 7200):
            return "wall clock"
        if designs >= cfg.get("max_designs", 30):
            return "max designs"
        if since_gain >= cfg.get("patience", 8):
            return "patience"
        return None

    changed = True
    while changed and not stop.startswith(("wall", "max", "pat", "harness")):
        changed = False
        for pname, values in cfg["parameters"].items():
            for v in values:
                cand = {**best, pname: v}
                k = design_key(cand)
                if k in seen:
                    continue
                reason = over_budget()
                if reason:
                    stop = reason
                    break
                seen.add(k)
                designs += 1
                mean, vals, failed, crashed = evaluate(cfg, log, out_dir, cand, designs, "search", cfg["tune_splits"])
                if crashed:
                    crashes += 1
                    since_gain += 1
                    if crashes >= 3:
                        stop = "harness suspect: 3 crashed, timed-out or unparsed designs in a row"
                        break
                    continue
                crashes = 0
                if failed:      # a constraint violation: never an improvement, not a harness fault
                    since_gain += 1
                    continue
                if better(cfg, mean, best_val, cfg.get("min_delta", 0.0)):
                    best, best_val, since_gain, changed = cand, mean, 0, True
                else:
                    since_gain += 1
            if stop.startswith(("wall", "max", "pat", "harness")):
                break

    # Held-out check: baseline and best, same seeds, splits the search never saw.
    h_base, hb_vals, hb_failed, _ = evaluate(cfg, log, out_dir, base, 0, "heldout", cfg["heldout_splits"])
    h_best, hv_vals, hv_failed, _ = evaluate(cfg, log, out_dir, best, designs, "heldout", cfg["heldout_splits"])
    sd = statistics.stdev(base_vals) if len(base_vals) > 1 else float("nan")
    summary = {
        "name": cfg.get("name"), "objective": cfg["objective"], "stopped_because": stop, "designs_tried": designs,
        "baseline": base, "baseline_tune_mean": base_mean, "baseline_tune_sd_across_runs": sd,
        "best": best, "best_tune_mean": best_val,
        "baseline_heldout_mean": h_base, "best_heldout_mean": h_best,
        "heldout_failed": bool(hb_failed or hv_failed),
        "improved_on_heldout": (not (hb_failed or hv_failed)) and better(cfg, h_best, h_base, 0.0),
    }
    (work / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return summary


TOY = '''import argparse, math, random, sys
p = argparse.ArgumentParser()
p.add_argument("--a", type=float); p.add_argument("--b", type=float)
p.add_argument("--seed", type=int); p.add_argument("--split")
x = p.parse_args()
if x.a == 0:
    sys.exit(3)
rng = random.Random(x.seed * 1000 + (7 if x.split == "heldout" else 0))
shift = 0.15 if x.split == "heldout" else 0.0
m = (x.a - 2.5) ** 2 + 10 * (x.b - 0.3) ** 2 + shift + rng.gauss(0, 0.02)
print("metric=%.6f" % m)
print("feasible=%s" % ("yes" if x.a < 9 else "no"))
'''


def selftest():
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        (d / "toy.py").write_text(TOY)
        cfg = {
            "name": "toy", "command": [sys.executable, "-I", str(d / "toy.py"), "--a", "{a}", "--b", "{b}", "--seed", "{seed}", "--split", "{split}"],
            "metric_regex": r"^metric=(-?[0-9.eE+-]+)$", "feasible_regex": r"^feasible=yes$",
            "parser_samples": [{"text": "x\nmetric=1.5\ny", "expect": 1.5}],
            "objective": "minimize", "parameters": {"a": [0, 1, 2, 3, 4], "b": [0.1, 0.3, 0.5]},
            "baseline": {"a": 1, "b": 0.5}, "seeds": [11, 12, 13], "tune_splits": ["tune"], "heldout_splits": ["heldout"],
            "timeout_s": 20, "max_designs": 30, "patience": 20, "min_delta": 0.0, "wall_clock_s": 300, "workdir": str(d / "out"),
        }
        (d / "cfg.json").write_text(json.dumps(cfg))
        s = sweep(d / "cfg.json")
        rows = list(csv.DictReader(open(d / "out" / "sweep_log.csv")))
        assert rows[0]["phase"] == "baseline", "baseline must be the first logged run"
        assert any(r["status"] == "exit_3" for r in rows), "the crashing design (a=0) must be logged, not skipped"
        assert s["best"]["a"] in (2, 3) and s["best"]["b"] == 0.3, s["best"]
        assert s["improved_on_heldout"], "best should still beat baseline on held-out splits"
        n = len(rows)
        s2 = sweep(d / "cfg.json")        # resume: every run is already in the log
        assert len(list(csv.DictReader(open(d / "out" / "sweep_log.csv")))) == n, "resume re-ran logged runs"
        assert s2["best"] == s["best"]
        # a parser that returns a number for nothing is refused
        bad = dict(cfg, metric_regex=r"(\d*)", workdir=str(d / "out2"))
        (d / "bad.json").write_text(json.dumps(bad))
        try:
            sweep(d / "bad.json")
        except SystemExit as e:
            assert "parser" in str(e)
        else:
            raise AssertionError("a loose parser regex was accepted")
        # an unsafe value is refused before any process starts
        unsafe = dict(cfg, parameters={"a": ["1; echo hi"], "b": [0.5]}, baseline={"a": "1; echo hi", "b": 0.5}, workdir=str(d / "out3"))
        (d / "unsafe.json").write_text(json.dumps(unsafe))
        try:
            sweep(d / "unsafe.json")
        except SystemExit as e:
            assert "characters outside" in str(e)
        else:
            raise AssertionError("an unsafe argument value was accepted")
        # three infeasible designs in a row must not stop the search before a feasible better one
        toy2 = TOY.replace('x.a < 9', 'x.a == 1 or x.a >= 8').replace('(x.a - 2.5) ** 2', '(x.a - 8) ** 2').replace('if x.a == 0:\n    sys.exit(3)\n', '')
        (d / "toy2.py").write_text(toy2)
        inf = dict(cfg, command=[sys.executable, "-I", str(d / "toy2.py"), "--a", "{a}", "--b", "{b}", "--seed", "{seed}", "--split", "{split}"],
                   parameters={"a": [1, 2, 3, 4, 8], "b": [0.3]}, baseline={"a": 1, "b": 0.3},
                   seeds=[11], workdir=str(d / "out4"))
        (d / "inf.json").write_text(json.dumps(inf))
        s3 = sweep(d / "inf.json")
        assert s3["best"]["a"] == 8, ("search stopped at infeasible designs", s3["stopped_because"], s3["best"])
        assert not s3["stopped_because"].startswith("harness"), s3["stopped_because"]
    print("selftest: 10 checks passed")


if __name__ == "__main__":
    if len(sys.argv) == 2 and sys.argv[1] == "selftest":
        selftest()
    elif len(sys.argv) == 3 and sys.argv[1] == "run":
        sweep(sys.argv[2])
    else:
        print(__doc__)
        sys.exit(2)

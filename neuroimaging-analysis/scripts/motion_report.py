#!/usr/bin/env python3
"""Summarise head motion in fMRIPrep confounds files.

Reads one or more fMRIPrep ``*_desc-confounds_timeseries.tsv`` files, marks a
volume as censored when its framewise displacement is above a cutoff (or when
fMRIPrep flagged it as a non-steady-state volume), and prints, per run, the
number and fraction of volumes lost, the mean framewise displacement, the
longest stretch of clean volumes, and whether the run passes exclusion rules
that you set in advance.

Only the standard library is used. The cutoff and rules are conventions: fix
them in the analysis plan before looking at outcomes and apply them to every
group alike.

Example:
    python3 -I motion_report.py --fd-threshold 0.5 --max-censored-fraction 0.2 \
        --min-clean-volumes 100 sub-01_task-x_desc-confounds_timeseries.tsv
"""
import argparse
import csv
import json
import math
import sys

FD = "framewise_displacement"


def parse_float(text):
    """Return a float, or None for the n/a that fMRIPrep writes for volume one."""
    text = text.strip()
    if text == "" or text.lower() in ("n/a", "na", "nan"):
        return None
    try:
        value = float(text)
    except ValueError:
        raise ValueError(f"not a number: {text!r}")
    if math.isnan(value) or math.isinf(value):
        return None
    return value


def read_confounds(path):
    with open(path, newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        if reader.fieldnames is None or FD not in reader.fieldnames:
            raise ValueError(f"{path}: no {FD} column; is this an fMRIPrep confounds file?")
        nonsteady = [c for c in reader.fieldnames if c.startswith("non_steady_state_outlier")]
        fd, steady_flag = [], []
        for number, row in enumerate(reader, start=2):
            try:
                fd.append(parse_float(row[FD]))
                flag = False
                for column in nonsteady:
                    cell = parse_float(row[column] or "")
                    if cell is not None and cell > 0:
                        flag = True
                steady_flag.append(flag)
            except ValueError as error:
                raise ValueError(f"{path} line {number}: {error}")
    if not fd:
        raise ValueError(f"{path}: no data rows")
    return fd, steady_flag


def longest_run(clean):
    best = current = 0
    for ok in clean:
        current = current + 1 if ok else 0
        best = max(best, current)
    return best


def summarise(path, threshold, max_fraction, min_clean, use_steady):
    fd, steady = read_confounds(path)
    n = len(fd)
    censored = []
    for value, flag in zip(fd, steady):
        over = value is not None and value > threshold
        censored.append(over or (use_steady and flag))
    clean = [not c for c in censored]
    values = [v for v in fd if v is not None]
    kept = sum(clean)
    lost = n - kept
    fraction = lost / n
    reasons = []
    if fraction > max_fraction:
        reasons.append(f"censored fraction {fraction:.3f} above {max_fraction}")
    if kept < min_clean:
        reasons.append(f"{kept} clean volumes, fewer than {min_clean}")
    return {
        "file": path,
        "volumes": n,
        "censored": lost,
        "censored_fraction": round(fraction, 4),
        "mean_fd_mm": round(sum(values) / len(values), 4) if values else None,
        "max_fd_mm": round(max(values), 4) if values else None,
        "longest_clean_stretch": longest_run(clean),
        "pass": not reasons,
        "reasons": reasons,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("files", nargs="+", help="fMRIPrep confounds TSV files")
    parser.add_argument("--fd-threshold", type=float, default=0.5,
                        help="censor volumes with framewise displacement above this many mm (default 0.5)")
    parser.add_argument("--max-censored-fraction", type=float, default=0.2,
                        help="exclude a run when more than this fraction is censored (default 0.2)")
    parser.add_argument("--min-clean-volumes", type=int, default=0,
                        help="exclude a run with fewer clean volumes than this (default 0)")
    parser.add_argument("--ignore-non-steady-state", action="store_true",
                        help="do not censor fMRIPrep's non_steady_state_outlier volumes")
    parser.add_argument("--json", action="store_true", help="print JSON instead of a table")
    args = parser.parse_args(argv)
    if args.fd_threshold <= 0 or not 0 <= args.max_censored_fraction <= 1 or args.min_clean_volumes < 0:
        parser.error("thresholds out of range")

    results, failed = [], False
    for path in args.files:
        try:
            results.append(summarise(path, args.fd_threshold, args.max_censored_fraction,
                                     args.min_clean_volumes, not args.ignore_non_steady_state))
        except (OSError, ValueError) as error:
            print(f"error: {error}", file=sys.stderr)
            failed = True
    if args.json:
        print(json.dumps(results, indent=2))
    elif results:
        print(f"{'file':40} {'vols':>5} {'cens':>5} {'frac':>6} {'meanFD':>7} {'longest':>8}  result")
        for r in results:
            name = r["file"][-40:]
            verdict = "ok" if r["pass"] else "EXCLUDE: " + "; ".join(r["reasons"])
            mean_fd = "n/a" if r["mean_fd_mm"] is None else f"{r['mean_fd_mm']:.3f}"
            print(f"{name:40} {r['volumes']:>5} {r['censored']:>5} {r['censored_fraction']:>6.3f} "
                  f"{mean_fd:>7} {r['longest_clean_stretch']:>8}  {verdict}")
    return 2 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""One-sample sign-flip permutation test across many features.

Input is a CSV with one row per participant and one column per feature
(regions, graph edges, time points, ...), a header row naming the features,
and optionally an id column. For each feature it tests whether the mean across
participants differs from a value (default 0) and reports:

  t         one-sample t statistic
  p_unc     uncorrected permutation p value
  p_fwe     family-wise error corrected p value (maximum |t| over features)
  q_fdr     Benjamini-Hochberg false discovery rate adjusted p value

Randomly flipping the sign of each participant's centred values is valid when
the values are symmetric around the tested value under the null hypothesis.
That is a real assumption: check it, and use a label-permutation test for
two-group designs. The observed data count as one permutation, so the smallest
possible p value is 1 / (n_perm + 1), so the false discovery rate step can reject
nothing unless (n_perm + 1) is larger than the number of features divided by the
level you want; raise --n-perm when you have many features. Requires NumPy.

Example:
    python3 -I signflip_maxt.py edges.csv --id-col subject --n-perm 5000 --seed 1
"""
import argparse
import csv
import sys

import numpy as np


def read_table(path, id_col):
    with open(path, newline="") as handle:
        rows = list(csv.reader(handle))
    if len(rows) < 3:
        raise ValueError("need a header row and at least two participants")
    header, body = rows[0], rows[1:]
    keep = list(range(len(header)))
    if id_col is not None:
        if id_col not in header:
            raise ValueError(f"id column {id_col!r} not in header")
        keep.remove(header.index(id_col))
    names = [header[i] for i in keep]
    data = np.empty((len(body), len(keep)))
    for r, row in enumerate(body):
        if len(row) != len(header):
            raise ValueError(f"line {r + 2}: expected {len(header)} fields, found {len(row)}")
        for c, i in enumerate(keep):
            try:
                data[r, c] = float(row[i])
            except ValueError:
                raise ValueError(f"line {r + 2}, column {header[i]!r}: not a number: {row[i]!r}")
    if not np.all(np.isfinite(data)):
        raise ValueError("missing or non-finite values; remove or impute them before testing")
    return names, data


def t_stats(centred_signed):
    n = centred_signed.shape[0]
    mean = centred_signed.mean(axis=0)
    sd = centred_signed.std(axis=0, ddof=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        t = mean / (sd / np.sqrt(n))
    return np.where(sd > 0, t, 0.0)  # a constant feature carries no evidence


def bh_adjust(p):
    order = np.argsort(p)
    ranked = p[order] * len(p) / (np.arange(len(p)) + 1)
    ranked = np.minimum.accumulate(ranked[::-1])[::-1]
    out = np.empty_like(p)
    out[order] = np.minimum(ranked, 1.0)
    return out


def signflip_maxt(data, mu=0.0, n_perm=5000, seed=0, chunk=250):
    x = data - mu
    n, k = x.shape
    observed = t_stats(x)
    abs_obs = np.abs(observed)
    rng = np.random.default_rng(seed)
    exceed_unc = np.ones(k)       # the observed data count once
    exceed_fwe = np.ones(k)
    done = 0
    while done < n_perm:
        m = min(chunk, n_perm - done)
        for _ in range(m):
            signs = rng.choice((-1.0, 1.0), size=n)
            t = np.abs(t_stats(x * signs[:, None]))
            exceed_unc += t >= abs_obs
            exceed_fwe += t.max() >= abs_obs
        done += m
    p_unc = exceed_unc / (n_perm + 1)
    p_fwe = exceed_fwe / (n_perm + 1)
    return observed, p_unc, p_fwe, bh_adjust(p_unc)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("csv", help="participants by features table")
    parser.add_argument("--id-col", help="name of an identifier column to ignore")
    parser.add_argument("--mu", type=float, default=0.0, help="value under the null (default 0)")
    parser.add_argument("--n-perm", type=int, default=5000, help="permutations (default 5000)")
    parser.add_argument("--seed", type=int, default=0, help="random seed (default 0)")
    parser.add_argument("--alpha", type=float, default=0.05, help="level for the summary line")
    args = parser.parse_args(argv)
    if args.n_perm < 100:
        parser.error("use at least 100 permutations")
    try:
        names, data = read_table(args.csv, args.id_col)
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    t, p_unc, p_fwe, q = signflip_maxt(data, args.mu, args.n_perm, args.seed)
    print("feature,t,p_unc,p_fwe,q_fdr")
    for i, name in enumerate(names):
        print(f"{name},{t[i]:.4f},{p_unc[i]:.5f},{p_fwe[i]:.5f},{q[i]:.5f}")
    print(f"# participants={data.shape[0]} features={data.shape[1]} n_perm={args.n_perm} seed={args.seed}",
          file=sys.stderr)
    print(f"# features with p_fwe < {args.alpha}: {int((p_fwe < args.alpha).sum())}; "
          f"with q_fdr < {args.alpha}: {int((q < args.alpha).sum())}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())

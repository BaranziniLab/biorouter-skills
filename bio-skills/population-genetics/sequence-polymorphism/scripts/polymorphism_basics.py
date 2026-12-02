#!/usr/bin/env python3
"""Basic polymorphism panel for one aligned FASTA file.

Columns holding a gap or any symbol other than A, C, G, T (either case) in any sequence are excluded
(complete deletion) and counted. Reads one file, writes JSON to standard output, writes no file,
makes no network call. Exit 0: a result was written. Exit 2: the input was refused.
Written for Biorouter (Apache-2.0). Research use only.
"""
import argparse
import json
import math
import sys
from itertools import combinations

MAX_SEQS = 500
MAX_LEN = 5_000_000
MAX_BYTES = 64 * 1024 * 1024


class Refused(Exception):
    pass


def read_fasta(path, max_seqs, max_len):
    with open(path, "r", encoding="utf-8", errors="strict") as fh:
        text = fh.read(MAX_BYTES + 1)
    if len(text) > MAX_BYTES:
        raise Refused("input is larger than 64 MiB")
    names, seqs = [], []
    for line in text.splitlines():
        if line.startswith(">"):
            names.append(line[1:].strip())
            seqs.append([])
        elif line.strip():
            if not seqs:
                raise Refused("sequence text before the first header")
            seqs[-1].append(line.strip())
            if sum(len(x) for x in seqs[-1]) > max_len:
                raise Refused(f"a sequence is longer than {max_len} sites; pass --max-length to raise the limit")
        if len(names) > max_seqs:
            raise Refused(f"more than {max_seqs} sequences; pass --max-sequences to raise the limit")
    seqs = ["".join(s).upper() for s in seqs]
    if len(seqs) < 2:
        raise Refused("at least two sequences are needed")
    if any(not n for n in names) or len(set(names)) != len(names):
        raise Refused("sequence names must be non-empty and unique")
    if len({len(s) for s in seqs}) != 1:
        raise Refused("sequences differ in length: the input is not aligned")
    if not seqs[0]:
        raise Refused("empty sequences")
    return seqs


def tajima_constants(n):
    a1 = sum(1.0 / i for i in range(1, n))
    a2 = sum(1.0 / (i * i) for i in range(1, n))
    b1 = (n + 1) / (3.0 * (n - 1))
    b2 = 2.0 * (n * n + n + 3) / (9.0 * n * (n - 1))
    c1 = b1 - 1.0 / a1
    c2 = b2 - (n + 2) / (a1 * n) + a2 / (a1 * a1)
    e1 = c1 / a1
    e2 = c2 / (a1 * a1 + a2)
    return a1, a2, e1, e2


def analyse(seqs):
    n, length = len(seqs), len(seqs[0])
    used, excl = [], 0
    for j in range(length):
        col = [s[j] for s in seqs]
        if all(c in "ACGT" for c in col):
            used.append(col)
        else:
            excl += 1
    out = {"n_sequences": n, "alignment_length": length, "sites_used": len(used), "sites_excluded": excl,
           "missing_data_rule": "complete deletion: a column with a gap or a non-ACGT symbol in any sequence is excluded"}
    if not used:
        raise Refused("no column is free of gaps and ambiguity")
    seg = [c for c in used if len(set(c)) > 1]
    S = len(seg)
    eta = sum(len(set(c)) - 1 for c in seg)
    pair_diffs = 0
    for c in seg:
        counts = {}
        for x in c:
            counts[x] = counts.get(x, 0) + 1
        total_pairs = n * (n - 1) // 2
        same = sum(v * (v - 1) // 2 for v in counts.values())
        pair_diffs += total_pairs - same
    k = pair_diffs / (n * (n - 1) / 2)
    pi = k / len(used)
    hap = {}
    for i in range(n):
        h = "".join(c[i] for c in used)
        hap[h] = hap.get(h, 0) + 1
    hd = (n / (n - 1)) * (1.0 - sum((v / n) ** 2 for v in hap.values()))
    a1, _a2, e1, e2 = tajima_constants(n)
    theta_total = S / a1
    out.update({"S": S, "Eta": eta, "haplotypes": len(hap), "Hd": hd, "k": k, "pi": pi,
                "theta_W_per_site": theta_total / len(used)})
    if n < 4 or S == 0:
        out["Tajima_D"] = None
        out["Tajima_D_note"] = "undefined: " + ("fewer than four sequences (the variance is zero)" if n < 4 else "no segregating site")
    else:
        var = e1 * S + e2 * S * (S - 1)
        out["Tajima_D"] = (k - theta_total) / math.sqrt(var) if var > 0 else None
        if var <= 0:
            out["Tajima_D_note"] = "undefined: the variance is not positive"
    out["research_use_only"] = True
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(allow_abbrev=False, description=__doc__.splitlines()[0])
    ap.add_argument("--input", required=True, help="path of one aligned FASTA file")
    ap.add_argument("--max-sequences", type=int, default=MAX_SEQS)
    ap.add_argument("--max-length", type=int, default=MAX_LEN)
    args = ap.parse_args(argv)
    try:
        seqs = read_fasta(args.input, args.max_sequences, args.max_length)
        result = analyse(seqs)
    except (OSError, UnicodeDecodeError, Refused) as e:
        print(json.dumps({"error": "input refused", "detail": str(e)[:200]}), file=sys.stderr)
        return 2
    json.dump(result, sys.stdout, indent=2, sort_keys=True)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

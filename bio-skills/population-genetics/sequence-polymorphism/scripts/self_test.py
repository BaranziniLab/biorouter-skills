#!/usr/bin/env python3
"""Self-test of polymorphism_basics.py on invented alignments. Prints PASS or exits 1."""
import json
import math
import os
import subprocess
import sys
import tempfile
from fractions import Fraction
from itertools import combinations

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import polymorphism_basics as pb  # noqa: E402


def close(a, b, tol=1e-12):
    return abs(a - b) <= tol


def brute(seqs):
    """Independent brute-force version: pairwise differences over fully ACGT columns."""
    cols = [j for j in range(len(seqs[0])) if all(s[j] in "ACGT" for s in seqs)]
    n = len(seqs)
    diffs = sum(sum(a[j] != b[j] for j in cols) for a, b in combinations(seqs, 2))
    k = Fraction(diffs, n * (n - 1) // 2)
    S = sum(len({s[j] for s in seqs}) > 1 for j in cols)
    return len(cols), S, k


def main():
    # harmonic constants: a1 for n = 10 is 2.828968..., a2 is 1.539768...
    a1, a2, _, _ = pb.tajima_constants(10)
    assert close(a1, 2.8289682539682537) and close(a2, 1.5397677311665408)

    # hand-worked example: 4 sequences, 4 sites, 2 segregating
    seqs = ["AAAA", "AAAT", "AACT", "AACA"]
    r = pb.analyse(seqs)
    # columns: 1 AAAA, 2 AAAA, 3 AACC, 4 ATTA, so columns 3 and 4 segregate
    assert r["S"] == 2 and r["Eta"] == 2 and r["sites_used"] == 4
    # pairwise differences: s1-s2 1, s1-s3 2, s1-s4 1, s2-s3 1, s2-s4 2, s3-s4 1 = 8 over 6 pairs
    assert close(r["k"], 8 / 6) and close(r["pi"], 8 / 6 / 4)
    assert r["haplotypes"] == 4 and close(r["Hd"], 1.0)
    a1n, _, e1, e2 = pb.tajima_constants(4)
    assert close(a1n, 1 + 1 / 2 + 1 / 3)
    expect_d = (8 / 6 - 2 / a1n) / math.sqrt(e1 * 2 + e2 * 2 * 1)
    assert close(r["Tajima_D"], expect_d)

    # undefined cases are None, never zero
    assert pb.analyse(["ACGT"] * 4)["Tajima_D"] is None
    assert pb.analyse(["AAAA", "AAAT", "AACT"])["Tajima_D"] is None

    # gaps and ambiguity: complete deletion, counted
    r = pb.analyse(["AC-T", "ACGT", "ANGT", "ACGA"])
    assert r["sites_excluded"] == 2 and r["sites_used"] == 2 and r["S"] == 1

    # a multiallelic column counts once in S and by alleles - 1 in Eta
    r = pb.analyse(["A", "C", "G", "T"])
    assert r["S"] == 1 and r["Eta"] == 3

    # the invented example against the brute-force version
    ex = os.path.join(HERE, "..", "examples", "invented_alignment.fas")
    seqs = pb.read_fasta(ex, 100, 1000)
    r = pb.analyse(seqs)
    used, S, k = brute(seqs)
    assert r["sites_used"] == used and r["S"] == S and close(r["k"], float(k))
    assert r["n_sequences"] == 8 and r["S"] == 4

    # refusals
    def refused(text, **kw):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "x.fas")
            open(p, "w").write(text)
            try:
                pb.analyse(pb.read_fasta(p, kw.get("ms", 500), kw.get("ml", 1000)))
            except pb.Refused:
                return True
            return False
    assert refused(">a\nACGT\n>b\nACG\n")
    assert refused(">a\nACGT\n>a\nACGA\n")
    assert refused(">a\nACGT\n")
    assert refused("ACGT\n>a\nACGT\n")
    assert refused(">a\nACGT\n>b\nACGT\n>c\nACGT\n", ms=2)
    assert refused(">a\nACGTACGT\n>b\nACGTACGT\n", ml=4)
    assert refused(">a\nNNNN\n>b\nNNNN\n")

    p = subprocess.run([sys.executable, "-I", os.path.join(HERE, "polymorphism_basics.py"), "--input", ex], capture_output=True, text=True)
    assert p.returncode == 0, p.stderr
    out = json.loads(p.stdout)
    assert out["S"] == 4 and out["research_use_only"] is True
    p = subprocess.run([sys.executable, "-I", os.path.join(HERE, "polymorphism_basics.py"), "--input", os.path.join(HERE, "missing.fas")], capture_output=True, text=True)
    assert p.returncode == 2
    print("PASS")


if __name__ == "__main__":
    main()

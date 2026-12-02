#!/usr/bin/env python3
"""Self-test of the three scripts on invented data. Prints PASS or the first failure.

  python3 -I self_test.py

The central check is the disclosure invariant: after suppression, no row,
column or total of a published table has exactly one suppressed cell, so no
suppressed count can be solved by subtraction. It is tried on 2,000 random
tables with a fixed seed.
"""
import csv
import importlib.util
import math
import os
import random
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run(script, *args):
    p = subprocess.run([sys.executable, "-I", os.path.join(HERE, script)] + list(args),
                       capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


def check(cond, msg):
    if not cond:
        print("FAIL: " + msg)
        sys.exit(1)


def test_invariant():
    eq = load("equity_table")
    rng = random.Random(20261201)
    for _ in range(2000):
        k = rng.choice([1, 2])
        la = ["a%d" % i for i in range(rng.randint(2, 6))]
        lb = ["b%d" % i for i in range(rng.randint(2, 4))]
        cells = {}
        for a in la:
            for b in (lb if k == 2 else [None]):
                n = rng.choice([0, 1, 3, 8, 11, 12, 20, 50, 400])
                e = rng.randint(0, n)
                cells[(a,) + ((b,) if k == 2 else ())] = [n, e]
        levels, table = eq.build(cells, k)
        t = rng.choice([5, 11, 20])
        zero = rng.random() < 0.3
        status = eq.suppress(table, levels, k, t, zero)
        check(not eq.recoverable_lines(status, levels, k), "a suppressed cell is solvable by subtraction")
        for key, (n, e) in table.items():
            if eq.is_small(n, e, t, zero):
                check(key in status, "a small cell was shown")
            if key not in status:
                check(not eq.is_small(n, e, t, zero), "a shown cell is small")
    print("ok: 2000 random tables hold the invariant")


def test_stats():
    eq = load("equity_table")
    p, lo, hi = eq.wilson(50, 200)
    check(abs(p - 0.25) < 1e-12 and lo < p < hi, "wilson")
    d, lo, hi = eq.newcombe_diff(30, 100, 20, 100)
    check(abs(d - 0.10) < 1e-12 and lo < 0.10 < hi, "newcombe")
    rr, lo, hi = eq.log_ratio(30, 100, 20, 100)
    check(abs(rr - 1.5) < 1e-12 and lo < 1.5 < hi, "ratio")
    iq = load("inequality_measures")
    check(abs(iq.gini([(5, 1)] * 10)) < 1e-12, "gini of equal values is 0")
    check(abs(iq.gini([(1, 1), (2, 1), (3, 1), (4, 1)]) - 0.25) < 1e-12, "gini of 1,2,3,4 is 0.25")
    check(abs(iq.theil([(5, 1)] * 10)) < 1e-12, "theil of equal values is 0")
    # tail size counts rows, not weights: one heavy row can be a whole tail
    heavy = [(1000.0, 1000.0)] + [(float(i + 1), 1.0) for i in range(99)]
    check(iq.tail_rows(heavy, 0.10, True) == 1, "a heavy top row must count as a one-person tail")
    check(iq.tail_rows([(float(i), 1.0) for i in range(100)], 0.10, True) == 10, "equal weights: 10 rows in a 10% tail")
    print("ok: interval, ratio, Gini and Theil checks")


def test_scripts(tmp):
    # a person-level file is refused by the table tool
    pl = os.path.join(tmp, "persons.csv")
    with open(pl, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["group", "n", "events"])
        for i in range(30):
            w.writerow(["g%d" % (i % 3), 1, i % 2])
    rc, out, err = run("equity_table.py", pl, "--group", "group")
    check(rc == 2 and "person-level" in err, "person-level counts file was not refused")
    # the table tool prints no suppressed count
    ag = os.path.join(tmp, "agg.csv")
    with open(ag, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["grp", "n", "events"])
        w.writerows([["x", 4321, 1234], ["y", 987, 321], ["z", 7, 3], ["w", 6, 2]])
    rc, out, err = run("equity_table.py", ag, "--group", "grp")
    check(rc == 0, "table run failed: " + err)
    rows = list(csv.DictReader(out.splitlines()))
    hidden = [r for r in rows if r["status"] != "shown"]
    check({r["grp"] for r in hidden} >= {"z", "w"}, "small groups were not suppressed")
    check(all(r["n"] == "" and r["rate_per_100"] == "" for r in hidden), "a suppressed row carries values")
    # the overall row must not make a lone suppressed cell solvable
    check(len(hidden) >= 2, "a single suppressed group left in a one-way table")
    # profile tool prints no row values
    pf = os.path.join(tmp, "p.csv")
    with open(pf, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["patient_name", "age", "dx"])
        for i in range(40):
            w.writerow(["SENTINEL_PERSON_%d" % i, 20 + i, "d%d" % (i % 2)])
        w.writerow(["SENTINEL_PERSON_X", 99, "rare"])
    rc, out, err = run("profile_columns.py", pf)
    check(rc == 0 and "SENTINEL" not in out and "99" not in out.replace("rows: 41", ""), "profile printed a row value")
    check("identifier" in out, "identifier-like column was not flagged")
    # profile tool: no hidden count can be computed from the printed output
    import re
    for cols in ([("A", 40), ("B", 2), ("C", 1), ("", 0)], [("A", 40), ("B", 30), ("", 3)],
                 [("A", 40), ("B", 30), ("C", 2), ("", 0)], [("A", 40), ("B", 30), ("", 0)],
                 [("A", 25), ("B", 20), ("C", 15), ("", 5)], [("A", 40), ("B", 5), ("", 5)]):
        fp = os.path.join(tmp, "q.csv")
        with open(fp, "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["grp"])
            for lv, c in cols:
                w.writerows([[lv]] * c)
        rc, out, err = run("profile_columns.py", fp)
        check(rc == 0, "profile run failed: " + err)
        n = int(re.search(r"rows: (\d+)", out).group(1))
        lines = out.split("- grp:")[1].splitlines()
        shown = [int(x.rsplit(": ", 1)[1]) for x in lines[1:] if x.startswith("    ") and "combined" not in x]
        comb = [x.rsplit(": ", 1)[1] for x in lines[1:] if "combined" in x]
        head = lines[0]
        miss = re.search(r"missing (\S+)", head).group(1)
        remainder = n - sum(shown) - (int(miss) if miss.isdigit() else 0)
        hidden_cells = [c for lv, c in cols if lv == "" and c > 0 or lv != "" and c < 11]
        if comb and comb[0].isdigit():
            check(int(comb[0]) == remainder and int(comb[0]) >= 11, "combined line is not the exact pool, or is below the threshold")
        elif comb:
            check(False, "a combined pool below the threshold was printed with levels shown: " + out)
        else:
            check(remainder == 0, "a count is hidden but no combined line explains it")
        if miss == "counted":
            check(len(comb) == 1, "missing hidden without a combined line")
        # whatever the pool holds, it holds at least two cells, so no single cell equals the remainder
        check(len(hidden_cells) != 1 or comb, "a lone hidden cell is derivable")
    # inequality tool never prints a min or max and refuses a tiny pooled remainder
    iq = os.path.join(tmp, "inc.csv")
    rng = random.Random(3)
    with open(iq, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["reg", "inc"])
        for i in range(120):
            w.writerow(["N" if i % 2 else "S", round(rng.lognormvariate(3, 0.6) * 1000)])
        for i in range(3):
            w.writerow(["X", 5000000 + i])
    rc, out, err = run("inequality_measures.py", iq, "--value", "inc", "--group", "reg")
    check(rc == 2 and "merge them" in err, "a pooled remainder below the threshold was not refused")
    # one heavily weighted person must not unlock tail statistics
    hw = os.path.join(tmp, "heavy.csv")
    with open(hw, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["inc", "wt"])
        w.writerow([900000, 5000])
        for i in range(200):
            w.writerow([20000 + i * 50, 1])
    rc, out, err = run("inequality_measures.py", hw, "--value", "inc", "--weight", "wt")
    check(rc == 0 and "top and bottom shares: withheld" in out and "ratio 90/10: withheld" in out,
          "a tail made of one heavily weighted row was reported: " + out)
    check("900000" not in out, "a value was printed")
    # --report-zero with an empty cell must not crash (invented counts)
    zf = os.path.join(tmp, "zero.csv")
    with open(zf, "w", newline="") as fh:
        fh.write("group,n,events\nA,0,0\nB,50,0\nC,60,10\n")
    for extra in ([], ["--ordered"], ["--reference", "A"]):
        rc, out, err = run("equity_table.py", zf, "--group", "group", "--threshold", "11", "--report-zero", *extra)
        check(rc == 0 and "Traceback" not in err, "--report-zero with an empty cell failed: " + err)
        check("no observations" in out, "an empty cell was not labelled")
    print("ok: script behaviour checks")


def main():
    test_invariant()
    test_stats()
    with tempfile.TemporaryDirectory() as tmp:
        test_scripts(tmp)
    print("PASS")


if __name__ == "__main__":
    main()

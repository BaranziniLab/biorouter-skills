"""Does evening screen time on day t lower sleep quality on day t+1? (invented data)

Pre-registered before the first run.
Family A (confirmatory), m = 2:
  A1 screen-minutes (day t) against sleep-score (day t+1), exact circular-shift p.
  A2 the same with a late-bedtime indicator in place of screen-minutes.
Threshold: exact q < 0.10 counts as confirmed; 0.10 <= q or p < 0.06 only is a lead.
"""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "scripts" / "n_of_1"))

from perm_stats import bh, exact_circ_p

rng = np.random.default_rng(1)
n = 90
screen = rng.standard_normal(n)
sleep = [float(rng.standard_normal())] + [float(-0.5 * screen[i - 1] + rng.standard_normal()) for i in range(1, n)]
late = [float(v > 0.5) for v in screen]
tests = []
for label, pred in (("A1", [float(v) for v in screen]), ("A2", late)):
    r, p, pairs = exact_circ_p(pred[:-1], sleep[1:])
    tests.append({"h": label, "r": r, "p": p, "n": pairs, "exact": True})
bh(tests, m=2)
json.dump({"tests": tests, "n_days": n - 1, "caveats": ["one person, so the result describes that person only", "invented data with no trend; a real series needs the prewhitened check"]}, open(sys.argv[1] if len(sys.argv) > 1 else "results.json", "w"))

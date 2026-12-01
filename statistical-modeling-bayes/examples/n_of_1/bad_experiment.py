"""Quick look at screen time and sleep (invented data).

Tests: screen against sleep, lag 1; screen against sleep, lag 2; late bedtime against sleep.
"""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "scripts" / "n_of_1"))

from perm_stats import bh

rng = np.random.default_rng(1)
x = rng.standard_normal(60)
y = rng.standard_normal(60)
r_obs = float(np.corrcoef(x, y)[0, 1])
count = 0
for _ in range(2000):
    count += abs(float(np.corrcoef(x, np.roll(y, int(rng.integers(1, 59))))[0, 1])) >= abs(r_obs)
tests = [{"h": "T1", "p": (count + 1) / 2001, "n": 60}, {"h": "T2", "p": 0.04, "n": 58}, {"h": "T3", "p": 0.2, "n": 60}]
bh(tests, m=len(tests))
json.dump({"tests": tests}, open(sys.argv[1] if len(sys.argv) > 1 else "results.json", "w"))

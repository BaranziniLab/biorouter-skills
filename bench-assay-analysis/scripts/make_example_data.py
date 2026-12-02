# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy==2.5.5"]
# ///
"""Write the invented example data used by the tests and the worked examples.

    python3 -I make_example_data.py --out-dir ./example-data

Every value is invented. Files are noise-free (so the answer is known
exactly) unless the name ends in ``_noisy``, which use a fixed seed. The
script refuses to write into a folder that already holds files.
"""

from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path

_sys.path.insert(0, str(_Path(__file__).resolve().parent))

import argparse
import math
import os

import numpy as np


def w(path, header, rows):
    with open(path, "w", newline="") as fh:
        fh.write(header + "\n")
        for r in rows:
            fh.write(",".join(f"{v:.10g}" if isinstance(v, float) else str(v) for v in r) + "\n")


def hill(x, y0, yinf, c, h):
    return yinf + (y0 - yinf) / (1 + (x / c) ** h)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", required=True)
    a = ap.parse_args()
    d = a.out_dir
    if os.path.exists(d) and os.listdir(d):
        raise SystemExit("error: the output folder is not empty")
    os.makedirs(d, exist_ok=True)
    p = lambda n: os.path.join(d, n)
    # 1. dose-response, exact 4PL: y0 100, yinf 0, EC50 2.5, slope 1.2, half-log steps
    conc = [10 ** (k / 2) for k in range(-4, 6)]
    w(p("dose_response_exact.csv"), "concentration,response", [(c, hill(c, 100.0, 0.0, 2.5, 1.2)) for c in conc])
    # 2. dose-response, noisy (seed 1); R nls and confint give the reference values in references/known-answers.md
    rng = np.random.default_rng(1)
    x = 10 ** np.linspace(-3, 2, 10)
    y = hill(x, 100.0, 5.0, 0.8, 1.2) + rng.normal(0, 2, len(x))
    w(p("dose_response_noisy.csv"), "concentration,response", list(zip(x.tolist(), y.tolist())))
    # 3. two groups with parallel curves (EC50 1 and 4, slope 1, plateaus 100 and 0), small fixed offsets
    rng = np.random.default_rng(21)
    rows = []
    for g, c in (("A", 1.0), ("B", 4.0)):
        for xx in [10 ** (k / 2) for k in range(-4, 6)]:
            rows.append((xx, hill(xx, 100.0, 0.0, c, 1.0) + rng.normal(0, 1.0), g))
    w(p("dose_response_two_groups_noisy.csv"), "concentration,response,group", rows)
    # 4. synergy matrix: exact single agents, combinations at Bliss expectation plus 0.10
    def eff(dd, e, c, h):
        return e * (dd / c) ** h / (1 + (dd / c) ** h) if dd > 0 else 0.0
    rows = []
    for dd in (0.1, 0.3, 1, 3, 10, 30):
        rows.append((float(dd), 0.0, eff(dd, 0.9, 1.0, 1.5)))
        rows.append((0.0, float(dd), eff(dd, 1.0, 2.0, 1.0)))
    for aa in (0.3, 1.0, 3.0):
        for bb in (0.3, 1.0, 3.0):
            ea, eb = eff(aa, 0.9, 1.0, 1.5), eff(bb, 1.0, 2.0, 1.0)
            bl = ea + eb - ea * eb
            for off in (-0.01, 0.0, 0.01):
                rows.append((aa, bb, min(1.0, bl + 0.10 + off)))
    w(p("synergy_matrix.csv"), "dose_a,dose_b,effect", rows)
    # 5. Michaelis-Menten exact: Vmax 120, Km 10
    S = [0.5, 1, 2, 4, 8, 16, 32, 64]
    w(p("michaelis_menten_exact.csv"), "substrate,velocity", [(float(s), 120.0 * s / (10.0 + s)) for s in S])
    # 6. competitive inhibition: Vmax 120, Km 10, Ki 4, 1 percent noise (seed 5)
    rng = np.random.default_rng(5)
    rows = []
    for i in (0, 2, 5, 10):
        for s in S:
            rows.append((float(s), float(i), 120.0 * s / (10.0 * (1 + i / 4.0) + s) * (1 + rng.normal(0, 0.01))))
    w(p("inhibition_competitive_noisy.csv"), "substrate,inhibitor,velocity", rows)
    # 7. qPCR efficiency: exactly 100 percent (slope -3.321928)
    rows = [(10.0 ** k, 38.0 - math.log2(10) * k) for k in range(6) for _ in range(2)]
    w(p("qpcr_efficiency_exact.csv"), "quantity,cq", rows)
    # 8. qPCR ddCq: reference ACTB 18.0 everywhere, target IL6 25.0 (vehicle) and 23.0 (treated), 4 biological samples per group, 3 technical rows each
    rows = []
    for g, tcq in (("vehicle", 25.0), ("treated", 23.0)):
        for i in range(4):
            for gene, base in (("IL6", tcq), ("ACTB", 18.0)):
                for off in (-0.1, 0.0, 0.1):
                    rows.append((f"{g}{i + 1}", g, gene, base + off))
    w(p("qpcr_cq_exact.csv"), "sample,group,gene,cq", rows)
    # 9. geNorm candidates: A and B move together, C adds +-0.5 alternating, D random 0.8 SD (seed 8)
    rng = np.random.default_rng(8)
    rows = []
    for i in range(10):
        c = 0.4 * math.sin(i)
        dd = rng.normal(0, 0.8)
        for gene, v in (("A", 20 + c), ("B", 20 + c), ("C", 20 + c + (0.5 if i % 2 else -0.5)), ("D", 20 + dd)):
            rows.append((f"s{i + 1}", gene, v))
    w(p("genorm_candidates.csv"), "sample,gene,cq", rows)
    # 10. ELISA standards: exact increasing 4PL (y0 0.05 at zero, yinf 2.8, c 200, slope 1.1); lowest standard recovers at 2x so it fails
    def sig(xx):
        return hill(xx, 0.05, 2.8, 200.0, 1.1)
    std = [7.8, 15.6, 31.25, 62.5, 125.0, 250.0, 500.0, 1000.0, 2000.0]
    rows = []
    for cc in std:
        s = sig(2 * cc) if cc == 7.8 else sig(cc)
        rows += [(cc, s), (cc, s)]
    rows.append((0.0, 0.05))
    w(p("elisa_standards.csv"), "concentration,signal", rows)
    w(p("elisa_unknowns.csv"), "label,signal,dilution", [("u1", sig(100.0), 1), ("u2", sig(3.0), 1), ("u3", sig(1500.0), 2), ("u4", sig(1e6), 1)])
    # 11. 96-well plate: negative column 1 rows A-H = 100 +- fixed, positive column 12 = 1000 +- fixed, blanks, samples 15 percent low on the top and bottom rows
    rows = []
    neg = [97, 103, 99, 101, 98, 102, 100, 100]
    pos = [990, 1010, 1005, 995, 1000, 1000, 985, 1015]
    for r in range(8):
        for c in range(12):
            well = f"{chr(65 + r)}{c + 1}"
            if c == 0:
                rows.append((well, "negative", float(neg[r]), ""))
            elif c == 11:
                rows.append((well, "positive", float(pos[r]), ""))
            elif c == 1 and r in (0, 7):
                rows.append((well, "blank", 20.0, ""))
            else:
                edge = r in (0, 7)
                rows.append((well, "sample", 500.0 * (0.85 if edge else 1.0), f"set{c}"))
    w(p("plate_96.csv"), "well,type,value,set", rows)
    # 12. densitometry load series: linear to load 16, then compressing
    rows = [(float(l), v) for l, v in ((1, 100), (2, 200), (4, 400), (8, 800), (16, 1600), (32, 2000), (64, 2200))]
    w(p("blot_load_series.csv"), "load,intensity", rows)
    rows = []
    for g, tv in (("control", 1000.0), ("treated", 2000.0)):
        for i in range(4):
            rows.append((f"{g}{i + 1}", g, tv * (1 + 0.1 * (i - 1.5) / 1.5), 5000.0, "1"))
    w(p("blot_bands.csv"), "sample,group,target,normalizer,blot", rows)
    # 13. growth, exact modified Gompertz: N0 0.02, plateau 1.2, mu 0.5 per h, lag 3 h
    ln0, A, mu, lag = math.log(0.02), math.log(1.2 / 0.02), 0.5, 3.0
    rows = [(float(t), math.exp(ln0 + A * math.exp(-math.exp(mu * math.e / A * (lag - t) + 1)))) for t in range(0, 25)]
    w(p("growth_gompertz_exact.csv"), "time,od", rows)
    # 14. replicates: three biological units per group, three technical rows each
    rows = []
    vals = {"vehicle": [10.0, 12.0, 11.0], "treated": [20.0, 24.0, 22.0]}
    for g, vs in vals.items():
        for i, v in enumerate(vs):
            for off in (-0.5, 0.0, 0.5):
                rows.append((f"{g}{i + 1}", g, v + off, f"w{off}"))
    w(p("replicates_values.csv"), "unit,group,value,technical", rows)


if __name__ == "__main__":
    main()

# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy==2.5.5", "scipy==1.18.1"]
# ///
"""Two-drug combination reference models: Bliss, highest single agent (HSA),
Loewe additivity and the Loewe interaction index (the Chou-Talalay combination
index when Emax is fixed at 1).

Input CSV columns: ``dose_a``, ``dose_b`` (one unit each, 0 means the agent is
absent) and ``effect``; optional ``experiment``. ``--scale`` is required and
says what the effect column is, so percent viability is never read as a
fraction. Rows with both doses 0 are the untreated control and are not used.

The single-agent curves are fitted from the rows where the other agent is
absent, as effect = Emax * z / (1 + z), z = (dose / D50)**h, so effect is
assumed to be normalised to the untreated control (zero at zero dose). That is
an assumption of the Loewe and index calculations and it is written into the
output. All three reference models use the fitted single-agent curves.

ZIP is not implemented here: use a maintained package (SynergyFinder, R) and
report its settings. This script gives excess over each reference, an
interval from replicate wells when there are replicates, and refuses to call
a pair synergistic or antagonistic when there is no noise estimate.

    python3 -I synergy.py --input matrix.csv --scale fraction
    python3 -I synergy.py --input matrix.csv --scale viability-percent --emax 1
"""

from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path

_sys.path.insert(0, str(_Path(__file__).resolve().parent))

import argparse
import math

import numpy as np
from scipy import optimize, stats

import _common as C
import _fit as F


def to_fraction(value, scale):
    if scale == "fraction":
        return value
    if scale == "inhibition-percent":
        return value / 100.0
    if scale == "viability-percent":
        return 1.0 - value / 100.0
    raise ValueError(scale)


class Single:
    """effect = emax * z / (1 + z), z = (d / d50)**h"""

    def __init__(self, doses, effects, emax_fixed, label):
        lx = np.log10(doses)
        fixed = {"y0": 0.0}
        if emax_fixed is not None:
            fixed["yinf"] = emax_fixed
        self.label = label
        self.fit = F.fit(lx, np.asarray(effects), F.NAMES4, fixed)
        v = self.fit.values
        self.emax, self.d50l, self.h = v["yinf"], v["logc"], v["h"]
        self.dmin, self.dmax = float(np.min(doses)), float(np.max(doses))

    def effect(self, d):
        if d <= 0:
            return 0.0
        z = 10 ** (self.h * (math.log10(d) - self.d50l))
        return self.emax * z / (1 + z)

    def dose_for(self, e):
        """Dose giving effect e; inf when e is at or above the plateau; 0 at 0."""
        if e <= 0:
            return 0.0
        if (self.emax > 0 and e >= self.emax) or (self.emax < 0 and e <= self.emax):
            return math.inf
        z = e / (self.emax - e)
        if z <= 0:
            return math.inf
        return 10 ** (self.d50l + math.log10(z) / self.h)


def loewe_index(a, b, da, db, e):
    ta = 0.0 if da <= 0 else (da / a.dose_for(e) if math.isfinite(a.dose_for(e)) else 0.0)
    tb = 0.0 if db <= 0 else (db / b.dose_for(e) if math.isfinite(b.dose_for(e)) else 0.0)
    if (da > 0 and not math.isfinite(a.dose_for(e))) and (db > 0 and not math.isfinite(b.dose_for(e))):
        return None
    return ta + tb


def loewe_expected(a, b, da, db):
    top = max(a.emax, b.emax)
    if top <= 0:
        return None
    lo, hi = 1e-9 * top, top * (1 - 1e-9)

    def g(e):
        return loewe_index(a, b, da, db, e) - 1.0

    try:
        if g(lo) < 0:
            return lo
        if g(hi) > 0:
            return None
        return optimize.brentq(g, lo, hi, xtol=1e-12)
    except (ValueError, TypeError):
        return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input", required=True)
    ap.add_argument("--scale", required=True, choices=("fraction", "inhibition-percent", "viability-percent"), help="what the effect column is")
    ap.add_argument("--emax", type=float, help="fix the maximal effect of both single agents (1 for the classical Chou-Talalay index)")
    ap.add_argument("--assay-sd", type=float, help="SD of one effect measurement from historical replicates, used when a dose pair has no replicates (fraction scale)")
    C.add_format_arg(ap)
    args = ap.parse_args()

    rows = C.read_rows(args.input, ["dose_a", "dose_b", "effect"], ["experiment"])
    pts = []
    for r in rows:
        da, db = C.nonnegative(r, "dose_a"), C.nonnegative(r, "dose_b")
        e = to_fraction(C.number(r, "effect"), args.scale)
        if not -0.5 <= e <= 1.5:
            raise C.InputError(f"line {r['_line']}: effect {e:g} on the fraction scale is far outside 0 to 1; check --scale")
        pts.append((da, db, e))
    only_a, only_b, combo = {}, {}, {}
    for da, db, e in pts:
        if da == 0 and db == 0:
            continue
        if db == 0:
            only_a.setdefault(da, []).append(e)
        elif da == 0:
            only_b.setdefault(db, []).append(e)
        else:
            combo.setdefault((da, db), []).append(e)
    findings, notes = [], []
    for name, d in (("A", only_a), ("B", only_b)):
        if len(d) < 4:
            raise C.InputError(f"agent {name} has {len(d)} single-agent dose levels; at least 4 (3 free parameters) are needed to fit its curve")
    A = Single(np.array([k for k, v in only_a.items() for _ in v]), [e for v in only_a.values() for e in v], args.emax, "A")
    B = Single(np.array([k for k, v in only_b.items() for _ in v]), [e for v in only_b.values() for e in v], args.emax, "B")
    for s in (A, B):
        if s.fit.at_bound:
            findings.append(f"agent {s.label}: {s.fit.at_bound} at a bound; the single-agent curve is not determined")
        notes.append(f"agent {s.label}: Emax {s.emax:.4g}, D50 {10 ** s.d50l:.4g}, slope {s.h:.3g} (tested {s.dmin:g} to {s.dmax:g})")
    if not combo:
        raise C.InputError("no combination rows (both doses above 0)")

    table = []
    for (da, db), es in sorted(combo.items()):
        obs = float(np.mean(es))
        ea, eb = A.effect(da), B.effect(db)
        bliss = ea + eb - ea * eb
        hsa = max(ea, eb)
        lw = loewe_expected(A, B, da, db)
        idx = loewe_index(A, B, da, db, obs) if obs > 0 else None
        outside = da > A.dmax or db > B.dmax or da < A.dmin or db < B.dmin
        n = len(es)
        if n >= 2:
            se = float(np.std(es, ddof=1) / math.sqrt(n))
            se_src = "replicates at this dose pair"
        elif args.assay_sd is not None:
            se, se_src = args.assay_sd, "--assay-sd"
        else:
            se, se_src = None, None
        row = {"dose_a": da, "dose_b": db, "n": n, "observed": obs, "bliss_expected": bliss, "hsa_expected": hsa, "loewe_expected": lw,
               "excess_bliss": obs - bliss, "excess_hsa": obs - hsa, "excess_loewe": None if lw is None else obs - lw,
               "interaction_index": idx, "single_agent_dose_outside_fitted_range": outside}
        if se is None:
            row["reading"] = "not classified: no noise estimate (needs replicates at this pair or --assay-sd)"
        else:
            ex = obs - bliss
            row["excess_bliss_se"] = se
            row["reading_vs_bliss"] = "above Bliss" if ex > 2 * se else ("below Bliss" if ex < -2 * se else "within noise")
            row["noise_source"] = se_src
        if bliss > 0.95:
            row["caution"] = "expected effect above 0.95: little headroom to show an excess"
        if obs > 0.9 * max(A.emax, B.emax):
            row["caution_index"] = "observed effect is near a fitted plateau; the interaction index is unstable there"
        table.append(row)
        if outside:
            findings.append(f"pair ({da:g}, {db:g}): a single-agent dose is outside that agent's tested single-agent range; its expected effect is extrapolated")
    if all(r.get("reading", "").startswith("not classified") for r in table):
        findings.append("no dose pair has a noise estimate; no pair is called above or below its reference")
    summary = {
        "mean_excess_bliss": float(np.mean([r["excess_bliss"] for r in table])),
        "mean_excess_hsa": float(np.mean([r["excess_hsa"] for r in table])),
        "pairs": len(table),
        "models_agree_in_sign_for_pairs": int(sum(1 for r in table if r["excess_loewe"] is not None and np.sign(r["excess_bliss"]) == np.sign(r["excess_loewe"]) == np.sign(r["excess_hsa"]))),
    }
    result = {
        "assumptions": ["effect is normalised to the untreated control (zero at zero dose)", f"single-agent curves are fitted Hill curves with Emax {'fixed at ' + str(args.emax) if args.emax is not None else 'free'}",
                        "Bliss, HSA and Loewe use the fitted single-agent curves", "interaction_index below 1 means above Loewe additivity, 1 additive, above 1 below it"],
        "single_agents": {"A": {"emax": A.emax, "d50": 10 ** A.d50l, "slope": A.h}, "B": {"emax": B.emax, "d50": 10 ** B.d50l, "slope": B.h}},
        "combinations": table,
        "summary": summary,
        "not_implemented": "ZIP: use SynergyFinder and report its settings",
        "findings": findings,
        "notes": notes,
    }
    return C.emit(result, args.format)


if __name__ == "__main__":
    C.run(main)

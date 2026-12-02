# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy==2.5.5", "scipy==1.18.1"]
# ///
"""Plate-reader quality control: blanks, Z-prime, signal-to-background, SSMD,
CV of each replicate set, and edge or position effects.

    python3 -I plate_qc.py --input plate.csv
    python3 -I plate_qc.py --input plate.csv --subtract-blank --max-cv 15

Input columns: ``well`` (A1 or A01 style; 96 or 384 well plate), ``type``
(sample, positive, negative, blank or empty) and ``value``; optional ``set``
(an id shared by the replicate wells of one sample or dose). Empty wells are
ignored. A duplicated well, an unknown type or a non-numeric value stops the
run. Thresholds default to common conventions and are printed with the result:
Z-prime 0.5, CV 20 percent, edge difference 10 percent. An assay's own plan
overrides them.
"""

from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path

_sys.path.insert(0, str(_Path(__file__).resolve().parent))

import argparse
import math
import re
import warnings

import numpy as np
from scipy import stats

import _common as C

TYPES = {"sample", "positive", "negative", "blank", "empty"}


def parse_well(w):
    m = re.fullmatch(r"([A-Pa-p])0*([1-9][0-9]?)", w.strip())
    if not m:
        raise C.InputError(f"well {w!r} is not a plate position such as A1 or P24")
    return ord(m.group(1).upper()) - 65, int(m.group(2)) - 1


def welch(a, b):
    if len(a) < 3 or len(b) < 3:
        return None
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        t = stats.ttest_ind(a, b, equal_var=False)
    return float(t.pvalue)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input", required=True)
    ap.add_argument("--subtract-blank", action="store_true", help="subtract the mean of the blank wells from every non-blank well")
    ap.add_argument("--min-z-prime", type=float, default=0.5)
    ap.add_argument("--max-cv", type=float, default=20.0)
    ap.add_argument("--max-edge-percent", type=float, default=10.0)
    C.add_format_arg(ap)
    args = ap.parse_args()

    rows = C.read_rows(args.input, ["well", "type", "value"], ["set"])
    seen = set()
    wells = []
    for r in rows:
        t = r["type"].lower()
        if t not in TYPES:
            raise C.InputError(f"line {r['_line']}: type {r['type']!r} is not one of {sorted(TYPES)}")
        rc = parse_well(r["well"])
        if rc in seen:
            raise C.InputError(f"line {r['_line']}: well {r['well']} appears twice")
        seen.add(rc)
        if t == "empty":
            continue
        wells.append((rc[0], rc[1], t, C.number(r, "value"), r.get("set", "")))
    max_r = max(rc[0] for rc in seen)
    max_c = max(rc[1] for rc in seen)
    if max_r < 8 and max_c < 12:
        shape = (8, 12)
    elif max_r < 16 and max_c < 24:
        shape = (16, 24)
    else:
        raise C.InputError("the wells do not fit a 96 or 384 well plate")
    findings = []
    vals = np.array([w[3] for w in wells])
    types = np.array([w[2] for w in wells])
    blank = vals[types == "blank"]
    out = {"plate": f"{shape[0] * shape[1]} wells", "wells_read": len(wells),
           "thresholds": {"min_z_prime": args.min_z_prime, "max_cv_percent": args.max_cv, "max_edge_percent": args.max_edge_percent, "source": "conventions; the assay plan overrides them"}}
    if len(blank):
        out["blank"] = {"n": int(len(blank)), "mean": float(blank.mean()), "sd": float(blank.std(ddof=1)) if len(blank) > 1 else None}
    if args.subtract_blank:
        if len(blank) < 2:
            raise C.InputError("--subtract-blank needs at least 2 blank wells")
        vals = np.where(types == "blank", vals, vals - blank.mean())
        out["blank_subtracted"] = True
    else:
        out["blank_subtracted"] = False
    pos, neg = vals[types == "positive"], vals[types == "negative"]
    ctrl = {}
    if len(pos) >= 3 and len(neg) >= 3:
        mp, mn, sp, sn = pos.mean(), neg.mean(), pos.std(ddof=1), neg.std(ddof=1)
        sep = abs(mp - mn)
        if sep == 0:
            raise C.InputError("positive and negative control means are identical")
        z = 1 - 3 * (sp + sn) / sep
        ctrl = {"n_positive": int(len(pos)), "n_negative": int(len(neg)), "mean_positive": float(mp), "mean_negative": float(mn), "sd_positive": float(sp), "sd_negative": float(sn), "z_prime": float(z),
                "ssmd": float((mp - mn) / math.sqrt(sp ** 2 + sn ** 2)) if sp + sn > 0 else None,
                "signal_to_background": float(mp / mn) if mn != 0 else None}
        if z < args.min_z_prime:
            findings.append(f"Z-prime {z:.2f} is below {args.min_z_prime:g}; the controls do not separate well enough for a screening-quality readout")
        if min(len(pos), len(neg)) < 8:
            findings.append("fewer than 8 wells in a control group; Z-prime from so few wells is imprecise")
        if args.subtract_blank is False and len(blank) and mn != 0 and abs(mn - blank.mean()) < 3 * (blank.std(ddof=1) if len(blank) > 1 else 0):
            findings.append("the negative control is within 3 SD of the blank; there may be no real window above background")
    else:
        findings.append("fewer than 3 positive or 3 negative control wells: Z-prime and signal window are not computed")
    out["controls"] = ctrl
    # replicate set CVs
    sets = {}
    for w, v in zip(wells, vals):
        if w[4] and w[2] in ("sample", "positive", "negative"):
            sets.setdefault(w[4], []).append(v)
    cvs = []
    for k, v in sorted(sets.items()):
        v = np.array(v)
        if len(v) < 2:
            cvs.append({"set": C.safe_cell(k), "n": len(v), "mean": float(v[0]), "cv_percent": None})
            continue
        m = float(v.mean())
        cv = float(v.std(ddof=1) / abs(m) * 100) if m != 0 else None
        cvs.append({"set": C.safe_cell(k), "n": int(len(v)), "mean": m, "cv_percent": cv})
        if cv is None:
            findings.append(f"set {k}: mean is 0, CV undefined")
        elif cv > args.max_cv:
            findings.append(f"set {k}: CV {cv:.1f} percent exceeds {args.max_cv:g}")
    out["replicate_sets"] = cvs
    if cvs and any(c["cv_percent"] is not None and c["mean"] is not None and abs(c["mean"]) < 3 * (out.get("blank", {}).get("sd") or 0) for c in cvs):
        findings.append("a replicate set has a mean within 3 blank SD of zero; its CV is dominated by background noise")
    # edge effect
    def is_edge(w):
        return w[0] in (0, shape[0] - 1) or w[1] in (0, shape[1] - 1)
    edge = []
    for t in ("negative", "positive", "sample"):
        e = np.array([vals[i] for i, w in enumerate(wells) if w[2] == t and is_edge(w)])
        n_ = np.array([vals[i] for i, w in enumerate(wells) if w[2] == t and not is_edge(w)])
        if len(e) >= 3 and len(n_) >= 3 and n_.mean() != 0:
            d = float((e.mean() - n_.mean()) / abs(n_.mean()) * 100)
            p = welch(e, n_)
            edge.append({"type": t, "n_edge": int(len(e)), "n_inner": int(len(n_)), "edge_minus_inner_percent_of_inner": d, "welch_p": p})
            if abs(d) > args.max_edge_percent and p is not None and p < 0.05:
                findings.append(f"edge effect in {t} wells: outer wells differ from inner wells by {d:+.1f} percent (Welch p {p:.3g}); consider a moat of buffer wells, plate sealing or randomised layout")
        elif t != "sample":
            edge.append({"type": t, "status": "not assessed: fewer than 3 wells on the edge or inside"})
    out["edge_effect"] = edge
    note = "Layout confounding: if a treatment sits on the edge or in one block, an edge or gradient effect cannot be separated from it. Randomise or balance the layout (experimental-design) before the run; QC cannot repair it afterwards."
    # row and column profile of control wells
    prof = {}
    for label, key in (("rows", 0), ("columns", 1)):
        groups = {}
        for i, w in enumerate(wells):
            if w[2] in ("negative", "positive"):
                groups.setdefault((w[2], w[key]), []).append(vals[i])
        devs = []
        for t in ("negative", "positive"):
            meds = {k[1]: float(np.median(v)) for k, v in groups.items() if k[0] == t and len(v) >= 2}
            if len(meds) >= 3:
                allmed = float(np.median(list(meds.values())))
                if allmed != 0:
                    d = {k: (m - allmed) / abs(allmed) * 100 for k, m in meds.items()}
                    worst = max(d.items(), key=lambda kv: abs(kv[1]))
                    devs.append({"type": t, "largest_deviation_percent": worst[1], "at_index": (chr(65 + worst[0]) if label == "rows" else worst[0] + 1)})
                    if abs(worst[1]) > 2 * args.max_edge_percent:
                        findings.append(f"{t} control medians vary by {worst[1]:+.0f} percent across {label} (largest at {chr(65 + worst[0]) if label == 'rows' else worst[0] + 1}); look for a dispensing or temperature gradient")
        prof[label] = devs
    out["position_profile"] = prof
    out["note"] = note
    out["findings"] = findings
    return C.emit(out, args.format)


if __name__ == "__main__":
    C.run(main)

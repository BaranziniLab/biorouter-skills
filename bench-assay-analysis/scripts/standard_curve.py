# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy==2.5.5", "scipy==1.18.1"]
# ///
"""Standard curves for ELISA and similar plate assays: fit, back-calculate,
find the quantifiable range (LLOQ and ULOQ), dilution linearity and spike
recovery.

    python3 -I standard_curve.py fit --standards std.csv --unknowns unk.csv --conc-unit pg/mL
    python3 -I standard_curve.py fit --standards std.csv --model linear --weights 1/y2 --conc-unit ng/mL
    python3 -I standard_curve.py linearity --standards std.csv --samples dil.csv --conc-unit pg/mL
    python3 -I standard_curve.py recovery  --standards std.csv --samples spike.csv --conc-unit pg/mL

Input columns
  standards: ``concentration`` (nominal; 0 allowed for a blank, not used by the logistic fit), ``signal``
  unknowns:  ``signal`` and ``dilution`` (the factor the sample was diluted by; write 1 if none), optional ``label``
  linearity: ``sample``, ``dilution``, ``signal``
  recovery:  ``sample``, ``signal_unspiked``, ``signal_spiked``, ``spike_added`` (final concentration added, same unit as the standards)

The quantifiable range is the longest run of consecutive standards whose
back-calculated recovery and replicate CV pass the criteria. Criteria
default to 80 to 120 percent recovery and 20 percent CV, which are conventions
for research use; an assay with its own validation uses its own limits
(see regulatory-quality-systems for validating a method). An unknown outside
the range gets no number: "below LLOQ" or "above ULOQ". Sample labels may be
identifiers: de-identify them first.
"""

from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path

_sys.path.insert(0, str(_Path(__file__).resolve().parent))

import argparse
import math

import numpy as np

import _common as C
import _fit as F


class Curve:
    def __init__(self, conc, sig, model, weights):
        self.model = model
        conc = np.asarray(conc, float)
        sig = np.asarray(sig, float)
        self.notes = []
        if model == "linear":
            w = F._weights(sig, weights)
            if len(np.unique(conc)) < 4:
                raise C.InputError("a linear standard curve needs at least 4 distinct concentrations")
            A = np.vstack([np.ones_like(conc), conc]).T
            sw = np.sqrt(w)
            coef, *_ = np.linalg.lstsq(A * sw[:, None], sig * sw, rcond=None)
            self.a, self.b = float(coef[0]), float(coef[1])
            if self.b == 0:
                raise C.InputError("the fitted slope is 0")
            self.sse = float(np.sum(w * (sig - A @ coef) ** 2))
            self.n, self.p = len(sig), 2
        else:
            keep = conc > 0
            if not keep.all():
                self.notes.append(f"{int((~keep).sum())} standard row(s) with concentration 0 were not used by the {model} fit")
            lx = np.log10(conc[keep])
            if len(np.unique(lx)) < (6 if model == "5pl" else 5):
                raise C.InputError(f"a {model} needs at least {6 if model == '5pl' else 5} distinct nonzero standard concentrations")
            self.ft = F.fit(lx, sig[keep], F.NAMES5 if model == "5pl" else F.NAMES4, {}, weights)
            self.sse, self.n, self.p = self.ft.sse, self.ft.n, self.ft.p
            if self.ft.at_bound:
                self.notes.append(f"{self.ft.at_bound} at a bound; the standard curve is not well determined")

    def inverse(self, y):
        """Concentration for a signal, or None when the signal is outside the curve."""
        if self.model == "linear":
            x = (y - self.a) / self.b
            return x if x > 0 else None
        v = self.ft.values
        lx = F.absolute_logx(y, v["y0"], v["yinf"], v["logc"], v["h"], v.get("f", 1.0))
        return None if lx is None else 10 ** lx


def load_standards(path):
    rows = C.read_rows(path, ["concentration", "signal"])
    return [C.nonnegative(r, "concentration") for r in rows], [C.number(r, "signal") for r in rows]


def build(args):
    conc, sig = load_standards(args.standards)
    drop = args.drop_standard or []
    if drop:
        for d_ in drop:
            if not any(math.isclose(c, d_, rel_tol=1e-9) for c in conc):
                raise C.InputError(f"--drop-standard {d_:g} matches no standard concentration")
        keep = [i for i, c in enumerate(conc) if not any(math.isclose(c, d_, rel_tol=1e-9) for d_ in drop)]
        conc, sig = [conc[i] for i in keep], [sig[i] for i in keep]
    cu = Curve(conc, sig, args.model, args.weights)
    # back-calculation of the standards themselves
    levels = {}
    for c, s in zip(conc, sig):
        if c > 0:
            levels.setdefault(c, []).append(s)
    table = []
    for c in sorted(levels):
        back = [cu.inverse(s) for s in levels[c]]
        if any(b is None for b in back):
            table.append({"nominal": c, "n": len(back), "mean_back_calculated": None, "recovery_percent": None, "cv_percent": None, "passes": False})
            continue
        m = float(np.mean(back))
        cv = float(np.std(back, ddof=1) / m * 100) if len(back) > 1 and m != 0 else None
        rec = m / c * 100
        ok = args.recovery_low <= rec <= args.recovery_high and (cv is None or cv <= args.max_cv)
        table.append({"nominal": c, "n": len(back), "mean_back_calculated": m, "recovery_percent": rec, "cv_percent": cv, "passes": ok})
    # longest consecutive passing run
    best = (0, -1, -1)
    i = 0
    while i < len(table):
        if table[i]["passes"]:
            j = i
            while j + 1 < len(table) and table[j + 1]["passes"]:
                j += 1
            if j - i + 1 > best[0]:
                best = (j - i + 1, i, j)
            i = j + 1
        else:
            i += 1
    lloq = table[best[1]]["nominal"] if best[0] >= 3 else None
    uloq = table[best[2]]["nominal"] if best[0] >= 3 else None
    return cu, table, lloq, uloq


def cmd_fit(args):
    cu, table, lloq, uloq = build(args)
    findings = list(cu.notes)
    out = {"model": args.model, "weights": args.weights, "concentration_unit": args.conc_unit, "standards_dropped": args.drop_standard or [],
           "criteria": {"recovery_percent": [args.recovery_low, args.recovery_high], "max_cv_percent": args.max_cv, "source": "conventions for research use; replace with the assay's validated limits"},
           "standards": table, "lloq": lloq, "uloq": uloq}
    if args.model != "linear":
        out["parameters"] = {k: v for k, v in cu.ft.values.items()}
    if lloq is None:
        findings.append("fewer than 3 consecutive standards pass the criteria; no quantifiable range, and no unknown is reported")
    else:
        failing = [t["nominal"] for t in table if not t["passes"]]
        if failing:
            findings.append(f"standard(s) {failing} {args.conc_unit} fail the criteria")
    res = []
    if args.unknowns and lloq is not None:
        rows = C.read_rows(args.unknowns, ["signal", "dilution"], ["label"])
        for r in rows:
            s = C.number(r, "signal")
            d = C.positive(r, "dilution")
            x = cu.inverse(s)
            e = {"label": C.safe_cell(r.get("label", "")) if r.get("label") else None, "signal": s, "dilution": d}
            if x is None:
                if args.model == "linear":
                    e["result"] = f"below LLOQ ({lloq:g} {args.conc_unit} in the well): the signal is at or under the intercept"
                else:
                    v = cu.ft.values
                    low = abs(s - v["y0"]) < abs(s - v["yinf"])
                    e["result"] = (f"below LLOQ ({lloq:g} {args.conc_unit} in the well): the signal is beyond the curve's zero-concentration end" if low
                                   else f"above ULOQ ({uloq:g} {args.conc_unit} in the well): the signal is beyond the curve's top plateau; dilute further and rerun")
            elif x < lloq:
                e["result"] = f"below LLOQ ({lloq:g} {args.conc_unit} in the well)"
            elif x > uloq:
                e["result"] = f"above ULOQ ({uloq:g} {args.conc_unit} in the well): dilute further and rerun"
            else:
                e["in_well"] = x
                e["concentration_in_sample"] = x * d
            res.append(e)
        out["unknowns"] = res
        n_out = sum(1 for e in res if "in_well" not in e)
        if n_out:
            findings.append(f"{n_out} unknown(s) have no reportable value (outside the quantifiable range)")
    elif args.unknowns:
        out["unknowns"] = "not reported: no quantifiable range"
    out["findings"] = findings
    return C.emit(out, args.format)


def cmd_linearity(args):
    cu, table, lloq, uloq = build(args)
    if lloq is None:
        raise C.InputError("no quantifiable range from the standards; linearity cannot be judged")
    rows = C.read_rows(args.samples, ["sample", "dilution", "signal"])
    by = {}
    for r in rows:
        by.setdefault(r["sample"], []).append((C.positive(r, "dilution"), C.number(r, "signal")))
    out, findings = [], []
    for samp, items in sorted(by.items()):
        vals = []
        skipped = []
        for d, s in sorted(items):
            x = cu.inverse(s)
            if x is None or x < lloq or x > uloq:
                skipped.append(d)
            else:
                vals.append((d, x * d))
        e = {"sample": C.safe_cell(samp), "dilutions_in_range": [v[0] for v in vals], "dilutions_out_of_range": skipped}
        if len(vals) >= 3:
            conc = np.array([v[1] for v in vals])
            m = float(conc.mean())
            e["corrected_concentrations"] = [v[1] for v in vals]
            e["mean"] = m
            e["cv_percent"] = float(conc.std(ddof=1) / m * 100)
            e["percent_of_mean"] = [float(c / m * 100) for c in conc]
            e["passes"] = e["cv_percent"] <= args.max_cv and all(args.recovery_low <= p <= args.recovery_high for p in e["percent_of_mean"])
            if not e["passes"]:
                findings.append(f"sample {samp}: dilution linearity fails (CV {e['cv_percent']:.1f} percent); a matrix effect or hook effect is likely")
        else:
            e["passes"] = None
            e["status"] = "not judged: fewer than 3 dilutions fall in the quantifiable range"
            findings.append(f"sample {samp}: fewer than 3 dilutions in range; linearity not judged")
        out.append(e)
    res = {"range": [lloq, uloq], "unit": args.conc_unit, "samples": out, "findings": findings}
    return C.emit(res, args.format)


def cmd_recovery(args):
    cu, table, lloq, uloq = build(args)
    if lloq is None:
        raise C.InputError("no quantifiable range from the standards; recovery cannot be judged")
    rows = C.read_rows(args.samples, ["sample", "signal_unspiked", "signal_spiked", "spike_added"])
    out, findings = [], []
    for r in rows:
        add = C.positive(r, "spike_added")
        xu, xs = cu.inverse(C.number(r, "signal_unspiked")), cu.inverse(C.number(r, "signal_spiked"))
        e = {"sample": C.safe_cell(r["sample"]), "spike_added": add}
        if xu is None or xs is None or not (lloq <= xu <= uloq) or not (lloq <= xs <= uloq):
            e["status"] = "not judged: the unspiked or spiked well is outside the quantifiable range"
            findings.append(f"sample {r['sample']}: recovery not judged (outside the range)")
        else:
            rec = (xs - xu) / add * 100
            e.update({"unspiked": xu, "spiked": xs, "recovery_percent": rec, "passes": args.recovery_low <= rec <= args.recovery_high})
            if not e["passes"]:
                findings.append(f"sample {r['sample']}: spike recovery {rec:.0f} percent is outside {args.recovery_low:g} to {args.recovery_high:g}")
        out.append(e)
    return C.emit({"range": [lloq, uloq], "unit": args.conc_unit, "samples": out, "findings": findings}, args.format)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("fit", "linearity", "recovery"):
        p = sub.add_parser(name)
        p.add_argument("--standards", required=True)
        p.add_argument("--conc-unit", required=True)
        p.add_argument("--model", choices=("4pl", "5pl", "linear"), default="4pl")
        p.add_argument("--weights", choices=("none", "1/y", "1/y2"), default="none")
        p.add_argument("--recovery-low", type=float, default=80.0)
        p.add_argument("--recovery-high", type=float, default=120.0)
        p.add_argument("--max-cv", type=float, default=20.0)
        p.add_argument("--drop-standard", type=float, action="append", help="leave this nominal standard out of the fit and the range (repeatable); say why in the report")
        if name == "fit":
            p.add_argument("--unknowns")
        else:
            p.add_argument("--samples", required=True)
        C.add_format_arg(p)
    args = ap.parse_args()
    return {"fit": cmd_fit, "linearity": cmd_linearity, "recovery": cmd_recovery}[args.cmd](args)


if __name__ == "__main__":
    C.run(main)

# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy==2.5.5", "scipy==1.18.1"]
# ///
"""qPCR relative quantification: amplification efficiency from a dilution
series, the 2^-ddCq and Pfaffl ratios with intervals on the biological
replicate, and geNorm reference-gene stability.

    python3 -I qpcr.py efficiency --input dilution.csv
    python3 -I qpcr.py ddct --input cq.csv --target IL6 --reference ACTB,GAPDH \\
        --control-group vehicle --assume-doubling
    python3 -I qpcr.py ddct --input cq.csv --target IL6 --reference ACTB \\
        --control-group vehicle --efficiency-target 0.97 --efficiency-reference 1.01
    python3 -I qpcr.py genorm --input cq_refs.csv --assume-doubling

Inputs
  efficiency: columns ``quantity`` (relative amount or copies, above 0), ``cq``.
  ddct:       columns ``sample`` (the biological replicate), ``group``, ``gene``,
              ``cq``. Several rows for one sample and gene are technical replicates.
  genorm:     columns ``sample``, ``gene``, ``cq``.

Efficiency is a fraction (1.0 is a perfect doubling). The script never assumes
one: give measured efficiencies, or say --assume-doubling, which is then written
in the result. An undetermined or non-numeric Cq is an error, not a skipped
well: decide the cut-off for the assay and recode before running.
"""

from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path

_sys.path.insert(0, str(_Path(__file__).resolve().parent))

import argparse
import math
import warnings

import numpy as np
from scipy import stats

import _common as C

LATE_CQ = 35.0  # convention: Cq above about 35 is at or beyond the limit of detection of most assays; confirm with the assay's own LOD
TECH_SD = 0.5  # convention: technical replicate SD above about 0.5 Cq is a pipetting or template problem


def cmd_efficiency(args):
    rows = C.read_rows(args.input, ["quantity", "cq"])
    q = np.array([C.positive(r, "quantity") for r in rows])
    cq = np.array([C.number(r, "cq") for r in rows])
    lq = np.log10(q)
    levels = np.unique(np.round(lq, 9))
    if len(levels) < 4:
        raise C.InputError(f"{len(levels)} dilution levels; at least 4 (5 or more preferred) are needed")
    res = stats.linregress(lq, cq)
    n = len(cq)
    t = stats.t.ppf(0.975, n - 2)
    slope, se = res.slope, res.stderr
    if slope >= 0:
        raise C.InputError("the Cq does not fall as the quantity rises (slope is not negative); check the dilution labels")
    lo, hi = slope - t * se, slope + t * se
    eff = lambda s: 10 ** (-1.0 / s) - 1.0
    findings = []
    out = {"n_points": n, "dilution_levels": int(len(levels)), "log10_range": float(lq.max() - lq.min()),
           "slope": slope, "slope_ci95": [lo, hi], "intercept": res.intercept, "r_squared": res.rvalue ** 2,
           "efficiency": eff(slope)}
    if hi < 0:
        out["efficiency_ci95"] = sorted([eff(lo), eff(hi)])
    else:
        out["efficiency_ci95"] = None
        findings.append("the slope interval reaches 0; the efficiency interval is unbounded")
    # per-level mean and SD, and residual pattern at the ends
    levs = []
    for L in levels:
        m = np.isclose(lq, L)
        levs.append({"log10_quantity": float(L), "n": int(m.sum()), "mean_cq": float(cq[m].mean()), "sd_cq": float(cq[m].std(ddof=1)) if m.sum() > 1 else None})
        if m.sum() > 1 and cq[m].std(ddof=1) > TECH_SD:
            findings.append(f"level log10 q = {L:g}: replicate SD {cq[m].std(ddof=1):.2f} Cq exceeds {TECH_SD} (convention)")
    out["levels"] = levs
    if out["log10_range"] < 3:
        findings.append(f"the series spans {out['log10_range']:.1f} log10 units; 5 or more are advised for an efficiency estimate")
    if res.rvalue ** 2 < 0.98:
        findings.append(f"r squared {res.rvalue ** 2:.3f} is below 0.98 (convention); look for a non-linear end (inhibition at high input, loss at low input)")
    if not 0.90 <= out["efficiency"] <= 1.10:
        findings.append(f"efficiency {out['efficiency']:.3f} is outside 0.90 to 1.10 (convention); above 1.10 usually means inhibition at the concentrated end, not super-efficient amplification")
    out["findings"] = findings
    out["note"] = "an efficiency from a dilution of one pooled template describes that template; it does not prove equal efficiency in every sample"
    return C.emit(out, args.format)


def tech_means(rows, flt):
    d = {}
    for r in rows:
        key = flt(r)
        if key is not None:
            d.setdefault(key, []).append(C.number(r, "cq"))
    return d


def cmd_ddct(args):
    rows = C.read_rows(args.input, ["sample", "group", "gene", "cq"])
    genes = {r["gene"] for r in rows}
    refs = [g.strip() for g in args.reference.split(",") if g.strip()]
    for g in [args.target] + refs:
        if g not in genes:
            raise C.InputError(f"gene {g!r} is not in the file; genes found: {sorted(genes)}")
    if args.target in refs:
        raise C.InputError("the target gene is also listed as a reference")
    if args.assume_doubling == (args.efficiency_target is not None or args.efficiency_reference is not None):
        raise C.InputError("give either --assume-doubling, or both --efficiency-target and --efficiency-reference (measured, as fractions)")
    if args.assume_doubling:
        Et = Er = 2.0
        basis = "assumed doubling per cycle for target and reference (2^-ddCq); not measured"
    else:
        if args.efficiency_target is None or args.efficiency_reference is None:
            raise C.InputError("both --efficiency-target and --efficiency-reference are required")
        for nme, e in (("target", args.efficiency_target), ("reference", args.efficiency_reference)):
            if not 0.5 <= e <= 1.2:
                raise C.InputError(f"--efficiency-{nme} {e} is not a fraction between 0.5 and 1.2 (1.0 is a perfect doubling)")
        Et, Er = 1 + args.efficiency_target, 1 + args.efficiency_reference
        basis = f"Pfaffl with efficiency {args.efficiency_target:g} (target) and {args.efficiency_reference:g} (reference)"
    findings = []
    group_of = {}
    for r in rows:
        if group_of.setdefault(r["sample"], r["group"]) != r["group"]:
            raise C.InputError(f"sample {r['sample']!r} appears in more than one group")
    tm = tech_means(rows, lambda r: (r["sample"], r["gene"]) if r["gene"] in [args.target] + refs else None)
    samples = sorted(group_of)
    cq_t, cq_r = {}, {}
    for s in samples:
        if (s, args.target) not in tm:
            raise C.InputError(f"sample {s!r} has no Cq for target {args.target}; nothing is imputed")
        cq_t[s] = float(np.mean(tm[(s, args.target)]))
        rv = []
        for g in refs:
            if (s, g) not in tm:
                raise C.InputError(f"sample {s!r} has no Cq for reference {g}; nothing is imputed")
            rv.append(float(np.mean(tm[(s, g)])))
        cq_r[s] = float(np.mean(rv))
    for (s, g), v in tm.items():
        if len(v) > 1 and np.std(v, ddof=1) > TECH_SD:
            findings.append(f"sample {s} gene {g}: technical replicate SD {np.std(v, ddof=1):.2f} Cq exceeds {TECH_SD} (convention)")
        if max(v) > LATE_CQ:
            findings.append(f"sample {s} gene {g}: Cq above {LATE_CQ:g} (convention); confirm it is above the assay's limit of detection and quantification")
    ctrl = [s for s in samples if group_of[s] == args.control_group]
    if len(ctrl) == 0:
        raise C.InputError(f"no sample in control group {args.control_group!r}; groups: {sorted(set(group_of.values()))}")
    mt = float(np.mean([cq_t[s] for s in ctrl]))
    mr = float(np.mean([cq_r[s] for s in ctrl]))
    ln_ratio = {s: (mt - cq_t[s]) * math.log(Et) - (mr - cq_r[s]) * math.log(Er) for s in samples}
    groups = sorted(set(group_of.values()), key=lambda g: (g != args.control_group, g))
    per_group = {}
    for g in groups:
        v = np.array([ln_ratio[s] for s in samples if group_of[s] == g])
        per_group[g] = v
    out = {"basis": basis, "target": args.target, "reference_genes": refs, "control_group": args.control_group, "per_sample": [], "groups": [], "findings": findings}
    for s in samples:
        out["per_sample"].append({"sample": s, "group": group_of[s], "delta_cq": cq_t[s] - cq_r[s], "ratio_to_control_mean": math.exp(ln_ratio[s])})
    cref = np.array([cq_r[s] for s in ctrl])
    for g in groups:
        v = per_group[g]
        n = len(v)
        entry = {"group": g, "n_biological": n, "geometric_mean_ratio": math.exp(float(v.mean()))}
        if g != args.control_group:
            cv = per_group[args.control_group]
            ref_shift = float(np.mean([cq_r[s] for s in samples if group_of[s] == g]) - cref.mean())
            entry["reference_cq_shift_vs_control"] = ref_shift
            if abs(ref_shift) > 0.5:
                findings.append(f"group {g}: the reference Cq differs from the control by {ref_shift:+.2f} cycles; the reference moves with the treatment and the ratio is not trustworthy (convention: under 0.5)")
            if n >= 3 and len(cv) >= 3:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    tt = stats.ttest_ind(v, cv, equal_var=False)
                diff = float(v.mean() - cv.mean())
                va, vb = v.var(ddof=1) / n, cv.var(ddof=1) / len(cv)
                se = math.sqrt(va + vb)
                dfw = (va + vb) ** 2 / (va ** 2 / (n - 1) + vb ** 2 / (len(cv) - 1)) if se > 0 else float("nan")
                entry["fold_change_vs_control"] = math.exp(diff)
                if se > 0:
                    tcrit = stats.t.ppf(0.975, dfw)
                    entry["fold_change_ci95_welch"] = [math.exp(diff - tcrit * se), math.exp(diff + tcrit * se)]
                    entry["welch_p_two_sided"] = float(tt.pvalue)
                else:
                    entry["interval"] = "none: no variation between biological replicates, so no interval can be computed"
                entry["test_scale"] = "natural log of the efficiency-corrected ratio, one value per biological replicate"
            else:
                entry["interval"] = "none: fewer than 3 biological replicates in this group or the control; the estimate is shown without an interval or test"
                findings.append(f"group {g}: fewer than 3 biological replicates; no interval or p value")
        out["groups"].append(entry)
    out["note"] = "the unit is the biological replicate (the sample column); technical replicates are averaged first and never counted as n"
    return C.emit(out, args.format)


def cmd_genorm(args):
    rows = C.read_rows(args.input, ["sample", "gene", "cq"])
    if not args.assume_doubling and args.amplification_factor is None:
        raise C.InputError("give --amplification-factor (for example 1.97, the same for all genes) or --assume-doubling")
    E = 2.0 if args.assume_doubling else args.amplification_factor
    if not 1.5 <= E <= 2.2:
        raise C.InputError("--amplification-factor must be between 1.5 and 2.2 (2.0 is a perfect doubling)")
    tm = tech_means(rows, lambda r: (r["sample"], r["gene"]))
    genes = sorted({g for _, g in tm})
    samples = sorted({s for s, _ in tm})
    if len(genes) < 3:
        raise C.InputError("geNorm needs at least 3 candidate genes")
    if len(samples) < 3:
        raise C.InputError("geNorm needs at least 3 samples")
    cq = np.zeros((len(samples), len(genes)))
    for i, s in enumerate(samples):
        for j, g in enumerate(genes):
            if (s, g) not in tm:
                raise C.InputError(f"sample {s!r} has no Cq for gene {g}; nothing is imputed")
            cq[i, j] = np.mean(tm[(s, g)])
    log2q = -(cq - cq.min(axis=0)) * math.log2(E)  # log2 relative quantity per gene

    def m_values(idx):
        sub = log2q[:, idx]
        out = {}
        for a in range(len(idx)):
            sds = [np.std(sub[:, a] - sub[:, b], ddof=1) for b in range(len(idx)) if b != a]
            out[idx[a]] = float(np.mean(sds))
        return out

    alive = list(range(len(genes)))
    steps = []
    while len(alive) > 2:
        m = m_values(alive)
        worst = max(m, key=m.get)
        steps.append({"genes_remaining": [genes[i] for i in alive], "m_values": {genes[i]: v for i, v in m.items()}, "removed": genes[worst]})
        alive.remove(worst)
    last = m_values(alive)
    ranking = [steps[k]["removed"] for k in range(len(steps) - 1, -1, -1)]
    best_two = [genes[i] for i in alive]
    # pairwise variation V(n/n+1) between normalisation factors of the n and n+1 best genes
    order = [genes.index(g) for g in best_two] + [genes.index(g) for g in ranking]
    v_rows = []
    for n_best in range(2, len(order)):
        nf_n = log2q[:, order[:n_best]].mean(axis=1)
        nf_n1 = log2q[:, order[: n_best + 1]].mean(axis=1)
        v_rows.append({"n": n_best, "n_plus_1": n_best + 1, "pairwise_variation": float(np.std(nf_n - nf_n1, ddof=1))})
    findings = []
    if len(samples) < 8:
        findings.append(f"{len(samples)} samples; geNorm is unstable with fewer than about 8 (convention), and the ranking may not hold in a new set")
    out = {"basis": f"amplification factor {E:g} for every gene" + (" (assumed doubling)" if args.assume_doubling else ""), "n_samples": len(samples), "n_genes": len(genes),
           "ranking_most_to_least_stable": best_two + ranking, "final_pair_m": {genes[i]: v for i, v in last.items()}, "elimination_steps": steps, "pairwise_variation": v_rows,
           "conventions": "M below 0.5 for reference genes in homogeneous samples and below 1.0 in heterogeneous ones, and V(n/n+1) below 0.15 to stop adding genes, are the rules of thumb of the method's authors; treat them as guides",
           "findings": findings,
           "not_implemented": "NormFinder, which separates within-group and between-group variation; run it when groups differ and report its settings"}
    return C.emit(out, args.format)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("efficiency")
    a.add_argument("--input", required=True)
    C.add_format_arg(a)
    b = sub.add_parser("ddct")
    b.add_argument("--input", required=True)
    b.add_argument("--target", required=True)
    b.add_argument("--reference", required=True, help="one or more reference genes, comma separated")
    b.add_argument("--control-group", required=True)
    b.add_argument("--assume-doubling", action="store_true")
    b.add_argument("--efficiency-target", type=float)
    b.add_argument("--efficiency-reference", type=float)
    C.add_format_arg(b)
    c = sub.add_parser("genorm")
    c.add_argument("--input", required=True)
    c.add_argument("--assume-doubling", action="store_true")
    c.add_argument("--amplification-factor", type=float)
    C.add_format_arg(c)
    args = ap.parse_args()
    return {"efficiency": cmd_efficiency, "ddct": cmd_ddct, "genorm": cmd_genorm}[args.cmd](args)


if __name__ == "__main__":
    C.run(main)

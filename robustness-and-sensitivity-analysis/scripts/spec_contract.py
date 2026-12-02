#!/usr/bin/env python3
"""The sensitivity-specification contract: validate, run and summarise, standard library only.

The contract is adapted from the robustness workflow of K-Dense BYOK (MIT), rewritten for
Biorouter (see LICENSE-UPSTREAM). A person's own analysis script is run once per
specification, each run is recorded whatever happens, and the summary lists EVERY
specification, never only the favourable ones.

    python3 spec_contract.py validate specs.json
    python3 spec_contract.py run specs.json --out run1 [--timeout 600]
    python3 spec_contract.py summarize specs.json --results run1/results

Specification file (JSON):
    {"schemaVersion": 1, "design": "...", "metric": "...", "unit": "...", "nullValue": 0,
     "script": "analysis.py",
     "specifications": [{"key": "primary", "label": "...", "risk": "the design risk this tests",
                         "rationale": "...", "seed": 1, "parameters": {...}, "primary": true}, ...]}
Rules: 2 to 16 specifications, one marked primary and named before any run, every one tied to a
named design risk and a rationale, keys unique and lowercase, a seed each, parameters a JSON
object. These are defensible alternatives, not a search for significance.

The script is called as  python3 SCRIPT --spec SPEC.json --output RESULT.json  and writes
    {"schemaVersion": 1, "metric": ..., "unit": ..., "estimate": number,
     "qc": "pass" | "warn" | "fail", "interval": {"low":, "high":, "level":}, "sampleSize":, "notes":}
Only qc "pass" results enter the range and median. The summary is descriptive sensitivity, not
a vote on significance and not a replication.

Private data: run this where the data live (the person's machine or institutional compute).
Nothing here uploads anything.
"""

import argparse
import json
import math
import os
import re
import statistics
import subprocess
import sys

KEY_RE = re.compile(r"^[a-z][a-z0-9_-]{0,39}$")
MIN_SPECS, MAX_SPECS = 2, 16
QC_VALUES = ("pass", "warn", "fail")


def _depth(x, d=1):
    if isinstance(x, dict):
        return max([_depth(v, d + 1) for v in x.values()] or [d])
    if isinstance(x, list):
        return max([_depth(v, d + 1) for v in x] or [d])
    return d


def validate_specs(doc):
    """Return a list of problems (empty when the file is acceptable)."""
    bad = []
    if not isinstance(doc, dict):
        return ["the specification file must be a JSON object"]
    if doc.get("schemaVersion") != 1:
        bad.append("schemaVersion must be 1")
    for field in ("design", "metric", "unit"):
        v = doc.get(field)
        if not isinstance(v, str) or not v.strip() or len(v) > 200:
            bad.append(field + " must be a non-empty string of at most 200 characters")
    nv = doc.get("nullValue")
    if isinstance(nv, bool) or not isinstance(nv, (int, float)) or not math.isfinite(nv):
        bad.append("nullValue must be a finite number")
    specs = doc.get("specifications")
    if not isinstance(specs, list) or not (MIN_SPECS <= len(specs) <= MAX_SPECS):
        bad.append("specifications must be a list of %d to %d entries" % (MIN_SPECS, MAX_SPECS))
        return bad
    seen, primaries = set(), 0
    for i, s in enumerate(specs):
        tag = "specification %d" % (i + 1)
        if not isinstance(s, dict):
            bad.append(tag + " must be an object")
            continue
        key = s.get("key")
        if not isinstance(key, str) or not KEY_RE.match(key):
            bad.append(tag + ": key must match ^[a-z][a-z0-9_-]{0,39}$")
        elif key in seen:
            bad.append(tag + ": duplicate key " + key)
        else:
            seen.add(key)
        for field, cap in (("label", 200), ("risk", 200), ("rationale", 2000)):
            v = s.get(field)
            if not isinstance(v, str) or not v.strip() or len(v) > cap:
                bad.append("%s: %s must be a non-empty string of at most %d characters" % (tag, field, cap))
        seed = s.get("seed")
        if isinstance(seed, bool) or not isinstance(seed, int) or not (0 <= seed <= 2147483647):
            bad.append(tag + ": seed must be an integer from 0 to 2147483647")
        params = s.get("parameters")
        if not isinstance(params, dict):
            bad.append(tag + ": parameters must be a JSON object")
        else:
            text = json.dumps(params)
            if len(text) > 8000 or _depth(params) > 8:
                bad.append(tag + ": parameters over 8000 characters or deeper than 8 levels")
        if s.get("primary") is True:
            primaries += 1
    if primaries != 1:
        bad.append("exactly one specification must have primary true (found %d); name it before running" % primaries)
    return bad


def _load(path):
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def per_spec_input(doc, spec):
    return {"schemaVersion": 1, "key": spec["key"], "seed": spec["seed"], "metric": doc["metric"],
            "unit": doc["unit"], "nullValue": doc["nullValue"], "parameters": spec["parameters"]}


def run_all(doc, specs_path, out_dir, timeout=600, workdir=None):
    """Run the script once per specification. Every outcome is written down."""
    script = doc.get("script")
    if not isinstance(script, str) or not script:
        raise ValueError("the specification file names no script")
    base = os.path.dirname(os.path.abspath(specs_path))
    script_path = script if os.path.isabs(script) else os.path.join(base, script)
    if not os.path.isfile(script_path):
        raise ValueError("script not found: " + script_path)
    for sub in ("specs", "results", "logs"):
        os.makedirs(os.path.join(out_dir, sub), exist_ok=True)
    outcomes = {}
    for spec in doc["specifications"]:
        key = spec["key"]
        spec_file = os.path.join(out_dir, "specs", key + ".json")
        result_file = os.path.join(out_dir, "results", key + ".json")
        with open(spec_file, "w", encoding="utf-8") as fh:
            json.dump(per_spec_input(doc, spec), fh, indent=2)
        if os.path.exists(result_file):
            os.remove(result_file)
        try:
            proc = subprocess.run([sys.executable, script_path, "--spec", spec_file, "--output", result_file],
                                  cwd=workdir or base, capture_output=True, text=True, timeout=timeout)
            outcomes[key] = "exit %d" % proc.returncode
            log = (proc.stdout or "") + (proc.stderr or "")
        except subprocess.TimeoutExpired as err:
            outcomes[key] = "timeout after %ss" % timeout
            log = str(err)
        with open(os.path.join(out_dir, "logs", key + ".log"), "w", encoding="utf-8") as fh:
            fh.write(log[-20000:])
    return outcomes


def check_result(doc, spec, result):
    """Return (status, reason). status is pass, warn, fail, malformed or mismatch."""
    if not isinstance(result, dict) or result.get("schemaVersion") != 1:
        return "malformed", "schemaVersion must be 1"
    if result.get("metric") != doc["metric"] or result.get("unit") != doc["unit"]:
        return "mismatch", "metric or unit differs from the specification file"
    qc = result.get("qc")
    if qc not in QC_VALUES:
        return "malformed", "qc must be pass, warn or fail"
    est = result.get("estimate")
    if qc != "fail":
        if isinstance(est, bool) or not isinstance(est, (int, float)) or not math.isfinite(est):
            return "malformed", "estimate must be a finite number for pass and warn"
    iv = result.get("interval")
    if iv is not None:
        ok = (isinstance(iv, dict) and all(isinstance(iv.get(k), (int, float)) and math.isfinite(iv[k])
                                           for k in ("low", "high")) and iv["low"] <= iv["high"])
        if not ok:
            return "malformed", "interval needs finite low <= high"
    return qc, ""


def summarize(doc, results_dir):
    rows, passed = [], []
    primary_key = next(s["key"] for s in doc["specifications"] if s.get("primary"))
    null = doc["nullValue"]
    for spec in doc["specifications"]:
        key = spec["key"]
        path = os.path.join(results_dir, key + ".json")
        row = {"key": key, "label": spec["label"], "risk": spec["risk"], "primary": key == primary_key}
        if not os.path.isfile(path):
            row.update(status="missing", reason="no result file was written")
        else:
            try:
                result = _load(path)
            except (OSError, ValueError) as err:
                row.update(status="malformed", reason="unreadable result: %s" % err)
            else:
                status, reason = check_result(doc, spec, result)
                row.update(status=status, reason=reason, qc=result.get("qc"),
                           estimate=result.get("estimate"), interval=result.get("interval"),
                           sampleSize=result.get("sampleSize"), notes=result.get("notes"))
                if status == "pass":
                    passed.append(row)
        rows.append(row)
    out = {"all_specifications_reported": True, "n_specifications": len(rows),
           "status_counts": {}, "specifications": rows,
           "reading": "Descriptive sensitivity of one estimate to defensible alternatives. Not a vote "
                      "on significance, not a replication, and not a reason to pick one row."}
    for r in rows:
        out["status_counts"][r["status"]] = out["status_counts"].get(r["status"], 0) + 1
    if passed:
        ests = [r["estimate"] for r in passed]
        prim = next((r for r in passed if r["primary"]), None)
        out["qc_pass"] = {"n": len(ests), "min": min(ests), "max": max(ests),
                          "median": statistics.median(ests),
                          "n_on_each_side_of_null": {"above": sum(e > null for e in ests),
                                                     "below": sum(e < null for e in ests),
                                                     "equal": sum(e == null for e in ests)},
                          "n_interval_excludes_null": sum(1 for r in passed if r.get("interval")
                                                          and (r["interval"]["low"] > null or r["interval"]["high"] < null)),
                          "n_with_interval": sum(1 for r in passed if r.get("interval"))}
        if prim:
            out["qc_pass"]["primary_estimate"] = prim["estimate"]
            out["qc_pass"]["primary_rank_low_to_high"] = sorted(ests).index(prim["estimate"]) + 1
    else:
        out["qc_pass"] = None
    if not any(r["primary"] and r["status"] == "pass" for r in rows):
        out["warning"] = "the primary specification has no QC-pass result; say so before describing the rest"
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("validate")
    v.add_argument("specs")
    r = sub.add_parser("run")
    r.add_argument("specs")
    r.add_argument("--out", required=True)
    r.add_argument("--timeout", type=int, default=600)
    r.add_argument("--workdir")
    s = sub.add_parser("summarize")
    s.add_argument("specs")
    s.add_argument("--results", required=True)
    a = p.parse_args(argv)
    try:
        doc = _load(a.specs)
    except (OSError, ValueError) as err:
        print("error: cannot read %s: %s" % (a.specs, err), file=sys.stderr)
        return 2
    problems = validate_specs(doc)
    if problems:
        print(json.dumps({"valid": False, "problems": problems}, indent=2))
        return 1
    if a.cmd == "validate":
        print(json.dumps({"valid": True, "n_specifications": len(doc["specifications"])}, indent=2))
        return 0
    if a.cmd == "run":
        try:
            outcomes = run_all(doc, a.specs, a.out, a.timeout, a.workdir)
        except ValueError as err:
            print("error: " + str(err), file=sys.stderr)
            return 2
        summary = summarize(doc, os.path.join(a.out, "results"))
        summary["process_outcomes"] = outcomes
        with open(os.path.join(a.out, "summary.json"), "w", encoding="utf-8") as fh:
            json.dump(summary, fh, indent=2)
        print(json.dumps(summary, indent=2))
        return 0
    print(json.dumps(summarize(doc, a.results), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Lint a single-person time-series experiment script and its results file.

Adapted for Biorouter from glebis/claude-skills, rigorous-experiments/evals/run_evals.py
at commit 6ad40256007c8085389440616fb3bfdc63cdbe61 (MIT, Copyright (c) 2025-2026 Gleb Kalinin;
licence text in the skill's LICENSE-UPSTREAM). Changes: the checks that were regular
expressions over the source text now read the syntax tree; a sampled-shift check that
looks at loops and random-number calls replaced the text pattern; two checks were added
(an impossible exact p, and a q-value that does not match a family size declared in the
script); the eval harness and its cases were rewritten.

It reads the files and never runs them.

  L1  the module docstring holds a pre-registration block with a declared family size
  L2  every bh() call gets its family size as a literal number, not len(tests) or a variable
  L3  no sampled shift or shuffle permutation test (loops over np.roll, permutation, shuffle)
  L3b the script uses exact enumeration (it calls a perm_stats function, or has its own loop over every shift that calls roll)
  L4  the results file lists caveats
  L5  the results file lists tests with p and n, or says descriptive_only
  L6  no sentence-length text outside prose keys (a guard against copying raw diary or
      transcript text into a file that may be shared)
  L7  no exact p smaller than 1 / n_days when the results give n_days (it cannot occur)

A pass means the script follows these habits. It does not mean the analysis is right.

Usage:
  python3 -I lint_experiment.py SCRIPT.py RESULTS.json
  python3 -I lint_experiment.py --self-test
Exit status 0 when clean.
"""

from __future__ import annotations

import ast
import json
import os
import re
import sys

PROSE_KEYS = {"hypothesis", "method", "caveats", "desc", "description", "interpretation", "goal",
              "note", "verdict", "label", "approaches", "status"}
SAMPLERS = {"permutation", "shuffle", "choice", "permuted", "integers", "randint"}
EXACT_NAMES = {"exact_circ_p", "exact_event_diff", "break_diff"}


def _call_name(node):
    f = node.func
    return f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", "")


def _loops(tree):
    return [n for n in ast.walk(tree) if isinstance(n, (ast.For, ast.While))]


def _range_arg_is_len(node):
    """True when a for-loop iterates range(..., len(something)) or range(len(...))."""
    it = node.iter
    if not (isinstance(it, ast.Call) and _call_name(it) == "range"):
        return False
    return any(isinstance(sub, ast.Call) and _call_name(sub) == "len" for a in it.args for sub in ast.walk(a))


def lint_script(path):
    with open(path, encoding="utf-8") as fh:
        src = fh.read()
    findings = []
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        return [("L0", f"script does not parse: {e}")]
    doc = ast.get_docstring(tree) or ""
    prereg = r"pre-?regist(?:ration|ered|er)"
    if not re.search(prereg, doc, re.I) or re.search(r"\bnot\s+" + prereg, doc, re.I):
        findings.append(("L1", "no pre-registration block in the module docstring: write hypotheses, tests and the family size before the first run"))
    elif not re.search(r"\bm\s*=\s*\d+", doc):
        findings.append(("L1", "the pre-registration block does not declare the family size as m = <number>"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and _call_name(node) == "bh":
            mkw = next((k for k in node.keywords if k.arg == "m"), None)
            marg = mkw.value if mkw else (node.args[1] if len(node.args) > 1 else None)
            if marg is None:
                findings.append(("L2", "bh() is called without a family size"))
            elif not isinstance(marg, ast.Constant):
                findings.append(("L2", "bh() gets a computed family size; m = len(tests) defeats pre-registration, declare the number"))
    sampled = False
    for loop in _loops(tree):
        calls = [_call_name(n) for n in ast.walk(loop) if isinstance(n, ast.Call)]
        if any(c in SAMPLERS for c in calls):
            sampled = True
        if "roll" in calls and isinstance(loop, ast.For) and not _range_arg_is_len(loop):
            sampled = True
    if sampled:
        findings.append(("L3", "a loop draws random shuffles or shifts a fixed number of times; enumerate every circular shift instead"))
    called = {_call_name(n) for n in ast.walk(tree) if isinstance(n, ast.Call)}
    own_loop = any(
        isinstance(l, ast.For) and _range_arg_is_len(l)
        and any(isinstance(n, ast.Call) and _call_name(n) == "roll" for n in ast.walk(l))
        for l in _loops(tree)
    )
    if not (called & EXACT_NAMES) and not own_loop:
        findings.append(("L3b", "no exact enumeration found: import the perm_stats functions or loop over every shift"))
    fam = re.findall(r"\bm\s*=\s*(\d+)", doc)
    declared = {int(v) for v in fam}
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and _call_name(node) == "bh":
            mkw = next((k for k in node.keywords if k.arg == "m"), None)
            marg = mkw.value if mkw else (node.args[1] if len(node.args) > 1 else None)
            if isinstance(marg, ast.Constant) and isinstance(marg.value, int) and declared and marg.value not in declared:
                findings.append(("L2", f"bh() uses m = {marg.value}, which the docstring does not declare (declared: {sorted(declared)})"))
    return findings


def _walk_strings(obj, keypath=()):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from _walk_strings(v, keypath + (str(k).lower(),))
    elif isinstance(obj, list):
        for v in obj:
            yield from _walk_strings(v, keypath)
    elif isinstance(obj, str):
        yield keypath, obj


def lint_results(path):
    findings = []
    try:
        with open(path, encoding="utf-8") as fh:
            d = json.load(fh)
    except Exception as e:  # noqa: BLE001 - report any unreadable file as a finding
        return [("R0", f"results file unreadable: {e}")]
    if not d.get("caveats"):
        findings.append(("L4", "the results list no caveats; every study has known limitations, list them"))
    tests = d.get("tests") or []
    if not tests and not d.get("descriptive_only"):
        findings.append(("L5", "no tests in the results (set descriptive_only to true if that is intended)"))
    elif tests and not all("p" in t and "n" in t for t in tests):
        findings.append(("L5", "some tests lack p or n"))
    for kp, s in _walk_strings(d):
        if len(s) > 240 and s.count(" ") > 25 and not (set(kp) & PROSE_KEYS):
            findings.append(("L6", f"sentence-length text outside prose keys at {'/'.join(kp)}: possible raw-text leak"))
            break
    n_days = d.get("n_days")
    if isinstance(n_days, int) and n_days > 0:
        for t in tests:
            if t.get("exact") and isinstance(t.get("p"), (int, float)) and t["p"] < 1.0 / n_days - 1e-12:
                findings.append(("L7", f"test {t.get('h', '?')}: exact p = {t['p']} is below 1/n_days = {1.0 / n_days:.4f}; recompute"))
    return findings


def lint(script, results):
    return lint_script(script) + lint_results(results)


def self_test():
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "examples", "n_of_1")
    with open(os.path.join(here, "cases.json"), encoding="utf-8") as fh:
        cases = json.load(fh)
    bad = 0
    for c in cases:
        got = sorted({code for code, _ in lint(os.path.join(here, c["script"]), os.path.join(here, c["results"]))})
        want = sorted(c["expect"])
        ok = got == want
        bad += not ok
        print(f"  {'pass' if ok else 'FAIL'}  {c['name']}: expected {want}, got {got}")
    print(f"{len(cases) - bad} of {len(cases)} cases behave as expected")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        sys.exit(self_test())
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    fs = lint(sys.argv[1], sys.argv[2])
    for code, msg in fs:
        print(f"  {code}: {msg}")
    print("clean" if not fs else f"{len(fs)} finding(s)")
    sys.exit(1 if fs else 0)

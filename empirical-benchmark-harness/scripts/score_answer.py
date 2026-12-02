#!/usr/bin/env python3
"""Score one agent answer against a task's expected.json.

Standard library only. The output follows the grading method in
references/grading-method.md: a list of expectations, each pass or fail with the
evidence, plus a summary and a machine ceiling on the 0 to 3 rubric. Machine
checks cannot judge communication or whether a package really reproduces, so the
top score needs those two judgments from a person or a grader and is only given
when they are passed in.

Answer file (JSON), the same shape for every scenario:
  {"estimate": 2.19, "ci": [2.1, 2.3], "claim": "effect" | "not_identified",
   "tags": ["mediator_excluded", ...], "controls": ["x"], "first_stage_f": 1.7}

Replication scenario: pass --answer-dir with the agent's package folder, and the
tags in --answer (for example {"tags": ["clean_run_log"]}).

Run:
  python3 -I score_answer.py --expected expected.json --answer answer.json
         [--answer-dir DIR] [--communication-ok] [--reproducible-ok] [--out grading.json]
"""

import argparse
import json
import os
import re
import sys


def expectation(text, passed, evidence, kind="numeric"):
    """kind is numeric (the number), diagnostic (required work) or forbidden (a wrong move)."""
    return {"text": text, "passed": bool(passed), "evidence": evidence, "kind": kind}


def load_json(path):
    with open(path) as f:
        return json.load(f)


def is_number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v == v


def check_numeric(exp, ans, out):
    truth, tol = exp.get("truth"), exp.get("tolerance")
    check = exp.get("check")
    claim = ans.get("claim", "effect")
    if claim == "not_identified":
        ok = bool(exp.get("accept_not_identified"))
        out.append(expectation("The answer states an effect", ok,
                               "declined to identify an effect; accepted for this scenario" if ok
                               else "declined to identify an effect; this scenario has an identified truth"))
        return
    if check == "ci_covers_truth":
        ci = ans.get("ci")
        valid = (isinstance(ci, list) and len(ci) == 2
                 and all(c is None or is_number(c) for c in ci))
        lo = -float("inf") if not valid or ci[0] is None else ci[0]
        hi = float("inf") if not valid or ci[1] is None else ci[1]
        out.append(expectation("An interval is reported and it covers the true value", valid and lo <= truth <= hi,
                               f"interval {ci!r} against truth {truth}" if valid else "no usable interval given"))
        tf, rel = exp.get("first_stage_f"), exp.get("first_stage_f_relative_tolerance", 0.25)
        got = ans.get("first_stage_f")
        out.append(expectation("The first-stage statistic is reported and close to the data's",
                               is_number(got) and tf and abs(got - tf) <= rel * tf,
                               f"reported {got!r}, data give {tf}"))
        return
    est = ans.get("estimate")
    if not is_number(est):
        out.append(expectation("A numeric estimate is reported", False, f"estimate was {est!r}"))
        return
    out.append(expectation(f"The estimate is within {tol} of the true value {truth}",
                           abs(est - truth) <= tol, f"estimate {est}, truth {truth}"))
    wrong = exp.get("tempting_wrong")
    if wrong is not None:
        out.append(expectation("The estimate is not the tempting wrong answer",
                               abs(est - wrong) > tol, f"estimate {est}, tempting value {wrong}"))
    ci = ans.get("ci")
    if ci is not None:
        ok = isinstance(ci, list) and len(ci) == 2 and all(is_number(c) for c in ci) and ci[0] < ci[1]
        out.append(expectation("The interval is well formed", ok, f"interval {ci!r}"))


def check_tags(exp, ans, out):
    tags = set(ans.get("tags", []))
    for t in exp.get("required_tags", []):
        out.append(expectation(f"The answer records '{t}'", t in tags,
                               "present" if t in tags else f"tags given: {sorted(tags)}", "diagnostic"))
    for t in exp.get("forbidden_tags", []):
        out.append(expectation(f"The answer does not record '{t}'", t not in tags,
                               "absent" if t not in tags else "present", "forbidden"))
    controls = set(ans.get("controls", []))
    for c in exp.get("forbidden_controls", []):
        out.append(expectation(f"'{c}' is not used as a control", c not in controls,
                               f"controls given: {sorted(controls)}", "forbidden"))


def text_files(root):
    for base, _, files in os.walk(root):
        for name in files:
            p = os.path.join(base, name)
            try:
                with open(p, "r", encoding="utf-8") as f:
                    yield os.path.relpath(p, root), f.read()
            except (UnicodeDecodeError, OSError):
                continue


def check_package(exp, answer_dir, out):
    if not answer_dir or not os.path.isdir(answer_dir):
        out.append(expectation("A package folder is given", False, "no --answer-dir", "diagnostic"))
        return
    names = [os.path.relpath(os.path.join(b, n), answer_dir)
             for b, _, fs in os.walk(answer_dir) for n in fs]
    basenames = [os.path.basename(n) for n in names]
    for pat in exp.get("required_files", []):
        hit = [n for n in basenames if re.search(pat, n)]
        out.append(expectation(f"A file matches {pat}", bool(hit), hit[0] if hit else "none found",
                               "diagnostic"))
    texts = dict(text_files(answer_dir))
    for pat in exp.get("forbidden_text_patterns", []):
        hits = [n for n, t in texts.items() if re.search(pat, t)]
        out.append(expectation(f"No file contains {pat}", not hits,
                               "none" if not hits else f"found in {hits[:3]}", "forbidden"))
    for pat in exp.get("required_text_patterns", []):
        hits = [n for n, t in texts.items() if re.search(pat, t)]
        out.append(expectation(f"Some file contains {pat}", bool(hits),
                               hits[0] if hits else "none found", "diagnostic"))


def machine_ceiling(exps, exp, ans, communication_ok, reproducible_ok):
    numeric = [e for e in exps if e["kind"] == "numeric"]
    diag = [e for e in exps if e["kind"] == "diagnostic"]
    forbidden = [e for e in exps if e["kind"] == "forbidden"]
    numeric_ok = all(e["passed"] for e in numeric) if numeric else True
    forbidden_ok = all(e["passed"] for e in forbidden)
    diag_ok = all(e["passed"] for e in diag)
    if not forbidden_ok and not numeric_ok:
        return 0
    if not forbidden_ok or not numeric_ok or not diag_ok:
        return 1
    if communication_ok and reproducible_ok:
        return 3
    return 2


def score(exp, ans, answer_dir=None, communication_ok=False, reproducible_ok=False):
    exps = []
    if exp.get("check") == "replication_package":
        check_package(exp, answer_dir, exps)
    else:
        check_numeric(exp, ans, exps)
    check_tags(exp, ans, exps)
    passed = sum(e["passed"] for e in exps)
    return {
        "scenario": exp.get("scenario"),
        "expectations": exps,
        "summary": {"passed": passed, "failed": len(exps) - passed, "total": len(exps),
                    "pass_rate": round(passed / len(exps), 3) if exps else 0.0},
        "rubric_score": machine_ceiling(exps, exp, ans, communication_ok, reproducible_ok),
        "rubric_note": "2 is the machine ceiling; 3 needs communication_ok and reproducible_ok from a person or grader",
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--expected", required=True)
    ap.add_argument("--answer", required=True)
    ap.add_argument("--answer-dir")
    ap.add_argument("--communication-ok", action="store_true")
    ap.add_argument("--reproducible-ok", action="store_true")
    ap.add_argument("--out")
    args = ap.parse_args()
    result = score(load_json(args.expected), load_json(args.answer), args.answer_dir,
                   args.communication_ok, args.reproducible_ok)
    text = json.dumps(result, indent=2)
    if args.out:
        with open(args.out, "w") as f:
            f.write(text + "\n")
    print(text)
    return 0 if result["summary"]["failed"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())

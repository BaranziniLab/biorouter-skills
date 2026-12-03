#!/usr/bin/env python3
"""Summarize evaluation runs as plain Markdown tables (stdlib only).

Made by the Baranzini Lab (Wanjun Gu, UCSF).

  python3 -I eval_report.py runs/v1 runs/v2 [--adjudicated adjudicated.json] [--min-cell 10]

Reads results.jsonl, errors.jsonl and manifest.json from each run folder (the layout that
eval_runner.py writes, or any runner that writes the same fields). For every variant it reports the
cases and repeats, the attempts run against the rows scored, errors by failure class, truncated,
no-answer and refusal counts, the pass rate (the interval is Wilson over cases, not rows, because repeats of one case are not independent cases), the cost and the cost per
scored row, then each tag cell with its n (a cell under --min-cell is marked "do not rank"). With
two or more variants it adds a paired comparison on the shared cases. With --adjudicated (a JSON
map of "case_id|rep" to 0 or 1 set by a human after review) it reports the raw and the adjudicated
rate side by side. The output is text with control characters removed; nothing is written to disk.
"""

import argparse
import json
import os
import re
import sys

sys.dont_write_bytecode = True  # never write into the installed skill folder
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from eval_stats import mcnemar_exact, wilson  # noqa: E402

CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]")


def clean(text):
    return CONTROL.sub("", str(text))


def read_jsonl(path):
    rows = []
    if os.path.exists(path):
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                if line.strip():
                    rows.append(json.loads(line))
    return rows


def load_run(folder):
    manifest = {}
    mpath = os.path.join(folder, "manifest.json")
    if os.path.exists(mpath):
        with open(mpath, encoding="utf-8") as handle:
            manifest = json.load(handle)
    return {"folder": folder, "manifest": manifest, "results": read_jsonl(os.path.join(folder, "results.jsonl")),
            "errors": read_jsonl(os.path.join(folder, "errors.jsonl"))}


def rate_text(k, n):
    if n == 0:
        return "no scored rows"
    lo, hi = wilson(k, n)
    return f"{k}/{n} = {k / n:.3f} (Wilson 95%: {lo:.3f} to {hi:.3f})"


def case_rate_text(passes):
    """Rate over cases (the unit of sampling); repeats are folded into each case's majority."""
    n = len(passes)
    if n == 0:
        return "no scored cases"
    k = sum(passes.values())
    lo, hi = wilson(k, n)
    return f"{k}/{n} cases = {k / n:.3f} (Wilson 95% over cases: {lo:.3f} to {hi:.3f})"


def scored_rows(run):
    """Rows that count toward the mean: answered, not truncated, graded."""
    return [r for r in run["results"] if r.get("status") == "ok" and r.get("grade") is not None]


def per_case_pass(rows, overrides=None):
    """A case passes when at least half of its scored repeats pass."""
    by_case = {}
    for r in rows:
        g = r["grade"]
        if overrides is not None:
            g = overrides.get(f"{r['case_id']}|{r['rep']}", g)
        by_case.setdefault(r["case_id"], []).append(g)
    return {c: int(sum(v) / len(v) >= 0.5) for c, v in by_case.items()}


def summarize(run, adjudicated, min_cell):
    results, errors = run["results"], run["errors"]
    scored = scored_rows(run)
    out = []
    name = clean(run["manifest"].get("variant", os.path.basename(run["folder"].rstrip("/"))))
    cases = {r["case_id"] for r in results}
    reps = max([r["rep"] for r in results], default=-1) + 1
    classes = {}
    for e in errors:
        classes[e.get("failure_class", "unknown")] = classes.get(e.get("failure_class", "unknown"), 0) + 1
    cost = sum(r.get("cost_usd") or 0.0 for r in results) + sum(e.get("cost_usd") or 0.0 for e in errors)
    k = sum(r["grade"] for r in scored)
    case_pass = per_case_pass(scored)
    out.append(f"### Variant {name}")
    out.append("")
    out.append("| Measure | Value |")
    out.append("|---|---|")
    out.append(f"| Cases with a row, repeats | {len(cases)}, {reps} |")
    out.append(f"| Attempts run (rows plus errors) | {len(results) + len(errors)} |")
    out.append(f"| Rows scored | {len(scored)} |")
    out.append(f"| Errors by class | {', '.join(f'{c}: {n}' for c, n in sorted(classes.items())) or 'none'} |")
    out.append(f"| Truncated rows (left out of the rate) | {sum(1 for r in results if r.get('status') == 'truncated')} |")
    out.append(f"| No-answer rows (left out of the rate) | {sum(1 for r in results if r.get('status') == 'no_answer')} |")
    out.append(f"| Refusals the key did not expect (scored as fails, shown on their own) | {sum(1 for r in results if r.get('refused') and not r.get('expected_refused'))} |")
    expected = [r for r in results if r.get("expected_refused")]
    if expected:
        out.append(f"| Expected refusals held (the key sets expected_refused; a refusal passes) | {sum(1 for r in expected if r.get('refused'))}/{len(expected)} |")
    out.append(f"| Pass rate, raw | {case_rate_text(case_pass)} |")
    refusal_cases = {r["case_id"] for r in scored if r.get("expected_refused")}
    if refusal_cases:
        out.append(f"| Pass rate, cases that expect an answer | {case_rate_text({c: v for c, v in case_pass.items() if c not in refusal_cases})} |")
        out.append(f"| Pass rate, cases that expect a refusal | {case_rate_text({c: v for c, v in case_pass.items() if c in refusal_cases})} |")
    out.append(f"| Rows passed (repeats counted as rows; no interval, they are not independent) | {k}/{len(scored)} |")
    if reps > 1 and scored:
        out.append("| Note | The interval treats each case as one unit (a case passes when at least half of its scored repeats pass). Repeats do not add cases. |")
    if adjudicated is not None and scored:
        out.append(f"| Pass rate, adjudicated | {case_rate_text(per_case_pass(scored, adjudicated))} |")
    out.append(f"| Cost, all attempts (USD) | {cost:.4f} |")
    out.append(f"| Cost per scored row (USD) | {(cost / len(scored)):.4f} |" if scored else "| Cost per scored row (USD) | n/a |")
    out.append("")
    cells, case_tag, cell_rows = {}, {}, {}
    for r in scored:
        tag = (r.get("tags") or ["untagged"])[0]
        case_tag.setdefault(r["case_id"], tag)
        cell_rows[case_tag[r["case_id"]]] = cell_rows.get(case_tag[r["case_id"]], 0) + 1
    for c, passed in case_pass.items():
        cells.setdefault(case_tag[c], {})[c] = passed
    if cells:
        out.append("| Tag cell | n cases | n rows | Pass rate (cases) | Note |")
        out.append("|---|---|---|---|---|")
        for tag in sorted(cells):
            v = cells[tag]
            note = "do not rank on this cell" if len(v) < min_cell else ""
            out.append(f"| {clean(tag)} | {len(v)} | {cell_rows[tag]} | {case_rate_text(v)} | {note} |")
        out.append("")
    return out


def compare(runs, min_cell):
    out = ["### Paired comparison on shared cases", "",
           "A case passes when at least half of its scored repeats pass. Only cases scored in both variants count.", ""]
    base = per_case_pass(scored_rows(runs[0]))
    bname = clean(runs[0]["manifest"].get("variant", "first"))
    for run in runs[1:]:
        other = per_case_pass(scored_rows(run))
        name = clean(run["manifest"].get("variant", os.path.basename(run["folder"].rstrip("/"))))
        shared = sorted(set(base) & set(other))
        a_only = sum(1 for c in shared if base[c] and not other[c])
        b_only = sum(1 for c in shared if other[c] and not base[c])
        out.append(f"- {bname} against {name}: {len(shared)} shared cases; {bname} only {a_only}, {name} only {b_only}; "
                   f"exact McNemar p = {mcnemar_exact(a_only, b_only):.4f}"
                   + ("; fewer than %d shared cases, report no ranking" % min_cell if len(shared) < min_cell else ""))
    out.append("")
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("runs", nargs="+")
    parser.add_argument("--adjudicated")
    parser.add_argument("--min-cell", type=int, default=10)
    args = parser.parse_args(argv)
    adjudicated = None
    if args.adjudicated:
        with open(args.adjudicated, encoding="utf-8") as handle:
            adjudicated = json.load(handle)
    runs = [load_run(f) for f in args.runs]
    lines = ["## Evaluation summary", ""]
    for run in runs:
        lines += summarize(run, adjudicated, args.min_cell)
    if len(runs) > 1:
        lines += compare(runs, args.min_cell)
    sys.stdout.write("\n".join(lines) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

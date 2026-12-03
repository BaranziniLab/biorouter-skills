#!/usr/bin/env python3
"""Self-test of panel_audit.py and panel_recovery.py on invented data in a temporary folder.

Written for Biorouter. Made by the Baranzini Lab (Wanjun Gu, UCSF). Apache-2.0. Run: python3 -I self_test.py
"""
import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
EX = HERE.parent / "examples"


def run(script, *args):
    p = subprocess.run([sys.executable, "-I", str(HERE / script), *args], capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


def write_rows(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main():
    ok = True

    def check(name, cond):
        nonlocal ok
        print(("PASS " if cond else "FAIL ") + name)
        ok = ok and cond

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        panel = EX / "invented_panel.csv"
        cats = EX / "invented_categories.txt"
        rc, out, _ = run("panel_audit.py", "--panel", str(panel), "--n", "12", "--min-per-category", "2",
                         "--require-categories", str(cats))
        check("audit passes the invented panel", rc == 0 and json.loads(out)["passed"])

        rc, _, _ = run("panel_audit.py", "--panel", str(panel), "--n", "13")
        check("audit fails a wrong size", rc == 1)

        rows = list(csv.DictReader(open(panel, encoding="utf-8")))
        bad = [dict(r) for r in rows]
        bad[2]["reason"] = "Hepatocyte marker validated in the tissue and found in CellGuide."
        write_rows(td / "bad_reason.csv", bad)
        rc, out, _ = run("panel_audit.py", "--panel", str(td / "bad_reason.csv"), "--n", "12")
        det = " ".join(f["detail"] for f in json.loads(out)["failures"])
        check("audit rejects a validation and a source no column holds", rc == 1 and "validated_expression" in det and "src_cellguide" in det)

        dup = [dict(r) for r in rows]
        dup[1]["gene"] = "alb"
        write_rows(td / "dup.csv", dup)
        rc, out, _ = run("panel_audit.py", "--panel", str(td / "dup.csv"), "--n", "12")
        check("audit rejects a repeated symbol written in another case", rc == 1 and "repeats" in out)

        miss = [r for r in rows if r["category"] != "macrophage"]
        write_rows(td / "miss.csv", miss)
        rc, out, _ = run("panel_audit.py", "--panel", str(td / "miss.csv"), "--n", "10", "--require-categories", str(cats))
        check("audit rejects a missing required category", rc == 1 and "required category macrophage" in out)

        neg = [dict(r) for r in rows]
        neg[0]["reason"] = "Hepatocyte marker; not found in CellGuide, found in the reference ranking, PanglaoDB and CellMarker."
        write_rows(td / "neg.csv", neg)
        rc, _, _ = run("panel_audit.py", "--panel", str(td / "neg.csv"), "--n", "12")
        check("audit allows a source named only to say it was absent", rc == 0)

        existing = td / "o.json"
        existing.write_text("{}")
        rc, _, err = run("panel_audit.py", "--panel", str(panel), "--n", "12", "--out", str(existing))
        check("audit refuses to overwrite its output", rc == 2 and "refusing" in err)

        # invented cells: 3 types, 30 genes, the first 6 genes carry the signal
        rng = np.random.default_rng(7)
        genes = [f"G{i:02d}" for i in range(30)]
        recs = []
        for t, base in (("A", 0), ("B", 2), ("C", 4)):
            for _ in range(40):
                v = rng.normal(1.0, 0.3, 30).clip(0)
                v[base:base + 2] += 3.0
                recs.append(dict(zip(genes, np.round(v, 3))) | {"cell_type": t})
        write_rows(td / "cells.csv", recs)
        good = [{"gene": g} for g in genes[:6]]
        write_rows(td / "good_panel.csv", good)
        rc, out, _ = run("panel_recovery.py", "--cells", str(td / "cells.csv"), "--label-column", "cell_type",
                         "--panel", str(td / "good_panel.csv"), "--random-panels", "30", "--seed", "3")
        res = json.loads(out)
        check("recovery passes a panel that holds the signal", rc == 0 and res["balanced_accuracy"] > 0.9)

        weak = [{"gene": g} for g in genes[20:26]]
        write_rows(td / "weak_panel.csv", weak)
        rc, out, _ = run("panel_recovery.py", "--cells", str(td / "cells.csv"), "--label-column", "cell_type",
                         "--panel", str(td / "weak_panel.csv"), "--random-panels", "30", "--seed", "3")
        check("recovery fails a panel of noise genes", rc == 1 and not json.loads(out)["passed"])

        rc, _, err = run("panel_recovery.py", "--cells", str(td / "cells.csv"), "--label-column", "nope",
                         "--panel", str(td / "good_panel.csv"))
        check("recovery reports a missing label column", rc == 2)

    print("ALL PASS" if ok else "SOME FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

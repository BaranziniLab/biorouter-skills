#!/usr/bin/env python3
"""Self-test of check_label_table.py on the invented examples. Written for Biorouter. Made by the Baranzini Lab (Wanjun Gu, UCSF). Apache-2.0. Run: python3 -I self_test.py"""
import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
EX = HERE.parent / "examples"


def run(*args):
    p = subprocess.run([sys.executable, "-I", str(HERE / "check_label_table.py"), *args], capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


def write(path, rows):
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

    cards, allowed, labels = str(EX / "invented_cards.json"), str(EX / "invented_allowed.json"), EX / "invented_labels.csv"
    rows = list(csv.DictReader(open(labels, encoding="utf-8")))
    rc, out, _ = run("--cards", cards, "--allowed", allowed, "--labels", str(labels))
    res = json.loads(out)
    check("the invented table passes and lists the disagreement with the reference", rc == 0 and len(res["disagreements_with_reference"]) == 1)
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        r = [dict(x) for x in rows]
        r[0]["markers_cited"] = "CD3E;FOXP3"
        write(td / "a.csv", r)
        rc, out, _ = run("--cards", cards, "--allowed", allowed, "--labels", str(td / "a.csv"))
        check("a cited marker outside the card fails", rc == 1 and "invented support" in out)
        r = [dict(x) for x in rows]
        r[1]["label"] = "B cell subtype"
        write(td / "b.csv", r)
        rc, out, _ = run("--cards", cards, "--allowed", allowed, "--labels", str(td / "b.csv"))
        check("a label outside the closed list fails", rc == 1 and "not 'B cell'" in out)
        r = [dict(x) for x in rows]
        r[0]["label"] = "CD4"
        write(td / "c.csv", r)
        rc, out, _ = run("--cards", cards, "--allowed", allowed, "--labels", str(td / "c.csv"))
        check("a substring of an allowed label fails", rc == 1)
        write(td / "d.csv", [dict(x) for x in rows[:2]])
        rc, out, _ = run("--cards", cards, "--allowed", allowed, "--labels", str(td / "d.csv"))
        check("a cluster with no row fails", rc == 1 and "cluster 2 has 0 rows" in out)
        r = [dict(x) for x in rows]
        r[0]["ontology_id"] = ""
        write(td / "e.csv", r)
        rc, out, _ = run("--cards", cards, "--allowed", allowed, "--labels", str(td / "e.csv"))
        check("a label with no ontology id fails", rc == 1 and "ontology_id" in out)
        o = td / "o.json"
        o.write_text("{}")
        rc, _, err = run("--cards", cards, "--allowed", allowed, "--labels", str(labels), "--out", str(o))
        check("it refuses to overwrite its output", rc == 2)
    print("ALL PASS" if ok else "SOME FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

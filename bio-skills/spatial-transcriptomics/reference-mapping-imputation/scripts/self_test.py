#!/usr/bin/env python3
"""Self-test of split_genes.py, score_heldout.py and estimate_cost.py on invented data in a temporary folder.

Written for Biorouter. Made by the Baranzini Lab (Wanjun Gu, UCSF). Apache-2.0. Run: python3 -I self_test.py
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent


def run(script, *args):
    p = subprocess.run([sys.executable, "-I", str(HERE / script), *args], capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


def main():
    ok = True

    def check(name, cond):
        nonlocal ok
        print(("PASS " if cond else "FAIL ") + name)
        ok = ok and cond

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        rng = np.random.default_rng(5)
        genes = [f"G{i:02d}" for i in range(60)]
        pd.DataFrame({"gene": genes, "sparsity": rng.uniform(0, 1, 60), "is_marker": rng.integers(0, 2, 60)}).to_csv(td / "genes.csv", index=False)

        rc, _, _ = run("split_genes.py", "--genes", str(td / "genes.csv"), "--out", str(td / "split.json"), "--seed", "2")
        sp = json.loads((td / "split.json").read_text())
        check("split writes disjoint train and test lists", rc == 0 and not set(sp["train"]) & set(sp["test"]) and len(sp["test"]) >= 10)
        rc, _, _ = run("split_genes.py", "--genes", str(td / "genes.csv"), "--out", str(td / "split.json"))
        check("split refuses to overwrite", rc == 2)
        pd.DataFrame({"gene": genes[:12]}).to_csv(td / "few.csv", index=False)
        rc, _, err = run("split_genes.py", "--genes", str(td / "few.csv"), "--out", str(td / "few.json"))
        check("split stops when too few genes would be held out", rc == 1 and "at least" in err)
        pd.DataFrame({"gene": ["A", "a"]}).to_csv(td / "dup.csv", index=False)
        rc, _, _ = run("split_genes.py", "--genes", str(td / "dup.csv"), "--out", str(td / "dup.json"))
        check("split rejects symbols that differ only in case", rc == 2)

        # invented measured data: 80 spots, 3 types; mean by type plus noise
        types = np.repeat(["A", "B", "C"], [30, 30, 20])
        means = rng.uniform(0, 3, (3, 60))
        meas = np.vstack([means[{"A": 0, "B": 1, "C": 2}[t]] + rng.normal(0, 0.4, 60) for t in types]).clip(0)
        ids = [f"s{i}" for i in range(80)]
        mdf = pd.DataFrame(meas, index=ids, columns=genes)
        mdf.to_csv(td / "measured.csv")
        good = mdf + rng.normal(0, 0.15, mdf.shape)  # tracks within-type variation
        good.to_csv(td / "predicted.csv")
        pd.DataFrame(means, index=["A", "B", "C"], columns=genes).to_csv(td / "means.csv")
        pd.DataFrame({"type": types}, index=ids).to_csv(td / "assigned.csv")
        rc, out, _ = run("score_heldout.py", "--measured", str(td / "measured.csv"), "--predicted", str(td / "predicted.csv"),
                         "--split", str(td / "split.json"), "--reference-means", str(td / "means.csv"),
                         "--assigned", str(td / "assigned.csv"), "--out", str(td / "o.json"), "--table", str(td / "t.csv"))
        res = json.loads(out) if rc == 0 else {}
        check("score reports held-out genes and a baseline comparison",
              rc == 0 and res["held_out_genes_scored"] == len(sp["test"]) and res["fraction_genes_beating_baseline"] is not None)
        check("a prediction that tracks within-type variation beats the cluster-mean baseline", res.get("fraction_genes_beating_baseline", 0) > 0.8)

        bad = dict(sp)
        bad["train"] = sp["train"] + [sp["test"][0]]
        (td / "bad.json").write_text(json.dumps(bad))
        rc, _, err = run("score_heldout.py", "--measured", str(td / "measured.csv"), "--predicted", str(td / "predicted.csv"),
                         "--split", str(td / "bad.json"), "--out", str(td / "o2.json"), "--table", str(td / "t2.csv"))
        check("score refuses a held-out gene that was in the train list", rc == 1 and "train list" in err)

        tiny = {"train": sp["train"], "test": sp["test"][:2]}
        (td / "tiny.json").write_text(json.dumps(tiny))
        rc, _, err = run("score_heldout.py", "--measured", str(td / "measured.csv"), "--predicted", str(td / "predicted.csv"),
                         "--split", str(td / "tiny.json"), "--out", str(td / "o3.json"), "--table", str(td / "t3.csv"))
        check("score refuses a held-out set under the minimum", rc == 1)

        rc, _, err = run("score_heldout.py", "--measured", str(td / "measured.csv"), "--predicted", str(td / "predicted.csv"),
                         "--split", str(td / "split.json"), "--out", str(td / "o.json"), "--table", str(td / "t4.csv"))
        check("score refuses to overwrite its output", rc == 2)

        rc, out, _ = run("estimate_cost.py", "--reference-cells", "1000", "--spatial-units", "1000", "--reference-genes", "500")
        check("cost estimate passes a small run", rc == 0)
        rc, out, _ = run("estimate_cost.py", "--reference-cells", "100000", "--spatial-units", "50000", "--reference-genes", "30000", "--mapped-genes", "500")
        check("cost estimate asks before a 100000 by 50000 dense matrix", rc == 1 and "ASK" in out)
    print("ALL PASS" if ok else "SOME FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

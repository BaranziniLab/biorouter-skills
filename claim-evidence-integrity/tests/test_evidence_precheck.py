"""Known-answer tests for scripts/evidence_precheck.py and scripts/score_judge_eval.py.
All data is invented. Run with:  python3 -m unittest discover -s claim-evidence-integrity/tests
"""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))

import evidence_precheck as ep  # noqa: E402
import score_judge_eval as sj  # noqa: E402


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name) / "project"
        (self.root / "results").mkdir(parents=True)
        (self.root / "results" / "eval.json").write_text(json.dumps({
            "metrics": {"auc": 0.853, "n": 412, "label": "x"},
            "folds": [{"auc": 0.81}, {"auc": 0.9}],
            "note": "best fold auc 0.91 on 2024-03-07",
        }))
        (self.root / "results" / "arms.csv").write_text(
            "arm,n,mean\ntreated,60,4.2\ncontrol,58,3.9\ncontrol,12,9.9\n")
        (self.root / "results" / "arms.tsv").write_text("arm\tn\nA\t7\nB\t8\n")
        self.addCleanup(self._tmp.cleanup)

    def check(self, **claim):
        return ep.check_claim(claim, self.root)


class Matching(Base):
    def test_exact_number_without_key(self):
        self.assertEqual(self.check(value="412", source="results/eval.json")["status"], "verified")

    def test_trailing_zero_equal_but_different_number_not(self):
        self.assertEqual(self.check(value="0.8530", source="results/eval.json")["status"], "verified")
        self.assertEqual(self.check(value="0.85", source="results/eval.json")["status"], "value_not_found")

    def test_date_fragment_never_matches(self):
        self.assertEqual(self.check(value="2024", source="results/eval.json")["status"], "value_not_found")
        self.assertEqual(self.check(value="07", source="results/eval.json")["status"], "value_not_found")

    def test_missing_path(self):
        self.assertEqual(self.check(value="1", source="results/none.json")["status"], "path_missing")

    def test_unparseable(self):
        self.assertEqual(self.check(value="", source="results/eval.json")["status"], "unparseable")
        self.assertEqual(self.check(value="3", source="")["status"], "unparseable")

    def test_percent_flag_must_agree(self):
        (self.root / "results" / "t.txt").write_text("rate 12%\nother 12\n")
        self.assertEqual(self.check(value="12%", source="results/t.txt")["status"], "verified")
        (self.root / "results" / "u.txt").write_text("rate 12 percent\n")
        self.assertEqual(self.check(value="12%", source="results/u.txt")["status"], "value_not_found")


class KeyBinding(Base):
    def test_bound_json_key_verified(self):
        self.assertEqual(self.check(value="0.853", source="results/eval.json", key="metrics.auc")["status"], "verified")

    def test_number_present_under_another_key_is_a_mismatch(self):
        r = self.check(value="412", source="results/eval.json", key="metrics.auc")
        self.assertEqual(r["status"], "mismatch")
        self.assertTrue(r["found_elsewhere"])

    def test_rounding_to_claimed_precision(self):
        self.assertEqual(self.check(value="0.85", source="results/eval.json", key="metrics.auc")["status"], "rounded_match")
        self.assertEqual(self.check(value="0.86", source="results/eval.json", key="metrics.auc")["status"], "mismatch")
        self.assertEqual(self.check(value="0.9", source="results/eval.json", key="metrics.auc")["status"], "rounded_match")

    def test_inflated_number_is_not_verified(self):
        self.assertEqual(self.check(value="85.3", source="results/eval.json", key="metrics.auc")["status"], "mismatch")

    def test_list_index_key(self):
        self.assertEqual(self.check(value="0.9", source="results/eval.json", key="folds[1].auc")["status"], "verified")
        self.assertEqual(self.check(value="0.9", source="results/eval.json", key="folds[5].auc")["status"], "key_missing")

    def test_csv_row_selection(self):
        ok = self.check(value="4.2", source="results/arms.csv", key="mean", row={"column": "arm", "equals": "treated"})
        self.assertEqual(ok["status"], "verified")
        ambiguous = self.check(value="3.9", source="results/arms.csv", key="mean", row={"column": "arm", "equals": "control"})
        self.assertEqual(ambiguous["status"], "row_ambiguous")
        by_index = self.check(value="9.9", source="results/arms.csv", key="mean", row={"index": 2})
        self.assertEqual(by_index["status"], "verified")
        self.assertEqual(self.check(value="7", source="results/arms.tsv", key="n", row={"index": 0})["status"], "verified")

    def test_wrong_row_is_a_mismatch(self):
        r = self.check(value="3.9", source="results/arms.csv", key="mean", row={"column": "arm", "equals": "treated"})
        self.assertEqual(r["status"], "mismatch")

    def test_raw_value_hidden_unless_asked(self):
        claim = {"value": "0.9", "source": "results/eval.json", "key": "metrics.auc"}
        self.assertNotIn("raw", ep.check_claim(claim, self.root))
        self.assertEqual(ep.check_claim(claim, self.root, show_raw=True)["raw"], "0.853")


class Confinement(Base):
    def test_parent_hop_and_absolute_refused(self):
        (self.root.parent / "secret.json").write_text('{"v": 5}')
        self.assertEqual(self.check(value="5", source="../secret.json")["status"], "outside_root")
        self.assertEqual(self.check(value="5", source=str(self.root.parent / "secret.json"))["status"], "outside_root")

    def test_symlink_out_of_root_refused(self):
        (self.root.parent / "secret.json").write_text('{"v": 5}')
        try:
            os.symlink(self.root.parent / "secret.json", self.root / "results" / "link.json")
        except (OSError, NotImplementedError):
            self.skipTest("symlinks unavailable")
        self.assertEqual(self.check(value="5", source="results/link.json")["status"], "outside_root")
        self.assertEqual(self.check(value="5", source="results/*.json")["status"], "value_not_found")

    def test_glob_with_parent_refused(self):
        (self.root.parent / "secret.json").write_text('{"v": 5}')
        self.assertEqual(self.check(value="5", source="../*.json")["status"], "outside_root")

    def test_oversize_file_not_read(self):
        old = ep.MAX_BYTES
        ep.MAX_BYTES = 10
        try:
            self.assertEqual(self.check(value="412", source="results/eval.json")["status"], "too_large")
        finally:
            ep.MAX_BYTES = old


class AuditState(Base):
    def test_no_claims_is_not_applicable(self):
        self.assertEqual(ep.check_batch([], self.root)["audit_state"], "NOT_APPLICABLE")

    def test_numbers_without_raw_outputs_is_blocked(self):
        out = ep.check_batch([{"value": "3", "source": "results/missing.csv"}], self.root)
        self.assertEqual(out["audit_state"], "BLOCKED")

    def test_checked_and_exit_codes(self):
        batch = self.root.parent / "b.json"
        batch.write_text(json.dumps([{"id": "c1", "value": "0.853", "source": "results/eval.json", "key": "metrics.auc"}]))
        self.assertEqual(ep.main([str(self.root), "--batch", str(batch)]), 0)
        batch.write_text(json.dumps([{"id": "c1", "value": "0.99", "source": "results/eval.json", "key": "metrics.auc"}]))
        self.assertEqual(ep.main([str(self.root), "--batch", str(batch)]), 1)
        batch.write_text('{"not": "a list"}')
        self.assertEqual(ep.main([str(self.root), "--batch", str(batch)]), 2)
        batch.write_text("[]")
        self.assertEqual(ep.main([str(self.root), "--batch", str(batch)]), 1)


class Inventory(Base):
    def test_inventory_holds_counts_and_no_values(self):
        inv = ep.inventory(self.root)
        text = json.dumps(inv)
        by = {f["path"]: f for f in inv["files"]}
        self.assertEqual(by["results/arms.csv"]["rows"], 3)
        self.assertEqual(by["results/arms.csv"]["columns"], 3)
        for leaked in ("treated", "control", "0.853", "best fold", "mean"):
            self.assertNotIn(leaked, text)
        self.assertEqual(len(by["results/eval.json"]["sha256"]), 64)

    def test_inventory_skips_links_and_hidden(self):
        (self.root / ".hidden").mkdir()
        (self.root / ".hidden" / "x.csv").write_text("a\n1\n")
        paths = [f["path"] for f in ep.inventory(self.root)["files"]]
        self.assertFalse(any(".hidden" in p for p in paths))


EVAL = HERE.parent / "assets" / "judge-eval"


def finding(check, sev, loc, quote, conf="high"):
    return {"check_id": check, "lane": "judge", "severity": sev, "confidence": conf, "location": loc,
            "evidence_quote": quote, "rationale": "r", "suggested_fix": "f"}


class JudgeScoring(unittest.TestCase):
    def setUp(self):
        self.doc = (EVAL / "planted.md").read_text()
        self.key = json.loads((EVAL / "planted.key.json").read_text())
        self.good = [
            finding("inconsistent-number", "P0", "Discussion", "Sensitivity was 0.78 in the same sample"),
            finding("unsupported-claim", "P0", "Summary", "guarantees that no urgent case is missed"),
            finding("limitations-present", "P0", "Conclusion", "Clinics should adopt the tool."),
            finding("acronym-undefined", "P1", "Methods", "The pAUC was also computed"),
            finding("uncertainty-reported", "P1", "Results", "9 were later judged urgent"),
        ]

    def test_full_recall_passes(self):
        self.assertTrue(sj.score(self.doc, self.key, self.good)["pass"])

    def test_missing_planted_p0_fails(self):
        r = sj.score(self.doc, self.key, self.good[1:])
        self.assertFalse(r["pass"])
        self.assertTrue(any("P1-number" in p for p in r["problems"]))

    def test_wrong_severity_does_not_count(self):
        bad = [dict(self.good[0], severity="P1")] + self.good[1:]
        self.assertFalse(sj.score(self.doc, self.key, bad)["pass"])

    def test_invented_quote_fails(self):
        bad = self.good + [finding("flow", "P2", "Methods", "a sentence the document never contains")]
        self.assertFalse(sj.score(self.doc, self.key, bad)["pass"])

    def test_p0_at_low_confidence_fails(self):
        bad = [dict(self.good[0], confidence="low")] + self.good[1:]
        self.assertFalse(sj.score(self.doc, self.key, bad)["pass"])

    def test_missing_key_in_finding_fails(self):
        broken = dict(self.good[0])
        del broken["rationale"]
        self.assertFalse(sj.score(self.doc, self.key, [broken] + self.good[1:])["pass"])

    def test_clean_control_empty_list_passes_and_p0_fails(self):
        doc = (EVAL / "clean-control.md").read_text()
        key = json.loads((EVAL / "clean-control.key.json").read_text())
        self.assertTrue(sj.score(doc, key, [])["pass"])
        p0 = [finding("unsupported-claim", "P0", "Summary", "The result applies to this clinic and period only.")]
        self.assertFalse(sj.score(doc, key, p0)["pass"])

    def test_summary_pseudo_finding_is_ignored(self):
        extra = self.good + [{"check_id": "summary", "lane": "judge", "severity": "P2", "confidence": "high",
                              "location": "document", "evidence_quote": "", "rationale": "r", "suggested_fix": "f"}]
        self.assertTrue(sj.score(self.doc, self.key, extra)["pass"])


if __name__ == "__main__":
    unittest.main()

"""Tests for the screening, flow, continuous-outcome and meta-research helpers. Invented data only."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import continuous_outcomes as co
import meta_research_screen as mr
import prisma_flow_check as pf
import screening_agreement as sa
import screening_audit as au


def row(rid, who, typ, dec, role="reviewer", reason="", ver="v1"):
    return {"record_id": rid, "reviewer": who, "reviewer_type": typ, "role": role,
            "decision": dec, "reason": reason, "protocol_version": ver}


class Agreement(unittest.TestCase):
    def test_kappa_and_pabak(self):
        pairs = [("include", "include")] * 40 + [("exclude", "exclude")] * 40 + [("include", "exclude")] * 10 + [("exclude", "include")] * 10
        r = sa.agreement(pairs, ("include", "exclude"))
        self.assertAlmostEqual(r["percent_agreement"], 0.8)
        self.assertAlmostEqual(r["kappa"], 0.6)
        self.assertAlmostEqual(r["pabak"], 0.6)

    def test_kappa_is_low_when_one_category_dominates_but_pabak_is_not(self):
        pairs = [("exclude", "exclude")] * 90 + [("include", "include")] * 1 + [("include", "exclude")] * 5 + [("exclude", "include")] * 4
        r = sa.agreement(pairs, ("include", "exclude"))
        self.assertLess(r["kappa"], 0.3)
        self.assertGreater(r["pabak"], 0.8)

    def test_rejects_unknown_decision_and_wrong_reviewer_count(self):
        rows = [{"record_id": "1", "reviewer": "a", "decision": "maybe"}]
        pairs, problems, _ = sa.load_pairs(rows, False)
        self.assertTrue(problems)


class Audit(unittest.TestCase):
    def test_ai_cannot_be_the_sole_excluder(self):
        rows = [row("1", "ai1", "ai", "exclude", reason="wrong population"), row("1", "ai2", "ai", "exclude", reason="wrong population")]
        f, _ = au.audit(rows, "v1")
        self.assertTrue(any(x.startswith("AI_SOLE_EXCLUDER 1") for x in f))

    def test_human_exclusion_with_ai_second_reviewer_passes(self):
        rows = [row("1", "h", "human", "exclude", reason="wrong design"), row("1", "ai", "ai", "exclude", reason="wrong design")]
        f, _ = au.audit(rows, "v1")
        self.assertEqual(f, [])

    def test_conflict_needs_a_human_resolver(self):
        rows = [row("1", "h", "human", "include"), row("1", "ai", "ai", "exclude", reason="x")]
        f, _ = au.audit(rows, "v1")
        self.assertTrue(any(x.startswith("CONFLICT_UNRESOLVED") for x in f))
        rows.append(row("1", "h2", "human", "include", role="resolver"))
        f, _ = au.audit(rows, "v1")
        self.assertFalse(any(x.startswith("CONFLICT_UNRESOLVED") for x in f))

    def test_uncertain_needs_a_human_resolver(self):
        for rows in ([row("1", "ai", "ai", "uncertain")],
                     [row("1", "ai", "ai", "uncertain"), row("1", "h", "human", "include")]):
            f, _ = au.audit(rows, "v1")
            self.assertTrue(any(x.startswith("UNCERTAIN_UNRESOLVED 1") for x in f))
        rows = [row("1", "ai", "ai", "uncertain"), row("1", "h", "human", "include", role="resolver")]
        f, _ = au.audit(rows, "v1")
        self.assertEqual(f, [])

    def test_uncertain_human_resolver_cannot_clear_audit_findings(self):
        rows = [
            row("1", "ai", "ai", "exclude", reason="x"),
            row("1", "h", "human", "include"),
            row("1", "h2", "human", "uncertain", role="resolver"),
        ]
        findings, _ = au.audit(rows, "v1")
        self.assertEqual({x.split()[0] for x in findings},
                         {"AI_SOLE_EXCLUDER", "CONFLICT_UNRESOLVED", "UNCERTAIN_UNRESOLVED"})

    def test_human_resolvers_must_agree_on_a_definite_decision(self):
        rows = [
            row("1", "ai", "ai", "include"),
            row("1", "h1", "human", "exclude", role="resolver", reason="x"),
        ]
        cases = [
            ("include", "", ["CONFLICT_UNRESOLVED 1"]),
            ("uncertain", "", ["CONFLICT_UNRESOLVED 1", "UNCERTAIN_UNRESOLVED 1"]),
            ("exclude", "x", []),
        ]
        for decision, reason, expected in cases:
            with self.subTest(decision=decision):
                other = row("1", "h2", "human", decision, role="resolver", reason=reason)
                findings, _ = au.audit(rows + [other], "v1")
                self.assertEqual(findings, expected)

    def test_no_silent_defaults_version_and_count(self):
        rows = [row("1", "h", "human", ""), row("2", "h", "human", "include", ver="v0")]
        f, _ = au.audit(rows, "v1", expect_n=3)
        kinds = {x.split()[0] for x in f}
        self.assertTrue({"MISSING_DECISION", "PROTOCOL_VERSION", "COUNT"} <= kinds)

    def test_exclude_needs_a_reason(self):
        f, _ = au.audit([row("1", "h", "human", "exclude")], "v1")
        self.assertTrue(any(x.startswith("EXCLUDE_NO_REASON") for x in f))

    def test_sample_is_seeded_and_sized(self):
        ids = [str(i) for i in range(500)]
        a = au.draw_sample(ids, 7, 0.1, 20)
        self.assertEqual(a, au.draw_sample(ids, 7, 0.1, 20))
        self.assertEqual(len(a), 50)
        self.assertEqual(len(au.draw_sample(ids[:30], 7, 0.1, 20)), 20)
        self.assertEqual(len(au.draw_sample(ids[:5], 7, 0.1, 20)), 5)

    def test_pilot_gate_fails_closed(self):
        gold = [{"record_id": str(i), "decision": "include" if i < 12 else "exclude"} for i in range(40)]
        good = [{"record_id": r["record_id"], "decision": r["decision"]} for r in gold]
        self.assertEqual(au.pilot(gold, good, 0.95, 10)["verdict"], "PASS")
        bad = [dict(r) for r in good]
        bad[0]["decision"] = "exclude"
        self.assertEqual(au.pilot(gold, bad, 0.95, 10)["verdict"], "FAIL")
        few = au.pilot(gold[:8], good[:8], 0.95, 10)
        self.assertEqual(few["verdict"], "FAIL")
        short = au.pilot(gold, good[:30], 0.95, 10)
        self.assertEqual(short["verdict"], "FAIL")

    def test_pilot_rejects_malformed_or_mismatched_tables(self):
        includes = [{"record_id": str(i), "decision": "include"} for i in range(10)]
        excluded = {"record_id": "10", "decision": "exclude"}
        full = includes + [excluded]
        ai_retained = includes + [dict(excluded, decision="uncertain")]
        self.assertEqual(au.pilot(full, ai_retained, 0.95, 10)["verdict"], "PASS")
        cases = [
            (full + [excluded], full, "gold row 13: duplicate record_id"),
            (full, full + [excluded], "AI row 13: duplicate record_id"),
            (includes + [dict(excluded, decision="typo")], full, "gold row 12: invalid decision"),
            (includes + [dict(excluded, decision="uncertain")], full, "gold row 12: invalid decision"),
            (full, includes + [{"record_id": "10"}], "AI row 12: invalid decision"),
            (full, includes + [{"decision": "exclude"}], "AI row 12: missing record_id"),
            (includes, full, "record IDs absent from the gold table"),
        ]
        for gold_rows, ai_rows, expected_note in cases:
            with self.subTest(note=expected_note):
                result = au.pilot(gold_rows, ai_rows, 0.95, 10)
                self.assertEqual(result["verdict"], "FAIL")
                self.assertTrue(any(expected_note in note for note in result["notes"]))


class Flow(unittest.TestCase):
    base = {"records_identified": 1000, "duplicates_removed": 200, "records_screened": 800, "records_excluded": 740,
            "reports_sought": 60, "reports_not_retrieved": 5, "reports_assessed": 55, "reports_excluded": 40,
            "reports_included": 15, "studies_included": 12,
            "records_by_source": [{"label": "Database A", "count": 600}, {"label": "Database B", "count": 400}],
            "reports_excluded_reasons": [{"label": "Wrong design", "count": 25}, {"label": "Wrong outcome", "count": 15}]}

    def test_consistent_flow_passes(self):
        self.assertEqual(pf.check(self.base), [])

    def test_mermaid_accounts_for_other_removals_before_screening(self):
        counts = dict(self.base, records_removed_other=10, records_screened=790, records_excluded=730)
        self.assertEqual(pf.check(counts), [])
        self.assertIn('A --> A3["Records removed for other reasons (n = 10)"]', pf.render_mermaid(counts))
        self.assertNotIn("Records removed for other reasons", pf.render_mermaid(self.base))

    def test_each_identity_can_fail(self):
        for key, delta in [("records_screened", 1), ("records_excluded", 1), ("reports_assessed", 1), ("reports_included", 1)]:
            d = dict(self.base); d[key] += delta
            self.assertTrue(pf.check(d), key)
        d = dict(self.base); d["reports_excluded_reasons"] = [{"label": "x", "count": 39}]
        self.assertTrue(pf.check(d))
        d = dict(self.base); d["studies_included"] = 16
        self.assertTrue(pf.check(d))

    def test_labels_are_neutralised(self):
        d = dict(self.base)
        d["reports_excluded_reasons"] = [{"label": 'x"]; $(touch z) #', "count": 25}, {"label": "y", "count": 15}]
        out = pf.render_mermaid(d)
        self.assertNotIn("$(", out)
        self.assertNotIn(";", out.split("Reports excluded")[1].split("\n")[0].replace("&", ""))

    def test_cli_refuses_to_overwrite_and_to_leave_the_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = os.path.realpath(tmp)
            Path(tmp, "c.json").write_text(json.dumps(self.base))
            run = lambda *a: subprocess.run([sys.executable, "-I", str(SCRIPTS / "prisma_flow_check.py"), *a], cwd=tmp, capture_output=True, text=True)
            self.assertEqual(run("c.json", "--output", "flow.txt").returncode, 0)
            self.assertNotEqual(run("c.json", "--output", "flow.txt").returncode, 0)
            self.assertEqual(run("c.json", "--output", "flow.txt", "--overwrite").returncode, 0)
            self.assertNotEqual(run("c.json", "--output", "../escape.txt").returncode, 0)
            os.symlink(os.path.join(tmp, "target"), os.path.join(tmp, "link.txt"))
            self.assertNotEqual(run("c.json", "--output", "link.txt", "--overwrite").returncode, 0)
            self.assertFalse(Path(tmp, "target").exists())


class Isolated(unittest.TestCase):
    def test_every_script_starts_under_isolated_mode(self):
        for name in ("screening_agreement", "screening_audit", "prisma_flow_check", "continuous_outcomes", "meta_research_screen"):
            r = subprocess.run([sys.executable, "-I", str(SCRIPTS / (name + ".py")), "--help"], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, name + r.stderr)


class Continuous(unittest.TestCase):
    def test_sd_conversions(self):
        self.assertAlmostEqual(co.sd_from_se(0.5, 100), 5.0)
        self.assertAlmostEqual(co.sd_from_ci(4.0, 6.0, 100, 0.95), 10 * 2.0 / (2 * co.t_quantile(0.95, 99)), places=6)
        self.assertAlmostEqual(co.t_quantile(0.95, 99), 1.984, places=2)
        self.assertAlmostEqual(co.t_quantile(0.95, 10), 2.228, places=3)

    def test_median_iqr(self):
        m, s = co.mean_sd_from_median_iqr(50, 40, 60, 100)
        self.assertAlmostEqual(m, 50.0)
        self.assertAlmostEqual(s, 20 / (2 * 0.6745), delta=0.5)
        with self.assertRaises(ValueError):
            co.mean_sd_from_median_iqr(70, 40, 60, 100)

    def test_change_sd_and_design_effect(self):
        self.assertAlmostEqual(co.change_sd(10, 10, 0.5), 10.0)
        self.assertAlmostEqual(co.change_sd(10, 10, 0.0), 200 ** 0.5)
        de, eff = co.design_effect(20, 0.05, 400)
        self.assertAlmostEqual(de, 1.95)
        self.assertAlmostEqual(eff, 400 / 1.95)
        with self.assertRaises(ValueError):
            co.change_sd(10, 10, 1.5)


class MetaResearch(unittest.TestCase):
    def test_caliper_and_pcurve(self):
        ps = [0.049] * 30 + [0.051] * 10 + [0.01] * 5
        c = mr.caliper(ps, 0.05)
        self.assertEqual((c["just_below"], c["just_above"]), (30, 10))
        self.assertLess(c["one_sided_p"], 0.01)
        pc = mr.p_curve([0.049] * 20 + [0.001] * 2)
        self.assertLess(pc["left_skew_p"], 0.01)
        self.assertAlmostEqual(mr.binom_upper(0, 4), 1.0)


if __name__ == "__main__":
    unittest.main()

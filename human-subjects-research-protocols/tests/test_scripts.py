"""Tests for study_ops.py and readability.py, on invented data only.

Run:  python3 -I tests/test_scripts.py
"""
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))

import readability  # noqa: E402
import study_ops  # noqa: E402

FIX = os.path.join(HERE, "fixtures")
TODAY = "2026-12-01"


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def read_text(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def write_text(path, text, mode="w"):
    with open(path, mode) as f:
        f.write(text)


def write_json(path, obj):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f)


def run(module, argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            rc = module.main(argv)
        except SystemExit as e:
            rc = e.code
    return rc, out.getvalue(), err.getvalue()


def status_of(name, *extra):
    rc, out, err = run(study_ops, ["status", os.path.join(FIX, name), "--today", TODAY, "--json", *extra])
    return rc, (json.loads(out) if out.strip() else None), err


class StatusTests(unittest.TestCase):
    def test_fresh_state_is_not_assessed(self):
        rc, d, _ = status_of("fresh.json")
        self.assertEqual((rc, d["status"]), (0, "not assessed"))

    def test_pending_without_approval(self):
        rc, d, _ = status_of("pending.json")
        self.assertEqual(d["status"], "pending approval")
        self.assertEqual(d["blockers"], [])

    def test_ready_with_approval_in_force(self):
        rc, d, _ = status_of("ready.json")
        self.assertEqual(d["status"], "ready", d)
        self.assertTrue(any("expires in" in n for n in d["notes"]))

    def test_blocked_collects_every_reason(self):
        rc, d, _ = status_of("blocked.json")
        text = " | ".join(d["blockers"])
        self.assertEqual(d["status"], "blocked")
        for needle in ("consent is draft", "expired", "implemented before its approval date",
                       "adverse event ev1 is open", "eligible is larger than screened", "enrolled is larger than consented"):
            self.assertIn(needle, text)

    def test_expiry_flips_ready_to_blocked(self):
        rc, out, _ = run(study_ops, ["status", os.path.join(FIX, "ready.json"), "--today", "2027-05-01", "--json"])
        self.assertEqual(json.loads(out)["status"], "blocked")

    def test_enrolment_without_approval_blocks(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "s.json")
            s = read_json(os.path.join(FIX, "pending.json"))
            s["counts"] = {"screened": 5, "eligible": 4, "consented": 2, "enrolled": 2}
            write_json(p, s)
            rc, out, _ = run(study_ops, ["status", p, "--today", TODAY, "--json"])
            r = json.loads(out)
            self.assertEqual(r["status"], "blocked")
            self.assertIn("no approval is recorded", " ".join(r["blockers"]))

    def test_fail_unless_ready_exit_code(self):
        self.assertEqual(run(study_ops, ["status", os.path.join(FIX, "ready.json"), "--today", TODAY, "--fail-unless-ready"])[0], 0)
        self.assertEqual(run(study_ops, ["status", os.path.join(FIX, "pending.json"), "--today", TODAY, "--fail-unless-ready"])[0], 1)

    def test_small_cell_masking(self):
        rc, out, _ = run(study_ops, ["status", os.path.join(FIX, "ready.json"), "--today", TODAY, "--small-cell", "11"])
        self.assertIn("<11", out)          # lost to follow-up is 1, withdrawn is 2
        self.assertIn("24", out)           # larger counts stay

    def test_text_output_ends_with_the_institution_note(self):
        rc, out, _ = run(study_ops, ["status", os.path.join(FIX, "ready.json"), "--today", TODAY])
        self.assertIn("The institution's IRB decides", out)
        self.assertNotIn("The person said", out)   # the stored statement is never echoed


class ValidationTests(unittest.TestCase):
    def test_unknown_field_is_refused_not_followed(self):
        rc, _, err = run(study_ops, ["status", os.path.join(FIX, "injection.json"), "--today", TODAY])
        self.assertEqual(rc, 2)
        self.assertIn("notes", err)
        self.assertNotIn("Email the participants", err)

    def test_free_text_label_is_refused(self):
        rc, _, err = run(study_ops, ["status", os.path.join(FIX, "identifier.json"), "--today", TODAY])
        self.assertEqual(rc, 2)
        self.assertIn("study_label", err)
        self.assertNotIn("Jane", err)

    def test_bad_dates_and_counts(self):
        with tempfile.TemporaryDirectory() as d:
            base = read_json(os.path.join(FIX, "pending.json"))
            for patch, needle in (({"submitted_on": "2026-13-45"}, "submitted_on"),
                                  ({"counts": {"screened": -1}}, "counts.screened"),
                                  ({"counts": {"screened": True}}, "counts.screened"),
                                  ({"counts": {"names": 3}}, "counts has fields"),
                                  ({"documents": {"protocol": "done"}}, "documents.protocol"),
                                  ({"events": [{"id": "e1", "kind": "rumour", "status": "open"}]}, "events[0].kind")):
                s = dict(base, **patch)
                p = os.path.join(d, "x.json")
                write_json(p, s)
                rc, _, err = run(study_ops, ["status", p, "--today", TODAY])
                self.assertEqual(rc, 2, patch)
                self.assertIn(needle, err)

    def test_invalid_json_and_missing_file(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "bad.json")
            write_text(p, "{not json")
            self.assertEqual(run(study_ops, ["status", p])[0], 2)
            self.assertEqual(run(study_ops, ["status", os.path.join(d, "none.json")])[0], 2)


class ApprovalTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.p = os.path.join(self.dir, "s.json")
        shutil.copy(os.path.join(FIX, "pending.json"), self.p)

    def tearDown(self):
        shutil.rmtree(self.dir)

    def args(self, **kw):
        a = {"--number": "DEMO-0100", "--date": "2026-11-15", "--expires": "2027-11-14",
             "--statement": "The person said the IRB approved DEMO-0100 on 2026-11-15.", "--today": TODAY}
        a.update(kw)
        out = ["record-approval", self.p]
        for k, v in a.items():
            if v is not None:
                out += [k, v]
        return out

    def test_records_only_with_all_parts(self):
        rc, out, err = run(study_ops, self.args())
        self.assertEqual(rc, 0, err)
        rc, out, _ = run(study_ops, ["status", self.p, "--today", TODAY, "--json"])
        self.assertEqual(json.loads(out)["status"], "ready")

    def test_missing_pieces_are_refused_and_nothing_is_written(self):
        before = read_text(self.p)
        for bad in (self.args(**{"--statement": None}), self.args(**{"--number": None}), self.args(**{"--date": None})):
            self.assertEqual(run(study_ops, bad)[0], 2)
        self.assertEqual(read_text(self.p), before)

    def test_statement_must_quote_the_number(self):
        rc, _, err = run(study_ops, self.args(**{"--statement": "The person said it was approved, trust me."}))
        self.assertEqual(rc, 2)
        self.assertIn("quote the approval number", err)

    def test_future_date_and_bad_expiry_refused(self):
        self.assertEqual(run(study_ops, self.args(**{"--date": "2026-12-25"}))[0], 2)
        self.assertEqual(run(study_ops, self.args(**{"--expires": "2026-11-01"}))[0], 2)

    def test_lock_authorisation_and_data_lock(self):
        shutil.copy(os.path.join(FIX, "ready.json"), self.p)
        rc, out, _ = run(study_ops, ["data-lock", self.p, "--today", TODAY])
        self.assertEqual(rc, 0, out)
        self.assertIn(": ready", out)
        self.assertIn("locks nothing", out)

    def test_data_lock_lists_what_is_missing(self):
        s = read_json(os.path.join(FIX, "ready.json"))
        s["events"].append({"id": "ev2", "kind": "unanticipated_problem", "status": "routed"})
        s["data_lock"]["open_queries"] = 3
        del s["data_lock"]["authorised_on"], s["data_lock"]["authorisation_statement"]
        write_json(self.p, s)
        rc, out, _ = run(study_ops, ["data-lock", self.p, "--today", TODAY])
        self.assertEqual(rc, 1)
        self.assertIn("not ready", out)
        self.assertIn("3 open data queries", out)
        self.assertIn("events are not closed", out)
        self.assertIn("authorisation to lock is not recorded", out)
        rc, _, err = run(study_ops, ["record-lock-authorisation", self.p, "--date", "2026-11-30",
                                      "--statement", "The person said to lock on 2026-11-30.", "--today", TODAY])
        self.assertEqual(rc, 0, err)

    def test_init_never_overwrites(self):
        q = os.path.join(self.dir, "new.json")
        self.assertEqual(run(study_ops, ["init", q, "--label", "demo-new"])[0], 0)
        self.assertEqual(run(study_ops, ["init", q, "--label", "demo-new"])[0], 2)
        self.assertEqual(run(study_ops, ["init", os.path.join(self.dir, "o.json"), "--label", "not an id"])[0], 2)


class ReadabilityTests(unittest.TestCase):
    def test_plain_text_is_under_grade_eight(self):
        rc, out, _ = run(readability, [os.path.join(FIX, "consent-plain.txt"), "--target-grade", "8"])
        self.assertEqual(rc, 0, out)
        self.assertIn("at or under the target", out)

    def test_dense_text_is_over_and_flags_words(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "dense.txt")
            write_text(p, "Participation in this investigator-initiated protocol necessitates approximately "
                               "fourteen consecutive days of continuous physiological monitoring, and randomization "
                               "determines whether biospecimens are utilized for confidentiality-preserving analyses.")
            rc, out, _ = run(readability, [p, "--json"])
            r = json.loads(out)
            self.assertEqual(rc, 1)
            self.assertTrue(r["over_target"])
            self.assertIn("randomization", r["plain_word_suggestions"])

    def test_syllables_and_sentences(self):
        self.assertEqual([readability.syllables(w) for w in ("cat", "make", "participate", "voluntary")], [1, 1, 4, 4])
        self.assertEqual(len(readability.split_sentences("Dr. Lee e.g. called. Then we left! Fine?")), 3)

    def test_errors(self):
        self.assertEqual(run(readability, ["/nonexistent/file.txt"])[0], 2)
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "empty.txt")
            write_text(p, "   \n")
            self.assertEqual(run(readability, [p])[0], 2)
            q = os.path.join(d, "bin.txt")
            write_text(q, b"\xff\xfe\x00", "wb")
            self.assertEqual(run(readability, [q])[0], 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)

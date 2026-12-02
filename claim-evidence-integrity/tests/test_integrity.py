"""Known-answer tests for the integrity checks. Offline: every registry answer is a recorded,
invented response in tests/fixtures (DOIs on the 10.9999 test prefix), served through a patched
http_fetch. Run with:  python3 -m unittest discover -s claim-evidence-integrity/tests
"""

import json
import sys
import tempfile
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))

import _integrity as integ  # noqa: E402
import claims_ledger  # noqa: E402
import harvest_latex  # noqa: E402
import verify_refs as vr  # noqa: E402

FIX = HERE / "fixtures"
TITLE = "Invented cohort study of synthetic markers"


def fx(name):
    return json.loads((FIX / f"{name}.json").read_text())


class Router:
    """Serves recorded answers by URL fragment; anything unmatched is a network failure."""

    def __init__(self, routes):
        self.routes = routes
        self.calls = []

    def __call__(self, url, timeout, headers=None):
        self.calls.append(url)
        for frag, answer in self.routes.items():
            if frag in url:
                return answer
        return None, None


def bib(doi):
    return ("@article{ravenscroft2021,\n  author = {Ravenscroft, A and Idowu, B},\n"
            f"  title = {{{TITLE}}},\n  year = {{2021}},\n  doi = {{{doi}}}\n}}\n")


class VerifierCase(unittest.TestCase):
    def setUp(self):
        self._sleep = time.sleep
        time.sleep = lambda *_: None
        self._fetch = vr.http_fetch

    def tearDown(self):
        time.sleep = self._sleep
        vr.http_fetch = self._fetch

    def run_one(self, doi, routes, **kw):
        vr.http_fetch = Router(routes)
        rec = vr.parse_bib(bib(doi))[0]
        return vr.verify_record(rec, False, 5, ids_only=True, **kw)

    def routes(self, crossref, openalex=(200, None)):
        return {"api.crossref.org": (200, crossref) if crossref else (None, None),
                "api.openalex.org": openalex}

    def test_crossref_retraction_is_retracted(self):
        r = self.run_one("10.9999/known.retracted", self.routes(fx("crossref_retracted"), (404, None)))
        self.assertEqual(r.status, "RETRACTED")
        self.assertEqual(r.integrity_check, "flagged")
        self.assertIn("crossref", r.integrity_sources)
        self.assertEqual(r.integrity_flags[0]["notice_doi"], "10.9999/notice.1")

    def test_correction_is_corrected_and_not_blocking(self):
        r = self.run_one("10.9999/known.corrected", self.routes(fx("crossref_corrected"), (404, None)))
        self.assertEqual(r.status, "CORRECTED")
        self.assertNotIn(r.status, integ.BLOCKING_FLAGS)

    def test_expression_of_concern_and_partial_retraction_block(self):
        a = self.run_one("10.9999/known.concern", self.routes(fx("crossref_concern"), (404, None)))
        b = self.run_one("10.9999/known.partial", self.routes(fx("crossref_partial"), (404, None)))
        self.assertEqual(a.status, "EXPRESSION_OF_CONCERN")
        self.assertEqual(b.status, "EXPRESSION_OF_CONCERN")

    def test_openalex_is_retracted_alone_flags(self):
        r = self.run_one("10.9999/known.clean", self.routes(fx("crossref_clean"), (200, fx("openalex_retracted"))))
        self.assertEqual(r.status, "RETRACTED")
        self.assertEqual(r.integrity_flags[0]["source"], "openalex")

    def test_nothing_found_names_the_sources_and_is_not_a_clearance(self):
        r = self.run_one("10.9999/known.clean", self.routes(fx("crossref_clean"), (200, fx("openalex_clean"))))
        self.assertEqual(r.status, "OK")
        self.assertEqual(r.integrity_check, "nothing_found")
        self.assertEqual(sorted(r.integrity_sources), ["crossref", "openalex"])
        self.assertIn("not a clearance", r.integrity_note)

    def test_a_failed_source_is_check_failed_not_nothing_found(self):
        r = self.run_one("10.9999/known.clean", self.routes(fx("crossref_clean"), (503, None)))
        self.assertEqual(r.integrity_check, "check_failed")
        self.assertEqual(r.integrity_failed, ["openalex"])
        self.assertIn("CHECK FAILED", r.integrity_note)

    def test_a_notice_beats_a_failed_source(self):
        r = self.run_one("10.9999/known.retracted", self.routes(fx("crossref_retracted"), (500, None)))
        self.assertEqual(r.integrity_check, "flagged")
        self.assertEqual(r.status, "RETRACTED")

    def test_offline_is_not_run_never_nothing_found(self):
        rec = vr.parse_bib(bib("10.9999/known.clean"))[0]
        r = vr.verify_record(rec, True, 5)
        self.assertEqual(r.integrity_check, "not_run")

    def test_cited_version_preprint_with_published_version(self):
        r = self.run_one("10.9999/known.preprint", self.routes(fx("crossref_preprint"), (404, None)))
        self.assertEqual(r.version_status["published_version"], "10.9999/published.version")
        self.assertIn("CITED VERSION", r.integrity_note)

    def test_cited_doi_that_is_a_notice(self):
        r = self.run_one("10.9999/notice.1", self.routes(fx("crossref_notice"), (404, None)))
        self.assertIn("notice about 10.9999/known.retracted", r.integrity_note)

    def test_semantic_scholar_guard(self):
        vr.http_fetch = Router({"semanticscholar.org": (200, fx("s2_neighbour"))})
        st, _, fams = vr.verify_semantic_scholar("", TITLE, 5)
        self.assertEqual(st, "UNVERIFIED")
        vr.http_fetch = Router({"semanticscholar.org": (200, fx("s2_match"))})
        st, ev, fams = vr.verify_semantic_scholar("", TITLE, 5)
        self.assertEqual(st, "OK")
        self.assertEqual(fams, ["Ravenscroft", "Idowu"])

    def test_semantic_scholar_key_goes_only_to_its_own_host(self):
        import os
        seen = {}

        def spy(url, timeout, headers=None):
            seen[url] = dict(headers or {})
            return 200, fx("s2_match")
        vr.http_fetch = spy
        os.environ["SEMANTIC_SCHOLAR_API_KEY"] = "not-a-real-key"
        try:
            vr.verify_semantic_scholar("", TITLE, 5)
        finally:
            del os.environ["SEMANTIC_SCHOLAR_API_KEY"]
        self.assertTrue(all("semanticscholar.org" in u for u in seen))
        self.assertTrue(all(h.get("x-api-key") == "not-a-real-key" for h in seen.values()))

    def test_audit_file_flags_and_gates(self):
        recs = []
        for doi, cr, oa in (("10.9999/known.retracted", "crossref_retracted", (404, None)),
                            ("10.9999/known.clean", "crossref_clean", (503, None))):
            recs.append(self.run_one(doi, self.routes(fx(cr), oa)))
        with tempfile.TemporaryDirectory() as tmp:
            vr.write_outputs(recs, Path(tmp), Path(tmp) / "refs.bib", [])
            audit = json.loads((Path(tmp) / "qc" / "reference_audit.json").read_text())
        self.assertFalse(audit["submission_safe"])
        self.assertFalse(audit["fully_verified"])
        self.assertEqual(audit["integrity"]["check_failed"], [recs[1].ref_id.strip()])
        self.assertEqual(audit["schema_version"], 5)

    def test_corrected_alone_is_safe_but_not_fully_verified(self):
        r = self.run_one("10.9999/known.corrected", self.routes(fx("crossref_corrected"), (200, fx("openalex_clean"))))
        with tempfile.TemporaryDirectory() as tmp:
            vr.write_outputs([r], Path(tmp), Path(tmp) / "refs.bib", [])
            audit = json.loads((Path(tmp) / "qc" / "reference_audit.json").read_text())
        self.assertTrue(audit["submission_safe"])
        self.assertFalse(audit["fully_verified"])
        self.assertTrue(audit["requires_manual_reference_check"])

    def test_coverage_abstract_only_never_allows_supports(self):
        r = self.run_one("10.9999/known.clean", self.routes(fx("crossref_clean"), (200, fx("openalex_clean"))))
        key = r.ref_id.strip()
        vr.apply_coverage([r], {key: ("abstract_only", "abstract")})
        self.assertFalse(r.supports_allowed)
        vr.apply_coverage([r], {key: ("full_text", "Results, Table 2")})
        self.assertTrue(r.supports_allowed)
        vr.apply_coverage([r], None)
        self.assertEqual(r.read_coverage, "unknown")
        self.assertFalse(r.supports_allowed)

    def test_coverage_never_allows_supports_when_retraction_status_is_unknown(self):
        r = self.run_one("10.9999/known.clean", self.routes(fx("crossref_clean"), (200, fx("openalex_clean"))))
        key = r.ref_id.strip()
        for state in ("check_failed", "not_run", "no_coverage"):
            r.integrity_check = state
            vr.apply_coverage([r], {key: ("full_text", "Results, Table 2")})
            self.assertFalse(r.supports_allowed, state)
        r.integrity_check = "nothing_found"
        vr.apply_coverage([r], {key: ("full_text", "Results, Table 2")})
        self.assertTrue(r.supports_allowed)

    def test_frozen_baseline_reports_drift_and_carries_unchanged(self):
        old = self.run_one("10.9999/known.clean", self.routes(fx("crossref_clean"), (200, fx("openalex_clean"))))
        old.fingerprint = vr.record_fingerprint(old)
        with tempfile.TemporaryDirectory() as tmp:
            vr.write_outputs([old], Path(tmp), Path(tmp) / "refs.bib", [])
            base = Path(tmp) / "qc" / "reference_audit.json"
            same = vr.parse_bib(bib("10.9999/known.clean"))
            same[0].fingerprint = vr.record_fingerprint(same[0])
            drift = vr.apply_frozen_baseline(same, base)
            self.assertEqual(drift["carried"], [same[0].ref_id.strip()])
            self.assertTrue(same[0].carried_from_baseline)
            edited = vr.parse_bib(bib("10.9999/known.clean").replace("synthetic markers", "synthetic assays"))
            edited[0].fingerprint = vr.record_fingerprint(edited[0])
            drift = vr.apply_frozen_baseline(edited, base)
            self.assertEqual(drift["changed"], [edited[0].ref_id.strip()])
            self.assertFalse(edited[0].carried_from_baseline)
            drift = vr.apply_frozen_baseline([], base)
            self.assertEqual(drift["removed"], [old.ref_id.strip()])


class CapVerdictCase(unittest.TestCase):
    def test_abstract_only_never_supports(self):
        for cov in ("abstract_only", "title_only", "unknown", ""):
            v, why = integ.cap_verdict("supports", cov, "Results")
            self.assertEqual(v, "cannot_tell", cov)
            self.assertTrue(why)

    def test_supports_needs_a_locator(self):
        self.assertEqual(integ.cap_verdict("supports", "full_text", "")[0], "cannot_tell")
        self.assertEqual(integ.cap_verdict("supports", "sections", "Methods, p. 4")[0], "supports")

    def test_unknown_verdict_is_cannot_tell(self):
        self.assertEqual(integ.cap_verdict("proves", "full_text", "p1")[0], "cannot_tell")


LATEX = r"""
\documentclass{article}
\begin{document}
Intro \cite{alpha, beta} and \citep[see][p.~3]{gamma}. % \cite{commented}
Escaped 100\% \citet{delta}. \parencites(see){epsilon}{zeta}
\begin{verbatim}\cite{inverbatim}\end{verbatim}
\input{sec/two}
\nocite{kappa}
\end{document}
"""


class HarvestCase(unittest.TestCase):
    def make(self, tmp):
        root = Path(tmp)
        (root / "sec").mkdir()
        (root / "main.tex").write_text(LATEX)
        (root / "sec" / "two.tex").write_text("More \\autocite{beta,eta}.\n")
        (root / "refs.bib").write_text(
            "\n".join(f"@article{{{k},\n title={{x}}\n}}" for k in
                      ("alpha", "beta", "gamma", "delta", "epsilon", "kappa", "unused", "inverbatim")))
        (root / "main.bbl").write_text("\\bibitem{alpha}\\bibitem{beta}\\bibitem{gamma}\\bibitem{stale}\n")
        return root

    def test_harvest_allowlist_comments_verbatim_and_include(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.make(tmp).resolve()
            rep = harvest_latex.build_report(root / "main.tex", root, root / "refs.bib", root / "main.bbl")
        keys = [c["key"] for c in rep["cited"]]
        self.assertEqual(keys, ["alpha", "beta", "gamma", "delta", "epsilon", "zeta", "eta"])
        self.assertNotIn("commented", keys)
        self.assertNotIn("inverbatim", keys)
        self.assertEqual(rep["nocite"], ["kappa"])
        self.assertEqual(rep["bib"]["undefined"], ["eta", "zeta"])
        self.assertEqual(rep["bib"]["uncited"], ["inverbatim", "unused"])
        self.assertTrue(rep["bbl"]["stale"])
        self.assertIn("stale", rep["bbl"]["in_bbl_never_cited"])
        self.assertIn("delta", rep["bbl"]["cited_missing_from_bbl"])

    def test_nocite_star_covers_the_bib(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.make(tmp).resolve()
            (root / "main.tex").write_text("\\cite{alpha}\\nocite{*}")
            rep = harvest_latex.build_report(root / "main.tex", root, root / "refs.bib", None)
        self.assertEqual(rep["bib"]["uncited"], [])

    def test_an_include_outside_the_root_is_refused(self):
        with tempfile.TemporaryDirectory() as outer:
            (Path(outer) / "secret.tex").write_text("\\cite{leak}")
            root = Path(outer) / "proj"
            root.mkdir()
            (root / "main.tex").write_text("\\cite{a}\\input{../secret}")
            rep = harvest_latex.build_report(root.resolve() / "main.tex", root.resolve(), None, None)
        self.assertNotIn("leak", [c["key"] for c in rep["cited"]])
        self.assertTrue(rep["problems"])

    def test_a_symlink_out_of_the_root_is_refused(self):
        with tempfile.TemporaryDirectory() as outer:
            (Path(outer) / "secret.tex").write_text("\\cite{leak}")
            root = Path(outer) / "proj"
            root.mkdir()
            (root / "link.tex").symlink_to(Path(outer) / "secret.tex")
            (root / "main.tex").write_text("\\input{link}")
            rep = harvest_latex.build_report(root.resolve() / "main.tex", root.resolve(), None, None)
        self.assertEqual(rep["cited"], [])
        self.assertTrue(rep["problems"])


class LedgerCase(unittest.TestCase):
    def audit(self, **status):
        recs = [{"ref_id": k, "status": v, "integrity_check": "nothing_found"} for k, v in status.items()]
        return {r["ref_id"]: r for r in recs}

    def row(self, **kw):
        base = {"claim_id": "c1", "claim_public": "Drug X lowered marker Y in a trial", "ref_id": "a",
                "coverage": "full_text", "locator": "Table 2", "verdict": "supports", "checker": "independent"}
        base.update(kw)
        return base

    def test_clean_row_stands(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = claims_ledger.check_row(self.row(), self.audit(a="OK"), Path(tmp).resolve())
        self.assertEqual(r["allowed_verdict"], "supports")
        self.assertEqual(r["problems"], [])

    def test_abstract_only_support_is_lowered(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = claims_ledger.check_row(self.row(coverage="abstract_only"), self.audit(a="OK"), Path(tmp).resolve())
        self.assertEqual(r["allowed_verdict"], "cannot_tell")

    def test_retracted_source_cannot_back_a_claim(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = claims_ledger.check_row(self.row(), self.audit(a="RETRACTED"), Path(tmp).resolve())
        self.assertEqual(r["allowed_verdict"], "cannot_tell")

    def test_quote_must_appear_and_the_path_stays_inside(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            (root / "src.txt").write_text("The marker fell by 12%  in the treated arm.")
            ok = claims_ledger.check_row(self.row(quote="marker fell by 12% in the treated", source_file="src.txt"),
                                         self.audit(a="OK"), root)
            bad = claims_ledger.check_row(self.row(quote="marker fell by 90%", source_file="src.txt"),
                                          self.audit(a="OK"), root)
            out = claims_ledger.check_row(self.row(quote="x", source_file="../elsewhere.txt"),
                                          self.audit(a="OK"), root)
        self.assertEqual(ok["allowed_verdict"], "supports")
        self.assertEqual(bad["allowed_verdict"], "cannot_tell")
        self.assertEqual(out["allowed_verdict"], "cannot_tell")

    def test_fabricated_call_needs_both_failures(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = claims_ledger.check_row(self.row(verdict="cannot_tell", fabricated_call="yes", link_failed="yes",
                                                 search_failed="no"), self.audit(a="UNVERIFIED"), Path(tmp).resolve())
        self.assertTrue(any("fabricated call" in p for p in r["problems"]))

    def test_private_looking_claim_is_held(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = claims_ledger.check_row(self.row(claim_public="Patient 12345678 improved, mail a@b.org"),
                                        self.audit(a="OK"), Path(tmp).resolve())
        self.assertEqual(len([h for h in r["holds"] if "claim_public" in h]), 2)

    def test_unknown_integrity_is_held_not_cleared(self):
        audit = {"a": {"ref_id": "a", "status": "OK", "integrity_check": "check_failed"}}
        with tempfile.TemporaryDirectory() as tmp:
            r = claims_ledger.check_row(self.row(), audit, Path(tmp).resolve())
        self.assertTrue(any("unknown" in h for h in r["holds"]))

    def test_missing_required_value_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = claims_ledger.check_row(self.row(checker=""), None, Path(tmp).resolve())
        self.assertEqual(r["allowed_verdict"], "cannot_tell")


class LedgerCliCase(unittest.TestCase):
    """End to end on invented ledgers: exit codes and fail-closed behaviour."""
    HEAD = "claim_id\tclaim_public\tref_id\tcoverage\tlocator\tquote\tverdict\tchecker\n"
    GOOD = "c1\tDrug X lowered marker Y\ta\tfull_text\tTable 2\tq\tsupports\tindependent\n"

    def go(self, ledger_text, audit=None, extra=()):
        import contextlib
        import io
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "l.tsv").write_text(ledger_text)
            argv = ["claims_ledger.py", str(root / "l.tsv"), "--project-root", str(root), *extra]
            if audit is not None:
                (root / "a.json").write_text(audit if isinstance(audit, str) else json.dumps(audit))
                argv += ["--audit", str(root / "a.json")]
            old = sys.argv
            sys.argv = argv
            try:
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    return claims_ledger.main()
            finally:
                sys.argv = old

    def rec(self, status="OK", ic="nothing_found"):
        return {"records": [{"ref_id": "a", "status": status, "integrity_check": ic}]}

    def test_clean_with_audit_exits_0(self):
        self.assertEqual(self.go(self.HEAD + self.GOOD, self.rec()), 0)

    def test_neither_audit_nor_no_audit_fails_closed(self):
        self.assertEqual(self.go(self.HEAD + self.GOOD), 2)

    def test_no_audit_on_purpose_holds_support_and_exits_1(self):
        self.assertEqual(self.go(self.HEAD + self.GOOD, extra=("--no-audit",)), 1)

    def test_retracted_source_exits_1(self):
        self.assertEqual(self.go(self.HEAD + self.GOOD, self.rec("RETRACTED")), 1)

    def test_held_row_exits_1(self):
        self.assertEqual(self.go(self.HEAD + self.GOOD, self.rec("OK", "not_run")), 1)

    def test_private_looking_claim_exits_1(self):
        bad = self.GOOD.replace("Drug X lowered marker Y", "Patient 12345678 improved")
        self.assertEqual(self.go(self.HEAD + bad, self.rec()), 1)

    def test_missing_required_value_exits_2(self):
        self.assertEqual(self.go(self.HEAD + self.GOOD.replace("independent", ""), self.rec()), 2)

    def test_missing_required_column_exits_2(self):
        self.assertEqual(self.go("claim_id\tverdict\nc1\tsupports\n", self.rec()), 2)

    def test_unknown_verdict_or_coverage_exits_2(self):
        self.assertEqual(self.go(self.HEAD + self.GOOD.replace("supports", "mostly"), self.rec()), 2)
        self.assertEqual(self.go(self.HEAD + self.GOOD.replace("full_text", "skimmed"), self.rec()), 2)

    def test_unreadable_or_malformed_audit_exits_2(self):
        self.assertEqual(self.go(self.HEAD + self.GOOD, "{not json"), 2)
        self.assertEqual(self.go(self.HEAD + self.GOOD, "[1, 2]"), 2)
        self.assertEqual(self.go(self.HEAD + self.GOOD, {"records": "x"}), 2)

    def test_empty_ledger_exits_2(self):
        self.assertEqual(self.go(self.HEAD, self.rec()), 2)

    def test_duplicate_ids_exit_1(self):
        self.assertEqual(self.go(self.HEAD + self.GOOD + self.GOOD, self.rec()), 1)


if __name__ == "__main__":
    unittest.main()

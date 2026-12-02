"""Tests for bio-skills/pathway-analysis/gene-set-interpretation/scripts/gprofiler_route.py.

Made by the Baranzini Lab (Wanjun Gu, UCSF). Invented data only; no network.
Run: python3 -B -m unittest scripts/tests/test_gene_set_interpretation_route.py
"""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "bio-skills/pathway-analysis/gene-set-interpretation/scripts/gprofiler_route.py"
spec = importlib.util.spec_from_file_location("gprofiler_route", SCRIPT)
route = importlib.util.module_from_spec(spec)
spec.loader.exec_module(route)

# Invented genes, ids and numbers, in the shape the service documents.
RESPONSE = {
    "result": [
        {"native": "GO:0000002", "name": "second term\x1b[31m", "source": "GO:BP", "p_value": 1e-4,
         "term_size": 50, "query_size": 5, "intersection_size": 3, "effective_domain_size": 900,
         "significant": True, "intersections": [["IEA"], [], ["IDA"], [], ["IMP"]]},
        {"native": "GO:0000001", "name": "first term", "source": "GO:BP", "p_value": 1e-9,
         "term_size": 20, "query_size": 5, "intersection_size": 4, "effective_domain_size": 900,
         "significant": True, "intersections": [["IDA"], ["IDA"], ["IMP"], ["IDA"], []]},
        {"native": "GO:0000003", "name": "not significant", "source": "GO:BP", "p_value": 0.4,
         "term_size": 500, "query_size": 5, "intersection_size": 1, "effective_domain_size": 900,
         "significant": False, "intersections": [[], [], [], [], ["IEA"]]},
    ],
    "meta": {
        "query_metadata": {"queries": {"query_1": ["QA1", "QB2", "QC3", "QD4", "QE5"]},
                           "organism": "hsapiens", "sources": ["GO:BP"], "domain_scope": "annotated",
                           "significance_threshold_method": "g_SCS", "user_threshold": 0.05},
        "genes_metadata": {"failed": ["ZZ9"], "ambiguous": {},
                           "query": {"query_1": {
                               "mapping": {"QA1": ["ENSGX1"], "QB2": ["ENSGX2"], "QC3": ["ENSGX3"],
                                           "QD4": ["ENSGX4"], "QE5": ["ENSGX5"]},
                               "ensgs": ["ENSGX1", "ENSGX2", "ENSGX3", "ENSGX4", "ENSGX5"]}}},
        "timestamp": "2026-01-01T00:00:00+00:00", "version": "invented_v1",
    },
}


class RouteTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.tmp = Path(self.dir.name)

    def write(self, name, text):
        path = self.tmp / name
        path.write_text(text, encoding="utf-8")
        return str(path)

    def test_request_dedupes_and_builds_the_documented_body(self):
        genes = route.read_genes(self.write("g.txt", "QA1, QB2\nqa1\tQC3\n"), "genes")
        self.assertEqual(genes, ["QA1", "QB2", "QC3"])
        body = route.build_request(genes, "hsapiens", ["GO:BP"], 0.05, None)
        self.assertEqual(body["domain_scope"], "annotated")
        self.assertEqual(body["significance_threshold_method"], "g_SCS")
        self.assertNotIn("background", body)

    def test_background_must_hold_every_query_gene(self):
        with self.assertRaises(route.RouteError):
            route.build_request(["QA1", "QZ"], "hsapiens", ["GO:BP"], 0.05, ["QA1", "QB2"])
        body = route.build_request(["QA1"], "hsapiens", ["GO:BP"], 0.05, ["QA1", "QB2"])
        self.assertEqual(body["domain_scope"], "custom")

    def test_refuses_bad_input(self):
        for text in ("QA1 http://x.example", "QA1 $(x)", "../x"):
            with self.assertRaises(route.RouteError, msg=text):
                route.read_genes(self.write("bad.txt", text), "genes")
        with self.assertRaises(route.RouteError):
            route.read_genes(self.write("empty.txt", "  \n"), "genes")
        with self.assertRaises(route.RouteError):
            route.build_request(["QA1"], "Homo sapiens", ["GO:BP"], 0.05, None)
        with self.assertRaises(route.RouteError):
            route.build_request(["QA1"], "hsapiens", ["NOPE"], 0.05, None)
        with self.assertRaises(route.RouteError):
            route.build_request(["QA1"], "hsapiens", ["GO:BP"], 0, None)
        link = self.tmp / "link.txt"
        os.symlink(self.write("real.txt", "QA1"), link)
        with self.assertRaises(route.RouteError):
            route.read_genes(str(link), "genes")

    def test_only_a_body_written_by_request_may_be_sent(self):
        body = route.build_request(["QA1", "QB2"], "hsapiens", ["GO:BP"], 0.05, None)
        route.validate_body(body)
        for tamper in ({"extra": 1}, {"query": ["QA1", "bad symbol"]}, {"organism": "x"}, {"sources": "GO:BP"}):
            with self.assertRaises(route.RouteError, msg=str(tamper)):
                route.validate_body({**body, **tamper})

    def test_fetch_needs_send_and_sends_nothing_without_it(self):
        body_path = self.write("b.json", json.dumps(route.build_request(["QA1"], "hsapiens", ["GO:BP"], 0.05, None)))

        def boom(_):
            raise AssertionError("network call attempted")

        original, route.post = route.post, boom
        self.addCleanup(setattr, route, "post", original)
        args = route.parser().parse_args(["fetch", "--body", body_path, "--out", str(self.tmp / "r.json")])
        with self.assertRaises(route.RouteError):
            route.cmd_fetch(args)
        self.assertFalse((self.tmp / "r.json").exists())

    def test_fetch_with_send_writes_a_new_file_once(self):
        body_path = self.write("b.json", json.dumps(route.build_request(["QA1"], "hsapiens", ["GO:BP"], 0.05, None)))
        original, route.post = route.post, lambda body: json.dumps(RESPONSE)
        self.addCleanup(setattr, route, "post", original)
        out = str(self.tmp / "r.json")
        args = route.parser().parse_args(["fetch", "--body", body_path, "--out", out, "--send"])
        route.cmd_fetch(args)
        self.assertEqual(json.loads(Path(out).read_text())["meta"]["version"], "invented_v1")
        with self.assertRaises(route.RouteError):
            route.cmd_fetch(args)

    def test_a_reply_that_is_not_a_gprofiler_response_is_refused(self):
        body_path = self.write("b.json", json.dumps(route.build_request(["QA1"], "hsapiens", ["GO:BP"], 0.05, None)))
        original, route.post = route.post, lambda body: json.dumps({"hello": 1})
        self.addCleanup(setattr, route, "post", original)
        args = route.parser().parse_args(["fetch", "--body", body_path, "--out", str(self.tmp / "r.json"), "--send"])
        with self.assertRaises(route.RouteError):
            route.cmd_fetch(args)
        self.assertFalse((self.tmp / "r.json").exists())

    def test_evidence_orders_by_p_value_drops_non_significant_and_maps_members(self):
        ev = route.shape_evidence(RESPONSE, 25)
        self.assertEqual([t["native"] for t in ev["terms"]], ["GO:0000001", "GO:0000002"])
        self.assertEqual(ev["terms"][0]["id"], "E1")
        self.assertEqual(ev["terms"][0]["genes"], ["QA1", "QB2", "QC3", "QD4"])
        self.assertEqual(ev["terms"][1]["genes"], ["QA1", "QC3", "QE5"])
        self.assertEqual(ev["genes_not_mapped"], ["ZZ9"])
        self.assertEqual(ev["database_version"], "invented_v1")
        self.assertEqual(ev["terms_significant"], 2)
        self.assertEqual(len(route.shape_evidence(RESPONSE, 1)["terms"]), 1)

    def test_service_text_has_control_characters_removed(self):
        ev = route.shape_evidence(RESPONSE, 25)
        self.assertNotIn("\x1b", json.dumps(ev["terms"][1]["name"]).replace("\\u001b", "\x1b"))

    def test_check_claim_statuses(self):
        ev = route.shape_evidence(RESPONSE, 25)
        self.assertEqual(route.check_claim(ev, "GO:0000001", ["QA1", "QB2"])["status"], "all_genes_in_term")
        partial = route.check_claim(ev, "GO:0000001", ["QA1", "QE5"])
        self.assertEqual(partial["status"], "some_genes_not_in_term")
        self.assertEqual(partial["genes_not_in_term"], ["QE5"])
        self.assertEqual(route.check_claim(ev, "GO:0000001", ["QA1", "NOPE"])["status"], "genes_outside_the_query")
        missing = route.check_claim(ev, "GO:0000003", ["QA1"])
        self.assertEqual(missing["status"], "term_not_in_evidence")
        self.assertIn("does not show", missing["note"])

    def test_unmapped_and_ambiguous_genes_are_not_reported_as_outside_the_term(self):
        resp = json.loads(json.dumps(RESPONSE))
        resp["meta"]["query_metadata"]["queries"]["query_1"] += ["QZ9", "QY8"]
        resp["meta"]["genes_metadata"]["failed"] = ["QZ9"]
        resp["meta"]["genes_metadata"]["ambiguous"] = {"QY8": ["ENSGX8", "ENSGX9"]}
        ev = route.shape_evidence(resp, 25)
        only_unmapped = route.check_claim(ev, "GO:0000001", ["QA1", "QZ9", "QY8"])
        self.assertEqual(only_unmapped["status"], "some_genes_not_mapped")
        self.assertEqual(only_unmapped["genes_not_in_term"], [])
        self.assertEqual(only_unmapped["genes_not_mapped"], ["QZ9"])
        self.assertEqual(only_unmapped["genes_ambiguous"], ["QY8"])
        self.assertEqual(only_unmapped["genes_in_term"], ["QA1"])
        mixed = route.check_claim(ev, "GO:0000001", ["QE5", "QZ9"])
        self.assertEqual(mixed["status"], "some_genes_not_in_term")
        self.assertEqual(mixed["genes_not_in_term"], ["QE5"])
        self.assertEqual(mixed["genes_not_mapped"], ["QZ9"])

    def test_outputs_are_never_overwritten(self):
        path = str(self.tmp / "o.json")
        route.write_new(path, "1")
        with self.assertRaises(route.RouteError):
            route.write_new(path, "2")
        self.assertEqual(Path(path).read_text(), "1")

    def test_runs_under_isolated_mode_end_to_end(self):
        genes = self.write("g.txt", "QA1\nQB2\nQC3\nQD4\nQE5\n")
        resp = self.write("resp.json", json.dumps(RESPONSE))
        body, ev = str(self.tmp / "body.json"), str(self.tmp / "ev.json")
        run = lambda *a: subprocess.run([sys.executable, "-I", str(SCRIPT), *a], capture_output=True, text=True, cwd=self.tmp)
        self.assertEqual(run("request", "--genes", genes, "--sources", "GO:BP", "--out", body).returncode, 0)
        done = run("evidence", "--response", resp, "--out", ev)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("GO:0000001", done.stdout)
        claim = run("check", "--evidence", ev, "--term", "GO:0000001", "--genes", "QA1,QB2")
        self.assertEqual(json.loads(claim.stdout)["status"], "all_genes_in_term")
        refused = run("fetch", "--body", body, "--out", str(self.tmp / "x.json"))
        self.assertEqual(refused.returncode, 2)
        self.assertIn("--send", refused.stderr)


if __name__ == "__main__":
    unittest.main()

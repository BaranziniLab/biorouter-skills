"""Tests for check_audit.py (the quality gate) and fetch_open_materials.py. Standard library only. No test uses the internet."""
import hashlib
import http.server
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
SC = os.path.join(HERE, "..", "scripts")
TPL = os.path.join(HERE, "..", "templates")
sys.path.insert(0, SC)
import check_audit as ca  # noqa: E402
import fetch_open_materials as fom  # noqa: E402


def rd(path):
    with open(path) as fh:
        return fh.read()


def wr(path, text, mode="w"):
    with open(path, mode) as fh:
        fh.write(text)


def good_run(d, level=2):
    os.makedirs(os.path.join(d, "findings", "numbers"))
    os.makedirs(os.path.join(d, "findings", "images"))
    wr(os.path.join(d, "input_manifest.md"), rd(os.path.join(TPL, "input_manifest.md")) + "\nnone\n")
    with open(os.path.join(TPL, "finding_numbers.md")) as fh:
        f = fh.read().replace("Level: 1", f"Level: {level}")
    with open(os.path.join(d, "findings", "numbers", "table2-grim.md"), "w") as fh:
        fh.write(f)
    with open(os.path.join(d, "findings", "images", "_clean.md"), "w") as fh:
        fh.write("The image track ran panel splitting and the hash and feature comparisons on 12 panels and found no pair above the thresholds. "
                 "Checked with image_dup.py and image_dup_orb.py. No original files were available.\n")
    with open(os.path.join(TPL, "audit_report.md")) as fh:
        r = fh.read().replace("Level: 1", f"Level: {level}").replace("findings/numbers/example.md", "findings/numbers/table2-grim.md")
    r = r.replace("| findings/numbers/table2-grim.md | 1 |", f"| findings/numbers/table2-grim.md | {level} |")
    with open(os.path.join(d, "audit_report.md"), "w") as fh:
        fh.write(r)


def gate(d):
    return ca.run_gate(d)


class Gate(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        good_run(self.d)

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def codes(self):
        return {(f["gate"]) for f in gate(self.d)["hard_failures"]}

    def test_a_complete_run_passes(self):
        r = gate(self.d)
        self.assertEqual(r["hard_failures"], [], r)
        self.assertEqual(r["levels"], {os.path.join("findings", "numbers", "table2-grim.md"): 2})

    def test_empty_track_fails(self):
        os.remove(os.path.join(self.d, "findings", "images", "_clean.md"))
        self.assertIn("G2", self.codes())

    def test_old_level_spellings_are_errors_not_silently_ignored(self):
        p = os.path.join(self.d, "findings", "numbers", "table2-grim.md")
        t = rd(p).replace("Level: 2", "**Level 2**")
        wr(p, t)
        self.assertIn("G3", self.codes())
        t = rd(p).replace("**Level 2**", "## Level 2")
        wr(p, t)
        self.assertIn("G3", self.codes())

    def test_two_markers_fail(self):
        p = os.path.join(self.d, "findings", "numbers", "table2-grim.md")
        wr(p, "\nLevel: 3\n", "a")
        self.assertIn("G3", self.codes())

    def test_headline_must_equal_the_maximum(self):
        p = os.path.join(self.d, "audit_report.md")
        t = rd(p).replace("Level: 2", "Level: 4")
        wr(p, t)
        self.assertIn("G6", self.codes())

    def test_missing_headline_with_findings_fails(self):
        p = os.path.join(self.d, "audit_report.md")
        t = "\n".join(l for l in rd(p).splitlines() if l.strip() != "Level: 2")
        wr(p, t)
        self.assertIn("G6", self.codes())

    def test_verdict_words_fail_in_report_and_findings(self):
        wr(os.path.join(self.d, "audit_report.md"), "\nThe data were fabricated.\n", "a")
        self.assertIn("G7", self.codes())

    def test_broken_citation_fails(self):
        wr(os.path.join(self.d, "audit_report.md"), "\nSee findings/images/nope.md\n", "a")
        self.assertIn("G5", self.codes())

    def test_level_two_needs_raw_data(self):
        p = os.path.join(self.d, "findings", "numbers", "table2-grim.md")
        t = rd(p)
        i = t.index("## Requested raw data")
        j = t.index("Level: 2")
        wr(p, t[:i] + "## Requested raw data\n\n" + t[j:])
        self.assertIn("G3", self.codes())

    def test_no_contact_statement_is_required(self):
        p = os.path.join(self.d, "audit_report.md")
        t = rd(p).replace(ca.NO_CONTACT, "")
        wr(p, t)
        self.assertIn("G4", self.codes())

    def test_clean_file_must_say_what_was_run(self):
        wr(os.path.join(self.d, "findings", "images", "_clean.md"), "nothing found here at all after a long look around the figures\n")
        self.assertIn("G2", self.codes())

    def test_dispositions_are_append_only(self):
        p = os.path.join(self.d, "dispositions.md")
        wr(p, "2026-12-02 | table2-grim | asked authors | the person\n")
        self.assertEqual(gate(self.d)["hard_failures"], [])
        wr(p, "2026-12-03 | table2-grim | reply received | the person\n", "a")
        self.assertEqual(gate(self.d)["hard_failures"], [])
        wr(p, "2026-12-02 | table2-grim | dropped | the person\n2026-12-03 | table2-grim | reply received | the person\n")
        self.assertIn("G8", self.codes())

    def test_dispositions_cannot_shrink(self):
        p = os.path.join(self.d, "dispositions.md")
        wr(p, "2026-12-02 | a | x | p\n2026-12-03 | a | y | p\n")
        gate(self.d)
        wr(p, "2026-12-02 | a | x | p\n")
        self.assertIn("G8", self.codes())

    def test_soft_warnings(self):
        p = os.path.join(self.d, "findings", "numbers", "table2-grim.md")
        t = rd(p).replace("Level: 2", "Level: 3")
        i = t.index("## Recomputation")
        j = t.index("## Why this matters")
        t = t[:i] + "## Recomputation\n\nshort\n\n" + t[j:]
        i = t.index("## Requested raw data")
        j = t.index("Level: 3")
        t = t[:i] + "## Requested raw data\n\nthe data, please\n\n" + t[j:]
        wr(p, t)
        wr(os.path.join(self.d, "audit_report.md"), rd(os.path.join(self.d, "audit_report.md")).replace("Level: 2", "Level: 3"))
        r = gate(self.d)
        self.assertEqual(r["hard_failures"], [], r)
        self.assertEqual({w["gate"] for w in r["soft_warnings"]}, {"S2", "S3", "S4"})

    def test_cli_exit_codes(self):
        r = subprocess.run([sys.executable, "-I", os.path.join(SC, "check_audit.py"), self.d], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout)
        os.remove(os.path.join(self.d, "audit_report.md"))
        r = subprocess.run([sys.executable, "-I", os.path.join(SC, "check_audit.py"), self.d], capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        r = subprocess.run([sys.executable, "-I", os.path.join(SC, "check_audit.py"), os.path.join(self.d, "none")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)


class Handler(http.server.BaseHTTPRequestHandler):
    seen = []

    def log_message(self, *a):
        pass

    def do_GET(self):
        Handler.seen.append((self.path, dict(self.headers)))
        if self.path == "/file.pdf":
            body = b"%PDF-1.4 invented"
            self.send_response(200)
            self.send_header("Content-Type", "application/pdf")
            self.send_header("Set-Cookie", "sid=abc; Path=/")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path == "/deny":
            self.send_response(403)
            self.end_headers()
        elif self.path == "/to-login":
            self.send_response(302)
            self.send_header("Location", "/idp/login?next=/file.pdf")
            self.end_headers()
        elif self.path == "/to-elsewhere":
            self.send_response(302)
            self.send_header("Location", "http://localhost.invalid/x")
            self.end_headers()
        elif self.path == "/big":
            self.send_response(200)
            self.send_header("Content-Type", "application/octet-stream")
            self.end_headers()
            self.wfile.write(b"x" * 300000)
        else:
            self.send_response(404)
            self.end_headers()


class Fetch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        cls.port = cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.port}"

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()

    def setUp(self):
        self.out = tempfile.mkdtemp()
        self.policy = fom.Policy(hosts=("127.0.0.1",), require_https=False, max_bytes=200000, timeout=5)
        Handler.seen.clear()

    def tearDown(self):
        shutil.rmtree(self.out, ignore_errors=True)

    def test_saves_with_a_hash_name_and_sends_the_fixed_agent_and_no_cookie(self):
        os.environ["HTTP_PROXY"] = os.environ["http_proxy"] = "http://127.0.0.1:9"  # must be ignored
        try:
            r1 = fom.fetch_one(self.base + "/file.pdf", self.out, self.policy)
            r2 = fom.fetch_one(self.base + "/file.pdf", self.out, self.policy)
        finally:
            os.environ.pop("HTTP_PROXY", None)
            os.environ.pop("http_proxy", None)
        self.assertEqual(r1["status"], "saved", r1)
        self.assertTrue(r1["file"].endswith(".pdf"))
        self.assertEqual(r2["status"], "saved", r2)
        self.assertNotEqual(r1["file"], r2["file"])
        self.assertEqual(r1["sha256"], r2["sha256"])
        self.assertEqual(
            (Path(self.out) / r1["file"]).read_bytes(),
            (Path(self.out) / r2["file"]).read_bytes(),
        )
        for _, h in Handler.seen:
            self.assertEqual(h.get("User-Agent"), fom.USER_AGENT)
            self.assertNotIn("Cookie", h)
            self.assertNotIn("Referer", h)
        self.assertNotIn("Mozilla", fom.USER_AGENT)

    def test_download_preserves_an_occupied_hash_name(self):
        body = b"%PDF-1.4 invented"
        digest = hashlib.sha256(body).hexdigest()
        occupied = Path(self.out) / f"{digest[:12]}.pdf"
        occupied.write_bytes(b"user file")

        record = fom.fetch_one(self.base + "/file.pdf", self.out, self.policy)

        self.assertEqual(record["status"], "saved", record)
        self.assertEqual(record["sha256"], digest)
        self.assertNotEqual(record["file"], occupied.name)
        self.assertEqual(occupied.read_bytes(), b"user file")
        self.assertEqual((Path(self.out) / record["file"]).read_bytes(), body)

    def test_access_refused_is_recorded_and_not_retried(self):
        r = fom.fetch_one(self.base + "/deny", self.out, self.policy)
        self.assertEqual((r["status"], r["code"]), ("blocked", "access_refused"))
        self.assertEqual(len([p for p, _ in Handler.seen if p == "/deny"]), 1)

    def test_redirect_to_login_is_blocked(self):
        r = fom.fetch_one(self.base + "/to-login", self.out, self.policy)
        self.assertEqual((r["status"], r["code"]), ("blocked", "redirect_login_or_paywall_page"))

    def test_redirect_to_other_host_is_blocked(self):
        r = fom.fetch_one(self.base + "/to-elsewhere", self.out, self.policy)
        self.assertEqual((r["status"], r["code"]), ("blocked", "redirect_host_not_allowed"))

    def test_size_cap(self):
        r = fom.fetch_one(self.base + "/big", self.out, self.policy)
        self.assertEqual((r["status"], r["code"]), ("blocked", "too_large"))
        self.assertEqual(os.listdir(self.out), [])

    def test_url_rules(self):
        p = fom.Policy()
        self.assertIsNone(fom.check_url("https://arxiv.org/pdf/2101.00001", p))
        self.assertEqual(fom.check_url("http://arxiv.org/pdf/2101.00001", p), "not_https")
        self.assertEqual(fom.check_url("https://example.com/a.pdf", p), "host_not_allowed")
        self.assertEqual(fom.check_url("https://arxiv.org.evil.example/a.pdf", p), "host_not_allowed")
        self.assertEqual(fom.check_url("https://user:pw@arxiv.org/a", p), "credentials_in_url")
        self.assertEqual(fom.check_url("https://zenodo.org/a?token=abc", p), "credential_in_query")
        self.assertEqual(fom.check_url("https://www.nature.com/signin?x=1", p), "login_or_paywall_page")
        self.assertEqual(fom.check_url("file:///etc/passwd", p), "not_https")

    def test_cli_needs_both_confirmations(self):
        cmd = [sys.executable, "-I", os.path.join(SC, "fetch_open_materials.py"), "--out", self.out, "--url", "https://example.com/x.pdf"]
        self.assertEqual(subprocess.run(cmd, capture_output=True, text=True).returncode, 2)
        self.assertEqual(subprocess.run(cmd + ["--approved"], capture_output=True, text=True).returncode, 2)
        r = subprocess.run(cmd + ["--approved", "--confirm-not-private-chat"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("host_not_allowed", r.stdout)  # the disallowed URL is recorded, nothing is sent for it
        with open(os.path.join(self.out, "fetch_manifest.json")) as fh:
            m = json.load(fh)
        self.assertTrue(m["approved_by_person"])

    def test_approved_retry_preserves_previous_manifest(self):
        cmd = [sys.executable, "-I", os.path.join(SC, "fetch_open_materials.py"),
               "--out", self.out, "--approved", "--confirm-not-private-chat"]
        urls = ["https://example.com/first.pdf", "https://example.com/retry.pdf"]
        manifest_paths = []
        for url in urls:
            result = subprocess.run(cmd + ["--url", url], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            lines = [line for line in result.stdout.splitlines() if line.startswith("Manifest: ")]
            self.assertEqual(len(lines), 1, result.stdout)
            manifest_paths.append(Path(lines[0][len("Manifest: "):]))

        self.assertEqual(manifest_paths[0], Path(self.out) / "fetch_manifest.json")
        self.assertNotEqual(*manifest_paths)
        for path, url in zip(manifest_paths, urls):
            manifest = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual([item["url"] for item in manifest["records"]], [url])
            self.assertEqual(manifest["records"][0]["code"], "host_not_allowed")

    def test_bad_doi_and_arxiv_are_refused(self):
        base = [sys.executable, "-I", os.path.join(SC, "fetch_open_materials.py"), "--out", self.out, "--approved", "--confirm-not-private-chat"]
        self.assertEqual(subprocess.run(base + ["--doi", "not a doi"], capture_output=True, text=True).returncode, 2)
        self.assertEqual(subprocess.run(base + ["--arxiv", "../../etc"], capture_output=True, text=True).returncode, 2)


if __name__ == "__main__":
    unittest.main()

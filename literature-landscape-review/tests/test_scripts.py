"""Tests for the literature-landscape-review scripts. Every record here is invented; the DOIs use
the 10.9999 prefix, which no registry assigns, and nothing touches a network."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))
import id_gate  # noqa: E402
import lit_ledger  # noqa: E402
import write_bibtex  # noqa: E402


def run(script, *args, stdin=None):
    return subprocess.run([sys.executable, "-I", str(SCRIPTS / script), *args], input=stdin, capture_output=True, text=True)


class IdGate(unittest.TestCase):
    def test_accepts_plain_identifiers(self):
        self.assertEqual(id_gate.check("doi", "https://doi.org/10.9999/ABC.123"), "10.9999/abc.123")
        self.assertEqual(id_gate.check("pmid", "12345678"), "12345678")
        self.assertEqual(id_gate.check("pmcid", "pmc123456"), "PMC123456")
        self.assertEqual(id_gate.check("arxiv", "arXiv:2401.01234v2"), "2401.01234v2")
        self.assertEqual(id_gate.check("arxiv", "q-bio/0401001"), "q-bio/0401001")
        self.assertEqual(id_gate.check("arxiv", "math.GT/0309136"), "math.GT/0309136")
        self.assertEqual(id_gate.check("nct", "nct01234567"), "NCT01234567")
        self.assertEqual(id_gate.check("openalex", "https://openalex.org/W1234567"), "W1234567")
        self.assertEqual(id_gate.check("url", "https://europepmc.org/article/MED/12345678"), "https://europepmc.org/article/MED/12345678")

    def test_refuses_shell_and_injection_shapes(self):
        bad = [
            ("doi", "10.9999/x; rm -rf ~"),
            ("doi", "10.9999/x$(id)"),
            ("doi", "10.9999/x`id`"),
            ("doi", "10.9999/x y"),
            ("doi", "10.9999/x\nfoo"),
            ("doi", "10.9999/x|y"),
            ("pmid", "123 456"),
            ("pmid", "0123"),
            ("pmcid", "PMC12;ls"),
            ("arxiv", "2401.01234 && ls"),
            ("nct", "NCT1234"),
            ("url", "http://doi.org/10.9999/x"),
            ("url", "https://evil.example/10.9999/x"),
            ("url", "https://doi.org/10.9999/x?next=http://evil"),
            ("url", "https://user:pw@doi.org/10.9999/x"),
            ("url", "https://doi.org:8443/10.9999/x"),
            ("url", "https://doi.org/10.9999/x$(id)"),
            ("url", "https://doi.org.evil.example/10.9999/x"),
            ("bogus", "x"),
        ]
        for kind, value in bad:
            with self.assertRaises(ValueError, msg=f"{kind} {value!r}"):
                id_gate.check(kind, value)

    def test_cli_exit_codes(self):
        self.assertEqual(run("id_gate.py", "pmid", "12345678").returncode, 0)
        r = run("id_gate.py", "pmid", "12345678; ls")
        self.assertEqual(r.returncode, 1)
        self.assertIn("refused", r.stderr)
        r = run("id_gate.py", "--stdin", stdin="doi\t10.9999/a\npmid\tabc\n")
        self.assertEqual(r.returncode, 1)
        self.assertIn("ok\tdoi\t10.9999/a", r.stdout)
        self.assertIn("refused\tpmid", r.stdout)


class Ledger(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ledger = str(Path(self.tmp.name) / "ledger.jsonl")
        self.log = str(Path(self.tmp.name) / "log.jsonl")

    def tearDown(self):
        self.tmp.cleanup()

    def add(self, rec):
        return run("lit_ledger.py", "add", self.ledger, stdin=json.dumps(rec))

    def test_dedup_order_and_rejects_are_kept(self):
        r = self.add({"title": "Invented effects of zebrafish gill remodelling", "year": 2021, "doi": "10.9999/a1", "pmid": "111"})
        self.assertEqual(r.stdout.strip(), "added")
        r = self.add({"title": "Different title entirely about nothing", "year": 2021, "doi": "HTTPS://DOI.ORG/10.9999/A1"})
        self.assertIn("matched-by=doi", r.stdout)
        r = self.add({"title": "Another unrelated invented study of tides", "year": 2020, "pmid": "111"})
        self.assertIn("matched-by=pmid", r.stdout)
        r = self.add({"title": "invented effects of zebrafish gill remodelling", "year": 2022})
        self.assertIn("matched-by=title", r.stdout)
        r = self.add({"title": "Invented effects of zebrafish gill remodeling", "year": 2022})
        self.assertEqual(r.stdout.strip(), "added", "a different spelling is never merged by similarity")
        r = self.add({"title": "Invented effects of zebrafish gill remodelling!", "year": 2022})
        self.assertIn("matched-by=title", r.stdout, "punctuation-only differences normalize to the same title")
        r = self.add({"title": "Invented effects of zebrafish gill remodelling", "year": 2015})
        self.assertEqual(r.stdout.strip(), "added", "a title match more than a year apart is a different paper")
        r = self.add({"title": "A rejected invented paper on lichens", "status": "rejected", "reason": "wrong organism"})
        self.assertEqual(r.stdout.strip(), "reject-kept")
        r = self.add({"title": "A rejected invented paper on lichens", "status": "pending"})
        self.assertIn("duplicate", r.stdout)
        self.assertIn("status=rejected", r.stdout)
        r = run("lit_ledger.py", "summary", self.ledger)
        self.assertIn("total=4", r.stdout)
        self.assertIn("rejected=1", r.stdout)

    def test_title_match_skipped_when_identifiers_differ(self):
        self.add({"title": "Correction to: Invented genome-wide association of X", "year": 2021, "doi": "10.1/a"})
        r = self.add({"title": "Correction to: Invented genome-wide association of X", "year": 2021, "doi": "10.1/b"})
        self.assertEqual(r.stdout.strip(), "added")
        self.add({"title": "Erratum for invented annual guideline", "year": 2021, "pmid": "1"})
        r = self.add({"title": "Erratum for invented annual guideline", "year": 2021, "pmid": "2"})
        self.assertEqual(r.stdout.strip(), "added")

    def test_unparseable_year_is_unknown_and_title_match_is_reviewable(self):
        self.add({"title": "Invented undated report on moss", "year": "n.d."})
        r = self.add({"title": "Invented undated report on moss", "year": "2020a"})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("matched-by=title", r.stdout)
        m = run("lit_ledger.py", "matches", self.ledger)
        self.assertIn("Invented undated report on moss", m.stdout)
        batch = [{"title": "Invented undated report on moss", "year": "n.d."}]
        n = run("lit_ledger.py", "new", self.ledger, stdin=json.dumps(batch))
        self.assertEqual(n.returncode, 0, n.stderr)
        self.assertEqual(json.loads(n.stdout), [])

    def test_near_matching_research_titles_remain_new(self):
        self.add({"title": "Invented effects of warming on coastal kelp growth under low light", "year": 2024})
        r = self.add({"title": "Invented effects of warming on coastal kelp growth under high light", "year": 2024})
        self.assertEqual(r.stdout.strip(), "added", "distinct study conditions make this a new paper despite similar titles")

    def test_rejection_needs_a_reason(self):
        r = self.add({"title": "Invented paper without a reason", "status": "rejected"})
        self.assertNotEqual(r.returncode, 0)

    def test_new_filters_a_batch_against_history(self):
        self.add({"title": "Invented earlier digest item about kelp", "doi": "10.9999/k1"})
        batch = [
            {"title": "Invented earlier digest item about kelp", "doi": "10.9999/K1"},
            {"title": "Invented fresh item about coral", "doi": "10.9999/c1"},
            {"title": "Invented fresh item about coral, again", "doi": "10.9999/c1"},
        ]
        r = run("lit_ledger.py", "new", self.ledger, stdin=json.dumps(batch))
        fresh = json.loads(r.stdout)
        self.assertEqual([x["doi"] for x in fresh], ["10.9999/c1"])

    def test_title_match_with_one_sided_identifier_is_withheld_and_reported(self):
        self.add({"title": "Invented preprint of a kelp survey", "year": 2024})
        batch = [{"title": "Invented preprint of a kelp survey", "year": 2025, "doi": "10.9999/pub1"}]
        r = run("lit_ledger.py", "new", self.ledger, stdin=json.dumps(batch))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout), [], "a title-only match is withheld from the fresh list")
        self.assertIn("Invented preprint of a kelp survey", r.stderr, "the withheld title must not be silent")
        m = run("lit_ledger.py", "matches", self.ledger)
        self.assertIn("Invented preprint of a kelp survey", m.stdout)

    def test_new_writes_title_matches_once_and_never_the_ledger(self):
        self.add({"title": "Invented earlier digest item about tides", "year": 2024, "doi": "10.9999/t1"})
        before = Path(self.ledger).read_text(encoding="utf-8")
        batch = [{"title": "Invented earlier digest item about tides", "year": 2024}]
        for _ in range(3):
            r = run("lit_ledger.py", "new", self.ledger, stdin=json.dumps(batch))
            self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(Path(self.ledger).read_text(encoding="utf-8"), before, "new never writes the ledger")
        matches_file = Path(self.ledger + ".title-matches")
        self.assertTrue(matches_file.exists(), "new records the title-only match for review")
        self.assertEqual(len(matches_file.read_text(encoding="utf-8").splitlines()), 1, "a rerun must not repeat the entry")

    def test_repeated_add_does_not_repeat_title_matches(self):
        self.add({"title": "Invented earlier digest item about moss", "year": 2024, "doi": "10.9999/m1"})
        for _ in range(3):
            r = self.add({"title": "Invented earlier digest item about moss", "year": 2024})
            self.assertIn("matched-by=title", r.stdout)
        m = run("lit_ledger.py", "matches", self.ledger)
        self.assertEqual(len([x for x in m.stdout.splitlines() if x.strip()]), 1)

    def test_a_ledger_line_that_is_json_but_not_an_object_is_refused(self):
        for bad in ("[1, 2]", '"a string"', "42", "null", "true"):
            Path(self.ledger).write_text(
                json.dumps({"title": "Invented valid record about reefs", "doi": "10.9999/r1"}) + "\n" + bad + "\n",
                encoding="utf-8",
            )
            r = run("lit_ledger.py", "summary", self.ledger)
            self.assertNotEqual(r.returncode, 0, f"summary accepted {bad!r}")
            self.assertIn("line 2", r.stderr, "the message names the line")
            self.assertIn("not a JSON object", r.stderr)
            self.assertNotIn("Traceback", r.stderr)
            r = run("lit_ledger.py", "new", self.ledger, stdin="[]")
            self.assertNotEqual(r.returncode, 0)
            Path(self.ledger + ".title-matches").write_text(bad + "\n", encoding="utf-8")
            r = run("lit_ledger.py", "matches", self.ledger)
            self.assertNotEqual(r.returncode, 0, f"matches accepted {bad!r} in the title-matches file")
            Path(self.ledger + ".title-matches").unlink()
            r = self.add({"title": "Invented another record about reefs"})
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("line 2", r.stderr)

    def test_search_log_needs_an_explicit_date(self):
        ok = run("lit_ledger.py", "log", self.log, "--query", "kelp AND warming", "--source", "pubmed", "--date", "2026-12-02", "--hits", "14")
        self.assertEqual(ok.returncode, 0)
        bad = run("lit_ledger.py", "log", self.log, "--query", "q", "--source", "s", "--date", "yesterday", "--hits", "1")
        self.assertNotEqual(bad.returncode, 0)
        shown = run("lit_ledger.py", "show-log", self.log)
        self.assertIn("2026-12-02\tpubmed\t14\tkelp AND warming", shown.stdout)


class MonitorWorkflowNamesTheTitleMatchSignal(unittest.TestCase):
    """The digest steps must tell the agent about the signal the script really prints."""

    ROOT = Path(__file__).resolve().parent.parent

    def test_the_printed_signal_is_the_one_the_docs_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger = str(Path(tmp) / "history.jsonl")
            run("lit_ledger.py", "add", ledger, stdin=json.dumps({"title": "Invented tidal survey of a cove", "year": 2024}))
            r = run("lit_ledger.py", "new", ledger, stdin=json.dumps([{"title": "Invented tidal survey of a cove", "year": 2025, "doi": "10.9999/c1"}]))
            printed = r.stderr.split(":")[0]
        self.assertTrue(printed.startswith("withheld as a title-only match"), printed)
        monitor = (self.ROOT / "references" / "monitor.md").read_text(encoding="utf-8")
        skill = (self.ROOT / "SKILL.md").read_text(encoding="utf-8")
        for name, text in (("monitor.md", monitor), ("SKILL.md", skill)):
            self.assertIn("withheld as a title-only match", text, f"{name} must quote the stderr line")
        self.assertIn("lit_ledger.py matches", monitor, "monitor.md must give the matches command")
        self.assertIn("run `matches`", skill, "SKILL.md must name the matches command")
        self.assertIn("title-matches", monitor)
        step = monitor.split("3. **Diff against history.**")[1].split("4. **Score and rank**")[0]
        self.assertIn("before writing the digest", step)
        self.assertIn("decide", step, "each withheld paper is decided explicitly")


class BibTeX(unittest.TestCase):
    def write(self, records):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        src, out = Path(tmp.name) / "r.json", Path(tmp.name) / "o.bib"
        src.write_text(json.dumps(records))
        r = run("write_bibtex.py", str(src), str(out))
        return r, out

    def good(self, **kw):
        rec = {"type": "article", "title": "Invented kelp response", "author": ["Rivera, Ana", "Okoye, Ben"], "year": "2021", "journal": "Journal of Invented Results", "doi": "10.9999/k1"}
        rec.update(kw)
        return rec

    def test_writes_plain_entries_with_unique_keys(self):
        r, out = self.write([self.good(), self.good(title="Invented kelp response II", doi="10.9999/k2")])
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        text = out.read_text()
        self.assertIn("@article{Rivera2021,", text)
        self.assertIn("@article{Rivera2021a,", text)
        self.assertIn("author = {Rivera, Ana and Okoye, Ben}", text)

    def test_refuses_preamble_string_and_comment_entries(self):
        for kind in ("preamble", "string", "comment"):
            r, out = self.write([self.good(), {"type": kind, "title": "x"}])
            self.assertEqual(r.returncode, 1, kind)
            self.assertFalse(out.exists(), "nothing is written when anything is refused")
            self.assertIn(kind, r.stdout)

    def test_refuses_tex_control_sequences_and_new_entries_in_values(self):
        for title in (
            r"Kelp \input{/etc/passwd}",
            r"Kelp \write18{ls}",
            r"Kelp \immediate\write",
            r"Kelp \def\x{y}",
            r"Kelp \catcode`\@=11",
            "Kelp {unbalanced",
            "Kelp } early close",
            "Kelp\n@preamble{ \\write18{ls} }",
            "Kelp @article{x,",
            "Kelp % hides the rest",
            "A ^^5cinput{/etc/passwd} b",
            r"Kelp \@@input{x}",
            r"Kelp \newwrite\f",
            r"Kelp \newread\f",
            r"Kelp \closeout1",
            r"Kelp \scantokens{x}",
            r"Kelp \lowercase{x}",
            r"a \% b % c",
            r"a \\% b",
            r"Kelp \VerbatimInput{/etc/passwd}",
            r"Kelp \inputminted{c}{/etc/hosts}",
            r"Kelp \makeatletter",
            r"Kelp \luaexec{x}",
            r"Kelp \py{1}",
            r"Kelp \includegraphics{/etc/x}",
            r"Kelp \newlinechar",
            r"Kelp \verbatiminput{x}",
        ):
            r, out = self.write([self.good(title=title)])
            self.assertEqual(r.returncode, 1, title)
            self.assertFalse(out.exists(), title)

    def test_allows_plain_accents_and_text_macros(self):
        title = r"M\"uller's \'etude of \textit{Macrocystis} \alpha \& \c{c} \emph{x} 50\%"
        r, out = self.write([self.good(title=title)])
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_allows_an_escaped_percent(self):
        r, out = self.write([self.good(title=r"Kelp rose 50\% in a year")])
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_refuses_unknown_fields_and_bad_ids(self):
        r, _ = self.write([self.good(extra="x")])
        self.assertEqual(r.returncode, 1)
        r, _ = self.write([self.good(doi="10.9999/x; ls")])
        self.assertEqual(r.returncode, 1)
        r, _ = self.write([self.good(pmid="12 34")])
        self.assertEqual(r.returncode, 1)

    def test_check_mode_flags_an_existing_file(self):
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d) / "bad.bib"
            bad.write_text("@preamble{ \"\\write18{ls}\" }\n@article{a, title={t}}\n")
            r = run("write_bibtex.py", "--check", str(bad))
            self.assertEqual(r.returncode, 1)
            self.assertIn("@preamble", r.stdout)
            caret = Path(d) / "caret.bib"
            caret.write_text("@article{a, title={A ^^5cinput{/etc/passwd}}}\n@article{b, title={\\@@input{x}}}\n")
            r = run("write_bibtex.py", "--check", str(caret))
            self.assertEqual(r.returncode, 1)
            self.assertIn("^^", r.stdout)
            clean = Path(d) / "clean.bib"
            clean.write_text("@article{a, title={t}, year={2020}}\n")
            self.assertEqual(run("write_bibtex.py", "--check", str(clean)).returncode, 0)


class Recency(unittest.TestCase):
    def bib(self, years):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        p = Path(tmp.name) / "b.bib"
        p.write_text("\n".join(f"@article{{k{i}, title={{T{i}}}, year={{{y}}}}}" for i, y in enumerate(years)))
        return str(p)

    def go(self, years, *extra):
        return run("check_bibliography_recency.py", self.bib(years), "--current-year", "2026", "--current-month", "12", *extra)

    def test_recency_led_needs_an_explicit_window(self):
        r = self.go([2025, 2026], "--profile", "recency-led")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("requires --start-year", r.stderr)

    def test_passes_and_fails_by_share(self):
        ok = self.go([2025, 2026, 2026, 2020], "--profile", "recency-led", "--start-year", "2025", "--end-year", "2026")
        self.assertEqual(ok.returncode, 0, ok.stdout)
        bad = self.go([2019, 2020, 2021, 2026], "--profile", "fast-moving")
        self.assertEqual(bad.returncode, 1)
        self.assertIn("below required", bad.stdout)
        self.assertEqual(self.go([2001, 2010], "--profile", "timeline-spanning").returncode, 0)

    def test_future_years_and_missing_years_fail(self):
        self.assertNotEqual(self.go([2031], "--profile", "balanced").returncode, 0)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        p = Path(tmp.name) / "b.bib"
        p.write_text("@article{a, title={t}}")
        r = run("check_bibliography_recency.py", str(p), "--profile", "balanced", "--current-year", "2026", "--current-month", "1")
        self.assertNotEqual(r.returncode, 0)


if __name__ == "__main__":
    unittest.main()

"""Known-answer tests for note_audit.py on an invented note. Run from the skill folder:
  python3 -I -m unittest discover -s tests
"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parent / "scripts" / "note_audit.py"
sys.path.insert(0, str(HERE.parent / "scripts"))
import note_audit as na  # noqa: E402

GOOD = """# Reading note: an invented trial

> Source coverage: Full paper
> Locator mode: page-grounded
> Pages: 9
> Extraction confidence: High
> Source scan: clean
> Context verification: Paper only
> Design lens: parallel-group randomised trial
> Language: English

## 1. Question and answer
Does the invented drug Zyralon lower systolic pressure at 12 weeks? [Paper: PDF p. 1, Abstract]
The primary result is a difference of -4.2 mmHg (95% CI -6.9 to -1.5), n=240. [Paper: PDF p. 5, Table 2]

## 2. Design and data
Single-centre trial, 2022 to 2023. [Paper: PDF p. 3, Methods]

## 6. Results
Secondary outcomes were not different. [Paper: PDF pp. 6-7, Table 3]

## 7. Robustness
A per-protocol analysis gave a similar estimate. [Paper: PDF p. 7, Table 4]

## 8. Limitations
### Limitations stated by the authors
- Single centre. [Paper: PDF p. 8, Discussion]
### Concerns from this reading
- [Analysis] 14 of 120 in the drug arm have no 12-week value (PDF p. 4, Fig. 1); the paper does not say whether they differ from completers.

## 9. Evidence inventory
| Item | Role | Locator |
|---|---|---|
| Fig. 1 | flow of participants | [Paper: PDF p. 4, Fig. 1] |
| Table 2 | primary result | [Paper: PDF p. 5, Table 2] |

## 10. Claim-evidence matrix
| Claim | Evidence | Strongest supported statement |
|---|---|---|
| Lowers pressure | [Paper: PDF p. 5, Table 2] | lowers at 12 weeks in this sample |

## 11. Numbers check
Recomputed the percentage of dropouts (14 of 120 is 11.7 percent); matches the paper.

## 12. What it supports and what it does not
Supports: an effect of assignment on 12-week pressure in the people enrolled.
Does not support: effects beyond 12 weeks.

## 13. Reproducibility
Data are available on request. [Paper: PDF p. 9, Data availability]

## 14. Not read or not assessable
The supplement was not supplied.
"""


def audit(text):
    return na.run(text)


def codes(report, kind="errors"):
    return {e["code"] for e in report[kind]}


class Cases(unittest.TestCase):
    def test_good_note_passes(self):
        r = audit(GOOD)
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["locator_mode"], "page-grounded")

    def test_missing_header_line(self):
        r = audit(GOOD.replace("> Source scan: clean\n", ""))
        self.assertIn("header-missing", codes(r))

    def test_bad_header_value(self):
        r = audit(GOOD.replace("Source coverage: Full paper", "Source coverage: Complete"))
        self.assertIn("header-value", codes(r))
        r = audit(GOOD.replace("Locator mode: page-grounded", "Locator mode: everything"))
        self.assertIn("header-value", codes(r))

    def test_missing_section(self):
        r = audit(GOOD.replace("## 11. Numbers check", "## 11. Other"))
        self.assertIn("section-missing", codes(r))

    def test_empty_numbers_section(self):
        r = audit(GOOD.replace("Recomputed the percentage of dropouts (14 of 120 is 11.7 percent); matches the paper.", ""))
        self.assertIn("numbers-empty", codes(r))

    def test_page_mode_needs_page(self):
        r = audit(GOOD.replace("[Paper: PDF p. 5, Table 2]\n", "[Paper: Table 2]\n", 1))
        self.assertIn("locator-no-page", codes(r))

    def test_page_beyond_declared_pages(self):
        r = audit(GOOD.replace("PDF p. 9, Data availability", "PDF p. 30, Data availability"))
        self.assertIn("locator-page-range", codes(r))

    def test_printed_page_label_form_rejected(self):
        r = audit(GOOD.replace("[Paper: PDF p. 3, Methods]", "[Paper: Methods, page 3]"))
        self.assertTrue(codes(r) & {"locator-no-page", "locator-loose-page"})

    def test_page_range_backwards(self):
        r = audit(GOOD.replace("PDF pp. 6-7", "PDF pp. 7-6"))
        self.assertIn("locator-page-range", codes(r))

    def test_structure_mode_forbids_pages(self):
        t = GOOD.replace("Locator mode: page-grounded", "Locator mode: structure-grounded").replace("> Pages: 9\n", "")
        r = audit(t)
        self.assertIn("locator-page-in-structure-mode", codes(r))
        import re
        t2 = re.sub(r"PDF pp?\. ?\d+(?:-\d+)?, ", "", t.replace("(PDF p. 4, Fig. 1)", "(Fig. 1)"))
        self.assertTrue(audit(t2)["ok"], audit(t2))

    def test_source_limited_mode(self):
        t = (GOOD.replace("Locator mode: page-grounded", "Locator mode: source-limited")
             .replace("Source coverage: Full paper", "Source coverage: Abstract only").replace("> Pages: 9\n", ""))
        self.assertIn("locator-beyond-source", codes(audit(t)))

    def test_abstract_only_forbids_page_modes(self):
        r = audit(GOOD.replace("Source coverage: Full paper", "Source coverage: Abstract only"))
        self.assertIn("mode-vs-coverage", codes(r))

    def test_pages_header_required_in_page_mode(self):
        r = audit(GOOD.replace("> Pages: 9\n", ""))
        self.assertIn("header-missing", codes(r))

    def test_unknown_label(self):
        r = audit(GOOD + "\n[Opinion: this is great]\n")
        self.assertIn("label-unknown", codes(r))

    def test_external_needs_identifier(self):
        r = audit(GOOD + "\nSimilar work exists. [External]\n")
        self.assertIn("external-empty", codes(r))

    def test_no_pointers_at_all(self):
        t = "\n".join(l for l in GOOD.splitlines() if "[Paper" not in l)
        self.assertIn("no-pointers", codes(audit(t)))

    def test_quote_limits(self):
        three = GOOD + '\nShe wrote "the effect was seen across every subgroup studied here" in one place, "no adverse signal was observed during follow-up at all" in another, and "all analyses were prespecified in the registered protocol" last.\n'
        self.assertIn("quote-count", codes(audit(three)))
        long = GOOD + '\n"' + " ".join(["word"] * 30) + '"\n'
        self.assertIn("quote-long", codes(audit(long)))
        short_terms = GOOD + '\nThe terms "per protocol" and "intention to treat" are used.\n'
        self.assertTrue(audit(short_terms)["ok"])
        two = GOOD + '\nThey say "the effect was seen across every subgroup studied here" and "no adverse signal was observed during follow-up".\n'
        self.assertTrue(audit(two)["ok"])

    def test_quotes_inside_code_fences_are_ignored(self):
        fenced = GOOD + '\n```\n"a b c d e f" "g h i j k l" "m n o p q r"\n```\n'
        self.assertTrue(audit(fenced)["ok"])

    def test_limits_must_be_split(self):
        r = audit(GOOD.replace("### Concerns from this reading", "### Other"))
        self.assertIn("limits-not-split", codes(r))
        mixed = GOOD.replace("- Single centre. [Paper: PDF p. 8, Discussion]", "- Single centre. [Paper: PDF p. 8, Discussion]\n- [Analysis] The sample is also too small.")
        self.assertIn("limits-mixed", codes(audit(mixed)))

    def test_unlabelled_number_is_a_warning_not_an_error(self):
        r = audit(GOOD + "\n- The effect was 4.2 mmHg with n = 240.\n")
        self.assertIn("number-unlabelled", codes(r, "warnings"))
        self.assertTrue(r["ok"])

    def test_novelty_word_warns(self):
        r = audit(GOOD + "\nThis is a novel approach.\n")
        self.assertIn("novelty-word", codes(r, "warnings"))
        r = audit(GOOD + "\nThe authors call it a novel approach. [Paper: PDF p. 1, Abstract]\n")
        self.assertNotIn("novelty-word", codes(r, "warnings"))

    def test_fenced_example_is_not_audited(self):
        t = GOOD + "\n```text\n[Paper: nothing here]\n```\n"
        self.assertTrue(audit(t)["ok"])


class CommandLine(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, "-I", str(SCRIPT), *args], capture_output=True, text=True)

    def test_exit_codes_and_json(self):
        with tempfile.TemporaryDirectory() as d:
            good = Path(d) / "good.md"
            good.write_text(GOOD, encoding="utf-8")
            bad = Path(d) / "bad.md"
            bad.write_text("# nothing\n", encoding="utf-8")
            self.assertEqual(self.run_cli("--note", str(good)).returncode, 0)
            self.assertEqual(self.run_cli("--note", str(bad)).returncode, 2)
            self.assertEqual(self.run_cli("--note", str(Path(d) / "none.md")).returncode, 1)
            out = json.loads(self.run_cli("--note", str(good), "--json").stdout)
            self.assertTrue(out["ok"])

    def test_the_example_in_the_reference_is_well_formed(self):
        ref = (HERE.parent / "references" / "reading-note.md").read_text(encoding="utf-8")
        start = ref.index("```text\n> Source coverage: Full paper\n> Locator mode: page-grounded\n> Pages: 9")
        block = ref[start + len("```text\n"):ref.index("```", start + 10)]
        r = na.run(block)
        header_errors = [e for e in r["errors"] if e["code"].startswith("header")]
        self.assertEqual(header_errors, [], r)


class NoSideEffects(unittest.TestCase):
    def test_no_process_or_network(self):
        src = SCRIPT.read_text()
        for bad in ("subprocess", "os.system", "socket", "urllib", "requests", "eval(", "exec(", "shell=True"):
            self.assertNotIn(bad, src, bad)


if __name__ == "__main__":
    unittest.main()

import csv
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "scripts", "bibmap.py")
FX = os.path.join(HERE, "fixtures")


def run(*args, expect=0):
    p = subprocess.run([sys.executable, "-I", SCRIPT] + list(args), capture_output=True, text=True)
    assert p.returncode == expect, (p.returncode, p.stdout, p.stderr)
    return p


def rows(path):
    with open(path, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


class Merge(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = os.path.join(self.tmp.name, "m.csv")
        p = run("merge", "--wos", os.path.join(FX, "wos_invented.txt"),
                "--scopus", os.path.join(FX, "scopus_invented.csv"), "--out", self.out)
        self.report = json.loads(p.stdout)

    def tearDown(self):
        self.tmp.cleanup()

    def test_overlap_counts(self):
        r = self.report
        self.assertEqual(r["input_records"], {"wos": 4, "scopus": 6})
        self.assertEqual(r["in_both_databases"], 3)       # two by DOI, one by title and year
        self.assertEqual(r["only_in"], {"wos": 1, "scopus": 3})
        self.assertEqual(r["merged_records"], 7)
        self.assertEqual(r["same_title_year_different_doi_kept_apart"], 1)

    def test_duplicates_within_database_reported(self):
        r = self.report
        self.assertEqual(r["duplicates_within_database"], {"wos": 0, "scopus": 0})
        self.assertEqual(sum(r["input_records"].values()) - sum(r["duplicates_within_database"].values())
                         - r["matched_across_databases"], r["merged_records"])
        dup = os.path.join(self.tmp.name, "dup.csv")
        with open(os.path.join(FX, "scopus_invented.csv"), encoding="utf-8") as fh:
            lines = fh.read().splitlines()
        with open(dup, "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines + [lines[1]]) + "\n")
        out = os.path.join(self.tmp.name, "d.csv")
        r2 = json.loads(run("merge", "--scopus", dup, "--out", out).stdout)
        self.assertEqual(r2["input_records"], {"scopus": 7})
        self.assertEqual(r2["duplicates_within_database"], {"scopus": 1})
        self.assertEqual(r2["merged_records"], 6)
        self.assertEqual(r2["input_records"]["scopus"] - 1 - r2["matched_across_databases"], r2["merged_records"])

    def test_doi_normalised_and_citations_kept_per_database(self):
        by = {r["doi"]: r for r in rows(self.out) if r["doi"]}
        self.assertIn("10.1000/toy.002", by)
        self.assertNotIn("cited_by", by["10.1000/toy.001"])
        self.assertEqual(by["10.1000/toy.001"]["cited_by_wos"], "12")
        self.assertEqual(by["10.1000/toy.001"]["cited_by_scopus"], "15")
        only = [r for r in rows(self.out) if r["databases"] == "scopus"]
        self.assertTrue(all(r["cited_by_wos"] == "" for r in only))
        self.assertEqual(by["10.1000/toy.001"]["databases"], "scopus,wos")

    def test_formula_cell_neutralised(self):
        titles = [r["title"] for r in rows(self.out)]
        self.assertIn("'=SUM(1+1) injection title", titles)
        self.assertFalse(any(t.startswith("=") for t in titles))

    def test_refuses_overwrite(self):
        p = run("merge", "--wos", os.path.join(FX, "wos_invented.txt"), "--out", self.out, expect=2)
        self.assertIn("--force", p.stderr)

    def test_wrong_export_is_refused(self):
        p = run("merge", "--wos", os.path.join(FX, "scopus_invented.csv"),
                "--out", os.path.join(self.tmp.name, "x.csv"), expect=2)
        self.assertIn("lacks column", p.stderr)


class Cooccur(unittest.TestCase):
    def test_measures_and_thesaurus(self):
        with tempfile.TemporaryDirectory() as t:
            m = os.path.join(t, "m.csv")
            run("merge", "--wos", os.path.join(FX, "wos_invented.txt"),
                "--scopus", os.path.join(FX, "scopus_invented.csv"), "--out", m)
            out = os.path.join(t, "e.csv")
            run("cooccur", "--in", m, "--thesaurus", os.path.join(FX, "thesaurus.csv"),
                "--stop", os.path.join(FX, "stop.txt"), "--min-count", "2", "--out", out)
            edges = rows(out)
            self.assertEqual(len(edges), 1)
            e = edges[0]
            self.assertEqual((e["term_a"], e["term_b"]), ("microbiome", "sleep"))
            # microbiome in 4 records, sleep in 3, together in 2 (invented fixture)
            self.assertEqual((e["count_a"], e["count_b"], e["cooccurrence"]), ("4", "3", "2"))
            self.assertAlmostEqual(float(e["salton"]), 2 / (12 ** 0.5), places=3)
            self.assertAlmostEqual(float(e["jaccard"]), 2 / 5, places=3)
            self.assertAlmostEqual(float(e["association_strength"]), 2 / 12, places=5)


class Burst(unittest.TestCase):
    def make(self, t):
        path = os.path.join(t, "b.csv")
        with open(path, "w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["year", "keywords"])
            for y in range(2010, 2020):
                for i in range(20):
                    kw = "steady; filler%d" % (i % 5)
                    if y in (2015, 2016, 2017) and i < 14:
                        kw += "; surge"
                    elif y not in (2015, 2016, 2017) and i == 0:
                        kw += "; surge"
                    w.writerow([y, kw])
        return path

    def test_surge_found_and_steady_not(self):
        with tempfile.TemporaryDirectory() as t:
            out = os.path.join(t, "o.csv")
            run("burst", "--in", self.make(t), "--out", out, "--min-total", "5")
            b = rows(out)
            terms = {r["term"] for r in b}
            self.assertIn("surge", terms)
            self.assertNotIn("steady", terms)
            s = [r for r in b if r["term"] == "surge"][0]
            self.assertEqual((s["burst_start"], s["burst_end"]), ("2015", "2017"))

    def test_totals_must_cover_years(self):
        with tempfile.TemporaryDirectory() as t:
            run("burst", "--in", self.make(t), "--totals", os.path.join(FX, "totals.csv"),
                "--out", os.path.join(t, "o.csv"), expect=2)


class Growth(unittest.TestCase):
    def test_share_and_missing_total(self):
        with tempfile.TemporaryDirectory() as t:
            m = os.path.join(t, "m.csv")
            run("merge", "--wos", os.path.join(FX, "wos_invented.txt"),
                "--scopus", os.path.join(FX, "scopus_invented.csv"), "--out", m)
            out = os.path.join(t, "g.csv")
            p = run("growth", "--in", m, "--totals", os.path.join(FX, "totals.csv"),
                    "--out", out, "--current-year", "2022")
            g = {r["year"]: r for r in rows(out)}
            self.assertEqual(g["2019"]["topic_n"], "1")
            self.assertEqual(g["2019"]["per_10000"], "10.000")
            self.assertEqual(g["2019"]["index_vs_base"], "1.000")
            self.assertEqual(g["2022"]["flag"], "incomplete_year")
            self.assertEqual(g["2023"]["flag"], "no_database_total")
            self.assertEqual(g["2023"]["per_10000"], "")
            self.assertIn("year 2023", p.stdout)


class NormCite(unittest.TestCase):
    def test_ratio_percentile_small_groups(self):
        with tempfile.TemporaryDirectory() as t:
            out = os.path.join(t, "n.csv")
            run("normcite", "--in", os.path.join(FX, "cites.csv"), "--out", out, "--min-group", "4")
            r = rows(out)
            self.assertEqual(r[1]["normalised"], "1.333")          # 20 against a mean of 15
            self.assertEqual(r[1]["group_mean"], "15.000")
            self.assertEqual(r[2]["normalised"], "2.000")
            self.assertEqual(r[2]["percentile"], "87.5")
            self.assertEqual(r[4]["flag"], "small_group")
            self.assertEqual(r[4]["normalised"], "")
            self.assertEqual(r[6]["flag"], "missing_year_or_citations")

    def test_cites_column_selects_one_database(self):
        with tempfile.TemporaryDirectory() as t:
            m = os.path.join(t, "m.csv")
            run("merge", "--wos", os.path.join(FX, "wos_invented.txt"),
                "--scopus", os.path.join(FX, "scopus_invented.csv"), "--out", m)
            with open(m, encoding="utf-8", newline="") as fh:
                data = list(csv.DictReader(fh))
            for r in data:
                r["field"] = "x"
            src = os.path.join(t, "f.csv")
            with open(src, "w", encoding="utf-8", newline="") as fh:
                wr = csv.DictWriter(fh, fieldnames=list(data[0]))
                wr.writeheader()
                wr.writerows(data)
            out = os.path.join(t, "n.csv")
            run("normcite", "--in", src, "--out", out, "--cites-column", "cited_by_wos", "--min-group", "1")
            self.assertIn("cited_by_wos", rows(out)[0])
            p = run("normcite", "--in", src, "--out", os.path.join(t, "o.csv"), expect=2)
            self.assertIn("cited_by", p.stderr)


if __name__ == "__main__":
    unittest.main()

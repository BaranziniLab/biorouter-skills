"""Known-answer tests for the source-data sweeps. Needs defusedxml for the workbook cases.

Run with:  uv run --with defusedxml==0.7.1 python3 -I -m unittest discover -s tests
Without defusedxml the workbook cases are skipped and the report says so.
"""
import io
import os
import random
import subprocess
import sys
import tempfile
import unittest
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import _fixtures as fx  # noqa: E402
import source_data_sweep as sds  # noqa: E402

try:
    import defusedxml  # noqa: F401
    HAVE_DEFUSED = True
except ImportError:
    HAVE_DEFUSED = False

SCRIPT = os.path.join(HERE, "..", "scripts", "source_data_sweep.py")
MAG = os.path.join(HERE, "..", "scripts", "magnitude_consistency.py")


def sweep(path, **kw):
    args = dict(digits=2, display=2, min_class=8, min_distinct=6, alpha=0.01, min_eligible=50, show=12)
    args.update(kw)
    return sds.sweep_decimals([path], args["digits"], args["display"], args["min_class"], args["min_distinct"],
                              args["alpha"], args["min_eligible"], args["show"])


@unittest.skipUnless(HAVE_DEFUSED, "defusedxml is not installed: run with uv run --with defusedxml==0.7.1")
class Decimals(unittest.TestCase):
    def test_random_sheets_do_not_flag(self):
        with tempfile.TemporaryDirectory() as d:
            flagged = 0
            for seed in range(60):
                p = os.path.join(d, f"r{seed}.xlsx")
                fx.make_xlsx(p, {"S": fx.random_sheet(seed, count=200)})
                flagged += sum(1 for c in sweep(p)["candidates"] if c["flag"])
            self.assertEqual(flagged, 0)

    def test_planted_signature_is_flagged(self):
        rng = random.Random(5)
        planted = [f"{rng.randint(1, 98)}.37" for _ in range(40)]
        others = [f"{rng.uniform(0, 100):.2f}" for _ in range(160)]
        allv = planted + others
        rng.shuffle(allv)
        rows = [[fx.n(v) for v in allv[i:i + 4]] for i in range(0, len(allv), 4)]
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "p.xlsx")
            fx.make_xlsx(p, {"S": rows})
            res = sweep(p)
            flags = [c for c in res["candidates"] if c["flag"]]
            self.assertEqual([c["signature"] for c in flags], ["37"])
            self.assertGreaterEqual(flags[0]["count"], 40)

    def test_means_of_four_do_not_flag(self):
        rng = random.Random(11)
        vals = [f"{rng.randint(1, 40) + rng.choice([0, 0.25, 0.5, 0.75]):.2f}" for _ in range(160)]
        rows = [[fx.n(v) for v in vals[i:i + 4]] for i in range(0, len(vals), 4)]
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "m.xlsx")
            fx.make_xlsx(p, {"S": rows})
            res = sweep(p)
            self.assertEqual([c for c in res["candidates"] if c["flag"]], [])
            self.assertTrue(any("1/4" in n for n in res["notes"]), res["notes"])

    def test_the_guard_does_not_hide_a_planted_pattern(self):
        # the same planted data as above is not on a 1/m grid, so it is still read
        self.assertIsNone(sds.granular_denominator([f"{random.Random(i).uniform(0, 9):.2f}" for i in range(80)], 2))

    def test_trailing_zero_is_kept_and_short_values_are_skipped(self):
        rows = [[fx.n("1.10"), fx.n("2.5"), fx.n("3")]] * 3
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "z.xlsx")
            fx.make_xlsx(p, {"S": rows})
            self.assertEqual(sweep(p, min_eligible=1)["sheets"][0]["eligible"], 3)  # only 1.10 repeated, 2.5 and 3 are not two decimals

    def test_signature_space_is_100_and_family_counts_every_signature(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "r.xlsx")
            fx.make_xlsx(p, {"A": fx.random_sheet(1), "B": fx.random_sheet(2)})
            res = sweep(p)
            self.assertEqual(res["signature_space"], 100)
            self.assertEqual(res["family_size"], 200)

    def test_binomial_tail_known_values(self):
        self.assertAlmostEqual(sds.binom_tail(10, 0.5, 5), 0.623046875, places=9)
        self.assertAlmostEqual(sds.binom_tail(20, 0.1, 0), 1.0)
        self.assertAlmostEqual(sds.binom_tail(5, 0.5, 5), 1 / 32, places=9)

    def test_holm_known_values(self):
        self.assertEqual(sds.holm([0.01, 0.04, 0.03], 3), [0.03, 0.06, 0.06])


@unittest.skipUnless(HAVE_DEFUSED, "defusedxml is not installed")
class Aggregate(unittest.TestCase):
    def test_systematic_gap_is_flagged_and_exact_match_is_not(self):
        labels = [f"Region {i}" for i in range(12)]
        rng = random.Random(3)
        base = [round(rng.uniform(20, 200), 2) for _ in labels]
        a = [["Region", "total_generation (TWh)"]] + [[l, fx.n(str(v))] for l, v in zip(labels, base)]
        b = [["Region", "annual_generation (TWh)"]] + [[l, fx.n(f"{v * 0.994:.4f}")] for l, v in zip(labels, base)]
        c = [["Region", "annual_generation (TWh)"]] + [[l, fx.n(str(v))] for l, v in zip(labels, base)]
        with tempfile.TemporaryDirectory() as d:
            p1, p2, p3 = (os.path.join(d, x) for x in ("a.xlsx", "b.xlsx", "c.xlsx"))
            fx.make_xlsx(p1, {"S": a})
            fx.make_xlsx(p2, {"S": b})
            fx.make_xlsx(p3, {"S": c})
            res = sds.sweep_aggregate([p1, p2], 0.001, 0.05, 0.5, 5, 0.9)
            self.assertEqual(len(res["flagged"]), 1)
            self.assertTrue(res["flagged"][0]["systematic"])
            self.assertEqual(sds.sweep_aggregate([p1, p3], 0.001, 0.05, 0.5, 5, 0.9)["flagged"], [])

    def test_different_units_are_not_compared(self):
        labels = [f"R{i}" for i in range(10)]
        a = [["Region", "load (TWh)"]] + [[l, fx.n(str(100 + i))] for i, l in enumerate(labels)]
        b = [["Region", "load (GWh)"]] + [[l, fx.n(str((100 + i) * 0.99))] for i, l in enumerate(labels)]
        with tempfile.TemporaryDirectory() as d:
            p1, p2 = os.path.join(d, "a.xlsx"), os.path.join(d, "b.xlsx")
            fx.make_xlsx(p1, {"S": a})
            fx.make_xlsx(p2, {"S": b})
            self.assertEqual(sds.sweep_aggregate([p1, p2], 0.001, 0.05, 0.5, 5, 0.9)["flagged"], [])


class Csv(unittest.TestCase):
    def test_csv_needs_no_extra_package(self):
        rng = random.Random(9)
        planted = [f"{rng.randint(1, 98)}.62" for _ in range(40)]
        others = [f"{rng.uniform(0, 100):.2f}" for _ in range(160)]
        allv = planted + others
        rng.shuffle(allv)
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "t.csv")
            with open(p, "w") as fh:
                for i in range(0, len(allv), 4):
                    fh.write(",".join(allv[i:i + 4]) + "\n")
            r = subprocess.run([sys.executable, "-I", SCRIPT, "decimals", p], capture_output=True, text=True)
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            self.assertIn("'62'", r.stdout)


@unittest.skipUnless(HAVE_DEFUSED, "defusedxml is not installed")
class Limits(unittest.TestCase):
    def test_zip_bomb_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "bomb.xlsx")
            with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as z:
                z.writestr("xl/workbook.xml", "<workbook/>")
                z.writestr("xl/big.xml", b"\0" * (70 * 1024 * 1024))
            r = subprocess.run([sys.executable, "-I", SCRIPT, "decimals", p], capture_output=True, text=True)
            self.assertEqual(r.returncode, 2)
            self.assertIn("safety limit", r.stderr)

    def test_entity_expansion_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "xxe.xlsx")
            fx.make_xlsx(p, {"S": [[fx.n("1.00")]]})
            with zipfile.ZipFile(p) as zin:
                files = {n: zin.read(n) for n in zin.namelist()}
            files["xl/workbook.xml"] = (b'<?xml version="1.0"?><!DOCTYPE w [<!ENTITY a "boom">]>' + files["xl/workbook.xml"].split(b"?>", 1)[1].replace(b"<sheets>", b"<sheets>"))
            with zipfile.ZipFile(p, "w") as zout:
                for k, v in files.items():
                    zout.writestr(k, v)
            r = subprocess.run([sys.executable, "-I", SCRIPT, "decimals", p], capture_output=True, text=True)
            self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
            self.assertIn("cannot read", r.stderr)

    def test_unsupported_extension(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "x.pdf")
            open(p, "w").close()
            r = subprocess.run([sys.executable, "-I", SCRIPT, "decimals", p], capture_output=True, text=True)
            self.assertEqual(r.returncode, 2)


@unittest.skipUnless(HAVE_DEFUSED, "defusedxml is not installed")
class Magnitude(unittest.TestCase):
    def run_mag(self, text, rows):
        with tempfile.TemporaryDirectory() as d:
            t, x = os.path.join(d, "t.txt"), os.path.join(d, "x.xlsx")
            with open(t, "w") as fh:
                fh.write(text)
            fx.make_xlsx(x, {"S": rows})
            return subprocess.run([sys.executable, "-I", MAG, "--text", t, "--data", x], capture_output=True, text=True)

    def test_unit_confusion(self):
        rows = [["Site", "output (mg/dL)"], ["Alderwood", fx.n("2916.07")], ["Birchfield", fx.n("120.5")]]
        r = self.run_mag("Alderwood reached 2916 g/L in the supplementary note.\n", rows)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("UNIT-CONFUSION", r.stdout)

    def test_agreeing_units_are_quiet(self):
        rows = [["Site", "output (mg/dL)"], ["Alderwood", fx.n("2916.07")]]
        r = self.run_mag("Alderwood reached 2916 mg/dL in the supplementary note.\n", rows)
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_scale_mismatch_in_the_same_unit(self):
        rows = [["Site", "output (mg/dL)"], ["Alderwood", fx.n("291.6")]]
        r = self.run_mag("Alderwood reached 2916 mg/dL.\n", rows)
        self.assertIn("SCALE-MISMATCH", r.stdout)

    def test_nt_is_never_mass(self):
        from _units import UNITS, parse_unit
        self.assertEqual(parse_unit("nt")[0], "bases")
        self.assertNotEqual(UNITS["nt"][0], "mass")
        rows = [["Probe", "mass (ng)"], ["ProbeA", fx.n("250")]]
        r = self.run_mag("ProbeA is 250 nt long.\n", rows)
        self.assertEqual(r.returncode, 0, r.stdout)


if __name__ == "__main__":
    unittest.main()

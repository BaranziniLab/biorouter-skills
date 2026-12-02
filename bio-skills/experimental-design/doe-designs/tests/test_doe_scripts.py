"""Checks for the two scripts, on invented factors. Run: python3 -I tests/test_doe_scripts.py

Needs numpy, pandas and pydoe from requirements.txt. Writes only inside a
temporary folder and prints no design rows.
"""
import ast
import io
import json
import os
import pathlib
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

HERE = pathlib.Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(HERE))

import doe_designs as dd  # noqa: E402
import randomization as rz  # noqa: E402

F3 = {"temp": (20, 60), "conc": (1, 10), "ph": (6, 8)}


class Seeds(unittest.TestCase):
    def test_default_seed_is_random_and_recorded(self):
        a, b = dd.two_level_factorial(F3), dd.two_level_factorial(F3)
        self.assertNotEqual(a.attrs["seed"], b.attrs["seed"])
        self.assertGreater(a.attrs["seed"], 2**32)  # drawn from 64 bits

    def test_given_seed_reproduces(self):
        a, b = dd.two_level_factorial(F3, seed=7), dd.two_level_factorial(F3, seed=7)
        self.assertTrue(a.equals(b))
        s1 = rz.block_randomization(20, seed=5)
        s2 = rz.block_randomization(20, seed=5)
        self.assertTrue(s1.equals(s2))
        self.assertEqual(s1.attrs["seed"], 5)

    def test_bad_seed_refused(self):
        for bad in (-1, 1.5, "x", True):
            with self.assertRaises(ValueError):
                dd.two_level_factorial(F3, seed=bad)
            with self.assertRaises(ValueError):
                rz.simple_randomization(5, seed=bad)

    def test_stratified_and_cluster_keep_the_seed(self):
        self.assertIn("seed", rz.stratified_block_randomization({"a": 6, "b": 6}).attrs)
        self.assertIn("seed", rz.cluster_randomization(4).attrs)
        self.assertIn("seed", rz.assign_factorial_runs(dd.two_level_factorial(F3, seed=1)).attrs)

    def test_source_has_no_fixed_default_seed(self):
        for name in ("doe_designs.py", "randomization.py"):
            tree = ast.parse((HERE / name).read_text())
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    names = [a.arg for a in node.args.args + node.args.kwonlyargs]
                    defaults = node.args.defaults + [d for d in node.args.kw_defaults if d is not None]
                    pairs = dict(zip(reversed(names), reversed(node.args.defaults)))
                    if "seed" in pairs:
                        self.assertIsInstance(pairs["seed"], ast.Constant)
                        self.assertIsNone(pairs["seed"].value, f"{name}:{node.name}")


class Generators(unittest.TestCase):
    def test_valid_generator_runs(self):
        f4 = {n: (-1, 1) for n in "ABCD"}
        self.assertEqual(len(dd.fractional_factorial(f4, "a b c abc", seed=1)), 8)

    def test_hostile_generators_refused_before_pydoe(self):
        f4 = {n: (-1, 1) for n in "ABCD"}
        for bad in ("__import__('os').system('x')", "a b c a*b", "a b c abc; d", "a b c ab\nc", "a b c a1", "",
                    "a " * 30, None, 5):
            with self.assertRaises(ValueError):
                dd.fractional_factorial(f4, bad, seed=1)

    def test_pydoe_eval_helper_never_imported(self):
        for name in ("doe_designs.py", "randomization.py"):
            tree = ast.parse((HERE / name).read_text())
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom) and node.module:
                    self.assertFalse(node.module.startswith("pydoe.utils"), name)
                if isinstance(node, ast.Call) and getattr(node.func, "id", "") in ("eval", "exec", "compile"):
                    self.fail(f"{name} calls {node.func.id}")


class Designs(unittest.TestCase):
    def test_run_counts(self):
        self.assertEqual(len(dd.two_level_factorial(F3, seed=1)), 8)
        self.assertEqual(len(dd.plackett_burman({f"x{i}": (0, 1) for i in range(5)}, seed=1)), 8)
        self.assertEqual(len(dd.box_behnken(F3, seed=1)), 13)
        self.assertEqual(len(dd.latin_hypercube(F3, 8, seed=1)), 8)
        self.assertEqual(len(dd.full_factorial({"t": [20, 40, 60], "c": ["A", "B"]}, seed=1)), 6)

    def test_ccd_circumscribed_leaves_the_range(self):
        two = {"temp": (20, 60), "conc": (1, 10)}
        out = dd.central_composite(two, seed=1)
        self.assertLess(out["temp"].min(), 20)
        ins = dd.central_composite(two, face="inscribed", seed=1)
        self.assertGreaterEqual(ins["temp"].min(), 20 - 1e-9)

    def test_bad_ranges_refused(self):
        for bad in ({"a": (5, 1)}, {"a": (1, 2, 3)}, {"a": (0, float("nan"))}, {}, {"run_order": (0, 1)}):
            with self.assertRaises(ValueError):
                dd.two_level_factorial(bad, seed=1)

    def test_blocks_balance_and_clusters(self):
        s = rz.block_randomization(12, ratio=(2, 1), seed=3)
        self.assertEqual(dict(rz.arm_balance(s)), {"treatment": 8, "control": 4})
        with self.assertRaises(ValueError):
            rz.block_randomization(10, block_size=5, seed=1)
        with self.assertRaises(ValueError):
            rz.cluster_randomization(["a", "a"], seed=1)


class Output(unittest.TestCase):
    def test_make_writes_new_owner_only_files_and_prints_no_rows(self):
        with tempfile.TemporaryDirectory() as d:
            spec = pathlib.Path(d, "spec.json")
            spec.write_text(json.dumps({"method": "block", "n": 12, "arms": ["drug", "placebo"]}))
            out = pathlib.Path(d, "sched.csv")
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = rz.main(["make", "--spec", str(spec), "--out", str(out)])
            self.assertEqual(rc, 0)
            text = buf.getvalue()
            self.assertNotIn("drug,", text)
            self.assertNotIn("unit_id", text)
            meta = json.loads(pathlib.Path(str(out) + ".meta.json").read_text())
            self.assertIsInstance(meta["seed"], int)
            self.assertNotIn(str(meta["seed"]), text)  # the seed is in the sidecar, not on the screen
            if os.name == "posix":
                self.assertEqual(out.stat().st_mode & 0o777, 0o600)
            with redirect_stdout(io.StringIO()):
                self.assertEqual(rz.main(["make", "--spec", str(spec), "--out", str(out)]), 2)  # no overwrite

    def test_doe_make_and_demo(self):
        with tempfile.TemporaryDirectory() as d:
            spec = pathlib.Path(d, "s.json")
            spec.write_text(json.dumps({"kind": "fractional_factorial", "factors": {n: [0, 1] for n in "ABCD"},
                                        "generator": "a b c abc"}))
            out = pathlib.Path(d, "runs.csv")
            buf = io.StringIO()
            with redirect_stdout(buf):
                self.assertEqual(dd.main(["make", "--spec", str(spec), "--out", str(out)]), 0)
            self.assertNotIn("run_order", buf.getvalue())
            bad = pathlib.Path(d, "bad.json")
            bad.write_text(json.dumps({"kind": "fractional_factorial", "factors": {n: [0, 1] for n in "ABCD"},
                                       "generator": "a b c __import__"}))
            with redirect_stdout(io.StringIO()):
                self.assertEqual(dd.main(["make", "--spec", str(bad), "--out", str(pathlib.Path(d, "x.csv"))]), 2)
            buf = io.StringIO()
            with redirect_stdout(buf):
                self.assertEqual(dd.main(["demo"]), 0)
                self.assertEqual(rz.main(["demo"]), 0)
            self.assertNotIn("run_order", buf.getvalue())


if __name__ == "__main__":
    unittest.main(verbosity=1)

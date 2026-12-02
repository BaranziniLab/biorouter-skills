"""Tests on invented data. Run: python3 -I scripts/test_synthetic_pilot.py"""
import json, os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import synthetic_pilot as sp

SPEC = {"persona_id": "nurse-a", "stage": "interview",
        "turns": [{"speaker": "Interviewer", "text": "Tell me about a usual shift."},
                  {"speaker": "P01", "text": "Honestly the paperwork eats the time I would spend with people."}],
        "ground_truth": [{"segment": 2, "code": "workload"}]}


class T(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.old = os.getcwd()
        os.chdir(self.tmp)
        json.dump(SPEC, open("spec.json", "w"))

    def tearDown(self):
        os.chdir(self.old)

    def run_cli(self, *a):
        return sp.main(list(a))

    def test_scaffold_and_check(self):
        self.assertEqual(self.run_cli("scaffold", "--spec", "spec.json", "--out-dir", "synthetic"), 0)
        names = os.listdir("synthetic")
        self.assertEqual(len(names), 4)
        self.assertTrue(all(n.startswith("SYNTH_") for n in names))
        md = [n for n in names if n.endswith(".md")][0]
        text = open(os.path.join("synthetic", md)).read()
        self.assertTrue(text.startswith("# SYNTHETIC"))
        self.assertIn("SYN-", text)
        self.assertEqual(self.run_cli("check", "--dir", "synthetic"), 0)

    def test_tamper_detected(self):
        self.run_cli("scaffold", "--spec", "spec.json", "--out-dir", "synthetic")
        md = [n for n in os.listdir("synthetic") if n.endswith(".md")][0]
        with open(os.path.join("synthetic", md), "a") as fh:
            fh.write("extra\n")
        self.assertEqual(self.run_cli("check", "--dir", "synthetic"), 1)

    def test_refuses_unscaffolded_folder(self):
        os.makedirs("real")
        open("real/transcript.md", "w").write("hello")
        self.assertEqual(self.run_cli("check", "--dir", "real"), 2)

    def test_bad_persona(self):
        for bad in ("../x", "Jane Doe", "a" * 33, ""):
            s = dict(SPEC, persona_id=bad)
            json.dump(s, open("bad.json", "w"))
            self.assertEqual(self.run_cli("scaffold", "--spec", "bad.json", "--out-dir", "synthetic"), 2)

    def test_identifier_screen(self):
        s = json.loads(json.dumps(SPEC))
        s["turns"][1]["text"] = "Call me on 415-555-0123 or write jane@example.org"
        json.dump(s, open("bad.json", "w"))
        self.assertEqual(self.run_cli("scaffold", "--spec", "bad.json", "--out-dir", "synthetic"), 2)

    def test_out_dir_confined(self):
        outside = tempfile.mkdtemp()
        self.assertEqual(self.run_cli("scaffold", "--spec", "spec.json", "--out-dir", outside), 2)
        self.assertEqual(self.run_cli("scaffold", "--spec", "spec.json", "--out-dir", "."), 2)

    def test_spec_not_inside_out(self):
        os.makedirs("synthetic")
        json.dump(SPEC, open("synthetic/spec.json", "w"))
        self.assertEqual(self.run_cli("scaffold", "--spec", "synthetic/spec.json", "--out-dir", "synthetic"), 2)

    def test_no_silent_overwrite(self):
        self.run_cli("scaffold", "--spec", "spec.json", "--out-dir", "synthetic")
        # a new run id means new names; force the same name by patching the token
        run = sp.secrets.token_hex
        sp.secrets.token_hex = lambda n: "abcdef"
        try:
            self.assertEqual(self.run_cli("scaffold", "--spec", "spec.json", "--out-dir", "synthetic2"), 0)
            self.assertEqual(self.run_cli("scaffold", "--spec", "spec.json", "--out-dir", "synthetic2"), 2)
            self.assertEqual(self.run_cli("scaffold", "--spec", "spec.json", "--out-dir", "synthetic2", "--force"), 0)
        finally:
            sp.secrets.token_hex = run

    def test_ground_truth_range(self):
        s = dict(SPEC, ground_truth=[{"segment": 9, "code": "x"}])
        json.dump(s, open("bad.json", "w"))
        self.assertEqual(self.run_cli("scaffold", "--spec", "bad.json", "--out-dir", "synthetic"), 2)

    def test_wpm_bounds(self):
        self.assertEqual(self.run_cli("scaffold", "--spec", "spec.json", "--out-dir", "synthetic", "--wpm", "100000"), 2)


if __name__ == "__main__":
    unittest.main()

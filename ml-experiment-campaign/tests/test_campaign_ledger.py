import json
import os
import shutil
import tempfile
import unittest

from helpers import EXAMPLES, load, run

ledger = load("campaign_ledger")


class Ledger(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.dir, "results"))
        with open(os.path.join(self.dir, "results", "R1.json"), "w") as fh:
            json.dump({"metric": "auroc", "value": 0.8}, fh)
        with open(os.path.join(self.dir, "cfg.json"), "w") as fh:
            json.dump({"lr": 0.1}, fh)
        self.path = os.path.join(self.dir, "runs.jsonl")

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def add(self, **over):
        a = dict(id="R1", milestone="M2", block="B1", system="method", seed="0", config="cfg.json",
                 commit="abc1234", env_key="env-1", command="python train.py --seed 0",
                 result="results/R1.json", verdict="positive", eval_type="real_gt")
        a.update(over)
        args = ["add", self.path]
        for k, v in a.items():
            if v is not None:
                args += ["--" + k.replace("_", "-"), v]
        return run("campaign_ledger.py", *args)

    def test_add_validate_summary(self):
        r = self.add()
        self.assertEqual(r.returncode, 0, r.stderr)
        v = run("campaign_ledger.py", "validate", self.path)
        self.assertEqual(v.returncode, 0, v.stdout)
        self.assertEqual(json.loads(v.stdout)["runs"], 1)
        s = json.loads(run("campaign_ledger.py", "summary", self.path).stdout)
        self.assertEqual(s["systems"]["method"]["seeds"], [0])
        mode = os.stat(self.path).st_mode & 0o777
        self.assertEqual(mode, 0o600)

    def test_same_record_twice_is_a_no_op_and_different_one_is_refused(self):
        self.assertEqual(self.add().returncode, 0)
        again = self.add()
        self.assertEqual(again.returncode, 0)
        self.assertIn("already recorded", again.stdout)
        with open(self.path) as fh:
            self.assertEqual(len(fh.readlines()), 1)
        other = self.add(system="other")
        self.assertEqual(other.returncode, 2)
        self.assertIn("different content", other.stderr)

    def test_changed_result_file_is_found(self):
        self.add()
        with open(os.path.join(self.dir, "results", "R1.json"), "w") as fh:
            json.dump({"metric": "auroc", "value": 0.99}, fh)
        v = run("campaign_ledger.py", "validate", self.path)
        self.assertEqual(v.returncode, 1)
        self.assertIn("has changed", v.stdout)

    def test_missing_result_file_is_found(self):
        self.add()
        os.remove(os.path.join(self.dir, "results", "R1.json"))
        v = run("campaign_ledger.py", "validate", self.path)
        self.assertEqual(v.returncode, 1)
        self.assertIn("missing", v.stdout)

    def test_a_failure_is_not_a_number(self):
        r = self.add(verdict="failed", error="out of memory")
        self.assertEqual(r.returncode, 2)
        self.assertIn("must not carry a result", r.stderr)
        r = self.add(verdict="failed", result=None, error=None)
        self.assertEqual(r.returncode, 2)
        self.assertIn("needs error", r.stderr)
        r = self.add(verdict="failed", result=None, error="out of memory")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_result_required_unless_failed(self):
        r = self.add(result=None)
        self.assertEqual(r.returncode, 2)

    def test_bad_verdict_and_eval_type(self):
        self.assertEqual(self.add(verdict="great").returncode, 2)
        self.assertEqual(self.add(eval_type="gold").returncode, 2)

    def test_paths_must_stay_inside_the_folder(self):
        self.assertEqual(self.add(result="../outside.json").returncode, 2)
        self.assertEqual(self.add(config="/etc/hosts").returncode, 2)

    def test_unsafe_commands_are_refused(self):
        unsafe = [
            "ssh -o StrictHostKeyChecking=no host ls",
            "git add -A && git push",
            "git add . && git commit",
            "python train.py --api-key abcdef",
            "python train.py --token=abcdef",
            "python train.py --password hunter2",
            "OPENAI_API_KEY=abc123 python train.py",
            "curl -H x sk-abcdefghijklmnopqrstuvwx",
            "python train.py hf_abcdefghijklmnopqrstuv",
        ]
        for cmd in unsafe:
            with self.assertRaises(ledger.Invalid, msg=cmd):
                ledger.check_command(cmd)

    def test_ordinary_commands_are_allowed(self):
        fine = [
            "python train.py --max-token 512 --seed 3",
            "python train.py --api-key-file keys.txt",
            "HF_TOKEN=$HF_TOKEN python train.py",
            "python train.py --token-limit 4",
            "git add results/R1.json",
            "TOKENIZERS_PARALLELISM=false python train.py",
        ]
        for cmd in fine:
            ledger.check_command(cmd)

    def test_duplicate_ids_found_by_validate(self):
        self.add()
        with open(self.path) as fh:
            line = fh.read()
        with open(self.path, "a") as fh:
            fh.write(line)
        v = run("campaign_ledger.py", "validate", self.path)
        self.assertEqual(v.returncode, 1)
        self.assertIn("duplicate id", v.stdout)

    def test_example_ledger_validates(self):
        v = run("campaign_ledger.py", "validate", os.path.join(EXAMPLES, "runs.jsonl"))
        self.assertEqual(v.returncode, 0, v.stdout)
        self.assertEqual(json.loads(v.stdout)["runs"], 6)

    def test_garbage_ledger(self):
        with open(self.path, "w") as fh:
            fh.write("not json\n")
        self.assertEqual(run("campaign_ledger.py", "validate", self.path).returncode, 2)


if __name__ == "__main__":
    unittest.main()

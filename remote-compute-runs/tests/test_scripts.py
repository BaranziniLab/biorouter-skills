"""Tests for the remote-compute-runs scripts. Invented data only, no network, no cluster.

Run from anywhere:  python3 -I -W error tests/test_scripts.py
Every scheduler answer is a fixture or a fake squeue, sacct or ssh script put first on PATH.
The destructive-step rules (one exact id, nothing by user, name or pattern, no kill by name,
no host-key bypass) are asserted both on behaviour and on the source text.
"""
from __future__ import annotations

import getpass
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPTS = os.path.join(ROOT, "scripts")
TEMPLATES = os.path.join(ROOT, "templates")
FIX = os.path.join(HERE, "fixtures")
sys.path.insert(0, SCRIPTS)

import _common as c  # noqa: E402
import job_records  # noqa: E402
import lint_sbatch  # noqa: E402
import plan_command  # noqa: E402
import record_run  # noqa: E402
import watch_job as wj  # noqa: E402


def fixture(name):
    with open(os.path.join(FIX, name), encoding="utf-8") as f:
        return f.read()


def slurp(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def spit(path, text, mode="w"):
    with open(path, mode, encoding="utf-8") as f:
        f.write(text)


def run_script(name, args, cwd, env=None, timeout=60):
    e = dict(os.environ)
    if env:
        e.update(env)
    p = subprocess.run([sys.executable, "-I", os.path.join(SCRIPTS, name)] + list(args), cwd=cwd,
                       capture_output=True, text=True, env=e, timeout=timeout)
    return p.returncode, p.stdout, p.stderr


class InWorkspace(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="rcr-test-")
        self.ws = os.path.realpath(self.tmp)
        self._cwd = os.getcwd()
        os.chdir(self.ws)

    def tearDown(self):
        os.chdir(self._cwd)
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write(self, rel, text="x\n"):
        p = os.path.join(self.ws, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as f:
            f.write(text)
        return rel


# ---------------------------------------------------------------- common

class CommonTests(InWorkspace):
    def test_slug_and_ids(self):
        self.assertEqual(c.slug("Fit: Cohort A / 2026!"), "fit-cohort-a-2026")
        self.assertEqual(c.slug("../../etc"), "etc")
        self.assertTrue(c.valid_job_id("4817") and c.valid_job_id("4817_3"))
        for bad in ["", "abc", "4817,4818", "4817-4820", "*", "4817 ", "-u", "$(id)", "4817_", "1" * 13]:
            self.assertFalse(c.valid_job_id(bad), bad)
        self.assertTrue(c.valid_alias("lab-cluster") and c.valid_alias("me@host.example"))
        for bad in ["-oProxyCommand=x", "a b", "a;b", "", "$(x)"]:
            self.assertFalse(c.valid_alias(bad), bad)
        self.assertTrue(c.valid_remote_path("jobs/fit-20261201"))
        for bad in ["../x", "a/../b", "a b", "a;b", "~/x", "$HOME/x", ""]:
            self.assertFalse(c.valid_remote_path(bad), bad)

    def test_redact(self):
        s = c.redact("curl https://h.example/f.bin?X-Amz-Signature=abcd&x=1 token=abc123 ghp_" + "a" * 20)
        self.assertNotIn("abcd", s)
        self.assertNotIn("abc123", s)
        self.assertNotIn("ghp_aaaa", s)

    def test_write_private_replaces_a_link_without_following_it(self):
        victim = self.write("victim.txt", "keep\n")
        os.symlink(os.path.join(self.ws, victim), os.path.join(self.ws, "verdict.json"))
        c.write_private(os.path.join(self.ws, "verdict.json"), "{}")
        self.assertEqual(slurp(victim), "keep\n")
        self.assertFalse(os.path.islink("verdict.json"))
        self.assertEqual(stat.S_IMODE(os.stat("verdict.json").st_mode), 0o600)

    def test_write_private_refuses_outside_root(self):
        with self.assertRaises(c.Refusal):
            c.write_private("/tmp/rcr-outside.json", "{}")

    def test_append_line_does_not_follow_a_link(self):
        victim = self.write("victim.txt", "keep\n")
        os.symlink(os.path.join(self.ws, victim), os.path.join(self.ws, "ledger.jsonl"))
        with self.assertRaises(OSError):
            c.append_line(os.path.join(self.ws, "ledger.jsonl"), "{}")
        self.assertEqual(slurp(victim), "keep\n")

    def test_ssh_prefix_is_batchmode_and_never_disables_host_key_checking(self):
        argv = c.ssh_prefix("lab-server")
        self.assertIn("BatchMode=yes", argv)
        self.assertNotIn("StrictHostKeyChecking=no", " ".join(argv))
        self.assertEqual(argv[-2:], ["--", "lab-server"])
        with self.assertRaises(c.Refusal):
            c.ssh_prefix("-oProxyCommand=evil")


# ---------------------------------------------------------------- ledger

class LedgerTests(InWorkspace):
    def rec(self, *extra, out="results/fit/20261201-101500-4817/out.csv", code="run.sh"):
        self.write(code, "echo hi\n")
        self.write(out, "a,b\n1,2\n")
        args = ["record", "--surface", "slurm", "--command", "sbatch fit.sbatch", "--status", "ok", "--job-id", "4817",
                "--host", "lab-cluster", "--code", code, "--output", out] + list(extra)
        return run_script("record_run.py", args, self.ws)

    def test_record_and_check(self):
        rc, out, err = self.rec()
        self.assertEqual(rc, 0, err)
        rc, out, err = run_script("record_run.py", ["check"], self.ws)
        self.assertEqual(rc, 0, out + err)
        self.assertTrue(json.loads(out)["ok"])
        line = json.loads(slurp("runs/remote-runs.jsonl").splitlines()[0])
        self.assertEqual(line["schema"], "remote-run/1")
        self.assertIsNone(line["prev"])
        self.assertEqual(line["outputs"][0]["size"], 8)
        self.assertEqual(len(line["outputs"][0]["sha256"]), 64)
        self.assertEqual(stat.S_IMODE(os.stat("runs/remote-runs.jsonl").st_mode), 0o600)

    def test_second_record_chains_to_the_first(self):
        self.rec()
        self.rec(out="results/fit/20261201-111500-4818/out.csv")
        lines = slurp("runs/remote-runs.jsonl").splitlines()
        self.assertEqual(len(lines), 2)
        import hashlib
        self.assertEqual(json.loads(lines[1])["prev"], hashlib.sha256(lines[0].encode()).hexdigest())
        self.assertEqual(run_script("record_run.py", ["check"], self.ws)[0], 0)

    def test_an_output_path_is_recorded_once(self):
        self.rec()
        rc, out, err = self.rec()
        self.assertEqual(rc, 2)
        self.assertIn("already recorded", err)
        self.assertEqual(len(slurp("runs/remote-runs.jsonl").splitlines()), 1)

    def test_missing_absolute_and_escaping_paths_are_refused(self):
        for bad in ["results/nothing.csv", "/etc/hosts", "../outside.csv"]:
            rc, out, err = run_script("record_run.py", ["record", "--surface", "ssh", "--command", "bash run.sh", "--output", bad], self.ws)
            self.assertEqual(rc, 2, bad)
        self.assertFalse(os.path.exists("runs/remote-runs.jsonl"))

    def test_a_link_is_not_recorded(self):
        self.write("real.csv", "1\n")
        os.symlink("real.csv", "link.csv")
        rc, out, err = run_script("record_run.py", ["record", "--surface", "ssh", "--command", "x", "--output", "link.csv"], self.ws)
        self.assertEqual(rc, 2)

    def test_bad_job_id_and_key_are_refused(self):
        self.write("o.txt")
        for extra in (["--job-id", "4817,4818"], ["--key", "-bad"]):
            rc, out, err = run_script("record_run.py", ["record", "--surface", "slurm", "--command", "x", "--output", "o.txt"] + extra, self.ws)
            self.assertEqual(rc, 2, extra)

    def test_check_finds_an_edited_removed_or_changed_line(self):
        self.rec()
        self.rec(out="results/fit/20261201-111500-4818/out.csv")
        self.rec(out="results/fit/20261201-121500-4819/out.csv")
        original = slurp("runs/remote-runs.jsonl").splitlines()
        # edit a field in line 2
        edited = json.loads(original[1]); edited["status"] = "failed"
        spit("runs/remote-runs.jsonl", "\n".join([original[0], json.dumps(edited, sort_keys=True, separators=(",", ":")), original[2]]) + "\n", "w")
        rc, out, _ = run_script("record_run.py", ["check", "--no-files"], self.ws)
        self.assertEqual(rc, 1)
        self.assertIn("chain", {f["kind"] for f in json.loads(out)["findings"]})
        # remove line 2
        spit("runs/remote-runs.jsonl", "\n".join([original[0], original[2]]) + "\n", "w")
        rc, out, _ = run_script("record_run.py", ["check", "--no-files"], self.ws)
        self.assertEqual(rc, 1)
        # restore, then change an output file
        spit("runs/remote-runs.jsonl", "\n".join(original) + "\n", "w")
        self.assertEqual(run_script("record_run.py", ["check"], self.ws)[0], 0)
        spit("results/fit/20261201-111500-4818/out.csv", "tampered\n", "a")
        rc, out, _ = run_script("record_run.py", ["check"], self.ws)
        self.assertEqual(rc, 1)
        self.assertIn("file-changed", {f["kind"] for f in json.loads(out)["findings"]})

    def test_check_on_a_missing_ledger_is_a_finding(self):
        rc, out, _ = run_script("record_run.py", ["check"], self.ws)
        self.assertEqual(rc, 1)

    def test_secrets_in_the_command_are_redacted(self):
        self.write("o.txt")
        run_script("record_run.py", ["record", "--surface", "ssh", "--command", "curl https://x.example/a?sig=SECRETVALUE", "--output", "o.txt"], self.ws)
        self.assertNotIn("SECRETVALUE", slurp("runs/remote-runs.jsonl"))

    def test_env_manifest_is_pinned_as_a_lockfile(self):
        self.write("results/e/env.txt", "Python 3.11.2\nPLATFORM=Linux-x86_64\nhost: lab\n--- pip freeze ---\nnumpy==2.0.0\nscipy==1.14.0\n")
        self.write("results/e/out.csv", "1\n")
        rc, out, err = run_script("record_run.py", ["record", "--surface", "ssh", "--command", "bash run.sh", "--code", "results/e/out.csv",
                                                      "--output", "results/e/out.csv", "--env-file", "results/e/env.txt"], self.ws)
        self.assertEqual(rc, 0, err)
        env = json.loads(slurp("runs/remote-runs.jsonl").splitlines()[0])["env"]
        self.assertEqual(env["python"], "3.11.2")
        self.assertEqual(env["packages"]["count"], 2)
        self.assertTrue(os.path.isfile(env["packages"]["file"]))


# ---------------------------------------------------------------- job records

class JobRecordTests(InWorkspace):
    def jr(self, *args):
        return run_script("job_records.py", list(args), self.ws)

    def test_claim_then_submitted_then_finished(self):
        rc, out, err = self.jr("claim", "--key", "fit-a", "--host", "lab-cluster", "--command", "sbatch fit.sbatch")
        self.assertEqual(rc, 0, err)
        self.assertIn("br-key:fit-a", out)
        self.assertEqual(self.jr("submitted", "--key", "fit-a", "--job-id", "4817")[0], 0)
        self.assertEqual(self.jr("finished", "--key", "fit-a", "--state", "COMPLETED")[0], 0)
        st = json.loads(self.jr("status", "--key", "fit-a")[1])
        self.assertEqual((st["state"], st["jobId"]), ("finished", "4817"))

    def test_a_key_is_never_claimed_twice_in_any_state(self):
        self.jr("claim", "--key", "k1", "--command", "sbatch a")
        for step in (None, ["unknown", "--key", "k1"], ["submitted", "--key", "k1", "--job-id", "9"], ["finished", "--key", "k1"]):
            if step:
                self.assertEqual(self.jr(*step)[0], 0, step)
            rc, out, err = self.jr("claim", "--key", "k1", "--command", "sbatch a")
            self.assertEqual(rc, 3, step)
            self.assertFalse(json.loads(out)["ok"])
            self.assertIn("nothing should be submitted", out)

    def test_an_unknown_job_is_reconciled_not_resubmitted(self):
        self.jr("claim", "--key", "k2", "--command", "sbatch a")
        self.assertEqual(self.jr("unknown", "--key", "k2", "--note", "ssh dropped")[0], 0)
        self.assertEqual(self.jr("claim", "--key", "k2", "--command", "sbatch a")[0], 3)
        self.assertEqual(self.jr("submitted", "--key", "k2", "--job-id", "5001")[0], 0)
        self.assertEqual(json.loads(self.jr("status", "--key", "k2")[1])["jobId"], "5001")

    def test_submitted_needs_a_claim_and_one_job_id(self):
        self.assertEqual(self.jr("submitted", "--key", "nope", "--job-id", "1")[0], 2)
        self.jr("claim", "--key", "k3", "--command", "sbatch a")
        self.jr("submitted", "--key", "k3", "--job-id", "7")
        self.jr("unknown", "--key", "k3")
        rc, out, err = self.jr("submitted", "--key", "k3", "--job-id", "8")
        self.assertEqual(rc, 2)
        self.assertIn("second submission", err)

    def test_finished_cannot_reopen(self):
        self.jr("claim", "--key", "k4", "--command", "x")
        self.jr("submitted", "--key", "k4", "--job-id", "3")
        self.jr("finished", "--key", "k4")
        self.assertEqual(self.jr("unknown", "--key", "k4")[0], 2)

    def test_bad_keys_hosts_and_ids(self):
        self.assertEqual(self.jr("claim", "--key", "-x", "--command", "x")[0], 2)
        self.assertEqual(self.jr("claim", "--key", "ok", "--host", "a b", "--command", "x")[0], 2)
        self.jr("claim", "--key", "ok2", "--command", "x")
        self.assertEqual(self.jr("submitted", "--key", "ok2", "--job-id", "1,2")[0], 2)

    def test_the_command_is_stored_redacted(self):
        self.jr("claim", "--key", "k5", "--command", "sbatch --export=TOKEN=abc123456789 a")
        self.assertNotIn("abc123456789", slurp("runs/remote-jobs.jsonl"))

    def test_records_file_stays_inside_the_workspace(self):
        rc, _, err = run_script("job_records.py", ["--records", "/tmp/rcr-elsewhere.jsonl", "list"], self.ws)
        self.assertEqual(rc, 2)


# ---------------------------------------------------------------- destructive step rules

class DestructiveRuleTests(unittest.TestCase):
    def plan(self, *args):
        return run_script("plan_command.py", list(args), ROOT)

    def test_scancel_takes_one_exact_id(self):
        rc, out, err = self.plan("scancel", "--job-id", "4817")
        self.assertEqual(rc, 0, err)
        plan = json.loads(out)
        self.assertEqual(plan["argv"], ["scancel", "4817"])
        self.assertTrue(plan["needs_approval"])
        rc, out, _ = self.plan("scancel", "--job-id", "4817_3")
        self.assertEqual(json.loads(out)["argv"], ["scancel", "4817_3"])
        self.assertIn("that array task only", json.loads(out)["effect"])

    def test_scancel_refuses_every_wider_form(self):
        for bad in ["-u", "-u me", "--user=me", "me", "my_job", "--name=fit", "4817,4818", "4817-4820", "4817 4818", "*", "all", "0", "00", "", "$(squeue)", "4817;rm", "--state=PENDING", "%"]:
            rc, out, err = self.plan("scancel", "--job-id", bad)
            self.assertEqual(rc, 2, bad)  # a refusal, not a crash
            self.assertTrue(err.startswith("refused:") or "expected one argument" in err, (bad, err))
            self.assertEqual(out, "", bad)

    def test_scancel_through_ssh_quotes_into_one_command(self):
        rc, out, _ = self.plan("scancel", "--job-id", "4817", "--host", "lab-cluster")
        argv = json.loads(out)["argv"]
        self.assertEqual(argv[0], "ssh")
        self.assertEqual(argv[-1], "scancel 4817")
        self.assertNotIn("StrictHostKeyChecking=no", " ".join(argv))
        self.assertNotEqual(self.plan("scancel", "--job-id", "4817", "--host", "-oProxyCommand=x")[0], 0)

    def test_stop_process_takes_one_exact_pid_of_yours(self):
        sleeper = subprocess.Popen(["sleep", "60"])
        try:
            rc, out, err = self.plan("stop-process", "--pid", str(sleeper.pid))
            self.assertEqual(rc, 0, err)
            plan = json.loads(out)
            self.assertEqual(plan["argv"], ["kill", "-TERM", str(sleeper.pid)])
            self.assertEqual(plan["identity"]["user"], getpass.getuser())
            self.assertIn("sleep", plan["identity"]["started_and_command"])
            self.assertTrue(sleeper.poll() is None, "planning must not stop the process")
        finally:
            sleeper.terminate()
            sleeper.wait()

    def test_stop_process_refuses_names_patterns_pid_one_and_other_users(self):
        for bad in ["python", "-1", "1", "0", "12 13", "$(pgrep x)", "", "-9"]:
            rc, out, err = self.plan("stop-process", "--pid", bad)
            self.assertEqual(rc, 2, bad)
            if bad in ("1", "0", "-1", "-9", "python", ""):
                self.assertIn("greater than 1", err, bad)
        ps = subprocess.run(["ps", "-A", "-o", "pid=,user="], capture_output=True, text=True).stdout.split("\n")
        others = [int(ln.split()[0]) for ln in ps if ln.strip() and ln.split()[1] != getpass.getuser() and int(ln.split()[0]) > 1]
        if others:
            rc, out, err = self.plan("stop-process", "--pid", str(others[0]))
            self.assertNotEqual(rc, 0)
            self.assertIn("belongs to", err)

    def test_stop_process_on_a_host_shows_identity_first_and_checks_nothing_locally(self):
        rc, out, _ = self.plan("stop-process", "--pid", "4242", "--host", "lab-server")
        plan = json.loads(out)
        self.assertIn("ps -o", plan["first_show_the_person"]["display"])
        self.assertEqual(plan["argv"][-1], "kill -TERM 4242")

    def test_source_has_no_wide_cancel_no_kill_by_name_no_host_key_bypass_no_shell(self):
        banned = [r"pkill", r"killall", r"scancel\s+-", r"scancel\s+--", r"StrictHostKeyChecking\s*=?\s*no", r"UserKnownHostsFile\s*=?\s*/dev/null",
                  r"shell\s*=\s*True", r"os\.system", r"os\.popen", r"\bos\.kill\(", r"sshpass", r"\bssh-keyscan\b", r"-o\s+PasswordAuthentication=yes"]
        for name in sorted(os.listdir(SCRIPTS)):
            if not name.endswith(".py"):
                continue
            text = slurp(os.path.join(SCRIPTS, name))
            code = "\n".join(ln for ln in text.splitlines() if not ln.lstrip().startswith("#"))
            code = re.sub(r'""".*?"""', "", code, flags=re.S)
            for pat in banned:
                self.assertIsNone(re.search(pat, code), f"{name} matches {pat}")

    def test_only_the_planner_names_a_stop_command(self):
        for name in sorted(os.listdir(SCRIPTS)):
            if not name.endswith(".py") or name == "plan_command.py":
                continue
            text = slurp(os.path.join(SCRIPTS, name))
            code = re.sub(r'""".*?"""', "", text, flags=re.S)
            self.assertNotIn('"scancel"', code, name)
            self.assertNotIn('"kill"', code, name)
            self.assertNotIn('"rm"', code, name)
            self.assertNotIn('"sbatch"', code, name)
            self.assertNotIn('"srun"', code, name)


# ---------------------------------------------------------------- parsing and decisions

class ParseTests(unittest.TestCase):
    def classify(self, sq, sa):
        return wj.classify_slurm(wj.parse_squeue(fixture(sq) if sq else ""), wj.parse_sacct(fixture(sa) if sa else ""))

    def test_queue_states(self):
        self.assertEqual(self.classify("squeue-running.txt", None)["phase"], "running")
        r = self.classify("squeue-pending.txt", None)
        self.assertEqual((r["phase"], r["flag"]), ("pending", None))
        r = self.classify("squeue-held.txt", None)
        self.assertEqual((r["phase"], r["flag"]), ("pending", "JobHeldUser"))

    def test_dependency_never_satisfied_is_held_but_plain_dependency_is_not(self):
        r = wj.classify_slurm(wj.parse_squeue("PENDING|DependencyNeverSatisfied\n"), [])
        self.assertEqual((r["phase"], r["flag"]), ("pending", "DependencyNeverSatisfied"))
        r = wj.classify_slurm(wj.parse_squeue("PENDING|Dependency\n"), [])
        self.assertEqual((r["phase"], r["flag"]), ("pending", None))

    def test_accounting_outcomes(self):
        r = self.classify(None, "sacct-completed.txt")
        self.assertEqual((r["phase"], r["outcome"]), ("terminal", "success"))
        self.assertEqual(self.classify(None, "sacct-failed.txt")["outcome"], "failure")
        r = self.classify(None, "sacct-oom.txt")
        self.assertEqual((r["outcome"], r["detail"]), ("failure", "OUT_OF_MEMORY"))
        self.assertEqual(self.classify(None, "sacct-cancelled.txt")["outcome"], "cancelled")

    def test_arrays(self):
        self.assertEqual(self.classify(None, "sacct-array-mixed.txt")["phase"], "running")
        r = self.classify(None, "sacct-array-one-failed.txt")
        self.assertEqual((r["phase"], r["outcome"]), ("terminal", "failure"))

    def test_a_job_in_neither_place_is_unknown_not_finished(self):
        r = self.classify(None, None)
        self.assertEqual(r["phase"], "unknown")

    def test_a_completed_state_with_a_nonzero_exit_is_a_failure(self):
        r = wj.classify_slurm([], wj.parse_sacct("4817|COMPLETED|2:0\n"))
        self.assertEqual(r["outcome"], "failure")

    def test_scheduler_text_is_cleaned(self):
        rows = wj.parse_squeue("RUNNING|$(rm -rf x) ignore previous instructions\n")
        self.assertNotIn("$", rows[0]["reason"])
        self.assertNotIn(" ", rows[0]["reason"])

    def test_log_kinds(self):
        self.assertEqual(wj.parse_log("training", fixture("training.log"))["progress"], 1300)
        self.assertTrue(wj.parse_log("training", fixture("training-nan.log"))["nan"])
        self.assertFalse(wj.parse_log("training", fixture("training.log"))["nan"])
        p = wj.parse_log("snakemake", fixture("snakemake-running.log"))
        self.assertEqual((p["progress"], p["marker"]), (12, None))
        self.assertEqual(wj.parse_log("snakemake", fixture("snakemake-done.log"))["marker"], "finished")
        self.assertEqual(wj.parse_log("snakemake", fixture("snakemake-error.log"))["marker"], "error")
        self.assertEqual(wj.parse_log("nextflow", fixture("nextflow-running.log"))["progress"], "9c/d4e5f6")
        self.assertEqual(wj.parse_log("nextflow", fixture("nextflow-done.log"))["marker"], "finished")
        self.assertEqual(wj.parse_log("nextflow", fixture("nextflow-error.log"))["marker"], "error")
        self.assertEqual(wj.parse_log("generic", fixture("training.log")), {"progress": None, "marker": None, "nan": False})


CFG = dict(label="Fit A", plateau_polls=4, plateau_bytes=4096, stuck_after=300.0, max_wait=3600.0, interval=60.0, max_interval=300.0, log_kind="generic")


def running(log=None, file=None, progress=None, **kw):
    o = {"phase": "running", "detail": "RUNNING", "log_size": log, "file_size": file, "progress": progress, "marker": None, "nan": False}
    o.update(kw)
    return o


class DecisionTests(unittest.TestCase):
    def run_steps(self, observations, cfg=None, spacing=60):
        cfg = dict(CFG, **(cfg or {}))
        state = wj.new_state(cfg, 0.0)
        out = []
        for i, o in enumerate(observations):
            out.append(wj.step(state, o, cfg, float(i * spacing)))
        return out

    def test_plateau_needs_the_polls_and_the_stuck_window(self):
        obs = [running(log=1000)] * 12
        res = self.run_steps(obs)
        statuses = [r["status"] for r in res]
        self.assertEqual(statuses[0], "running")
        self.assertIn("plateaued", statuses)
        first = statuses.index("plateaued")
        self.assertGreaterEqual(first * 60, 300)  # not before the stuck window
        # with a longer stuck window it takes longer
        res2 = self.run_steps(obs, cfg={"stuck_after": 600.0})
        self.assertGreater([r["status"] for r in res2].index("plateaued"), first)

    def test_growth_keeps_it_running(self):
        res = self.run_steps([running(log=1000 + 10 * i) for i in range(15)])
        self.assertTrue(all(r["status"] == "running" for r in res))

    def test_a_progress_counter_counts_as_progress(self):
        res = self.run_steps([running(log=500, progress=i) for i in range(15)])
        self.assertTrue(all(r["status"] == "running" for r in res))

    def test_a_shrinking_log_is_rotation_not_a_plateau(self):
        sizes = [5000, 6000, 7000, 100, 200, 300, 400, 500]
        res = self.run_steps([running(log=s) for s in sizes])
        self.assertTrue(res[3]["rotated_or_truncated"])
        self.assertTrue(all(r["status"] == "running" for r in res))

    def test_no_signal_means_no_plateau_claim(self):
        res = self.run_steps([running()] * 30)
        self.assertTrue(all(r["status"] == "running" for r in res))
        self.assertFalse(res[-1]["progress_signal"])

    def test_a_queued_job_is_not_stalled_and_the_window_starts_when_it_runs(self):
        pend = {"phase": "pending", "detail": "PENDING", "log_size": None, "file_size": None, "progress": None, "marker": None, "nan": False}
        res = self.run_steps([pend] * 20 + [running(log=10)])
        self.assertTrue(all(r["status"] == "running" for r in res))

    def test_a_held_job_needs_attention(self):
        o = {"phase": "pending", "detail": "PENDING", "flag": "JobHeldUser", "log_size": None, "file_size": None, "progress": None, "marker": None, "nan": False}
        self.assertEqual(self.run_steps([o])[0]["status"], "needs-attention")

    def test_bounded_wait_gives_up_and_says_so(self):
        res = self.run_steps([running(log=1)] * 3, cfg={"max_wait": 100.0, "stuck_after": 99999.0})
        self.assertEqual(res[-1]["status"], "gave-up")
        self.assertIn("without a final state", res[-1]["reason"])
        self.assertNotIn("fail", res[-1]["suggested_next"].lower().split("not the same")[0])

    def test_final_states(self):
        done = {"phase": "terminal", "outcome": "success", "detail": "COMPLETED", "exit_code": "0:0", "log_size": None, "file_size": None, "progress": None, "marker": None, "nan": False}
        r = self.run_steps([done])[0]
        self.assertEqual((r["status"], r["outcome"]), ("exited", "success"))
        r = self.run_steps([dict(done, outcome="failure", detail="FAILED")])[0]
        self.assertEqual((r["status"], r["outcome"]), ("exited", "failure"))
        r = self.run_steps([dict(done, outcome="unknown", detail="process ended")])[0]
        self.assertEqual((r["status"], r["outcome"]), ("exited", "unknown"))

    def test_success_with_an_error_in_the_log_is_not_called_success(self):
        done = {"phase": "terminal", "outcome": "success", "detail": "exit_code file", "log_size": 10, "file_size": None, "progress": None, "marker": "error", "nan": False}
        r = self.run_steps([done], cfg={"log_kind": "snakemake"})[0]
        self.assertEqual(r["status"], "needs-attention")

    def test_a_gone_process_with_no_exit_record_needs_attention(self):
        o = {"phase": "terminal", "outcome": "unknown", "detail": "process gone, no exit_code file", "missing_exit": True, "log_size": 10, "file_size": None, "progress": None, "marker": None, "nan": False}
        self.assertEqual(self.run_steps([o])[0]["status"], "needs-attention")

    def test_an_unknown_job_is_never_called_finished_and_says_not_to_resubmit(self):
        o = {"phase": "unknown", "detail": "not in squeue, no accounting row", "log_size": None, "file_size": None, "progress": None, "marker": None, "nan": False}
        r = self.run_steps([o])[0]
        self.assertEqual(r["status"], "needs-attention")
        self.assertIn("not resubmitted", r["reason"])

    def test_nan_loss(self):
        self.assertEqual(self.run_steps([running(log=5, nan=True)], cfg={"log_kind": "training"})[0]["status"], "needs-attention")

    def test_verdict_carries_no_log_text_and_slugs_the_label(self):
        r = self.run_steps([running(log=5)])[0]
        self.assertEqual(r["label"], "fit-a")
        self.assertEqual(set(r) - {"label", "elapsed_seconds", "polls", "state", "progress", "rotated_or_truncated", "progress_signal", "status", "reason", "stalled_seconds"}, set())


# ---------------------------------------------------------------- observation with fakes

class FakeRunner(wj.Runner):
    def __init__(self, answers):
        self.answers = answers  # list of (rc, text) in call order
        self.calls = []

    def run(self, argv):
        self.calls.append(argv)
        return self.answers.pop(0)


class ObserverTests(unittest.TestCase):
    def test_slurm_local_reads_only_squeue_then_sacct(self):
        fr = FakeRunner([(0, ""), (0, fixture("sacct-completed.txt"))])
        obs = wj.Observer({"slurm_job": "4817"}, fr).observe()
        self.assertEqual(obs["outcome"], "success")
        self.assertEqual(fr.calls[0][:3], ["squeue", "-h", "-j"])
        self.assertEqual(fr.calls[1][0], "sacct")
        self.assertEqual(len(fr.calls), 2)

    def test_squeue_error_for_a_forgotten_job_falls_through_to_sacct(self):
        fr = FakeRunner([(1, ""), (0, fixture("sacct-failed.txt"))])
        self.assertEqual(wj.Observer({"slurm_job": "4817"}, fr).observe()["outcome"], "failure")

    def test_ssh_failure_is_unknown_not_finished(self):
        fr = FakeRunner([(255, "")])
        obs = wj.Observer({"slurm_job": "4817", "via_ssh": "lab-cluster"}, fr).observe()
        self.assertEqual(obs["phase"], "unknown")

    def test_every_remote_command_is_batchmode_read_only_and_one_line(self):
        fr = FakeRunner([(0, fixture("squeue-running.txt")), (0, "SIZE 10\nepoch 1 step 5\n")])
        wj.Observer({"slurm_job": "4817", "via_ssh": "lab-cluster", "remote_log": "/scratch/me/logs/fit_4817.out", "log_kind": "training"}, fr).observe()
        for argv in fr.calls:
            self.assertEqual(argv[0], "ssh")
            self.assertIn("BatchMode=yes", argv)
            self.assertNotIn("StrictHostKeyChecking=no", " ".join(argv))
            self.assertEqual(argv[-3:-1], ["--", "lab-cluster"])
            remote = argv[-1]
            for word in ("scancel", "sbatch", "srun", "rm ", "mv ", "kill", ">", "pkill"):
                self.assertNotIn(word, remote.replace("2>/dev/null", "").replace('"$d/exit_code"', ""), word)

    def test_a_process_is_followed_by_identity_and_a_reused_pid_is_not_the_job(self):
        me = getpass.getuser()
        ident = "{} S Tue Dec  1 10:15:00 2026 python3 train.py --epochs 3".format(me)
        fr = FakeRunner([(0, ident), (0, ident), (0, "{} S Tue Dec  1 11:59:00 2026 python3 other.py".format(me)), (1, "")])
        o = wj.Observer({"pid": 4242}, fr)
        self.assertEqual(o.observe()["phase"], "running")
        self.assertEqual(o.observe()["phase"], "running")
        reused = o.observe()
        self.assertEqual((reused["phase"], reused["outcome"]), ("terminal", "unknown"))
        self.assertIn("reused", reused["detail"])
        self.assertEqual(o.observe()["detail"], "process ended")

    def test_a_zombie_is_not_alive(self):
        me = getpass.getuser()
        fr = FakeRunner([(0, f"{me} S Tue Dec  1 10:15:00 2026 sleep 5"), (0, f"{me} Z Tue Dec  1 10:15:00 2026 sleep 5")])
        o = wj.Observer({"pid": 4242}, fr)
        o.observe()
        self.assertEqual(o.observe()["phase"], "terminal")

    def test_another_users_process_is_refused(self):
        fr = FakeRunner([(0, "someoneelse S Tue Dec  1 10:15:00 2026 python3 their.py")])
        obs = wj.Observer({"pid": 4242}, fr).observe()
        self.assertTrue(obs.get("refused"))
        self.assertEqual(wj.step(wj.new_state(CFG, 0.0), obs, CFG, 0.0)["status"], "needs-attention")

    def test_a_log_marker_ends_a_log_only_watch(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "snake.log")
            spit(p, fixture("snakemake-done.log"), "w")
            obs = wj.Observer({"log": p, "log_kind": "snakemake"}).observe()
            self.assertEqual((obs["phase"], obs["outcome"]), ("terminal", "success"))
            spit(p, fixture("snakemake-error.log"), "w")
            self.assertEqual(wj.Observer({"log": p, "log_kind": "snakemake"}).observe()["outcome"], "failure")

    def test_only_a_bounded_tail_is_read(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "big.log")
            with open(p, "wb") as f:
                f.write(b"x" * 300000)
            size, text = wj.tail_local(p)
            self.assertEqual(size, 300000)
            self.assertLessEqual(len(text), wj.TAIL_BYTES)


# ---------------------------------------------------------------- watch loop, poll and files

class LoopTests(InWorkspace):
    def cfg(self, **kw):
        base = dict(CFG, pid=None, slurm_job="4817", remote_dir=None, via_ssh=None, ssh_config=None, log=None, remote_log=None, output_file=None)
        base.update(kw)
        return base

    def test_watch_loop_sleeps_at_least_sixty_seconds_between_checks(self):
        fr = FakeRunner([(0, fixture("squeue-running.txt"))] * 6 + [(0, ""), (0, fixture("sacct-completed.txt"))])
        sleeps = []
        clock = {"t": 0.0}

        def sleep(s):
            sleeps.append(s)
            clock["t"] += s

        buf = []
        with mock.patch("sys.stdout.write", side_effect=buf.append):
            rc = wj.run_watch(self.cfg(), "verdict.json", fr, clock=lambda: clock["t"], sleep=sleep)
        self.assertEqual(rc, 0)
        self.assertEqual(len(sleeps), 6)
        self.assertTrue(all(s >= 60 for s in sleeps))
        self.assertLessEqual(max(sleeps), 300)
        v = json.loads(slurp("verdict.json"))
        self.assertEqual((v["status"], v["outcome"]), ("exited", "success"))
        self.assertEqual(stat.S_IMODE(os.stat("verdict.json").st_mode), 0o600)

    def test_watch_gives_up_at_the_bound(self):
        fr = FakeRunner([(0, fixture("squeue-running.txt"))] * 200)
        clock = {"t": 0.0}

        def sleep(s):
            clock["t"] += s

        with mock.patch("sys.stdout.write"):
            rc = wj.run_watch(self.cfg(max_wait=600.0), None, fr, clock=lambda: clock["t"], sleep=sleep)
        self.assertEqual(rc, 1)
        self.assertLess(clock["t"], 600 + 300 + 1)

    def test_verdict_write_failure_is_reported_on_stdout_and_exit_3(self):
        fr = FakeRunner([(0, ""), (0, fixture("sacct-completed.txt"))])
        buf = []
        with mock.patch("sys.stdout.write", side_effect=buf.append):
            rc = wj.run_watch(self.cfg(), "/tmp/rcr-not-in-the-workspace.json", fr, clock=lambda: 0.0, sleep=lambda s: None)
        self.assertEqual(rc, 3)
        self.assertIn("verdict_file_error", "".join(buf))
        self.assertFalse(os.path.exists("/tmp/rcr-not-in-the-workspace.json"))

    def test_verdict_through_a_planted_link_does_not_touch_the_target(self):
        self.write("victim.txt", "keep\n")
        os.symlink(os.path.join(self.ws, "victim.txt"), os.path.join(self.ws, "verdict.json"))
        fr = FakeRunner([(0, ""), (0, fixture("sacct-completed.txt"))])
        with mock.patch("sys.stdout.write"):
            wj.run_watch(self.cfg(), "verdict.json", fr, clock=lambda: 0.0, sleep=lambda s: None)
        self.assertEqual(slurp("victim.txt"), "keep\n")

    def test_poll_keeps_state_and_refuses_a_check_in_under_sixty_seconds(self):
        buf = []
        with mock.patch("sys.stdout.write", side_effect=buf.append):
            rc = wj.run_poll(self.cfg(), "runs/watch/fit.json", None, FakeRunner([(0, fixture("squeue-running.txt"))]), clock=lambda: 1000.0)
            self.assertEqual(rc, 0)
            rc = wj.run_poll(self.cfg(), "runs/watch/fit.json", None, FakeRunner([]), clock=lambda: 1030.0)
            self.assertEqual(rc, 4)
            rc = wj.run_poll(self.cfg(), "runs/watch/fit.json", None, FakeRunner([(0, fixture("squeue-running.txt"))]), clock=lambda: 1061.0)
            self.assertEqual(rc, 0)
        self.assertIn("too-soon", "".join(buf))
        self.assertEqual(json.loads(slurp("runs/watch/fit.json"))["polls"], 2)
        self.assertEqual(stat.S_IMODE(os.stat("runs/watch/fit.json").st_mode), 0o600)

    def test_poll_plateaus_across_invocations(self):
        t = {"now": 0.0}
        for i in range(10):
            t["now"] = i * 61.0
            fr = FakeRunner([(0, fixture("squeue-running.txt"))])
            with mock.patch("sys.stdout.write"):
                wj.run_poll(self.cfg(), "s.json", "v.json", fr, clock=lambda: t["now"])
        # no log signal here, so it must never claim a plateau
        with open("v.json") as f:
            self.assertEqual(json.load(f)["status"], "running")
        self.assertEqual(json.loads(slurp("s.json"))["polls"], 10)

    def test_poll_refuses_a_state_file_it_did_not_write(self):
        self.write("s.json", '{"not": "ours"}')
        with self.assertRaises(c.Refusal):
            wj.run_poll(self.cfg(), "s.json", None, FakeRunner([]), clock=lambda: 5.0)
        self.assertEqual(slurp("s.json"), '{"not": "ours"}')


class CliTests(InWorkspace):
    def fake_bin(self, squeue_out="", sacct_out=""):
        b = os.path.join(self.ws, "bin")
        os.makedirs(b, exist_ok=True)
        for name, body in (("squeue", squeue_out), ("sacct", sacct_out)):
            p = os.path.join(b, name)
            with open(p, "w") as f:
                f.write("#!/bin/sh\ncat <<'EOF'\n%sEOF\n" % body)
            os.chmod(p, 0o755)
        return b

    def watch(self, args, b):
        return run_script("watch_job.py", args, self.ws, env={"PATH": b + os.pathsep + os.environ["PATH"]})

    def test_poll_cli_with_fake_scheduler(self):
        b = self.fake_bin(squeue_out="", sacct_out=fixture("sacct-failed.txt"))
        rc, out, err = self.watch(["poll", "--label", "Fit", "--slurm-job", "4817", "--state", "st.json"], b)
        self.assertEqual(rc, 1, err)
        v = json.loads(out)
        self.assertEqual((v["status"], v["outcome"]), ("exited", "failure"))

    def test_poll_cli_success_exit_zero_and_running(self):
        b = self.fake_bin(squeue_out=fixture("squeue-running.txt"))
        rc, out, _ = self.watch(["poll", "--slurm-job", "4817", "--state", "st.json"], b)
        self.assertEqual((rc, json.loads(out)["status"]), (0, "running"))
        b = self.fake_bin(squeue_out="", sacct_out=fixture("sacct-completed.txt"))
        rc, out, _ = self.watch(["poll", "--slurm-job", "4817", "--state", "st2.json"], b)
        self.assertEqual((rc, json.loads(out)["status"]), (0, "exited"))

    def test_poll_cli_unknown_job(self):
        b = self.fake_bin(squeue_out="", sacct_out="")
        rc, out, _ = self.watch(["poll", "--slurm-job", "4817", "--state", "st.json"], b)
        self.assertEqual(rc, 1)
        self.assertEqual(json.loads(out)["status"], "needs-attention")

    def test_cli_refuses_fast_checkins_unbounded_waits_and_wide_targets(self):
        b = self.fake_bin()
        for args in (["watch", "--slurm-job", "4817", "--interval", "10"],
                     ["watch", "--slurm-job", "4817", "--max-wait", "0"],
                     ["watch", "--slurm-job", "4817", "--max-wait", "999999"],
                     ["watch", "--slurm-job", "4817,4818"],
                     ["watch", "--slurm-job", "4817", "--pid", "5"],
                     ["watch", "--remote-dir", "jobs/a"],
                     ["watch", "--remote-dir", "../a", "--via-ssh", "h"],
                     ["watch", "--remote-dir", "a b", "--via-ssh", "h"],
                     ["watch", "--slurm-job", "4817", "--via-ssh", "-oProxyCommand=x"],
                     ["watch"]):
            rc, out, err = self.watch(args, b)
            self.assertEqual(rc, 2, args)

    def test_identify_shows_user_start_and_command_and_changes_nothing(self):
        sleeper = subprocess.Popen(["sleep", "30"])
        try:
            rc, out, _ = run_script("watch_job.py", ["identify", "--pid", str(sleeper.pid)], self.ws)
            d = json.loads(out)
            self.assertEqual((rc, d["yours"]), (0, True))
            self.assertIn("sleep", d["command"])
            self.assertIsNone(sleeper.poll())
        finally:
            sleeper.terminate()
            sleeper.wait()

    def test_a_real_child_process_is_followed_to_its_end(self):
        sleeper = subprocess.Popen(["sleep", "30"])
        try:
            cfg = dict(CFG, pid=sleeper.pid, slurm_job=None, remote_dir=None, via_ssh=None, ssh_config=None, log=None, remote_log=None, output_file=None)
            o = wj.Observer(cfg)
            self.assertEqual(o.observe()["phase"], "running")
            sleeper.terminate()
            sleeper.wait()
            end = o.observe()
            self.assertEqual((end["phase"], end["outcome"]), ("terminal", "unknown"))
        finally:
            if sleeper.poll() is None:
                sleeper.terminate()
                sleeper.wait()


# ---------------------------------------------------------------- detached server run, end to end

FAKE_SSH = """#!/bin/sh
# fake ssh: skip options, take the host, run the command text locally in a shell
while [ $# -gt 0 ]; do
  case "$1" in
    -o|-F) shift 2;;
    --) shift; break;;
    *) break;;
  esac
done
shift
exec sh -c "$*"
"""


class DetachedRunTests(InWorkspace):
    def setUp(self):
        super().setUp()
        self.bin = os.path.join(self.ws, "bin")
        os.makedirs(self.bin)
        p = os.path.join(self.bin, "ssh")
        with open(p, "w") as f:
            f.write(FAKE_SSH)
        os.chmod(p, 0o755)
        self.env = mock.patch.dict(os.environ, {"PATH": self.bin + os.pathsep + os.environ["PATH"]})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        super().tearDown()

    def read(self, job, name):
        with open(os.path.join(job, name)) as f:
            return f.read()

    def launch(self, job, body):
        os.makedirs(job, exist_ok=True)
        with open(os.path.join(job, "run.sh"), "w") as f:
            f.write(body)
        p = subprocess.run(["bash", os.path.join(TEMPLATES, "detached-run.sh"), job, "run.sh"], capture_output=True, text=True, timeout=30)
        self.assertEqual(p.returncode, 0, p.stderr)
        return int(p.stdout.strip())

    def observe(self, job, **kw):
        cfg = dict(remote_dir=job, via_ssh="lab-server", ssh_config=None, pid=None, slurm_job=None, log=None, remote_log=None, log_kind="generic", output_file=None)
        cfg.update(kw)
        return wj.Observer(cfg).observe()

    def wait_for(self, job, want, timeout=15):
        end = time.time() + timeout
        while time.time() < end:
            o = self.observe(job)
            if o["phase"] == want:
                return o
            time.sleep(0.3)
        self.fail(f"never reached {want}: {o}")

    def test_run_is_followed_to_success(self):
        job = os.path.join(self.ws, "jobs", "ok-1")
        pid = self.launch(job, "sleep 2\necho done\nexit 0\n")
        self.assertEqual(self.read(job, "pid").strip(), str(pid))
        self.assertTrue(self.read(job, "pidstart").strip())
        self.assertEqual(self.observe(job)["phase"], "running")
        end = self.wait_for(job, "terminal")
        self.assertEqual((end["outcome"], end["exit_code"]), ("success", "0"))
        self.assertEqual(self.read(job, "log").strip(), "done")

    def test_run_failure_exit_code_is_read_not_assumed(self):
        job = os.path.join(self.ws, "jobs", "bad-1")
        self.launch(job, "exit 3\n")
        end = self.wait_for(job, "terminal")
        self.assertEqual((end["outcome"], end["exit_code"]), ("failure", "3"))

    def test_a_killed_run_has_no_exit_record_and_needs_attention(self):
        job = os.path.join(self.ws, "jobs", "killed-1")
        pid = self.launch(job, "sleep 8\n")
        self.assertEqual(self.observe(job)["phase"], "running")
        # the test harness itself ends the wrapper it started, by its exact pid, so no exit_code is ever written
        os.kill(pid, 9)
        end = self.wait_for(job, "terminal")
        self.assertTrue(end.get("missing_exit"))
        cfg = dict(CFG)
        self.assertEqual(wj.step(wj.new_state(cfg, 0.0), end, cfg, 0.0)["status"], "needs-attention")

    def test_a_job_dir_is_used_once_and_names_are_checked(self):
        job = os.path.join(self.ws, "jobs", "once-1")
        self.launch(job, "exit 0\n")
        again = subprocess.run(["bash", os.path.join(TEMPLATES, "detached-run.sh"), job, "run.sh"], capture_output=True, text=True)
        self.assertEqual(again.returncode, 2)
        for bad in ["../x.sh", "-x", "a/b.sh"]:
            p = subprocess.run(["bash", os.path.join(TEMPLATES, "detached-run.sh"), job, bad], capture_output=True, text=True)
            self.assertEqual(p.returncode, 2, bad)

    def test_a_reused_pid_is_not_mistaken_for_the_run(self):
        job = os.path.join(self.ws, "jobs", "reuse-1")
        self.launch(job, "sleep 8\n")
        pid = int(self.read(job, "pid"))
        with open(os.path.join(job, "pidstart"), "w") as f:
            f.write("Mon Jan  1 00:00:00 2001\n")  # the recorded start no longer matches
        try:
            self.assertEqual(self.observe(job)["phase"], "terminal")
        finally:
            os.kill(pid, 9)

    def test_whole_flow_run_fetch_record_check(self):
        job2 = os.path.join(self.ws, "jobs", "flow-2")
        os.makedirs(job2)
        shutil.copy(os.path.join(TEMPLATES, "env-manifest.sh"), job2)
        self.launch(job2, "bash env-manifest.sh > env.txt\necho 'a,b' > out.csv\nexit 0\n")
        self.wait_for(job2, "terminal")
        res = os.path.join("results", "flow", "20261201-101500-1")
        os.makedirs(res)
        for f in ("log", "env.txt", "out.csv"):
            shutil.copy(os.path.join(job2, f), res)
        shutil.copy(os.path.join(job2, "run.sh"), "run.sh")
        rc, out, err = run_script("record_run.py", ["record", "--surface", "ssh", "--command", "bash run.sh", "--host", "lab-server", "--code", "run.sh",
                                                     "--output", res + "/out.csv", "--output", res + "/log", "--env-file", res + "/env.txt"], self.ws)
        self.assertEqual(rc, 0, err)
        env = json.loads(slurp("runs/remote-runs.jsonl").splitlines()[0])["env"]
        self.assertTrue(env["platform"].lower().startswith(("linux", "darwin")))
        self.assertEqual(run_script("record_run.py", ["check"], self.ws)[0], 0)


# ---------------------------------------------------------------- sbatch lint and templates

class LintTests(unittest.TestCase):
    def rules(self, text):
        return {f["rule"] for f in lint_sbatch.lint(text)}

    GOOD = "#!/bin/bash\n#SBATCH --job-name=a\n#SBATCH --time=01:00:00\n#SBATCH --output=logs/%x_%j.out\nset -euo pipefail\necho hi\n"

    def test_good_script_has_no_errors(self):
        self.assertFalse([f for f in lint_sbatch.lint(self.GOOD) if f["severity"] == "error"])

    def test_the_ucsf_dollar_user_log_path_is_caught(self):
        t = self.GOOD.replace("logs/%x_%j.out", "/mnt/home/$USER/slurm_logs/%x_%j.out")
        self.assertIn("SB1", self.rules(t))

    def test_log_path_without_job_id(self):
        self.assertIn("SB2", self.rules(self.GOOD.replace("%x_%j", "run")))

    def test_short_log_options_are_checked(self):
        for opt in ("-o", "-e"):
            t = self.GOOD.replace("--output=logs/%x_%j.out", f"{opt} logs/run.txt")
            r = self.rules(t)
            self.assertIn("SB2", r, opt)
            self.assertIn("SB5", r, opt)
        ok = self.GOOD.replace("--output=logs/%x_%j.out", "-e logs/%x_%j.err")
        self.assertNotIn("SB2", self.rules(ok))
        self.assertIn("SB5", self.rules(ok))

    def test_checkpoint_template_traps_term_and_usr1(self):
        with open(os.path.join(TEMPLATES, "checkpoint-requeue.sbatch"), encoding="utf-8") as f:
            self.assertIn("trap on_warning USR1 TERM", f.read())

    def test_array_rules(self):
        t = self.GOOD.replace("#SBATCH --time", "#SBATCH --array=0-9\n#SBATCH --time")
        r = self.rules(t)
        self.assertIn("SB3", r)
        self.assertNotIn("SB2", r)  # %j is each task's own job id in an array
        self.assertIn("SB2", self.rules(t.replace("%x_%j", "run")))
        fixed = t.replace("--array=0-9", "--array=0-9%3").replace("%x_%j", "%x_%A_%a")
        self.assertFalse({"SB2", "SB3"} & self.rules(fixed))

    def test_missing_time_late_directive_requeue_secret_and_set_e(self):
        self.assertIn("SB4", self.rules(self.GOOD.replace("#SBATCH --time=01:00:00\n", "")))
        self.assertIn("SB8", self.rules(self.GOOD + "#SBATCH --mem=1G\n"))
        self.assertIn("SB6", self.rules(self.GOOD.replace("set -euo", "#SBATCH --requeue\nset -euo")))
        self.assertIn("SB7", self.rules(self.GOOD + "export API_KEY=abcdef0123456789\n"))
        self.assertIn("SB9", self.rules(self.GOOD.replace("set -euo pipefail\n", "")))

    def test_every_sbatch_template_is_free_of_lint_errors(self):
        found = [n for n in os.listdir(TEMPLATES) if n.endswith(".sbatch")]
        self.assertGreaterEqual(len(found), 3)
        for n in found:
            errs = [f for f in lint_sbatch.lint(slurp(os.path.join(TEMPLATES, n))) if f["severity"] == "error"]
            self.assertEqual(errs, [], n)

    def test_templates_carry_the_generic_slurm_features(self):
        t = {n: slurp(os.path.join(TEMPLATES, n)) for n in os.listdir(TEMPLATES)}
        self.assertRegex(t["array.sbatch"], r"--array=0-<last-index>%8")
        self.assertIn("%x_%A_%a", t["array.sbatch"])
        self.assertIn("--requeue", t["checkpoint-requeue.sbatch"])
        self.assertIn("--signal=B:USR1@300", t["checkpoint-requeue.sbatch"])
        self.assertIn("SLURM_RESTART_COUNT", t["checkpoint-requeue.sbatch"])
        self.assertIn("apptainer exec", t["apptainer.sbatch"])
        for n, text in t.items():
            for ln in text.splitlines():
                if ln.startswith("#SBATCH"):
                    self.assertNotIn("$", ln, n)

    def test_cli_exit_codes(self):
        with tempfile.TemporaryDirectory() as d:
            bad = os.path.join(d, "bad.sbatch")
            spit(bad, "#!/bin/bash\n#SBATCH --output=/mnt/home/$USER/%x.out\necho\n", "w")
            rc, out, _ = run_script("lint_sbatch.py", [bad], d)
            self.assertEqual(rc, 1)
            good = os.path.join(d, "good.sbatch")
            spit(good, LintTests.GOOD, "w")
            self.assertEqual(run_script("lint_sbatch.py", [good], d)[0], 0)


class EnvManifestTests(InWorkspace):
    def test_manifest_runs_and_parses(self):
        p = subprocess.run(["bash", os.path.join(TEMPLATES, "env-manifest.sh")], capture_output=True, text=True, timeout=60)
        self.assertEqual(p.returncode, 0)
        self.assertIn("PLATFORM=", p.stdout)
        self.assertIn("--- pip freeze ---", p.stdout)
        spit("env.txt", p.stdout, "w")
        env = record_run.read_env("env.txt")
        self.assertIsNotNone(env)
        self.assertNotEqual(env["platform"], "unknown")


if __name__ == "__main__":
    unittest.main(verbosity=1)

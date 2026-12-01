import json
import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest

from helpers import SCRIPTS, run

PY = sys.executable
POSIX = os.name == "posix"


def alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    # a zombie still answers signal 0; ask ps for its state
    state = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()
    return bool(state) and not state.startswith("Z")


def read(path):
    with open(path) as fh:
        return fh.read()


def gone(pid, seconds=3.0):
    end = time.time() + seconds
    while time.time() < end:
        if not alive(pid):
            return True
        time.sleep(0.05)
    return False


class Recorder(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        self.out = os.path.join(self.root, "run")

    def tearDown(self):
        self.tmp.cleanup()

    def record(self, *cmd, extra=(), env=None):
        return run("record_run.py", "--output", self.out, "--root", self.root, *extra, "--", *cmd,
                   env=env)

    def report(self):
        with open(os.path.join(self.out, "run.json")) as fh:
            return json.load(fh)

    def test_completed_run(self):
        r = self.record(PY, "-c", "print('hello'); import sys; print('warn', file=sys.stderr)")
        self.assertEqual(r.returncode, 0, r.stderr)
        printed = json.loads(r.stdout)
        self.assertEqual(printed, {"run_dir": self.out, "execution_status": "completed"})
        rep = self.report()
        self.assertEqual(rep["execution_status"], "completed")
        self.assertEqual(rep["quality_status"], "not_evaluated")
        self.assertEqual(rep["cwd"], ".")
        self.assertTrue(os.path.isabs(rep["resolved_argv0"]))
        with open(os.path.join(self.out, "stdout.log")) as fh:
            self.assertEqual(fh.read().strip(), "hello")
        with open(os.path.join(self.out, "stderr.log")) as fh:
            self.assertEqual(fh.read().strip(), "warn")
        for name in ("run.json", "stdout.log", "stderr.log"):
            self.assertEqual(os.stat(os.path.join(self.out, name)).st_mode & 0o777, 0o600)

    def test_failed_exit_code_is_recorded_and_returned(self):
        r = self.record(PY, "-c", "raise SystemExit(7)")
        self.assertEqual(r.returncode, 7)
        rep = self.report()
        self.assertEqual((rep["execution_status"], rep["exit_code"]), ("failed", 7))

    def test_missing_command(self):
        r = self.record("definitely-not-a-command-xyz")
        self.assertEqual(r.returncode, 127)
        rep = self.report()
        self.assertEqual(rep["execution_status"], "launch_failed")
        self.assertIsNone(rep["resolved_argv0"])

    def test_existing_output_folder_is_refused(self):
        os.makedirs(self.out)
        r = run("record_run.py", "--output", self.out, "--", PY, "-c", "pass")
        self.assertNotEqual(r.returncode, 0)

    def test_environment_is_isolated(self):
        env = dict(os.environ, SECRET_THING="do-not-leak", KEEP_THING="kept")
        code = "import os,json;print(json.dumps({k: os.environ.get(k) for k in ('SECRET_THING','KEEP_THING','HOME','TMPDIR','XDG_CACHE_HOME')}))"
        r = self.record(PY, "-c", code, extra=("--pass-env", "KEEP_THING"), env=env)
        self.assertEqual(r.returncode, 0, r.stderr)
        with open(os.path.join(self.out, "stdout.log")) as fh:
            seen = json.load(fh)
        self.assertIsNone(seen["SECRET_THING"])
        self.assertEqual(seen["KEEP_THING"], "kept")
        for k in ("HOME", "TMPDIR", "XDG_CACHE_HOME"):
            self.assertTrue(seen[k].startswith(os.path.realpath(self.out)) or seen[k].startswith(self.out), seen[k])
        text = read(os.path.join(self.out, "run.json"))
        self.assertNotIn("do-not-leak", text)
        self.assertNotIn("kept", text.replace("KEEP_THING", ""))
        self.assertIn("KEEP_THING", self.report()["environment_names"])
        self.assertNotIn("SECRET_THING", self.report()["environment_names"])

    def test_pass_env_must_be_set(self):
        r = self.record(PY, "-c", "pass", extra=("--pass-env", "NOT_SET_ANYWHERE_123"))
        self.assertEqual(r.returncode, 2)

    def test_batch_files_and_secrets_are_refused(self):
        self.assertEqual(self.record("run.bat").returncode, 2)
        self.assertEqual(self.record("tool.CMD", "x").returncode, 2)
        self.assertEqual(self.record(PY, "-c", "pass", "--token", "abc").returncode, 2)
        self.assertEqual(self.record("ssh", "-o", "StrictHostKeyChecking=no", "host").returncode, 2)
        self.assertFalse(os.path.exists(self.out))

    def test_bad_timeout(self):
        self.assertEqual(self.record(PY, "-c", "pass", extra=("--timeout", "0")).returncode, 2)
        self.assertEqual(self.record(PY, "-c", "pass", extra=("--timeout", "nan")).returncode, 2)

    def test_log_cap(self):
        r = self.record(PY, "-c", "import sys; sys.stdout.write('x' * 3_000_000)", extra=("--max-log-mb", "1"))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(os.path.getsize(os.path.join(self.out, "stdout.log")), 1024 * 1024)
        rep = self.report()
        self.assertTrue(rep["stdout_truncated"])
        self.assertFalse(rep["stderr_truncated"])

    def test_cwd_outside_root_is_not_spelled_out(self):
        other = tempfile.mkdtemp()
        try:
            r = run("record_run.py", "--output", self.out, "--root", self.root, "--cwd", other, "--", PY, "-c", "pass")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(self.report()["cwd"], "(outside root)")
        finally:
            os.rmdir(other)

    @unittest.skipUnless(POSIX, "process groups")
    def test_timeout_kills_the_whole_group(self):
        pidfile = os.path.join(self.root, "child.pid")
        code = ("import subprocess,time,sys;"
                f"p=subprocess.Popen(['sleep','60']);open({pidfile!r},'w').write(str(p.pid));time.sleep(60)")
        r = self.record(PY, "-c", code, extra=("--timeout", "1.5"))
        self.assertEqual(r.returncode, 124)
        rep = self.report()
        self.assertEqual(rep["execution_status"], "timed_out")
        pid = int(read(pidfile))
        self.assertTrue(gone(pid), "the child of the command was left running")

    @unittest.skipUnless(POSIX, "process groups")
    def test_a_background_child_is_swept_after_a_normal_exit(self):
        pidfile = os.path.join(self.root, "bg.pid")
        code = ("import subprocess;"
                f"p=subprocess.Popen(['sleep','60']);open({pidfile!r},'w').write(str(p.pid))")
        r = self.record(PY, "-c", code)
        self.assertEqual(r.returncode, 0, r.stderr)
        pid = int(read(pidfile))
        self.assertTrue(gone(pid), "the background child survived the recorder")
        self.assertTrue(self.report()["survivors_killed"])

    @unittest.skipUnless(POSIX, "process groups")
    def test_sigterm_to_the_recorder_stops_the_group(self):
        pidfile = os.path.join(self.root, "sig.pid")
        code = ("import subprocess,time;"
                f"p=subprocess.Popen(['sleep','60']);open({pidfile!r},'w').write(str(p.pid));time.sleep(60)")
        proc = subprocess.Popen([PY, "-I", os.path.join(SCRIPTS, "record_run.py"), "--output", self.out,
                                 "--root", self.root, "--", PY, "-c", code], stdout=subprocess.PIPE, text=True)
        end = time.time() + 10
        while time.time() < end and not (os.path.exists(pidfile) and os.path.getsize(pidfile) > 0):
            time.sleep(0.05)
        child = int(read(pidfile))
        proc.send_signal(signal.SIGTERM)
        out, _ = proc.communicate(timeout=20)
        self.assertEqual(proc.returncode, 128 + signal.SIGTERM)
        self.assertEqual(json.loads(out)["execution_status"], "interrupted")
        self.assertEqual(self.report()["signal"], "SIGTERM")
        self.assertTrue(gone(child), "SIGTERM to the recorder left the command's child running")


if __name__ == "__main__":
    unittest.main()

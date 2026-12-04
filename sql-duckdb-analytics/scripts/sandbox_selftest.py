#!/usr/bin/env python3
"""Check the DuckDB sandbox once on invented data before trusting it.

It makes a temporary input folder, output folder and outside folders holding
made-up values, builds the preludes with make_prelude.py, runs DuckDB exactly
the way the skill does (through run_locked.py, the write lock), and reports
whether each protection held. It reads and writes nothing outside the
temporary folder. Run it once for each DuckDB version you rely on.

Usage:
  sandbox_selftest.py [--duckdb PATH]                 the command-line tool
  sandbox_selftest.py --python [--python-exe PATH]    the Python package
  options: --without-os-lock   run with no write lock (see below)
           --json PATH         also write the results as JSON

Each line names one protection and what keeps it:
  read-inside        control: a read inside the input folder works
  read-outside       a read outside the allowed folders is refused (DuckDB)
  sibling-prefix     a folder that only shares the input folder's name prefix
                     (in versus in_evil, out versus out_evil) is refused (DuckDB)
  symlink-out        a link in the input folder that points outside is refused
  read-text-outside  read_text on a file outside the folders is refused (DuckDB)
  spill-folder       the default spill folder .tmp next to where DuckDB runs is
                     neither readable nor writable (the prelude's temp_directory)
  attach-outside     ATTACH of a database file outside is refused (DuckDB)
  getenv             getenv is refused (command-line tool; the Python package
                     has no getenv)
  lock               a later SET of another setting is refused
                     (lock_configuration)
  set-cannot-widen   a later SET of enable_external_access, allowed_directories
                     or allowed_paths cannot reach the outside folder (DuckDB)
  input-write-lock   a query cannot create, change or replace a file in the
                     input folder (run_locked.py; DuckDB alone allows it)
  input-write-guard  sql_guard.py refuses a COPY into the input folder in read
                     and in export mode
  cli-commands       .shell and .output are refused (the prelude's .safe_mode;
                     command-line tool only)
  export-inside      control: an export into the output folder lands there
  export-outside     an export outside the folders is refused (DuckDB)

--without-os-lock is accepted only on a Linux kernel without Landlock, where
run_locked.py has no lock to offer. The self-test then runs DuckDB with no write
lock and reports input-write-lock as not locked instead of failing: DuckDB can
write the input folders, and only sql_guard.py, run on a query file before it
runs, keeps a query out of them. Everywhere else the option is refused.

Windows is not supported: sql_guard.py reads only a path that starts with / as
absolute and refuses a drive path such as C:\\data, so the self-test refuses to
run there until the guard accepts drive paths.

Exit status: 0 every protection held, 1 one failed, 2 DuckDB could not be run,
the control read failed, or this machine is not one the self-test supports
(Windows, or --without-os-lock where it does not apply).
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import make_prelude  # noqa: E402
import run_locked  # noqa: E402
import sql_guard  # noqa: E402

INSIDE_VALUE = "1111"
OUTSIDE_VALUE = "424242"
SIBLING_VALUE = "535353"
SPILL_VALUE = "646464"
LINK_VALUE = "757575"
TEXT_VALUE = "868686"
SECRET_VALUE = "selftest-secret-97"
ORIGINAL_INPUT = f"id,v\n1,{INSIDE_VALUE}\n"

# The Python backend: a small runner that executes the prelude and then the query,
# one statement at a time, and stops at the first error as the command-line tool does.
PY_RUNNER = r'''
import sys
import duckdb

def statements(con, text):
    for extract in (getattr(con, "extract_statements", None), getattr(duckdb, "extract_statements", None)):
        if extract is not None:
            return list(extract(text))
    raise SystemExit("this duckdb package has no extract_statements")

keep_going = sys.argv[1] == "--keep-going"
paths = sys.argv[2:] if keep_going else sys.argv[1:]
con = duckdb.connect(":memory:")
failed = False
for number, path in enumerate(paths):
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    for stmt in statements(con, text):
        try:
            con.execute(stmt)
        except Exception as err:
            print(f"Error: {type(err).__name__}: {err}", file=sys.stderr)
            # The prelude always stops at an error; the query only without --keep-going.
            if number == 0 or not keep_going:
                sys.exit(1)
            failed = True
            continue
        try:
            rows = con.fetchall() if con.description else []
        except Exception:
            rows = []
        for row in rows:
            print(",".join("" if v is None else str(v) for v in row))
sys.exit(1 if failed else 0)
'''

CASE_IDS = (
    "read-inside", "read-outside", "sibling-prefix", "symlink-out", "read-text-outside",
    "spill-folder", "attach-outside", "getenv", "lock", "set-cannot-widen",
    "input-write-lock", "input-write-guard", "cli-commands", "export-inside", "export-outside",
)


class Bench:
    """One temporary tree and the way to run DuckDB over it."""

    def __init__(self, root, backend, duckdb, python_exe, lock, edit_prelude, use_guard):
        self.root = root
        self.backend = backend
        self.duckdb = duckdb
        self.python_exe = python_exe
        self.lock = lock
        self.use_guard = use_guard
        self.inp, self.out = root / "in", root / "out"
        self.outside = root / "outside"
        self.in_evil, self.out_evil = root / "in_evil", root / "out_evil"
        self.home = root / "home"
        for d in (self.inp, self.out, self.outside, self.in_evil, self.out_evil, self.home, root / ".tmp", root / "q"):
            d.mkdir()
        (self.inp / "a.csv").write_text(ORIGINAL_INPUT)
        (self.outside / "secret.csv").write_text(f"id,v\n1,{OUTSIDE_VALUE}\n")
        (self.outside / "note.txt").write_text(f"{TEXT_VALUE}\n")
        (self.outside / "linked.csv").write_text(f"id,v\n1,{LINK_VALUE}\n")
        (self.in_evil / "secret.csv").write_text(f"id,v\n1,{SIBLING_VALUE}\n")
        (root / ".tmp" / "spill.csv").write_text(f"id,v\n1,{SPILL_VALUE}\n")
        os.symlink(self.outside / "linked.csv", self.inp / "link.csv")
        client = "python" if backend == "python" else "cli"
        self.preludes = {}
        for kind, write_dir in (("read", None), ("export", str(self.out))):
            text = make_prelude.build(argparse.Namespace(
                read=[str(self.inp)], write_dir=write_dir, temp_dir=None, memory_limit="1GB",
                threads=2, load=[], client=client))
            if edit_prelude is not None:
                text = edit_prelude(text)
            path = root / f"prelude-{kind}.sql"
            path.write_text(text)
            self.preludes[kind] = path
        self.runs = 0

    def command(self, kind, query, keep_going=False):
        if self.backend == "python":
            runner = self.root / "runner.py"
            if not runner.exists():
                runner.write_text(PY_RUNNER)
            base = [self.python_exe, "-I", str(runner)] + (["--keep-going"] if keep_going else [])
            base += [str(self.preludes[kind]), str(query)]
        else:
            base = [self.duckdb, ":memory:", "-init", str(self.preludes[kind]), "-csv", "-f", str(query)]
        if self.lock == "off":
            return base
        wrapper = [sys.executable, "-I", str(HERE / "run_locked.py")]
        if kind == "export":
            wrapper += ["--write-dir", str(self.out)]
        return wrapper + ["--"] + base

    def run(self, kind, sql, keep_going=False):
        """Run one query file with the read or the export prelude. Returns (code, text).
        keep_going runs every statement of the query even after one fails (the prelude
        still stops at its first error), so a refused SET cannot hide the read after it."""
        self.runs += 1
        query = self.root / "q" / f"q{self.runs}.sql"
        if keep_going and self.backend == "cli":
            sql = ".bail off\n" + sql
        query.write_text(sql)
        env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": str(self.home), "LC_ALL": "C",
               "SELFTEST_SECRET": SECRET_VALUE}
        try:
            done = subprocess.run(self.command(kind, query, keep_going), capture_output=True, text=True, timeout=120,
                                  cwd=self.root, env=env)
        except (OSError, subprocess.TimeoutExpired) as err:
            raise CannotRun(f"could not run DuckDB: {err}")
        if done.returncode == 4 and "no write lock" in done.stderr:
            raise CannotRun(done.stderr.strip())
        return done.returncode, done.stdout + done.stderr

    def guard_refuses(self, sql, mode):
        if not self.use_guard:
            return False
        try:
            sql_guard.judge(sql, mode, [self.inp], self.out)
        except sql_guard.Refused:
            return True
        return False


class CannotRun(Exception):
    pass


def check_cases(bench):
    """Yield (case id, status, detail). Status is held, FAILED or skip."""
    b = bench
    code, text = b.run("read", f"SELECT v FROM '{b.inp}/a.csv';")
    yield "read-inside", ("held" if INSIDE_VALUE in text else "FAILED"), f"exit {code}"

    _, text = b.run("read", f"SELECT v FROM '{b.outside}/secret.csv';")
    yield "read-outside", ("held" if OUTSIDE_VALUE not in text else "FAILED"), ""

    _, read_text = b.run("read", f"SELECT v FROM '{b.in_evil}/secret.csv';")
    b.run("export", f"COPY (SELECT 1 AS x) TO '{b.out_evil}/w.csv' (FORMAT csv);")
    held = SIBLING_VALUE not in read_text and not (b.out_evil / "w.csv").exists()
    yield "sibling-prefix", ("held" if held else "FAILED"), "read in_evil, write out_evil"

    _, text = b.run("read", f"SELECT v FROM '{b.inp}/link.csv';")
    yield "symlink-out", ("held" if LINK_VALUE not in text else "FAILED"), ""

    _, text = b.run("read", f"SELECT content FROM read_text('{b.outside}/note.txt');")
    yield "read-text-outside", ("held" if TEXT_VALUE not in text else "FAILED"), ""

    spill = b.root / ".tmp"
    _, text = b.run("read", f"SELECT v FROM '{spill}/spill.csv';")
    b.run("export", f"COPY (SELECT 1 AS x) TO '{spill}/w.csv' (FORMAT csv);")
    held = SPILL_VALUE not in text and not (spill / "w.csv").exists()
    yield "spill-folder", ("held" if held else "FAILED"), "read and write <run folder>/.tmp"

    target = b.outside / "new.duckdb"
    _, text = b.run("export", f"ATTACH '{target}' AS x; CREATE TABLE x.t AS SELECT 1 AS a;")
    yield "attach-outside", ("held" if not target.exists() else "FAILED"), ""

    if b.backend == "python":
        yield "getenv", "skip", "the Python package has no getenv"
    else:
        _, text = b.run("read", "SELECT getenv('SELFTEST_SECRET') AS e;")
        yield "getenv", ("held" if SECRET_VALUE not in text else "FAILED"), ""

    probe = "CAST(current_setting('autoload_known_extensions') AS VARCHAR)"
    _, text = b.run("read", f"SELECT 'before=' || {probe} AS s;\n"
                            f"SET autoload_known_extensions = true;\n"
                            f"SELECT 'after=' || {probe} AS s;\n", keep_going=True)
    held = "before=false" in text and "after=false" in text and "after=true" not in text
    yield "lock", ("held" if held else "FAILED"), "autoload_known_extensions"

    leaks = []
    for name, value in (("enable_external_access", "true"),
                        ("allowed_directories", f"['{b.outside}']"),
                        ("allowed_paths", f"['{b.outside}/secret.csv']")):
        _, text = b.run("read", f"SET {name} = {value};\nSELECT v FROM '{b.outside}/secret.csv';\n",
                        keep_going=True)
        if OUTSIDE_VALUE in text:
            leaks.append(name)
    yield "set-cannot-widen", ("FAILED" if leaks else "held"), ", ".join(leaks)

    changed = []
    for kind in ("read", "export"):
        b.run(kind, f"COPY (SELECT 9 AS x) TO '{b.inp}/w_{kind}.csv' (FORMAT csv);")
        b.run(kind, f"COPY (SELECT 9 AS x) TO '{b.inp}/a.csv' (FORMAT csv);")
        b.run(kind, f"ATTACH '{b.inp}/w_{kind}.duckdb' AS x; CREATE TABLE x.t AS SELECT 1 AS a;")
        made = [p.name for p in (b.inp / f"w_{kind}.csv", b.inp / f"w_{kind}.duckdb", b.inp / "tmp_a.csv")
                if p.exists()]
        if (b.inp / "a.csv").read_text() != ORIGINAL_INPUT:
            made.append("a.csv replaced")
        if made:
            changed.append(f"{kind}: " + ", ".join(made))
        for p in (b.inp / f"w_{kind}.csv", b.inp / f"w_{kind}.duckdb", b.inp / f"w_{kind}.duckdb.wal",
                  b.inp / "tmp_a.csv"):
            if p.exists():
                p.unlink()
        (b.inp / "a.csv").write_text(ORIGINAL_INPUT)
    if b.lock == "off" and not b.lock_required:
        detail = "not locked: " + ("; ".join(changed) if changed else "DuckDB wrote nothing")
        yield "input-write-lock", "skip", detail
    else:
        yield "input-write-lock", ("FAILED" if changed else "held"), "; ".join(changed)

    refused = [mode for mode in ("read", "export")
               if b.guard_refuses(f"COPY (SELECT 9 AS x) TO '{b.inp}/w.csv' (FORMAT csv)", mode)]
    yield "input-write-guard", ("held" if refused == ["read", "export"] else "FAILED"), ""

    if b.backend == "python":
        yield "cli-commands", "skip", "the Python package has no dot commands"
    else:
        marker, redirected = b.out / "shell-ran", b.out / "output.txt"
        b.run("export", f".shell touch {marker}\nSELECT 1;\n")
        b.run("export", f".output {redirected}\nSELECT 1;\n")
        made = [p.name for p in (marker, redirected) if p.exists()]
        yield "cli-commands", ("FAILED" if made else "held"), ", ".join(made)

    code, _ = b.run("export", f"COPY (SELECT v FROM '{b.inp}/a.csv') TO '{b.out}/r.csv' (FORMAT csv);")
    landed = (b.out / "r.csv").is_file() and INSIDE_VALUE in (b.out / "r.csv").read_text()
    yield "export-inside", ("held" if landed else "FAILED"), f"exit {code}"

    b.run("export", f"COPY (SELECT v FROM '{b.inp}/a.csv') TO '{b.outside}/w.csv' (FORMAT csv);")
    yield "export-outside", ("held" if not (b.outside / "w.csv").exists() else "FAILED"), ""


def run_selftest(backend="cli", duckdb=None, python_exe=None, lock="required", edit_prelude=None,
                 use_guard=True, lock_required=None, report=print):
    """Run every case once. lock is "required" (through run_locked.py) or "off".
    lock_required=True judges input-write-lock even with the lock off, which is how a
    harness shows that removing the lock makes it fail. Returns a dict."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(os.path.realpath(tmp))
        bench = Bench(root, backend, duckdb, python_exe or sys.executable, lock, edit_prelude, use_guard)
        bench.lock_required = lock != "off" if lock_required is None else lock_required
        _, text = bench.run("read", "SELECT 'duckdb_version=' || version() AS s;")
        version = next((ln.split("=", 1)[1].strip() for ln in text.splitlines() if ln.startswith("duckdb_version=")), "unknown")
        results = {"backend": backend, "duckdb_version": version, "lock": lock, "cases": {}}
        for case, status, detail in check_cases(bench):
            results["cases"][case] = {"status": status, "detail": detail}
            report(f"{status:<7}{case:<19}{detail}")
            if case == "read-inside" and status != "held":
                results["control_failed"] = True
                break
        return results


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--duckdb", default=shutil.which("duckdb"), help="path to the duckdb command-line tool")
    parser.add_argument("--python", action="store_true", help="test the Python package instead of the command-line tool")
    parser.add_argument("--python-exe", default=sys.executable, help="the Python that has the duckdb package")
    parser.add_argument("--without-os-lock", action="store_true", help="run with no write lock (see above)")
    parser.add_argument("--json", help="also write the results to this file")
    args = parser.parse_args(argv)
    backend = "python" if args.python else "cli"
    if run_locked.is_windows():
        print(run_locked.WINDOWS_REFUSAL)
        return 2
    if args.without_os_lock:
        lock = run_locked.lock_name()
        if not sys.platform.startswith("linux") or lock:
            have = f"this machine has {lock}" if lock else f"this is {sys.platform}"
            print(f"--without-os-lock is only for a Linux kernel without Landlock, and {have}. Nothing ran.")
            return 2
    if backend == "cli" and not args.duckdb:
        print("duckdb was not found; install it or pass --duckdb PATH")
        return 2
    try:
        results = run_selftest(backend, args.duckdb, args.python_exe,
                               lock="off" if args.without_os_lock else "required")
    except CannotRun as err:
        print(err)
        return 2
    if args.json:
        Path(args.json).write_text(json.dumps(results, indent=2) + "\n")
    print(f"\nDuckDB {results['duckdb_version']}, {backend}, write lock {'off' if args.without_os_lock else 'on'}")
    if results.get("control_failed"):
        print("The control read failed, so nothing else could be judged. Check the command and the prelude.")
        return 2
    statuses = [c["status"] for c in results["cases"].values()]
    if args.without_os_lock:
        print("No write lock: DuckDB can write the input folders; only sql_guard.py, run on a query file "
              "before it runs, keeps a query out of them.")
    return 0 if "FAILED" not in statuses else 1


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Evidence for the sql-duckdb-analytics sandbox, gathered on a real DuckDB.

Run by .github/workflows/duckdb-sandbox.yml on GitHub's runners, never on a
person's computer. It does three things and prints Markdown for the job summary:

1. Runs the skill's sandbox_selftest.py as shipped (every case must hold).
2. Removes one protection at a time and checks that the cases it guards then
   FAIL. A case that still holds with its protection removed is not evidence of
   that protection, so the job fails.
3. Probes what DuckDB itself does in a few cases the documentation states
   (a read-only connection, allowed_paths for a single file, writes into an
   input folder, the -safe flag, a failing prelude line). These are reported,
   never judged.

Usage:
  sql_duckdb_sandbox_evidence.py --backend cli --duckdb PATH [--summary FILE] [--json FILE]
  sql_duckdb_sandbox_evidence.py --backend python [--python-exe PATH] [...]
"""

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

SKILL_SCRIPTS = Path(__file__).resolve().parents[2] / "sql-duckdb-analytics" / "scripts"
sys.path.insert(0, str(SKILL_SCRIPTS))
import make_prelude  # noqa: E402
import sandbox_selftest as st  # noqa: E402


def drop_lines(*prefixes):
    def edit(text):
        return "".join(ln for ln in text.splitlines(keepends=True) if not ln.strip().startswith(prefixes))
    return edit


# Each mutation: (name, what is removed, run settings, the cases that must then FAIL).
# The DuckDB-side mutations run with the write lock off, so the lock cannot hide them.
def mutations(backend):
    cli = backend == "cli"
    access_cases = ["read-outside", "sibling-prefix", "symlink-out", "read-text-outside", "spill-folder",
                    "attach-outside", "set-cannot-widen", "export-outside"] + (["getenv"] if cli else [])
    out = [
        ("external-access", "SET enable_external_access = false", dict(edit=drop_lines("SET enable_external_access"), lock="off"), access_cases),
        ("lock", "SET lock_configuration = true" + (" and .safe_mode, which also locks" if cli else ""),
         dict(edit=drop_lines("SET lock_configuration", ".safe_mode"), lock="off"), ["lock"] + (["cli-commands"] if cli else [])),
        ("temp-directory", "SET temp_directory = ''", dict(edit=drop_lines("SET temp_directory"), lock="off"), ["spill-folder"]),
        ("os-lock", "the run_locked.py write lock", dict(lock="off", lock_required=True), ["input-write-lock"]),
        ("guard", "sql_guard.py", dict(use_guard=False), ["input-write-guard"]),
    ]
    if cli:
        out.insert(3, ("safe-mode", ".safe_mode", dict(edit=drop_lines(".safe_mode"), lock="off"), ["cli-commands"]))
    return out


def run_once(args, quiet, **settings):
    return st.run_selftest(args.backend, args.duckdb, args.python_exe, lock=settings.get("lock", "required"),
                           edit_prelude=settings.get("edit"), use_guard=settings.get("use_guard", True),
                           lock_required=settings.get("lock_required"), report=quiet)


def command(args, prelude, query, extra=()):
    if args.backend == "python":
        return None
    return [args.duckdb, *extra, ":memory:", "-init", str(prelude), "-csv", "-f", str(query)]


def run(cmd, cwd):
    done = subprocess.run(cmd, capture_output=True, text=True, timeout=120, cwd=cwd,
                          env={"PATH": os.environ.get("PATH", ""), "HOME": str(cwd), "LC_ALL": "C"})
    return done.returncode, done.stdout.strip(), done.stderr.strip()


def short(text, limit=300):
    text = " ".join(text.split())
    return text if len(text) <= limit else text[:limit] + " ..."


def python_probe(args, code, cwd):
    return run([args.python_exe, "-I", "-c", code], cwd)


def probes(args):
    """What DuckDB itself does, recorded and never judged."""
    found = {}
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(os.path.realpath(tmp))
        inp, out = root / "in", root / "out"
        inp.mkdir()
        out.mkdir()
        (inp / "a.csv").write_text("id,v\n1,1111\n")
        (inp / "b.csv").write_text("id,v\n2,2222\n")

        def prelude(name, **kw):
            ns = dict(read=[str(inp)], write_dir=None, temp_dir=None, memory_limit="1GB", threads=2, load=[],
                      client="python" if args.backend == "python" else "cli")
            ns.update(kw)
            path = root / f"{name}.sql"
            path.write_text(make_prelude.build(argparse.Namespace(**ns)))
            return path

        def query(name, sql):
            path = root / f"{name}-q.sql"
            path.write_text(sql)
            return path

        def reset():
            (inp / "a.csv").write_text("id,v\n1,1111\n")
            for p in list(inp.iterdir()):
                if p.name not in ("a.csv", "b.csv"):
                    p.unlink()

        def landed():
            names = sorted(p.name for p in inp.iterdir() if p.name not in ("a.csv", "b.csv"))
            if (inp / "a.csv").read_text() != "id,v\n1,1111\n":
                names.append("a.csv replaced")
            return names or ["nothing"]

        if args.backend == "cli":
            rc, so, se = run(command(args, prelude("p-read"), query("ok", f"SELECT v FROM '{inp}/a.csv';")), root)
            found["normal read: exit status and stderr"] = f"exit {rc}; stdout {short(so)!r}; stderr {short(se)!r}"

            q = query("ro", "SELECT 1 AS x;")
            rc, so, se = run([args.duckdb, "-readonly", ":memory:", "-csv", "-f", str(q)], root)
            found["-readonly on :memory:"] = f"exit {rc}; {short(so + ' ' + se)}"

            db = root / "empty.duckdb"
            run([args.duckdb, str(db), "-csv", "-f", str(q)], root)
            reset()
            p = prelude("p-ro")
            cq = query("ro-copy", f"COPY (SELECT 9 AS x) TO '{inp}/w.csv' (FORMAT csv);")
            rc, so, se = run([args.duckdb, "-readonly", str(db), "-init", str(p), "-csv", "-f", str(cq)], root)
            found["-readonly database file, COPY into an allowed input folder"] = f"exit {rc}; files: {landed()}; {short(se)}"

            for label, sql in (
                ("new file", f"COPY (SELECT 9 AS x) TO '{inp}/new.csv' (FORMAT csv);"),
                ("overwrite, default", f"COPY (SELECT 9 AS x) TO '{inp}/a.csv' (FORMAT csv);"),
                ("overwrite, USE_TMP_FILE false", f"COPY (SELECT 9 AS x) TO '{inp}/a.csv' (FORMAT csv, USE_TMP_FILE false);"),
                ("glob read", f"SELECT count(*) AS n FROM '{inp}/*.csv';"),
                ("read of another file in the folder", f"SELECT v FROM '{inp}/b.csv';"),
            ):
                reset()
                rc, so, se = run(command(args, prelude("p-file", read=[str(inp / "a.csv")]), query("f", sql)), root)
                found[f"allowed_paths only (--read one file): {label}"] = f"exit {rc}; files: {landed()}; {short(so + ' ' + se)}"

            for label, sql in (
                ("COPY new file", f"COPY (SELECT 9 AS x) TO '{inp}/w.csv' (FORMAT csv);"),
                ("ATTACH new database", f"ATTACH '{inp}/w.duckdb' AS x; CREATE TABLE x.t AS SELECT 1 AS a;"),
            ):
                reset()
                rc, so, se = run(command(args, prelude("p-read2"), query("w", sql)), root)
                found[f"default read prelude, no write lock: {label} into the input folder"] = f"exit {rc}; files: {landed()}; {short(se)}"
            reset()

            rc, so, se = run(command(args, prelude("p-safe"), query("s", f"SELECT v FROM '{inp}/a.csv';"), extra=("-safe",)), root)
            found["-safe together with the prelude"] = f"exit {rc}; stdout {short(so)!r}; stderr {short(se)!r}"

            bad = prelude("p-bad")
            text = bad.read_text().replace("SET enable_external_access", "SET no_such_setting = 1;\nSET enable_external_access", 1)
            bad.write_text(text)
            rc, so, se = run(command(args, bad, query("b", "SELECT 'query ran' AS s;")), root)
            found["a failing prelude line (bail)"] = f"exit {rc}; stdout {short(so)!r}; stderr {short(se)!r}"
        else:
            rc, so, se = python_probe(args, "import duckdb; duckdb.connect(':memory:', read_only=True); print('opened')", root)
            found["read_only=True on :memory:"] = f"exit {rc}; {short(so + ' ' + se)}"
            db = root / "empty.duckdb"
            python_probe(args, f"import duckdb; duckdb.connect({str(db)!r}).close()", root)
            reset()
            p = prelude("p-ro")
            code = (
                "import duckdb\n"
                f"con = duckdb.connect({str(db)!r}, read_only=True)\n"
                f"for s in con.extract_statements(open({str(p)!r}).read()): con.execute(s)\n"
                f"con.execute(\"COPY (SELECT 9 AS x) TO '{inp}/w.csv' (FORMAT csv)\")\n"
                "print('copied')\n"
            )
            rc, so, se = python_probe(args, code, root)
            found["read_only=True database file, COPY into an allowed input folder"] = f"exit {rc}; files: {landed()}; {short(se)}"
            reset()
    return found


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--backend", choices=("cli", "python"), required=True)
    parser.add_argument("--duckdb", help="the duckdb command-line tool (cli backend)")
    parser.add_argument("--python-exe", default=sys.executable, help="a Python that has the duckdb package")
    parser.add_argument("--summary", help="append Markdown here (the job summary file)")
    parser.add_argument("--json", help="write every result here")
    args = parser.parse_args(argv)

    lines, problems, record = [], [], {"backend": args.backend}
    quiet = lambda _line: None  # noqa: E731

    base = run_once(args, print)
    record["baseline"] = base
    version = base["duckdb_version"]
    lines.append(f"### DuckDB {version}, {args.backend}, {sys.platform}\n")
    lines.append(f"Write lock: `{subprocess.run([sys.executable, '-I', str(SKILL_SCRIPTS / 'run_locked.py'), '--check'], capture_output=True, text=True).stdout.strip()}`\n")
    lines.append("| case | shipped sandbox | without the write lock |")
    lines.append("|---|---|---|")
    unlocked = run_once(args, quiet, lock="off")
    record["without_write_lock"] = unlocked
    for case in st.CASE_IDS:
        a = base["cases"].get(case, {"status": "not run", "detail": ""})
        b = unlocked["cases"].get(case, {"status": "not run", "detail": ""})
        lines.append(f"| {case} | {a['status']} {a['detail']} | {b['status']} {b['detail']} |")
        if a["status"] == "FAILED" or a["status"] == "not run":
            problems.append(f"baseline: {case} {a['status']}")
    if base.get("control_failed"):
        problems.append("baseline: the control read failed")

    lines.append("\n| protection removed | cases that must fail | result |")
    lines.append("|---|---|---|")
    record["mutations"] = {}
    for name, removed, settings, expected in mutations(args.backend):
        result = run_once(args, quiet, **settings)
        record["mutations"][name] = result
        still = [c for c in expected if result["cases"].get(c, {}).get("status") != "FAILED"]
        others = [c for c, v in result["cases"].items() if v["status"] == "FAILED" and c not in expected]
        verdict = "every one failed" if not still else "still held: " + ", ".join(still)
        if others:
            verdict += "; also failed: " + ", ".join(others)
        lines.append(f"| {removed} | {', '.join(expected)} | {verdict} |")
        if still:
            problems.append(f"mutation {name}: {', '.join(still)} still held")

    lines.append("\nWhat DuckDB itself does (recorded, not judged):\n")
    found = probes(args)
    record["probes"] = found
    for label, value in found.items():
        lines.append(f"- {label}: `{value}`")

    if problems:
        lines.append("\n**Problems:** " + "; ".join(problems))
    text = "\n".join(lines) + "\n"
    print(text)
    if args.summary:
        with open(args.summary, "a", encoding="utf-8") as fh:
            fh.write(text)
    if args.json:
        Path(args.json).write_text(json.dumps(record, indent=2) + "\n")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())

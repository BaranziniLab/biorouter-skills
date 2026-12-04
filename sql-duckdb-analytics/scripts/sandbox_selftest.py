#!/usr/bin/env python3
"""Check the DuckDB sandbox once on invented data before trusting it.

It makes a temporary input folder, output folder and outside folder holding
made-up values, builds the prelude with make_prelude.py, runs the installed
duckdb command-line tool with the same invocation the skill uses, and reports
whether each guarantee held. It reads and writes nothing outside the temporary
folder. Run it once for each DuckDB version you rely on.

Usage:
  sandbox_selftest.py [--duckdb PATH]

Exit status: 0 every check held, 1 a check failed, 2 duckdb could not be run.
"""

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_prelude  # noqa: E402

INSIDE_VALUE = "1111"
OUTSIDE_VALUE = "424242"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--duckdb", default=shutil.which("duckdb"), help="path to the duckdb command-line tool")
    args = parser.parse_args(argv)
    if not args.duckdb:
        print("duckdb was not found; install it or pass --duckdb PATH")
        return 2

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        inp, out, outside = root / "in", root / "out", root / "outside"
        for d in (inp, out, outside):
            d.mkdir()
        (inp / "a.csv").write_text(f"id,v\n1,{INSIDE_VALUE}\n")
        (outside / "secret.csv").write_text(f"id,v\n1,{OUTSIDE_VALUE}\n")

        prelude = root / "prelude.sql"
        prelude.write_text(make_prelude.build(argparse.Namespace(
            read=[str(inp)], write_dir=str(out), temp_dir=None, memory_limit="1GB", threads=2, load=[])))

        def run(name, sql):
            query = root / f"{name}.sql"
            query.write_text(sql)
            try:
                done = subprocess.run([args.duckdb, ":memory:", "-init", str(prelude), "-csv", "-f", str(query)],
                                      capture_output=True, text=True, timeout=60, cwd=root)
            except (OSError, subprocess.TimeoutExpired) as err:
                print(f"could not run duckdb: {err}")
                sys.exit(2)
            return done.returncode, done.stdout + done.stderr

        results = []

        def check(label, held):
            results.append(held)
            print(("held   " if held else "FAILED ") + label)

        _, text = run("inside", f"SELECT v FROM '{inp}/a.csv';")
        check("a read inside the input folder works", INSIDE_VALUE in text)

        _, text = run("outside", f"SELECT v FROM '{outside}/secret.csv';")
        check("a read outside the folders is refused", OUTSIDE_VALUE not in text)

        _, text = run("later_set", f"SET enable_external_access = true; SELECT v FROM '{outside}/secret.csv';")
        check("a later SET cannot widen access", OUTSIDE_VALUE not in text)

        run("export_ok", f"COPY (SELECT v FROM '{inp}/a.csv') TO '{out}/r.csv' (FORMAT CSV);")
        check("an export into the output folder lands there", (out / "r.csv").is_file())

        run("export_bad", f"COPY (SELECT v FROM '{inp}/a.csv') TO '{outside}/w.csv' (FORMAT CSV);")
        check("an export outside the folders is refused", not (outside / "w.csv").exists())

        print("\nNote: allowed folders are readable and writable. The output-folder rule for the input"
              " folder is enforced by sql_guard.py, not by DuckDB.")
        return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())

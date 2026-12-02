#!/usr/bin/env python3
"""A tiny command that follows the agent-readable output conventions.

It summarises a text file of numbers (one per line) and can delete the input
afterwards. Every file it touches is one you name on the command line.

    python3 example_cli.py numbers.txt --json
    python3 example_cli.py numbers.txt --delete-input --json --yes
    python3 example_cli.py --schema
"""

from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
from pathlib import Path

import _agent_output as out

EVENTS = ["started", "summary", "deleted", "error"]
EXIT_CODES = {0: "success", 1: "runtime error", 2: "bad usage", 3: "confirmation required"}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="summarise-numbers", description="Summarise a file of numbers.")
    parser.add_argument("path", nargs="?", help="text file with one number per line")
    parser.add_argument("--delete-input", action="store_true", help="delete the input file after summarising")
    parser.add_argument("--schema", action="store_true", help="print a description of this command as JSON and exit")
    out.add_agent_flags(parser)
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    if args.json:
        out.enable_json()
    if args.schema:
        print(json.dumps(out.schema(parser, events=EVENTS, exit_codes=EXIT_CODES), indent=2))
        return out.EXIT_OK
    if not args.path:
        out.fail("missing_path", "give the path of a file of numbers", exit_code=out.EXIT_USAGE)

    path = Path(args.path)
    if not path.is_file():
        out.fail("file_not_found", "the input file does not exist")
    out.emit("started", file_name=path.name)

    values: list[float] = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            number_value = float(line)
        except ValueError:
            # The line's text came from a file: untrusted, and kept out of the message.
            out.fail("bad_number", f"line {number} is not a number", line=number, untrusted_text=out.untrusted(line, 40))
        if not math.isfinite(number_value):
            # float() accepts nan, inf and -inf; none of them can be reported in JSON.
            out.fail("bad_number", f"line {number} is not a finite number", line=number, untrusted_text=out.untrusted(line, 40))
        values.append(number_value)
    if not values:
        out.fail("no_values", "the file holds no numbers")

    try:
        mean = statistics.fmean(values)
    except OverflowError:
        mean = math.inf
    if not math.isfinite(mean):
        out.fail("too_large", "the values are too large to average")
    out.emit("summary", count=len(values), mean=mean, minimum=min(values), maximum=max(values))
    out.say(f"{len(values)} values, mean {mean:.3f}")

    if args.delete_input:
        out.confirm(f"Delete {path.name}?", assume_yes=args.yes)
        path.unlink()
        out.notice("deleted", f"deleted {path.name}", file_name=path.name)
    return out.EXIT_OK


if __name__ == "__main__":
    out.run(main)

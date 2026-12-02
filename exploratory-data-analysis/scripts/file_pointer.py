#!/usr/bin/env python3
"""A compact pointer to a local data file that is too large, or too untrusted, to open.

Written for Biorouter. Made by the Baranzini Lab (Wanjun Gu, UCSF). The idea of
referencing a large file through a small description of it, and reading only
bounded slices afterwards, comes from the large-file skill of
ai4s-research/open-science (MIT); this code is new and follows the EDA safe local
I/O contract instead of that skill's open-ended reader.

The pointer holds the file's size, its registered format, and a description of its
shape taken from the first 256 KiB or from format metadata. It never holds a
value: no cell, no sample row, no sequence, no attribute, no extremum. Column
names are tokens unless --reveal-identifiers is given.

Unlike the other EDA tools it has no input size cap, because it never reads more
than the head of a text file or the metadata of a binary one. Every other rule of
the contract holds: a regular file inside --root, no symlink, no URL, no network.

HDF5 family files (.h5, .hdf5, .h5ad, .loom) pass the shared guard first
(check_hdf5_input.py, the same file the single-cell skill uses). A file that
names other files, through an external link, external storage or a virtual
dataset, is refused and nothing else is read from it.
"""

from __future__ import annotations

import argparse
import codecs
import csv
import io
from pathlib import Path
from typing import Any

from _capabilities import capability_for_path, validate_magic
from _common import (
    AGGREGATE_DISCLOSURE_NOTICE,
    DEFAULT_MAX_FILE_BYTES,
    MAX_COLUMNS,
    CliError,
    checked_input_file,
    display_identifier,
    emit_json,
    finite_number,
    run_cli,
    stable_token,
)
import check_hdf5_input

HEAD_BYTES = 256 * 1024
HEAD_ROWS = 200
MIN_ROWS_FOR_ESTIMATE = 20
HDF5_FAMILY = (".h5", ".hdf5", ".h5ad", ".loom")


def csv_pointer(path: Path, size: int, delimiter: str, reveal: bool) -> dict[str, Any]:
    with path.open("rb") as handle:
        chunk = handle.read(HEAD_BYTES)
    whole = size <= HEAD_BYTES
    text = codecs.getincrementaldecoder("utf-8-sig")().decode(chunk, final=whole)
    lines = text.splitlines(keepends=True)
    if not whole and lines:
        lines.pop()  # the last line was cut by the read
    if not lines:
        raise CliError("no complete line in the first 256 KiB; the file is not a usable table")
    try:
        rows = list(csv.reader(io.StringIO("".join(lines)), delimiter=delimiter, strict=True))
    except csv.Error as exc:
        raise CliError("the head of the table could not be parsed as UTF-8 CSV or TSV") from exc
    header, body = rows[0], rows[1 : 1 + HEAD_ROWS]
    if any(not name.strip() for name in header):
        raise CliError("the header holds an empty column name")
    if len(header) > MAX_COLUMNS:
        raise CliError(f"the table has more than the {MAX_COLUMNS}-column limit")
    columns: list[dict[str, Any]] = []
    for index, name in enumerate(header):
        cells = [row[index].strip() for row in body if len(row) == len(header)]
        present = [cell for cell in cells if cell]
        if not present:
            kind = "empty_in_head"
        elif all(finite_number(cell) is not None for cell in present):
            kind = "integer" if all(cell.lstrip("+-").isdigit() for cell in present) else "numeric"
        elif all(cell.casefold() in {"true", "false"} for cell in present):
            kind = "boolean"
        else:
            kind = "text"
        columns.append(
            {
                "column_id": display_identifier(name, kind="column", reveal_identifiers=reveal),
                "kind_in_head": kind,
                "empty_cells_in_head": len(cells) - len(present),
            }
        )
    ragged = sum(1 for row in body if len(row) != len(header))
    pointer: dict[str, Any] = {
        "pointer_type": "delimited_table_head",
        "delimiter": "tab" if delimiter == "\t" else "comma",
        "column_count": len(header),
        "columns": columns,
        "rows_in_head": len(body),
        "ragged_rows_in_head": ragged,
        "head_bytes_read": len(chunk),
    }
    head_lines = lines[1:]
    head_row_bytes = sum(len(line.encode("utf-8")) for line in head_lines)
    if not whole and len(head_lines) >= MIN_ROWS_FOR_ESTIMATE and head_row_bytes:
        header_bytes = len(lines[0].encode("utf-8"))
        pointer["estimated_rows"] = int((size - header_bytes) / (head_row_bytes / len(head_lines)))
        pointer["estimated_rows_is"] = "an estimate from the mean row length of the head, not a count"
    elif whole:
        pointer["rows_in_file"] = len(rows) - 1
    return pointer


def json_pointer(path: Path) -> dict[str, Any]:
    with path.open("rb") as handle:
        head = handle.read(4096).lstrip()
    kind = {b"{": "object", b"[": "array"}.get(head[:1], "other_or_scalar")
    return {"pointer_type": "json_top_level_kind_only", "top_level": kind, "document_parsed": False}


def npy_pointer(path: Path) -> dict[str, Any]:
    try:
        import numpy as np
    except ImportError:
        return {"pointer_type": "npy_header", "status": "numpy_not_installed", "header_read": False}
    try:
        with path.open("rb") as handle:
            version = np.lib.format.read_magic(handle)
            if version == (1, 0):
                shape, fortran, dtype = np.lib.format.read_array_header_1_0(handle)
            elif version == (2, 0):
                shape, fortran, dtype = np.lib.format.read_array_header_2_0(handle)
            else:
                raise CliError("this NPY format version is not read")
    except (OSError, ValueError, SyntaxError) as exc:
        raise CliError("the NPY header could not be read safely") from exc
    if dtype.hasobject:
        raise CliError("an NPY array of Python objects is refused")
    return {
        "pointer_type": "npy_header",
        "shape": [int(n) for n in shape],
        "dtype": str(dtype),
        "fortran_order": bool(fortran),
        "array_values_read": False,
    }


def hdf5_pointer(path: Path, suffix: str, reveal: bool) -> tuple[dict[str, Any], bool]:
    code, verdict = check_hdf5_input.check(str(path))
    pointer: dict[str, Any] = {
        "pointer_type": "hdf5_family_guarded",
        "guard": {key: verdict[key] for key in ("status", "links_checked", "reason", "problem_count") if key in verdict},
    }
    if code != 0:
        pointer["guard"]["problems_listed"] = len(verdict.get("problems", []))
        return pointer, False
    if suffix in {".h5", ".hdf5"}:
        from _structured import inspect_hdf5

        meta = inspect_hdf5(path, reveal_identifiers=reveal)
        datasets = [o for o in meta["objects"] if o["type"] == "dataset"]
        pointer["groups"] = sum(1 for o in meta["objects"] if o["type"] == "group")
        pointer["datasets"] = len(datasets)
        pointer["object_limit_reached"] = meta["object_limit_reached"]
        pointer["largest_datasets"] = [
            {
                "object_id": o["object_id"],
                "shape": o["shape"],
                "dtype": o["dtype"],
                "chunked": o["chunked"],
                "compressed": o["compressed"],
            }
            for o in sorted(datasets, key=lambda o: o.get("element_count") or 0, reverse=True)[:10]
        ]
        pointer["dataset_values_read"] = False
    else:
        pointer["note"] = (
            "The file names no other file. Its layout is a reference-only convention: read it with its own "
            "library (anndata, loompy) in a bounded way, never with a model or a pickle loader."
        )
    return pointer, True


def build_pointer(path: Path, reveal: bool) -> tuple[dict[str, Any], bool]:
    capability = capability_for_path(path)
    suffix = capability["suffix"]
    size = path.stat().st_size
    report: dict[str, Any] = {
        "file": {
            "file_id": stable_token(str(path), kind="file"),
            "basename": display_identifier(path.name, kind="filename", reveal_identifiers=reveal),
            "size_bytes": size,
            "full_path_emitted": False,
            "within_default_analysis_cap": size <= DEFAULT_MAX_FILE_BYTES,
        },
        "capability": {"suffix": suffix, "format": capability["format"], "tier": capability["tier"]},
        "content_values_emitted": False,
    }
    ok = True
    if suffix in HDF5_FAMILY:
        if suffix in {".h5", ".hdf5"}:
            validate_magic(path, suffix)
        pointer, ok = hdf5_pointer(path, suffix, reveal)
    elif capability["tier"] != "automated_core" and suffix not in {".npy"}:
        pointer = {
            "pointer_type": "size_and_format_only",
            "note": "No metadata reader is bundled for this format; follow the reference named in the capability matrix.",
            "reference": capability.get("reference"),
        }
    elif suffix == ".csv":
        pointer = csv_pointer(path, size, ",", reveal)
    elif suffix == ".tsv":
        pointer = csv_pointer(path, size, "\t", reveal)
    elif suffix == ".json":
        pointer = json_pointer(path)
    else:
        validate_magic(path, suffix)
        pointer = npy_pointer(path)
    report["pointer"] = pointer
    report["next_steps"] = (
        "Work from this pointer. To look closer, run a bounded tool on a derived, smaller copy inside the root "
        "(a documented stratified sample, or the columns you need), or read named slices with the file's own library. "
        "Never load the whole file into a conversation."
    )
    return report, ok


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=f"Compact, value-free pointer to a local data file of any size. {AGGREGATE_DISCLOSURE_NOTICE}"
    )
    parser.add_argument("input", help="Local data file inside --root")
    parser.add_argument("--root", default=".", help="Existing local directory that bounds all paths")
    parser.add_argument("--reveal-identifiers", action="store_true", help="Emit sanitized column and object names instead of tokens")
    parser.add_argument("--output", help="Optional local .json output path inside --root")
    parser.add_argument("--force", action="store_true")
    return parser


def _main() -> None:
    args = build_parser().parse_args()
    path = checked_input_file(args.input, root=args.root, allow_larger=True)
    report, ok = build_pointer(path, args.reveal_identifiers)
    emit_json({"schema_version": "1.1", "analysis": report}, output=args.output, root=args.root, force=args.force)
    if not ok:
        raise CliError("the file names other files and was not read; see the guard report")


def main() -> int:
    return run_cli(_main)


if __name__ == "__main__":
    raise SystemExit(main())

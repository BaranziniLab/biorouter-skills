"""Shared reading helpers for the network-analysis scripts.

Standard library plus NetworkX, NumPy and SciPy. Nothing here touches the network, runs
code from a file, or loads serialised Python objects. Only delimited text is accepted.
"""
from __future__ import annotations

import csv
import math
import os
import sys

MAX_EDGES_DEFAULT = 2_000_000
MAX_BYTES_DEFAULT = 512 * 1024 * 1024


class InputError(Exception):
    """A problem with a named input file that the person can fix."""


def require_networkx():
    try:
        import networkx as nx  # noqa: PLC0415
    except ImportError as exc:  # pragma: no cover - exercised only without NetworkX
        raise InputError(
            "NetworkX is not installed. Install it in an environment you control, for example "
            "'uv pip install \"networkx>=3.4\"', then run the script again."
        ) from exc
    return nx


def _delimiter(path: str, forced: str | None) -> str:
    if forced:
        return {"tab": "\t", "comma": ",", "space": " "}.get(forced, forced)
    lower = path.lower()
    if lower.endswith((".tsv", ".tab", ".txt")):
        return "\t"
    return ","


def _check_file(path: str, max_bytes: int) -> None:
    if not os.path.isfile(path):
        raise InputError(f"{path} is not a regular file")
    size = os.path.getsize(path)
    if size > max_bytes:
        raise InputError(f"{path} is {size} bytes, over the {max_bytes} byte limit; pass --max-bytes to raise it")


def read_edge_rows(path, *, delimiter=None, max_edges=MAX_EDGES_DEFAULT, max_bytes=MAX_BYTES_DEFAULT):
    """Return (rows, header_info). Each row is (source, target, weight_text_or_None, line_number).

    The first line must be a header that names a source and a target column. Accepted names:
    source/target, from/to, a/b, node1/node2, protein1/protein2, gene1/gene2, u/v. An optional
    weight column is named weight, score, w, or combined_score.
    """
    _check_file(path, max_bytes)
    delim = _delimiter(path, delimiter)
    rows = []
    with open(path, newline="", encoding="utf-8-sig") as handle:
        reader = csv.reader(handle, delimiter=delim)
        try:
            header = next(reader)
        except StopIteration as exc:
            raise InputError(f"{path} is empty") from exc
        names = [h.strip().lower() for h in header]
        pairs = [("source", "target"), ("from", "to"), ("a", "b"), ("node1", "node2"),
                 ("protein1", "protein2"), ("gene1", "gene2"), ("u", "v")]
        src_i = tgt_i = None
        for s, t in pairs:
            if s in names and t in names:
                src_i, tgt_i = names.index(s), names.index(t)
                break
        if src_i is None:
            raise InputError(
                f"{path}: the header {header!r} has no recognised source and target columns "
                "(source/target, from/to, a/b, node1/node2, protein1/protein2, gene1/gene2, u/v)"
            )
        w_i = None
        for cand in ("weight", "score", "w", "combined_score"):
            if cand in names:
                w_i = names.index(cand)
                break
        for line_no, rec in enumerate(reader, start=2):
            if not rec or all(not c.strip() for c in rec):
                continue
            if len(rec) <= max(src_i, tgt_i) or (w_i is not None and len(rec) <= w_i):
                raise InputError(f"{path} line {line_no}: too few columns")
            rows.append((rec[src_i].strip(), rec[tgt_i].strip(),
                         rec[w_i].strip() if w_i is not None else None, line_no))
            if len(rows) > max_edges:
                raise InputError(f"{path} has more than {max_edges} edge rows; pass --max-edges to raise the limit")
    return rows, {"delimiter": delim, "weight_column": names[w_i] if w_i is not None else None}


def read_id_list(path, *, max_bytes=64 * 1024 * 1024, max_ids=1_000_000):
    """One identifier per line. A first column is used when a line has tabs or commas. # starts a comment."""
    _check_file(path, max_bytes)
    ids, seen = [], set()
    with open(path, encoding="utf-8-sig") as handle:
        for line in handle:
            text = line.split("#", 1)[0].strip()
            if not text:
                continue
            token = text.replace(",", "\t").split("\t")[0].strip()
            if token.lower() in {"id", "node", "gene", "protein", "name"} and not ids:
                continue
            if token and token not in seen:
                seen.add(token)
                ids.append(token)
            if len(ids) > max_ids:
                raise InputError(f"{path} lists more than {max_ids} identifiers")
    return ids


def parse_weight(text):
    """Return (value, problem). problem is None, 'missing', 'not a number' or 'not finite'."""
    if text is None or text == "":
        return None, "missing"
    try:
        value = float(text)
    except ValueError:
        return None, "not a number"
    if not math.isfinite(value):
        return None, "not finite"
    return value, None


def load_simple_graph(path, *, directed=False, delimiter=None, weighted=False,
                      max_edges=MAX_EDGES_DEFAULT, max_bytes=MAX_BYTES_DEFAULT, drop_self_loops=True):
    """Build a simple Graph or DiGraph and a report of what was collapsed or dropped.

    Repeated rows for the same pair keep the largest weight and are counted. Self-loops are dropped
    and counted unless drop_self_loops is False. Weights are validated only when weighted is True.
    """
    nx = require_networkx()
    rows, info = read_edge_rows(path, delimiter=delimiter, max_edges=max_edges, max_bytes=max_bytes)
    G = nx.DiGraph() if directed else nx.Graph()
    report = {"rows": len(rows), "self_loops_dropped": 0, "repeated_pairs": 0,
              "bad_weights": 0, "weight_column": info["weight_column"]}
    for u, v, wtext, line_no in rows:
        if not u or not v:
            raise InputError(f"{path} line {line_no}: an empty node identifier")
        if u == v:
            report["self_loops_dropped"] += 1
            if drop_self_loops:
                G.add_node(u)
                continue
        weight = 1.0
        if weighted:
            weight, problem = parse_weight(wtext)
            if problem:
                report["bad_weights"] += 1
                raise InputError(f"{path} line {line_no}: weight {wtext!r} is {problem}")
        if G.has_edge(u, v):
            report["repeated_pairs"] += 1
            if weighted and weight > G[u][v].get("weight", 1.0):
                G[u][v]["weight"] = weight
            continue
        if weighted:
            G.add_edge(u, v, weight=weight)
        else:
            G.add_edge(u, v)
    return G, report


def emit(result, out=None, force=False):
    import json  # noqa: PLC0415
    text = json.dumps(result, indent=2, sort_keys=False, default=str)
    if out:
        if os.path.exists(out) and not force:
            raise InputError(f"{out} exists; pass --force to overwrite it")
        with open(out, "w", encoding="utf-8") as handle:
            handle.write(text + "\n")
    else:
        sys.stdout.write(text + "\n")


def run(main):
    """Run a script's main, turning InputError into a plain message and exit status 2."""
    try:
        return main()
    except InputError as exc:
        sys.stderr.write(f"error: {exc}\n")
        return 2

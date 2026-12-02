#!/usr/bin/env python3
"""A small linter for numerical and reproducibility patterns in Python research code.

    python3 science_lint.py PATH [PATH ...] [--json] [--fail-on-findings]

PATH is a .py file or a folder (searched for .py files, skipping hidden folders and
common environment folders). It reads the code with the standard library `ast`
module, never imports or runs it, and prints one line per finding:

    path:line  SLnn  message

Every finding is a pattern that is often wrong, not a proof that the code is wrong.
A clean run says nothing about whether the code is correct. Written for Biorouter; it needs
only the Python 3 standard library.

Rules
  SL01  exact comparison of a float literal with == or !=
  SL02  global random state: np.random.seed or a module-level numpy.random draw
  SL03  a matrix inverse (linalg.inv) where a solve is meant
  SL04  a product of densities, or log of a sum of exponentials, written naively
  SL05  an optimiser result used in a file that never reads a success flag
  SL06  a bare `except:` or an `except` that only passes
  SL07  log(1 + x) or exp(x) - 1 where log1p or expm1 is meant
  SL08  fillna(0) or fillna(False): a missing value turned into a neutral value
"""
from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

SKIP_DIRS = {".git", ".hg", ".svn", "__pycache__", "node_modules", ".venv", "venv", "env", ".tox", ".mypy_cache", "site-packages", "build", "dist"}

LEGACY_DRAWS = {
    "rand", "randn", "random", "random_sample", "randint", "normal", "uniform", "choice",
    "shuffle", "permutation", "binomial", "poisson", "exponential", "gamma", "beta", "standard_normal",
}
# Only the functions that return a result object with .success are listed; curve_fit and fsolve return tuples.
NEEDS_SUCCESS = {"minimize", "minimize_scalar", "least_squares", "root", "basinhopping", "differential_evolution"}


def dotted(node: ast.AST) -> str:
    """The dotted name of an attribute chain such as np.random.seed, or ''."""
    parts: list[str] = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
        return ".".join(reversed(parts))
    return ""


def last(name: str) -> str:
    return name.rsplit(".", 1)[-1]


def is_float_literal(node: ast.AST) -> bool:
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        node = node.operand
    return isinstance(node, ast.Constant) and isinstance(node.value, float)


def is_const(node: ast.AST, value: object) -> bool:
    return isinstance(node, ast.Constant) and node.value == value and not isinstance(node.value, bool)


def calls_named(node: ast.AST, names: set[str]) -> bool:
    for sub in ast.walk(node):
        if isinstance(sub, ast.Call) and last(dotted(sub.func)) in names:
            return True
    return False


class Linter(ast.NodeVisitor):
    def __init__(self, source: str) -> None:
        self.findings: list[tuple[int, str, str]] = []
        self.source = source
        self.reads_success = ".success" in source or "'success'" in source or '"success"' in source

    def add(self, node: ast.AST, rule: str, message: str) -> None:
        self.findings.append((getattr(node, "lineno", 0), rule, message))

    def visit_Compare(self, node: ast.Compare) -> None:
        operands = [node.left, *node.comparators]
        for op, a, b in zip(node.ops, operands, operands[1:]):
            if isinstance(op, (ast.Eq, ast.NotEq)) and (is_float_literal(a) or is_float_literal(b)):
                self.add(node, "SL01", "float compared with == or !=; compare within a tolerance derived from the numerics (math.isclose, numpy.isclose)")
                break
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        name = dotted(node.func)
        tail = node.func.attr if isinstance(node.func, ast.Attribute) else (node.func.id if isinstance(node.func, ast.Name) else "")
        parts = name.split(".")
        if name in {"np.random.seed", "numpy.random.seed", "random.seed"}:
            self.add(node, "SL02", "global random state; use a local generator such as numpy.random.default_rng(seed) and pass it on")
        elif len(parts) == 3 and parts[0] in {"np", "numpy"} and parts[1] == "random" and tail in LEGACY_DRAWS:
            self.add(node, "SL02", f"{name} draws from numpy's global random state; draw from a local generator instead")
        if name.endswith("linalg.inv") or name == "inv":
            self.add(node, "SL03", "matrix inverse; solve the system instead (numpy.linalg.solve), and check the condition number")
        if tail in {"prod", "product"} and any(calls_named(a, {"pdf", "pmf", "exp"}) for a in node.args):
            self.add(node, "SL04", "a product of densities or exponentials underflows; sum log-densities (logpdf) instead")
        if tail == "log" and node.args and calls_named(node.args[0], {"sum", "nansum"}) and calls_named(node.args[0], {"exp"}):
            self.add(node, "SL04", "log of a sum of exponentials overflows; use scipy.special.logsumexp")
        if tail == "log" and node.args and isinstance(node.args[0], ast.BinOp) and isinstance(node.args[0].op, ast.Add):
            b = node.args[0]
            if is_const(b.left, 1) or is_const(b.right, 1):
                self.add(node, "SL07", "log(1 + x) loses precision for small x; use log1p")
        if tail == "fillna" and node.args and (is_const(node.args[0], 0) or is_const(node.args[0], False)):
            self.add(node, "SL08", "fillna(0) turns a missing value into zero, which reads as a measurement; keep it missing or state why zero is right")
        if tail in NEEDS_SUCCESS and not self.reads_success:
            self.add(node, "SL05", f"{tail} result used in a file that never reads a success flag; check result.success and result.message")
        self.generic_visit(node)

    def visit_BinOp(self, node: ast.BinOp) -> None:
        if isinstance(node.op, ast.Sub) and is_const(node.right, 1) and isinstance(node.left, ast.Call) and last(dotted(node.left.func)) == "exp":
            self.add(node, "SL07", "exp(x) - 1 loses precision for small x; use expm1")
        self.generic_visit(node)

    def visit_ExceptHandler(self, node: ast.ExceptHandler) -> None:
        only_pass = all(isinstance(s, ast.Pass) for s in node.body)
        if node.type is None:
            self.add(node, "SL06", "bare except swallows every error, including interrupts; catch the narrowest error and say what it means")
        elif only_pass:
            self.add(node, "SL06", "except that only passes; a failure becomes a silent success")
        self.generic_visit(node)


def lint_source(source: str) -> list[tuple[int, str, str]]:
    tree = ast.parse(source)
    linter = Linter(source)
    linter.visit(tree)
    return sorted(set(linter.findings))


def files_under(paths: list[str]) -> tuple[list[Path], int]:
    """The Python files to read, and how many named paths do not exist."""
    out: list[Path] = []
    missing = 0
    for p in map(Path, paths):
        if p.is_dir():
            for f in sorted(p.rglob("*.py")):
                if not any(part in SKIP_DIRS or part.startswith(".") for part in f.relative_to(p).parts[:-1]):
                    out.append(f)
        elif p.is_file():
            out.append(p)
        else:
            missing += 1
            print(f"science_lint: no such file or folder: {p}", file=sys.stderr)
    return out, missing


def main(argv: list[str]) -> int:
    as_json = "--json" in argv
    fail = "--fail-on-findings" in argv
    paths = [a for a in argv if not a.startswith("--")]
    if not paths:
        print(__doc__)
        return 2
    results = []
    files, unreadable = files_under(paths)
    if not files and not unreadable:
        print("science_lint: no Python files found under the given paths; nothing was scanned", file=sys.stderr)
        return 2
    for f in files:
        try:
            found = lint_source(f.read_text(encoding="utf-8"))
        except (SyntaxError, UnicodeDecodeError, OSError) as e:
            unreadable += 1
            print(f"science_lint: could not read {f}: {e}", file=sys.stderr)
            continue
        for line, rule, message in found:
            results.append({"path": str(f), "line": line, "rule": rule, "message": message})
    if as_json:
        print(json.dumps({"findings": results, "unreadable_files": unreadable, "note": "A clean run says nothing about whether the code is correct."}, indent=2))
    else:
        for r in results:
            print(f"{r['path']}:{r['line']}  {r['rule']}  {r['message']}")
        print(f"{len(results)} finding(s), {unreadable} unreadable file(s). A clean run says nothing about whether the code is correct.")
    if unreadable:
        return 2
    return 1 if (fail and results) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

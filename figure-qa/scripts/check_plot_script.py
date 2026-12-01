# From neuromechanist/research-skills plugins/figures/agents/figure-qa-scripts/check_plot_script.py (BSD-3-Clause), commit 1bbc8382711. See LICENSE-UPSTREAM.
"""Static analysis on a Python plot script (matplotlib / seaborn / plotly / plotnine).

Looks at the source of a script (no execution) and reports:
- Which plotting library is used
- Whether font sizes set in rcParams meet the journal minimum
- Statically visible savefig settings for comparison with the intended export
- A library recommendation when the script uses matplotlib but the chart type
  matches a row in the plot-library decision tree

Run from anywhere:

    uv run python check_plot_script.py SCRIPT.py [--journal nature]

Emits a single JSON document on stdout. Exit 0 clean, 1 issues, 2 IO/parse error.

This is deliberately a string-and-AST scan, not a runtime execution. The agent
runs the script separately if it needs to actually render the plot.
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from pathlib import Path
from typing import Any


def _load_journal_specs() -> dict[str, dict[str, Any]]:
    """Read the one journal-spec data file, references/journal-specs.json."""
    path = Path(__file__).resolve().parent.parent / "references" / "journal-specs.json"
    try:
        return json.loads(path.read_text(encoding="utf-8"))["venues"]
    except (OSError, ValueError, KeyError):
        return {}


_JOURNAL_SPECS = _load_journal_specs()

JOURNAL_MIN_PT: dict[str, float] = {
    name: float(spec["min_pt"]) for name, spec in _JOURNAL_SPECS.items()
}

LIBRARY_IMPORTS = {
    "matplotlib": ("matplotlib", "matplotlib.pyplot", "pylab"),
    "seaborn": ("seaborn",),
    "plotly": ("plotly", "plotly.express", "plotly.graph_objects", "plotly.graph_objs"),
    "plotnine": ("plotnine",),
    "ggplot2": ("rpy2",),  # rpy2 + ggplot2
    "pyvista": ("pyvista",),
}


def _detect_libraries(tree: ast.AST) -> list[str]:
    """Walk the AST and return every plotting library detected by import."""
    detected: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                for lib, names in LIBRARY_IMPORTS.items():
                    if alias.name in names:
                        detected.add(lib)
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                for lib, names in LIBRARY_IMPORTS.items():
                    if node.module in names:
                        detected.add(lib)
    return sorted(detected)


def _is_rcparams_target(receiver: ast.AST) -> bool:
    """True when receiver looks like rcParams (e.g., plt.rcParams or matplotlib.rcParams)."""
    if isinstance(receiver, ast.Attribute):
        return receiver.attr == "rcParams"
    if isinstance(receiver, ast.Name):
        return receiver.id == "rcParams"
    return False


_SANS_FAMILY_HINTS = ("sans-serif", "sans serif", "arial", "helvetica", "dejavu sans", "calibri", "verdana")
# A LaTeX sans face is selected only by a package or a default-family command in a
# string the script passes to LaTeX. A font name in rcParams or a comment does not count.
_LATEX_SANS_PATTERN = re.compile(
    r"\\usepackage(?:\[[^\]]*\])?\{[^}]*\b(?:helvet|sansmath|arev|cmbright|sfmath|biolinum|tgheros|fouriernc)\b[^}]*\}"
    r"|\\renewcommand\s*\{?\\familydefault\}?\s*\{?\\sfdefault\}?"
    r"|\\sffamily\b",
    re.I,
)


def _const_or_none(node: ast.AST | None) -> Any:
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, (ast.List, ast.Tuple)):
        return [_const_or_none(e) for e in node.elts]
    return None


def _find_rc_settings(tree: ast.AST) -> dict[str, Any]:
    """Collect literal values of text.usetex and the font family keys.

    Reads rcParams["key"] = v, rcParams.update({...}) and rc("group", key=v).
    A value that is not a literal is left out, so a dynamic setting is never
    guessed at.
    """
    found: dict[str, Any] = {}
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Assign)
            and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Subscript)
            and isinstance(node.targets[0].slice, ast.Constant)
            and isinstance(node.targets[0].slice.value, str)
            and _is_rcparams_target(node.targets[0].value)
        ):
            value = _const_or_none(node.value)
            if value is not None:
                found[node.targets[0].slice.value] = value
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if (
                node.func.attr == "update"
                and node.args
                and isinstance(node.args[0], ast.Dict)
                and _is_rcparams_target(node.func.value)
            ):
                for k, v in zip(node.args[0].keys, node.args[0].values):
                    if isinstance(k, ast.Constant) and isinstance(k.value, str):
                        value = _const_or_none(v)
                        if value is not None:
                            found[k.value] = value
            elif (
                node.func.attr == "rc"
                and node.args
                and isinstance(node.args[0], ast.Constant)
                and isinstance(node.args[0].value, str)
            ):
                group = node.args[0].value
                for kw in node.keywords:
                    if kw.arg:
                        value = _const_or_none(kw.value)
                        if value is not None:
                            found[f"{group}.{kw.arg}"] = value
    return found


def _usetex_with_sans(tree: ast.AST, source: str) -> dict[str, Any] | None:
    """Report text.usetex=True together with a sans family and no LaTeX sans package.

    With usetex on, labels are typeset by LaTeX in its own default font, so the
    sans family named in rcParams does not apply to them unless the preamble
    switches LaTeX to a sans face.
    """
    settings = _find_rc_settings(tree)
    if settings.get("text.usetex") is not True:
        return None
    families = settings.get("font.family")
    if isinstance(families, str):
        families = [families]
    families = [str(f).lower() for f in (families or [])]
    if not any(any(h in f for h in _SANS_FAMILY_HINTS) for f in families):
        return None
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Constant)
            and isinstance(node.value, str)
            and _LATEX_SANS_PATTERN.search(node.value)
        ):
            return None
    return {
        "kind": "usetex_with_sans_family",
        "font_family": families,
        "note": (
            "text.usetex is on, so LaTeX typesets the text in its own font and the sans "
            "family named here does not apply unless the LaTeX preamble selects a sans face. "
            "Render the figure and check that the lettering matches the journal's font."
        ),
    }


# Font-size-like rcParam keys whose values matter for journal compliance.
_FONT_SIZE_KEYS = (
    "font.size",
    "axes.labelsize",
    "axes.titlesize",
    "xtick.labelsize",
    "ytick.labelsize",
    "legend.fontsize",
    "legend.title_fontsize",
)


def _find_rcparam_font_sizes(
    tree: ast.AST,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Find rcParams.update({...}) and rcParams['key'] = N assignments.

    Returns (findings, skipped). Findings have a numeric pt value; skipped records
    assignments whose RHS could not be resolved statically (variable, expression).
    Only assignments on an actual rcParams target are considered, so a stray
    `my_dict.update({"font.size": 8})` does not produce a spurious finding.
    """
    findings: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []
    for node in ast.walk(tree):
        # rcParams.update({"font.size": 9, ...})
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "update"
            and node.args
            and isinstance(node.args[0], ast.Dict)
            and _is_rcparams_target(node.func.value)
        ):
            for k, v in zip(node.args[0].keys, node.args[0].values):
                if not (isinstance(k, ast.Constant) and isinstance(k.value, str)):
                    continue
                if not any(fk in k.value for fk in _FONT_SIZE_KEYS):
                    continue
                if isinstance(v, ast.Constant) and isinstance(v.value, (int, float)):
                    findings.append({"key": k.value, "pt": float(v.value)})
                else:
                    skipped.append(
                        {
                            "key": k.value,
                            "reason": "dynamic value not evaluated statically",
                        }
                    )
        # rcParams["font.size"] = 9
        if (
            isinstance(node, ast.Assign)
            and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Subscript)
            and isinstance(node.targets[0].slice, ast.Constant)
            and isinstance(node.targets[0].slice.value, str)
            and _is_rcparams_target(node.targets[0].value)
        ):
            key = node.targets[0].slice.value
            if not any(fk in key for fk in _FONT_SIZE_KEYS):
                continue
            if isinstance(node.value, ast.Constant) and isinstance(
                node.value.value, (int, float)
            ):
                findings.append({"key": key, "pt": float(node.value.value)})
            else:
                skipped.append(
                    {"key": key, "reason": "dynamic value not evaluated statically"}
                )
    return findings, skipped


def _savefig_kwargs(tree: ast.AST) -> list[dict[str, Any]]:
    """Find every .savefig(...) call and capture the transparent / bbox_inches kwargs.
    Records `_has_kwargs_spread` when keyword arguments may come from a spread.
    """
    findings = []
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "savefig"
        ):
            kwargs: dict[str, Any] = {}
            for kw in node.keywords:
                if kw.arg is None:
                    # **spread argument; we can't statically resolve its contents.
                    kwargs["_has_kwargs_spread"] = True
                    continue
                if kw.arg in ("transparent", "bbox_inches", "dpi", "format"):
                    if isinstance(kw.value, ast.Constant):
                        kwargs[kw.arg] = kw.value.value
                    else:
                        # Variable / expression value; can't evaluate statically.
                        kwargs.setdefault("_dynamic", []).append(kw.arg)
            findings.append(kwargs)
    return findings


def _recommend_library(libs: list[str], source: str) -> str | None:
    """If the script uses matplotlib directly for a chart type that has a
    better-defaults library, return a recommendation string."""
    if "matplotlib" not in libs:
        return None
    if any(lib in libs for lib in ("seaborn", "plotnine", "plotly")):
        # Already using a higher-level wrapper alongside matplotlib; no rec.
        return None
    src = source.lower()
    if any(
        token in src
        for token in (".boxplot", ".violinplot", ".regplot", "regression", "facet")
    ):
        return (
            "matplotlib used for a statistical plot (box/violin/regression/facet). "
            "Consider seaborn for better defaults and less code."
        )
    if "ggplot" in src or "geom_" in src:
        return (
            "ggplot-style API used via matplotlib. Consider plotnine for the same grammar "
            "without the R bridge."
        )
    return None


def check_plot_script(script_path: Path, journal: str | None) -> dict[str, Any]:
    source = script_path.read_text()
    tree = ast.parse(source, filename=str(script_path))

    libs = _detect_libraries(tree)
    rcparams, rcparams_skipped = _find_rcparam_font_sizes(tree)
    savefigs = _savefig_kwargs(tree)
    rec = _recommend_library(libs, source)

    issues: list[dict[str, Any]] = []
    if journal:
        min_pt = JOURNAL_MIN_PT.get(journal.lower())
        if min_pt is None:
            issues.append({"kind": "unknown_journal", "journal": journal})
        else:
            for r in rcparams:
                if r["pt"] < min_pt:
                    issues.append(
                        {
                            "kind": "font_size_below_journal",
                            "key": r["key"],
                            "pt": r["pt"],
                            "minimum_pt": min_pt,
                        }
                    )

    usetex_note = _usetex_with_sans(tree, source)
    if usetex_note:
        issues.append(usetex_note)

    return {
        "input": str(script_path),
        "libraries_detected": libs,
        "rcparam_font_sizes": rcparams,
        "rcparam_font_sizes_skipped": rcparams_skipped,
        "savefig_calls": savefigs,
        "library_recommendation": rec,
        "issues": issues,
        "summary": {"issue_count": len(issues)},
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Static analysis on a Python plot script."
    )
    parser.add_argument("script", type=Path, help="Python script to inspect")
    parser.add_argument(
        "--journal",
        choices=sorted(JOURNAL_MIN_PT) or ["generic"],
        help="Target journal (sets font-size minimum).",
    )
    args = parser.parse_args(argv)

    if not args.script.exists():
        print(f"error: script not found: {args.script}", file=sys.stderr)
        return 2
    if args.script.suffix == ".ipynb":
        print(
            "error: .ipynb not supported directly. Extract code cells first, e.g.:\n"
            '  uv run --with nbformat python -c "import nbformat,sys; '
            "nb=nbformat.read(sys.argv[1],as_version=4); "
            "print('\\n'.join(c.source for c in nb.cells if c.cell_type=='code'))\" "
            f"{args.script} > /tmp/extracted.py\n"
            "then run check_plot_script.py on /tmp/extracted.py.",
            file=sys.stderr,
        )
        return 2
    try:
        report = check_plot_script(args.script, args.journal)
    except SyntaxError as exc:
        print(f"error: SyntaxError in '{args.script}': {exc}", file=sys.stderr)
        return 2
    except UnicodeDecodeError as exc:
        print(
            f"error: could not decode '{args.script}' with default encoding: {exc}\n"
            "hint: re-save the file as UTF-8.",
            file=sys.stderr,
        )
        return 2
    except OSError as exc:
        print(f"error: could not read '{args.script}': {exc}", file=sys.stderr)
        return 2

    json.dump(report, sys.stdout, indent=2)
    print(file=sys.stdout)
    if report["issues"]:
        print(f"check_plot_script: {len(report['issues'])} issue(s).", file=sys.stderr)
        return 1
    print("check_plot_script: clean.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())

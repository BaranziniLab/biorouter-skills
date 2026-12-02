from __future__ import annotations

import argparse
import json
import re
import uuid
from pathlib import Path
from typing import Any

# nbformat 4.5 cell ids: 1 to 64 characters from letters, digits, "-" and "_".
CELL_ID_PATTERN = re.compile(r"[a-zA-Z0-9_-]{1,64}")


def slugify(text: str) -> str:
    lowered = text.strip().lower()
    cleaned = re.sub(r"[^a-z0-9]+", "-", lowered)
    collapsed = re.sub(r"-+", "-", cleaned).strip("-")
    return collapsed or "notebook"


def load_template(skill_dir: Path, kind: str) -> dict[str, Any]:
    asset_name = "experiment-template.ipynb" if kind == "experiment" else "tutorial-template.ipynb"
    template_path = skill_dir / "assets" / asset_name
    if not template_path.exists():
        raise SystemExit(f"Missing template: {template_path}")
    with template_path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise SystemExit(f"Unexpected template shape: {template_path}")
    return data


def update_title(notebook: dict[str, Any], kind: str, title: str) -> None:
    prefix = "Experiment" if kind == "experiment" else "Tutorial"
    expected = f"# {prefix}: {title}\n"

    cells = notebook.get("cells")
    if not isinstance(cells, list) or not cells:
        raise SystemExit("Template notebook has no cells")

    first_cell = cells[0]
    if not isinstance(first_cell, dict) or first_cell.get("cell_type") != "markdown":
        raise SystemExit("Template notebook must start with a markdown title cell")

    source = first_cell.get("source", [])
    if isinstance(source, str):
        source_lines = [source]
    elif isinstance(source, list):
        source_lines = [str(line) for line in source]
    else:
        source_lines = []

    if source_lines:
        source_lines[0] = expected
    else:
        source_lines = [expected]

    first_cell["source"] = source_lines

    metadata = notebook.setdefault("metadata", {})
    if not isinstance(metadata, dict):
        raise SystemExit("Notebook metadata must be a mapping")

    language_info = metadata.setdefault("language_info", {})
    if isinstance(language_info, dict):
        language_info.setdefault("name", "python")
        language_info.setdefault("version", "3.12")


def ensure_cell_ids(notebook: dict[str, Any]) -> None:
    """Give every cell a valid id that is unique in the notebook (nbformat 4.5).

    Valid ids that are not yet taken are kept, so an edited notebook keeps its
    existing ids; a missing, malformed or repeated id is replaced with a new one.
    """
    cells = notebook.get("cells")
    if not isinstance(cells, list):
        raise SystemExit("Notebook cells must be a list")
    taken: set[str] = set()
    for cell in cells:
        if not isinstance(cell, dict):
            raise SystemExit("Every notebook cell must be a mapping")
        cell_id = cell.get("id")
        if not (isinstance(cell_id, str) and CELL_ID_PATTERN.fullmatch(cell_id) and cell_id not in taken):
            cell_id = uuid.uuid4().hex[:8]
            while cell_id in taken:
                cell_id = uuid.uuid4().hex[:8]
            cell["id"] = cell_id
        taken.add(cell_id)

    # Cell ids are part of nbformat 4.5; record at least that minor version.
    notebook["nbformat"] = 4
    minor = notebook.get("nbformat_minor")
    if not isinstance(minor, int) or minor < 5:
        notebook["nbformat_minor"] = 5


def default_output(title: str) -> Path:
    """The notebook goes to the current working folder, the person's project."""
    return Path.cwd() / f"{slugify(title)}.ipynb"


def is_inside(path: Path, folder: Path) -> bool:
    return path == folder or folder in path.parents


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Scaffold a Jupyter notebook for experiments or tutorials.")
    parser.add_argument(
        "--kind",
        choices=["experiment", "tutorial"],
        default="experiment",
        help="Notebook style to scaffold (default: experiment).",
    )
    parser.add_argument(
        "--title",
        required=True,
        help="Human-readable notebook title used in the first markdown cell.",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="Output path for the notebook. Defaults to <slug>.ipynb in the current working folder.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite the output file if it already exists.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    script_path = Path(__file__).resolve()
    skill_dir = script_path.parents[1]

    notebook = load_template(skill_dir, args.kind)
    update_title(notebook, args.kind, args.title)
    ensure_cell_ids(notebook)

    out_path = args.out or default_output(args.title)
    out_path = out_path.resolve()

    if is_inside(out_path, skill_dir):
        raise SystemExit(
            f"Refusing to write inside the skill folder ({skill_dir}); "
            "run from the project folder or pass --out with a project path."
        )

    if out_path.exists() and not args.force:
        raise SystemExit(f"Refusing to overwrite existing file without --force: {out_path}")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as f:
        json.dump(notebook, f, indent=2)
        f.write("\n")

    print(f"Wrote {out_path} using kind={args.kind}.")


if __name__ == "__main__":
    main()

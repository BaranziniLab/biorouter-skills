# Notebook Structure

Jupyter notebooks are JSON documents with this high-level shape:

- `nbformat` and `nbformat_minor`
- `metadata`
- `cells` (a list of markdown and code cells)

When editing `.ipynb` files programmatically:

- Preserve `nbformat` and `nbformat_minor` from the template.
- Keep `cells` as an ordered list; do not reorder unless intentional.
- For code cells, set `execution_count` to `null` when unknown.
- For code cells, set `outputs` to an empty list when scaffolding.
- For markdown cells, keep `cell_type="markdown"` and `metadata={}`.
- In nbformat 4.5 and later every cell has an `id`: 1 to 64 characters from letters, digits, `-` and `_`, unique within the notebook. Keep existing ids unchanged, and give each new cell a fresh id.

Prefer scaffolding from the bundled templates or `new_notebook.py` (in this skill's folder: `$SKILL_DIR/scripts/new_notebook.py`) instead of hand-authoring raw notebook JSON.

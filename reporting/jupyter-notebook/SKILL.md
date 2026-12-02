---
name: reporting-jupyter-notebook
description: "Use when the user asks to create, scaffold, or edit Jupyter notebooks (`.ipynb`) for experiments, explorations, or tutorials; prefer the bundled templates and run the helper script `new_notebook.py` to generate a clean starting notebook."
license: Apache-2.0
tool_type: python
primary_tool: Jupyter
user-invocable: false
metadata:
  version: "1.2.0"
  upstream: "openai/skills@49f948f"
  upstream_path: "skills/.curated/jupyter-notebook"
  origin: "third-party"
  credit: "From openai/skills by OpenAI (Apache-2.0), packaged for Biorouter by the Baranzini Lab."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---


# Jupyter Notebook Skill

Create clean, reproducible Jupyter notebooks for two primary modes:

- Experiments and exploratory analysis
- Tutorials and teaching-oriented walkthroughs

Prefer the bundled templates and the helper script for consistent structure and fewer JSON mistakes.

## When to use
- Create a new `.ipynb` notebook from scratch.
- Convert rough notes or scripts into a structured notebook.
- Refactor an existing notebook to be more reproducible and skimmable.
- Build experiments or tutorials that will be read or re-run by other people.

## Decision tree
- If the request is exploratory, analytical, or hypothesis-driven, choose `experiment`.
- If the request is instructional, step-by-step, or audience-specific, choose `tutorial`.
- If editing an existing notebook, treat it as a refactor: preserve intent and improve structure.

## Skill path (set once)

Set `SKILL_DIR` to the skill directory Biorouter lists when this skill loads. The helper script sits inside it:

```bash
JUPYTER_NOTEBOOK_CLI="$SKILL_DIR/scripts/new_notebook.py"
```

Run the script from the project folder. It reads its templates from the skill folder and writes the notebook into the project, never into the skill folder: Biorouter replaces that folder on update, so a file left there is lost.

## Workflow
1. Lock the intent.
Identify the notebook kind: `experiment` or `tutorial`.
Capture the objective, audience, and what "done" looks like.

2. Scaffold from the template.
Use the helper script to avoid hand-authoring raw notebook JSON. It needs only the Python standard library.

```bash
python3 "$JUPYTER_NOTEBOOK_CLI" \
  --kind experiment \
  --title "Effect of a CPM filter on detected genes" \
  --out notebooks/cpm-filter-threshold.ipynb
```

```bash
python3 "$JUPYTER_NOTEBOOK_CLI" \
  --kind tutorial \
  --title "Kaplan-Meier curves on a simulated cohort" \
  --out notebooks/kaplan-meier-tutorial.ipynb
```

Without `--out`, the notebook goes to the current working folder as `<title-slug>.ipynb`. The script refuses an output path inside the skill folder and will not overwrite an existing file unless you pass `--force`.

3. Fill the notebook with small, runnable steps.
Keep each code cell focused on one step.
Add short markdown cells that explain the purpose and expected result.
Avoid large, noisy outputs when a short summary works.
Use invented or public data in examples; never paste patient-level rows into a cell or its output.

4. Apply the right pattern.
For experiments, follow `references/experiment-patterns.md`.
For tutorials, follow `references/tutorial-patterns.md`.

5. Edit safely when working with existing notebooks.
Preserve the notebook structure; avoid reordering cells unless it improves the top-to-bottom story.
Prefer targeted edits over full rewrites.
Keep every existing cell `id` unchanged, and give each new cell its own unique `id` (nbformat 4.5 and later require one per cell).
If you must edit raw JSON, review `references/notebook-structure.md` first.

6. Work in a loop when the notebook is where the analysis happens.
Change one cell, rerun, read a budgeted digest of the result (`scripts/notebook_digest.py`), decide the next cell.
Address cells by id, never by position, and keep reruns idempotent. `references/edit-rerun-observe.md` has the loop, the output budgets and the rerun rules.

7. Validate the result.
Check the notebook against the nbformat schema, then run it top-to-bottom when the environment allows:

```bash
python3 -c "import sys, nbformat; nbformat.validate(nbformat.read(sys.argv[1], as_version=4))" notebooks/cpm-filter-threshold.ipynb
jupyter execute notebooks/cpm-filter-threshold.ipynb
```

If execution is not possible, say so explicitly and call out how to validate locally.
Use the final pass checklist in `references/quality-checklist.md`.

## Templates and helper script
- Templates live in `assets/experiment-template.ipynb` and `assets/tutorial-template.ipynb` (nbformat 4.5, every cell with an `id`).
- The helper script loads a template, updates the title cell, makes sure every cell has a valid and unique `id`, and writes the notebook.

Script path:
- `$SKILL_DIR/scripts/new_notebook.py`

## Temp and output conventions
- Keep intermediate files in a scratch folder inside the project (for example `tmp/`) and delete them when done.
- Write notebooks in the project folder (for example `notebooks/`), never in the skill folder.
- Use stable, descriptive filenames (for example, `cpm-filter-threshold.ipynb`).
- Outputs are saved inside the `.ipynb`. Clear them before sharing a notebook that touched sensitive data.

## Dependencies (install only when needed)
The scaffold script needs no install. To execute or edit notebooks locally, install pinned versions into the project's own environment. `uv` is the preferred tool:

```bash
uv pip install "nbformat==5.11.1" "nbclient==0.11.0" "nbconvert==7.17.2" "ipykernel==7.4.0" "jupyterlab==4.6.6"
```

These pins are the current releases as of November 2026, and the bundled templates validate under nbformat 5.11.1. Keep a project's own pins when it already has them.

## Environment
No required environment variables.

## Reference map
- `references/experiment-patterns.md`: experiment structure and heuristics.
- `references/tutorial-patterns.md`: tutorial structure and teaching flow.
- `references/notebook-structure.md`: notebook JSON shape and safe editing rules.
- `references/quality-checklist.md`: final validation checklist.
- `references/edit-rerun-observe.md`: the edit, rerun and observe loop, cell ids and output budgets.
- `scripts/notebook_digest.py`: a budgeted markdown digest of a notebook (standard library only; never runs a cell).

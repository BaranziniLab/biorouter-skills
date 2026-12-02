---
name: structural-biology-structure-rendering
description: Render a protein or complex structure to a clear PNG with open-source PyMOL, from a coordinate file only. Covers style and colour choices that say something (chains, secondary structure, confidence, B-factor), highlighting residues, camera and ray tracing, and a guard that refuses any PyMOL script, session or other file type. Use for figures of PDB or AlphaFold models, and for checking where a variant sits.
license: Apache-2.0
tool_type: python
primary_tool: pymol
user-invocable: false
metadata:
  version: "1.3.0"
  origin: "ideas-derived"
  credit: "Made by the Baranzini Lab (Wanjun Gu, UCSF), with ideas from Science Skills (google-deepmind) (Google LLC)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Structure rendering with PyMOL

A figure of a structure should say one thing: where a chain is, where a variant sits, how confident a model is. PyMOL can run arbitrary commands and Python from scripts and session files, so this component loads only plain coordinate files, with the format set by us, never by the file.

## Hard rules

1. **Load only `.pdb`, `.ent`, `.cif` and `.mmcif` coordinate files.** Never load a `.py` or `.pml` script, a `.pse` session from someone else, a PyMOL `run` or `@` command, or any file whose name ends in another extension. A foreign session can carry commands and Python; a script is code.
2. **The guard runs first.** `scripts/render_structure.py` resolves the real path (a symbolic link to a script is judged by the script's name), refuses other extensions, files over 200 MB, binary files, and files whose first lines look like commands or Python, and loads the file with an explicit format.
3. **No network from the renderer.** The structure file comes from you (see the structure components and `database-access` for fetching), and the script disables PyMOL's fetch path.
4. Never overwrite an output file.

## Version compatibility

Written for open-source PyMOL 3.x installed with `conda install -c conda-forge pymol-open-source` (the `pymol2` Python API). The guard and the option checks were tested offline without PyMOL on invented files; the PyMOL calls follow its documentation and were not run in this build. If PyMOL is missing the script says how to install it and exits without side effects.

## Use

```bash
python3 -I "$SKILL_DIR/scripts/render_structure.py" model.pdb --out figure.png --check-only            # guard only
python3 -I "$SKILL_DIR/scripts/render_structure.py" model.cif --out figure.png --style cartoon --colour chain --highlight A:175 --highlight B:120-130 --ray
```

Options: `--style` (cartoon, surface, sticks, ribbon), `--colour` (chain, ss, spectrum, bfactor, plddt, grey), `--highlight CHAIN:RESIDUE` or `CHAIN:START-END` shown as sticks with magenta carbons, `--width` and `--height` between 200 and 4000 pixels, `--ray` for a ray-traced figure. The script prints a short JSON note of what it wrote.

## Choosing what the colour says

- **chain**: one colour per chain, for complexes.
- **ss** (secondary structure): helices, strands, loops.
- **plddt**: for AlphaFold and similar models, whose B-factor column holds the per-residue confidence (pLDDT) on a 0 to 100 scale. Colour by it and say so in the legend; low-confidence regions (below 50) are often disordered and should not be read as structure.
- **bfactor**: for experimental structures, B-factors show mobility and local order, not confidence in the model.
- **Highlights**: show one variant or site per figure, in a single contrasting colour, with the residue name and number in the caption.

## Figure checks

- Say in the caption what the structure is (identifier, method, resolution for experimental data, model name and version for predictions), the chains shown and what is coloured.
- Do not present a predicted model as an experimental structure. Do not overlay confidence on an experimental structure.
- Use the same orientation across panels that are compared.
- White background, no shadows, and a ray-traced export at 300 dpi or more for print; 1600 by 1200 is enough for a slide.
- Do not use rendering to claim a mechanism; a figure shows a position, and a mechanism needs data.

## Failure modes

- A file with the right extension but a script inside: the guard refuses it by its content. A file with the wrong extension is refused by name; rename it only if you have checked it yourself.
- Residue numbers that differ between the file and the paper (offset or insertion codes); check one known residue before highlighting a series.
- A model whose chains are not the biological assembly; say whether you show the asymmetric unit or the assembly.
- Heavy surfaces on large complexes exhaust memory; use cartoon first.

## Related skills

- `pdb-structure-io` and `pdb-structure-navigation` to read and select, `structural-biology-structure-validation` for quality, `structural-biology-alphafold-predictions` and `structural-biology-modern-structure-prediction` for models, `structural-biology-interface-analysis` and `structural-biology-binding-site-detection` for sites, and `scientific-artifacts` for figure design.

Method ideas follow Google DeepMind's science-skills `pymol` skill and the PyMOL documentation; the code and text are original.

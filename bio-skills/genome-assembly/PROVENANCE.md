# Provenance and credits: Genome Assembly

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [bioSkills](https://github.com/GPTomics/bioSkills): `GPTomics/bioSkills`, `genome-assembly` | commit `d91ed3d56301`, taken 2026-11-22 | MIT; Copyright (c) 2026 GPTomics | GPTomics; people: Domen Jemec | code, text: genome-assembly at d91ed3d, as this item's README.md, assembly-polishing/SKILL.md, assembly-polishing/examples/polish_assembly.sh and 27 more files | `README.md`, `assembly-polishing/SKILL.md`, `assembly-polishing/examples/polish_assembly.sh`, `assembly-polishing/usage-guide.md`, `assembly-qc/SKILL.md`, `assembly-qc/examples/run_qc.sh`, `assembly-qc/examples/summarize_three_axes.py`, `assembly-qc/usage-guide.md`, `contamination-detection/SKILL.md`, `contamination-detection/examples/fcs_screen.sh`, `contamination-detection/examples/mag_qc_pipeline.sh`, `contamination-detection/usage-guide.md`, `genome-profiling/SKILL.md`, `genome-profiling/examples/profile_genome.sh`, `genome-profiling/usage-guide.md`, `hifi-assembly/SKILL.md`, `hifi-assembly/examples/hifi_assembly_workflow.sh`, `hifi-assembly/usage-guide.md`, `long-read-assembly/SKILL.md`, `long-read-assembly/examples/flye_assembly.sh`, `long-read-assembly/usage-guide.md`, `metagenome-assembly/SKILL.md`, `metagenome-assembly/examples/metagenome_workflow.sh`, `metagenome-assembly/usage-guide.md`, `scaffolding/SKILL.md`, `scaffolding/examples/yahs_scaffolding.sh`, `scaffolding/usage-guide.md`, `short-read-assembly/SKILL.md`, `short-read-assembly/examples/bacterial_assembly.sh`, `short-read-assembly/usage-guide.md` |  |

Changes for Biorouter: Packaging only: front matter rewritten for Biorouter. Version 1.1.2: assembly-polishing/SKILL.md, assembly-polishing/usage-guide.md and assembly-polishing/examples/polish_assembly.sh say that medaka runs directly on the Flye (or other assembler) draft in one pass with the basecaller-matched model, that Racon is only the fallback for data with no matched medaka model (polish_assembly.sh takes the model name "none" for that path), and where the boundary with long-read-sequencing/medaka-polishing lies (this skill owns the strategy, that one owns the medaka mechanics). Version 1.2.0 adds the organelle-assembly component written for Biorouter, a README table row and example prompt, and raises metadata.version in the other SKILL.md files.

Maintained in this repository: the copy is not resynced from its source.

## Written for Biorouter

### assembly-polishing (`genome-assembly-assembly-polishing`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:genome-assembly/assembly-polishing`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### assembly-qc (`genome-assembly-assembly-qc`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:genome-assembly/assembly-qc`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### contamination-detection (`genome-assembly-contamination-detection`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:genome-assembly/contamination-detection`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### genome-profiling (`genome-assembly-genome-profiling`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:genome-assembly/genome-profiling`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### hifi-assembly (`genome-assembly-hifi-assembly`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:genome-assembly/hifi-assembly`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### long-read-assembly (`genome-assembly-long-read-assembly`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:genome-assembly/long-read-assembly`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### metagenome-assembly (`genome-assembly-metagenome-assembly`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:genome-assembly/metagenome-assembly`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### scaffolding (`genome-assembly-scaffolding`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:genome-assembly/scaffolding`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### short-read-assembly (`genome-assembly-short-read-assembly`)

From bioSkills by GPTomics (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `GPTomics/bioSkills:genome-assembly/short-read-assembly`.

Sources: [bioSkills](https://github.com/GPTomics/bioSkills).

### organelle-assembly (`genome-assembly-organelle-assembly`)

Made by the Baranzini Lab (Wanjun Gu, UCSF).

Original work of the Baranzini Lab.

Licence: Apache-2.0. Status: active.

Files written for Biorouter in this component:

- `organelle-assembly/SKILL.md`: written for Biorouter on 2026-12-01: GetOrganelle, NOVOPlasty, MitoHiFi and Oatk use, structure, nuclear-copy and mapping checks. In-house, Apache-2.0.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: packaged it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.

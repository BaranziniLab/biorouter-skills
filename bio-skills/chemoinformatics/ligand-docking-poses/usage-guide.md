# Ligand Docking Poses - Usage Guide

## Overview

Read docked or crystal protein-ligand poses as sets of contacts, compare them with what is known about the pocket, and report each pose together with the checks it passed. The guide is for the step after docking and pose validation.

## Prerequisites

```bash
pip install plip
```

PLIP needs Open Babel, and its picture step needs PyMOL; both are optional if you only need text or XML output. Install them from their official sources yourself. The bundled script needs only Python 3.

## Quick start

Tell your AI agent what you want to do:
- "Profile the interactions of these ten docked poses of my ligand and tell me which contact the hinge residues"
- "Do my top three poses agree on the binding mode?"
- "Compare the binding modes of these four co-crystal structures"
- "Write a short methods paragraph for the docking poses, with the controls I ran"

## Example prompts

> "Here is a table of contacts for 20 poses. Which poses touch MET793 and ASP855, and which hotspot is missed most often?"

> "My redocking RMSD is 3.1 Angstrom. What does that mean for the poses I report for new ligands?"

## What to expect

The agent will ask which receptor, program and box were used, run or request the validity checks first, and give contacts per pose with the key residues present and missing. It will say what was not checked, and it will not rank poses by interaction count.

## Tips

- Name the key residues before looking at the poses, not after.
- Keep waters and metals decisions in the methods text.
- Quote the profiler version with every table.

## Related skills

- `chemoinformatics/virtual-screening`, `chemoinformatics/pose-validation`, `chemoinformatics/ml-docking-rescoring`
- `compound-screen-analysis` in this bundle for scoring a whole screen

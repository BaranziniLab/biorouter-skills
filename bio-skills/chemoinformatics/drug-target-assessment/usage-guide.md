# Drug Target Assessment - Usage Guide

## Overview

Build a sourced, dated, graded dossier for one drug target across six dimensions, with gaps and evidence against shown plainly and no single score.

## Prerequisites

The bundled script needs Python 3 only. Lookups go to public databases (ChEMBL, UniProt, RCSB PDB, Open Targets Platform and others); the skill does not call them unasked and you should record each release and date.

## Quick start

Tell your AI agent what you want to do:
- "Is TYK2 a workable small-molecule target for psoriasis? Give me a dossier with sources and dates"
- "What ligands and structures exist for this protein?"
- "Compare these three targets side by side and tell me which gaps are cheapest to close"
- "Search for evidence against this target, not only for it"

## Example prompts

> "Make the evidence file for this target and render the scorecard. Mark anything I could not source."

> "The closest paralog has a near-identical site. What would I need to show about selectivity?"

## What to expect

The agent will fix the identifier and modality first, work each dimension with sources and dates, look for evidence against, and give a scorecard with gaps. A dimension it could not retrieve will read "not assessed".

## Tips

- State the modality; small-molecule ligandability is not antibody tractability.
- Count scaffolds, not compounds.
- Refresh anything older than a year.

## Related skills

- `drug-landscape-report` in this bundle for the competitive picture
- `compound-screen-analysis` for ligand data on the target
- `structural-biology` for structure preparation and pockets

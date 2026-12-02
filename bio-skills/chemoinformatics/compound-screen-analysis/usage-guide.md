# Compound Screen Analysis - Usage Guide

## Overview

Judge a virtual or experimental screen against what is known about the target, measure enrichment with an interval, and triage the hits on more than their score.

## Prerequisites

The bundled script needs Python 3 only. Pulling known actives uses the public ChEMBL web services; the skill gives the filters but does not fetch anything unasked.

## Quick start

Tell your AI agent what you want to do:
- "Pull the known IC50 actives for this target from ChEMBL and tell me how many survive cleaning"
- "My docking screen has 40 known actives among 1,000 compounds; how good was the enrichment?"
- "Which of my top 50 hits should I follow up, and why?"
- "What does a pChEMBL value of 6.5 mean?"

## Example prompts

> "Here is a CSV of id, score and label. Docking energy, lower is better. Report AUC, EF at 1, 5 and 10 percent and BEDROC with intervals."

> "Check whether my decoys differ from my actives in molecular weight enough to bias the benchmark."

## What to expect

The agent will fix the target by id, state each filter and the counts after it, run the metrics with a bootstrap interval, check for leakage and analogue bias, and give a hit table with alerts, clusters and efficiency. It will say what it could not check.

## Tips

- Set the active threshold before you look at results.
- A wide interval is information; do not hide it.
- Hits need a measured dose-response before anyone calls them active.

## Related skills

- `chemoinformatics/virtual-screening`, `chemoinformatics/qsar-modeling`, `chemoinformatics/substructure-search`, `chemoinformatics/admet-prediction`
- `ligand-docking-poses` in this bundle

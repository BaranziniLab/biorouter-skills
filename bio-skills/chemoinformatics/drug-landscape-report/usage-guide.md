# Drug Landscape Report - Usage Guide

## Overview

Build a dated, sourced landscape of what is being developed against a target or indication. Every count traces to a recorded query, and a source that fails leaves a visible gap.

## Prerequisites

The bundled script needs Python 3 only. Searches use public registries and indexes (ClinicalTrials.gov, PubMed, regulator sites, patent databases). Install nothing from a downloaded file.

## Quick start

Tell your AI agent what you want to do:
- "Summarise the clinical development of drugs against this target, with the queries and dates"
- "Tabulate these registry trials by phase and status and tell me if the export is complete"
- "Which drugs against this target have a regulator record, and for which indication?"
- "How crowded is this target? Give counts and say what they do not show"

## Example prompts

> "Here is a ClinicalTrials.gov export and the count the site reported. Write the trial ledger."

> "List the synonyms and class names I should search so I do not undercount."

## What to expect

The agent will fix the target and synonyms, record each query with its source, date and count, build the trial ledger, take approval statements only from regulator records, and finish with open questions and what was not done. It will not give market or investment views.

## Tips

- Export the whole registry result, not one page.
- Merge code names, generic names and brands before counting drugs.
- Read the label itself before quoting an indication.

## Related skills

- `drug-target-assessment` in this bundle for the target evidence behind the landscape
- `compound-screen-analysis` for ligand data

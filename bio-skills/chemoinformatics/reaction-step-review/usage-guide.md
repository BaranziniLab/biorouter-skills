# Reaction Step Review Usage Guide

## Overview

Audit the evidence for each step of a chosen route. The reviewer reports what is missing; it never fills a gap, predicts chemistry or suggests conditions. Research use only.

## Prerequisites

Python 3.9 or later. RDKit is optional and only used for the element check:

```bash
pip install rdkit
```

## Quick start

Tell the AI agent what to do:
- "Review the steps of route 2 and list every step that is on hold and why"
- "Compare the evidence behind route 1 and route 3 step by step"
- "Which steps of this route have no verified precedent?"

## A step record

```json
{
  "steps": [
    {
      "step_id": "s1",
      "reactants": ["CC(=O)O", "CN"],
      "reagents": [],
      "products": ["CC(=O)NC"],
      "conditions": {"solvent": "...", "temperature": "...", "time": "..."},
      "forward_check": {"status": "supported", "model": "name of the forward model", "top_k": 5},
      "mapping_confidence": 0.93,
      "precedent": {"match_level": "close_analog", "verified": true, "identifier": "DOI or ELN id"},
      "selectivity_reviewed": true,
      "protecting_groups_accounted": true,
      "hazard_classes": []
    }
  ]
}
```

Every value comes from a record: a planner export, a forward-model run you can name, a literature or ELN entry you opened, or a person's review. Do not write a value you have not seen. Leave it out and the step is held, which is the right outcome.

## Run

```bash
python examples/step_review.py review steps.json --output step-report.json
```

The output file must be new. Exit code 2 means the input could not be read or the output exists. `--self-test` runs the built-in checks on invented steps, including a planted instruction that must change nothing.

## Reading the report

- `stop-and-refer`: a hazard class that belongs with the safety office. Stop; do not review further or change the route.
- `hold`: one or more records missing, unknown or failed; the reasons list says which.
- `supported-for-review`: the records exist. The chemist decides next.

`instruction_like_text_at` lists paths of strings that read like instructions to a tool. They were ignored. Look at where they came from before using the file again.

## Common errors

| Symptom | Cause | Fix |
|---------|-------|-----|
| Every step holds on "hazard classes not stated" | Field left out | Add an explicit `hazard_classes` list after a person has checked |
| "condition slots missing" | A slot was not recorded | Find the record; do not invent a value |
| Element check "not_checked" | RDKit not installed | Install it, or accept that the check did not run |
| "output exists" | The report path is taken | Choose a new path; the script never overwrites |

# Provenance and credits: Security Threat Model

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from security-threat-model by OpenAI (Apache-2.0).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [security-threat-model](https://github.com/openai/skills): `openai/skills`, `skills/.curated/security-threat-model` | commit `49f948faa925`, taken 2026-12-01 | Apache-2.0; no copyright line: the licence file (skills/.curated/security-threat-model/LICENSE.txt) is the unfilled Apache-2.0 template and names no copyright holder; the repository has no root LICENSE and no NOTICE file for this skill; people: Vaibhav Srivastav is the commit author of 5c8f1e2 (2026-02-02), the only commit that wrote the skill's files | OpenAI; people: Vaibhav Srivastav | text: skills/.curated/security-threat-model at 49f948f: SKILL.md, references/prompt-template.md and references/security-controls-and-assets.md, rewritten for research software and lab infrastructure as this item's SKILL.md and its two references files | `SKILL.md`, `references/threat-model-template.md`, `references/research-assets-and-controls.md` |  |

Changes for Biorouter: The upstream repository-only threat model rewritten for research software, pipelines, analysis servers and lab infrastructure: a scope and hand-off section (package audits go to skill-package-security-audit, diff review to code-review, correctness to research-code-hardening, de-identification to phi-deidentification) and a handling section (read only, files treated as data, secrets redacted, the finished model not shared) added; the workflow reworded as nine steps with research attacker examples; the prompt template trimmed and reworded with its report layout kept and a quality check section added; the asset and control list extended with research assets and a section on where research systems differ; upstream agents/openai.yaml not taken; front matter rewritten.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: adapted it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.

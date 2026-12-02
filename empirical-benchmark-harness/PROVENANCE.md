# Provenance and credits: Empirical Benchmark Harness

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from skill-creator plugin by Anthropic (Apache-2.0).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [skill-creator plugin](https://github.com/anthropics/claude-plugins-official): `anthropics/claude-plugins-official`, `plugins/skill-creator/skills/skill-creator/agents` | version 0fbfda5, taken 2026-12-01 | Apache-2.0; no copyright line: the licence file (plugins/skill-creator/LICENSE) is the unfilled Apache template and names no copyright holder; the plugin has no NOTICE file; plugin.json names Anthropic as author | Anthropic; people: Kenshiro Nakagawa | text: agents/grader.md, agents/analyzer.md and agents/comparator.md at 0fbfda5, as the method of this item's references/grading-method.md and references/analysis-method.md | `references/grading-method.md`, `references/analysis-method.md` |  |

Changes for Biorouter: The scenario list of 1.1.0 is kept; the generators, scorer, paired statistics, scenarios guide and tests are written for Biorouter; the grading and comparison guides rewrite the method of the skill-creator grader, comparator and analyzer agents for econometric tasks and add the paired statistics, without their schemas, viewer or scripts. Made by the Baranzini Lab (Wanjun Gu, UCSF): the scenarios, generators, scorer and paired statistics.

## Ideas

- [Auto-Empirical Research Skills](https://github.com/brycewang-stanford/Auto-Empirical-Research-Skills), a repository by Bryce Wang, CoPaper.AI (CC-BY-SA-4.0): the idea of a benchmark of simulated datasets with known answers for empirical-analysis agents (the first Biorouter version named it in its Source adaptation line). Ideas only, no text or code taken: 7 shared six-word runs between the item's current files and benchmark/ and eval-harness/ at e0f6130 (29,345 words read), none of twelve words, measured on 2026-12-01. Version read: e0f6130670da4e442cec96745342c5a2d6455e2b. Cite: Bryce Wang. Auto-Empirical Research Skills (AERS).

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: wrote it

## Earlier versions

- Ideas for an earlier version: [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills), a repository by K-Dense Inc. (MIT): not named in the SKILL.md, whose Source adaptation line names only Auto-Empirical Research Skills; the July 2026 README (49157f9) lists Scientific Agent Skills as a source of ideas for the eight empirical research skills together (stage gates, citation and claim audits, reproducibility checks). Ideas only, no text or code taken: 0 shared six-word runs between the item's current files and Scientific Agent Skills at ec59a29 (2888174 words read), measured on 2026-11-27. Version read: ec59a29a03d5c40f73ab40878df04860bc00e876. Cite: Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel and Aubrey M. Brueckner. Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents. arXiv:2609.00065 (2026). doi:10.48550/arXiv.2609.00065.

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.

# Provenance and credits: Code Modernization

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from code-modernization plugin by Anthropic (Apache-2.0) and 3 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [code-modernization plugin](https://github.com/anthropics/claude-plugins-official): `anthropics/claude-plugins-official`, `plugins/code-modernization/commands, plugins/code-modernization/agents, plugins/code-modernization/scripts/baseline_diff.py, plugins/code-modernization/scripts/build_report.py, plugins/code-modernization/scripts/compare.py, plugins/code-modernization/scripts/make_shards.py, plugins/code-modernization/scripts/proof_pack.py, plugins/code-modernization/scripts/render_rules.py, plugins/code-modernization/scripts/trace_rules.py, plugins/code-modernization/scripts/uplift_checks.py, plugins/code-modernization/references, plugins/code-modernization/assets/report-template.html, plugins/code-modernization/assets/topology-viewer.html` | version 1.1.0, taken 2026-11-22 | Apache-2.0; no copyright line: the licence file (plugins/code-modernization/LICENSE, LICENSE) names no copyright holder; the source has no NOTICE file | Anthropic; people: Morgan Lunt | code, text: plugins/code-modernization/commands, plugins/code-modernization/agents, plugins/code-modernization/scripts/baseline_diff.py, plugins/code-modernization/scripts/build_report.py, plugins/code-modernization/scripts/compare.py, plugins/code-modernization/scripts/make_shards.py, plugins/code-modernization/scripts/proof_pack.py, plugins/code-modernization/scripts/render_rules.py, plugins/code-modernization/scripts/trace_rules.py, plugins/code-modernization/scripts/uplift_checks.py, plugins/code-modernization/references, plugins/code-modernization/assets/report-template.html, plugins/code-modernization/assets/topology-viewer.html at 73c8cf3, as this item's agents/architecture-critic.md, agents/business-rules-extractor.md, agents/legacy-analyst.md and 29 more files | `agents/architecture-critic.md`, `agents/business-rules-extractor.md`, `agents/legacy-analyst.md`, `agents/scaffolder.md`, `agents/security-auditor.md`, `agents/test-engineer.md`, `agents/uplift-migrator.md`, `agents/version-delta-analyst.md`, `assets/report-template.html`, `assets/topology-viewer.html`, `phases/modernize-assess.md`, `phases/modernize-brief.md`, `phases/modernize-extract-rules.md`, `phases/modernize-harden.md`, `phases/modernize-map.md`, `phases/modernize-preflight.md`, `phases/modernize-reimagine.md`, `phases/modernize-review.md`, `phases/modernize-status.md`, `phases/modernize-transform.md`, `phases/modernize-uplift.md`, `phases/modernize-verify.md`, `phases/modernize.md`, `references/target-versions.md`, `scripts/baseline_diff.py`, `scripts/build_report.py`, `scripts/compare.py`, `scripts/make_shards.py`, `scripts/proof_pack.py`, `scripts/render_rules.py`, `scripts/trace_rules.py`, `scripts/uplift_checks.py` |  |
| [Mermaid](https://github.com/mermaid-js/mermaid): `mermaid-js/mermaid`, `mermaid.min.js as vendored in plugins/code-modernization/assets/vendor` | version 11.17.2, taken 2026-11-22 | MIT; Copyright (c) 2014 - 2022 Knut Sveidqvist (taken from the copy vendored in anthropics/claude-plugins-official at 73c8cf3 (plugins/code-modernization/assets/vendor); that copy's LICENSE-mermaid.txt holds this line; version 11.17.2 read from the bundle's getVersion() constant in mermaid.min.js; the Mermaid commit is not recorded) | Knut Sveidqvist | code: assets/vendor/mermaid.min.js, vendored in the plugin at 73c8cf3 | `assets/vendor/mermaid.min.js` | `anthropics/claude-plugins-official` |
| [compound-science](https://github.com/James-Traina/compound-science): `James-Traina/compound-science`, `agents/review/numerical-auditor.md` | commit `1ddb81fffbd9`, taken 2026-12-01 | MIT (The README says the plugin's structure follows Every's compound-engineering plugin (MIT); no text of that plugin is used here.); Copyright (c) 2026 James Traina | James Traina | text: the numerical-auditor agent's cross-language replication protocol: its four difference classes (exact, numerical, equivalent, discrepant) and its table of language-specific traps, restated and extended as references/translation-parity.md | `references/translation-parity.md` |  |
| [clo-author](https://github.com/hsantanna88/clo-author): `hsantanna88/clo-author`, `.claude/skills/analyze/config/replication-tolerances.json, .claude/skills/analyze/SKILL.md` | commit `142c9f7d5e71`, taken 2026-12-01 | MIT (The LICENSE adds: Portions of this software are derived from claude-code-my-workflow, Copyright (c) 2026 Pedro H. C. Sant'Anna, used under the MIT License. Both lines are kept in LICENSE-UPSTREAM.); Copyright (c) 2026 Hugo Sant'Anna | Hugo Sant'Anna; people: Pedro H. C. Sant'Anna | data: the replication tolerances for point estimates, standard errors and p-values near significance thresholds, and the rule that sample sizes match exactly, used as the starting tolerances of the parity table | `references/translation-parity.md`, `scripts/parity_table.py` |  |

Changes for Biorouter: SKILL.md is written for Biorouter; edited: agents/architecture-critic.md, agents/business-rules-extractor.md, agents/legacy-analyst.md and 19 more files. Of 10174 lines taken from its sources, 10118 are kept unchanged and 56 changed; 178 lines are written for Biorouter. Written for Biorouter: references/scientific-legacy.md, references/translation-parity.md and scripts/parity_table.py; the Scientific and statistical code section of SKILL.md is written for Biorouter too.

## Not used

- [Auto-Empirical-Research-Skills](https://github.com/brycewang-stanford/Auto-Empirical-Research-Skills) (`brycewang-stanford/Auto-Empirical-Research-Skills`, pin `e0f6130670da`): a CC BY-SA 4.0 aggregate whose vendored parts are LGPL-3.0-or-later, AGPL-3.0 or carry no licence. It was not read and nothing from it is in this item; the cross-language guides are written from each tool's own documentation.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: adapted it for Biorouter and wrote its scientific-code guides and parity script

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.

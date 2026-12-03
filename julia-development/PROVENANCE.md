# Provenance and credits: Julia Development

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

From claude_config by Tim Holy (MIT) and 1 more, packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [claude_config](https://github.com/timholy/claude_config): `timholy/claude_config`, `skills/freshen-package, skills/freshen-gitignore, skills/freshen-aqua, skills/freshen-explicit-imports, skills/review-api, agents/julia-api-inventory.md, skills/review-common/interview.md, skills/review-common/plan-file.md, skills/review-implement, rules/code-comments.md, skills/freshen-generic-axes, rules/julia-generic-indexing.md, skills/freshen-coverage, skills/freshen-docstrings, agents/docstring-auditor.md, julia-code/ClaudeUtils/src/audit_docstrings.jl, skills/freshen-docs, skills/profile-performance, rules/julia-inbounds.md, CLAUDE.md` | commit `225ce60094c1`, taken 2026-11-22 | MIT; Copyright (c) 2026: Tim Holy. | Tim Holy | code, text: skills/freshen-package, skills/freshen-gitignore, skills/freshen-aqua, skills/freshen-explicit-imports, skills/review-api, agents/julia-api-inventory.md, skills/review-common/interview.md, skills/review-common/plan-file.md, skills/review-implement, rules/code-comments.md, skills/freshen-generic-axes, rules/julia-generic-indexing.md, skills/freshen-coverage, skills/freshen-docstrings, agents/docstring-auditor.md, julia-code/ClaudeUtils/src/audit_docstrings.jl, skills/freshen-docs, skills/profile-performance, rules/julia-inbounds.md, CLAUDE.md at 225ce60, as this item's julia-freshen-aqua/SKILL.md, julia-freshen-coverage/SKILL.md, julia-freshen-docs/SKILL.md and 26 more files | `julia-freshen-aqua/SKILL.md`, `julia-freshen-coverage/SKILL.md`, `julia-freshen-docs/SKILL.md`, `julia-freshen-docs/references/code-comments.md`, `julia-freshen-docstrings/SKILL.md`, `julia-freshen-docstrings/references/code-comments.md`, `julia-freshen-docstrings/references/docstring-auditor.md`, `julia-freshen-docstrings/scripts/audit_docstrings.jl`, `julia-freshen-explicit-imports/SKILL.md`, `julia-freshen-generic-axes/SKILL.md`, `julia-freshen-generic-axes/references/julia-generic-indexing.md`, `julia-freshen-gitignore/SKILL.md`, `julia-freshen-package/SKILL.md`, `julia-profile-performance/SKILL.md`, `julia-profile-performance/references/julia-inbounds.md`, `julia-review-api/SKILL.md`, `julia-review-api/references/interview.md`, `julia-review-api/references/julia-api-inventory.md`, `julia-review-api/references/julia-style.md`, `julia-review-api/references/plan-file.md`, `julia-review-design/references/interview.md`, `julia-review-design/references/julia-style.md`, `julia-review-design/references/plan-file.md`, `julia-review-implement/SKILL.md`, `julia-review-implement/references/code-comments.md`, `julia-review-implement/references/plan-file.md`, `julia-review-integration/references/interview.md`, `julia-review-integration/references/julia-style.md`, `julia-review-integration/references/plan-file.md` |  |
| [DocBrowser.jl](https://github.com/JuliaLang/DocBrowser.jl): `JuliaLang/DocBrowser.jl`, `skills/julia-docs` | commit `0146653c42f9`, taken 2026-11-22 | MIT; Copyright (c) 2026 Ian Butterworth, Kristoffer Carlsson and contributors | Ian Butterworth, Kristoffer Carlsson and contributors | text: skills/julia-docs at 0146653, as this item's julia-docs/SKILL.md | `julia-docs/SKILL.md` |  |
| [claude_config](https://github.com/timholy/claude_config): `timholy/claude_config`, `skills/review-design, skills/review-integration, agents/pkg-conceptual-mapper.md` | commit `1e075abfef6e`, taken 2026-12-01 | MIT; Copyright (c) 2026: Tim Holy. | Tim Holy | text: skills/review-design, skills/review-integration and agents/pkg-conceptual-mapper.md at 1e075ab, as this item's julia-review-design/SKILL.md, julia-review-design/references/julia-conceptual-mapper.md and julia-review-integration/SKILL.md | `julia-review-design/SKILL.md`, `julia-review-design/references/julia-conceptual-mapper.md`, `julia-review-integration/SKILL.md` |  |

Changes for Biorouter: timholy/claude_config: skills renamed with a julia- prefix; Claude Code paths, slash commands and subagent names replaced with Biorouter equivalents; the rules, review-common files, two subagent prompts, the docstring audit script and the Julia style section of CLAUDE.md copied into each skill's references. JuliaLang/DocBrowser.jl: frontmatter rewritten for Biorouter; text kept. Maintenance edits of 2026-12-01, written by the Baranzini Lab: the Julia session wording in julia-review-implement, julia-freshen-docs, julia-freshen-docstrings (and its auditor reference) and julia-freshen-generic-axes names the julia_eval or open-REPL fallback; julia-docs gains a version note saying Pkg.Apps and julia -m need Julia 1.12 or later and what to do on an older Julia. Review skills added on 2026-12-01 from timholy/claude_config at 1e075ab: julia-review-design (design coherence review that writes DESIGN_REVIEW_PLAN.md) and julia-review-integration (source, tests and docs read directly), renamed with a julia- prefix, with Claude Code paths and slash commands replaced by Biorouter equivalents; the conceptual-mapper subagent prompt is a reference file of julia-review-design; the shared interview, plan-file and style references are copied into each new skill's references folder; the mapper's agent-memory paragraph is not taken.

## Written for Biorouter

### julia-docs (`julia-docs`)

From DocBrowser.jl by Ian Butterworth, Kristoffer Carlsson and contributors (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `JuliaLang/DocBrowser.jl:skills/julia-docs`.

Sources: [DocBrowser.jl](https://github.com/JuliaLang/DocBrowser.jl).

### julia-freshen-aqua (`julia-freshen-aqua`)

From claude_config by Tim Holy (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `timholy/claude_config:skills/freshen-aqua`.

Sources: [claude_config](https://github.com/timholy/claude_config).

### julia-freshen-coverage (`julia-freshen-coverage`)

From claude_config by Tim Holy (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `timholy/claude_config:skills/freshen-coverage`.

Sources: [claude_config](https://github.com/timholy/claude_config).

### julia-freshen-docs (`julia-freshen-docs`)

From claude_config by Tim Holy (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `timholy/claude_config:skills/freshen-docs`.

Sources: [claude_config](https://github.com/timholy/claude_config).

### julia-freshen-docstrings (`julia-freshen-docstrings`)

From claude_config by Tim Holy (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `timholy/claude_config:skills/freshen-docstrings`.

Sources: [claude_config](https://github.com/timholy/claude_config).

### julia-freshen-explicit-imports (`julia-freshen-explicit-imports`)

From claude_config by Tim Holy (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `timholy/claude_config:skills/freshen-explicit-imports`.

Sources: [claude_config](https://github.com/timholy/claude_config).

### julia-freshen-generic-axes (`julia-freshen-generic-axes`)

From claude_config by Tim Holy (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `timholy/claude_config:skills/freshen-generic-axes`.

Sources: [claude_config](https://github.com/timholy/claude_config).

### julia-freshen-gitignore (`julia-freshen-gitignore`)

Adapted from claude_config by Tim Holy (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active. Source path: `timholy/claude_config:skills/freshen-gitignore`.

Sources: [claude_config](https://github.com/timholy/claude_config).

### julia-freshen-package (`julia-freshen-package`)

Adapted from claude_config by Tim Holy (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active. Source path: `timholy/claude_config:skills/freshen-package`.

Sources: [claude_config](https://github.com/timholy/claude_config).

### julia-profile-performance (`julia-profile-performance`)

From claude_config by Tim Holy (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `timholy/claude_config:skills/profile-performance`.

Sources: [claude_config](https://github.com/timholy/claude_config).

### julia-review-api (`julia-review-api`)

From claude_config by Tim Holy (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `timholy/claude_config:skills/review-api`.

Sources: [claude_config](https://github.com/timholy/claude_config).

### julia-review-implement (`julia-review-implement`)

From claude_config by Tim Holy (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `timholy/claude_config:skills/review-implement`.

Sources: [claude_config](https://github.com/timholy/claude_config).

### julia-review-design (`julia-review-design`)

Adapted from claude_config by Tim Holy (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active. Source path: `timholy/claude_config:skills/review-design`.

Sources: [claude_config](https://github.com/timholy/claude_config).

### julia-review-integration (`julia-review-integration`)

Adapted from claude_config by Tim Holy (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active. Source path: `timholy/claude_config:skills/review-integration`.

Sources: [claude_config](https://github.com/timholy/claude_config).

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: packaged it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.

# Provenance and credits: R Package Development

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

From posit-dev/skills by Posit PBC (MIT) and 3 more, packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [posit-dev/skills](https://github.com/posit-dev/skills): `r-lib/r-package-development, r-lib/r-testthat, r-lib/r-cli, r-lib/r-lifecycle, r-lib/r-cran-extrachecks, r-lib/r-mirai, r-lib/r-cran-status, open-source/create-release-checklist` | commit `951959403f4e`, taken 2026-11-22 | MIT; Copyright (c) 2025 Posit PBC | Posit PBC; people: Garrick Aden-Buie, Simon P. Couch, Charlie Gao, Christophe Dervieux, Aaron Jacobs | text, code: r-lib/r-package-development, r-lib/r-testthat, r-lib/r-cli, r-lib/r-lifecycle, r-lib/r-cran-extrachecks, r-lib/r-mirai, r-lib/r-cran-status, open-source/create-release-checklist at 9519594, as this item's r-cli/SKILL.md, r-cli/references/ansi-operations.md, r-cli/references/conditions.md and 17 more files | `r-cli/SKILL.md`, `r-cli/references/ansi-operations.md`, `r-cli/references/conditions.md`, `r-cli/references/inline-markup.md`, `r-cli/references/progress.md`, `r-cli/references/themes.md`, `r-cran-extrachecks/SKILL.md`, `r-cran-status/SKILL.md`, `r-lifecycle/SKILL.md`, `r-lifecycle/references/lifecycle-stages.md`, `r-mirai/SKILL.md`, `r-package-workflow/SKILL.md`, `r-release-checklist/SKILL.md`, `r-release-checklist/scripts/generate_checklist.R`, `r-testthat/SKILL.md`, `r-testthat/references/advanced.md`, `r-testthat/references/bdd.md`, `r-testthat/references/fixtures.md`, `r-testthat/references/mocking.md`, `r-testthat/references/snapshots.md` |  |
| [llm-r-skills](https://github.com/jsperger/llm-r-skills): `jsperger/llm-r-skills`, `skills/tidy-evaluation, skills/rlang-conditions` | commit `7a10126fafd6`, taken 2026-11-22 | MIT; Copyright (c) 2026 John Sperger | John Sperger | text: skills/tidy-evaluation, skills/rlang-conditions at 7a10126, as this item's rlang-conditions/SKILL.md, rlang-conditions/references/customisation.md, rlang-conditions/references/error-chaining.md and 1 more file | `rlang-conditions/SKILL.md`, `rlang-conditions/references/customisation.md`, `rlang-conditions/references/error-chaining.md`, `tidy-evaluation/SKILL.md` |  |
| [opencode](https://github.com/anomalyco/opencode): `anomalyco/opencode`, `.opencode/skills/unit-tests/SKILL.md` | commit `449c128a5b22`, taken 2026-12-01 | MIT; Copyright (c) 2025 opencode (the repository is published under the account anomalyco; its LICENSE names opencode as the copyright holder) | anomalyco (opencode); people: Filip Hejmowski, Kit Langton, Dax, Luke Parker | text: the unit-tests skill (.opencode/skills/unit-tests/SKILL.md at 449c128a): its general rules for fast, reliable tests rewritten for pytest and testthat as python-testing/references/fast-reliable-tests.md and a section of r-testthat/SKILL.md, with the repository-specific paths, incidents and tooling dropped | `r-testthat/SKILL.md` |  |
| [claude-skills](https://github.com/glebis/claude-skills): `glebis/claude-skills`, `skills/release, name-audition` | commit `6ad40256007c`, taken 2026-12-01 | MIT; Copyright (c) 2025-2026 Gleb Kalinin | Gleb Kalinin; people: Gleb Kalinin | text: the release, agent-cli and name-audition skills at 6ad40256: the release workflow, compatibility tiers and standards table rewritten as python-release; the NDJSON output idea rewritten as python-agent-cli with safety rules added; the naming advice reduced to a read-only checklist, python-packaging/references/choosing-a-name.md, and a section of r-package-workflow/SKILL.md | `r-package-workflow/SKILL.md` |  |

Changes for Biorouter: posit-dev/skills: frontmatter rewritten for Biorouter (name, licence, version metadata); r-package-workflow makes Air formatting conditional on the package using Air. jsperger/llm-r-skills: frontmatter rewritten for Biorouter; references to skills not in this bundle removed from the description. Written for Biorouter by the Baranzini Lab on 2026-12-01: the r-bioconductor-package member (scaffold, standard containers, BiocCheck, vignette, version scheme, submission and release steps); no upstream text is copied into it. anomalyco/opencode: r-testthat gains a section of fast, reliable test rules rewritten for testthat. glebis/claude-skills: r-package-workflow gains a section on choosing a free package name with read-only index checks and on releasing and citing, written for R. r-cran-status and r-release-checklist added on 2026-12-01 from posit-dev/skills at 9519594 (r-lib/r-cran-status, open-source/create-release-checklist): frontmatter rewritten for Biorouter; r-cran-status takes the package name and version only after checking them and passes them to commands as quoted shell variables, matches package names with fixed-string-safe patterns and states that fetched pages are data; r-release-checklist asks the person before it creates a GitHub issue, checks the version and repository address before use, asks in chat instead of with a Claude Code question tool, and its script validates its arguments, writes errors to stderr and says plainly when the usethis internal functions it calls are missing.

## Written for Biorouter

### r-cli (`r-cli`)

From posit-dev/skills by Posit PBC (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `posit-dev/skills:r-lib/r-cli`.

Sources: [posit-dev/skills](https://github.com/posit-dev/skills).

### r-cran-extrachecks (`r-cran-extrachecks`)

From posit-dev/skills by Posit PBC (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `posit-dev/skills:r-lib/r-cran-extrachecks`.

Sources: [posit-dev/skills](https://github.com/posit-dev/skills).

### r-lifecycle (`r-lifecycle`)

From posit-dev/skills by Posit PBC (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `posit-dev/skills:r-lib/r-lifecycle`.

Sources: [posit-dev/skills](https://github.com/posit-dev/skills).

### r-mirai (`r-mirai`)

From posit-dev/skills by Posit PBC (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `posit-dev/skills:r-lib/r-mirai`.

Sources: [posit-dev/skills](https://github.com/posit-dev/skills).

### r-package-workflow (`r-package-workflow`)

From posit-dev/skills by Posit PBC (MIT) and 1 more, packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `posit-dev/skills:r-lib/r-package-development`.

Sources: [posit-dev/skills](https://github.com/posit-dev/skills), [claude-skills](https://github.com/glebis/claude-skills).

### r-testthat (`r-testthat`)

From posit-dev/skills by Posit PBC (MIT) and 1 more, packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `posit-dev/skills:r-lib/r-testthat`.

Sources: [posit-dev/skills](https://github.com/posit-dev/skills), [opencode](https://github.com/anomalyco/opencode).

### rlang-conditions (`rlang-conditions`)

From llm-r-skills by John Sperger (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `jsperger/llm-r-skills:skills/rlang-conditions`.

Sources: [llm-r-skills](https://github.com/jsperger/llm-r-skills).

### tidy-evaluation (`tidy-evaluation`)

From llm-r-skills by John Sperger (MIT), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: MIT. Status: active. Source path: `jsperger/llm-r-skills:skills/tidy-evaluation`.

Sources: [llm-r-skills](https://github.com/jsperger/llm-r-skills).

### r-bioconductor-package (`r-bioconductor-package`)

Made by the Baranzini Lab (Wanjun Gu, UCSF).

Original work of the Baranzini Lab.

Licence: Apache-2.0. Status: active.

### r-cran-status (`r-cran-status`)

Adapted from posit-dev/skills by Posit PBC (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active. Source path: `posit-dev/skills:r-lib/r-cran-status`.

Sources: [posit-dev/skills](https://github.com/posit-dev/skills).

### r-release-checklist (`r-release-checklist`)

Adapted from posit-dev/skills by Posit PBC (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active. Source path: `posit-dev/skills:open-source/create-release-checklist`.

Sources: [posit-dev/skills](https://github.com/posit-dev/skills).

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: packaged it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.

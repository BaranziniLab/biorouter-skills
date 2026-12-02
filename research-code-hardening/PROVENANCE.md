# Provenance and credits: Research Code Hardening

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from savvy by UW-SSEC, University of Washington (BSD-3-Clause) and 5 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [savvy](https://github.com/uw-ssec/savvy): `uw-ssec/savvy`, `plugins/ai-research-workflows/skills/hardening-research-code` | commit `dcfafa2439ac`, taken 2026-12-01 | BSD-3-Clause; Copyright (c) 2026 University of Washington, eScience Institute, Scientific Software Engineering Center | UW-SSEC, University of Washington; people: Don Setiawan, Niki Burggraf, Cordero Core, Carlos Garcia Jurado Suarez, Anant Mittal, Anshul Tambay, Vraj Rajpura, Yongsin Park, Kshitij Dani, Praniket Walavalkar, Ishika Johari, David Beck, Vani Mandava | text: plugins/ai-research-workflows/skills/hardening-research-code at dcfafa2 (SKILL.md and references/techniques.md), rewritten in part as this item's SKILL.md and kept with edits as references/techniques.md | `SKILL.md`, `references/techniques.md` |  |
| [compound-science](https://github.com/James-Traina/compound-science): `James-Traina/compound-science`, `agents/review/numerical-auditor.md` | commit `1ddb81fffbd9`, taken 2026-12-01 | MIT (The README says the plugin's structure follows Every's compound-engineering plugin (MIT); no text of that plugin is used here.); Copyright (c) 2026 James Traina | James Traina | text: the numerical-auditor agent's floating-point, convergence, integration, random-number, conditioning, overflow and gradient checks (sections 1 to 7) and its cross-language replication protocol with its four difference classes, restated as references/estimation-numerics.md and references/cross-implementation.md | `references/estimation-numerics.md`, `references/cross-implementation.md` |  |
| [clo-author](https://github.com/hsantanna88/clo-author): `hsantanna88/clo-author`, `.claude/skills/analyze/config/replication-tolerances.json, .claude/skills/analyze/SKILL.md` | commit `142c9f7d5e71`, taken 2026-12-01 | MIT (The LICENSE adds: Portions of this software are derived from claude-code-my-workflow, Copyright (c) 2026 Pedro H. C. Sant'Anna, used under the MIT License. Both lines are kept in LICENSE-UPSTREAM.); Copyright (c) 2026 Hugo Sant'Anna | Hugo Sant'Anna; people: Pedro H. C. Sant'Anna | data: the replication tolerances for a second implementation (point estimates, standard errors, p-values near significance thresholds, exact sample sizes) and its rule that a divergence is a bug until explained, as the tolerance table and the parity classes | `references/cross-implementation.md` |  |
| [OpenScience](https://github.com/synthetic-sciences/openscience): `synthetic-sciences/openscience`, `backend/cli/skills/core/submitted-code` | commit `fea7c5e8c5b7`, taken 2026-12-01 | Apache-2.0 (The skill's front matter says MIT and the repository's LICENSE is Apache-2.0; the Apache-2.0 text and the repository's NOTICE are carried.); Copyright 2026 InkVell Inc. (Synthetic Sciences); its NOTICE file ships with this item in LICENSE-UPSTREAM | Synthetic Sciences (InkVell Inc.) | text: the submitted-code skill (the contract to extract, the rules for a self-contained re-runnable artifact, the rehearsal), adapted as references/rerunnable-code.md with edits and parts kept as published | `references/rerunnable-code.md` |  |
| [OpenWork](https://github.com/different-ai/openwork): `different-ai/openwork`, `.opencode/skills/dry-run-a-risky-change/SKILL.md` | commit `de0f88b56ee7`, taken 2026-12-01 | MIT (Everything outside the ee folder is MIT; the file used is outside it, and nothing from ee is used. The MIT text in the LICENSE names Different AI.); Copyright (c) 2026-present Different AI, Inc. | Different AI, Inc. | text: the dry-run skill's three levels (who changes, does it look right, does it behave right on real data) and its aggregate-only confidentiality rule, rewritten for research code as references/dry-run-before-change.md | `references/dry-run-before-change.md` |  |
| [ClawBio](https://github.com/ClawBio/ClawBio): `ClawBio/ClawBio`, `SECURITY-AUDIT.md` | commit `aff1e26a51ef`, taken 2026-12-01 | MIT (CITATION.cff carries the project's citation (DOI 10.5281/zenodo.19420648).); Copyright (c) 2026 Manuel Corpas | Manuel Corpas | text: the safety review of four production skills for silent degradation: the patterns (missing input read as normal, quiet defaults, swallowed errors, invented values, failed steps downgraded to warnings), the rule that tested and never tested are different states, and the three report states, reworded as references/silent-degradation.md | `references/silent-degradation.md` |  |

How each source asks to be cited:

- [savvy](https://github.com/uw-ssec/savvy): Don Setiawan, Niki Burggraf, Cordero Core, Carlos Garcia Jurado Suarez, Anant Mittal, Anshul Tambay, Vraj Rajpura, Yongsin Park, Kshitij Dani, Praniket Walavalkar, Ishika Johari, David Beck and Vani Mandava. savvy.

Changes for Biorouter: uw-ssec/savvy: SKILL.md follows the savvy skill at its newer commit with changes for Biorouter, and references/techniques.md is kept with the opening paragraph and the provenance section edited. Written for Biorouter: references/input-validation-and-contracts.md, references/determinism.md, references/recovery-and-coverage.md, references/biomedical-invariants.md, scripts/science_lint.py, scripts/contract_check.py and scripts/recovery_demo.py. Adapted: references/estimation-numerics.md and references/cross-implementation.md (compound-science and clo-author, in new words), references/rerunnable-code.md (OpenScience, with parts kept as published), references/dry-run-before-change.md (OpenWork) and references/silent-degradation.md (ClawBio).

## Ideas

- [Open Science Desktop](https://github.com/ai4s-research/open-science), a repository by The Open Science Desktop Contributors (AI4S Workbench) (MIT): the domain-correctness gate and the analysis-integrity gate, which report known error classes as structured findings and never claim correctness; written as the original scripts/science_lint.py and scripts/contract_check.py (the file named science_lint.py does not exist in that repository at the commit read). Ideas only, no text or code taken: scripts/science_lint.py shares 18 distinct six-word runs with the repository's gate scripts and scripts/contract_check.py shares 5; every one is Python boilerplate (imports, a main signature, isinstance chains) or an API name, and none is a sentence or a rule; SKILL.md and the guides share none; measured on 2026-12-01 at 44b66dd (11400 words read). Version read: 44b66dda6742b7154feb5f71c5af09c8bbf5580d.
- [RD-Agent](https://github.com/microsoft/RD-Agent), a repository by Microsoft Corporation (MIT): how each stage of its data-science loop checks the previous stage's files before the next one starts (a scores file must exist, model names must be unique, an ensemble row must be present, the column must carry the metric name, the submission must pass the platform's own format check), rewritten as the stage contracts in references/input-validation-and-contracts.md. Ideas only, no text or code taken: 0 shared six-word runs between the item's files and rdagent/scenarios/data_science/dev/runner/eval.py, test_eval.py and eval_tests/mle_submission_format_test.txt at 484776c (2478 words read), measured on 2026-12-01. Version read: 484776c211e4fbbeef03e0ec00d6bbee7362a4f4.

## Not used

- [Auto-Empirical-Research-Skills](https://github.com/brycewang-stanford/Auto-Empirical-Research-Skills) (`brycewang-stanford/Auto-Empirical-Research-Skills`, pin `e0f6130670da`): a CC BY-SA 4.0 aggregate whose vendored parts are LGPL-3.0-or-later, AGPL-3.0 or carry no licence. It was not read and nothing from it is in this item; the cross-language guides are written from each tool's own documentation.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: adapted it and wrote its added guides and scripts for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND BSD-3-Clause AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.
LICENSE-UPSTREAM also reproduces the NOTICE file of synthetic-sciences/openscience, as section 4(d) of the Apache License asks.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.

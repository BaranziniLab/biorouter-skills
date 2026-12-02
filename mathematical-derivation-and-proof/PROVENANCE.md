# Provenance and credits: Mathematical Derivation and Proof

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from math-proof and math-olympiad plugins by Anthropic (Apache-2.0) and 4 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [math-proof and math-olympiad plugins](https://github.com/anthropics/claude-plugins-official): `anthropics/claude-plugins-official`, `plugins/math-proof, plugins/math-olympiad` | commit `0fbfda5a91f4`, taken 2026-12-01 | Apache-2.0; no copyright line: the licence files (plugins/math-proof/LICENSE, plugins/math-olympiad/LICENSE, LICENSE) name no copyright holder; the source has no NOTICE file for these plugins | Anthropic; people: ecprice-ant, Ralph Furman, Tobin South | code, text: the siege and solo skills, the judge and worker agents and ledger.py of math-proof, and the verifier patterns, adversarial prompts, model tier defaults and presentation prompts of math-olympiad, as this item's scripts/ledger.py (near verbatim), the Prove protocol, judge and worker instructions, judge briefs, the audit rubric and the presentation pass | `SKILL.md`, `scripts/ledger.py`, `references/prove-protocol.md`, `references/judge.md`, `references/worker.md`, `references/judge-briefs.md`, `references/ledger-example.md`, `references/proof-audit-rubric.md`, `references/presentation-pass.md` |  |
| [K-Dense BYOK](https://github.com/K-Dense-AI/k-dense-byok): `K-Dense-AI/k-dense-byok`, `server/src/agent/subagents.ts` | commit `6a55f5ce6f4b`, taken 2026-12-01 | MIT; Copyright (c) 2026 K-Dense | K-Dense; people: Aubrey M. Brueckner, Darshil Patel, Yuhuan He, Timothy Kassis | text: the math-checker subagent brief in server/src/agent/subagents.ts, as the reviewer role for derivations in references/proof-audit-rubric.md | `references/proof-audit-rubric.md` |  |
| [ARIS](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep): `wanshuiyin/Auto-claude-code-research-in-sleep`, `skills/formula-derivation, skills/proof-writer, skills/proof-checker, skills/lean-formalize, skills/shared-references/reviewer-independence.md` | commit `da5ccc2a6bdf`, taken 2026-12-01 | MIT; Copyright (c) 2026 wanshuiyin | wanshuiyin; people: Yang Ruofeng, Maoli, Alex, thejesh23, Jianyang Zhang, Gaoyuan, Dennis-Huangm, SyntaxSmith | text: the formula-derivation, proof-writer, proof-checker and lean-formalize skills, its adversarial-review reference and the reviewer-independence note, as this item's derive and proof-package steps, the 21-category issue taxonomy, severity scale and side-condition table, and the optional Lean route | `SKILL.md`, `references/derive-and-estimator-theory.md`, `references/proof-audit-rubric.md`, `references/formalize-lean.md` |  |
| [compound-science](https://github.com/James-Traina/compound-science): `James-Traina/compound-science`, `skills/identification-proofs, agents/review/numerical-auditor.md` | commit `1ddb81fffbd9`, taken 2026-12-01 | MIT; Copyright (c) 2026 James Traina | James Traina; people: James Traina | text: the identification-proofs skill (the seven-part identification argument, the proposition template and the table of identification arguments by method) and the simulation and data-generating-process section of the numerical auditor, as the identification and simulation parts of references/derive-and-estimator-theory.md | `references/derive-and-estimator-theory.md` |  |
| [Data-Wise claude-plugins](https://github.com/Data-Wise/claude-plugins): `Data-Wise/claude-plugins`, `statistical-research/skills/research/method-transfer-engine, statistical-research/skills/mathematical/asymptotic-theory` | commit `f0c8935b994f`, taken 2026-12-01 | MIT; Copyright (c) 2025 Data-Wise | Data-Wise; people: Davood Tofighi | text: the method-transfer-engine protocol and the asymptotic-theory notes, the second rewritten with its errors corrected, as the method transfer, influence function and asymptotic normality parts of references/derive-and-estimator-theory.md | `references/derive-and-estimator-theory.md` |  |

How each source asks to be cited:

- [K-Dense BYOK](https://github.com/K-Dense-AI/k-dense-byok): Aubrey M. Brueckner, Darshil Patel, Yuhuan He and Timothy Kassis. K-Dense BYOK: An Open-Source AI Research Assistant That Runs Locally and Keeps a Hash-Chained Lab Notebook. arXiv:2610.00074 (2026). doi:10.48550/arXiv.2610.00074.

Changes for Biorouter: scripts/ledger.py is the plugin's script with only its docstring's first sentence, its usage line and a change notice edited; the siege and solo procedures, the judge and worker agents and the olympiad verifier material are rewritten for Biorouter's subagents and file tools, with lighter default settings, the worker and deep worker merged into one instruction text, the presentation template corrected to a complete file, the 20 versus 21 category count corrected to 21, and the plugin's install steps and unattended command line left out; the identification, influence function and method-transfer material is reworded, the asymptotic-theory rate statement for doubly robust estimators is corrected, and four biomedical worked examples, a panel-size rule, a noisier-reviewer threshold, a clean-before-verify step and two runnable checks are written for Biorouter.

## Ideas

- [compound-engineering-plugin](https://github.com/EveryInc/compound-engineering-plugin), a repository by Every: the plugin structure that compound-science says its own layout follows. Ideas only, no text or code taken: credited because compound-science names it; none of its files was read or copied.

## References

- Using simulation studies to evaluate statistical methods (ADEMP). Cite: Tim P. Morris, Ian R. White and Michael J. Crowther. Using simulation studies to evaluate statistical methods. Statistics in Medicine 38 (2019) 2074-2102.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: adapted it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.

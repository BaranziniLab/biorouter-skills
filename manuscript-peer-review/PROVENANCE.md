# Provenance and credits: Manuscript Peer Review

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

From Scientific Agent Skills by K-Dense Inc. (MIT) and 4 more, packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills): `K-Dense-AI/scientific-agent-skills`, `skills/peer-review` | commit `ec59a29a03d5`, taken 2026-11-22 | MIT; Copyright (c) 2025 K-Dense Inc. | K-Dense Inc.; people: Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel, Aubrey M. Brueckner | code, text, data: skills/peer-review at ec59a29, as this item's SKILL.md, assets/citation_references_template.csv, assets/claim_evidence_matrix_template.csv and 21 more files | `SKILL.md`, `assets/citation_references_template.csv`, `assets/claim_evidence_matrix_template.csv`, `assets/reporting_checklist_template.csv`, `assets/reporting_guidelines.json`, `assets/review_intake_template.json`, `assets/review_scaffold_template.md`, `assets/source_ledger.csv`, `assets/statistical_reproducibility_template.json`, `assets/study_profile_template.json`, `references/common_issues.md`, `references/ethical_review_practice.md`, `references/reporting_standards.md`, `references/security_validation.md`, `references/statistical_reproducibility.md`, `references/tool_reference.md`, `scripts/_common.py`, `scripts/audit_citations.py`, `scripts/audit_statistics_reproducibility.py`, `scripts/generate_review_scaffold.py`, `scripts/lint_review.py`, `scripts/select_reporting_guidelines.py`, `scripts/validate_claim_evidence.py`, `scripts/validate_review_intake.py` |  |
| [medsci-skills](https://github.com/Aperivue/medsci-skills): `Aperivue/medsci-skills`, `skills/self-review/references/phases/phase2_systematic_check.md, skills/revise/references/r2r_voice.md` | version v6.3.0, taken 2026-11-22 | MIT; Copyright (c) 2026 Aperivue (https://aperivue.com) | Aperivue; people: Yoojin Nam, Jinhoon Jeong, Namkug Kim | text: skills/self-review/references/phases/phase2_systematic_check.md, skills/revise/references/r2r_voice.md at 7e9d133, as this item's references/response-letter-voice.md and references/self-review-systematic-check.md | `references/response-letter-voice.md`, `references/self-review-systematic-check.md` |  |
| [Nature Skills](https://github.com/yuan1z0825/nature-skills): `yuan1z0825/nature-skills`, `skills/nature-response` | commit `96a89bc7ef78`, taken 2026-12-01 | Apache-2.0; no copyright line: no copyright holder line is published at the pin; the repository's LICENSE is the unmodified Apache-2.0 text | Yizhe Yuan and the Nature Skills contributors; people: Yizhe Yuan, Xinrui Ma, zhou-1314 | text: the comment severities, response action labels, work-status levels and reviewer-isolation rule of skills/nature-response at 96a89bc, rewritten in Biorouter words as references/responding-to-reviews.md | `references/responding-to-reviews.md` |  |
| [ARIS (Auto-claude-code-research-in-sleep)](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep): `wanshuiyin/Auto-claude-code-research-in-sleep`, `skills/rebuttal` | commit `da5ccc2a6bdf`, taken 2026-12-01 | MIT; Copyright (c) 2026 wanshuiyin | wanshuiyin; people: wanshuiyin | text: the issue board, the provenance, commitment and coverage gates, the response modes and the follow-up rules of skills/rebuttal/SKILL.md at da5ccc2, rewritten in Biorouter words as references/responding-to-reviews.md and references/conference-rebuttal.md; its reviewer-model calls, tool permissions and rendering steps are not taken | `references/responding-to-reviews.md`, `references/conference-rebuttal.md` |  |
| [AER-Skills](https://github.com/brycewang-stanford/AER-Skills): `brycewang-stanford/AER-Skills`, `skills/aer-rebuttal` | commit `85eae99fe593`, taken 2026-12-01 | MIT; Copyright (c) 2026 Bryce Wang | Bryce Wang; people: Bryce Wang | text: the one-move-per-comment rule, the triage of comment categories and the concede, clarify and decline guidance of skills/aer-rebuttal at 85eae99, rewritten in Biorouter words as references/responding-to-reviews.md; the letter template for economics journals is not taken | `references/responding-to-reviews.md` |  |

How each source asks to be cited:

- [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills): Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel and Aubrey M. Brueckner. Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents. arXiv:2609.00065 (2026). doi:10.48550/arXiv.2609.00065.
- [medsci-skills](https://github.com/Aperivue/medsci-skills): Yoojin Nam, Jinhoon Jeong and Namkug Kim. Deterministic Integrity Gates for LLM-Assisted Clinical Manuscript Preparation: An Auditable Biomedical Informatics Architecture. arXiv:2606.09500 (2026).

Changes for Biorouter: K-Dense-AI/scientific-agent-skills: renamed from peer-review; frontmatter rewritten for Biorouter; a Biorouter section appended. Aperivue/medsci-skills: two reference files copied (the self-review systematic check and the response-letter voice guide); references to medsci-skills commands and scripts not shipped here marked as such. Version 1.0.1 removes the vendor self-citation block that the source skill ended with. Version 1.1.0 adds an author-side mode: written for Biorouter, references/pre-submission-audit.md and references/conference-rebuttal.md, and references/responding-to-reviews.md (adapted from the three response workflows below, rewritten); SKILL.md is split into referee-side and author-side modes, each with its own confidentiality gate.

## Ideas

- [Anti-defensive writing skill](https://github.com/Adkid-Zephyr/anti-defensive-writing-Skill), a repository by Adkid-Zephyr, with Adkid-Zephyr (MIT; LICENSE at the pin is MIT (Copyright (c) 2026 Adkid-Zephyr); no text was taken, only the idea of the four checks): the idea of watching for four ways limits are worded badly (a local failure written as a verdict, a local result written as universal, process narration in Results, a new doubt in the last paragraph) as advisory rows of the audit in references/pre-submission-audit.md, written in original wording; the skill's advice to hide weaknesses is the opposite of this skill's rules and is not taken. Ideas only, no text or code taken: 0 shared six-word runs between references/pre-submission-audit.md, responding-to-reviews.md and conference-rebuttal.md and skills/anti-defensive-writing-en/SKILL.md at e65bd9d (953 words read), measured on 2026-12-01. Version read: e65bd9d8bf8ed8b9af809e5aff8237d76370876d.
- [Nature Paper Skills](https://github.com/Boom5426/Nature-Paper-Skills), a repository by Boom5426, with Boom5426 (MIT; the repository is MIT (Copyright (c) 2026 Boom5426) with an Apache-2.0 part; the three rebuttal-response files carry no licence of their own, so only ideas were used): the idea of a late-stage audit that checks the front half, figures, legends and methods against each other, as the structural checks of references/pre-submission-audit.md, written in original wording; the repository's rebuttal-response files carry no licence and were not used. Ideas only, no text or code taken: 0 shared six-word runs between the three new reference files and skills/core/submission-audit and skills/core/rebuttal-response at c5cfe02 (6,398 words read), measured on 2026-12-01 (one earlier draft phrase matched rebuttal-response and was reworded). Version read: c5cfe029b0453f687e5d81a92c4c36fe720118d0.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: packaged it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.

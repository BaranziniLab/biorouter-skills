# Provenance and credits: Lab Protocol and SOP Writing

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from K-Dense BYOK by K-Dense (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [K-Dense BYOK](https://github.com/K-Dense-AI/k-dense-byok): `K-Dense-AI/k-dense-byok`, `server/src/agent/subagents.ts, web/src/data/workflows.json` | commit `6a55f5ce6f4b`, taken 2026-12-01 | MIT; Copyright (c) 2026 K-Dense | K-Dense; people: Aubrey M. Brueckner, Darshil Patel, Yuhuan He, Timothy Kassis | text: the protocol-writer entry of subagents.ts and the draft-protocol entry of workflows.json at 6a55f5c, rewritten in new wording as this item's section skeleton (SKILL.md, references/sop-skeleton.md, assets/sop-template.md) and its \[NEEDS INPUT\] and \[ASSUMED\] markers (references/markers-and-units.md): the section list, the idea of a step table with quantities, times and temperatures, and the rule that a missing parameter is exposed and not invented; the persona's tool and sandbox wording, the interview tool and the placeholders were not kept | `SKILL.md`, `references/sop-skeleton.md`, `references/markers-and-units.md`, `assets/sop-template.md` |  |

How each source asks to be cited:

- [K-Dense BYOK](https://github.com/K-Dense-AI/k-dense-byok): Aubrey M. Brueckner, Darshil Patel, Yuhuan He and Timothy Kassis. K-Dense BYOK: An Open-Source AI Research Assistant That Runs Locally and Keeps a Hash-Chained Lab Notebook. arXiv:2610.00074 (2026). doi:10.48550/arXiv.2610.00074.

Changes for Biorouter: The section skeleton, the step-table idea, the two markers and the rule that a missing parameter is exposed and not invented are rewritten from the K-Dense BYOK protocol-writer persona and draft-protocol prompt (no six-word run is shared with the source). The safety lines and stop list, the sourcing and untrusted-text rules, the identifier and record rules, the computational variant, the review checklist, the draft linter and its tests, and the template's tables are written for Biorouter. The persona's open tool access, cross-project memory, model-switch advice and sandbox-save wording were not kept.

## Ideas

- [Biomni](https://github.com/snap-stanford/biomni), a repository by Biomni Team, Stanford SNAP (Apache-2.0): the rule that a generated protocol includes only what a source gives (no made-up specifications, catalogue numbers or equipment details) and that accuracy outranks completeness; no code, no vendor protocol text and no wording taken. Ideas only, no text or code taken: the PROTOCOL GENERATION rule (a1.py lines 1151 to 1155) read at the pinned commit as data; the skill's text is original and every retrieval step goes through Biorouter extensions, not the vendor helpers the rule names. Version read: 77488682d7f687486742a19f5177a1ea37cfb698. Cite: Kexin Huang, Serena Zhang, Hanchen Wang, Yuanhao Qu, Yingzhou Lu, Yusuf Roohani and others. Biomni: A General-Purpose Biomedical AI Agent. bioRxiv (2025).

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: adapted it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.

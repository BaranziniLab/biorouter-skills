# Provenance and credits: Cloning Construct Planning

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from motif by Jacob Vogan (MIT) and 1 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [motif](https://github.com/jvogan/motif): `jvogan/motif`, `src/bio` | commit `c4e12a721f9e`, taken 2026-12-01 | MIT; Copyright (c) 2025-2026 Jacob Vogan | Jacob Vogan; people: Jacob Vogan | text: the rules, defaults and thresholds of src/bio/golden-gate-fidelity.ts, src/bio/restriction-sites.ts, src/bio/primer-design.ts and src/artifacts/claude-science-construct-verification.ts (condition-matched ligation fidelity with its independence assumption, fail-closed restriction site counts and methylation states, primer defaults, and the three-state clone verification with its starting thresholds), read as text and rewritten in original wording across this item's SKILL.md and references; no code, data table or enzyme table is taken | `SKILL.md`, `references/golden-gate-planning.md`, `references/restriction-cloning-rules.md`, `references/primer-and-tail-rules.md`, `references/construct-verification.md` |  |
| [Biomni](https://github.com/snap-stanford/biomni): `snap-stanford/biomni`, `biomni/tool/molecular_biology.py` | commit `77488682d7f6`, taken 2026-12-01 | Apache-2.0; no copyright line: the licence file is the unfilled Apache-2.0 template and names no copyright holder; the repository has no NOTICE file at this commit; pyproject.toml names the author "Biomni Team" | the Biomni Team | text: the Golden Gate and transformation protocol parameters and the standard sequencing primer list of biomni/tool/molecular_biology.py at 7748868, rewritten as references/bench-parameters.md and references/primer-and-tail-rules.md; no code is used | `references/bench-parameters.md`, `references/primer-and-tail-rules.md` |  |

Changes for Biorouter: Rules and parameter tables rewritten in Biorouter's words as a planning skill that runs nothing; a first-call gate step, fail-closed wording, a not-scanned category, the three methylation states, a hand-over line and privacy handling for sequencing trace files added; the molar-amount constant corrected by a factor of 1,000; enzyme statements that a review found wrong left out; no code, kit table or count table included.

## References

- [Enabling one-pot Golden Gate assemblies of unprecedented complexity using data-optimized assembly design](https://doi.org/10.1371/journal.pone.0238592), by Pryor JM, Potapov V, Kucera RB, Bilotti K, Cantor EJ, Lohman GJS, PLOS ONE 15(9):e0238592 (2020), Creative Commons Attribution 4.0 (https://creativecommons.org/licenses/by/4.0/): the ligation-fidelity method (a conditional ratio per junction, multiplied over the set) and the descriptions of its five reaction conditions, summarised in references/golden-gate-planning.md; changes: the method is restated in new words and none of the count tables is reproduced; accessed 2026-12-01.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: adapted it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.

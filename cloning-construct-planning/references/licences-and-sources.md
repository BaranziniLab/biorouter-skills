# Sources, licences and what was changed

Made by the Baranzini Lab (Wanjun Gu, UCSF). Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.

This skill adapts rules and parameters from two public projects and cites one paper. It includes
no program code and no count tables.

## Projects adapted

- **motif**, by Jacob Vogan, MIT licence, "Copyright (c) 2025-2026 Jacob Vogan", read at commit
  c4e12a721f9e0cc6403e8859b6efb067256e0d62. Its source files for ligation fidelity, restriction
  sites, primer design and construct verification were read as text. The rules they follow
  (condition-matched fidelity, fail-closed site counts, methylation states, primer defaults, and
  the three-state verification with its starting thresholds) are restated here in Biorouter's words.
  The licence text is in `LICENSE-UPSTREAM`.
- **Biomni**, by the Biomni Team, Apache License 2.0, read at commit
  77488682d7f687486742a19f5177a1ea37cfb698. The standard sequencing primer list and the Golden Gate
  and transformation parameters were adapted into `bench-parameters.md` and
  `primer-and-tail-rules.md`. The licence text is in `LICENSE-UPSTREAM`. The project's own protocol
  text from Addgene and its code were not used.

## Paper and its data

- Pryor JM, Potapov V, Kucera RB, Bilotti K, Cantor EJ, Lohman GJS. "Enabling one-pot Golden Gate
  assemblies of unprecedented complexity using data-optimized assembly design." PLOS ONE 2020;
  15(9):e0238592. DOI 10.1371/journal.pone.0238592. The article and its supporting tables are
  published under the Creative Commons Attribution 4.0 licence,
  https://creativecommons.org/licenses/by/4.0/.
- Statement of changes: this skill takes from the paper only the method (the conditional ratio per
  junction and the product over the set) and the descriptions of the five reaction conditions, which
  are summarised in `golden-gate-planning.md` from motif's recorded metadata. The count tables are
  not reproduced. Nothing here is endorsed by the authors or by the publisher.

## Enzyme and primer facts

Enzyme facts must come from the vendor sheet or REBASE (Roberts RJ, Vincze T, Posfai J, Macelis D,
REBASE, Nucleic Acids Research) for the enzyme in hand. They are not supplied by this skill.

## What this skill changed

- Rewrote all rules and parameters in new wording for a planning skill that runs nothing.
- Added fail-closed wording, the not-scanned category, the three methylation states, a hand-over
  line, a gate step and privacy handling for trace files.
- Corrected the molar-amount constant (a factor of 1,000) and left out enzyme statements that a
  review found wrong.
- Left out kit lists, code, caches and any claim that a sequence is safe or would pass a screen.

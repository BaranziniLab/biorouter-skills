# Provenance and credits: Robustness and Sensitivity Analysis

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from compound-science by James Traina (MIT) and 2 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [compound-science](https://github.com/James-Traina/compound-science): `James-Traina/compound-science`, `skills/empirical-playbook/references/sensitivity-analysis.md` | version 1ddb81f, taken 2026-12-01 | MIT; Copyright (c) 2026 James Traina (the source's README says the plugin follows the compound-engineering pattern of Every; no text of that plugin is included) | James Traina; people: James Traina | text: skills/empirical-playbook/references/sensitivity-analysis.md at 1ddb81f, as the structure and tables of this item's references/design-based-checks.md, references/unmeasured-confounding.md and references/specification-curve-and-multiverse.md | `references/design-based-checks.md`, `references/specification-curve-and-multiverse.md`, `references/unmeasured-confounding.md` |  |
| [p-hacking-skills](https://github.com/brycewang-stanford/p-hacking-skills): `brycewang-stanford/p-hacking-skills`, `skills/07-phack-immunization/SKILL.md` | version 0.4.1, taken 2026-12-01 | MIT; Copyright (c) 2026 Bryce Wang | Bryce Wang; people: Bryce Wang | text: skills/07-phack-immunization/SKILL.md at 73b6fe6, as the honest-inference section of this item's references/specification-curve-and-multiverse.md; the engine and eval/prompts are not included | `references/specification-curve-and-multiverse.md` |  |
| [K-Dense BYOK](https://github.com/K-Dense-AI/k-dense-byok): `K-Dense-AI/k-dense-byok`, `server/pi-packages/kady-notebook/robustness-schema.ts` | version 6a55f5c, taken 2026-12-01 | MIT; Copyright (c) 2026 K-Dense | K-Dense; people: Aubrey M. Brueckner, Darshil Patel, Yuhuan He, Timothy Kassis | text, code: server/pi-packages/kady-notebook/robustness-schema.ts and docs/notebook-robustness.md at 6a55f5c, as the contract of this item's references/sensitivity-specification-contract.md, scripts/spec_contract.py and examples/specs-example.json; the remote upload path is not adopted | `examples/specs-example.json`, `references/sensitivity-specification-contract.md`, `scripts/spec_contract.py` |  |

How each source asks to be cited:

- [K-Dense BYOK](https://github.com/K-Dense-AI/k-dense-byok): Aubrey M. Brueckner, Darshil Patel, Yuhuan He and Timothy Kassis. K-Dense BYOK: An Open-Source AI Research Assistant That Runs Locally and Keeps a Hash-Chained Lab Notebook. arXiv:2610.00074 (2026). doi:10.48550/arXiv.2610.00074.

Changes for Biorouter: SKILL.md and the scripts are written for Biorouter; the references are rewritten in Biorouter's own words from the published methods, with their structure and some wording adapted from the sources above; corrections made on the way: the Oster Rmax bound, the common-outcome hazard-ratio conversion, the E-value interval rule for protective estimates, the minimum detectable effect factor and the ratio-scale bias factor on additive estimates.

## Ideas

- [claude-skills (spec-curve-sweep, robustness-battery)](https://github.com/zirui-song/claude-skills), a repository by Zirui Song, with Zirui Song (MIT): proposing the specification grid and its exclusions before running it, and reporting fragility straight. Ideas only, no text or code taken: 2 shared six-word runs between the item's current files and skills/spec-curve-sweep and skills/robustness-battery at 63c5e72 (1,207 words read), measured on 2026-12-01; both are the phrase 'explains the most variation in the estimate'. Version read: 63c5e72c81a2a4b8e2b7511e6c661b4c388c5d2b.
- [CausalPy placebo-in-time](https://github.com/pymc-labs/CausalPy), a repository by PyMC Labs (Apache-2.0): the placebo-in-time design: move the treatment date earlier, learn what the method does when nothing happened, and compare the real effect with that. Ideas only, no text or code taken: 0 shared six-word runs between the item's current files and causalpy/skills/running-placebo-analysis and causal-detective/reference/falsification_tests.md at 70104ad (1,587 words read), measured on 2026-12-01. Version read: 70104ad6747d988cea053e03abaea9db448f120b. Cite: PyMC Labs. CausalPy: Causal inference for quasi-experiments in Python (2026).
- [AER-Skills (aer-robustness)](https://github.com/brycewang-stanford/AER-Skills), a repository by Bryce Wang, with Bryce Wang (MIT): choosing checks by what a referee will ask: robustness, placebo and specification-curve families. Ideas only, no text or code taken: 0 shared six-word runs between the item's current files and skills/aer-robustness at 85eae99 (3,098 words read), measured on 2026-12-01. Version read: 85eae99fe5935c79c209f597a56c88899082a090.
- [claude-plugins (sensitivity-analyst)](https://github.com/Data-Wise/claude-plugins), a repository by Data-Wise (MIT): the list of sensitivity topics (confounding bounds, tipping points, measurement error, specification curves, reporting). Ideas only, no text or code taken: 9 shared six-word runs between the item's current files and statistical-research/skills/research/sensitivity-analyst/skill.md at f0c8935 (2,411 words read), measured on 2026-12-01; all nine are the title of VanderWeele and Ding (2017) or the standard definition of an E-value; no formula or code is carried over. Version read: f0c8935b994f0ee2cb7be385a838d17b28a55337.

## References

- [EValue, sensemakr, psacalc, robomit, HonestDiD, pretrends, rbounds and plausexog](https://github.com/cinelli/sensemakr).

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: adapted it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.

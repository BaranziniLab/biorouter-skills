# Provenance and credits: Causal Heterogeneity and Policy Learning

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from compound-science by James Traina (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [compound-science](https://github.com/James-Traina/compound-science): `James-Traina/compound-science`, `skills/causal-ml/references/high-dim-cross-fitting.md, skills/causal-ml/references/connections-traditional.md` | commit `1ddb81fffbd9`, taken 2026-12-01 | MIT; Copyright (c) 2026 James Traina | James Traina; people: James Traina | code, text: skills/causal-ml/references/high-dim-cross-fitting.md and connections-traditional.md at 1ddb81f, as this item's references/average-effect-dml.md and scripts/average_effect_dml.py: post-double-selection lasso, cross-fitting steps, the choice of K, and the connections of DML to OLS, IV and the lasso, rewritten | `references/average-effect-dml.md`, `scripts/average_effect_dml.py` |  |

Changes for Biorouter: SKILL.md is written for Biorouter; adapted: references/average-effect-dml.md and scripts/average_effect_dml.py, rewritten from two reference files of compound-science (the text in Biorouter's words, the code with group folds, a linear-nuisance self-check and a simulated-data demonstration added); the Stata ddml pointer, the DML-PLIV note's package names and the PDS-lasso penalty advice outside the source are written for Biorouter.

## Ideas

- [compound-engineering-plugin](https://github.com/EveryInc/compound-engineering-plugin), a repository by Every (MIT): the workflow pattern that compound-science, the source of this item's average-effect DML reference, says it follows; credited as the pattern only, no file of it is used. Ideas only, no text or code taken: compound-science's README names it as the inspiration (README.md line 244 at 1ddb81f); no text or code of it was read or taken for this item. Cite: Every. compound-engineering-plugin.

## References

- [EconML](https://github.com/py-why/EconML), by Microsoft Research ALICE, now PyWhy.
- Double/debiased machine learning, by Victor Chernozhukov and colleagues. Cite: Double/debiased machine learning for treatment and structural parameters. The Econometrics Journal 21, C1-C68 (2018).
- Inference on treatment effects after selection among high-dimensional controls, by Alexandre Belloni, Victor Chernozhukov and Christian Hansen. Cite: Inference on treatment effects after selection among high-dimensional controls. The Review of Economic Studies 81(2), 608-650 (2014).
- [ddml for Stata](https://github.com/aahrens1/ddml), by Achim Ahrens, Christian B. Hansen, Mark E. Schaffer and Thomas Wiemann. Cite: ddml: Double/debiased machine learning in Stata. The Stata Journal 24(1), 3-45 (2024).

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: adapted it for Biorouter

## Earlier versions

- Ideas for an earlier version: [Auto-Empirical Research Skills](https://github.com/brycewang-stanford/Auto-Empirical-Research-Skills), a repository by Bryce Wang, CoPaper.AI (CC-BY-SA-4.0): the topic of version 1.0.0 (2026-07-01), a template shell; version 1.1.0 is a rewrite. Ideas only, no text or code taken: 1.1.0 says it copies no upstream text; see the current evidence below; current files: 1 shared six-word run between the item's current files and Auto-Empirical Research Skills at e0f6130 (4746508 words read), measured on 2026-11-27; most in plugins/empirical-analysis-r/skills/pipeline/SKILL.md (1). Cite: Bryce Wang. Auto-Empirical Research Skills (AERS).

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.

# Provenance and credits: Clinical AI Modeling

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from Scientific Agent Skills by K-Dense Inc. (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills): `K-Dense-AI/scientific-agent-skills`, `skills/pyhealth` | version v2.72.0, taken 2026-12-01 | MIT; Copyright (c) 2025 K-Dense Inc. | K-Dense Inc.; people: Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel, Aubrey M. Brueckner | text: skills/pyhealth at c21d13b, as the task map and the label, split and cache checks of this item's references/pyhealth-tasks.md | `references/pyhealth-tasks.md` |  |
| [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills): `K-Dense-AI/scientific-agent-skills`, `skills/scikit-survival` | version v2.72.0, taken 2026-12-01 | MIT; Copyright (c) 2025 K-Dense Inc. | K-Dense Inc.; people: Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel, Aubrey M. Brueckner | text: skills/scikit-survival at c21d13b, as the metric contracts, time-grid support rules and calibration cautions behind this item's references/time-to-event.md | `references/time-to-event.md` |  |

How each source asks to be cited:

- [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills): Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel and Aubrey M. Brueckner. Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents. arXiv:2609.00065 (2026). doi:10.48550/arXiv.2609.00065.

Changes for Biorouter: SKILL.md is rewritten for Biorouter, and the two references named above are written in Biorouter's words from K-Dense's PyHealth and scikit-survival skills; their executable examples, command-line tools and package-specific instructions are not included. The reporting, sample-size, calibration and transport references and the three scripts (sample_size.py, calibration_check.py, time_to_event_metrics.py) are written for Biorouter from the cited literature.

Maintained in this repository: the copy is not resynced from its source.

## Ideas

- [AIPOCH medical research skills](https://github.com/aipoch/medical-research-skills), a repository by AIPOCH, with AIPOCH (MIT): the four analysis templates on nomograms, calibration curves, time-dependent ROC curves and external validation (time-dependent-roc, nomogram-construction, model-calibration-curve, external-model-validation). They were read and their defects found: the time unit guessed from the largest follow-up value, a C-index for a risk score computed without reversing the direction, validation groups split at the validation cohort's own median, and calibration summarised as the mean of curve points. The guidance and the scripts in this item are written from the methods literature instead. Ideas only, no text or code taken: 3 shared six-word runs between the item's current files and the four template folders at e12621d (23144 words read, tests and data files excluded), measured on 2026-12-01; all three are the phrase 'finite and greater than 0' in an input check; most in external-model-validation/scripts/functions.R (3). Version read: e12621d6a3bdc8ef2def65d467bcf0590cbf761a. Cite: AIPOCH. medical-research-skills. https://github.com/aipoch/medical-research-skills.

## References

- [TRIPOD+AI statement](https://doi.org/10.1136/bmj-2023-078378), by Gary S Collins, Karel G M Moons, Paula Dhiman and co-authors: the reporting checklist that references/reporting-checklists.md walks through; the checklist itself is not reproduced. Cite: Collins GS, Moons KGM, Dhiman P, et al. TRIPOD+AI statement: updated guidance for reporting clinical prediction models that use regression or machine learning methods. BMJ 2024;385:e078378.
- [TRIPOD-LLM reporting guideline](https://doi.org/10.1038/s41591-024-03425-5), by Jack Gallifant, Majid Afshar, Saleem Ameen and co-authors: the reporting guideline for language-model studies that the LLM add-on follows; its items are not reproduced. Cite: Gallifant J, Afshar M, Ameen S, et al. The TRIPOD-LLM reporting guideline for studies using large language models. Nature Medicine 2025;31:60-69.
- [PROBAST+AI](https://doi.org/10.1136/bmj-2024-082505), by Karel G M Moons, Johanna A A Damen, Tabea Kaul and co-authors: the appraisal tool that the risk-of-bias pass follows; its signalling questions are not reproduced. Cite: Moons KGM, Damen JAA, Kaul T, et al. PROBAST+AI: an updated quality, risk of bias, and applicability assessment tool for prediction models using regression or artificial intelligence methods. BMJ 2025;388:e082505.
- [PROBAST](https://doi.org/10.7326/m18-1376), by Robert F Wolff, Karel G M Moons, Richard D Riley and co-authors: the four-domain structure of the risk-of-bias pass. Cite: Wolff RF, Moons KGM, Riley RD, et al. PROBAST: a tool to assess the risk of bias and applicability of prediction model studies. Annals of Internal Medicine 2019;170:51-58.
- [Riley sample size for developing a prediction model](https://doi.org/10.1136/bmj.m441), by Richard D Riley, Joie Ensor, Kym I E Snell and co-authors: the three criteria for a binary outcome that scripts/sample_size.py computes, written from the published formulas. Cite: Riley RD, Ensor J, Snell KIE, et al. Calculating the sample size required for developing a clinical prediction model. BMJ 2020;368:m441. With Riley RD, Snell KIE, Ensor J, et al., Statistics in Medicine 2019;38:1262-1275 and 38:1276-1296.
- [Riley note on the Cox-Snell R2 from a C statistic](https://doi.org/10.1002/sim.8806), by Richard D Riley, Ben Van Calster, Gary S Collins: the route from a published C-statistic to the anticipated R squared. Cite: Riley RD, Van Calster B, Collins GS. A note on estimating the Cox-Snell R2 from a reported C statistic (AUROC) to inform sample size calculations for developing a prediction model with a binary outcome. Statistics in Medicine 2021;40:859-864.
- [Riley minimum sample size for external validation](https://doi.org/10.1002/sim.9025), by Richard D Riley, Thomas P A Debray, Gary S Collins and co-authors: the precision-based sample size for validating a model. Cite: Riley RD, Debray TPA, Collins GS, et al. Minimum sample size for external validation of a clinical prediction model with a binary outcome. Statistics in Medicine 2021;40:4230-4251.
- [A calibration hierarchy for risk models](https://doi.org/10.1016/j.jclinepi.2015.12.005), by Ben Van Calster, Daan Nieboer, Yvonne Vergouwe and co-authors: the four levels of calibration in references/recalibration-and-transportability.md. Cite: Van Calster B, Nieboer D, Vergouwe Y, De Cock B, Pencina MJ, Steyerberg EW. A calibration hierarchy for risk models was defined: from utopia to empirical data. Journal of Clinical Epidemiology 2016;74:167-176.
- [Updating methods for a clinical prediction model](https://doi.org/10.1016/j.jclinepi.2007.04.018), by Kristel J M Janssen, Karel G M Moons, Cor J Kalkman, Diederick E Grobbee, Yvonne Vergouwe: the ladder of model updating methods. Cite: Janssen KJM, Moons KGM, Kalkman CJ, Grobbee DE, Vergouwe Y. Updating methods improved the performance of a clinical prediction model in new patients. Journal of Clinical Epidemiology 2008;61:76-86.
- [Framework for the interpretation of external validation](https://doi.org/10.1016/j.jclinepi.2014.06.018), by Thomas P A Debray, Yvonne Vergouwe, Hendrik Koffijberg and co-authors: the split between case-mix and relatedness when a model is validated elsewhere. Cite: Debray TPA, Vergouwe Y, Koffijberg H, Nieboer D, Steyerberg EW, Moons KGM. A new framework to enhance the interpretation of external validation studies of clinical prediction models. Journal of Clinical Epidemiology 2015;68:279-289.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: wrote it

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.

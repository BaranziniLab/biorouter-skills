# Provenance and credits: Target Trial Emulation

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from medical-research-skills by AIpoch (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [medical-research-skills](https://github.com/aipoch/medical-research-skills): `aipoch/medical-research-skills`, `awesome-med-research-skills/Protocol%20Design/real-world-evidence-study-designer` | commit `e12621d6a3bd`, taken 2026-12-02 | MIT; Copyright (c) 2026 AIpoch (The licence file names the holder as AIpoch; the skill's frontmatter writes the organisation as AIPOCH. The item's git history shows one account name, lisiyang, a committer identity and not a published author credit, so no person is credited. The origin was traced: the repository says its skills are developed in-house and the item states no upstream copy.) | AIpoch | text: the real-world-evidence-study-designer skill at e12621d (its folder name has a space, written %20 in the path): the fit check for a real-world evidence design with its three-way ruling on target trial emulation, the comparison of what EHR, claims and registry sources capture, the time-zero and baseline rules, the mandatory bias review and the matching of the analysis family to the data, reworded as this item's intake step, source table, time-zero rules, bias table and estimation notes; its persona line, fixed redirect, A to L template, case-control exclusion, moving-branch link and evaluation JSON are not carried over | `SKILL.md`, `references/protocol-table.md`, `references/design-choices.md`, `references/estimation.md`, `references/biases.md`, `references/data-sources-and-cohorts.md` |  |

Changes for Biorouter: Adapted in new words from the AIpoch real-world-evidence-study-designer skill. Added: the target trial protocol table written before data with a fit rating for each element, new-user, active-comparator, grace-period and clone-censor-weight designs, estimation with propensity scores, weighting, marginal structural models and the g-formula, a bias table with the design fix for each bias, negative controls with a hand-off to robustness-and-sensitivity-analysis, cohort definitions on OMOP before the identified warehouse with recorded code lists, a data-dictionary-only rule, an IRB, data use agreement and minimum necessary line, small-cell suppression, de-identification before anything leaves a private chat, no data query without approval, reporting to TARGET, RECORD-PE and STROBE, and scripts/protocol_checklist.py, a standard-library script that turns the protocol table into a pass, caveat or fail record, with tests. Removed: the persona line, the fixed redirect that stops the conversation, the A to L output template, the exclusion of case-control designs, the link to the upstream moving branch and the vendor evaluation JSON. Made by the Baranzini Lab (Wanjun Gu, UCSF) for its own text and code.

Maintained in this repository: the copy is not resynced from its source.

## References

- [Using big data to emulate a target trial when a randomized trial is not available](https://doi.org/10.1093/aje/kwv254), by Miguel A. Hernan; James M. Robins: the target trial framework this skill follows; no text is reproduced. Cite: Hernan MA, Robins JM. Using big data to emulate a target trial when a randomized trial is not available. Am J Epidemiol 2016;183:758-764. doi:10.1093/aje/kwv254.
- [TARGET statement](https://doi.org/10.1136/bmj-2025-087179), by Aidan G. Cashin, Harrison J. Hansford, Miguel A. Hernan and co-authors: the reporting checklist the skill points to; the checklist itself is not reproduced. Cite: Cashin AG, Hansford HJ, Hernan MA, and colleagues. Transparent reporting of observational studies emulating a target trial: the TARGET statement. BMJ 2025;390:e087179. doi:10.1136/bmj-2025-087179.
- [RECORD-PE statement](https://doi.org/10.1136/bmj.k3532), by Sinead M. Langan, Sigrun A. Schmidt, Kevin Wing and co-authors: the reporting extension for drug studies the skill points to; the checklist itself is not reproduced. Cite: Langan SM, Schmidt SA, Wing K, and colleagues. The reporting of studies conducted using observational routinely collected health data statement for pharmacoepidemiology (RECORD-PE). BMJ 2018;363:k3532. doi:10.1136/bmj.k3532.
- [RECORD statement](https://doi.org/10.1371/journal.pmed.1001885), by Eric I. Benchimol, Liam Smeeth, Astrid Guttmann and co-authors: the reporting extension for routinely collected data the skill points to; the checklist itself is not reproduced. Cite: Benchimol EI, Smeeth L, Guttmann A, and colleagues. The REporting of studies Conducted using Observational Routinely-collected health Data (RECORD) statement. PLoS Med 2015;12:e1001885. doi:10.1371/journal.pmed.1001885.
- [STROBE statement](https://doi.org/10.1016/S0140-6736%2807%2961602-X), by Erik von Elm, Douglas G. Altman, Matthias Egger and co-authors: the base reporting guideline the skill points to; the checklist itself is not reproduced. Cite: von Elm E, Altman DG, Egger M, Pocock SJ, Gotzsche PC, Vandenbroucke JP. The Strengthening the Reporting of Observational Studies in Epidemiology (STROBE) statement: guidelines for reporting observational studies. Lancet 2007;370:1453-1457. doi:10.1016/S0140-6736(07)61602-X.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: wrote it for Biorouter and adapted parts of it from the source

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.

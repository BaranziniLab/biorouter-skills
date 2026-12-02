# Provenance and credits: Research Integrity Forensics

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from ai4s-skills by The AI4S Skills Contributors (MIT) and 1 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [ai4s-skills](https://github.com/ai4s-research/ai4s-skills): `ai4s-research/ai4s-skills`, `skills/integrity-auditor/SKILL.md, skills/integrity-auditor/references/00-incremental-execution.md, skills/integrity-auditor/references/01-image-evidence.md, skills/integrity-auditor/references/04-evidence-grading.md, skills/integrity-auditor/references/05-quality-gate.md, skills/integrity-auditor/templates/audit_report.md, skills/integrity-auditor/forensics_tools/decimal_match.py, skills/integrity-auditor/forensics_tools/xlsx_aggregate_consistency.py, skills/integrity-auditor/forensics_tools/magnitude_consistency.py, skills/integrity-auditor/forensics_tools/panel_split.py, skills/integrity-auditor/forensics_tools/image_dup.py, skills/integrity-auditor/forensics_tools/image_dup_orb.py, skills/integrity-auditor/forensics_tools/channel_check.py` | version 2519e8d, taken 2026-12-02 | MIT; Copyright (c) 2026 ai4s-research (CITATION.cff names the authors as The AI4S Skills Contributors; the LICENSE holder line is ai4s-research; both are quoted as published) | The AI4S Skills Contributors; people: The AI4S Skills Contributors, ai-boost | text, code: the integrity-auditor skill at 2519e8d, as the structure of this item's references/workflow-and-persistence.md, image-evidence.md, evidence-grading.md and quality-gate.md, templates/audit_report.md, and the design of the source-data sweep, the unit check, the panel splitter, the hash and feature duplicate finders, the channel check and the gate script: small saved batches, the image checks and their benign readings, the four evidence levels with a requested-raw-data field, the hard and soft gates, and the decimal-pattern and aggregate sweeps. The slug cross-checks of the paper-writer pipeline, the command-line downloads with a browser user agent, the paywall and supplement-route recipes, the named cases and audits, the validated-threshold claims and the arithmetic reference are not carried over; the GRIM, GRIMMER and SPRITE material is written from the primary papers | `SKILL.md`, `references/workflow-and-persistence.md`, `references/image-evidence.md`, `references/evidence-grading.md`, `references/quality-gate.md`, `templates/audit_report.md`, `scripts/source_data_sweep.py`, `scripts/magnitude_consistency.py`, `scripts/panel_split.py`, `scripts/image_dup.py`, `scripts/image_dup_orb.py`, `scripts/channel_check.py`, `scripts/check_audit.py` |  |
| [Nature-Paper-Skills](https://github.com/Boom5426/Nature-Paper-Skills): `Boom5426/Nature-Paper-Skills`, `skills/core/stats-reporting-audit/references/common-failure-modes.md, skills/core/stats-reporting-audit/references/figure-statistics.md` | version c5cfe02, taken 2026-12-02 | Apache-2.0; Copyright (c) 2026 Boom5426 (the repository's NOTICE lists stats-reporting-audit as an Apache-2.0 skill vendored from the nature-statistics skill of Yuan1z0825/nature-skills; the Apache licence file it ships is the unfilled template and names no holder; the repository's own text is MIT under the same holder line, and the NOTICE file is carried. The licence file of nature-skills names no holder either; its README names Yuan Yizhe as founder, and the two files taken there were written by Xin rui and sketch, credited as the commits carry the names); its NOTICE file ships with this item in LICENSE-UPSTREAM | Boom5426; the vendored stats-reporting-audit skill comes from the nature-statistics skill of nature-skills by Yuan Yizhe (Yuan1z0825); people: Boom5426, Yuan Yizhe (Yuan1z0825), Xin rui, sketch | text: the independent-unit, analysis-against-design, declared-against-reported, multiple-comparison, interaction, exclusion and figure-legend checks of stats-reporting-audit at c5cfe02, shortened and rewritten as screening questions in this item's references/reporting-design-checks.md; the drafting mode, the Chinese-language and journal-specific parts and the ready-to-paste text are not included | `references/reporting-design-checks.md` |  |

Changes for Biorouter: The statistics checker, the source-data and unit scripts, the tests and the gate are written for Biorouter. The image and persistence references and the report template are rewritten from the integrity-auditor structure with these changes: the slug cross-checks, paywall routes, browser-style downloads and named cases are removed; every download goes through an allowlist downloader that needs the person's approval and a non-private chat; the decimal sweep uses an exact binomial tail with a Holm correction over every signature and skips sheets of means of a few values in place of a ratio rule; workbooks are read through bounded zip and XML readers; the feature matcher adds a RANSAC inlier count, a text mask, a mirror pass and size limits; one level marker is used by the findings, the report and the gate; the report never contacts anyone.

## Ideas

- [Auto-claude-code-research-in-sleep (integrity-forensics)](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep), a repository by wanshuiyin, with wanshuiyin (MIT): that a sweep reports what ran and what did not, that a clean result means no flag in the evidence at hand and not an acquittal, that a finding is never worded as a verdict, and that decisions about findings go to an append-only list the person controls (the skill's clone-and-run launcher is not used). Ideas only, no text or code taken: 0 shared six-word runs between the item's files and skills/integrity-forensics/SKILL.md at da5ccc2 (2,521 words read), measured on 2026-12-02; nothing was run. Version read: da5ccc2a6bdf560631c0236c4902797a5a30c37a.
- [academic-research-skills-codex (academic-paper-reviewer)](https://github.com/Imbad0202/academic-research-skills-codex), a repository by Cheng-I Wu, with Cheng-I Wu (CC-BY-NC-4.0): the division of labour in which the model only transcribes reported values exactly as printed, with trailing zeros, rounding rule, scale limits and SD convention, and a script computes every verdict, with a stated declaration when nothing can be recomputed, and manuscript text treated as data under transcription (no text or code was copied). Ideas only, no text or code taken: 2 shared six-word runs between the item's files and the methodology reviewer agent and statistical reporting standards at d300ddcc (10,445 words read), measured on 2026-12-02; no sentence or code was copied. Version read: d300ddcc.

## References

- [Brown and Heathers, The GRIM test (2017), Social Psychological and Personality Science 8(4):363-369](https://doi.org/10.1177/1948550616673876).
- [Anaya, The GRIMMER test (2016), PeerJ Preprints 4:e2400v1](https://doi.org/10.7287/peerj.preprints.2400v1).
- [Heathers, Anaya, van der Zee and Brown, Recovering data from summary statistics: SPRITE (2018), PeerJ Preprints 6:e26968v1](https://doi.org/10.7287/peerj.preprints.26968v1).
- [Nuijten and colleagues, The prevalence of statistical reporting errors in psychology (2016), Behavior Research Methods 48:1205-1226](https://doi.org/10.3758/s13428-015-0664-2).
- [Altman and Bland, How to obtain the P value from a confidence interval (2011), BMJ 343:d2304](https://doi.org/10.1136/bmj.d2304).
- [Altman and Bland, How to obtain the confidence interval from a P value (2011), BMJ 343:d2090](https://doi.org/10.1136/bmj.d2090).

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: adapted it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.
LICENSE-UPSTREAM also reproduces the NOTICE file of Boom5426/Nature-Paper-Skills, as section 4(d) of the Apache License asks.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.

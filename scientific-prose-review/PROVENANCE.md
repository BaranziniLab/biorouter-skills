# Provenance and credits: Scientific Prose Review

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from sciwrite by Lorena A. Barba (CC-BY-4.0) and 1 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [sciwrite](https://github.com/labarba/sciwrite): `labarba/sciwrite`, `skills/sciwrite/SKILL.md, skills/sciwrite/references` | commit `5b2ef3bb4477`, taken 2026-11-22 | CC-BY-4.0; Copyright (c) 2026 Lorena A. Barba (the licence files also name: Copyright (c) 2026, Lorena A. Barba; people: labarba/sciwrite publishes Kyle Niemeyer as the author of Pass 6 (summary paragraph structure): README.md, Acknowledgments: 'Pass 6 was contributed by Kyle Niemeyer'; HISTORY.md, August 2026 section: 'Contributed by Kyle Niemeyer in #3'; CHANGELOG.md, 1.0.0 entry: 'Contributed by Kyle Niemeyer in #3' at 5b2ef3b, and its history: commit 18cc830 ('Add Pass 6: Nature summary paragraph audit', 2026-08-11, by Kyle Niemeyer), merged as pull request 3 from the account kyleniemeyer on 2026-10-27; his text is under sciwrite's CC-BY-4.0: the repository's LICENSE ('Copyright (c) 2026 Lorena A. Barba', CC BY 4.0) was in place before his commit and is unchanged at the pin, and its README's License section says 'The skill, its reference files, the documentation and the test passages are licensed under CC BY 4.0'; sciwrite publishes no copyright line in his name) | Lorena A. Barba; people: Kyle Niemeyer | text: skills/sciwrite/SKILL.md, skills/sciwrite/references at 5b2ef3b, as this item's SKILL.md, references/section-guidance.md and references/summary-paragraph.md; Pass 6 (summary paragraph structure) is Kyle Niemeyer's text (83.7% of references/summary-paragraph.md's six-word runs and 7.9% of SKILL.md's are in the lines his commit added, measured 2026-11-27) | `SKILL.md`, `references/section-guidance.md`, `references/summary-paragraph.md` |  |
| [Awesome Research Skills (sci-ssci-polishing)](https://github.com/Yila-AI/awesome-research-skills): `Yila-AI/sci-ssci-skills`, `skills/sci-ssci-polishing/SKILL.md, skills/sci-ssci-polishing/references/invariants.md, skills/sci-ssci-polishing/scripts/check_invariants.py` | commit `d7dbf5e97868`, taken 2026-12-01 | Apache-2.0; no copyright line: the LICENSE file at the pin is the unmodified Apache License 2.0 with its appendix template unfilled, so it names no copyright holder; CITATION.cff names the authors as Yila-AI Contributors; the repository has no NOTICE file at the pin; the repository was renamed from Yila-AI/sci-ssci-skills to Yila-AI/awesome-research-skills and the old address redirects; the files taken were committed by the account MissOrangePeel (not a copyright statement) | Yila-AI | code, text: the claim-strength ladder and the split of what an edit must preserve (exact tokens, then meaning) from references/invariants.md, and the idea of comparing source and revision as counts of extracted tokens, with its protected-terms comparison, from scripts/check_invariants.py, all at d7dbf5e; skills/sci-ssci-polishing/SKILL.md was read for its preservation audit step. They are rewritten and extended as this item's references/claim-strength.md and scripts/check_edit_preserves.py; the script shares no function with the original | `references/claim-strength.md`, `scripts/check_edit_preserves.py`, `scripts/test_check_edit_preserves.py` |  |

How each source asks to be cited:

- [sciwrite](https://github.com/labarba/sciwrite): Lorena A. Barba. SciWrite: an Agent Skill for reviewing the writing quality of scientific manuscripts. doi:10.5281/zenodo.23728600.
- [Awesome Research Skills (sci-ssci-polishing)](https://github.com/Yila-AI/awesome-research-skills): Yila-AI Contributors. Awesome Research Skills. https://github.com/Yila-AI/awesome-research-skills.

Changes for Biorouter: labarba/sciwrite: renamed from sciwrite to scientific-prose-review; frontmatter rewritten for Biorouter; the evals folder left out; text otherwise unchanged. Version 1.1.0 adds, written for Biorouter: SKILL.md's section on checking a revision against the original, references/claim-strength.md, scripts/check_edit_preserves.py and scripts/test_check_edit_preserves.py; the ladder and the preservation tiers in them are adapted from the Yila-AI skill sci-ssci-polishing (Apache-2.0).

## Ideas

- [academic-humanizer](https://github.com/AIScientists-Dev/academic-humanizer), a repository by AIScientists-Dev (MIT): the habit of ending an edit with a short change report that confirms no number, equation or citation was altered, as the closing paragraph of SKILL.md's new section (the Output section of its SKILL.md, read at the pin; written in Biorouter's own words). Ideas only, no text or code taken: the Output section of its SKILL.md is two sentences and the closing paragraph of the new SKILL.md section is written from scratch around the check's own findings; read at 94b88b23703bed7df507acae7d6d5876209a0cdf, whose LICENSE is MIT, Copyright (c) 2026 AIScientists-Dev. Version read: 94b88b23703bed7df507acae7d6d5876209a0cdf. Cite: AIScientists-Dev. academic-humanizer.

## References

- [Writing in the Sciences](https://www.coursera.org/learn/sciwrite), by Kristin Sainani, Stanford University (CC BY (version not stated); as sciwrite states it for the course's video lectures: 'CC-BY lectures' (SKILL.md front matter) and 'The original video lectures are available on YouTube under a CC BY license' (README, Acknowledgments, linking https://www.youtube.com/playlist?list=PLVc-QdfGfSl2Ntc6CvIP83Nj_uHTSdNSw); the item copies no lecture material except through sciwrite's text): the writing methodology sciwrite applies, which reaches the item through sciwrite's own text: sciwrite's CITATION.cff lists the course under references, its SKILL.md front matter gives 'source: Kristin Sainani, Writing in the Sciences (Stanford, CC-BY lectures)', and its README says the methodology is drawn from Dr. Kristin Sainani's Writing in the Sciences course at Stanford University (labarba/sciwrite at 5b2ef3b). Cite: Kristin Sainani. Writing in the Sciences. Stanford University. https://www.coursera.org/learn/sciwrite.
- [How to construct a Nature summary paragraph](https://www.nature.com/documents/nature-summary-paragraph.pdf), by Springer Nature (not stated; sciwrite's README calls the document the property of Springer Nature, referenced and not reproduced; the item copies none of its text): the sequence of rhetorical moves and sentence budgets Pass 6 checks a summary paragraph against; sciwrite's README at 5b2ef3b says Pass 6 follows this guide and that the document, the property of Springer Nature, is referenced, not reproduced (the item names Nature's structure in references/summary-paragraph.md). Cite: Nature. How to construct a Nature summary paragraph. September 2019. https://www.nature.com/documents/nature-summary-paragraph.pdf.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: packaged it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under CC-BY-4.0 AND Apache-2.0.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.

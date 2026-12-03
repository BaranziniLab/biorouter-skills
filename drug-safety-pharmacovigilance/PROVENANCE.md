# Provenance and credits: Drug Safety and Pharmacovigilance

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Made by the Baranzini Lab (Wanjun Gu, UCSF), with ideas from openfda_database skill (Google LLC) and 4 more.

Written by the Baranzini Lab. The sources below shaped its design; none of their text or code is included.

## Ideas

- [openfda_database skill](https://github.com/google-deepmind/science-skills), a repository by Google LLC, with Victoria Johnston, Artem Sobolev, Michael O'Neill (Apache-2.0; scripts are Apache-2.0 (Copyright 2026 Google LLC) and the skill text and references are CC BY 4.0; nothing from either is copied): the facts of openFDA's search syntax that the query discipline page states in new words (an unquoted hyphen means NOT, .exact for whole phrases and counts, YYYYMMDD dates and ranges, drug/ndc lists only marketed products so fall back to drug/label, MedDRA preferred terms only, the endpoint map and the request limits). Ideas only, no text or code taken: 0 shared six-word runs between this item's SKILL.md and references and skills/openfda_database/SKILL.md, references/api_endpoints.md, references/recipes.md and scripts/openfda_query.py at 370f8f3 (4578 words read), measured on 2026-12-01; the upstream's instructions to the agent were read as data and not followed. Version read: 370f8f33e5bb27dffe8289ea9bdec436686613ce.
- [FAERS pharmacovigilance disproportionality research planner](https://github.com/aipoch/medical-research-skills), a repository by AIpoch, with lisiyang (MIT; the repository's LICENSE reads Copyright (c) 2026 AIpoch; the planner's front matter names AIPOCH as author; its provenance was traced to a single commit (9fd2bc2) by one committer and the planner credits no other source): the idea of declaring product names, comparator, window, case definition, reaction list and signal thresholds before any count, a dependency check between steps, and the rule that a spontaneous-report study may not claim causation or incidence. Ideas only, no text or code taken: 0 shared six-word runs between this item's SKILL.md and references and the planner's SKILL.md and four reference files at e12621d (3489 words measured), on 2026-12-01; the design checklist, claim ladder and review questions are written in this item's own words. Version read: e12621d6a3bdc8ef2def65d467bcf0590cbf761a.
- [Wisp drug regulatory server](https://github.com/xuzhougeng/wisp-science), a repository by Wisp contributors, with Zhougeng Xu (Apache-2.0; read at dcaa952, the last commit under Apache-2.0; later commits are AGPL-3.0-only and were not read): two facts about Drugs@FDA: harmonised fields are absent on many older applications, so a search on them silently skips those records, and a result set deeper than about 26,000 rows is out of reach by skipping and must be split by date. Ideas only, no text or code taken: 0 shared six-word runs between this item's files and mcp_drug_regulatory/server.py at dcaa952 (1536 words read), measured on 2026-12-01; no code taken. Version read: dcaa952c4851c42c6dc12f4d0382d77f9006b53b.
- [Biomni](https://github.com/snap-stanford/biomni), a repository by Biomni Team, Stanford SNAP, with Ricardo Pinho (Apache-2.0): the point that openFDA's seriousness flags are per report, so a report with several reactions counts once, which the query discipline page states as a counting rule. Ideas only, no text or code taken: 0 shared six-word runs between this item's files and tests/test_fda_outcome_statistics.py (221 words) and biomni/tool/pharmacology.py (19570 words) at 7748868, both read, measured on 2026-12-01; no code taken. Version read: 77488682d7f687486742a19f5177a1ea37cfb698.
- [Scientific Agent Skills database-lookup, FDA page](https://github.com/K-Dense-AI/scientific-agent-skills), a repository by K-Dense Inc., with Timothy Kassis (MIT): the cautions to keep report versions apart so follow-ups are not counted twice, and that a missing harmonised name is not proof a drug is absent. Ideas only, no text or code taken: 0 shared six-word runs between this item's files and skills/database-lookup/references/fda.md and drugbank.md at c21d13b (484 words read), measured on 2026-12-01; no text taken. Version read: c21d13b3cc2894680229ba9959a53281acb9200e.

## Data and services

- [openFDA](https://open.fda.gov), a service by US Food and Drug Administration. Terms: openFDA data are dedicated to the public domain under CC0, and openFDA's own terms disclaim endorsement and warranty and say its results are unvalidated and must not be used for decisions about medical care; the skill shows that notice with every result. How it is used: queried at run time through the BioMCP extension's tools, with the person's own openFDA key if they have one; the skill never contacts the service itself. Cite: Kass-Hout TA, Xu Z, Mohebbi M, Nelsen H, Baker A, Levine J, Johanson E, Bright RA. OpenFDA: an innovative platform providing access to a wealth of FDA's publicly available data. J Am Med Inform Assoc 2016;23(3):596-600. doi:10.1093/jamia/ocv153.

## References

- Use of proportional reporting ratios (PRRs) for signal generation from spontaneous adverse drug reaction reports, by S. J. W. Evans, P. C. Waller and S. Davis: the PRR screening rule. Cite: Evans SJW, Waller PC, Davis S. Pharmacoepidemiology and Drug Safety 2001;10:483-486. doi:10.1002/pds.677.
- A comparison of measures of disproportionality for signal detection in spontaneous reporting systems for adverse drug reactions, by E. P. van Puijenbroek and colleagues: the reporting odds ratio and its interval. Cite: van Puijenbroek EP, Bate A, Leufkens HGM, Lindquist M, Orre R, Egberts ACG. Pharmacoepidemiology and Drug Safety 2002;11:3-10. doi:10.1002/pds.668.
- A Bayesian neural network method for adverse drug reaction signal generation, by A. Bate and colleagues: the information component. Cite: Bate A, Lindquist M, Edwards IR, Olsson S, Orre R, Lansner A, De Freitas RM. European Journal of Clinical Pharmacology 1998;54:315-321. doi:10.1007/s002280050466.
- Extending the methods used to screen the WHO drug safety database towards analysis of complex associations and improved accuracy for rare events, by G. N. Noren and colleagues: the approximate interval for the information component. Cite: Noren GN, Bate A, Orre R, Edwards IR. Statistics in Medicine 2006;25:3740-3757. doi:10.1002/sim.2473.
- Bayesian data mining in large frequency tables, with an application to the FDA spontaneous reporting system, by W. DuMouchel: the empirical Bayes geometric mean with a two-component gamma prior. Cite: DuMouchel W. The American Statistician 1999;53:177-190.
- Use of screening algorithms and computer systems to efficiently signal higher-than-expected combinations of drugs and events in the US FDA's spontaneous reports database, by A. Szarfman and colleagues: the EB05 screening rule. Cite: Szarfman A, Machado SG, O'Neill RT. Drug Safety 2002;25:381-392. doi:10.2165/00002018-200225060-00001.
- Defining 'signal' and its subtypes in pharmacovigilance based on a systematic review of previous definitions, by M. Hauben and J. K. Aronson: what a signal is and is not. Cite: Hauben M, Aronson JK. Drug Safety 2009;32:99-110. doi:10.2165/00002018-200932020-00003.
- Practical Aspects of Signal Detection in Pharmacovigilance: Report of CIOMS Working Group VIII, by CIOMS Working Group VIII: signal detection practice and its limits. Cite: CIOMS Working Group VIII. Geneva: Council for International Organizations of Medical Sciences; 2010.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: wrote it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0.
No outside text, code or data ships with it, so it owes no other licence text.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.

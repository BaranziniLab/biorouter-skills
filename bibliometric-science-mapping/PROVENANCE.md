# Provenance and credits: Bibliometric Science Mapping

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from Wentor Research Plugins by Wentor AI (MIT) and 1 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [Wentor Research Plugins](https://github.com/wentorai/research-plugins): `wentorai/research-plugins`, `skills/literature/metadata/bibliometrix-guide, skills/literature/metadata/citation-network-guide, skills/literature/discovery/literature-mapping-guide` | commit `bf44b3cd617f`, taken 2026-12-01 | MIT; Copyright (c) 2026 Wentor AI | Wentor AI; people: SylvanL | text: three guides at bf44b3c (bibliometrix, citation networks, literature mapping): the list of network types, the tool overview and the steps for building a map, rewritten in Biorouter's words as this item's references/normalisation-and-clustering.md and references/tools.md | `references/normalisation-and-clustering.md`, `references/tools.md` |  |
| [OpenAlex skill](https://github.com/shiquda/openalex-skill): `shiquda/openalex-skill`, `skills/openalex/SKILL.md` | commit `74d434dff402`, taken 2026-12-01 | MIT; Copyright (c) 2026 shiquda | shiquda; people: shiquda | text: the OpenAlex skill's entity types, identifier rules, filter and group-by patterns and ORCID filter caution, rewritten as plain REST API patterns in this item's references/openalex-recipes.md; its command-line program and install steps were not taken | `references/openalex-recipes.md` |  |

Changes for Biorouter: Made by the Baranzini Lab (Wanjun Gu, UCSF) for its own text, script and tests. The guides' network types, tool overview and map-building steps and the OpenAlex skill's entity and filter patterns were rewritten in the skill's own words. The new sections on coverage bias, merging Web of Science and Scopus exports, ORCID and ROR disambiguation, thesauri, normalisation, clustering stability, empty space that is not a gap, burst detection, growth against database output, responsible metrics and the reporting checklist were written by the lab. The literature mapping guide's reading of sparse areas as research gaps was reversed. The OpenAlex command-line program and its install steps were not taken, and bibmap.py (merge, co-occurrence, burst, growth, normalised citations) was written for this skill, with tests on invented records.

Maintained in this repository: the copy is not resynced from its source.

## Data and services

- [OpenAlex API](https://api.openalex.org), a service by OpenAlex (OurResearch). Terms: OpenAlex releases every record under CC0, in the public domain; a free account's API key gets $1 of API usage a day and calls without a key get $0.10 a day, and the API takes up to 10 requests a second without a key and 30 with a free key (OpenAlex's help pages https://help.openalex.org/access/pricing.md, https://help.openalex.org/access/example-costs.md and https://help.openalex.org/api/authentication.md, read 2026-11-28). How it is used: called by the agent at run time through the session's web tool, only on the person's request.

## References

- [bibliometrix](https://doi.org/10.1016/j.joi.2017.08.007), by Massimo Aria, Corrado Cuccurullo: the R package the tools guide describes; referenced only, none of its code or documentation is copied. Cite: Aria M, Cuccurullo C. bibliometrix: An R-tool for comprehensive science mapping analysis. Journal of Informetrics 2017;11(4):959-975. doi:10.1016/j.joi.2017.08.007.
- [Leiden Manifesto for research metrics](https://doi.org/10.1038/520429a), by Diana Hicks, Paul Wouters, Ludo Waltman, Sarah de Rijcke, Ismael Rafols: the ten principles the responsible use guide summarises in its own words. Cite: Hicks D, Wouters P, Waltman L, de Rijcke S, Rafols I. Bibliometrics: The Leiden Manifesto for research metrics. Nature 2015;520:429-431. doi:10.1038/520429a.
- [San Francisco Declaration on Research Assessment (DORA)](https://sfdora.org/read/), by DORA signatories and steering committee: the recommendations on not using journal metrics to judge single papers or people, summarised in the responsible use guide. Cite: San Francisco Declaration on Research Assessment (DORA), https://sfdora.org/read/.
- [Software survey: VOSviewer](https://doi.org/10.1007/s11192-009-0146-3), by Nees Jan van Eck, Ludo Waltman: the association strength measure and mapping approach named in the normalisation guide. Cite: van Eck NJ, Waltman L. Software survey: VOSviewer, a computer program for bibliometric mapping. Scientometrics 2010;84(2):523-538. doi:10.1007/s11192-009-0146-3.
- [Bursty and hierarchical structure in streams](https://doi.org/10.1023/A:1024940629314), by Jon Kleinberg: the two-state burst model that bibmap.py's burst command implements from the paper's description. Cite: Kleinberg J. Bursty and hierarchical structure in streams. Data Mining and Knowledge Discovery 2003;7(4):373-397. doi:10.1023/A:1024940629314.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: wrote it for Biorouter and adapted parts of it from the sources

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.

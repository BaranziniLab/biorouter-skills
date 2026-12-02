# Provenance and credits: Researcher Profile Management

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from orcid-mcp-server (orcid-guide) by Casey Hand (Apache-2.0) and 3 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [orcid-mcp-server (orcid-guide)](https://github.com/cyanheads/orcid-mcp-server): `cyanheads/orcid-mcp-server`, `skills/orcid-guide/SKILL.md` | version 0.4.1, taken 2026-12-01 | Apache-2.0; Copyright 2026 Casey Hand @cyanheads | Casey Hand; people: Casey Hand | text: the orcid-guide skill's identity and evidence gates (use the iD the registry answers with, confirm identity before attributing, read who asserted each item, absence is not evidence, past and present affiliations, confirm a grant-number hit, take the self DOI, work detail is one version, deposited amounts) and its record-section and works-list cautions, read as data at the pin and rewritten in references/identity-gates.md and references/orcid.md; none of the server's code, tool names or hosted endpoint is used | `references/identity-gates.md`, `references/orcid.md` |  |
| [openalex-mcp-server (openalex-guide)](https://github.com/cyanheads/openalex-mcp-server): `cyanheads/openalex-mcp-server`, `skills/openalex-guide/SKILL.md` | version 0.11.2, taken 2026-12-01 | Apache-2.0; Copyright 2026 Casey Hand @cyanheads | Casey Hand; people: Casey Hand | text: the openalex-guide skill's method for pinning an author without picking a namesake (look up by ORCID, narrow by institution, confirm on a known paper, combine confirmed ids) and its cautions on group-by counts and partial years, read as data at the pin and rewritten in references/openalex-and-semantic-scholar.md and references/identity-gates.md; none of the server's code or tool names is used | `references/openalex-and-semantic-scholar.md`, `references/identity-gates.md` |  |
| [Nature Skills (nature-academic-search)](https://github.com/Yuan1z0825/nature-skills): `Yuan1z0825/nature-skills`, `skills/nature-academic-search/references/workflows/wf6-strict-other-citation-impact-audit.md, skills/nature-academic-search/references/dedup-engine.md` | commit `96a89bc7ef78`, taken 2026-12-01 | Apache-2.0; no copyright line: The licence file keeps the unfilled Apache template line and names no holder, and the repository has no NOTICE file, so no copyright line exists to carry; the workflow and the rule are credited to the people who wrote them. | Yizhe Yuan and the Nature Skills contributors; people: Xin-Rui Ma, gebicundewazi, Yizhe Yuan | text: the strict other-citation impact audit workflow (five conservative labels, resolve the target first, per-source counts that are never merged, coverage before counts, context from full text only, function and stance from the context, red lines) and the deduplication rule (DOI first, then first author surname with title token overlap, and a merge preference), read as data at the pin and rewritten for the person's own papers in references/citation-impact-audit.md and scripts/profile_tools.py; the notable-citer step, the Google Scholar and scraping routes and the tier tables are left out | `references/citation-impact-audit.md`, `scripts/profile_tools.py` |  |
| [ToolUniverse (NIH funding landscape)](https://github.com/mims-harvard/ToolUniverse): `mims-harvard/ToolUniverse`, `skills/tooluniverse-nih-funding-landscape/SKILL.md, skills/tooluniverse-nih-funding-landscape/references/tool-reference.md` | version 1.5.11, taken 2026-12-01 | Apache-2.0; no copyright line: The licence file's appendix reads "Copyright \[2025\] \[ToolUniverse team\]", a template line that names no holder; the repository has no NOTICE file. | ToolUniverse team (Shanghua Gao and colleagues; lead Marinka Zitnik); people: Shanghua Gao | text: the method for finding a principal investigator in NIH funding records (find candidates by name, count by profile id, show the identity evidence, deduplicate across id fragments, name the unit, report the contact role, grade links as exact, resolved or candidate, and say what zero rows does not show), read as data at the pin and rewritten for the official RePORTER API and the person's own record in references/reporter.md and references/identity-gates.md; the third-party hosted data service the skill relies on is not used and no code ships | `references/reporter.md`, `references/identity-gates.md` |  |

How each source asks to be cited:

- [ToolUniverse (NIH funding landscape)](https://github.com/mims-harvard/ToolUniverse): Shanghua Gao, Richard Zhu, Pengwei Sui, Zhenglun Kong, Sufian Aldogom, Yepeng Huang, Ayush Noori, Reza Shamji, Krishna Parvataneni, Theodoros Tsiligkaridis and Marinka Zitnik. Democratizing AI scientists using ToolUniverse. arXiv:2509.23426 (2025).

Changes for Biorouter: Rewritten in Biorouter's words around one person's own record. Added: a yes before any attribution, no email collection, no sign-in to any service, no writes, no opening of researcher pages, no lookup of citing authors, and a change list the person applies in each service. Removed from the sources: the notable-citer step, Google Scholar and scraping routes, the hosted ORCID endpoint, the third-party NIH data service and all server code. RePORTER is described as a query the person runs, because the Literature extension has no RePORTER route yet. The helper script and its tests were written for this skill: the ORCID check digit and the deduplication rule are implemented from their published definitions, and a work with two different DOIs is never merged on title alone.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: adapted and packaged it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.

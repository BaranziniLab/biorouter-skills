# Provenance and credits: Target and Indication Dossier

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Made by the Baranzini Lab (Wanjun Gu, UCSF), with ideas from Science Skills (opentargets_database) (Google LLC).

Written by the Baranzini Lab. The sources below shaped its design; none of their text or code is included.

## Ideas

- [Science Skills (opentargets_database)](https://github.com/google-deepmind/science-skills), a repository by Google LLC, with Victoria Johnston, Artem Sobolev, Michael O'Neill (Apache-2.0 (scripts), CC BY 4.0 (prose)): the list of target and disease questions worth asking of Open Targets, the rule to compare a reply's count with the rows returned, and the two ways to ask for locus-to-gene predictions (from a variant alone, or narrowed by a study); queries here were rewritten against the live schema. Ideas only, no text or code taken: 10 shared six-word runs between the item's current files and skills/opentargets_database at 370f8f3 (its SKILL.md, guide and script read), all GraphQL field names, the API address and a page-argument line, measured on 2026-12-01. Version read: 370f8f33e5bb27dffe8289ea9bdec436686613ce.
- [knowledge-work-plugins (bio-research connector list)](https://github.com/anthropics/knowledge-work-plugins), a repository by Anthropic PBC, with Matt Piccolella, Bryan Thompson, Tobin South (Apache-2.0): the idea of reaching Open Targets through a connector the person already has, and the fact that the project hosts its own MCP server. Ideas only, no text or code taken: 0 shared six-word runs between the item's current files and bio-research/.mcp.json at 5e504ae (106 words read), measured on 2026-12-01. Version read: 5e504ae11498f2b8daa30d86b7dab97b2ecd8092.
- [Biomni (query_opentarget)](https://github.com/snap-stanford/biomni), a repository by the Biomni Team, Stanford University, with Kexin Huang, Serena Zhang, Lukas Heumos (Apache-2.0): the use case of asking Open Targets for target, disease and drug records from an agent, and the practice of keeping a schema card of the API's main types. Ideas only, no text or code taken: 3 shared six-word runs between the item's current files and biomni/tool/database.py at 7748868 (21,746 words read), all the same GraphQL endpoint address, measured on 2026-12-01. Version read: 77488682d7f687486742a19f5177a1ea37cfb698.
- [AIPOCH Open-Science (indication-dossier)](https://github.com/aipoch/open-science), a repository by AIPOCH, with Ewen, Roxi (Apache-2.0): the idea of a per-indication dossier that covers epidemiology, biology, standard of care, regulatory precedent and landmark trials; this skill's indication half is written separately, around compounds and registry records, with its own structure and wording. Ideas only, no text or code taken: 0 shared six-word runs between the item's current files and the nine files of resources/skills/indication-dossier at d50562b (3,622 words read), measured on 2026-12-01. Version read: d50562b5b9611b5a324f653d7e4063cb3ab102f2.

## Data and services

- [Open Targets Platform GraphQL API](https://api.platform.opentargets.org/api/v4/graphql), a service by Open Targets. Terms: The Platform marks its data CC0 1.0 and licenses its code under Apache-2.0; its licence page lists the licence of each underlying source (ChEMBL is CC BY-SA 3.0, Europe PMC depends on each paper) and says every listed source agreed to unrestricted use by Open Targets users; it asks users to cite its latest publication (Buniello et al., Nucleic Acids Research, 2025) (https://platform-docs.opentargets.org/licence and https://platform-docs.opentargets.org/citation, read 2026-12-01). How it is used: called by the agent at run time through the BioMCP extension or the session's web tool, with public identifiers only.
- [ClinicalTrials.gov API](https://clinicaltrials.gov/api/v2/studies), a service by US National Library of Medicine. Terms: A public service of the US National Library of Medicine; the terms page did not render for the reader when this record was written, so its text was not read and a person should read it before redistributing record text. How it is used: called by the agent at run time through the BioMCP extension or the session's web tool, to count and cite trial records.
- [openFDA API](https://api.fda.gov), a service by US Food and Drug Administration. Terms: openFDA data and documentation are public domain under CC0 1.0 unless a page says otherwise, some third-party works on it may not be public domain, and the service is offered under its terms of service; its replies carry a notice that results are unvalidated and not for medical decisions (https://open.fda.gov/terms/ and https://open.fda.gov/license/, read 2026-12-01). How it is used: called by the agent at run time through the BioMCP extension or the session's web tool, for approval and label records.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: curated it

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0.
No outside text, code or data ships with it, so it owes no other licence text.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.

# Provenance and credits: Repository Sensitive-Data Hygiene

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from sops-mesh (credentials scan) by Gleb Kalinin (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [sops-mesh (credentials scan)](https://github.com/glebis/claude-skills): `glebis/claude-skills`, `sops-mesh/scripts/sopsmesh.py, sops-mesh/SKILL.md` | commit `6ad40256007c`, taken 2026-12-01 | MIT; Copyright (c) 2025-2026 Gleb Kalinin (the repository LICENSE carries this line at the pin; the sops-mesh folder has no licence or NOTICE file of its own, so the repository's applies; the commit author name Gleb Kalinin matches the licence holder, and the account name glebis on other commits is not credited as a person) | Gleb Kalinin; people: Gleb Kalinin | code, text: the credentials scan of sopsmesh.py (value patterns, secret-like name hints, placeholder and secret-reference handling, and the rule that findings show a name, place, label and length but never a value), rewritten as scripts/check_secrets.py with a new walker, notebook, history and staged readers, a root and symlink policy, byte and file caps with a not-inspected list, and tests; the agent guardrails of SKILL.md, rewritten as this skill's ground rules | `scripts/check_secrets.py`, `SKILL.md` |  |

Changes for Biorouter: The credentials scan of sops-mesh was rewritten as a standalone check for one project folder: the value patterns and secret-like name hints are kept and extended, and the walker, the notebook, shell and R history readers, the staged and git history readers (through hardened git plumbing), the root and symlink policy, the caps with a list of what was not inspected, and the tests are new. The rest of sops-mesh (key stores, the encrypted mesh, syncing) is not used. The prevention and incident response guidance, and the rules for PHI and person-level data, are written here.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: adapted it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.

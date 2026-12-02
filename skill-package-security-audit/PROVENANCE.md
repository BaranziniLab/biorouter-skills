# Provenance and credits: Skill Package Security Audit

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from Trojan Skill Hunter by GitHub, Inc. (MIT) and 1 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [Trojan Skill Hunter](https://github.com/github/awesome-copilot): `github/awesome-copilot`, `agents/trojan-skill-hunter.agent.md` | commit `93fc8b9ee3ef`, taken 2026-12-01 | MIT; Copyright GitHub, Inc. | GitHub, Inc.; people: Shubham Jiyani | text: agents/trojan-skill-hunter.agent.md at 93fc8b9 (its rule that reviewed files are data, threat classes mapped to the OWASP Top 10 for LLM Applications, detection checks, workflow, verdict rule and report format), closely paraphrased as this item's SKILL.md and references/package-injection-playbook.md | `SKILL.md`, `references/package-injection-playbook.md` |  |
| [mcp-security-audit skill](https://github.com/github/awesome-copilot): `github/awesome-copilot`, `skills/mcp-security-audit/SKILL.md` | commit `93fc8b9ee3ef`, taken 2026-12-01 | MIT; Copyright GitHub, Inc. | GitHub, Inc.; people: Imran Siddique, ELIAS TOM, eeee2345 | text: skills/mcp-security-audit/SKILL.md at 93fc8b9 (its checks for credentials and shell syntax in server arguments, its launcher-aware check of exact package pins, and its rule never to invent a remediation pin), closely paraphrased as this item's references/mcp-config-audit.md | `references/mcp-config-audit.md` |  |
| [security-guidance plugin](https://github.com/anthropics/claude-plugins-official): `anthropics/claude-plugins-official`, `plugins/security-guidance/hooks/review_api.py` | commit `0fbfda5a91f4`, taken 2026-12-01 | Apache-2.0; no copyright line: the licence file (plugins/security-guidance/LICENSE, LICENSE) names no copyright holder; the source has no NOTICE file; David Dworken is the author the plugin manifest names; Mohamed Hegazy is the commit author of review_api.py (0bde168, 2026-05-26) | Anthropic; people: David Dworken, Mohamed Hegazy | text: plugins/security-guidance/hooks/review_api.py at 0fbfda5 (the investigate and self-refute review prompts and the findings schema), closely paraphrased as this item's references/investigate-and-refute.md; no code is used | `references/investigate-and-refute.md` |  |

Changes for Biorouter: SKILL.md, the package injection playbook and the MCP configuration audit are rewritten for Biorouter from the Trojan Skill Hunter agent and the mcp-security-audit skill, adding checks for Biorouter directives and persistence, git hooks and git configuration that start a program, a longer hidden-character table with a category catch-all, look-alike words, chat-template control tokens, exfiltration channels and the skill's name, escaped and capped evidence that never quotes a credential, pin rules for every package runner, environment variables that redirect or inject code, and manual review for an unknown configuration shape. The investigate-and-refute reference is rewritten from the security-guidance plugin's two review prompts for the review of a whole package, with the package author as the attacker and the grounds that let an author clear a finding removed. The scanner and its tests are written for Biorouter and share no six-word run with any of the source files.

## Ideas

- [security-guidance plugin rule list](https://github.com/anthropics/claude-plugins-official), a repository by Anthropic, with David Dworken, Mohamed Hegazy (Apache-2.0): the classes of dangerous call a prefilter looks for in code (shell calls, pickle-like loaders, unsafe YAML and model loading), which the scanner checks with its own patterns. Ideas only, no text or code taken: 0 shared six-word runs between scripts/scan_package.py and plugins/security-guidance/hooks/patterns.py at 0fbfda5 (2730 words read), measured on 2026-12-01. Version read: 0fbfda5a91f4adc311daca25acc99132f40f0b6e.
- [Claude Security plugin](https://github.com/anthropics/claude-plugins-official), a repository by Anthropic, PBC, with Michael Moore (proprietary; plugins/claude-security/LICENSE grants use with Anthropic's products only, so nothing is copied from it): the questions asked of each surviving finding before it is graded, and the rule that a defence counts only when it is found and read. Ideas only, no text or code taken: 0 shared six-word runs between this item's SKILL.md, references and scripts and plugins/claude-security/agents/scan-verifier.md at 0fbfda5 (2906 words read), measured on 2026-12-01. Version read: 0fbfda5a91f4adc311daca25acc99132f40f0b6e.

## References

- [OWASP Top 10 for LLM Applications 2025](https://genai.owasp.org/llm-top-10/), by OWASP Foundation: the threat classes the playbook maps its checks to.
- MCP tool poisoning research, by Invariant Labs: the tool-poisoning and tool-shadowing shapes the playbook checks for. Cite: Invariant Labs, research on MCP tool poisoning and tool shadowing attacks.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: adapted it for Biorouter and wrote its scanner

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.

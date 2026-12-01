# Provenance and credits: ML Experiment Campaign

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from ARIS by wanshuiyin (MIT) and 2 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [ARIS](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep): `wanshuiyin/Auto-claude-code-research-in-sleep`, `skills/experiment-plan/SKILL.md, skills/experiment-bridge/SKILL.md, skills/ablation-planner/SKILL.md, skills/monitor-experiment/SKILL.md, skills/result-to-claim/SKILL.md, skills/shared-references/experiment-integrity.md, skills/experiment-queue/SKILL.md, skills/run-experiment/SKILL.md` | version da5ccc2, taken 2026-12-01 | MIT; Copyright (c) 2026 wanshuiyin (the repository publishes no CITATION.cff; its commit history names Yang Ruofeng as the principal author of these files) | wanshuiyin; people: wanshuiyin, Yang Ruofeng | text: experiment-plan, experiment-bridge, ablation-planner, monitor-experiment, result-to-claim, experiment-queue, run-experiment and the experiment-integrity reference at da5ccc2, as the structure of this item's references/plan-and-claims.md, review-before-gpu-time.md, execution-and-monitoring.md and ablations-and-sweeps.md: the claim-first plan with at most two claims and an anti-claim, the experiment blocks, the milestones, the evaluation types with their claim ceilings, the review of code and ground truth before deployment, the patch-then-rewrite repair budget, the flag on runs past twice their estimate, and the ablation and queue rules; the reviewer routing, the vendor model settings, the notification hooks, the remote login and screen-session commands and the repository's own runtime files are not included | `references/ablations-and-sweeps.md`, `references/execution-and-monitoring.md`, `references/plan-and-claims.md`, `references/review-before-gpu-time.md`, `scripts/plan_check.py` |  |
| [claude-scholar](https://github.com/Galaxy-Dawn/claude-scholar): `Galaxy-Dawn/claude-scholar`, `skills/results-report/SKILL.md, skills/results-report/references/report-structure.md, skills/results-report/references/decision-oriented-analysis.md, skills/results-report/references/statistical-completeness.md, skills/results-analysis/SKILL.md` | version 1cb9760, taken 2026-12-01 | MIT; Copyright (c) 2026 Gaorui Zhang (the repository vendors other projects under their own licences; none of their text is used here) | Gaorui Zhang; people: Gaorui Zhang | text: results-report and results-analysis at 1cb9760, as the report structure, the decision-oriented closing, the statistical completeness rules and the unit-of-analysis rules of this item's references/records-and-reports.md; the normality and variance pre-tests, the note-taking vault conventions and the file naming scheme are not adopted | `references/records-and-reports.md` |  |
| [research-to-integration](https://github.com/glebis/claude-skills): `glebis/claude-skills`, `research-to-integration/SKILL.md, research-to-integration/references/experiment-design.md, research-to-integration/references/delivery-contract.md, research-to-integration/references/configuration.md, research-to-integration/scripts/record_run.py` | version 6ad4025, taken 2026-12-01 | MIT; Copyright (c) 2025-2026 Gleb Kalinin (the research-to-integration folder carries its own MIT licence with the same holder) | Gleb Kalinin; people: Gleb Kalinin | text, code: research-to-integration at 6ad4025, as this item's tool and model comparison section (references/tool-selection-comparison.md: the contract first, the baseline plus a few candidates on one frozen evaluation, the evidence labels measured, source-reported, inferred and not run, and the delivery contract) and as the base of scripts/record_run.py (the argument-list command recorder with a timeout); the plugin packaging, the configuration file semantics for autonomy and the permission to run candidates on a general request are not adopted | `references/tool-selection-comparison.md`, `scripts/record_run.py` |  |

Changes for Biorouter: SKILL.md, the scripts other than the recorder, the tests and the examples are written for Biorouter. The plan, review, execution and ablation references are rewritten in Biorouter's own words from the sources' structure, with these changes: reviewer routing and vendor model settings are removed; every submission needs approval of the exact command; failures go to the person when they come from the environment; monitoring needs agreed, machine-checkable stop rules and never ends a job outside them; the sources' advice to ask nothing and keep going is not adopted. The results reference drops the normality and variance pre-tests and adds a paired comparison with a seed spread. The tool comparison section and the recorder add a sandbox or a per-item approval for running candidate code, settings that can only lower limits, an isolated environment, group kill on every exit and a log cap.

## Ideas

- [AI Research Skills (0-autoresearch-skill)](https://github.com/Orchestra-Research/AI-Research-SKILLs), a repository by Orchestra Research (MIT): the rhythm of a fast loop of runs and a slower loop of reflection, writing a protocol and its prediction before a run, labelling results confirmatory or exploratory, and keeping a findings file with lessons that stop a repeat of a failed approach (method only; the skill's instructions to start a repeating loop first, to ask nothing and never to stop are not adopted). Ideas only, no text or code taken: 0 shared six-word runs between the item's current files and 0-autoresearch-skill at 773a529 (8,194 words read), measured on 2026-12-01. Version read: 773a52944ba4747a18bd4ae9ade53fff041adcbc.
- [figures4papers (VIGIL post-training figure)](https://github.com/ChenLiu-1996/figures4papers), a repository by Chen Liu (CC-BY-NC-4.0): showing performance over post-training steps for each method with the starting model drawn as a dashed reference line. Ideas only, no text or code taken: 0 shared six-word runs between the item's current files and figure_VIGIL/plot_posttraining.py and README.md at daa2833 (2,020 words read), measured on 2026-12-01; no figure script was copied or run. Version read: daa2833f03878454cb9b6ad3f9ecb68acad36ade.
- [MathModelAgent (agent workflow and retry handling)](https://github.com/jihe520/MathModelAgent), a repository by jihe520 (personal use only, no licence): how an autonomous pipeline can turn a retry limit, a lenient parse or a failed summary into something that looks like a result, written here as four rules in original words. Ideas only, no text or code taken: 0 shared six-word runs between the item's current files and backend/app/core/agents/coder_agent.py, coordinator_agent.py and workflow.py at 03f4eb3 (1,799 words read), measured on 2026-12-01; nothing was run. Version read: 03f4eb388b3862b7bde55b508dceaf3d6b39d5ac.

## References

- [Lopez-Paz and Ranzato, Gradient Episodic Memory for Continual Learning (2017)](https://arxiv.org/abs/1706.08840).
- [Chaudhry and colleagues, Riemannian Walk for Incremental Learning (2018)](https://arxiv.org/abs/1801.10112).

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: adapted it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.

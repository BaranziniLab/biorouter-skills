# Provenance and credits: Simulation and Optimization

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from Scientific Agent Skills by K-Dense Inc. (MIT, Apache-2.0) and 1 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills): `K-Dense-AI/scientific-agent-skills`, `skills/simpy` | version v2.72.0, taken 2026-11-22 | MIT; Copyright (c) 2025 K-Dense Inc. | K-Dense Inc.; people: Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel, Aubrey M. Brueckner, Tai An | code, text: skills/simpy at ec59a29, as this item's references/simpy.md, references/simpy/references/cli-guide.md, references/simpy/references/events.md and 13 more files | `references/simpy.md`, `references/simpy/references/cli-guide.md`, `references/simpy/references/events.md`, `references/simpy/references/monitoring.md`, `references/simpy/references/process-interaction.md`, `references/simpy/references/real-time.md`, `references/simpy/references/resources.md`, `references/simpy/references/simulation-methodology.md`, `references/simpy/references/sources.md`, `references/simpy/scripts/_common.py`, `references/simpy/scripts/basic_simulation_template.py`, `references/simpy/scripts/bounded_queue_scenario.py`, `references/simpy/scripts/event_trace_summary.py`, `references/simpy/scripts/replication_runner.py`, `references/simpy/scripts/resource_monitor.py`, `references/simpy/scripts/validate_simulation_config.py` |  |
| [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills): `K-Dense-AI/scientific-agent-skills`, `skills/pymoo` | version v2.72.0, taken 2026-11-22 | Apache-2.0; Copyright (c) 2025 K-Dense Inc. (the source has no NOTICE file; the skill's SKILL.md gives its licence as 'Apache-2.0 license'; the repository's LICENSE.md, under MIT, carries this copyright line) | K-Dense Inc.; people: Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel, Aubrey M. Brueckner | code, text: skills/pymoo at ec59a29, as this item's references/pymoo.md, references/pymoo/references/algorithms.md, references/pymoo/references/constraints_mcdm.md and 11 more files | `references/pymoo.md`, `references/pymoo/references/algorithms.md`, `references/pymoo/references/constraints_mcdm.md`, `references/pymoo/references/lifecycle.md`, `references/pymoo/references/operators.md`, `references/pymoo/references/parallelization.md`, `references/pymoo/references/problems.md`, `references/pymoo/references/quick_start_workflows.md`, `references/pymoo/references/visualization.md`, `references/pymoo/scripts/custom_problem_example.py`, `references/pymoo/scripts/decision_making_example.py`, `references/pymoo/scripts/many_objective_example.py`, `references/pymoo/scripts/multi_objective_example.py`, `references/pymoo/scripts/single_objective_example.py` |  |
| [ARIS (Auto-claude-code-research-in-sleep)](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep): `wanshuiyin/Auto-claude-code-research-in-sleep`, `skills/dse-loop/SKILL.md` | version da5ccc2a, taken 2026-12-01 | MIT; Copyright (c) 2026 wanshuiyin (the licence line is an account name; the repository history publishes its owner as Ruofeng Yang. The dse-loop skill was first added by the account allenjin123 as a community skill) | wanshuiyin (ARIS); people: wanshuiyin, allenjin123, Ruofeng Yang, thejesh23 | text: skills/dse-loop/SKILL.md at da5ccc2a, as the structure and rewritten wording of this item's references/black-box-sweep-loop.md (safety rules, constants, phases, run log, stop rules, resume, key rules and report outline) | `references/black-box-sweep-loop.md` |  |

How each source asks to be cited:

- [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills): Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel and Aubrey M. Brueckner. Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents. arXiv:2609.00065 (2026). doi:10.48550/arXiv.2609.00065.

Changes for Biorouter: SKILL.md is rewritten for Biorouter; references/mathematical-programming.md, global-sensitivity-analysis.md and bayesian-optimization.md and the scripts post_solve_audit.py, sobol_indices.py, ask_tell_bo.py and sweep_loop.py are written for Biorouter with no outside text or code; references/black-box-sweep-loop.md is adapted in reworded form from the ARIS dse-loop skill (14 shared six-word runs of 2,047 words, measured 2026-12-01 against the file at da5ccc2a); the SimPy and pymoo guides are unchanged; edited: references/pymoo.md and references/simpy.md; 2 files renamed from their source names. Version 1.2.0 rewords the source-change note at the top of 2 reference guides; no upstream text changes.

## Ideas

- [MathModelAgent](https://github.com/jihe520/MathModelAgent), a repository by jihe520, with Sanjin (custom non-commercial notice; docs/md/License.md at the commit read allows personal use only and forbids commercial use and closed-source distribution; there is no licence file at the root, so it is treated as ideas only): the idea of a checklist of optimisation and coding pitfalls (a maximisation needs a negated objective in a minimiser, constraints are re-checked by substituting the returned values, integer variables are not left at a continuous solution, a heuristic needs repeated seeded runs), written in new wording in references/mathematical-programming.md, no text or code taken. Ideas only, no text or code taken: the source is Chinese-language prose, so the six-word-run test is trivially 0 against this item's English text; the file (456 lines, optimisation and coding sections read) was read at 03f4eb3 as data, nothing was run, and every point restated is standard practice also found in the SciPy and OR-Tools documentation. Version read: 03f4eb388b3862b7bde55b508dceaf3d6b39d5ac. Cite: jihe520. MathModelAgent.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: adapted it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.

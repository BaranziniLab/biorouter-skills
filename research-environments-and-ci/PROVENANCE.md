# Provenance and credits: Research Environments and CI

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from savvy by UW-SSEC, University of Washington (MIT, BSD-3-Clause).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [savvy](https://github.com/uw-ssec/savvy): `uw-ssec/savvy`, `plugins/containerization` | commit `dcfafa2439ac`, taken 2026-12-02 | MIT; Copyright (c) 2026 University of Washington, eScience Institute, Scientific Software Engineering Center | UW-SSEC, University of Washington; people: Don Setiawan, Niki Burggraf, Cordero Core, Carlos Garcia Jurado Suarez, Anant Mittal, Anshul Tambay, Vraj Rajpura, Yongsin Park, Kshitij Dani, Praniket Walavalkar, Ishika Johari, David Beck, Vani Mandava | text, code: the containerization plugin's Dockerfile patterns, Apptainer, GPU container, dev container and container security skills and their starter files, rewritten as the guides and starter files of research-containers, with pinned base images, a research workflow and a scripted audit added | `research-environments-and-ci/research-containers/references/dockerfile-patterns.md`, `research-environments-and-ci/research-containers/references/apptainer-hpc.md`, `research-environments-and-ci/research-containers/references/gpu-containers.md`, `research-environments-and-ci/research-containers/references/devcontainers.md`, `research-environments-and-ci/research-containers/references/container-security.md`, `research-environments-and-ci/research-containers/assets/python.Dockerfile`, `research-environments-and-ci/research-containers/assets/r.Dockerfile`, `research-environments-and-ci/research-containers/assets/gpu.Dockerfile`, `research-environments-and-ci/research-containers/assets/research.def`, `research-environments-and-ci/research-containers/assets/gpu.def`, `research-environments-and-ci/research-containers/assets/devcontainer.json` |  |
| [savvy](https://github.com/uw-ssec/savvy): `uw-ssec/savvy`, `plugins/supply-chain-security` | commit `dcfafa2439ac`, taken 2026-12-02 | BSD-3-Clause; Copyright (c) 2026 University of Washington, eScience Institute, Scientific Software Engineering Center | UW-SSEC, University of Washington; people: Don Setiawan, Niki Burggraf, Cordero Core, Carlos Garcia Jurado Suarez, Anant Mittal, Anshul Tambay, Vraj Rajpura, Yongsin Park, Kshitij Dani, Praniket Walavalkar, Ishika Johari, David Beck, Vani Mandava | text, code: the supply-chain-security plugin's hardened CI/CD, dependency security and ecosystem quirks skills, rewritten as the workflow rules, the release workflow, the dependency rules and the conda and Python notes of research-ci and research-environment-decision, with research recipes and a scripted audit added | `research-environments-and-ci/research-ci/references/hardened-workflows.md`, `research-environments-and-ci/research-ci/references/dependency-security.md`, `research-environments-and-ci/research-ci/assets/release-pypi.yml`, `research-environments-and-ci/research-environment-decision/SKILL.md`, `research-environments-and-ci/research-environment-decision/references/python.md` |  |

How each source asks to be cited:

- [savvy](https://github.com/uw-ssec/savvy): Don Setiawan, Niki Burggraf, Cordero Core, Carlos Garcia Jurado Suarez, Anant Mittal, Anshul Tambay, Vraj Rajpura, Yongsin Park, Kshitij Dani, Praniket Walavalkar, Ishika Johari, David Beck and Vani Mandava. savvy.

Changes for Biorouter: uw-ssec/savvy: the Dockerfile, Apptainer, GPU, dev container and container security guides, the starter files and the hardened workflow, dependency and ecosystem guides are rewritten for research use, with base images pinned by digest, actions pinned by commit SHA resolved on 2026-12-02, uv, R and Julia recipes added, and a read-only audit for Dockerfiles and for workflow files. Written for Biorouter: the environment decision guide and probe, the failure checklist, the agent job guide, the recipes and the tests.

## Written for Biorouter

### research-ci (`research-ci`)

Adapted from savvy by UW-SSEC, University of Washington (BSD-3-Clause).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND BSD-3-Clause. Status: active.

Sources: [savvy](https://github.com/uw-ssec/savvy).

Files written for Biorouter in this component:

- `research-ci/assets/pytest.yml`: pytest workflow with uv and pinned actions, written for Biorouter. In-house, Apache-2.0.
- `research-ci/assets/r-cmd-check.yml`: R CMD check workflow with pinned actions, written for Biorouter. In-house, Apache-2.0.
- `research-ci/assets/julia-test.yml`: Julia test workflow with pinned actions, written for Biorouter. In-house, Apache-2.0.
- `research-ci/references/recipes.md`: guide to the workflow recipes, written for Biorouter. In-house, Apache-2.0.
- `research-ci/references/agent-jobs-in-ci.md`: guide to agent jobs in CI, written for Biorouter in new wording. In-house, Apache-2.0.
- `research-ci/scripts/workflow_audit.py`: read-only audit of GitHub Actions workflow files, written for Biorouter and tested on invented workflows. In-house, Apache-2.0.
- `research-ci/tests/test_workflow_audit.py`: tests of the audit on invented workflows, written for Biorouter. In-house, Apache-2.0.

### research-containers (`research-containers`)

Adapted from savvy by UW-SSEC, University of Washington (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND MIT. Status: active.

Sources: [savvy](https://github.com/uw-ssec/savvy).

Files written for Biorouter in this component:

- `research-containers/references/failure-checklist.md`: failure checklist for research containers, written for Biorouter in new wording. In-house, Apache-2.0.
- `research-containers/scripts/dockerfile_audit.py`: read-only audit of a Dockerfile, Apptainer definition or docker run line, written for Biorouter and tested on invented files. In-house, Apache-2.0.
- `research-containers/tests/test_dockerfile_audit.py`: tests of the audit on invented files, written for Biorouter. In-house, Apache-2.0.

### research-environment-decision (`research-environment-decision`)

Adapted from savvy by UW-SSEC, University of Washington (BSD-3-Clause).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

Licence: Apache-2.0 AND BSD-3-Clause. Status: active.

Sources: [savvy](https://github.com/uw-ssec/savvy).

Files written for Biorouter in this component:

- `research-environment-decision/references/r.md`: guide to renv and Posit Package Manager snapshots, written for Biorouter. In-house, Apache-2.0.
- `research-environment-decision/references/julia.md`: guide to Julia Project and Manifest files, written for Biorouter. In-house, Apache-2.0.
- `research-environment-decision/references/cluster-and-modules.md`: rules for cluster modules and project environments on UCSF CoreHPC, written for Biorouter. In-house, Apache-2.0.
- `research-environment-decision/scripts/env_probe.py`: read-only probe of a project's environment files, written for Biorouter and tested on invented projects. In-house, Apache-2.0.
- `research-environment-decision/tests/test_env_probe.py`: tests of the probe on invented projects, written for Biorouter. In-house, Apache-2.0.

## Ideas

- [Claude Code repository (agent CI jobs and agent container firewall)](https://github.com/anthropics/claude-code), a repository by Anthropic PBC, with Octavian Guzu (Proprietary (all rights reserved); LICENSE.md reads "All rights reserved" with use subject to Anthropic's Commercial Terms of Service, and no file carries its own licence, so only design ideas are used and nothing is copied): the ideas of an egress allow list, a base-branch drift check on workflow hardening, and a least-privilege wrapper around a command-line client for an agent job, with the limits of each (a shared allow list limits destinations and not accounts, a wrapper is a convenience and the token is the boundary, a firewall script must fail closed); written as research-ci/references/agent-jobs-in-ci.md and the sandbox rules of research-containers/references/container-security.md, with the firewall script itself not ported. Ideas only, no text or code taken: 0 shared six-word runs between research-ci/references/agent-jobs-in-ci.md, research-ci/references/hardened-workflows.md, research-ci/SKILL.md and research-containers/references/container-security.md and CLAUDE.md, .github/egress-firewall.yaml, .github/scripts/check_workflow_hardening.py, .github/workflows/workflow-hardening.yml, scripts/gh.sh, scripts/edit-issue-labels.sh, scripts/comment-on-duplicates.sh and .devcontainer/init-firewall.sh at 2287e8c (4,361 words read), measured on 2026-12-02. Version read: 2287e8ceed6e46623a5b913308515db683e25fbe.
- [AI-Researcher](https://github.com/HKUDS/AI-Researcher), a repository by HKUDS, with Jiabin Tang, Lianghao Xia, Zhonghang Li, Chao Huang (no licence file; the repository has no licence file at the commit read, so only ideas are used and nothing is copied): the failures of its agent sandbox container (a mutable base image, unpinned packages, a root user, a published unauthenticated command port, a restart policy, a token in a clone URL, shell strings built from names, no timeouts) as the counter-example list of research-containers/references/failure-checklist.md and the run rules of research-containers/references/container-security.md; the repository's code is not run or taken. Ideas only, no text or code taken: 0 shared six-word runs between research-containers/references/failure-checklist.md, research-containers/references/container-security.md and research-containers/SKILL.md and research_agent/inno/environment/docker_env.py, docker/Dockerfile, docker/tcp_server.py, docker/requirements.txt and docker/supervisord.conf at 6183315 (1,978 words read), measured on 2026-12-02. Version read: 6183315df2d475fbfd123ea7a0756cc54a632d57. Cite: Jiabin Tang, Lianghao Xia, Zhonghang Li and Chao Huang. AI-Researcher: Autonomous Scientific Innovation. arXiv:2505.18705, 2025.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: adapted it and wrote its environment guide, failure checklist, audits and recipes for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND BSD-3-Clause AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.

# Provenance and credits: Remote Compute Runs

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from Open Science Desktop by The Open Science Desktop Contributors (AI4S Workbench) (MIT) and 1 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [Open Science Desktop](https://github.com/ai4s-research/open-science): `ai4s-research/open-science`, `runtime/skills/core/remote-compute` | version 0.7.3, taken 2026-12-01 | MIT; Copyright (c) 2026 AI4S Workbench contributors | The Open Science Desktop Contributors (AI4S Workbench) | text, code: the remote-compute skill and its record_run.py: the detached-run pattern for plain servers, the environment manifest, immutable fetched result folders and a run ledger written by a script, as this item's references/detached-server-runs.md, templates/detached-run.sh, templates/env-manifest.sh and scripts/record_run.py | `references/detached-server-runs.md`, `references/run-ledger.md`, `templates/detached-run.sh`, `templates/env-manifest.sh`, `scripts/record_run.py` |  |
| [claude-skills](https://github.com/glebis/claude-skills): `glebis/claude-skills`, `skills/job-babysitter` | commit `6ad40256007c`, taken 2026-12-01 | MIT; Copyright (c) 2025-2026 Gleb Kalinin | Gleb Kalinin; people: Gleb Kalinin | text, code: the job-babysitter skill: the watcher's plateau idea, its verdict statuses, the completion notes by job type and the recovery table, as this item's scripts/watch_job.py and references/long-job-monitoring.md, rewritten with the safety changes its review required | `scripts/watch_job.py`, `references/long-job-monitoring.md` |  |

How each source asks to be cited:

- [Open Science Desktop](https://github.com/ai4s-research/open-science): The Open Science Desktop Contributors. Open Science Desktop: a local-first, model-agnostic AI research workbench, version 0.7.3. doi:10.5281/zenodo.24286110.

Changes for Biorouter: Made by the Baranzini Lab (Wanjun Gu, UCSF) for its own text, scripts and tests. The remote-compute skill's detached-run pattern, environment manifest and fetch rule were rewritten, and its record_run.py was extended with SHA-256 hashes, a hash chain, a check command and refusals of missing files, links and escaping paths. The job-babysitter watcher was rewritten to read Slurm, detached runs and workflow logs read-only, with bounded check-ins at least 60 seconds apart, exclusive private output files, process identity checks, no log text in the verdict and no notification outside the chat. Cancel and stop steps were replaced by a planner that accepts one exact id. Job records with idempotency keys, a batch-script checker and the Slurm guidance were added, with tests on invented data and fake scheduler output.

Maintained in this repository: the copy is not resynced from its source.

## Ideas

- [OpenAI4S](https://github.com/PKU-YuanGroup/OpenAI4S), a repository by openai4s contributors, with Gongbo Zhang, Hao Li, Yu Wang, Mujie Lin, Liuzhenghao Lv, Yicheng Mao, Yimi Wang, Jun Zhu, Minhan Tang, Zhengxiang Jiang, Yusong Wang, Jiayu Yao, Kunpeng Ning, Dawei Pang, Yonghong Tian, Yuyang Liu, Li Yuan (MIT): the compute README's design ideas: a job record written before the submit, an idempotency key, an unknown job that is reconciled and never resubmitted, one terminal state per job, and a checksum manifest of fetched files (scripts/job_records.py and references/safety-and-approvals.md, written in original wording). Ideas only, no text or code taken: 0 shared six-word runs between the item's text and scripts and openai4s/compute/README.md at c93d46a (2340 words read), measured on 2026-12-01. Version read: c93d46ada6655c11c9e8a5cb1afd5b6b97150228. Cite: Gongbo Zhang, Hao Li, Yu Wang, Mujie Lin, Liuzhenghao Lv, Yicheng Mao, Yimi Wang, Jun Zhu, Minhan Tang, Zhengxiang Jiang, Yusong Wang, Jiayu Yao, Kunpeng Ning, Dawei Pang, Yonghong Tian, OpenAI4S Community, Yuyang Liu and Li Yuan. OpenAI4S: Code as Action, Science as Sessions. arXiv:2609.15096 (2026). doi:10.48550/arXiv.2609.15096.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: wrote it for Biorouter and adapted parts of it from the sources

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.

# Provenance and credits: GPU Compute Optimization

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from Scientific Agent Skills by K-Dense Inc. (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills): `K-Dense-AI/scientific-agent-skills`, `skills/optimize-for-gpu` | version v2.72.0, taken 2026-11-22 | MIT; Copyright (c) 2025 K-Dense Inc. | K-Dense Inc.; people: Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel, Aubrey M. Brueckner | text: skills/optimize-for-gpu at ec59a29, as this item's SKILL.md, references/optimize-for-gpu.md, references/optimize-for-gpu/references/code_transformation_patterns.md and 14 more files | `SKILL.md`, `references/optimize-for-gpu.md`, `references/optimize-for-gpu/references/code_transformation_patterns.md`, `references/optimize-for-gpu/references/cucim.md`, `references/optimize-for-gpu/references/cudf.md`, `references/optimize-for-gpu/references/cugraph.md`, `references/optimize-for-gpu/references/cuml.md`, `references/optimize-for-gpu/references/cupy.md`, `references/optimize-for-gpu/references/cuspatial.md`, `references/optimize-for-gpu/references/cuvs.md`, `references/optimize-for-gpu/references/cuxfilter.md`, `references/optimize-for-gpu/references/decision_framework.md`, `references/optimize-for-gpu/references/installation.md`, `references/optimize-for-gpu/references/kvikio.md`, `references/optimize-for-gpu/references/numba.md`, `references/optimize-for-gpu/references/raft.md`, `references/optimize-for-gpu/references/warp.md` |  |

How each source asks to be cited:

- [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills): Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel and Aubrey M. Brueckner. Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents. arXiv:2609.00065 (2026). doi:10.48550/arXiv.2609.00065.

Changes for Biorouter: SKILL.md is mostly written for Biorouter, including its CoreHPC and Wynton guidance. The adapted guide is edited and one file is renamed. The library references retain their upstream text. Version 1.1.1 rewords the source-change note at the top of 1 reference guide; no upstream text changes.

## References

- [UCSF CoreHPC Slurm overview](https://calendar.ucsf.edu/event/introduction-to-core-hpc-9326), by University of California, San Francisco: Identifies CoreHPC as a Slurm site.
- [Wynton scheduler guide](https://wynton.ucsf.edu/hpc/get-started/hello-world-job.html), by UCSF Wynton HPC: Identifies Wynton’s scheduler and its job commands.
- [NVIDIA H200 memory specifications](https://docs.nvidia.com/datacenter/tesla/mig-user-guide/latest/supported-mig-profiles.html#h200-mig-profiles), by NVIDIA: Lists the H200 rating and memory fractions for GPU instances.
- [UCSF Wynton transition timeline](https://ars.ucsf.edu/wynton-transition-keeping-you-informed), by UCSF Academic Research Services: Documents the restriction to P1 and P2 data and the February 2027 transition deadline.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: adapted it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.

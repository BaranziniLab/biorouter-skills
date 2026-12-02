# Provenance and credits: UCSF HPC

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Made by the Baranzini Lab (Wanjun Gu, UCSF), with ideas from ARIS (wanshuiyin).

Written by the Baranzini Lab. The sources below shaped its design; none of their text or code is included.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [UCSFHPCAgent](https://github.com/BaranziniLab/UCSFHPCAgent): `BaranziniLab/UCSFHPCAgent`, `skills/ucsf-hpc-compute` | version v0.1.0, taken 2026-11-22 | Apache-2.0; held by Baranzini Lab, University of California, San Francisco | Baranzini Lab (Wanjun Gu, UCSF); the Baranzini Lab's own work | text: skills/ucsf-hpc-compute at 01b6bbe, as this item's SKILL.md | `SKILL.md` |  |

## Ideas

- [ARIS](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep), a repository by wanshuiyin (MIT): the idea of running a grid of experiments as a queued, resumable sweep with freshness checks on outputs and bounded retries (SKILL.md sections 12 and 13, written in original wording with CoreHPC and Slurm specifics). Ideas only, no text or code taken: no text was copied: sections 12 and 13 are written from scratch with their own code and run on invented data in a scratch folder. The upstream files were not read for this item: the idea list comes from the joint plan's item record, which names the repository at commit da5ccc2a6bdf560631c0236c4902797a5a30c37a. Cite: wanshuiyin. Auto-claude-code-research-in-sleep (ARIS).

## References

- [UCSF CoreHPC Slurm overview](https://calendar.ucsf.edu/event/introduction-to-core-hpc-9326), by University of California, San Francisco: Identifies CoreHPC as a Slurm site.
- [Wynton scheduler guide](https://wynton.ucsf.edu/hpc/get-started/hello-world-job.html), by UCSF Wynton HPC: Identifies Wynton’s scheduler and its job commands.
- [Slurm sbatch reference](https://slurm.schedmd.com/sbatch.html), by SchedMD: Documents literal directives and filename substitutions.
- [NVIDIA H200 memory specifications](https://docs.nvidia.com/datacenter/tesla/mig-user-guide/latest/supported-mig-profiles.html#h200-mig-profiles), by NVIDIA: Lists the H200 rating and memory fractions for GPU instances.
- [PyTorch wheel indexes](https://pytorch.org/get-started/previous-versions/), by PyTorch: Lists matching PyTorch and torchvision wheels for CUDA 12.6.
- [JAX installation guide](https://docs.jax.dev/en/latest/installation.html#nvidia-gpu), by JAX: Documents the CUDA 12 extra, driver requirements and library lookup.
- [NGC PyTorch 25.06 release notes](https://docs.nvidia.com/deeplearning/frameworks/pytorch-release-notes/rel-25-06.html), by NVIDIA: Lists the container’s CUDA version and driver compatibility guidance.
- [UCSF Wynton transition timeline](https://ars.ucsf.edu/wynton-transition-keeping-you-informed), by UCSF Academic Research Services: Documents the restriction to P1 and P2 data and the February 2027 transition deadline.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: wrote it

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0.
The material it ships from its sources owes no licence text beyond the archive's LICENSE.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.

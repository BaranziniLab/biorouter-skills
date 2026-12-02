---
name: research-containers
description: "Use when research code needs a container: writing or auditing a Dockerfile, an Apptainer definition for a cluster, a GPU image, a dev container, or the security settings of any of them. Triggers: containerize this analysis, Dockerfile for my pipeline, Apptainer or Singularity .def, --nv GPU, CUDA image, devcontainer.json, reproducible image, scan an image, run an agent or untrusted code in a container, container failed on the cluster."
license: Apache-2.0 AND MIT
user-invocable: true
metadata:
  version: "1.0.0"
  origin: "adapted"
  credit: "Adapted from savvy by UW-SSEC, University of Washington (MIT)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

<!-- Adapted for Biorouter from uw-ssec/savvy (plugins/containerization, commit dcfafa2439ac), MIT. The Dockerfile, Apptainer, GPU, dev container and container security guides and the starter files under assets/ are rewritten from that plugin's skills; the failure checklist uses ideas from HKUDS/AI-Researcher and anthropics/claude-code (ideas only, no text or code taken). See LICENSE-UPSTREAM and PROVENANCE.md at the top of this bundle. -->

# Research Containers

Write or audit a container so that someone else can rebuild it, run it as an ordinary user, and see what it does. Default mode: direct. Write the file, build it only after the person agrees (a build downloads code and base images), and report every gate that was not run.

## When a container is the right tool

A container fixes the operating system, system libraries and installed packages. Reach for one when the project needs a specific OS or GPU stack, must run on machines you do not control, or runs untrusted or agent-written code that needs a boundary. If the only goal is a locked set of language packages, an environment lockfile is enough: `research-environment-decision`.

An image is a copy of its contents. Never put patient data, credentials, tokens or private keys into an image, a build context or an image layer, and never push an image that was built next to such data. Images pushed to a registry are copies that outlive the project.

## Choose the runtime

| Where it runs | Use | Guide |
|---|---|---|
| A laptop, a workstation or CI | Docker (or Podman, which accepts the same Dockerfile) | `references/dockerfile-patterns.md` |
| UCSF CoreHPC or another shared cluster | Apptainer, usually converted from a Docker image or built from a `.def` file | `references/apptainer-hpc.md` |
| An editor-based environment for a team | a dev container | `references/devcontainers.md` |
| NVIDIA or AMD GPUs, any of the above | GPU base images and runtime flags | `references/gpu-containers.md` |

Whatever the runtime, read `references/container-security.md` before sharing the image, and run the checklist in `references/failure-checklist.md` on every Dockerfile or definition file.

## Workflow with gates

1. **Inputs.** Find the lockfile (`research-environment-decision`). The image must install from it. A Dockerfile that runs `pip install numpy` has no record of what it built.
2. **Write.** Start from the matching file under `assets/`. Change the base image, the language version and the entry command. Keep the build in two stages when a compiler is needed.
3. **Audit.** Run `python3 -I scripts/dockerfile_audit.py <Dockerfile or .def>` and fix every FAIL. Read each WARN and either fix it or write down why it stays.
4. **Build** (with the person's agreement): `docker build --pull -t <name>:<tag> .`, then run the smoke test: the project's own `--help` or a tiny input with a known answer.
5. **Scan** the built image (`trivy image` or `grype`) and decide each HIGH or CRITICAL finding: fix, or document the suppression and who accepted it.
6. **Record.** Store the image digest (`docker image inspect --format '{{index .RepoDigests 0}}' <name>:<tag>`), the base image digest, the lockfile hash and the build date in the project README or run log.
7. **Run safely.** Use the run flags in `references/container-security.md`. For a cluster, build or pull the `.sif` where it is allowed, then test one short job before a long one.

If any gate fails, fix the file and repeat from the step that failed. Do not skip a gate to meet a deadline: say which gate was skipped.

## The short list

These are the defaults; the failure checklist explains each one.

- Pin the base image by tag and digest: `FROM python:3.12-slim@sha256:<digest>`.
- Install packages from a lockfile, with exact versions.
- Run as a numeric non-root user: `USER 1001`.
- Mount only the project folder, read-only where the code allows, never the home folder, and never the Docker socket.
- Publish no port you do not need; bind a needed one to `127.0.0.1`.
- No `--privileged`, no `--restart` policy for a sandbox unless asked, no tokens in a command line or URL.
- Copy files with `COPY`, not `ADD` of a URL; never pipe a download into a shell.
- Keep a `.dockerignore` that excludes `.git`, data, environment files and credentials.

## Hand-offs

- Which environment tool and which lockfile: `research-environment-decision`.
- CoreHPC hosts, partitions, modules and Slurm templates: `ucsf-hpc`. Long detached runs and run ledgers: `remote-compute-runs`.
- GPU code performance and where to get a GPU: `gpu-compute-optimization`.
- CI that builds, scans and publishes images: `research-ci`.
- Whether a finished package reproduces the paper's numbers: `replication-package-audit`.
- Sensitive files in a repository or build context: `repo-sensitive-data-hygiene`.

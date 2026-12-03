# GPU containers

Starter files: `assets/gpu.Dockerfile`, `assets/gpu.def`.

## What lives where

- The **driver** and the kernel module live on the host. A container never contains the driver.
- The **CUDA user-space libraries** (runtime, cuDNN, cuBLAS) can live in the image, in a framework wheel, or in a cluster module. Choose one source.
- The **container runtime hook** (NVIDIA Container Toolkit for Docker and Podman, `--nv` for Apptainer) exposes the devices and the driver libraries to the container.

The host driver must be new enough for the CUDA version inside the image. `nvidia-smi` on the host shows the highest CUDA version the driver supports. Read NVIDIA's CUDA compatibility documentation for the rule that applies to your versions instead of copying a table: the minimum driver depends on the CUDA release and on whether minor-version compatibility applies.

## NVIDIA with Docker

```bash
nvidia-smi                                                        # host sees the GPU
docker run --rm --gpus all nvidia/cuda:<version>-base-ubuntu<xx.04> nvidia-smi
docker run --rm --gpus '"device=0"' <image> python -c "import torch; print(torch.cuda.is_available())"
```

- `--gpus all` exposes every GPU. On a shared machine, name the device the scheduler gave you.
- Docker Compose uses `deploy.resources.reservations.devices` with `driver: nvidia`, `count` or `device_ids`, and `capabilities: [gpu]`.
- Newer toolkit versions can use the Container Device Interface (`--device nvidia.com/gpu=all`); follow the toolkit's own documentation for the version installed.
- Multi-GPU training with shared-memory transport needs a larger `/dev/shm`: `--shm-size=16g`, or `--ipc=host` only where the host is yours alone (it weakens isolation).

## Choosing the image

| Situation | Base |
|---|---|
| A framework already in the lockfile (PyTorch, JAX) with CUDA from wheels | a plain Python image, plus the wheel index in the lockfile source; the host driver supplies the rest |
| CUDA toolkit needed to compile extensions | `nvidia/cuda:<version>-cudnn-devel-<ubuntu>` for the build stage, `-runtime` for the final stage |
| A vendor-tuned stack | an NGC framework image, pinned by digest, with its release notes read for the driver requirement |

Do not mix: a CUDA 12.4 base image with wheels built for CUDA 11.8 works only by accident. State the CUDA version in the Dockerfile `ARG`, the wheel index and the README, and keep the three equal.

## AMD ROCm

```bash
docker run --rm --device=/dev/kfd --device=/dev/dri --group-add video <rocm image> rocm-smi
```

The host kernel driver and the image's ROCm release must be compatible; check AMD's matrix for your versions. Apptainer uses `--rocm`.

## Apptainer

`apptainer exec --nv image.sif nvidia-smi`. Inside a Slurm GPU allocation, `CUDA_VISIBLE_DEVICES` is set by the scheduler; do not override it. A job that ignores it and uses device 0 can collide with another person's job.

## Gates

1. Host: `nvidia-smi` lists the GPU and the driver version.
2. Runtime: the base image's `nvidia-smi` runs under `--gpus` or `--nv`.
3. Framework: `torch.cuda.is_available()` (or the JAX equivalent) is true inside the final image, and reports the device the scheduler assigned.
4. A tiny kernel or one training step runs and the result is finite.
5. Out of memory: lower the batch size or ask; never move to another device on a shared node.

## Failures

| Symptom | Likely cause |
|---|---|
| `could not select device driver "" with capabilities: [[gpu]]` | the NVIDIA Container Toolkit is not installed or Docker was not restarted after configuring it |
| `CUDA driver version is insufficient for CUDA runtime version` | host driver older than the image needs |
| the framework reports no GPU, `nvidia-smi` works | wheel built for another CUDA version, or the CPU wheel was installed |
| works on one node, fails on another | different driver versions across the cluster |
| a cluster module overrides the image's libraries | `LD_LIBRARY_PATH` set by a module; run with `--cleanenv` |

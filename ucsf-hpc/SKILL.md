---
name: ucsf-hpc
description: Use when working with UCSF CoreHPC (CHPC): setting up SSH access, transferring files, submitting Slurm jobs, installing software, or exploring cluster resources.
license: Apache-2.0
user-invocable: true
metadata:
  version: "1.2.0"
  origin: "ideas-derived"
  credit: "Made by the Baranzini Lab (Wanjun Gu, UCSF), with ideas from ARIS (wanshuiyin)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# UCSF CoreHPC (CHPC)

Cluster settings were last checked in May 2026. Confirm live state with `sinfo` and `scontrol show partition` before submitting large jobs.

Use this skill for UCSF CoreHPC (CHPC), which runs Slurm (`sbatch`, `squeue`). Wynton is a separate UCSF cluster that uses Son of Grid Engine (`qsub`, `qstat`). Use Wynton’s scheduler guide for Wynton jobs. [CoreHPC](https://calendar.ucsf.edu/event/introduction-to-core-hpc-9326) · [Wynton](https://wynton.ucsf.edu/hpc/get-started/hello-world-job.html)

Wynton accepts only data classified P1 or P2 in UCSF's protection levels (public or internal use only); data at a higher level such as P3 or P4 does not belong there. UCSF plans to retire the remaining Wynton environment by February 2027. [UCSF Wynton transition timeline](https://ars.ucsf.edu/wynton-transition-keeping-you-informed)

This skill keeps the CoreHPC site facts: hosts, storage, partitions, modules and the job templates. The generic Slurm run lifecycle (detached runs, a run ledger, long-job monitoring) belongs to the `remote-compute-runs` skill when it is installed, and it points back here for CoreHPC specifics.

This skill replaces the `ucsf-hpc-compute` skill that the UCSFHPCAgent extension bundled; if that extension is still installed, its skill is an earlier, shorter version of section 11 below and should yield to this one. Run every command through the Developer extension's shell.

---

## 1. SSH Setup

### Hosts

| Alias | Hostname | Role |
|---|---|---|
| `ucsf-bastion` | `chpc-ucsf-bastion-vm1.corehpc.ucsf.edu` | Gateway (internet-facing, Duo auth here) |
| `ucsf-login` | `chpc-ucsf-login-vm1.corehpc.ucsf.edu` | Login/submit node (reached via bastion) |

### One-time setup

**Step 1: Generate an HPC-specific key (if you don't have one):**
```bash
HPC_USER=$(whoami)
ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519_ucsf -C "$HPC_USER@ucsf"
```

**Step 2: Copy key to the bastion (one password + Duo push):**
```bash
HPC_USER=$(whoami)
ssh-copy-id -i ~/.ssh/id_ed25519_ucsf.pub $HPC_USER@chpc-ucsf-bastion-vm1.corehpc.ucsf.edu
```

**Step 3: Add both hosts to `~/.ssh/config`:**
```
Host ucsf-bastion
    hostname chpc-ucsf-bastion-vm1.corehpc.ucsf.edu
    user <your-ucsf-username>
    IdentityFile ~/.ssh/id_ed25519_ucsf
    ServerAliveInterval 15s
    ControlMaster auto
    ControlPath ~/.ssh/sockets/%r@%h:%p
    ControlPersist 8h

Host ucsf-login
    hostname chpc-ucsf-login-vm1.corehpc.ucsf.edu
    user <your-ucsf-username>
    ProxyJump ucsf-bastion
    IdentityFile ~/.ssh/id_ed25519_ucsf
    ServerAliveInterval 15s
    ControlMaster auto
    ControlPath ~/.ssh/sockets/%r@%h:%p
    ControlPersist 24h
```

**Step 4: Create the sockets directory:**
```bash
mkdir -p ~/.ssh/sockets && chmod 700 ~/.ssh/sockets
```

**Step 5: Copy your public key to the login node:**
```bash
# Via the bastion (if direct access not yet set up)
cat ~/.ssh/id_ed25519_ucsf.pub | ssh ucsf-bastion \
  "ssh chpc-ucsf-login-vm1 'mkdir -p ~/.ssh && cat >> ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys'"
```

**Step 6: Add login node host key to known_hosts (avoids "host key verification failed"):**
```bash
ssh -o BatchMode=yes ucsf-bastion "ssh-keyscan chpc-ucsf-login-vm1 2>/dev/null" >> ~/.ssh/known_hosts
ssh -o BatchMode=yes ucsf-bastion "ssh-keyscan chpc-ucsf-login-vm1.corehpc.ucsf.edu 2>/dev/null" >> ~/.ssh/known_hosts
```

`ssh-keyscan` trusts whatever key the host presents. Before appending, show the person the fingerprint (`ssh-keygen -lf <(ssh -o BatchMode=yes ucsf-bastion "ssh-keyscan chpc-ucsf-login-vm1 2>/dev/null")`) and have them confirm it against the cluster's documentation or administrators.

---

## 2. Avoiding Repeated Duo Pushes (ControlMaster)

SSH multiplexing reuses one authenticated socket for all subsequent connections. After the first Duo push, no further auth is needed until the socket expires.

### Start persistent sockets (one Duo push total):
```bash
ssh -fNM ucsf-bastion    # master socket, 8h persist
ssh -fNM ucsf-login      # master socket, 24h persist (tunnels through bastion)
```

### Check socket status:
```bash
ssh -O check ucsf-bastion
ssh -O check ucsf-login
```

### Close sockets manually:
```bash
ssh -O exit ucsf-login
ssh -O exit ucsf-bastion
```

### After expiry:
Re-run the two `ssh -fNM` commands. One Duo push re-establishes both for the full duration.

---

## 3. File Transfer

All commands use the `ucsf-login` alias and ride the multiplexed socket, with no Duo prompts.

### Local → Cluster
```bash
# Single file
scp ~/Desktop/myfile.txt ucsf-login:/mnt/home/$USER/

# Folder (rsync preferred, resumable, incremental)
rsync -avz ~/Desktop/my_project/ ucsf-login:/mnt/home/$USER/my_project/
```

### Cluster → Local
```bash
# Single file
scp ucsf-login:/mnt/home/$USER/results.txt ~/Desktop/

# Multiple files by glob
scp "ucsf-login:/mnt/home/$USER/slurm_logs/*.out" ~/Desktop/logs/

# Entire folder
rsync -avz --progress ucsf-login:/mnt/home/$USER/slurm_logs/ ~/Desktop/slurm_logs/
```

### Download directly on the cluster (HTTP/HTTPS available, ICMP/ping blocked):
```bash
ssh ucsf-login "cd /mnt/scratch/$USER && curl -O https://example.com/file.tar.gz"
ssh ucsf-login "cd /mnt/scratch/$USER && wget https://example.com/file.tar.gz"
```

### Rsync flags reference
| Flag | Effect |
|---|---|
| `-a` | Archive: preserves permissions, timestamps, symlinks |
| `-v` | Verbose output |
| `-z` | Compress during transfer |
| `--progress` | Per-file transfer progress |
| `--exclude='*.tmp'` | Skip matching files |
| `--dry-run` | Preview without transferring |

---

## 4. Storage Layout

| Mount Point | Type | Pool Size | Notes |
|---|---|---|---|
| `/mnt/home/$USER/` | VAST NFS | 2.7 PB | Home: permanent, backed up |
| `/mnt/scratch/$USER/` | VAST NFS | 2.7 PB | Scratch: fast, NOT backed up; ~41 TB quota (verify with `quota -s`) |
| `/mnt/data/` | VAST NFS | 2.7 PB | Shared datasets |
| `/mnt/software/` | VAST NFS | 2.7 PB | Shared software installs |
| `/mnt/fac/` | Lab NFS | varies | Faculty/lab-specific allocations |

**Use `/mnt/scratch/$USER/` for all job I/O.** It is faster than home and has a large quota. Home is for code, configs, and results to keep long-term.

Check usage:
```bash
quota -s                   # scratch quota
du -sh /mnt/home/$USER/
du -sh /mnt/scratch/$USER/
```

---

## 5. Cluster Hardware and Partitions

### Login node (`chpc-ucsf-login-vm1`)
- **CPU**: AMD EPYC-Genoa, 32 cores
- **RAM**: 125 GB
- **OS**: Rocky Linux 9.7 (Blue Onyx), kernel 5.14.0
- **Internet**: HTTP/HTTPS accessible; ICMP (ping) blocked
- No GPUs: submit GPU jobs to compute nodes via Slurm

### Compute node specs

| Node type | Nodes | CPUs/node | RAM/node | GPUs |
|---|---|---|---|---|
| CPU | `gcpu2-[03-48]` | 336 (2×84c EPYC, HT on) | ~1.5 TB | None |
| GPU (L40S) | `ggpu1-[06-18]`, `ggpu4-[01-06]` | 64 | ~386 GB | 2× NVIDIA L40S (46 GB VRAM each) |
| POD / H200 | `ggpu3-[09-16]` | 208 | ~2 TB | 8× NVIDIA H200 (141 GB rated per GPU) |
| Large GPU | `ggpu3-[17-20]`, `ggpu5-[01-03]` | TBD | TBD | TBD |

NVIDIA rates the H200 at 141 GB per GPU. Available memory depends on the allocation. Check `nvidia-smi` inside the assigned GPU job. [NVIDIA H200 specifications](https://docs.nvidia.com/datacenter/tesla/mig-user-guide/latest/supported-mig-profiles.html#h200-mig-profiles)

### Partitions

| Partition | Default | Max Walltime | Total CPUs | Nodes | GPU type | Notes |
|---|---|---|---|---|---|---|
| `cpu` | ✅ | 2 days | 21,088 | 46 | none | General CPU work |
| `gpu` | no | 2 days | 1,600 | 19 | L40S | Standard GPU jobs |
| `pod` | no | 2 days | 1,664 | 8 | H200 | Large model / high-mem GPU |
| `large_gpu` | no | 1 day | 1,728 | 7 | TBD | Big single-job GPU |
| `community` | no | 14 days | 7,680 | 80 | none | Long jobs; access may be group-restricted |
| `community_short` | no | 1 hour | 7,680 | 80 | none | Quick tests; access may be group-restricted |

No hard per-job CPU/memory limits. QoS policies control concurrency (`QOSMaxJobsPerUserLimit`).

### Check live availability:
```bash
sinfo                                   # partition summary
sinfo -p gpu                            # specific partition
scontrol show partition cpu             # full partition config
scontrol show node gcpu2-03            # full node spec
squeue                                  # all running/pending jobs
squeue -u $USER                           # your jobs only
w                                       # who is logged into the login node
```

---

## 6. Slurm Job Templates

On the CoreHPC login node, create the log directory before running `sbatch`. Slurm opens these files before the script body starts, so a `mkdir` in the script body is too late.
```bash
mkdir -p "/mnt/home/$USER/slurm_logs"
```

Slurm expands `%u` to the submitting username and `%x` to the job name. Use `%j` for the job ID, or `%A_%a` for the array job ID and task index. Slurm reads `#SBATCH` directives directly, so shell variables such as `$USER` remain literal in them. [Slurm filename patterns](https://slurm.schedmd.com/sbatch.html#SECTION_FILENAME-PATTERN)

### CPU job
```bash
#!/bin/bash
#SBATCH --job-name=my_cpu_job
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=16        # up to 336 per node
#SBATCH --mem=32G                 # up to ~1.5 TB per node
#SBATCH --time=02-00:00:00        # DD-HH:MM:SS
#SBATCH --output=/mnt/home/%u/slurm_logs/%x_%j.out
#SBATCH --error=/mnt/home/%u/slurm_logs/%x_%j.err

echo "Node: $(hostname), CPUs: $SLURM_CPUS_PER_TASK, Mem: $SLURM_MEM_PER_NODE MB"
module load miniforge3/25.11.0
# your commands here
```

### RAM-heavy job
```bash
#!/bin/bash
#SBATCH --job-name=my_ram_job
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=512G                # node has ~1.5 TB max
#SBATCH --time=02-00:00:00
#SBATCH --output=/mnt/home/%u/slurm_logs/%x_%j.out
#SBATCH --error=/mnt/home/%u/slurm_logs/%x_%j.err

echo "Node: $(hostname), Mem: $SLURM_MEM_PER_NODE MB"
# your commands here
```

### GPU job (L40S, `gpu` partition)
```bash
#!/bin/bash
#SBATCH --job-name=my_gpu_job
#SBATCH --partition=gpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --gres=gpu:1              # 1 or 2 per node on gpu partition
#SBATCH --time=02-00:00:00
#SBATCH --output=/mnt/home/%u/slurm_logs/%x_%j.out
#SBATCH --error=/mnt/home/%u/slurm_logs/%x_%j.err

echo "Node: $(hostname), GPU: $CUDA_VISIBLE_DEVICES"
nvidia-smi
module load miniforge3/25.11.0
# Load CUDA and cuDNN modules here if your environment needs the system toolkit.
# your commands here
```

### Large GPU job (H200, `pod` partition)
```bash
#!/bin/bash
#SBATCH --job-name=my_h200_job
#SBATCH --partition=pod
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=16
#SBATCH --mem=200G
#SBATCH --gres=gpu:nvidia_h200:1  # explicitly request H200; up to 8 per node
#SBATCH --time=02-00:00:00
#SBATCH --output=/mnt/home/%u/slurm_logs/%x_%j.out
#SBATCH --error=/mnt/home/%u/slurm_logs/%x_%j.err

echo "Node: $(hostname), GPU: $CUDA_VISIBLE_DEVICES"
nvidia-smi
module load miniforge3/25.11.0
# Load CUDA and cuDNN modules here if your environment needs the system toolkit.
# your commands here
```

### Array job
```bash
#!/bin/bash
#SBATCH --job-name=my_array
#SBATCH --partition=cpu
#SBATCH --array=0-9               # SLURM_ARRAY_TASK_ID = 0..9
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=01-00:00:00
#SBATCH --output=/mnt/home/%u/slurm_logs/%x_%A_%a.out
#SBATCH --error=/mnt/home/%u/slurm_logs/%x_%A_%a.err

echo "Array task: $SLURM_ARRAY_TASK_ID"
python myscript.py --index $SLURM_ARRAY_TASK_ID
```

### Submit, monitor, cancel
```bash
sbatch job.sh                                                    # submit
squeue -u $USER                                                    # check your jobs
sacct -u $USER --format=JobID,JobName,State,ExitCode,Elapsed       # job history
sacct -j <JOBID> --format=JobID,State,ExitCode,Elapsed,MaxRSS   # single job detail
scancel <JOBID>                                                  # cancel one job
scancel -u $USER                                                   # cancel ALL your jobs
```

---

## 7. Available Modules

```bash
module avail                    # list all
module avail python             # search by name
module spider cuda              # detailed dependency search
module load <name>              # load a module
module list                     # show currently loaded modules
module purge                    # unload all
```

### Key modules (verified May 2026)

| Category | Module | Notes |
|---|---|---|
| Python | `anaconda3/2024.10` | Full scipy stack |
| Python | `miniforge3/25.11.0` | Lighter; preferred for custom envs |
| CUDA | `nvidia/cuda/12.9.1` | CUDA 12.9 |
| cuDNN | `nvidia/cudnn/9.10_cuda_12.9` | Deep learning |
| NVHPC | `nvidia/nvhpc/2025_cuda12.9` | NVIDIA HPC SDK |
| GCC | `gnu14/14.2.0` | C/C++/Fortran (loaded by default) |
| MPI | `openmpi5/5.0.7` | Multi-node MPI (loaded by default) |
| Containers | `apptainer/1.4.1` | Singularity-compatible |
| Build | `cmake/4.0.0`, `spack/0.23.1` | |
| UCSF labs | `CBI`, `Sali` | Lab-specific software |

Default system Python is `3.9.25` at `/usr/bin/python3`. Use an isolated environment for research code.

---

## 8. Installing Software

### Python environments with Miniforge

Use the project’s existing environment when possible. `python-scripting` defaults to `uv` for project-local virtual environments. When a CoreHPC project uses a Miniforge environment, activate it and install into it with `python -m pip`, as shown here.
```bash
module load miniforge3/25.11.0

# Create env in home (persistent)
conda create -n myenv python=3.11 -y
conda activate myenv

# OR create in scratch (larger quota)
conda create --prefix /mnt/scratch/$USER/envs/myenv python=3.11 -y
conda activate /mnt/scratch/$USER/envs/myenv

python -m pip install numpy pandas scikit-learn matplotlib seaborn
```

### PyTorch with GPU support

The CUDA-enabled wheels below bring their own CUDA user-space runtime and need a compatible NVIDIA driver on the node. Use a shell without the cluster CUDA or cuDNN modules for this setup. Load the cluster toolkit for source builds or extensions that explicitly need it. [PyTorch wheel indexes](https://pytorch.org/get-started/previous-versions/)

```bash
module load miniforge3/25.11.0
conda activate myenv
python -m pip install torch==2.12.1 torchvision==0.27.1 --index-url https://download.pytorch.org/whl/cu126
```

Inside a GPU allocation, verify that PyTorch can see the assigned devices.

```bash
python -c "import torch; assert torch.cuda.is_available(); print(torch.cuda.get_device_name(0))"
```

### JAX with GPU support

In the project's activated environment, install the CUDA 12 extra. It brings CUDA and cuDNN from wheels and needs a compatible NVIDIA driver. If JAX finds the wrong libraries, check whether CUDA modules added overriding entries to `LD_LIBRARY_PATH`. [JAX installation](https://docs.jax.dev/en/latest/installation.html#nvidia-gpu)

```bash
python -m pip install --upgrade "jax[cuda12]"
```

### R
R is not in the default PATH. Options:
```bash
module avail R          # check for an R module
module load R           # if available

# Or install via conda
conda install -c conda-forge r-base r-tidyverse r-biocmanager
```

### Bioinformatics tools
```bash
conda install -c bioconda samtools bwa bowtie2 gatk4 star cellranger
conda install -c conda-forge nextflow
```

### Containers (Apptainer / Singularity-compatible)
```bash
module load apptainer/1.4.1

# Pull from Docker Hub
apptainer pull docker://ubuntu:22.04

# Pull the CUDA 12.9 example from NVIDIA NGC
apptainer pull mycontainer.sif docker://nvcr.io/nvidia/pytorch:25.06-py3

# Run with GPU passthrough (--nv flag)
apptainer exec --nv mycontainer.sif python train.py

# Run interactively
apptainer shell --nv mycontainer.sif
```

The NGC image bundles the CUDA user-space libraries and uses the host GPU driver through `--nv`. Check the host driver against the image’s requirements before choosing a tag. [NGC PyTorch 25.06 release notes](https://docs.nvidia.com/deeplearning/frameworks/pytorch-release-notes/rel-25-06.html)

### Compiling from source
```bash
module load gnu14/14.2.0
module load cmake/4.0.0
mkdir build && cd build
cmake -DCMAKE_INSTALL_PREFIX=/mnt/home/$USER/local ..
make -j 16
make install
export PATH=/mnt/home/$USER/local/bin:$PATH   # add to ~/.bashrc to persist
```

---

## 9. Resource Guidelines

Confirmed hardware caps as of May 2026. Always check `scontrol show node` for current values.

| Resource | Practical max per job | Recommendation |
|---|---|---|
| CPUs (cpu partition) | 336/node | Request what you need; over-requesting delays scheduling |
| RAM (cpu partition) | ~1.5 TB/node | Add 20% buffer; check with `sacct --format=MaxRSS` after |
| GPU (gpu, L40S) | 2/node, 46 GB VRAM each | 4–8 CPUs per GPU is typical |
| GPU (pod, H200) | 8/node, 141 GB rated per GPU | Use `--gres=gpu:nvidia_h200:N` |
| Walltime (cpu/gpu/pod) | 2 days | Test with `--time=00:10:00` first |
| Walltime (community) | 14 days | Useful for long-running jobs if accessible |
| Scratch quota | ~41 TB | Check with `quota -s` |

---

## 10. Common Pitfalls

| Problem | Cause | Fix |
|---|---|---|
| `Permission denied (publickey)` | Key not in `authorized_keys` | Run `ssh-copy-id` to the target host |
| `Host key verification failed` | Login node key missing from `known_hosts` | Run `ssh-keyscan` via bastion and append to `known_hosts` |
| Duo push on every command | ControlMaster not active | Run `ssh -fNM ucsf-bastion && ssh -fNM ucsf-login` |
| `community_short` jobs stuck pending | `ccpu1-[01-80]` nodes may be group-restricted | Use `cpu` partition with short walltime instead |
| Job has no stdout or stderr log file | Slurm cannot open the log path before the job script runs | Create `/mnt/home/$USER/slurm_logs` on the login node before submitting, and use `%u` in both `#SBATCH` paths |
| Job fails immediately, exit code 1 | Missing `module load` inside the script | Always `module load` inside the SBATCH script, not just interactively |
| Out of memory / OOM kill | Underestimated RAM | Check `sacct -j <ID> --format=MaxRSS`; increase `--mem` |
| A rerun looks finished but holds old results | An earlier attempt left files in the same folder | Write results to a temporary name and rename, and accept only files newer than a marker made just before submission (section 12) |
| Slow file I/O in jobs | Writing to `/mnt/home` | Use `/mnt/scratch/$USER/` for job working files |
| GPU not detected in job | Forgot `--gres=gpu:N` | Add `--gres=gpu:1` (or more) to SBATCH headers |
| `nvidia-smi` not found | NVIDIA driver utility is unavailable in the current shell | Check from a GPU allocation and consult the site documentation for the driver utility |

---

## 11. Working Safely From an Agent

These rules come from the UCSFHPCAgent extension's `ucsf-hpc-compute` skill, which this section replaces.

- **Look before you act.** Start read-only: `sinfo`, `squeue -u $USER`, `sacct`, `quota -s`, `ls`. Inspect accounts, partitions and paths before building a command that changes anything.
- **Plan, show, then run.** Before you submit, cancel or move anything, show the person the exact command, its arguments, the host it runs on, the working directory and the expected side effect (jobs queued or killed, files written, copied or deleted). Run it only after they approve that exact command.
- **Treat these as side effects that need approval:** `sbatch`, `srun`, `salloc`, `scancel` (and never `scancel -u $USER` without an explicit request to cancel everything), `rsync`/`scp` into the cluster or back, `rm` on `/mnt/home` or `/mnt/scratch`, `module` installs or `conda` environment changes in shared locations, and edits to `~/.ssh/config` or `authorized_keys`.
- **Keep the record.** Preserve job IDs, array indices, partitions, node names, full paths, command lines, module versions and timestamps in what you report back, so a run can be found and repeated. Report a job's state from `sacct`, not from memory.
- **Never print secrets.** Do not print or paste passwords, Duo codes, SSH private keys, API tokens, bearer headers, cookies or session secrets, and do not write them into job scripts or logs. Leave the Duo push and any password prompt to the person.
- **Protected data.** Do not move PHI or other restricted data onto the cluster, or off it, unless the person confirms the data's approval covers that location. This includes tasks sent to R workers such as `mirai` daemons: use TLS (`mirai::host_url(tls = TRUE)`) on a shared cluster, never the plain form.

GPU workloads: `gpu-compute-optimization` covers making code fast on a GPU and points back to the GPU templates in section 6.

---

## 12. Sweeps and multi-seed campaigns

Use one array job for many runs of the same script, instead of many separate `sbatch` calls. Show the person the exact commands first (section 11). Replace `my_sweep` and the Python call with your own.

**Layout.** One scratch folder per campaign, one result file per task.
```bash
RUN=/mnt/scratch/$USER/my_sweep
mkdir -p "$RUN/results" "/mnt/home/$USER/slurm_logs"
printf '%s\n' "lr=0.1" "lr=0.01" "lr=0.001" > "$RUN/configs.txt"   # one line per setting
```

**The array script.** `%8` lets at most 8 tasks run at once, so a large sweep does not fill the partition. Each task maps its index to one setting and one seed, and writes its result under a temporary name, then renames it, so a killed task never leaves a file that looks finished.
```bash
#!/bin/bash
#SBATCH --job-name=my_sweep
#SBATCH --partition=cpu
#SBATCH --array=0-29%8            # 3 settings x 10 seeds = 30 tasks, 8 at a time
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=01-00:00:00
#SBATCH --output=/mnt/home/%u/slurm_logs/%x_%A_%a.out
#SBATCH --error=/mnt/home/%u/slurm_logs/%x_%A_%a.err

RUN=/mnt/scratch/$USER/my_sweep
N_SEEDS=10
setting=$(sed -n "$(( SLURM_ARRAY_TASK_ID / N_SEEDS + 1 ))p" "$RUN/configs.txt")
seed=$(( SLURM_ARRAY_TASK_ID % N_SEEDS ))
out="$RUN/results/task_${SLURM_ARRAY_TASK_ID}.json"

python myscript.py --setting "$setting" --seed "$seed" --out "$out.tmp" && mv "$out.tmp" "$out"
```

**Submit, then chain the summary step.** Make a marker file just before submitting. `--parsable` prints only the job ID. `afterok` starts the summary only if every array task finished with exit code 0, and `--kill-on-invalid-dep=yes` cancels it instead of leaving it pending forever when a task failed.
```bash
touch "$RUN/.submitted"
jid=$(sbatch --parsable sweep.sh)
sbatch --dependency=afterok:"$jid" --kill-on-invalid-dep=yes summarize.sh
```

**Trust only fresh outputs.** Result files from an earlier attempt can sit in the same folder. In the summary step, accept a task's file only when it is newer than the marker, and stop on any task that has no fresh file.
```bash
missing=0
for i in $(seq 0 29); do
  f="$RUN/results/task_${i}.json"
  if [ ! -f "$f" ] || [ ! "$f" -nt "$RUN/.submitted" ]; then
    echo "no fresh result for task $i" >&2; missing=1
  fi
done
[ "$missing" -eq 0 ] || exit 1
```

**Bounded retry after out-of-memory.** List the tasks Slurm marked `OUT_OF_MEMORY`, and resubmit only those indices with more memory. Allow at most two rounds, and ask the person before each one, since each is a new `sbatch`.
```bash
oom=$(sacct -j "$jid" -X -n -P --format=JobID,State \
  | awk -F'|' '$2 ~ /^OUT_OF_MEMORY/ { split($1, a, "_"); print a[2] }' | paste -sd, -)
[ -n "$oom" ] && echo "resubmit with: sbatch --array=$oom --mem=32G sweep.sh"
```
A task that fails a second time for the same reason needs a person, not a third attempt.

**Summarize the sweep.** Count the end states first, then look at the failures and the memory used.
```bash
sacct -j "$jid" -X -n -P --format=State | sed 's/ .*//' | sort | uniq -c
sacct -j "$jid" --format=JobID%20,State,ExitCode,Elapsed,MaxRSS,ReqMem
```
Compare `MaxRSS` with `ReqMem` and set the next sweep's `--mem` from it. Report the job ID, the array range and the state counts back to the person.

---

## 13. Validating an environment before a long job

Check the environment on a short job on the partition you will really use. A 10 minute test costs little, and a missing module or a CPU-only PyTorch otherwise shows up after hours in the queue. Do not run this on the login node: it has no GPU and is shared. The script creates only its results folder. Slurm opens the `--output` and `--error` files before the script body runs, so create the log folder on the login node first (`mkdir -p "/mnt/home/$USER/slurm_logs"`, as in section 6). The script also expects the environment from section 8 to exist at the path shown, so replace that path with yours.

```bash
#!/bin/bash
#SBATCH --job-name=preflight
#SBATCH --partition=gpu
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=00:10:00
#SBATCH --output=/mnt/home/%u/slurm_logs/%x_%j.out
#SBATCH --error=/mnt/home/%u/slurm_logs/%x_%j.err

set -eo pipefail                  # no -u: module and conda hook scripts read unset variables
RUN=/mnt/scratch/$USER/my_sweep
mkdir -p "$RUN"
module load miniforge3/25.11.0
eval "$(conda shell.bash hook)"   # a batch shell has no conda function until this runs
conda activate /mnt/scratch/$USER/envs/myenv

# Match library thread pools to the allocation, or they spawn one thread per node core
export OMP_NUM_THREADS=${SLURM_CPUS_PER_TASK:-1} MKL_NUM_THREADS=${SLURM_CPUS_PER_TASK:-1} OPENBLAS_NUM_THREADS=${SLURM_CPUS_PER_TASK:-1}

echo "Node: $(hostname)"; nvidia-smi --query-gpu=name,memory.total --format=csv
python - <<'PY'
import sys
print("python", sys.version.split()[0])
import torch
assert torch.cuda.is_available(), "PyTorch cannot see a GPU"
print("torch", torch.__version__, "cuda", torch.version.cuda, torch.cuda.get_device_name(0))
PY
# Seeded witness: the same seed must give the same number on every run of this kernel
python - <<'PY'
import torch
torch.manual_seed(0)
x = torch.randn(256, 256, device="cuda")
print("witness", float((x @ x).sum().cpu()))
PY
# Weights size check: a truncated download is the commonest silent failure (set WEIGHTS and MIN_BYTES)
WEIGHTS=/mnt/scratch/$USER/models/model.safetensors; MIN_BYTES=1000000000
[ "$(stat -c %s "$WEIGHTS")" -ge "$MIN_BYTES" ] || { echo "weights file missing or too small: $WEIGHTS" >&2; exit 1; }
python -m pip freeze > "$RUN/env_$SLURM_JOB_ID.txt"
touch "$RUN/.write_test" && rm "$RUN/.write_test"
python myscript.py --smoke-test        # one tiny step of the real code
```

Before the real submission, confirm each of these from this log:

- The right Python and package versions loaded, and the GPU job sees a device. For a CPU job, drop the GPU lines and the `--gres` request.
- The output folder is writable and `quota -s` leaves room for the results.
- The script runs one real step on a tiny input and writes the file you expect.
- The saved `pip freeze` file is kept with the results, so the run can be repeated.
- The first line of the log names the node and the module versions you intended.
- The `witness` line prints the same number in two runs of the preflight. Keep that number in your notes and compare it after any package or module change; a different value means the numerics changed. It is a change detector, not proof the result is right.
- The weights file passed its size check. Set `MIN_BYTES` a little under the size the model's source page lists; a file smaller than that was cut short.
- The thread variables equal the CPUs you requested. Code that ignores them and starts one thread per node core is slow and can be killed for using CPUs it was not given.

If a check fails, read the symptom here before changing anything:

| Symptom in the log | Likely cause | One repair to try |
|---|---|---|
| `PyTorch cannot see a GPU` | CPU-only wheel, or the job has no `--gres` | Reinstall the CUDA wheel (section 8) or add `--gres=gpu:1` |
| `ModuleNotFoundError` | Wrong environment active, or the package is missing | Check the `conda activate` path, then install into that environment |
| `witness` differs between runs | Library or driver changed, or an unseeded op | Compare the two `pip freeze` files |
| Weights check fails | Interrupted download | Download again to a new file, then compare sizes |
| Job killed with `oom_kill` | `--mem` too small, or thread count above the allocation | Raise `--mem` by about 50 percent, and confirm the thread variables |
| `Permission denied` or `No space left` | Quota full or wrong folder | Run `quota -s` and write to scratch |

**Stop rule: two repairs, then stop.** Make one repair, rerun the preflight, and read the new log. If it still fails, make a second repair on the new evidence. If it fails a third time, stop and ask the person or the cluster support team, with both logs. Do not keep resubmitting variations, because each attempt waits in the queue.

Then submit the long job with the `--time` you measured plus a margin, not the partition maximum.


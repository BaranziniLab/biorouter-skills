# Dockerfile patterns for research code

Starter files: `assets/python.Dockerfile` (uv, locked) and `assets/r.Dockerfile` (renv, snapshot repository).

## Base image

| Need | Base | Note |
|---|---|---|
| Python packages from wheels | `python:<minor>-slim` | Debian based, small, has `apt` for a few system libraries |
| R | `rocker/r-ver:<R version>` | version-locked R on Ubuntu; the packages come from a dated repository snapshot by default (check `getOption("repos")`) |
| Python and conda or bioconda binaries | a Miniforge or pixi base, with the lockfile restored | keep the conda environment in one layer |
| Julia | `julia:<version>` | the manifest installs the packages |
| NVIDIA GPU | `nvidia/cuda:<version>-cudnn-runtime-<ubuntu>` or a framework image | see `gpu-containers.md` |
| A compiled static binary only | `scratch` or a distroless image | no shell: keep a debug variant |

Rules:

- Pin by tag and digest: `FROM python:3.12-slim@sha256:<digest>`. A tag moves; a digest does not. Get the digest with `docker buildx imagetools inspect python:3.12-slim`. Write the tag in a comment beside the digest so a human can see what it was.
- Prefer images from the language's own maintainers or an official organization, and record the publisher in the README. An image from a personal namespace under a mutable tag is an unreviewed dependency.
- Do not use `latest`, or no tag at all.
- Choose the smallest image that has what the lockfile needs. A smaller image has fewer packages to patch.

## Two stages when something compiles

Build in a full stage, copy only the result into a clean runtime stage. The runtime stage has no compiler, no build cache and no package manager caches.

```dockerfile
FROM python:3.12-slim AS builder
# system build tools here
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-install-project
# ...

FROM python:3.12-slim AS runtime
COPY --from=builder /app/.venv /app/.venv
```

Check the runtime stage for missing shared libraries: `ldd` on the compiled modules inside a test container shows what to install with `apt-get`.

## Layer order and cache

- Copy the lockfile and install first, then copy the code. A code edit then reuses the dependency layer.
- One `RUN` for `apt-get update`, `apt-get install --no-install-recommends` and `rm -rf /var/lib/apt/lists/*`, so the cache never becomes a layer.
- List system packages in sorted order, with versions pinned when the analysis depends on them (`libhdf5-dev=1.10.*`).
- Use BuildKit cache mounts for package caches: `RUN --mount=type=cache,target=/root/.cache/uv uv sync --locked`.
- When a cached layer hides a change, rebuild with `docker build --no-cache` once, and find out why the cache key did not change.

## Entry point and signals

- Exec form: `ENTRYPOINT ["python", "-m", "myanalysis"]`. The shell form swallows signals.
- `CMD` holds the default arguments.
- Set `PYTHONUNBUFFERED=1` so logs appear while a job runs.
- Add a `HEALTHCHECK` only for a service. A batch analysis has none.
- Add OCI labels (`org.opencontainers.image.source`, `.version`, `.licenses`) so an image found later says where it came from.

## `.dockerignore`

Without one, `COPY . .` sends the whole folder to the daemon. Exclude at least:

```
.git
.env
.env.*
*.pem
*.key
data/
raw/
results/
.venv/
renv/library/
.pixi/
__pycache__/
*.sif
```

Data are mounted at run time, never copied into an image.

## Secrets at build time

A secret in an `ARG`, an `ENV` or a `COPY`'d file stays in the image history. Use a BuildKit secret mount, which exists only for one `RUN`:

```dockerfile
RUN --mount=type=secret,id=build_token \
    fetch-private-package --token-file /run/secrets/build_token
```

```bash
docker build --secret id=build_token,env=BUILD_TOKEN .
```

(`fetch-private-package` stands for whatever command needs the credential. Pass it as a file path, not as a value on the command line.)

Never put a token in a clone URL (`https://user:token@github.com/...`): it lands in `ps` output and in `.git/config`. Use a credential helper or a mounted secret, and keep the file out of any folder an agent can read.

## Validation

1. `docker build --pull` finishes with no warnings you cannot explain.
2. `docker run --rm <image> --help` (or the project's smoke test) exits 0.
3. `docker run --rm --user 1001:1001 <image> id` shows a non-root user.
4. `docker history --no-trunc <image>` shows no secret and no data.
5. `python3 -I scripts/dockerfile_audit.py Dockerfile` has no FAIL.
6. Rebuild from a clean clone on another machine, or in CI, and compare the package list.

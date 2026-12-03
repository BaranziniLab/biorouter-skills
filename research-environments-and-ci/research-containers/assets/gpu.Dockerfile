# NVIDIA GPU image with PyTorch from the CUDA 12.4 wheel index, built from a lockfile. Written for Biorouter.
# The CUDA version below, the wheel index and the README must name the same CUDA version.
# Digests resolved 2026-12-02; re-resolve with docker buildx imagetools inspect.
# The host driver must support CUDA 12.4; check NVIDIA's compatibility notes and run nvidia-smi.

FROM nvidia/cuda:12.4.1-cudnn-devel-ubuntu22.04@sha256:622e78a1d02c0f90ed900e3985d6c975d8e2dc9ee5e61643aed587dcf9129f42 AS builder

RUN apt-get update \
    && apt-get install -y --no-install-recommends python3 python3-venv python3-pip python3-dev build-essential \
    && rm -rf /var/lib/apt/lists/*
RUN python3 -m venv /opt/venv && /opt/venv/bin/pip install --no-cache-dir uv==0.13.9

WORKDIR /app
# requirements.lock is a hash-pinned export of the project lock. The project's uv settings must
# point torch at the CUDA 12.4 wheel index ([tool.uv.sources] and [[tool.uv.index]]), so the
# lock holds the CUDA 12.4 wheels:
#   uv export --format requirements-txt --locked --no-emit-project > requirements.lock
COPY requirements.lock ./
RUN /opt/venv/bin/uv pip install --python /opt/venv/bin/python --require-hashes --no-deps -r requirements.lock
COPY src/ ./src/

FROM nvidia/cuda:12.4.1-cudnn-runtime-ubuntu22.04@sha256:2fcc4280646484290cc50dce5e65f388dd04352b07cbe89a635703bd1f9aedb6 AS runtime

RUN apt-get update \
    && apt-get install -y --no-install-recommends python3 \
    && rm -rf /var/lib/apt/lists/*
COPY --from=builder /opt/venv /opt/venv
COPY --from=builder /app/src /app/src
ENV PATH="/opt/venv/bin:$PATH" PYTHONPATH=/app/src PYTHONUNBUFFERED=1

RUN groupadd --gid 1001 analysis \
    && useradd --uid 1001 --gid 1001 --no-create-home --shell /usr/sbin/nologin analysis
WORKDIR /work
USER 1001

LABEL org.opencontainers.image.source="https://example.org/replace-with-the-repository-url" \
      org.opencontainers.image.licenses="replace-with-the-licence"

# Run with:  docker run --rm --gpus '"device=0"' --user 1001:1001 --cap-drop ALL <image> ...
ENTRYPOINT ["python3", "-m", "replace_with_your_package"]
CMD ["--help"]

# Python analysis image, built from uv.lock. Written for Biorouter.
# Base resolved 2026-12-02: python:3.12-slim. Re-resolve before use with
#   docker buildx imagetools inspect python:3.12-slim
# and replace the digest. Publisher: the Docker Official Image for Python.

FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS builder

# Build tools only in this stage. Add libraries your wheels need (for example
# libhdf5-dev for h5py built from source) and pin their versions if results depend on them.
RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir uv==0.13.9

WORKDIR /app
COPY pyproject.toml uv.lock ./
# Install exactly what uv.lock records. --locked fails when the lock is stale.
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --no-install-project
COPY src/ ./src/
COPY README.md ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev

FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS runtime

# Runtime libraries only (check with ldd on the compiled modules). Remove this
# block when the wheels are self-contained.
# RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*

COPY --from=builder /app /app
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

RUN groupadd --gid 1001 analysis \
    && useradd --uid 1001 --gid 1001 --no-create-home --shell /usr/sbin/nologin analysis
WORKDIR /work
USER 1001

LABEL org.opencontainers.image.source="https://example.org/replace-with-the-repository-url" \
      org.opencontainers.image.licenses="replace-with-the-licence"

# Inputs are mounted at /work/in (read-only) and results written to /work/out.
ENTRYPOINT ["python", "-m", "replace_with_your_package"]
CMD ["--help"]

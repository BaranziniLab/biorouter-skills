# R analysis image, built from renv.lock. Written for Biorouter.
# Base resolved 2026-12-02: rocker/r-ver:4.4.3. Re-resolve before use with
#   docker buildx imagetools inspect rocker/r-ver:4.4.3
# Use the R version recorded in renv.lock.

FROM rocker/r-ver:4.4.3@sha256:3dae5d2eeddf74f10e0a81fb6b7ae350295e288000304f438b844b2c1e00fe2c

# System libraries the packages in renv.lock need. Examples:
#   sf, terra: libgdal-dev libgeos-dev libproj-dev
#   xml2: libxml2-dev        curl, httr: libcurl4-openssl-dev libssl-dev
#   ragg, textshaping: libharfbuzz-dev libfribidi-dev libfreetype6-dev
RUN apt-get update \
    && apt-get install -y --no-install-recommends libcurl4-openssl-dev libssl-dev libxml2-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /project

# The package layer: copied first so it is cached until the lockfile changes.
COPY renv.lock renv.lock
COPY renv/activate.R renv/activate.R
COPY renv/settings.json renv/settings.json
COPY .Rprofile .Rprofile
ENV RENV_PATHS_LIBRARY=/opt/renv/library
# .Rprofile loads renv/activate.R, which installs the renv version the lockfile names;
# the packages come from the repository URLs recorded in renv.lock (a dated snapshot).
RUN R -q -e 'renv::restore(prompt = FALSE)'

COPY R/ R/
COPY analysis/ analysis/

RUN groupadd --gid 1001 analysis \
    && useradd --uid 1001 --gid 1001 --no-create-home --shell /usr/sbin/nologin analysis \
    && chown -R 1001:1001 /opt/renv
USER 1001

LABEL org.opencontainers.image.source="https://example.org/replace-with-the-repository-url" \
      org.opencontainers.image.licenses="replace-with-the-licence"

ENTRYPOINT ["Rscript"]
CMD ["analysis/run.R"]

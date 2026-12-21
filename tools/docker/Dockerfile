# Reference-platform driver environment: individual Conda recipes are created
# by tools/batch_reproduce.py, not baked into this image.
FROM quay.io/condaforge/miniforge3:latest
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential zlib1g-dev ca-certificates curl unzip zstd \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /work

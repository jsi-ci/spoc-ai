#!/usr/bin/env bash
# Run the pinned Linux x86-64 batch recipes from macOS/Linux.
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
if ! command -v docker >/dev/null || ! docker info >/dev/null 2>&1; then
    echo "Install and start Docker Desktop (or Docker Engine on Linux) before running this script." >&2
    exit 1
fi
if [[ $# -eq 0 ]]; then
    # Only problems with pinned Linux-only evaluator recipes.
    set -- --mode verify --challenge 08 12 --problem tiny dro halo trajectory-matching
fi
image=spoc-ai-repro:linux-amd64
docker build --platform linux/amd64 --tag "$image" "$root/tools/docker"
image_id="$(docker image inspect --format '{{.Id}}' "$image")"
host="$(uname -s) $(uname -m)"
echo "Linux x86-64 image: $image_id; host: $host"
echo "The repository at $root is the only host directory mounted."
# Preserve stable container paths for Conda environments and batch reports;
# reuse the same repository and prefix on each invocation.
tty=(-i)
if [[ -t 0 && -t 1 ]]; then tty=(-it); fi
docker run --rm "${tty[@]}" --platform linux/amd64 \
    --mount "type=bind,source=$root,target=/work" --workdir /work \
    --env "SPOC_AI_CONTAINER_IMAGE=$image_id" \
    --env "SPOC_AI_CONTAINER_HOST=$host" \
    "$image" bash -c 'set -e; test "$(uname -m)" = x86_64; exec python tools/batch_reproduce.py "$@"' batch "$@"

#!/bin/sh
# Build all C components (requires gcc). Python side needs: numpy, numba, scipy (pip install numpy numba scipy matplotlib)
set -e
cd "$(dirname "$0")/src"
for p in sim opt3 postopt endgame; do gcc -O3 -march=native -o $p $p.c -lm; done
echo built: sim opt3 postopt endgame

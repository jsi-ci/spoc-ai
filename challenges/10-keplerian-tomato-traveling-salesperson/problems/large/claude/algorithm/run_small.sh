#!/bin/sh
# about 12 minutes on 2 cores
set -e; cd "$(dirname "$0")"; mkdir -p work logs solutions
python src/build_small.py
python src/solve_small.py

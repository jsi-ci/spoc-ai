#!/bin/sh
set -eu
cd "$(dirname "$0")"
TMPDIR="$PWD" g++ -std=c++17 -march=native -O3 polish.cpp -o polish.tmp
mv polish.tmp polish

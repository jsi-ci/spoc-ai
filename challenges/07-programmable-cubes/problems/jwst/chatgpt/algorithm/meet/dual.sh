#!/bin/sh
set -eu
cd "$(dirname "$0")"
TMPDIR="$PWD" g++ -std=c++17 -O3 -march=native dual.cpp -o dual.new
mv dual.new dual

#!/bin/sh
set -eu
cd "$(dirname "$0")"
TMPDIR="$PWD" g++ -std=c++17 -O3 -march=native core.cpp -o engine.new
mv engine.new engine

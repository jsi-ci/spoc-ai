#!/bin/sh
# Full pipeline used for the reported results (time budgets as used in the actual runs).
#   1) official data -> plain-text problem files   2) optimisation campaigns (opt3)
#   3) post-optimisation + end-game continuation    4) official verification (finalize.py)
# The official evaluation code (github.com/esa/SpOC3, "Challenge 3 Programmable Cubes") must be copied to ./official
set -e
cd "$(dirname "$0")"
mkdir -p data logs solutions
python3 src/export_data.py official data
T0=$(date +%s)
# ISS: restarts + LNS (two campaigns in the original run: 1260 s with an earlier build, then opt3)
src/opt3 data/ISS.txt 6000 2400 102 logs/ISS_raw.csv solutions/ISS_best.txt $T0 0.85 none 80 0.5 1
# JWST
src/opt3 data/JWST.txt 30000 3000 302 logs/JWST_raw.csv solutions/JWST_best.txt $T0 0.5 none 400 0.5 0
# Enterprise: one constructive run, then post-optimisation and end-game continuation (hole migration)
src/opt3 data/Enterprise.txt 100000 900 201 logs/Enterprise_raw.csv solutions/Enterprise_best.txt $T0 0.5 none 600 0 0
src/postopt data/Enterprise.txt solutions/Enterprise_best.txt solutions/Enterprise_post.txt 100000
src/endgame data/Enterprise.txt solutions/Enterprise_post.txt 100000 1 400 solutions/Enterprise_final.txt
python3 src/finalize.py

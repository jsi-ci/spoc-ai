#!/bin/bash
# Fetches ESA's evaluator, maps and coordinates from the official repository (identical to the files on optimize.esa.int).
set -e
cd "$(dirname "$0")"
[ -f data/spoc2/morphing/Maps/Map1.jpg ] && [ -f official/morphing_udp_official.py ] && exit 0
tmp=$(mktemp -d); git clone --depth 1 https://github.com/esa/SpOC2 "$tmp/r"; D="$tmp/r/Morphing Rovers"
mkdir -p data/spoc2/morphing/Maps official logs
cp "$D/data/coordinates.txt" "$D/data/example_rover.npy" data/spoc2/morphing/
for i in 1 6; do cp "$D/data/Maps/Map$i.jpg" data/spoc2/morphing/Maps/Map$i.jpg; done
for i in 2 3 4 5; do cp "$D/data/Maps/Map$i.jpg" data/spoc2/morphing/Maps/Map$i.JPG; done   # names the evaluator expects
cp "$D/morphing_udp.py" official/morphing_udp_official.py
rm -rf "$tmp"

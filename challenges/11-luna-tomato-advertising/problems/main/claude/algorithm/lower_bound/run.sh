#!/bin/sh
# Can K spacecraft reach <= LIMIT mismatched samples?   sh run.sh <official folder> [K=27] [LIMIT=140] [seconds=7200]
set -e
OFF=$(cd "$1" && pwd); K=${2:-27}; LIM=${3:-140}; SEC=${4:-7200}; cd "$(dirname "$0")"
python3 export_instance.py "$OFF"
g++ -O3 dump.cpp -o dump; g++ -O3 pool.cpp -o pool; gcc -O3 -ffast-math -shared -fPIC sep.c -o libsep.so
./dump 10; python3 lp.py "$K"; python3 bnb.py "$K" "$LIM" "$SEC" "k${K}_u${LIM}"

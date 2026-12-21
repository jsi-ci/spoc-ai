#!/bin/sh
# tables about 30 minutes on 2 cores, then as long as you like (minutes are arguments)
set -e; cd "$(dirname "$0")"; mkdir -p work logs solutions
python src/build_medium.py
PPLUS=0.95 python src/solve_medium.py 1 ${1:-30} 300000 &
PPLUS=0.95 python src/solve_medium.py 2 ${1:-30} 300000 &
wait
python src/lns_medium.py 1 ${2:-10}

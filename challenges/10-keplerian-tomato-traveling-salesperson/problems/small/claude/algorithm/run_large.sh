#!/bin/sh
# several hours on 2 cores, about 8 GB RAM.  Same programs and order as the run that produced large/solution.json;
# the searches are randomised and time-limited, so a rerun gives a similar but not an identical tour.
set -e; cd "$(dirname "$0")"; mkdir -p work logs solutions; B="python src/build_large.py"
$B L0   r L-9:45 L-9:45 0.002 0.16 0 11 11 17
$B H0   r H-9:2.5 H-9:2.5 0.0125 1.0 2 50 11 25
$B H0c  r H-9:2.5 H2.5:13 0.0125 1.6 2 50 10.2 40
$B c1b  r H2.4:88 H2.4:88 0.0125 4.5 20 140 10.2
$B x0   x L-9:45 H-9:2.5 0.01 0.8 2.5 9 11
$B H90c r H77:87.6 H87.6:92.4 0.0125 1.6 80 150 10.2 45
$B H90  r H87.6:92.4 H87.6:92.4 0.0125 1.0 90 160 11 25
python src/large_stage_a.py 1 9
$B c2b  r H92.4:177.6 H92.4:177.6 0.0125 4.5 118 245 10.2
$B H90d r H87.6:92.4 H92.4:103 0.0125 1.6 100 170 10.2 45
$B H90x r H77:87.6 H92.4:103 0.0125 2.5 95 160 10.2
$B H180c r H167:177.6 H177.6:190 0.0125 1.6 185 265 10.2 45
$B H180 r H177.6:190 H177.6:190 0.0125 1.0 192 268 11 25
$B x90  x L45:135 H78:102 0.02 0.8 104 150 15
$B L90  r L45:135 L45:135 0.0025 0.16 104 148 11 17
$B L180 r L135:190 L135:190 0.0025 0.16 222 268 11 17
ONEWAY=1 $B x180 x H177.6:190 L135:190 0.02 0.8 218 262 11
$B xc1  x H2.4:92.4 H2.4:88 0.025 1.4 8 135 16
$B xc2  x H87.6:190 H92.4:177.6 0.025 1.4 100 262 16
python src/pack_large.py
python src/large_stage_b.py 1 5 work/stA_1.npy 0
python src/large_stage_c.py 1 9 work/stB_1.npy 0.5
python src/solve_large.py 1 ${1:-20} work/stC_1.npy &
python src/solve_large.py 2 ${1:-20} work/stC_1.npy &
wait
python src/chain2_large.py 1 20 work/large_best_1.npy 0.35 &
python src/chain2_large.py 2 20 work/large_best_2.npy 0.35 &
wait
python src/solve_large.py 11 ${1:-20} work/chain_best_1.npy

#!/bin/bash
# Re-runs the winning chain of stages, in the order that produced the delivered chromosome.
# Needs: Linux x86-64 with AVX2 or better, g++ (OpenMP), Python 3.11, about 8 GB RAM. About 3.5 hours on 2 cores.
# Timed, multi-threaded stages are not bit-reproducible: expect a similar, not identical, score.
set -e
# QUICK=1 ./reproduce.sh runs every stage for seconds only, to check the installation (the score will be poor).
if [ -n "$QUICK" ]; then A=1; B=2; T1=40; T2=20; T4=40; TP=15; else A=40; B=5; T1=480; T2=420; T4=2700; TP=0; fi
t(){ [ "$TP" != 0 ] && echo $TP || echo $1; }
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1
bash get_data.sh
mkdir -p data logs
bash src/build.sh
python prep_maps.py                                                        # blurred maps -> data/maps.bin
python src/masks.py 1 $A $B 12                                              # 4 masks + routes, no cooldown
python src/masks2.py data/masks_seed1.npz A $([ -n "$QUICK" ] && echo 2 || echo 8) 0.02                         # cooldown-aware planner
python src/dagger.py data/masks2_A.npz d1 $T1                              # first network (Adam)
python src/run_s2.py $T2                                                   # SOAP optimiser + replay
python src/masks3.py $B data/masks2_A.npz                                   # mask refinement ("ref" family)
python src/masks4.py $B data/masks3_ref.npz                                 # masks on exact beam-search routes
python src/run_s4.py data/best_s2_0.006.npz s4 $T4 5e-3 data/masks4_masks3_ref.npz  # tube-DP expert
python src/polish.py data/best_s4.npz pol1 $(t 420) 1                           # first polish (also tunes masks)
python src/run_s5.py data/best_pol1.npz s6 $T4 3.5e-3 1 0 9 .06           # second cycle + weight averaging
python src/polish2.py data/best_s6.npz x fin1 $(t 600) 7 0                      # greedy polish
python src/polish2.py data/best_fin1.npz x fin2 $(t 1500) 11 2.5e-4             # annealed polish
python src/polish2.py data/best_fin2.npz x fin3 $(t 480) 23 2e-4             # collects near-best candidates
python src/official_rank.py data/FINAL.npz data/best_fin2.npz data/cand_fin3.npz     # ESA evaluator decides
python src/verify.py data/FINAL.npz                                    # ESA's unmodified evaluator

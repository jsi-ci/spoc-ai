# Small search and cross-checks

Run from the project root after building the main kernel. The primary solver is in `sm_dp.py`. It enumerates feasible suffixes in an approximate inclination graph, then propagates the earliest arrival per unvisited set, endpoint and exception allowance. Waiting makes earlier arrivals dominant for an exact time oracle. The orbital search samples continuous windows and can miss them, so the result carries no proof of optimality.

In the search graph, each low-altitude triplet needs two changes of altitude unless used at a mission endpoint. Three such triplets and five exceptions require at least one low endpoint. Two low endpoints permit an additional fast burn on either shell. The DP tests all internal triplet permutations and both kinds of endpoints. It checks degree deficits and connectivity before doing expensive transfer calculations.

## Main runs

The Small CSV uses a shared optimization clock. These ranges refer to the recorded run. Each row represents a whole mission considered by the official evaluator. The search also compares partial paths, isolated Lambert legs and constraint residuals. These have no mission score.

| Evaluation numbers | Command from project root |
| --- | --- |
| 1–76 | `python sm_dp.py --level 1 --cutoff 122 --ordinary .18 --cross .56` |
| 77–82 | `python sm_dp.py --level 2 --cutoff 113` |
| 83–86 | `python sm_dp.py --level 0 --cutoff 116 --ordinary .19 --jump 1.3 --cross .53` |
| 87–92 | `python -m small_experiments.direct` |
| 93–98 | `python -m small_experiments.long_wait` |
| 99 | `python sm_polish.py --evaluation 82` |
| 100–103 | `python sm_dp.py --level 3 --cutoff 111.75601` |

The first two runs used earlier versions of the transfer kernel and a stricter component test that excluded an isolated singleton after the first connected component. Re-running the current code may produce a different number or order of rows. The direct and long-wait experiments originally shared the level 1 label. The scripts now use distinct labels. To repeat the last two-leg refinement alone, point `--source` to the supplied Small CSV and use `--evaluation 82`. It uses ESA's transfer cost, brackets the active burn limit at 99.9999998 m/s, optimizes the penultimate departure, and tests the updated mission with the official fitness function.

## Additional checks

Build both optional kernels in the project root with the following commands.

```bash
g++ -std=c++17 -I. -O3 -march=native -fPIC -shared small_experiments/smdirect.cpp -o small_experiments/smdirect.so
g++ -std=c++17 -I. -O3 -march=native -fPIC -shared small_experiments/smlong.cpp -o small_experiments/smlong.so
```

The direct graph represents each of the 49 tomatoes separately and keeps an explicit count of all five exceptions. The long-wait search scans additional departure delays for regular high-shell legs. Both agreed with the main solver at displayed precision.

`python -m small_experiments.reverse --deadline 101.21 --level 1` runs the DP backward from a target arrival using a time reversal and a half turn about the x-axis. This reached 43 targets before the deadline and produced no complete vector. It does not establish a lower bound.

# Interferometric Mission

SpOC 2024. **Independent local replay passed.**

The interferometric score can be computed without repeated FFTs: count distinct baselines on each grid plane and epoch, then enforce feasibility back in orbital state space.

## Problem specification

### Interferometric Mission — Tiny DRO

Design initial position and velocity offsets for five satellites in a distant retrograde orbit. Increase projected-baseline coverage over observation epochs in the orbital model. Bounded initial states and simulation-dependent satellite/observation validity; score uses worst observation.

- Decision-vector length 30, including padding where applicable.
- 1 objective(s).
- [Official problem and leaderboard](https://optimize.esa.int/challenge/spoc-3-interferometric-mission/p/tiny-observatory-in-dro) · [Official evaluator](https://api.optimize.esa.int/media/problems/spoc-3-interferometric-mission-tiny-observatory-in-dro-1711466574922.py).

### Interferometric Mission — Large DRO

Same interferometric design task using forty satellites in a distant retrograde orbit. Bounded initial states and simulation-dependent satellite/observation validity; score uses worst observation.

- Decision-vector length 240, including padding where applicable.
- 1 objective(s).
- [Official problem and leaderboard](https://optimize.esa.int/challenge/spoc-3-interferometric-mission/p/large-observatory-in-dro) · [Official evaluator](https://api.optimize.esa.int/media/problems/spoc-3-interferometric-mission-large-observatory-in-dro-1711466585914.py).

### Interferometric Mission — Large HALO

Same interferometric design task using forty satellites in a halo orbit. Bounded initial states and simulation-dependent satellite/observation validity; score uses worst observation.

- Decision-vector length 240, including padding where applicable.
- 1 objective(s).
- [Official problem and leaderboard](https://optimize.esa.int/challenge/spoc-3-interferometric-mission/p/large-observatory-in-halo) · [Official evaluator](https://api.optimize.esa.int/media/problems/spoc-3-interferometric-mission-large-observatory-in-halo-1711466594360.py).

## Outcomes (18 December 2026)

| Problem | Local | Public best | Estimated rank |
|---|---:|---:|---|
| Interferometric Mission — Tiny DRO | −0.14285714285714285 | −0.14285714285714285 | Tied best score; likely 8th by tie order |
| Interferometric Mission — Large DRO | −1.9851279000594886 | −1.9232599643069601 | 1st |
| Interferometric Mission — Large HALO | −1.7209994051160025 | −1.5960737656157051 | 1st |

## Approach and refinements

- **Tiny DRO.** Sample six well-conditioned linear position coordinates and reject states outside the grid. Five satellites attain the maximum ten unordered pairs per plane on the seventh trial; this certifies optimality under the official evaluator.
- **Large DRO.** Represent each satellite by nine cell indices. Linear interval feasibility establishes whether a triple of projected positions can be realized. Annealing and weighted marginal baseline gains improve the worst observation.
- **Large HALO.** Allow some satellites to leave the last grid to relax the geometry. Solve the first two observation positions, precompute compatible cells and use local repair. Best visibility is 40, 40 and 37.
- **Robust state reconstruction.** Use linear programming to maximize the distance from cell boundaries. Every logged discrete formation reportedly received the same score from the original evaluator.

The written specification says maximum, but the downloadable evaluator negates the minimum epoch score. The search follows the latter, including the precise grid and scaling conventions.

## Convergence and verification

### Interferometric Mission — Tiny DRO

![Search history or final frontier](../../charts/tiny-observatory-in-dro.png)

Official tiny scores.

Best shown at evaluation 7, log elapsed 0.006s. First occurrence in the plotted stream.

| Mark | Evaluation | Log elapsed | Score | Logged stage |
|---|---:|---:|---:|---|
| 1 | 1 | 0.001s | -0.124716553288 | sample |
| 2 | 4 | 0.004s | -0.133786848073 | sample |
| 3 | 7 | 0.006s | -0.142857142857 | sample |

Source log: `08 Interferometric Mission/logs/tiny.csv`. **1 vector · official replay -0.142857142857.**   [Detailed replay](../../replay/tiny-observatory-in-dro.json).

### Interferometric Mission — Large DRO

![Search history or final frontier](../../charts/large-observatory-in-dro.png)

Search chronology with archived ESA replay score for each formation. Search used exact discrete baseline counts.

Best shown at evaluation 192,232, log elapsed 4m 45.49s. First occurrence in the plotted stream.

| Mark | Evaluation | Log elapsed | Score | Logged stage |
|---|---:|---:|---:|---|
| 1 | 1 | 0.000s | -1.32361689471 | dro_1 |
| 2 | 2 | 0.002s | -1.37953599048 | dro_1 |
| 3 | 4 | 0.004s | -1.46519928614 | dro_1 |
| 4 | 14 | 0.014s | -1.65556216538 | dro_1 |
| 5 | 192,232 | 4m 45.49s | -1.98512790006 | dro_19 |

Source log: `08 Interferometric Mission/logs/dro.csv`. **1 vector · official replay -1.98512790006.**   [Detailed replay](../../replay/large-observatory-in-dro.json).

### Interferometric Mission — Large HALO

![Search history or final frontier](../../charts/large-observatory-in-halo.png)

Search chronology with archived ESA replay score for each formation. Search used exact discrete baseline counts.

Best shown at evaluation 172,780, log elapsed 4m 19.63s. First occurrence in the plotted stream.

| Mark | Evaluation | Log elapsed | Score | Logged stage |
|---|---:|---:|---:|---|
| 1 | 1 | 0.000s | -0.957168352171 | halo_3 |
| 2 | 2 | 0.002s | -1.00951814396 | halo_3 |
| 3 | 16 | 0.033s | -1.21058893516 | halo_1 |
| 4 | 50,305 | 1m 36.71s | -1.62938726948 | halo_19 |
| 5 | 172,780 | 4m 19.63s | -1.72099940512 | halo_37 |

Source log: `08 Interferometric Mission/logs/halo.csv`. **1 vector · official replay -1.72099940512.**   [Detailed replay](../../replay/large-observatory-in-halo.json).

## Timing

Research/setup 148.389 s, implementation 407.798 s and optimization/search 106.159 s. Latest recorded milestone 662.346 s; original search ended. 95.624 s official replay; 63.297 s clean reproduction (separate, partly overlapping work).

## Files

[Full external archive](https://drive.google.com/file/d/12DUe6uD7TsGpXMg8Maf4xD0586TQoOT6/view?usp=sharing) (original optimizer, final vectors, method report and available histories). Original report: `results-chatgpt/08 Interferometric Mission/Interferometric-Mission.md`. [Independent audit](../../verification.md). Public ranks are estimates, and no vectors were submitted.

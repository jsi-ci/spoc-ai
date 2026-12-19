# Programmable Cubes

SpOC 2024. **Independent local replay passed.**

Bidirectional assembly searches turn a single long, difficult construction sequence into two matching partial layouts, followed by path shortening.

## Problem specification

### Programmable Cubes — ISS

Assemble a target spacecraft by moving programmable cubes using a specified set of legal pivot commands. The simulator scores matching the target and economy of commands. Discrete command legality, state evolution, command limits and stop marker.

- Decision-vector length 12,001, including padding where applicable.
- 1 objective(s).
- [Official problem and leaderboard](https://optimize.esa.int/challenge/spoc-3-programmable-cubes/p/iss) · [Official evaluator](https://api.optimize.esa.int/media/problems/spoc-3-programmable-cubes-iss-1737044022682.py).

### Programmable Cubes — JWST

Same cube assembly task, with the JWST target configuration. Discrete command legality, state evolution, command limits and stop marker.

- Decision-vector length 60,001, including padding where applicable.
- 1 objective(s).
- [Official problem and leaderboard](https://optimize.esa.int/challenge/spoc-3-programmable-cubes/p/jwst) · [Official evaluator](https://api.optimize.esa.int/media/problems/spoc-3-programmable-cubes-jwst-1737044036375.py).

### Programmable Cubes — Enterprise

Same cube assembly task, with the Enterprise target configuration. Discrete command legality, state evolution, command limits and stop marker.

- Decision-vector length 200,001, including padding where applicable.
- 1 objective(s).
- [Official problem and leaderboard](https://optimize.esa.int/challenge/spoc-3-programmable-cubes/p/enterprise) · [Official evaluator](https://api.optimize.esa.int/media/problems/spoc-3-programmable-cubes-enterprise-1737043826459.py).

## Outcomes (18 December 2026)

| Problem | Local | Public best | Estimated rank |
|---|---:|---:|---|
| Programmable Cubes — ISS | −0.992452087008; 148/148 cubes | −0.991190476190 | 1st of 8 |
| Programmable Cubes — JWST | −0.990902740741; 643/643 cubes | −0.981553044444 | 1st of 8 |
| Programmable Cubes — Enterprise | −0.994376338028; 1,472/1,472 cubes | −0.986096338028 | 1st of 8 |

## Approach and refinements

- **ISS bidirectional beam.** Search forward from the initial layout and backward from the target. Minimum-cost matching by cube type ranks layouts, and graph connectivity checks reject illegal removals.
- **JWST and Enterprise.** For larger structures, find positions reachable from both sides with BFS. Matching prices, obstruction penalties and local obstacle relocation make it easier for the two layouts to meet by type.
- **Shorten legal paths.** Freeze the other commands to create a time-dependent surface, then use dynamic programming to replace one cube's trajectory, including equal-type destination swaps. Alternate time direction and window size to unlock further shortcuts.

The final layouts have complete typed matches (148, 643 and 1,472 cubes) using 347, 1,910 and 3,906 commands respectively. The original report records a corrected search-bound assertion and all 6,163 commands checked independently.

## Convergence and verification

### Programmable Cubes — ISS

![Search history or final frontier](../../charts/iss.png)

Complete command vectors, including partial matches and replays. Archived report states all search scores were independently scored by the original evaluator.

Best shown at evaluation 7,522, log elapsed 6m 0.63s. First occurrence in the plotted stream.

| Mark | Evaluation | Log elapsed | Score | Logged stage |
|---|---:|---:|---:|---|
| 1 | 1 | 1.325s | -0.234136390359 | iss_search/a.csv |
| 2 | 3 | 3.894s | -0.281407407407 | iss_search/a.csv |
| 3 | 7 | 9.546s | -0.988558495003 | iss_search/a.csv |
| 4 | 80 | 1m 43.09s | -0.990711934156 | iss_search/c.csv |
| 5 | 7,522 | 6m 0.63s | -0.992452087008 | campaign/ISSfinal.csv |

Source log: `07 Programmable Cubes/results/ISS_evaluations.csv`. **1 vector · official replay -0.992452087008.**   [Detailed replay](../../replay/iss.json).

### Programmable Cubes — JWST

![Search history or final frontier](../../charts/jwst.png)

Complete command vectors, including partial matches and replays. Archived report states all search scores were independently scored by the original evaluator.

Best shown at evaluation 240, log elapsed 6m 6.04s. First occurrence in the plotted stream.

| Mark | Evaluation | Log elapsed | Score | Logged stage |
|---|---:|---:|---:|---|
| 1 | 1 | 0.489s | -0.191554377778 | meet/JWST_v1.csv |
| 2 | 2 | 6.897s | -0.442403518519 | reverse/evaluations.csv |
| 3 | 3 | 1m 4.63s | -0.984167911111 | reverse/evaluations.csv |
| 4 | 15 | 2m 6.09s | -0.98644937037 | polish/jwst1.csv |
| 5 | 240 | 6m 6.04s | -0.990902740741 | campaign/JWSTfinal.csv |

Source log: `07 Programmable Cubes/results/JWST_evaluations.csv`. **1 vector · official replay -0.990902740741.**   [Detailed replay](../../replay/jwst.json).

### Programmable Cubes — Enterprise

![Search history or final frontier](../../charts/enterprise.png)

Complete command vectors, including partial matches and replays. Archived report states all search scores were independently scored by the original evaluator.

Best shown at evaluation 176, log elapsed 6m 50.53s. First occurrence in the plotted stream.

| Mark | Evaluation | Log elapsed | Score | Logged stage |
|---|---:|---:|---:|---|
| 1 | 1 | 0.295s | -0.213869921753 | meet/Enterprise_v1.csv |
| 2 | 2 | 18.513s | -0.437535492958 | reverse/evaluations.csv |
| 3 | 3 | 1m 21.99s | -0.989751862285 | reverse/evaluations.csv |
| 4 | 9 | 1m 59.45s | -0.991495399061 | reverse/evaluations.csv |
| 5 | 176 | 6m 50.53s | -0.994376338028 | campaign/Enterprisefinal.csv |

Source log: `07 Programmable Cubes/results/Enterprise_evaluations.csv`. **1 vector · official replay -0.994376338028.**   [Detailed replay](../../replay/enterprise.json).

## Timing

Research/setup 164.928 s, implementation 95.375 s and optimization/search 439.776 s. Latest recorded milestone 700.079 s; last search evaluation. Subsequent delivery time not recorded.

## Files

[Full external archive](https://drive.google.com/file/d/12DUe6uD7TsGpXMg8Maf4xD0586TQoOT6/view?usp=sharing) (original optimizer, final vectors, method report and available histories). Original report: `results-chatgpt/07 Programmable Cubes/Approach.md`. [Independent audit](../../verification.md). Public ranks are estimates, and no vectors were submitted.

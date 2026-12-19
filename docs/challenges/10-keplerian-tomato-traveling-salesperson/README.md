# Keplerian Tomato Traveling Salesperson

SpOC 2026. **Independent local replay passed.**

The targets cluster in orbital inclination and altitude bands. Time-aware route search exploits secular orbital phase and reserves five exceptional burns for transitions.

## Problem specification

### Keplerian Tomato TSP — Small

Visit moving tomato targets in lunar orbit and minimize the duration of a rendezvous tour. The chromosome specifies route order and transfer timing. 3 equality and 1 inequality residual, plus bounds.

- Decision-vector length 145, including padding where applicable.
- 1 objective(s).
- [Official problem and leaderboard](https://optimize.esa.int/challenge/spoc-4-keplerian-tomato-traveling-salesperson/p/small) · [Official evaluator](https://api.optimize.esa.int/media/problems/spoc-4-keplerian-tomato-traveling-salesperson-small-1782203910047.py).

### Keplerian Tomato TSP — Medium

Same orbital routing task using the medium target instance. 3 equality and 1 inequality residual, plus bounds.

- Decision-vector length 541, including padding where applicable.
- 1 objective(s).
- [Official problem and leaderboard](https://optimize.esa.int/challenge/spoc-4-keplerian-tomato-traveling-salesperson/p/medium) · [Official evaluator](https://api.optimize.esa.int/media/problems/spoc-4-keplerian-tomato-traveling-salesperson-medium-1782203984713.py).

### Keplerian Tomato TSP — Large

Same orbital routing task using the large target instance. 3 equality and 1 inequality residual, plus bounds.

- Decision-vector length 3,151, including padding where applicable.
- 1 objective(s).
- [Official problem and leaderboard](https://optimize.esa.int/challenge/spoc-4-keplerian-tomato-traveling-salesperson/p/large) · [Official evaluator](https://api.optimize.esa.int/media/problems/spoc-4-keplerian-tomato-traveling-salesperson-large-1782204009564.py).

## Outcomes (18 December 2026)

| Problem | Local | Public best | Estimated rank |
|---|---:|---:|---|
| Keplerian Tomato TSP — Small | 111.756014773 days | 101.209 days | 6th–10th |
| Keplerian Tomato TSP — Medium | 146.064118716 days | 146.402 days | 1st |
| Keplerian Tomato TSP — Large | 240.959267982 days | 272.712 days | 1st |

## Approach and refinements

- **Small.** Subset dynamic programming over remaining targets, last target and exception count uses degree and connectivity pruning. Wider launch windows, timing grids and SciPy polishing reach the same displayed score, still behind the public leader.
- **Medium.** The first forward beam missed good exits from dense groups. Backward searches from selected exits and forward reconstruction reduce 152.875 days to 146.064.
- **Large.** Track orbital phase in a rotating frame, join dense groups through sparse bands, and vary phase-sweep group boundaries. The best falls from 313.710 to 240.959 days.
- **Transfer validation.** C++ kernels propagate trajectories and price Lambert arcs; tighten feasible departure/flight windows, then use ESA's PyKEP evaluator, enforcing the stricter published minimum flight times.

All three final vectors use five exceptional burns and satisfy the published local scoring constraints. Discretized searches may miss narrow windows. Small is the sole instance behind the public leader.

## Convergence and verification

### Keplerian Tomato TSP — Small

![Search history or final frontier](../../charts/small.png)

Official evaluator values; running minimum

Best shown at evaluation 99, log elapsed 7m 32.47s. First occurrence in the plotted stream.

| Mark | Evaluation | Log elapsed | Score | Logged stage |
|---|---:|---:|---:|---|
| 1 | 1 | 37.820s | 122.960238511 | subset-dp-1 |
| 2 | 3 | 37.828s | 121.470538712 | subset-dp-1 |
| 3 | 9 | 37.852s | 118.125239152 | subset-dp-1 |
| 4 | 59 | 38.074s | 111.885336398 | subset-dp-1 |
| 5 | 99 | 7m 32.47s | 111.756014773 | small-final-two-burns |

Source log: `10 Keplerian Tomato Traveling Salesperson/results/small.csv`. **1 vector · official replay 111.756014773.**   [Detailed replay](../../replay/small.json).

### Keplerian Tomato TSP — Medium

![Search history or final frontier](../../charts/medium.png)

Official evaluator values; running minimum

Best shown at evaluation 78, log elapsed 12m 0.39s. First occurrence in the plotted stream.

| Mark | Evaluation | Log elapsed | Score | Logged stage |
|---|---:|---:|---:|---|
| 1 | 1 | 2m 28.68s | 179.222361876 | beam-r0f0-w24c50-b4l-1-p1-s1-h1.0n0.0-a0.04 |
| 2 | 31 | 4m 52.73s | 163.28612365 | beam-r0f1-w220c100-b7l0-p1-s1-h1.0n0.0-a0.12 |
| 3 | 37 | 6m 43.20s | 153.342342751 | variable-cuts |
| 4 | 67 | 10m 56.45s | 146.095357858 | forward |
| 5 | 78 | 12m 0.39s | 146.064118716 | retime-3 |

Source log: `10 Keplerian Tomato Traveling Salesperson/results/medium.csv`. **1 vector · official replay 146.064118716.**   [Detailed replay](../../replay/medium.json).

### Keplerian Tomato TSP — Large

![Search history or final frontier](../../charts/large.png)

Official evaluator values; running minimum

Best shown at evaluation 78, log elapsed 12m 1.61s. First occurrence in the plotted stream.

| Mark | Evaluation | Log elapsed | Score | Logged stage |
|---|---:|---:|---:|---|
| 1 | 1 | 2m 29.67s | 313.710086121 | beam-r0f0-w24c50-b4l-1-p1-s1-h1.0n0.0-a0.04 |
| 2 | 5 | 3m 16.34s | 283.941151791 | beam-r1f1-w100c160-b6l0-p1-s1-h1.0n0.0-a0.04 |
| 3 | 21 | 4m 11.99s | 261.783492393 | hybrid-r1f1-w4c110-b10k2l0-p1-s1-h1.3n0.0-a0.04d2-end553 |
| 4 | 29 | 5m 48.45s | 243.402732371 | hybrid-fast-r1f1-w3c165-b12k3l0-p1-s1-h1.4n0.0-a0.12d3-end946 |
| 5 | 78 | 12m 1.61s | 240.959267982 | retime-3 |

Source log: `10 Keplerian Tomato Traveling Salesperson/results/large.csv`. **1 vector · official replay 240.959267982.**   [Detailed replay](../../replay/large.json).

## Timing

Research/setup 96.269 s, implementation 149.661 s and optimization/search 722.130 s. Latest recorded milestone 1,264.287 s; package checkpoint. 296.227 s verification, reruns, and packaging.

## Files

[Full external archive](https://drive.google.com/file/d/12DUe6uD7TsGpXMg8Maf4xD0586TQoOT6/view?usp=sharing) (original optimizer, final vectors, method report and available histories). Original report: `results-chatgpt/10 Keplerian Tomato Traveling Salesperson/Results.md`. [Independent audit](../../verification.md). Public ranks are estimates, and no vectors were submitted.

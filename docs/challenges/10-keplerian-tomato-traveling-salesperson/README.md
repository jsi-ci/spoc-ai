# Keplerian Tomato Traveling Salesperson

ESA Space Optimization Competition 2026. **Independent local replay passed.**

The targets cluster in orbital inclination and altitude bands. Time-aware route search exploits secular orbital phase and reserves five exceptional burns for transitions.

## Problem specification

### Keplerian Tomato Traveling Salesperson — Small

The small Keplerian Tomato Traveling Salesperson instance asks a spacecraft to visit 49 orbiting tomato targets, rather than stationary cities. The cost and feasibility of a transfer depend on where both moving targets are at departure and arrival, so the order of visits cannot be optimized independently of the timeline. Each leg has a departure epoch and a flight duration; a permutation specifies the target order. Three equality residuals enforce a permutation, leg velocity-increment feasibility and chronological consistency, and one inequality limits the number of exceptional burns. The objective is the total mission duration, with ordinary and exceptional velocity-increment limits prescribed by the evaluator.

- **Decision variables:** 145 (49 integer route entries and 96 continuous departure/flight times (145 entries).)
- **Problem type:** Mixed-integer orbital routing
- **Objectives:** 1. Total tour duration (days).
- **Explicit constraints:** 3 equality, 1 inequality. 3 equality and 1 inequality residual, plus bounds.
- [Official problem and leaderboard](https://optimize.esa.int/challenge/spoc-4-keplerian-tomato-traveling-salesperson/p/small) · [Official evaluator](https://api.optimize.esa.int/media/problems/spoc-4-keplerian-tomato-traveling-salesperson-small-1782203910047.py).

### Keplerian Tomato Traveling Salesperson — Medium

The medium Keplerian Tomato Traveling Salesperson instance expands the time-dependent routing problem to 181 moving targets. Transfers still depend on orbital geometry and the timing of the earlier legs, with the same four aggregate residuals for order, velocity increments, chronology and the exceptional-burn budget. The larger route contains orbital groups that are comparatively cheap to traverse internally but difficult to enter and leave at favorable phases. The optimization must schedule the route as a whole, not simply choose the nearest neighbor at each step. The objective is to minimize elapsed tour time while visiting every target once.

- **Decision variables:** 541 (181 integer route entries and 360 continuous departure/flight times (541 entries).)
- **Problem type:** Mixed-integer orbital routing
- **Objectives:** 1. Total tour duration (days).
- **Explicit constraints:** 3 equality, 1 inequality. 3 equality and 1 inequality residual, plus bounds.
- [Official problem and leaderboard](https://optimize.esa.int/challenge/spoc-4-keplerian-tomato-traveling-salesperson/p/medium) · [Official evaluator](https://api.optimize.esa.int/media/problems/spoc-4-keplerian-tomato-traveling-salesperson-medium-1782203984713.py).

### Keplerian Tomato Traveling Salesperson — Large

The largest Keplerian Tomato Traveling Salesperson problem has 1,051 moving targets. The decision vector still contains a permutation and departure/flight times for every leg, but the scale makes unrestricted enumeration of target permutations infeasible. Orbital phase, inclination and altitude determine which transfers can meet the velocity budget and available time windows. The evaluator checks the same three equality and one inequality residuals and reports completion time in days. An effective route must visit densely distributed orbital groups efficiently while reserving the limited exceptional burns for transitions where they most improve the eventual mission duration.

- **Decision variables:** 3,151 (1,051 integer route entries and 2,100 continuous departure/flight times (3,151 entries).)
- **Problem type:** Mixed-integer orbital routing
- **Objectives:** 1. Total tour duration (days).
- **Explicit constraints:** 3 equality, 1 inequality. 3 equality and 1 inequality residual, plus bounds.
- [Official problem and leaderboard](https://optimize.esa.int/challenge/spoc-4-keplerian-tomato-traveling-salesperson/p/large) · [Official evaluator](https://api.optimize.esa.int/media/problems/spoc-4-keplerian-tomato-traveling-salesperson-large-1782204009564.py).

## Outcomes (18 December 2026)

| Problem | Local | Public best | Estimated rank |
|---|---:|---:|---|
| Keplerian Tomato Traveling Salesperson — Small | 111.756014773 days | 101.209 days | 6th–10th |
| Keplerian Tomato Traveling Salesperson — Medium | 146.064118716 days | 146.402 days | 1st |
| Keplerian Tomato Traveling Salesperson — Large | 240.959267982 days | 272.712 days | 1st |

## Approach and refinements

- **Small instance: subset-based routing.** The solver used subset dynamic programming, including a compressed model of grouped targets. The state contains a remaining-block bitmask, the actual last target, and whether the spare exceptional burn remains available. For identical states it retains the earliest arrival; a separate model tests all 49 vertices. Degree-based and connectivity pruning eliminated impossible continuations before expensive transfer calculations. Finer timing grids, wider launch windows and continuous polishing of the final two transfers in SciPy were subsequently explored. These refinements reached the same displayed duration of about 111.756 days, which remains behind the public leader.
- **Medium instance: search for better exits.** A forward beam could reach dense orbital groups quickly but commit too early to unfavorable exit geometries. The optimizer searched backwards in time from selected exit targets, then rebuilt promising orders forwards to check actual transfer timing and constraints. The additional route flexibility reduced the result from approximately 152.875 days to 146.064 days.
- **Large instance: phase-guided sweeps.** The optimizer tracked secular orbital phase in a rotating frame, joined dense groups through the more sparsely populated inclination bands, and varied the boundaries of groups so that nearby targets could be included in the most efficient sweep. This exploited the regular motion of targets instead of treating every position in the permutation as equally interchangeable. Iterative refinement reduced the first 313.710-day result to 240.959 days.
- **Validate and polish the transfers.** Compiled kernels propagated the orbital states and solved Lambert transfer problems over discretized launch windows. Python tightened feasible departure and flight-time boundaries before checking the completed tours with the original PyKEP astrodynamics evaluator. The resulting vectors obey the stricter published minimum flight times and use five exceptional burns each. The discrete timing search may nevertheless miss narrow feasible windows.

All three final vectors use five exceptional burns and satisfy the published local scoring constraints. Discretized searches may miss narrow windows. Small is the sole instance behind the public leader.

### Implementation evidence

The relevant source files below were inspected in the full experiment archive, relative to this challenge’s folder. The original report (Results.md) provides the reported chronology and milestone outcomes. This was a targeted source-code cross-check, not an independent rerun of the original optimization.

- sm_dp.py — subset search and earliest-arrival dominance
- mid.py — alternative medium route construction
- dense.py and hybrid.py — phase-guided sweeps and connector search
- retime.py — timing refinement

## Convergence and verification

### Keplerian Tomato Traveling Salesperson — Small

![Search history or final frontier](../../charts/small.png)

Official evaluator values; running minimum

Best shown at evaluation 99, elapsed search time 7m 32.47s. First occurrence in the plotted stream.

| Mark | Evaluation | Elapsed search time | Score | Logged stage |
|---|---:|---:|---:|---|
| 1 | 1 | 37.820s | 122.960238511 | Subset dynamic programming |
| 2 | 3 | 37.828s | 121.470538712 | Subset dynamic programming |
| 3 | 9 | 37.852s | 118.125239152 | Subset dynamic programming |
| 4 | 59 | 38.074s | 111.885336398 | Subset dynamic programming |
| 5 | 99 | 7m 32.47s | 111.756014773 | small-final-two-burns |

**1 vector · official replay 111.756014773.**   [Detailed replay](../../replay/small.json).

### Keplerian Tomato Traveling Salesperson — Medium

![Search history or final frontier](../../charts/medium.png)

Official evaluator values; running minimum

Best shown at evaluation 78, elapsed search time 12m 0.39s. First occurrence in the plotted stream.

| Mark | Evaluation | Elapsed search time | Score | Logged stage |
|---|---:|---:|---:|---|
| 1 | 1 | 2m 28.68s | 179.222361876 | Beam search |
| 2 | 31 | 4m 52.73s | 163.28612365 | Beam search |
| 3 | 37 | 6m 43.20s | 153.342342751 | variable-cuts |
| 4 | 67 | 10m 56.45s | 146.095357858 | forward |
| 5 | 78 | 12m 0.39s | 146.064118716 | Transfer-time refinement |

**1 vector · official replay 146.064118716.**   [Detailed replay](../../replay/medium.json).

### Keplerian Tomato Traveling Salesperson — Large

![Search history or final frontier](../../charts/large.png)

Official evaluator values; running minimum

Best shown at evaluation 78, elapsed search time 12m 1.61s. First occurrence in the plotted stream.

| Mark | Evaluation | Elapsed search time | Score | Logged stage |
|---|---:|---:|---:|---|
| 1 | 1 | 2m 29.67s | 313.710086121 | Beam search |
| 2 | 5 | 3m 16.34s | 283.941151791 | Beam search |
| 3 | 21 | 4m 11.99s | 261.783492393 | Hybrid phase sweep |
| 4 | 29 | 5m 48.45s | 243.402732371 | Hybrid phase sweep |
| 5 | 78 | 12m 1.61s | 240.959267982 | Transfer-time refinement |

**1 vector · official replay 240.959267982.**   [Detailed replay](../../replay/large.json).

## Timing

Research/setup 96.269 s, implementation 149.661 s and optimization/search 722.130 s. Latest recorded milestone 1,264.287 s; package checkpoint. 296.227 s verification, reruns, and packaging.

## Files

[Full external archive](https://drive.google.com/file/d/12DUe6uD7TsGpXMg8Maf4xD0586TQoOT6/view?usp=sharing) (original optimizer, final vectors, method report and available histories). The complete source report is in the archive. [Independent audit](../../verification.md). Public ranks are estimates, and no vectors were submitted.

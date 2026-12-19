# Interferometric Mission

ESA Space Optimization Competition 2024. **Independent local replay passed.**

Counting distinct projected baselines exposes a discrete coverage problem inside the continuous orbital design.

## Problem specification

### Interferometric Mission — Tiny distant retrograde orbit (DRO)

The tiny interferometric observatory consists of five satellites arranged around a reference trajectory in a distant retrograde orbit (DRO). The design variables are their relative initial positions and velocities. At prescribed observation epochs the orbital model maps these states to positions, and projected pairwise baselines populate a discretized spatial-frequency grid. A richer coverage of distinct baselines improves the imaging configuration; the official score negates the worst observation value across epochs. Coordinate bounds and the orbital/grid scoring model determine feasible and useful designs. With only five satellites, the number of possible unordered baselines imposes a useful combinatorial upper bound.

- **Decision variables:** 30 (30 continuous initial position/velocity offsets (six per satellite).)
- **Problem type:** Continuous constellation design
- **Objectives:** 1. Negative worst-epoch interferometric coverage score.
- **Explicit constraints:** 0 equality, 0 inequality. Bounded initial states and simulation-dependent satellite/observation validity; score uses worst observation. Enforced through bounds, encoding, or fitness; no separately returned residual.
- [Official problem and leaderboard](https://optimize.esa.int/challenge/spoc-3-interferometric-mission/p/tiny-observatory-in-dro) · [Official evaluator](https://api.optimize.esa.int/media/problems/spoc-3-interferometric-mission-tiny-observatory-in-dro-1711466574922.py).

### Interferometric Mission — Large distant retrograde orbit (DRO)

The large distant retrograde orbit observatory scales the same interferometric design task from five to forty satellites. Each satellite contributes six initial-state variables, and its states at multiple epochs are coupled by orbital propagation. The coverage reward depends on pairwise separations projected into discrete grids, so nearby continuous designs can score identically and crossing a cell boundary can produce a discontinuous change. Maximizing the worst epoch rather than a single image prevents a highly concentrated solution that performs well on only one occasion. There are no separately returned residuals beyond the encoding, bounds and evaluator's coverage treatment.

- **Decision variables:** 240 (240 continuous initial position/velocity offsets (six per satellite).)
- **Problem type:** Continuous constellation design
- **Objectives:** 1. Negative worst-epoch interferometric coverage score.
- **Explicit constraints:** 0 equality, 0 inequality. Bounded initial states and simulation-dependent satellite/observation validity; score uses worst observation. Enforced through bounds, encoding, or fitness; no separately returned residual.
- [Official problem and leaderboard](https://optimize.esa.int/challenge/spoc-3-interferometric-mission/p/large-observatory-in-dro) · [Official evaluator](https://api.optimize.esa.int/media/problems/spoc-3-interferometric-mission-large-observatory-in-dro-1711466585914.py).

### Interferometric Mission — Large Halo

The halo-orbit variant has forty satellites and the same baseline-coverage criterion as the large distant retrograde orbit problem. Changing the reference orbit alters how relative initial states map into the projected cells at the observation epochs, which changes the geometric correlations the search must exploit. The goal is to maintain an informative set of baselines at all required observations, with the poorest epoch determining the score. A satellite outside the useful observation grid does not provide the same coverage contribution. The decision remains continuous, but the useful objective landscape is shaped by discrete cell occupancies.

- **Decision variables:** 240 (240 continuous initial position/velocity offsets (six per satellite).)
- **Problem type:** Continuous constellation design
- **Objectives:** 1. Negative worst-epoch interferometric coverage score.
- **Explicit constraints:** 0 equality, 0 inequality. Bounded initial states and simulation-dependent satellite/observation validity; score uses worst observation. Enforced through bounds, encoding, or fitness; no separately returned residual.
- [Official problem and leaderboard](https://optimize.esa.int/challenge/spoc-3-interferometric-mission/p/large-observatory-in-halo) · [Official evaluator](https://api.optimize.esa.int/media/problems/spoc-3-interferometric-mission-large-observatory-in-halo-1711466594360.py).

## Outcomes (18 December 2026)

| Problem | Local | Public best | Estimated rank |
|---|---:|---:|---|
| Interferometric Mission — Tiny distant retrograde orbit (DRO) | −0.14285714285714285 | −0.14285714285714285 | Tied best score; likely 8th by tie order |
| Interferometric Mission — Large distant retrograde orbit (DRO) | −1.9851279000594886 | −1.9232599643069601 | 1st |
| Interferometric Mission — Large Halo | −1.7209994051160025 | −1.5960737656157051 | 1st |

## Approach and refinements

- **Count distinct baselines instead of computing a repeated transform.** The objective can be evaluated by counting distinct nonzero projected pair displacements up to sign, without recomputing a fast Fourier transform (FFT) for every candidate. Each plane with d distinct displacement pairs contributes (2d + 1)/(2g − 1)² for grid width g, including the zero displacement. Since each observation position is related to the initial relative state through the orbital model, the search can operate on grid-cell indices and subsequently check linear feasibility of the underlying continuous states. This representation exposes the discrete structure underlying the continuous problem.
- **Tiny distant retrograde orbit.** For each satellite the search sampled six well-conditioned linear position coordinates and rejected states lying outside the observation grid. For the five-satellite case there are only ten unordered satellite pairs. The seventh trial achieved all ten distinct pair baselines per plane at every observation. Consequently, the result reaches the combinatorial upper bound of that official evaluator.
- **Large distant retrograde orbit.** For forty satellites, the solver represented each satellite by nine cell indices across the observations and used linear interval constraints to check whether the selected projected cells could arise from a single initial state. It then applied simulated annealing to grid choices and used weighted marginal gains from additional distinct baselines to favor improvements in the worst observation. This optimizes the spatial-frequency coverage rather than arbitrary variations in all 240 real coordinates. To propose one move, the compiled kernel holds the other 39 satellites fixed and uses the missing baselines that alternative cells could fill; the acceptance criterion balances the three epoch totals.
- **Large halo orbit and state reconstruction.** The halo geometry was more restrictive, so allowing selected satellites to leave the last grid relaxed the need to fill every observation with every satellite. The search solved initial states from the first two observation positions, precomputed compatible cells for the later observation, and used local repair. Final visibility was 40, 40 and 37 satellites. Linear programming maximized clearance from grid-cell boundaries when reconstructing the continuous states, improving numerical robustness before official scoring.

The written specification says maximum, but the downloadable evaluator negates the minimum epoch score. The search follows the latter, including the precise grid and scaling conventions.

### Implementation evidence

The relevant source files below were inspected in the full experiment archive, relative to this challenge’s folder. The original report (Interferometric-Mission.md) provides the reported chronology and milestone outcomes. This was a targeted source-code cross-check, not an independent rerun of the original optimization.

- tiny.py — random feasible states and exact stopping bound
- problem.py — well-conditioned linear basis and maximum-margin recovery
- facets.py — cell feasibility inequalities
- search.py and kernel.cpp — simulated annealing and baseline counts
- refine.py — local repair

## Convergence and verification

### Interferometric Mission — Tiny distant retrograde orbit (DRO)

![Search history or final frontier](../../charts/tiny-observatory-in-dro.png)

Official tiny scores.

Best shown at evaluation 7, elapsed search time 0.006s. First occurrence in the plotted stream.

| Mark | Evaluation | Elapsed search time | Score | Logged stage |
|---|---:|---:|---:|---|
| 1 | 1 | 0.001s | -0.124716553288 | sample |
| 2 | 4 | 0.004s | -0.133786848073 | sample |
| 3 | 7 | 0.006s | -0.142857142857 | sample |

**1 vector · official replay -0.142857142857.**   [Detailed replay](../../replay/tiny-observatory-in-dro.json).

### Interferometric Mission — Large distant retrograde orbit (DRO)

![Search history or final frontier](../../charts/large-observatory-in-dro.png)

Search chronology with archived ESA replay score for each formation. Search used exact discrete baseline counts.

Best shown at evaluation 192,232, elapsed search time 4m 45.49s. First occurrence in the plotted stream.

| Mark | Evaluation | Elapsed search time | Score | Logged stage |
|---|---:|---:|---:|---|
| 1 | 1 | 0.000s | -1.32361689471 | Distant retrograde orbit search 1 |
| 2 | 2 | 0.002s | -1.37953599048 | Distant retrograde orbit search 1 |
| 3 | 4 | 0.004s | -1.46519928614 | Distant retrograde orbit search 1 |
| 4 | 14 | 0.014s | -1.65556216538 | Distant retrograde orbit search 1 |
| 5 | 192,232 | 4m 45.49s | -1.98512790006 | Distant retrograde orbit search 19 |

**1 vector · official replay -1.98512790006.**   [Detailed replay](../../replay/large-observatory-in-dro.json).

### Interferometric Mission — Large Halo

![Search history or final frontier](../../charts/large-observatory-in-halo.png)

Search chronology with archived ESA replay score for each formation. Search used exact discrete baseline counts.

Best shown at evaluation 172,780, elapsed search time 4m 19.63s. First occurrence in the plotted stream.

| Mark | Evaluation | Elapsed search time | Score | Logged stage |
|---|---:|---:|---:|---|
| 1 | 1 | 0.000s | -0.957168352171 | Halo-orbit search 3 |
| 2 | 2 | 0.002s | -1.00951814396 | Halo-orbit search 3 |
| 3 | 16 | 0.033s | -1.21058893516 | Halo-orbit search 1 |
| 4 | 50,305 | 1m 36.71s | -1.62938726948 | Halo-orbit search 19 |
| 5 | 172,780 | 4m 19.63s | -1.72099940512 | Halo-orbit search 37 |

**1 vector · official replay -1.72099940512.**   [Detailed replay](../../replay/large-observatory-in-halo.json).

## Timing

Research/setup 148.389 s, implementation 407.798 s and optimization/search 106.159 s. Latest recorded milestone 662.346 s; original search ended. 95.624 s official replay; 63.297 s clean reproduction (separate, partly overlapping work).

## Files

[Full external archive](https://drive.google.com/file/d/12DUe6uD7TsGpXMg8Maf4xD0586TQoOT6/view?usp=sharing) (original optimizer, final vectors, method report and available histories). The complete source report is in the archive. [Independent audit](../../verification.md). Public ranks are estimates, and no vectors were submitted.

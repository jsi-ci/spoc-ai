# Torso Decompositions

ESA Space Optimization Competition 2024. **Independent local replay passed.**

Exploit graph separators and clique structure to find elimination orders, then select at most twenty threshold/width trade-offs.

## Problem specification

### Torso Decompositions — Small

Torso Decompositions asks for a vertex elimination order together with a cutoff. Each removed vertex makes its remaining neighbors adjacent, producing fill edges that alter future elimination degrees. The cutoff divides the order into an initial elimination phase and a remaining torso. The evaluator uses the maximum elimination degree after the cutoff as the first objective and the number of initially eliminated vertices as the second. Minimizing both makes narrow but large remaining structures desirable and produces a trade-off front. The small graph contains attached square-grid structures that offer a useful opportunity for structural reasoning. The scorer penalizes invalid permutations and excessive elimination degree without returning separate residuals.

- **Decision variables:** 1,358 (1,358 integers: a permutation of 1,357 vertices and one cutoff.)
- **Problem type:** Discrete graph decomposition
- **Objectives:** 2. Maximum elimination degree after cutoff and cutoff index, both minimized.
- **Explicit constraints:** 0 equality, 0 inequality. Permutation validity, integer cutoff bounds, and a maximum elimination degree check. Set limit 20. Enforced through bounds, encoding, or fitness; no separately returned residual.
- **Maximum set size:** 20.
- [Official problem and leaderboard](https://optimize.esa.int/challenge/spoc-3-torso-decompositions/p/small-graph) · [Official evaluator](https://api.optimize.esa.int/media/problems/spoc-3-torso-decompositions-small-graph-1711380312223.py).

### Torso Decompositions — Medium

The medium graph retains the same elimination-and-cutoff objective pair, but its dense 370-vertex region is connected to the rest through a small interface. This makes the initial elimination order consequential: fill introduced by a poor sequence can connect many vertices and increase the subsequent width. A good decomposition balances the number of vertices removed before the cutoff against the maximum degree later in the elimination. The legal encoding is a full vertex permutation and a cutoff. Width above the evaluator's prescribed cap receives a penalty. A submission is evaluated as a set of up to twenty nondominated orders.

- **Decision variables:** 1,400 (1,400 integers: a permutation of 1,399 vertices and one cutoff.)
- **Problem type:** Discrete graph decomposition
- **Objectives:** 2. Maximum elimination degree after cutoff and cutoff index, both minimized.
- **Explicit constraints:** 0 equality, 0 inequality. Permutation validity, integer cutoff bounds, and a maximum elimination degree check. Set limit 20. Enforced through bounds, encoding, or fitness; no separately returned residual.
- **Maximum set size:** 20.
- [Official problem and leaderboard](https://optimize.esa.int/challenge/spoc-3-torso-decompositions/p/medium-graph) · [Official evaluator](https://api.optimize.esa.int/media/problems/spoc-3-torso-decompositions-medium-graph-1711380328535.py).

### Torso Decompositions — Large

The largest torso instance combines several substantial clique structures and other vertices, which leads to a different trade-off between removing vertices early and controlling fill in the remaining graph. A clique is already fully connected, so eliminating its vertices is costly in degree unless neighboring structure can be dealt with strategically. The search must produce an order and cutoff maximizing the size of the useful remaining torso while reducing its elimination width, subject to the evaluator's penalty for degrees beyond its cap. The leaderboard aggregates a set of up to twenty feasible objective pairs by hypervolume.

- **Decision variables:** 2,427 (2,427 integers: a permutation of 2,426 vertices and one cutoff.)
- **Problem type:** Discrete graph decomposition
- **Objectives:** 2. Maximum elimination degree after cutoff and cutoff index, both minimized.
- **Explicit constraints:** 0 equality, 0 inequality. Permutation validity, integer cutoff bounds, and a maximum elimination degree check. Set limit 20. Enforced through bounds, encoding, or fitness; no separately returned residual.
- **Maximum set size:** 20.
- [Official problem and leaderboard](https://optimize.esa.int/challenge/spoc-3-torso-decompositions/p/large-graph) · [Official evaluator](https://api.optimize.esa.int/media/problems/spoc-3-torso-decompositions-large-graph-1711380341869.py).

## Outcomes (18 December 2026)

| Problem | Local | Public best | Estimated rank |
|---|---:|---:|---|
| Torso Decompositions — Small | −1,829,923; 16 vectors | −1,829,919 | 1st of 15 |
| Torso Decompositions — Medium | −1,755,492; 20 vectors | −1,745,122 | 1st of 11 |
| Torso Decompositions — Large | −5,503,437; 20 vectors | −5,493,062 | 1st of 12 |

## Approach and refinements

- **Small graph: exploit the attached grids.** The optimizer examined the structure of the eight attached square grids. A sweep over target widths retained suitable corners or triangles where the degree bound permitted and used local chordal elimination orders that exploited each grid's connections. This produced a sequence of trade-offs, including a one-vertex torso at width zero. Rather than sampling arbitrary vertex permutations, the search constructed elimination orders informed by the graph's repeated structure.
- **Medium graph: separate the dense region.** The dense 370-vertex region and remaining 1,029 vertices are joined around eight interface vertices. The algorithm compressed groups of vertices with identical closed neighborhoods, annealed weighted elimination orders and searched for small boundaries. Allowing interface vertices to move once the dense region was eliminated avoided excessively rigid orders and reduced the full-graph width from 274 to 220.
- **Large graph: handle the cliques explicitly.** The largest instance contains cliques with 300, 400 and 500 vertices. The search assigned costs to external neighbors, used dynamic programming to examine clique-related choices and considered separators obtained by minimum cuts. For intermediate widths, removing a clique together with some low-degree neighboring vertices could prevent unnecessary fill. Structural choices produced promising vertex orders whose full elimination widths were then simulated.
- **Select the final trade-offs.** A bitset-based fill simulation cheaply evaluated a vertex order at different cutoffs by recording its elimination degrees. The search retained nondominated width/cutoff pairs; the cap of twenty solutions meant the full nondominated archive was not necessarily the best submission. A dynamic program selected the hypervolume-maximizing subset from that finite archive. The selection is exact for its inputs, but does not establish a globally optimal torso decomposition. For consecutive retained points (t_prev, w_prev) and (t, w) ordered by cutoff t, the added dominated area is (n − t)(w_prev − w), with n the reference coordinate. This additive recurrence gives the exact capped set selection.

The exact dynamic programming subset selection is conditional on the candidate archive. It is not a proof of globally optimal graph decompositions.

### Implementation evidence

The relevant source files below were inspected in the full experiment archive, relative to this challenge’s folder. The original report (Approach.md) provides the reported chronology and milestone outcomes. This was a targeted source-code cross-check, not an independent rerun of the original optimization.

- small_solver.py — grid-aware construction
- medium_solver.py — boundary search and composed elimination orders
- large_solver.py, large_sat.py and large_alt.py — clique-aware orders, knapsack and minimum-cut closures
- engine.py — bitset simulation and exact set selection

## Convergence and verification

### Torso Decompositions — Small

![Search history or final frontier](../../charts/small-graph.png)

Exact capped hypervolume over logged bitset/evaluator objectives at sampled checkpoints. Timing is that of the last row in each checkpoint, not a separately measured selection time.

![Final Pareto front](../../charts/small-graph-front.png)

All 16 independently replayed objective pairs on the final nondominated set, both objectives minimized. Connecting segments are a guide to the eye.

Best shown at evaluation 16, elapsed search time 0.323s. First sampled checkpoint or logged population selection attaining final reconstructed score.

| Mark | Evaluation | Elapsed search time | Score | Logged stage |
|---|---:|---:|---:|---|
| 1 | 1 | 0.017s | -1,821,094 | grid_k15 |
| 2 | 2 | 0.027s | -1,822,333 | grid_k14 |
| 3 | 3 | 0.039s | -1,823,454 | grid_k13 |
| 4 | 4 | 0.054s | -1,824,459 | grid_k12 |
| 5 | 16 | 0.323s | -1,829,923 | grid_k0 |

**16 vectors · official replay -1,829,923.**  ESA fitness per vector; independent rectangle integration cross-checked with PyGMO hypervolume in separate environment [Detailed replay](../../replay/small-graph.json).

### Torso Decompositions — Medium

![Search history or final frontier](../../charts/medium-graph.png)

Exact capped hypervolume over logged bitset/evaluator objectives at sampled checkpoints. Timing is that of the last row in each checkpoint, not a separately measured selection time.

![Final Pareto front](../../charts/medium-graph-front.png)

All 20 independently replayed objective pairs on the final nondominated set, both objectives minimized. Connecting segments are a guide to the eye.

Best shown at evaluation 97,599, elapsed search time 6m 24.44s. First sampled checkpoint or logged population selection attaining final reconstructed score.

| Mark | Evaluation | Elapsed search time | Score | Logged stage |
|---|---:|---:|---:|---|
| 1 | 1 | 1m 52.74s | -11,136 | anchor_7 |
| 2 | 288 | 1m 52.92s | -1,598,306 | anchor_15 |
| 3 | 4,489 | 1m 55.04s | -1,681,710 | anchor_127 |
| 4 | 11,591 | 4m 9.80s | -1,738,639 | anchor_222 |
| 5 | 97,599 | 6m 24.44s | -1,755,492 | Dynamic programming population selection |

**20 vectors · official replay -1,755,492.**  ESA fitness per vector; independent rectangle integration cross-checked with PyGMO hypervolume in separate environment [Detailed replay](../../replay/medium-graph.json).

### Torso Decompositions — Large

![Search history or final frontier](../../charts/large-graph.png)

Exact capped hypervolume over logged bitset/evaluator objectives at sampled checkpoints. Timing is that of the last row in each checkpoint, not a separately measured selection time.

![Final Pareto front](../../charts/large-graph-front.png)

All 20 independently replayed objective pairs on the final nondominated set, both objectives minimized. Connecting segments are a guide to the eye.

Best shown at evaluation 116,647, elapsed search time 8m 10.23s. First sampled checkpoint or logged population selection attaining final reconstructed score.

| Mark | Evaluation | Elapsed search time | Score | Logged stage |
|---|---:|---:|---:|---|
| 1 | 1 | 49.318s | -4,674,902 | satellite_499 |
| 2 | 504 | 49.575s | -4,983,291 | satellite_399 |
| 3 | 1,005 | 49.796s | -5,095,787 | satellite_340 |
| 4 | 1,518 | 49.997s | -5,171,100 | satellite_299 |
| 5 | 116,647 | 8m 10.23s | -5,503,437 | Dynamic programming population selection |

**20 vectors · official replay -5,503,437.**  ESA fitness per vector; independent rectangle integration cross-checked with PyGMO hypervolume in separate environment [Detailed replay](../../replay/large-graph.json).

## Timing

Research/setup 248.782 s, implementation 41.955 s and optimization/search 494.140 s. Latest recorded milestone 1,050.801 s; documentation complete. 265.924 s final verification, packaging, replay, and audit/documentation.

## Files

[Full external archive](https://drive.google.com/file/d/12DUe6uD7TsGpXMg8Maf4xD0586TQoOT6/view?usp=sharing) (original optimizer, final vectors, method report and available histories). The complete source report is in the archive. [Independent audit](../../verification.md). Public ranks are estimates, and no vectors were submitted.

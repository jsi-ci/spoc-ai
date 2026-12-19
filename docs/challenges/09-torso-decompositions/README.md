# Torso Decompositions

SpOC 2024. **Independent local replay passed.**

Exploit graph separators and clique structure to find elimination orders, then select at most twenty threshold/width trade-offs.

## Problem specification

### Torso Decompositions — Small

Choose a vertex ordering and cutoff to trade off the cutoff size and the maximum elimination degree after that cutoff. Permutation validity, integer cutoff bounds, and a maximum elimination degree check. Set limit 20.

- Decision-vector length 1,358, including padding where applicable.
- 2 objective(s).
- [Official problem and leaderboard](https://optimize.esa.int/challenge/spoc-3-torso-decompositions/p/small-graph) · [Official evaluator](https://api.optimize.esa.int/media/problems/spoc-3-torso-decompositions-small-graph-1711380312223.py).

### Torso Decompositions — Medium

Same graph decomposition task using the medium graph. Permutation validity, integer cutoff bounds, and a maximum elimination degree check. Set limit 20.

- Decision-vector length 1,400, including padding where applicable.
- 2 objective(s).
- [Official problem and leaderboard](https://optimize.esa.int/challenge/spoc-3-torso-decompositions/p/medium-graph) · [Official evaluator](https://api.optimize.esa.int/media/problems/spoc-3-torso-decompositions-medium-graph-1711380328535.py).

### Torso Decompositions — Large

Same graph decomposition task using the large graph. Permutation validity, integer cutoff bounds, and a maximum elimination degree check. Set limit 20.

- Decision-vector length 2,427, including padding where applicable.
- 2 objective(s).
- [Official problem and leaderboard](https://optimize.esa.int/challenge/spoc-3-torso-decompositions/p/large-graph) · [Official evaluator](https://api.optimize.esa.int/media/problems/spoc-3-torso-decompositions-large-graph-1711380341869.py).

## Outcomes (18 December 2026)

| Problem | Local | Public best | Estimated rank |
|---|---:|---:|---|
| Torso Decompositions — Small | −1,829,923; 16 vectors | −1,829,919 | 1st of 15 |
| Torso Decompositions — Medium | −1,755,492; 20 vectors | −1,745,122 | 1st of 11 |
| Torso Decompositions — Large | −5,503,437; 20 vectors | −5,493,062 | 1st of 12 |

## Approach and refinements

- **Small graph.** Sweep the eight attached square grids by width; preserve a triangle and corner where the width permits, use local chordal orders and include a one-vertex torso at width zero.
- **Medium graph.** Separate the dense 370-vertex region from the remaining 1,029 vertices around eight interface vertices. Collapse identical closed neighborhoods, anneal weighted orders, and search small boundaries. Allow the interface vertices to move after eliminating the dense region, reducing full-graph width from 274 to 220.
- **Large graph.** Handle the 300-, 400- and 500-vertex cliques through external-neighbor costs, dynamic programming and minimum-cut separator choices. Remove low-degree neighbors with cliques at intermediate widths.
- **Capped Pareto set.** Use bitsets for fill simulation across cutoffs. The width penalty caps excessive degree at 501. Remove dominated points and choose up to 20 orders by exact dynamic programming for hypervolume.

The DP selection is exact for the candidate archive, not a proof of globally optimal graph decompositions. Our convergence reconstruction uses the logged objective pairs and the same set-size cap.

## Convergence and verification

### Torso Decompositions — Small

![Search history or final frontier](../../charts/small-graph.png)

Exact capped hypervolume over logged bitset/evaluator objectives at sampled checkpoints. Timing is that of the last row in each checkpoint, not a separately measured selection time.

Best shown at evaluation 16, log elapsed 0.323s. First sampled checkpoint or logged population selection attaining final reconstructed score.

| Mark | Evaluation | Log elapsed | Score | Logged stage |
|---|---:|---:|---:|---|
| 1 | 1 | 0.017s | -1,821,094 | grid_k15 |
| 2 | 2 | 0.027s | -1,822,333 | grid_k14 |
| 3 | 3 | 0.039s | -1,823,454 | grid_k13 |
| 4 | 4 | 0.054s | -1,824,459 | grid_k12 |
| 5 | 16 | 0.323s | -1,829,923 | grid_k0 |

Source log: `09 Torso Decompositions/results/small/evaluations.csv`. **16 vectors · official replay -1,829,923.**  ESA fitness per vector; independent rectangle integration cross-checked with PyGMO hypervolume in separate environment [Detailed replay](../../replay/small-graph.json).

### Torso Decompositions — Medium

![Search history or final frontier](../../charts/medium-graph.png)

Exact capped hypervolume over logged bitset/evaluator objectives at sampled checkpoints. Timing is that of the last row in each checkpoint, not a separately measured selection time.

Best shown at evaluation 97,599, log elapsed 6m 24.44s. First sampled checkpoint or logged population selection attaining final reconstructed score.

| Mark | Evaluation | Log elapsed | Score | Logged stage |
|---|---:|---:|---:|---|
| 1 | 1 | 1m 52.74s | -11,136 | anchor_7 |
| 2 | 288 | 1m 52.92s | -1,598,306 | anchor_15 |
| 3 | 4,489 | 1m 55.04s | -1,681,710 | anchor_127 |
| 4 | 11,591 | 4m 9.80s | -1,738,639 | anchor_222 |
| 5 | 97,599 | 6m 24.44s | -1,755,492 | DP population selection |

Source log: `09 Torso Decompositions/results/medium/evaluations.csv`. **20 vectors · official replay -1,755,492.**  ESA fitness per vector; independent rectangle integration cross-checked with PyGMO hypervolume in separate environment [Detailed replay](../../replay/medium-graph.json).

### Torso Decompositions — Large

![Search history or final frontier](../../charts/large-graph.png)

Exact capped hypervolume over logged bitset/evaluator objectives at sampled checkpoints. Timing is that of the last row in each checkpoint, not a separately measured selection time.

Best shown at evaluation 116,647, log elapsed 8m 10.23s. First sampled checkpoint or logged population selection attaining final reconstructed score.

| Mark | Evaluation | Log elapsed | Score | Logged stage |
|---|---:|---:|---:|---|
| 1 | 1 | 49.318s | -4,674,902 | satellite_499 |
| 2 | 504 | 49.575s | -4,983,291 | satellite_399 |
| 3 | 1,005 | 49.796s | -5,095,787 | satellite_340 |
| 4 | 1,518 | 49.997s | -5,171,100 | satellite_299 |
| 5 | 116,647 | 8m 10.23s | -5,503,437 | DP population selection |

Source log: `09 Torso Decompositions/results/large/evaluations.csv`. **20 vectors · official replay -5,503,437.**  ESA fitness per vector; independent rectangle integration cross-checked with PyGMO hypervolume in separate environment [Detailed replay](../../replay/large-graph.json).

## Timing

Research/setup 248.782 s, implementation 41.955 s and optimization/search 494.140 s. Latest recorded milestone 1,050.801 s; documentation complete. 265.924 s final verification, packaging, replay, and audit/documentation.

## Files

[Full external archive](https://drive.google.com/file/d/12DUe6uD7TsGpXMg8Maf4xD0586TQoOT6/view?usp=sharing) (original optimizer, final vectors, method report and available histories). Original report: `results-chatgpt/09 Torso Decompositions/Approach.md`. [Independent audit](../../verification.md). Public ranks are estimates, and no vectors were submitted.

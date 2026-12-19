# Wormhole Transportation Network

SpOC 2023. **Independent local replay passed.**

The two ships with the largest initial time separation dominate the synchronization difficulty. Solving them together leaves a much simpler routing problem for the other ships.

## Problem specification

### Wormhole Transportation Network

Choose routes for twelve ships through a directed network with travel-time means and variances. Minimize the maximum variance while bringing ships to their destination within a shared arrival window. 2 equality and 1 inequality residual. Up to 500 node slots per ship, including padding.

- Decision-vector length 6,000, including padding where applicable.
- 1 objective(s).
- [Official problem and leaderboard](https://optimize.esa.int/challenge/spoc-2-wormhole-transportation-network/p/wormhole-transportation-network) · [Official evaluator](https://api.optimize.esa.int/media/problems/spoc-2-wormhole-transportation-network-wormhole-transportation-network-1681920301841.py).

## Outcomes (18 December 2026)

| Problem | Local | Public best | Estimated rank |
|---|---:|---:|---|
| Wormhole Transportation Network | 273.2498964815022 | 273.335 | Estimated 1st |

## Approach and refinements

- **Price the network.** Use a flow relaxation to price time gain and shared node capacity. Add profitable edges and eliminate disconnected cycles.
- **Branch on path edges.** Fix fractional edges to zero or one and reuse LP bases. Choose disjoint connected routes with at most 500 jumps; restricted edges and unresolved branches make this heuristic.
- **Complete the fleet.** Reserve the extreme ships' nodes, then use a jump-count dynamic program for each other ship to track time, variance and visits. Prefer minimum-variance direct or short paths when possible.

The best was first logged on evaluation 2 after 199.308 s; much of the work occurs inside optimization and graph pruning before a whole-fleet score exists. The final fleet uses 1,286 distinct departure nodes.

## Convergence and verification

### Wormhole Transportation Network

![Search history or final frontier](../../charts/wormhole-transportation-network.png)

Official evaluator values; running minimum

Best shown at evaluation 2, log elapsed 3m 19.31s. First occurrence in the plotted stream.

| Mark | Evaluation | Log elapsed | Score | Logged stage |
|---|---:|---:|---:|---|
| 1 | 1 | 3m 11.27s | 273.311362271 | run |
| 2 | 2 | 3m 19.31s | 273.249896482 | run |

Source log: `06 Wormhole Transportation Network/evaluations.csv`. **1 vector · official replay 273.249896482.**   [Detailed replay](../../replay/wormhole-transportation-network.json).

## Timing

Research/setup 115.252 s, implementation 130.237 s and optimization/search 582.383 s. Latest recorded milestone 827.872 s; last fitness call. Optimization interval includes experiments and verification.

## Files

[Full external archive](https://drive.google.com/file/d/12DUe6uD7TsGpXMg8Maf4xD0586TQoOT6/view?usp=sharing) (original optimizer, final vectors, method report and available histories). Original report: `results-chatgpt/06 Wormhole Transportation Network/approach.md`. [Independent audit](../../verification.md). Public ranks are estimates, and no vectors were submitted.

# Wormhole Transportation Network

ESA Space Optimization Competition 2023. **Independent local replay passed.**

The two ships with the largest initial time separation dominate the synchronization difficulty. Solving them together leaves a much simpler routing problem for the other ships.

## Problem specification

### Wormhole Transportation Network

Twelve ships must reach a common destination through a directed network of wormholes. Each edge has a travel-time mean and variance; the accumulated mean determines a ship's expected arrival, while the accumulated variance measures its uncertainty. The objective minimizes the largest arrival-time variance among the ships, subject to all mean arrivals lying within a prescribed synchronization window. Two equality residuals enforce starting-node membership and valid connected paths, and an inequality residual checks the maximum difference in mean arrival times. Reusing departure nodes attracts a penalty, so the routes must be planned jointly even though the path costs can be computed individually.

- **Decision variables:** 6,000 (6,000 integer node indices across twelve paths with up to 500 slots per ship, including padding.)
- **Problem type:** Discrete network routing
- **Objectives:** 1. Maximum variance of the fleet's arrival times.
- **Explicit constraints:** 2 equality, 1 inequality. 2 equality and 1 inequality residual. Up to 500 node slots per ship, including padding.
- [Official problem and leaderboard](https://optimize.esa.int/challenge/spoc-2-wormhole-transportation-network/p/wormhole-transportation-network) · [Official evaluator](https://api.optimize.esa.int/media/problems/spoc-2-wormhole-transportation-network-wormhole-transportation-network-1681920301841.py).

## Outcomes (18 December 2026)

| Problem | Local | Public best | Estimated rank |
|---|---:|---:|---|
| Wormhole Transportation Network | 273.2498964815022 | 273.335 | Estimated 1st |

## Approach and refinements

- **Optimize the two most separated ships first.** The ships at the two extremes of the initial arrival-time separation were identified as the dominant synchronization difficulty. Their paths were optimized together to close most of the gap while bounding the larger of their variances. Unique departure-node usage avoids the evaluator's large revisit penalty, so the search imposed disjointness between chosen paths.
- **Use a relaxation to reduce the network.** A linear programming flow model attached prices to progress in arrival time and to competition for nodes. The search added profitable edges and disconnected-cycle exclusions, using shortest walks under these prices to focus on a much smaller candidate network. Instead of repeatedly scoring full random fleets, this relaxation provided a useful estimate of what the network could accomplish.
- **Branch on fractional edges and fill in the fleet.** The optimizer fixed fractional edge choices to zero or one and reused the prior linear programming basis when exploring child subproblems. This constructed two connected routes of at most 500 jumps each, then reserved their nodes. A heuristic dynamic program maintained the best scalarized label at each jump count and vertex, with a bitset of already visited vertices and accumulated arrival-time shift and variance. Ships already inside the synchronization window could often use a minimum-variance Dijkstra path. The restricted graph and unresolved branches mean the final result is heuristic, not a proof of optimality.

The best was first logged on evaluation 2 after 199.308 s; much of the work occurs inside optimization and graph pruning before a whole-fleet score exists. The final fleet uses 1,286 distinct departure nodes.

### Implementation evidence

The relevant source files below were inspected in the full experiment archive, relative to this challenge’s folder. The original report (approach.md) provides the reported chronology and milestone outcomes. This was a targeted source-code cross-check, not an independent rerun of the original optimization.

- reduce.py — graph reduction and flow-based cuts
- pathlp.py — circulation models, shared departure-node capacity and connectivity cuts
- fill.py — Dijkstra and bounded label-setting route construction

## Convergence and verification

### Wormhole Transportation Network

![Search history or final frontier](../../charts/wormhole-transportation-network.png)

Official evaluator values; running minimum

Best shown at evaluation 2, elapsed search time 3m 19.31s. First occurrence in the plotted stream.

| Mark | Evaluation | Elapsed search time | Score | Logged stage |
|---|---:|---:|---:|---|
| 1 | 1 | 3m 11.27s | 273.311362271 | run |
| 2 | 2 | 3m 19.31s | 273.249896482 | run |

**1 vector · official replay 273.249896482.**   [Detailed replay](../../replay/wormhole-transportation-network.json).

## Timing

Research/setup 115.252 s, implementation 130.237 s and optimization/search 582.383 s. Latest recorded milestone 827.872 s; last fitness call. Optimization interval includes experiments and verification.

## Files

[Full external archive](https://drive.google.com/file/d/12DUe6uD7TsGpXMg8Maf4xD0586TQoOT6/view?usp=sharing) (original optimizer, final vectors, method report and available histories). The complete source report is in the archive. [Independent audit](../../verification.md). Public ranks are estimates, and no vectors were submitted.

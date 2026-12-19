# Luna Tomato Logistics

ESA Space Optimization Competition 2026. **Independent local replay passed.**

Two three-dimensional matchings use fast combinatorial searches; the trajectory problem adds transfer integration and mass-cap assignment.

## Problem specification

### Luna Tomato Logistics — Matching I

Matching I is a weighted three-partite hypergraph matching problem. Each candidate edge connects one Earth orbit, one lunar orbit and one delivery destination, with a precomputed weight representing the benefit of that transfer. The binary decision selects a subset of edges, subject to no vertex appearing in more than one selected triple. Maximizing total weight requires resolving conflicts across all three vertex classes simultaneously, and the advantage of selecting any individual edge depends on alternative edges it blocks. The evaluator returns zero for conflicting matchings and negative total weight for valid ones, so the matching constraints are enforced within the scalar objective.

- **Decision variables:** 25,000 (25,000 binary edge-selection variables.)
- **Problem type:** Binary weighted matching
- **Objectives:** 1. Negative total weight of selected compatible triples.
- **Explicit constraints:** 0 equality, 0 inequality. Each Earth orbit, Moon orbit and destination may appear at most once. Invalid matchings receive a penalty. Enforced through bounds, encoding, or fitness; no separately returned residual.
- [Official problem and leaderboard](https://optimize.esa.int/challenge/spoc-4-luna-tomato-logistics/p/matching-i) · [Official evaluator](https://api.optimize.esa.int/media/problems/spoc-4-luna-tomato-logistics-matching-i-1774534213771.py).

### Luna Tomato Logistics — Matching II

Matching II uses the same weighted three-partite hypergraph model as Matching I, but with 92,103 candidate edges. Each edge corresponds to a compatible Earth-orbit, lunar-orbit and destination triple. The task is to choose a high-weight collection with every vertex used at most once in its class, which couples choices across the larger, sparse candidate hypergraph. The weight objective is linear in the chosen binary variables, but conflicts make the optimization combinatorial. The fitness interface embeds these exclusivity constraints in the score and returns zero for invalid matchings.

- **Decision variables:** 92,103 (92,103 binary edge-selection variables.)
- **Problem type:** Binary weighted matching
- **Objectives:** 1. Negative total weight of selected compatible triples.
- **Explicit constraints:** 0 equality, 0 inequality. Each Earth orbit, Moon orbit and destination may appear at most once. Invalid matchings receive a penalty. Enforced through bounds, encoding, or fitness; no separately returned residual.
- [Official problem and leaderboard](https://optimize.esa.int/challenge/spoc-4-luna-tomato-logistics/p/matching-ii) · [Official evaluator](https://api.optimize.esa.int/media/problems/spoc-4-luna-tomato-logistics-matching-ii-1774534892574.py).

### Luna Tomato Logistics — Trajectory Matching

Trajectory Matching replaces the precomputed transfer weights with physical Earth-to-Moon trajectories. Each active record specifies the Earth orbit, lunar orbit, destination, initial time and state, three maneuver vectors and two coast durations. The evaluator integrates the spacecraft's motion, checks that the departure and arrival orbit match, rejects collisions, and verifies that the chosen orbit and destination identifiers form a disjoint matching. Delivered payload depends on propellant expenditure, flight duration and the destination's delivery rate and capacity. The objective maximizes the sum of delivered mass; invalid trajectories or matchings receive a zero score, so no separate residuals are returned.

- **Decision variables:** 8,400 (8,400 entries in up to 400 records: three integer-coded identifiers and 18 continuous trajectory parameters per record.)
- **Problem type:** Mixed discrete/continuous trajectory matching
- **Objectives:** 1. Negative total delivered tomato mass (kg).
- **Explicit constraints:** 0 equality, 0 inequality. Matching uniqueness, departure/arrival orbit checks, trajectory propagation with collision rejection and delivery-capacity effects. Enforced through bounds, encoding, or fitness; no separately returned residual.
- [Official problem and leaderboard](https://optimize.esa.int/challenge/spoc-4-luna-tomato-logistics/p/trajectory-matching) · [Official evaluator](https://api.optimize.esa.int/media/problems/spoc-4-luna-tomato-logistics-trajectory-matching-1776442888561.py).

## Outcomes (18 December 2026)

| Problem | Local | Public best | Estimated rank |
|---|---:|---:|---|
| Luna Tomato Logistics — Matching I | −33,567.564 | −33,567.564 | Tied best score; conservatively placed 2nd |
| Luna Tomato Logistics — Matching II | −73,815.847 | −73,805.590 | 1st of 16 |
| Luna Tomato Logistics — Trajectory Matching | −526,064.320449 | −522,821.534733 | 1st of 12 |

## Approach and refinements

- **Matching I: prices and recombination.** A Python search controller and C++ max-sum message-passing kernels estimate the opportunity cost of competing weighted triples. For each vertex the kernel records the strongest and second-strongest competing bids, then damps the update of each incident triple’s opportunity-cost message. A greedy decoder sorts triples by their resulting margin and accepts a triple only when all three vertices are unused. The diversification driver penalizes recently overused choices; the decisive replay uses a block-update variant followed by three exact minimum-cut recombinations with earlier elite candidates. Recombination solves a maximum-weight independent set on the bipartite graph of conflicts between two feasible parents.
- **Matching II: pool promising edges.** The larger matching instance exploited information from 106 exploratory searches. Edges selected across those runs formed a restricted pool for a second message-passing search, discarding many choices that had not appeared in strong candidates. Recombining two parent solutions by a minimum cut and then applying alternating exchanges yielded a stronger valid matching. The restriction reduces the computational burden, but may eliminate edges needed by a globally superior solution.
- **Trajectory Matching: build feasible arcs and match them.** The optimizer integrated backward from lunar periapses and fitted promising transfer paths to the actual Earth-orbit and lunar-orbit pairs. Two-ended shooting integrates an Earth-departure arc and lunar-arrival arc to a common intermediate epoch. The heyoka integrator propagates variational equations as well as states to obtain sensitivities for correcting the mismatch. The continuous polishing step projects the velocity-increment gradient onto the two-dimensional null space of the matching Jacobian, using a singular value decomposition. Each trial is corrected back to trajectory continuity and screened before acceptance. For a library with a fixed one-to-one pairing of Earth and lunar orbits, the code takes the best route for each pair and destination, using the lesser of the fuel-limited payload and the delivery-rate cap over the remaining mission time. A 400-by-400 linear assignment then assigns destinations to the pairs. This is exact for that arc library and fixed pairing, not for the unrestricted trajectory problem. Shorter paths were especially valuable for bottleneck destinations, while longer coasts could reduce maneuver cost elsewhere.
- **Trajectory Matching: repair the rate assignment.** The first two designs paired delivery rates in the wrong order. The search corrected the construction by using explicit route identifiers, re-evaluated the candidates, and explored longer coasts and polished capacity assignments. The final matching uses 400 distinct triples, including 325 trajectories over fifteen days. No global optimum is certified; all scored final trajectories were checked by the official integrator and matching evaluator.

The original trajectory search had three interrupted evaluation attempts that returned no score. The matching I result is an exact score tie; the live ordering of a new exact tie is unknown.

### Implementation evidence

The relevant source files below were inspected in the full experiment archive, relative to this challenge’s folder. The original report (REPORT.md) provides the reported chronology and milestone outcomes. This was a targeted source-code cross-check, not an independent rerun of the original optimization.

- matching/kernel.cpp and matching/probe.cpp — max-sum messages and block updates
- matching/diversify.py — adaptive edge penalties
- matching/recipe.py and matching/pool.py — restricted pool, exact parent recombination and local exchanges
- trajectory/bridge.py and trajectory/polish.py — arc correction and refinement
- trajectory/combine.py — mass caps and fixed-pair assignment

## Convergence and verification

### Luna Tomato Logistics — Matching I

![Search history or final frontier](../../charts/matching-i.png)

Official evaluator values; running minimum

Best shown at evaluation 5,895, elapsed search time 19m 46.61s. First occurrence in the plotted stream.

| Mark | Evaluation | Elapsed search time | Score | Logged stage |
|---|---:|---:|---:|---|
| 1 | 1 | 0.058s | -33,414.396 | cal |
| 2 | 3 | 0.185s | -33,446.739 | cal |
| 3 | 15 | 0.942s | -33,495.317 | cal |
| 4 | 31 | 10.494s | -33,535.838 | tune |
| 5 | 5,895 | 19m 46.61s | -33,567.564 | div2 |

**1 vector · official replay -33,567.564.**   [Detailed replay](../../replay/matching-i.json).

### Luna Tomato Logistics — Matching II

![Search history or final frontier](../../charts/matching-ii.png)

Official evaluator values; running minimum

Best shown at evaluation 522, elapsed search time 6m 23.29s. First occurrence in the plotted stream.

| Mark | Evaluation | Elapsed search time | Score | Logged stage |
|---|---:|---:|---:|---|
| 1 | 1 | 0.218s | -73,242.961 | cal |
| 2 | 3 | 0.717s | -73,392.027 | cal |
| 3 | 9 | 2.170s | -73,477.827 | cal |
| 4 | 32 | 9.973s | -73,646.311 | tune |
| 5 | 522 | 6m 23.29s | -73,815.847 | final |

**1 vector · official replay -73,815.847.**   [Detailed replay](../../replay/matching-ii.json).

### Luna Tomato Logistics — Trajectory Matching

![Search history or final frontier](../../charts/trajectory-matching.png)

Official evaluator values; running minimum

Best shown at evaluation 6, elapsed search time 17m 10.86s. First occurrence in the plotted stream.

| Mark | Evaluation | Elapsed search time | Score | Logged stage |
|---|---:|---:|---:|---|
| 1 | 1 | 4m 40.12s | -309,990.167165 | 001_direct |
| 2 | 2 | 8m 8.29s | -519,778.316198 | 003_mixed |
| 3 | 3 | 11m 23.05s | -523,491.950333 | 004_capacity |
| 4 | 4 | 11m 58.15s | -525,968.829573 | 005_polished |
| 5 | 6 | 17m 10.86s | -526,064.320449 | 006_optimized |

**1 vector · official replay -526,064.320449.** Legacy heyoka constructor supplied zero state; ESA assigns initial state immediately afterward. No scoring-code edits.  [Detailed replay](../../replay/trajectory-matching.json).

## Timing

Research/setup 68.477 s, implementation 85.936 s and optimization/search 1,247.653 s. Latest recorded milestone 1,402.066 s; last official evaluation. Optimization interval includes verification; delivery time not recorded.

## Files

[Full external archive](https://drive.google.com/file/d/12DUe6uD7TsGpXMg8Maf4xD0586TQoOT6/view?usp=sharing) (original optimizer, final vectors, method report and available histories). The complete source report is in the archive. [Independent audit](../../verification.md). Public ranks are estimates, and no vectors were submitted.

# Luna Tomato Logistics

SpOC 2026. **Independent local replay passed.**

Two three-dimensional matchings use fast combinatorial searches; the trajectory problem adds transfer integration and mass-cap assignment.

## Problem specification

### Luna Tomato Logistics — Matching I

Choose compatible Earth–Moon–destination triplets with maximum total weight. Each Earth orbit, Moon orbit and destination may appear at most once. Invalid matchings receive a penalty.

- Decision-vector length 25,000, including padding where applicable.
- 1 objective(s).
- [Official problem and leaderboard](https://optimize.esa.int/challenge/spoc-4-luna-tomato-logistics/p/matching-i) · [Official evaluator](https://api.optimize.esa.int/media/problems/spoc-4-luna-tomato-logistics-matching-i-1774534213771.py).

### Luna Tomato Logistics — Matching II

Same three-partite matching structure with a larger edge list. Each Earth orbit, Moon orbit and destination may appear at most once. Invalid matchings receive a penalty.

- Decision-vector length 92,103, including padding where applicable.
- 1 objective(s).
- [Official problem and leaderboard](https://optimize.esa.int/challenge/spoc-4-luna-tomato-logistics/p/matching-ii) · [Official evaluator](https://api.optimize.esa.int/media/problems/spoc-4-luna-tomato-logistics-matching-ii-1774534892574.py).

### Luna Tomato Logistics — Trajectory Matching

Optimize actual Earth-to-Moon transfers and select disjoint Earth–Moon–destination triples to maximize delivered mass. Each transfer record has 21 fields, with space for 400 records. Matching uniqueness, departure/arrival orbit checks, trajectory propagation with collision rejection and delivery-capacity effects.

- Decision-vector length 8,400, including padding where applicable.
- 1 objective(s).
- [Official problem and leaderboard](https://optimize.esa.int/challenge/spoc-4-luna-tomato-logistics/p/trajectory-matching) · [Official evaluator](https://api.optimize.esa.int/media/problems/spoc-4-luna-tomato-logistics-trajectory-matching-1776442888561.py).

## Outcomes (18 December 2026)

| Problem | Local | Public best | Estimated rank |
|---|---:|---:|---|
| Luna Tomato Logistics — Matching I | −33,567.564 | −33,567.564 | Tied best score; conservatively placed 2nd |
| Luna Tomato Logistics — Matching II | −73,815.847 | −73,805.590 | 1st of 16 |
| Luna Tomato Logistics — Trajectory Matching | −526,064.320449 | −522,821.534733 | 1st of 12 |

## Approach and refinements

- **Matching I.** Update vertex classes in turn with message passing and penalties for repeated choices. Recombine the candidates with three exact minimum cuts to close the final gap.
- **Matching II.** Pool edges from 106 exploratory searches, rerun message passing on the restricted set, and combine parents by minimum cut with alternating exchanges.
- **Trajectory Matching.** Integrate backward from lunar periapses, fit promising paths to real orbit pairs and minimize impulses while preserving continuity. Use short arcs for bottleneck destinations and a linear assignment with actual rate-capped delivered mass.
- **Refinement.** The first designs used the wrong delivery-rate ordering. Explicit route IDs fixed this. Later long coasts and polished capacity assignments led to 400 distinct triples, including 325 flights over 15 days.

The full six-score trajectory journal includes the early mistakes; three interrupted attempts returned no score and are documented separately. The matching I result is an exact score tie; the live ordering of a new exact tie is unknown.

## Convergence and verification

### Luna Tomato Logistics — Matching I

![Search history or final frontier](../../charts/matching-i.png)

Official evaluator values; running minimum

Best shown at evaluation 5,895, log elapsed 19m 46.61s. First occurrence in the plotted stream.

| Mark | Evaluation | Log elapsed | Score | Logged stage |
|---|---:|---:|---:|---|
| 1 | 1 | 0.058s | -33,414.396 | cal |
| 2 | 3 | 0.185s | -33,446.739 | cal |
| 3 | 15 | 0.942s | -33,495.317 | cal |
| 4 | 31 | 10.494s | -33,535.838 | tune |
| 5 | 5,895 | 19m 46.61s | -33,567.564 | div2 |

Source log: `12 Luna Tomato Logistics/matching/matching-i.csv.gz`. **1 vector · official replay -33,567.564.**   [Detailed replay](../../replay/matching-i.json).

### Luna Tomato Logistics — Matching II

![Search history or final frontier](../../charts/matching-ii.png)

Official evaluator values; running minimum

Best shown at evaluation 522, log elapsed 6m 23.29s. First occurrence in the plotted stream.

| Mark | Evaluation | Log elapsed | Score | Logged stage |
|---|---:|---:|---:|---|
| 1 | 1 | 0.218s | -73,242.961 | cal |
| 2 | 3 | 0.717s | -73,392.027 | cal |
| 3 | 9 | 2.170s | -73,477.827 | cal |
| 4 | 32 | 9.973s | -73,646.311 | tune |
| 5 | 522 | 6m 23.29s | -73,815.847 | final |

Source log: `12 Luna Tomato Logistics/matching/matching-ii.csv.gz`. **1 vector · official replay -73,815.847.**   [Detailed replay](../../replay/matching-ii.json).

### Luna Tomato Logistics — Trajectory Matching

![Search history or final frontier](../../charts/trajectory-matching.png)

Official evaluator values; running minimum

Best shown at evaluation 6, log elapsed 17m 10.86s. First occurrence in the plotted stream.

| Mark | Evaluation | Log elapsed | Score | Logged stage |
|---|---:|---:|---:|---|
| 1 | 1 | 4m 40.12s | -309,990.167165 | 001_direct |
| 2 | 2 | 8m 8.29s | -519,778.316198 | 003_mixed |
| 3 | 3 | 11m 23.05s | -523,491.950333 | 004_capacity |
| 4 | 4 | 11m 58.15s | -525,968.829573 | 005_polished |
| 5 | 6 | 17m 10.86s | -526,064.320449 | 006_optimized |

Source log: `12 Luna Tomato Logistics/results/trajectory/evaluations.csv`. **1 vector · official replay -526,064.320449.** Legacy heyoka constructor supplied zero state; ESA assigns initial state immediately afterward. No scoring-code edits.  [Detailed replay](../../replay/trajectory-matching.json).

## Timing

Research/setup 68.477 s, implementation 85.936 s and optimization/search 1,247.653 s. Latest recorded milestone 1,402.066 s; last official evaluation. Optimization interval includes verification; delivery time not recorded.

## Files

[Full external archive](https://drive.google.com/file/d/12DUe6uD7TsGpXMg8Maf4xD0586TQoOT6/view?usp=sharing) (original optimizer, final vectors, method report and available histories). Original report: `results-chatgpt/12 Luna Tomato Logistics/REPORT.md`. [Independent audit](../../verification.md). Public ranks are estimates, and no vectors were submitted.

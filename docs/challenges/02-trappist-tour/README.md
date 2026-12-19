# TRAPPIST Tour

SpOC 2022. **Independent local replay passed.**

The orbital structure was exploited to reduce the dimensionality of the encounter search, then the best trade-off set was selected exactly from the candidate archive.

## Problem specification

### TRAPPIST Tour

Design a tour of the seven TRAPPIST-1 planets with planet order, flyby geometry and transfer times. Minimize total velocity change and mission duration. 1 equality (permutation) and 1 inequality (stellar clearance), plus bounds. Set limit 100.

- Decision-vector length 34, including padding where applicable.
- 2 objective(s).
- [Official problem and leaderboard](https://optimize.esa.int/challenge/spoc-trappist-tour/p/trappist-tour) · [Official evaluator](https://api.optimize.esa.int/media/problems/spoc-trappist-tour-trappist-tour-1679042673855.py).

## Outcomes (18 December 2026)

| Problem | Local | Public best | Estimated rank |
|---|---:|---:|---|
| TRAPPIST Tour | −5,906,932.47783245 (100-tour set) | −5,870,436.818 | 1st of 20 |

## Approach and refinements

- **Fast capture.** Fix the first two encounters to planets b and c, sample entry speed and geometry, propagate back to the starting sphere, and spend fuel near the first stellar periapsis.
- **Encounter matching.** A C++ orbital kernel solves arrival time and latitude by varying outgoing energy and out-of-plane velocity. Beam search keeps alternatives and both inward and outward crossings.
- **Refinement and population.** SLSQP reduces fuel while preserving the encounter cycles. Dynamic programming maximizes two-dimensional hypervolume for up to 100 feasible tours. The winning set contains 27 visit orders.

The 192,718-row official evaluation journal was supplied separately from the main ZIP and is used here to reconstruct capped hypervolume. The result remains heuristic rather than a global optimality proof.

## Convergence and verification

### TRAPPIST Tour

![Search history or final frontier](../../charts/trappist-tour.png)

Full journal. Exact 100-tour capped hypervolume over feasible official objective pairs at log-spaced checkpoints and stage boundaries. Not the sum of single-tour scores.

Best shown at evaluation 192,134, log elapsed 7m 22.15s. First sampled checkpoint or stage boundary matching the final capped score to 1e-6 (floating-point tolerance).

| Mark | Evaluation | Log elapsed | Score | Logged stage |
|---|---:|---:|---:|---|
| 1 | 1 | 0.003s | -3,604,940.3279 | pilot |
| 2 | 2 | 0.004s | -4,669,675.64562 | pilot |
| 3 | 3 | 0.005s | -5,698,882.51113 | pilot |
| 4 | 10 | 0.013s | -5,815,470.92327 | pilot |
| 5 | 192,134 | 7m 22.15s | -5,906,932.47783 | finalpolish |

| Stage | Evaluations in stage | Last evaluation | Log elapsed | Capped score |
|---|---:|---:|---:|---:|
| pilot | 484 | 484 | 0.476s | -5,870,418.04993 |
| wide | 72,756 | 73,240 | 19.796s | -5,892,076.91261 |
| focused | 19,301 | 92,541 | 1m 38.61s | -5,901,345.56818 |
| elite | 1,459 | 94,000 | 2m 30.19s | -5,903,304.71244 |
| polish | 1,760 | 95,760 | 2m 53.80s | -5,905,569.49327 |
| dense | 50,005 | 145,765 | 5m 10.52s | -5,905,918.16762 |
| refine | 31,085 | 176,850 | 5m 40.69s | -5,906,886.91086 |
| anchor | 3,820 | 180,670 | 7m 7.12s | -5,906,932.46197 |
| finalpolish | 11,464 | 192,134 | 7m 22.15s | -5,906,932.47783 |
| replay | 484 | 192,618 | 7m 58.82s | -5,906,932.47783 |
| verify | 100 | 192,718 | 8m 5.58s | -5,906,932.47783 |

Source log: `evaluations(1)(1).csv`. **100 vectors · official replay -5,906,932.47783.**  ESA combine_scores + independent rectangle integration [Detailed replay](../../replay/trappist-tour.json).

## Timing

Research/setup 249.709 s, implementation 165.672 s and optimization/search 442.168 s. Latest recorded milestone 904.266 s; initial CSV assembly. 46.717 s replay, verification, and CSV assembly.

## Files

[Full external archive](https://drive.google.com/file/d/12DUe6uD7TsGpXMg8Maf4xD0586TQoOT6/view?usp=sharing) (original optimizer, final vectors, method report and available histories). Original report: `results-chatgpt/02 Trappist Tour/approach.md`. [Independent audit](../../verification.md). Public ranks are estimates, and no vectors were submitted.

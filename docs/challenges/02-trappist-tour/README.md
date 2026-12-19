# TRAPPIST Tour

ESA Space Optimization Competition 2022. **Independent local replay passed.**

The orbital structure was exploited to reduce the dimensionality of the encounter search, then the best trade-off set was selected exactly from the candidate archive.

## Problem specification

### TRAPPIST Tour

The tour visits each of the seven planets of the TRAPPIST-1 system exactly once. The system's name comes from the Transiting Planets and Planetesimals Small Telescope (TRAPPIST). The decision combines their visiting order with parameters describing interplanetary flight times, arrival geometry and maneuvers. Close planetary flybys can change the heliocentric velocity without the same propellant cost as an impulsive burn, creating strong coupling between consecutive encounters and a difficult discrete–continuous search. One residual enforces a planet permutation and the other enforces stellar clearance. Fuel expenditure, represented by total velocity increment, and time of flight are competing objectives. Up to 100 feasible trajectories contribute to the dominated hypervolume relative to 2,500 m/s and 4,000 days.

- **Decision variables:** 34 (27 continuous trajectory parameters and seven integer planet-order entries.)
- **Problem type:** Mixed-integer trajectory design
- **Objectives:** 2. Total velocity increment (Δv, m/s) and total tour duration (days), both minimized.
- **Explicit constraints:** 1 equality, 1 inequality. 1 equality (permutation) and 1 inequality (stellar clearance), plus bounds. Set limit 100.
- **Maximum set size:** 100.
- [Official problem and leaderboard](https://optimize.esa.int/challenge/spoc-trappist-tour/p/trappist-tour) · [Official evaluator](https://api.optimize.esa.int/media/problems/spoc-trappist-tour-trappist-tour-1679042673855.py).

## Outcomes (18 December 2026)

| Problem | Local | Public best | Estimated rank |
|---|---:|---:|---|
| TRAPPIST Tour | −5,906,932.47783245 (100-tour set) | −5,870,436.818 | 1st of 20 |

## Approach and refinements

- **Construct a fast initial capture.** The search exploited the high orbital velocities of the two innermost planets and fixed the first two encounters to b and c. It sampled the arrival velocity and its geometry at the first encounter, then propagated the incoming orbit backwards to the ten-astronomical-unit starting sphere. This parameterization generated promising captures directly, rather than asking a generic evolutionary search to discover the first encounter through arbitrary chromosome mutations.
- **Match consecutive encounters.** The search split the fuel budget between rapid entry and braking around the first stellar periapsis, while respecting the minimum time before a maneuver. A compiled C++ orbital kernel directly solved for an outgoing energy and out-of-plane velocity giving the appropriate arrival time and latitude at the next planet. A beam search retained a bounded population of promising partial encounter sequences, including both inward and outward orbital crossings. This exposed viable alternatives before constructing complete tours. In the compiled search, a bit mask records visited planets; when partial candidates exceed the beam width, only the best ranked states are retained. The final leg is also pruned against a duration cutoff.
- **Polish feasible tours and select the set.** For selected promising sequences, sequential least squares programming (SLSQP) reduced fuel use while preserving the number of encounter cycles. Every complete candidate was scored with the official evaluator. The feasible nondominated candidates were sorted by objective values, and an exact cardinality-constrained dynamic program selected up to 100 maximizing the union of dominated rectangles. This is exact only within the discovered archive; the tour construction itself is heuristic. The final set uses 27 distinct visit orders. The subset routine uses a monotone convex-hull trick to evaluate the dynamic-programming transitions in linear time per selected point, after sorting and pruning the archive.

The final set was selected exactly from the feasible candidates that were discovered; the trajectory search is heuristic, not a global optimality proof.

### Implementation evidence

The relevant source files below were inspected in the full experiment archive, relative to this challenge’s folder. The original report (approach.md) provides the reported chronology and milestone outcomes. This was a targeted source-code cross-check, not an independent rerun of the original optimization.

- search.py — entry parameter sampling, fixed first encounters and complete candidate scoring
- orbits.cpp — encounter matching and beam pruning
- polish.py — constrained SLSQP refinement
- archive.py — cardinality-constrained hypervolume selection

## Convergence and verification

### TRAPPIST Tour

![Search history or final frontier](../../charts/trappist-tour.png)

Full journal. Exact 100-tour capped hypervolume over feasible official objective pairs at log-spaced checkpoints and stage boundaries. Not the sum of single-tour scores.

![Final Pareto front](../../charts/trappist-tour-front.png)

All 100 independently replayed objective pairs on the final nondominated set, both objectives minimized. Connecting segments are a guide to the eye.

Best shown at evaluation 192,134, elapsed search time 7m 22.15s. First sampled checkpoint or stage boundary matching the final capped score to 1e-6 (floating-point tolerance).

| Mark | Evaluation | Elapsed search time | Score | Logged stage |
|---|---:|---:|---:|---|
| 1 | 1 | 0.003s | -3,604,940.3279 | pilot |
| 2 | 2 | 0.004s | -4,669,675.64562 | pilot |
| 3 | 3 | 0.005s | -5,698,882.51113 | pilot |
| 4 | 10 | 0.013s | -5,815,470.92327 | pilot |
| 5 | 192,134 | 7m 22.15s | -5,906,932.47783 | Final polishing |

| Stage | Evaluations in stage | Last evaluation | Elapsed search time | Capped score |
|---|---:|---:|---:|---:|
| pilot | 484 | 484 | 0.476s | -5,870,418.04993 |
| wide | 72,756 | 73,240 | 19.796s | -5,892,076.91261 |
| focused | 19,301 | 92,541 | 1m 38.61s | -5,901,345.56818 |
| elite | 1,459 | 94,000 | 2m 30.19s | -5,903,304.71244 |
| polish | 1,760 | 95,760 | 2m 53.80s | -5,905,569.49327 |
| dense | 50,005 | 145,765 | 5m 10.52s | -5,905,918.16762 |
| refine | 31,085 | 176,850 | 5m 40.69s | -5,906,886.91086 |
| anchor | 3,820 | 180,670 | 7m 7.12s | -5,906,932.46197 |
| Final polishing | 11,464 | 192,134 | 7m 22.15s | -5,906,932.47783 |
| replay | 484 | 192,618 | 7m 58.82s | -5,906,932.47783 |
| verify | 100 | 192,718 | 8m 5.58s | -5,906,932.47783 |

**100 vectors · official replay -5,906,932.47783.**  ESA combine_scores + independent rectangle integration [Detailed replay](../../replay/trappist-tour.json).

## Timing

Research/setup 249.709 s, implementation 165.672 s and optimization/search 442.168 s. Latest recorded milestone 904.266 s; initial CSV assembly. 46.717 s replay, verification, and CSV assembly.

## Files

[Full external archive](https://drive.google.com/file/d/12DUe6uD7TsGpXMg8Maf4xD0586TQoOT6/view?usp=sharing) (original optimizer, final vectors, method report and available histories). The complete source report is in the archive. [Independent audit](../../verification.md). Public ranks are estimates, and no vectors were submitted.

# Quantum Communications Constellations

ESA Space Optimization Competition 2023. **Independent local replay passed.**

Orbital resonance, batched graph computation and joint rover placement generate a population of cost–quality trade-offs.

## Problem specification

### Quantum Communications Constellations

Seven fixed motherships must communicate with four rovers on a planetary surface through two Walker satellite constellations. Each design determines the two orbital geometries, the constellation sizes and phasing, link-quality parameters, and four rover sites from a finite candidate set. At sampled annual epochs, the evaluator forms a communication network and computes shortest-path costs, which depend on the satellites' positions and link qualities. The alternative objective penalizes the amount and quality of satellite infrastructure. Geometric separation requirements for rovers and satellites return two inequality residuals. The competition evaluates up to 100 designs by the hypervolume of their trade-offs, scaled by a factor of 10,000.

- **Decision variables:** 20 (10 real-valued orbital/quality parameters and 10 integer constellation and rover-placement choices.)
- **Problem type:** Mixed-integer network/orbit design
- **Objectives:** 2. Normalized average communication cost and normalized infrastructure cost, both minimized.
- **Explicit constraints:** 0 equality, 2 inequality. 2 inequality residuals for satellite clearance and rover spacing. Set limit 100.
- **Maximum set size:** 100.
- [Official problem and leaderboard](https://optimize.esa.int/challenge/spoc-2-quantum-communications-constellations/p/quantum-communications-constellations) · [Official evaluator](https://api.optimize.esa.int/media/problems/spoc-2-quantum-communications-constellations-quantum-communications-constellatio_BpXhIVq.py).

## Outcomes (18 December 2026)

| Problem | Local | Public best | Estimated rank |
|---|---:|---:|---|
| Quantum Communications Constellations | −6,484.75753784174 (100-design set) | −6,466.645 | Estimated 1st |

## Approach and refinements

- **Tune orbital resonance and geometry.** The optimizer used Simplified General Perturbations 4 (SGP4) orbital propagation to exploit the ten sampled annual geometries. Slight changes in semi-major axis cause large differences in longitudinal phase across years, so the search tuned approximate repeating orbits and made coupled mutations of semi-major axis, inclination and eccentricity. Equatorial, inclined and polar Walker patterns were tested. Near-equatorial inner constellations proved particularly useful.
- **Optimize the rover sites within each geometry.** Instead of recomputing the orbital configuration for every rover combination, the search propagated the satellites once, built a communication graph and computed paths from all seven motherships. It then used branch and bound to choose four mutually compatible rover sites from this shared information. The search began with all 100 sites and later restricted expensive exploration to 29 promising sites. Separating geometry from placement made the combinatorial stage substantially cheaper.
- **Explore trade-offs by exchanging solutions.** Parallel evolutionary searches targeted different infrastructure budgets, initialized from the shared survey archive. A crossover replaces the orbital elements and Walker parameters of one of the two satellite layers with those of a donor; later cost sweeps reuse elite geometries at nearby budgets. Each worker maintains its own bounded population rather than performing live migration between workers. Annealing refined orbital elements. For fixed orbital geometry, the code estimates the sensitivity to each layer’s link quality by a small multiplicative perturbation, evaluates the network again and uses the inferred link-use counts to propose a new allocation of quality spending. A good geometry thus generated multiple candidate points along the cost–communication-quality front.
- **Choose the capped set and validate exactly.** After filtering feasibility and dominance, dynamic programming selected up to 100 points with maximum hypervolume in the screened archive. The fast network computation used approximations, so all selected designs were re-evaluated with the original NetworkX implementation and the official score aggregation. The screen and the exact evaluator differ slightly numerically, and the convergence visualization therefore keeps the two types of result distinct. The subset routine uses a monotone convex-hull trick to evaluate the dynamic-programming transitions in linear time per selected point, after sorting and pruning the archive.

The search evaluated 1,013,077 designs with an accelerated screening model and made 206 calls to the official evaluator. The capped hypervolume from screened designs and the official full-set score differ slightly numerically. All 100 final vectors were independently replayed.

### Implementation evidence

The relevant source files below were inspected in the full experiment archive, relative to this challenge’s folder. The original report (approach.md) provides the reported chronology and milestone outcomes. This was a targeted source-code cross-check, not an independent rerun of the original optimization.

- evolve.py — resonant mutation, one-layer crossover and per-budget populations
- engine.py — SGP4 propagation
- paths.cpp — shared path labels and branch-and-bound rover selection
- quality.py — finite-difference quality allocation
- subset.py — exact capped archive selection

## Convergence and verification

### Quantum Communications Constellations

![Search history or final frontier](../../charts/quantum-communications-constellations.png)

Full journal. Exact 100-design capped hypervolume reconstructed from feasible accelerated objective pairs at sampled checkpoints. Separate official full-set checks use the recorded ESA score, not a mixed screening/evaluator archive.

![Final Pareto front](../../charts/quantum-communications-constellations-front.png)

All 100 independently replayed objective pairs on the final nondominated set, both objectives minimized. Connecting segments are a guide to the eye.

Best shown at evaluation 1,013,183, elapsed search time 8m 58.83s. First recorded complete official 100-design validation; screening convergence is separate.

| Mark | Evaluation | Elapsed search time | Score | Logged stage |
|---|---:|---:|---:|---|
| 1 | 1 | 0.037s | -2,146.90400765 | survey |
| 2 | 2 | 0.037s | -2,850.58963864 | survey |
| 3 | 4 | 0.038s | -3,521.39255162 | survey |
| 4 | 6 | 0.039s | -5,156.0474375 | survey |
| 5 | 1,013,083 | 8m 26.16s | -6,484.75754264 | quality |
| 6 | 1,013,183 | 8m 58.83s | -6,484.75753784 | verify – official 100-set |

| Stage | Evaluations in stage | Last evaluation | Elapsed search time | Capped score |
|---|---:|---:|---:|---:|
| survey | 28,000 | 28,000 | 12.334s | -5,684.79006468 |
| check | 6 | 28,006 | 29.825s | -5,684.79006468 |
| evolve | 99,113 | 127,119 | 1m 34.49s | -6,035.84144353 |
| resonance | 70,000 | 197,119 | 2m 33.35s | -6,062.75564268 |
| fill | 2,168 | 199,287 | 2m 52.86s | -6,402.60036932 |
| rings | 201,120 | 400,407 | 3m 59.34s | -6,423.99923771 |
| Fill 2 | 1,932 | 402,339 | 4m 5.73s | -6,433.02205297 |
| polish | 144,049 | 546,388 | 5m 20.24s | -6,448.25372333 |
| Fill 3 | 1,881 | 548,269 | 5m 28.56s | -6,453.08540186 |
| dense | 147,886 | 696,155 | 6m 32.94s | -6,470.7119847 |
| Fill 4 | 1,893 | 698,048 | 6m 42.36s | -6,470.83263699 |
| target | 218,798 | 916,846 | 7m 25.36s | -6,471.95640611 |
| local | 89,430 | 1,006,276 | 8m 9.65s | -6,472.46567403 |
| quality | 6,807 | 1,013,083 | 8m 26.16s | -6,484.75754264 |
| verify | 100 | 1,013,183 | 8m 58.83s | -6,484.75754264 |
| replay | 100 | 1,013,283 | 10m 4.90s | -6,484.75754264 |

**100 vectors · official replay -6,484.75753784.**  ESA combine_scores + independent rectangle integration [Detailed replay](../../replay/quantum-communications-constellations.json).

## Timing

Research/setup 141.716 s, implementation 108.857 s and optimization/search 506.165 s. Latest recorded milestone 855.486 s; packaged replay. 32.679 s selection/validation + 66.069 s packaging/replay.

## Files

[Full external archive](https://drive.google.com/file/d/12DUe6uD7TsGpXMg8Maf4xD0586TQoOT6/view?usp=sharing) (original optimizer, final vectors, method report and available histories). The complete source report is in the archive. [Independent audit](../../verification.md). Public ranks are estimates, and no vectors were submitted.

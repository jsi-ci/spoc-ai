# Quantum Communications Constellations

SpOC 2023. **Independent local replay passed.**

The search uses SGP4 orbital-period structure, batched graph computation and joint rover placement to build a population of cost–quality trade-offs.

## Problem specification

### Quantum Communications Constellations

Two Walker orbital layers relay communications between seven motherships and four surface rovers. Minimize communication cost and weighted satellite infrastructure cost. 2 inequality residuals for satellite clearance and rover spacing. Set limit 100.

- Decision-vector length 20, including padding where applicable.
- 2 objective(s).
- [Official problem and leaderboard](https://optimize.esa.int/challenge/spoc-2-quantum-communications-constellations/p/quantum-communications-constellations) · [Official evaluator](https://api.optimize.esa.int/media/problems/spoc-2-quantum-communications-constellations-quantum-communications-constellatio_BpXhIVq.py).

## Outcomes (18 December 2026)

| Problem | Local | Public best | Estimated rank |
|---|---:|---:|---|
| Quantum Communications Constellations | −6,484.75753784174 (100-design set) | −6,466.645 | Estimated 1st |

## Approach and refinements

- **Resonance and geometry.** Tune the annual angular advance of Walker constellations relative to the planet, comparing equatorial, inclined and polar geometries. Mutations couple semi-major axis to eccentricity and inclination.
- **Rover placement.** Propagate each geometry once and compute shortest paths from the seven motherships jointly. Branch and bound selects four compatible sites, ultimately restricting attention to 29 promising sites.
- **Cost exchange and annealing.** Evolutionary populations share geometries across infrastructure budgets. Annealing polishes elements. Link-usage counts allocate quality spending, and routes are recomputed after adjustments.
- **Exact subset selection.** Select up to 100 nondominated feasible designs by dynamic programming for the capped hypervolume, then check every design with ESA's full NetworkX evaluator.

The separately supplied full journal confirms 1,013,077 accelerated evaluations and 206 official calls. The screen-based convergence curve uses a capped archive score; its slight numeric difference from ESA's score is shown separately. All 100 final vectors were independently replayed.

## Convergence and verification

### Quantum Communications Constellations

![Search history or final frontier](../../charts/quantum-communications-constellations.png)

Full journal. Exact 100-design capped hypervolume reconstructed from feasible accelerated objective pairs at sampled checkpoints. Separate official full-set checks use the recorded ESA score, not a mixed screening/evaluator archive.

Initial official validation ended at 538.831 s; final replay at 604.902 s from optimization start. [Original per-stage times and counts](../../quantum-stage-audit.json). The screen and official scores are separate.

![Final verified Pareto front](../../charts/quantum-communications-constellations-front.png)

Best shown at evaluation 1,013,183, log elapsed 8m 58.83s. First recorded complete official 100-design validation; screening convergence is separate.

| Mark | Evaluation | Log elapsed | Score | Logged stage |
|---|---:|---:|---:|---|
| 1 | 1 | 0.037s | -2,146.90400765 | survey |
| 2 | 2 | 0.037s | -2,850.58963864 | survey |
| 3 | 4 | 0.038s | -3,521.39255162 | survey |
| 4 | 6 | 0.039s | -5,156.0474375 | survey |
| 5 | 1,013,083 | 8m 26.16s | -6,484.75754264 | quality |
| 6 | 1,013,183 | 8m 58.83s | -6,484.75753784 | verify – official 100-set |

| Stage | Evaluations in stage | Last evaluation | Log elapsed | Capped score |
|---|---:|---:|---:|---:|
| survey | 28,000 | 28,000 | 12.334s | -5,684.79006468 |
| check | 6 | 28,006 | 29.825s | -5,684.79006468 |
| evolve | 99,113 | 127,119 | 1m 34.49s | -6,035.84144353 |
| resonance | 70,000 | 197,119 | 2m 33.35s | -6,062.75564268 |
| fill | 2,168 | 199,287 | 2m 52.86s | -6,402.60036932 |
| rings | 201,120 | 400,407 | 3m 59.34s | -6,423.99923771 |
| fill2 | 1,932 | 402,339 | 4m 5.73s | -6,433.02205297 |
| polish | 144,049 | 546,388 | 5m 20.24s | -6,448.25372333 |
| fill3 | 1,881 | 548,269 | 5m 28.56s | -6,453.08540186 |
| dense | 147,886 | 696,155 | 6m 32.94s | -6,470.7119847 |
| fill4 | 1,893 | 698,048 | 6m 42.36s | -6,470.83263699 |
| target | 218,798 | 916,846 | 7m 25.36s | -6,471.95640611 |
| local | 89,430 | 1,006,276 | 8m 9.65s | -6,472.46567403 |
| quality | 6,807 | 1,013,083 | 8m 26.16s | -6,484.75754264 |
| verify | 100 | 1,013,183 | 8m 58.83s | -6,484.75754264 |
| replay | 100 | 1,013,283 | 10m 4.90s | -6,484.75754264 |

Source log: `evaluations(3)(1).csv`. **100 vectors · official replay -6,484.75753784.**  ESA combine_scores + independent rectangle integration [Detailed replay](../../replay/quantum-communications-constellations.json).

## Timing

Research/setup 141.716 s, implementation 108.857 s and optimization/search 506.165 s. Latest recorded milestone 855.486 s; packaged replay. 32.679 s selection/validation + 66.069 s packaging/replay.

## Files

[Full external archive](https://drive.google.com/file/d/12DUe6uD7TsGpXMg8Maf4xD0586TQoOT6/view?usp=sharing) (original optimizer, final vectors, method report and available histories). Original report: `results-chatgpt/04 Quantum Communications Constellations/approach.md`. [Independent audit](../../verification.md). Public ranks are estimates, and no vectors were submitted.

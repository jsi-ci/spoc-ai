# Luna Tomato Advertising

SpOC 2026. **Independent local replay passed.**

Advertising is a sparse coverage problem with a continuous phase variable and a sharp feasibility threshold on signal error.

## Problem specification

### Luna Tomato Advertising

Select spacecraft counts and orbital phases so occultations reproduce a target Morse signal. Once mean squared error is at most 0.05, minimize spacecraft count. Orbital count and phase bounds; the MSE threshold is enforced by tiered objective rather than separate residual.

- Decision-vector length 4,674, including padding where applicable.
- 1 objective(s).
- [Official problem and leaderboard](https://optimize.esa.int/challenge/spoc-4-luna-tomato-advertising/p/tie-breaker) · [Official evaluator](https://api.optimize.esa.int/media/problems/spoc-4-luna-tomato-advertising-tie-breaker-1774861966944.py).

## Outcomes (18 December 2026)

| Problem | Local | Public best | Estimated rank |
|---|---:|---:|---|
| Luna Tomato Advertising | 28 spacecraft; MSE 0.0492619926333055 | 28 spacecraft | Tied best score |

## Approach and refinements

- **Pulse patterns.** Enumerate the phase crossings implied by the sampled signal, retaining 293,888 individual patterns with sufficiently large coverage gain.
- **Complementary coverage.** Use LP prices for difficult samples, graph-based pattern swaps, occasional worsening moves, and mixed-integer patches that alter multiple orbits jointly.
- **Pulse-edge tuning.** Use the narrow linear transitions at sample boundaries for continuous least-squares phase refinement. The best 28-spacecraft configuration has MSE 0.0492619926, below the 0.05 threshold.

The 27-spacecraft trials did not attain feasibility (best reported MSE 0.058487085); no certificate excludes a feasible 27-spacecraft solution. The 28-spacecraft result ties the public best.

## Convergence and verification

### Luna Tomato Advertising

![Search history or final frontier](../../charts/tie-breaker.png)

Official two-tier objective: infeasible signal-reconstruction scores retain their penalty. Log score axis handles the jump at feasibility.

Best shown at evaluation 248, log elapsed 2m 8.57s. First occurrence in the plotted stream.

| Mark | Evaluation | Log elapsed | Score | Logged stage |
|---|---:|---:|---:|---|
| 1 | 1 | 49.973s | 3,907.44310629 | wave28-0 |
| 2 | 2 | 50.033s | 3,904.16408114 | wave28-0_ramp |
| 3 | 7 | 50.195s | 3,900.30044107 | wave28-3 |
| 4 | 33 | 51.009s | 29 | wave29-0 |
| 5 | 248 | 2m 8.57s | 28 | w28_13-7_ramp |

Source log: `11 Luna Tomato Advertising/evaluations.csv`. **1 vector · official replay 28.**   [Detailed replay](../../replay/tie-breaker.json).

## Timing

Research/setup 153.673 s, implementation 219.557 s and optimization/search 901.648 s. Latest recorded milestone 1,274.878 s; last official score. Delivery time not recorded.

## Files

[Full external archive](https://drive.google.com/file/d/12DUe6uD7TsGpXMg8Maf4xD0586TQoOT6/view?usp=sharing) (original optimizer, final vectors, method report and available histories). Original report: `results-chatgpt/11 Luna Tomato Advertising/Approach.md`. [Independent audit](../../verification.md). Public ranks are estimates, and no vectors were submitted.

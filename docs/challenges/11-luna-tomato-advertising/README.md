# Luna Tomato Advertising

ESA Space Optimization Competition 2026. **Independent local replay passed.**

Advertising is a sparse coverage problem with a continuous phase variable and a sharp feasibility threshold on signal error.

## Problem specification

### Luna Tomato Advertising

Lunar advertising uses spacecraft transits and occultations to reproduce a prescribed sampled Morse-code signal. The candidate selects, for each orbit in the published catalogue, how many spacecraft occupy that orbit and the phase of each selected spacecraft. Their occultation patterns combine to form the signal, making phase optimization continuous and the count choices discrete. A mean squared error (MSE) threshold of 0.05 separates two tiers of the scalar objective: solutions below or at the threshold are ranked by spacecraft count; those above it receive a penalty tied to signal error. This hard target is embedded in the scoring function, not a separately returned constraint residual.

- **Decision variables:** 4,674 (779 integer-rounded orbit counts (0–5) and 3,895 continuous orbital phases.)
- **Problem type:** Mixed discrete/continuous signal design
- **Objectives:** 1. Spacecraft count once reconstruction error meets the threshold; otherwise a penalty depending on reconstruction error.
- **Explicit constraints:** 0 equality, 0 inequality. Orbital count and phase bounds; the MSE threshold is enforced by tiered objective rather than separate residual. Enforced through bounds, encoding, or fitness; no separately returned residual.
- [Official problem and leaderboard](https://optimize.esa.int/challenge/spoc-4-luna-tomato-advertising/p/tie-breaker) · [Official evaluator](https://api.optimize.esa.int/media/problems/spoc-4-luna-tomato-advertising-tie-breaker-1774861966944.py).

## Outcomes (18 December 2026)

| Problem | Local | Public best | Estimated rank |
|---|---:|---:|---|
| Luna Tomato Advertising | 28 spacecraft; MSE 0.0492619926333055 | 28 spacecraft | Tied best score |

## Approach and refinements

- **Convert phases into coverage patterns.** The optimizer identified crossings of the sampled occultation signal as phase varied, producing a finite set of individual spacecraft patterns. This turns much of the continuous phase search into choosing complementary columns in a coverage problem. After screening for sufficiently large gains in useful coverage, 293,888 individual patterns were retained for the combinatorial search.
- **Select complementary spacecraft patterns.** A linear programming relaxation assigned prices to hard-to-cover samples, giving a fast way to rank candidate patterns. Graph-based swaps exchanged overlapping patterns, with some worsening moves allowed to escape local minima. Smaller mixed-integer optimization patches reconsidered several orbits at once, which helped resolve conflicts where changing one orbit in isolation could not improve the signal.
- **Tune the phases at pulse boundaries.** Near sampled pulse edges, narrow linear transitions allow small changes in phase to change the reconstruction error even when the broad coverage pattern is unchanged. The solver performed continuous least-squares refinement within these intervals. The best feasible solution used 28 spacecraft and achieved mean squared error (MSE) of 0.0492619926, just below the required 0.05. Trials with 27 spacecraft remained infeasible, and no global lower bound excludes them. The conditional phase optimizer partitions at both pulse and signal-saturation breakpoints. Inside each interval the residual is affine in phase, so the one-dimensional least-squares minimum follows analytically; sweeps repeat this operation for each active spacecraft.

The 27-spacecraft trials did not attain feasibility (best reported MSE 0.058487085); no certificate excludes a feasible 27-spacecraft solution. The 28-spacecraft result ties the public best.

### Implementation evidence

The relevant source files below were inspected in the full experiment archive, relative to this challenge’s folder. The original report (Approach.md) provides the reported chronology and milestone outcomes. This was a targeted source-code cross-check, not an independent rerun of the original optimization.

- patterns.py — phase crossings and column generation
- pricing.py — relaxation
- pack.cpp and patch_mip.py — combinatorial search and integer patches
- evaluate.py and joint.py — conditional and joint phase refinement

## Convergence and verification

### Luna Tomato Advertising

![Search history or final frontier](../../charts/tie-breaker.png)

Official two-tier objective: infeasible signal-reconstruction scores retain their penalty. Log score axis handles the jump at feasibility.

Best shown at evaluation 248, elapsed search time 2m 8.57s. First occurrence in the plotted stream.

| Mark | Evaluation | Elapsed search time | Score | Logged stage |
|---|---:|---:|---:|---|
| 1 | 1 | 49.973s | 3,907.44310629 | wave28-0 |
| 2 | 2 | 50.033s | 3,904.16408114 | wave28-0_ramp |
| 3 | 7 | 50.195s | 3,900.30044107 | wave28-3 |
| 4 | 33 | 51.009s | 29 | wave29-0 |
| 5 | 248 | 2m 8.57s | 28 | w28_13-7_ramp |

**1 vector · official replay 28.**   [Detailed replay](../../replay/tie-breaker.json).

## Timing

Research/setup 153.673 s, implementation 219.557 s and optimization/search 901.648 s. Latest recorded milestone 1,274.878 s; last official score. Delivery time not recorded.

## Files

[Full external archive](https://drive.google.com/file/d/12DUe6uD7TsGpXMg8Maf4xD0586TQoOT6/view?usp=sharing) (original optimizer, final vectors, method report and available histories). The complete source report is in the archive. [Independent audit](../../verification.md). Public ranks are estimates, and no vectors were submitted.

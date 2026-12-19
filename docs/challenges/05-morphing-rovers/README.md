# Morphing Rovers

ESA Space Optimization Competition 2023. **Independent local replay passed.**

A specialized recurrent controller uses the published mission geometries, rather than trying to learn a general policy from scratch.

## Problem specification

### Morphing Rovers

A morphing rover must drive to a target sample on six terrain maps with five published scenarios per map. A single parameter vector determines both terrain-dependent mode definitions and the neural controller used to steer and select a mode. The controller receives local observations and the permitted navigation information rather than a full trajectory as its output. The simulated score penalizes unsuccessful recovery and inefficient traversal, and the same vector is assessed across all thirty missions. Mode constraints, changes of morphology and their safety/timing effects occur within the simulator and bounds rather than through separately returned constraint residuals.

- **Decision variables:** 19,133 (19,126 continuous controller/morphology parameters and seven integer entries.)
- **Problem type:** Controller and morphology optimization
- **Objectives:** 1. Average mission fitness across 30 sample-recovery scenarios.
- **Explicit constraints:** 0 equality, 0 inequality. Bounds and simulation-based penalties; seven discrete components. Enforced through bounds, encoding, or fitness; no separately returned residual.
- [Official problem and leaderboard](https://optimize.esa.int/challenge/spoc-2-morphing-rovers/p/morphing-rovers) · [Official evaluator](https://api.optimize.esa.int/media/problems/spoc-2-morphing-rovers-morphing-rovers-1681397490623.py).

## Outcomes (18 December 2026)

| Problem | Local | Public best | Estimated rank |
|---|---:|---:|---|
| Morphing Rovers | 1.364320993423462; all 30 missions recovered | 1.8563424348831177 | 1st of 19 |

## Approach and refinements

- **Optimize terrain-dependent modes.** Each of the four terrain masks uses level, forward slope, sideways slope and curvature. A cross-entropy-style search first evolved these parameters with simple direct steering, retaining the best 20 of each generation and drawing Gaussian perturbations and covariance-based offspring and then compared promising masks using routes optimized for them. The controller requests the best available mode while the original simulator manages switching delays and cooldown. This stages the morphology optimization before investing heavily in navigation.
- **Identify and condition on missions.** The thirty published scenarios have distinct initial target bearings. A recurrent network uses this bearing to remember the route's sector and uses the fraction of target distance remaining to select steering corrections. A first ten-band controller was optimized using evolutionary search and beam-search-generated alternatives, giving a score of 1.488724 after the first route-search stage.
- **Increase the controller's route resolution.** The controller used its prescribed 40 recurrent units to alternate between identifying the route and reading a stored correction, keeping that correction between updates. This accommodated thirty corrections per route without changing the allowed architecture. A compiled beam search explored alternative paths through local terrain patches, retaining fast routes while reserving alternatives that went around obstacles on different sides. The full-scenario score improved to 1.433217, with all thirty targets recovered. The implementation quantizes the initial bearing into a sector and represents it by a bipolar code; a matrix of route-specific offsets maps the memorized sector to a steering command for the active distance interval.
- **Refine individual routes and combine improvements.** Wider beams and refined terrain masks generated better route alternatives. Because tiny differences in the fast simulator could change the rounded terrain cell, the strongest alternatives were checked with ESA's simulator before replacement. Eight of nine individual replacements improved the aggregate full-scenario score, yielding 1.364321. The resulting controller specializes to the known initial bearings; its performance on unseen scenarios has not been assessed.

The solution is tailored to the 30 published test scenarios. No generalization to unseen terrain is demonstrated. Full-scenario scores and individual-route simulations are not interchangeable.

### Implementation evidence

The relevant source files below were inspected in the full experiment archive, relative to this challenge’s folder. The original report (approach.md) provides the reported chronology and milestone outcomes. This was a targeted source-code cross-check, not an independent rerun of the original optimization.

- forms.py — terrain mode search
- multiplex.py — recurrent network weight construction and bearing-sector codes
- beam.py — distance-threshold trajectory search
- transfer.py — individual-route replacement

## Convergence and verification

### Morphing Rovers

![Search history or final frontier](../../charts/morphing-rovers.png)

Whole-mission evaluations only, retaining the original global evaluation numbers. Official and accelerated scores are separate. Individual route trials have different semantics.

Best shown at evaluation 999,999, elapsed search time 10m 34.95s. First occurrence in the plotted stream.

| Mark | Evaluation | Elapsed search time | Score | Logged stage |
|---|---:|---:|---:|---|
| 1 | 1 | 20.711s | 2.27264022827 | base |
| 2 | 119,306 | 1m 58.14s | 1.61346828938 | Route check |
| 3 | 214,830 | 3m 21.37s | 1.48872435093 | Beam-search check |
| 4 | 585,611 | 6m 38.23s | 1.43321681023 | Deeper search check |
| 5 | 999,999 | 10m 34.95s | 1.36432099342 | Final route replacement check |

**1 vector · official replay 1.36432099342.** Cast the scalar rotation angle to Python float for torchvision 0.23; no evaluator source edits.  [Detailed replay](../../replay/morphing-rovers.json).

## Timing

Research/setup 144.719 s, implementation 42.092 s and optimization/search 634.946 s. Latest recorded milestone 938.804 s; last replay. Full replay finished after 938.804 s from the first clock; later delivery not timed.

## Files

[Full external archive](https://drive.google.com/file/d/12DUe6uD7TsGpXMg8Maf4xD0586TQoOT6/view?usp=sharing) (original optimizer, final vectors, method report and available histories). The complete source report is in the archive. [Independent audit](../../verification.md). Public ranks are estimates, and no vectors were submitted.

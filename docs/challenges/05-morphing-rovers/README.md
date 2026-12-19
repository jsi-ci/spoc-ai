# Morphing Rovers

SpOC 2023. **Independent local replay passed.**

A specialized recurrent controller uses the published mission geometries, rather than trying to learn a general policy from scratch.

## Problem specification

### Morphing Rovers

Optimize a rover’s mode definitions and neural controller for a simulated sample-recovery task on six published terrain maps, five scenarios per map. Minimize average mission fitness. Bounds and simulation-based penalties; seven discrete components.

- Decision-vector length 19,133, including padding where applicable.
- 1 objective(s).
- [Official problem and leaderboard](https://optimize.esa.int/challenge/spoc-2-morphing-rovers/p/morphing-rovers) · [Official evaluator](https://api.optimize.esa.int/media/problems/spoc-2-morphing-rovers-morphing-rovers-1681397490623.py).

## Outcomes (18 December 2026)

| Problem | Local | Public best | Estimated rank |
|---|---:|---:|---|
| Morphing Rovers | 1.364320993423462; all 30 missions recovered | 1.8563424348831177 | 1st of 19 |

## Approach and refinements

- **Direct steering and masks.** Evolve four terrain masks using forward/sideways slopes and curvature; begin with direct steering. Initial official score 2.272640 with 27 recovered samples.
- **Route-conditioned steering.** Distinct initial bearings identify the 30 scenarios. A recurrent network remembers a bearing sector and selects steering corrections as distance decreases. Ten-band evolved steering and beam search improve the score to 1.488724.
- **Thirty-band controller.** Fit 30 route corrections within the prescribed architecture. C++ beam search explores terrain-aware alternatives, with the simulator enforcing mode timing and cooldown. Score 1.433217, all 30 recovered.
- **Wider beams and route replacements.** Refine masks and recheck promising routes in ESA's simulator; combine individual improvements. Eight of nine replacements improve the aggregate, yielding 1.364321.

The solution is tailored to the 30 published test scenarios. No generalization to unseen terrain is demonstrated. Full-scenario scores and individual-route simulations are not interchangeable.

## Convergence and verification

### Morphing Rovers

![Search history or final frontier](../../charts/morphing-rovers.png)

Whole-mission evaluations only, retaining the original global evaluation numbers. Official and accelerated scores are separate. Individual route trials have different semantics.

Best shown at evaluation 999,999, log elapsed 10m 34.95s. First occurrence in the plotted stream.

| Mark | Evaluation | Log elapsed | Score | Logged stage |
|---|---:|---:|---:|---|
| 1 | 1 | 20.711s | 2.27264022827 | base |
| 2 | 119,306 | 1m 58.14s | 1.61346828938 | routecheck |
| 3 | 214,830 | 3m 21.37s | 1.48872435093 | beamcheck |
| 4 | 585,611 | 6m 38.23s | 1.43321681023 | deepcheck |
| 5 | 999,999 | 10m 34.95s | 1.36432099342 | transfercheck |

Source log: `05 Morphing Rovers /full_evaluations.csv`. **1 vector · official replay 1.36432099342.** Cast the scalar rotation angle to Python float for torchvision 0.23; no evaluator source edits.  [Detailed replay](../../replay/morphing-rovers.json).

## Timing

Research/setup 144.719 s, implementation 42.092 s and optimization/search 634.946 s. Latest recorded milestone 938.804 s; last replay. Full replay finished after 938.804 s from the first clock; later delivery not timed.

## Files

[Full external archive](https://drive.google.com/file/d/12DUe6uD7TsGpXMg8Maf4xD0586TQoOT6/view?usp=sharing) (original optimizer, final vectors, method report and available histories). Original report: `results-chatgpt/05 Morphing Rovers/approach.md`. [Independent audit](../../verification.md). Public ranks are estimates, and no vectors were submitted.

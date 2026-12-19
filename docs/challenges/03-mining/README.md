# Mine the Belt

SpOC 2022. **Independent local replay passed.**

A huge padded chromosome is replaced by a route graph and a continuous timing problem. The key is balancing the three mined materials against the time cost of refuelling.

## Problem specification

### Mine the Belt

Select an asteroid sequence, arrival epochs and mining durations while balancing three target materials and using fuel asteroids to replenish propellant. Maximize the minimum collected quantity. 1 equality and 9,999 inequality slots; physical feasibility and fuel limits enforced by the evaluator. Unused sequence slots are padding.

- Decision-vector length 30,000, including padding where applicable.
- 1 objective(s).
- [Official problem and leaderboard](https://optimize.esa.int/challenge/spoc-mining/p/mine-the-belt) · [Official evaluator](https://api.optimize.esa.int/media/problems/spoc-mining-mine-the-belt-1679404403080.py).

## Outcomes (18 December 2026)

| Problem | Local | Public best | Estimated rank |
|---|---:|---:|---|
| Mine the Belt | −11.046300325581022 | −10.82479917043413 | 1st of 34 |

## Approach and refinements

- **Transfer screening.** C++ computes nearby candidate Lambert transfers, translating delta-v into equivalent refuelling days. Two directed graphs retain roughly 24.6 and 50.1 million edges.
- **Route construction.** Dynamic programming with changing material and fuel prices generates promising asteroid/day states. The route collects mostly material 2 early, then moves inward for scarce materials 0 and 1.
- **Paired exchanges.** Forward and backward beam search replace route segments together to compensate material losses at distant locations. The last paired improvements move the yield floor from about 10.93868 to 11.04630.
- **Time polish.** A primal-dual interior-point solver adjusts arrival and stay times, harvest and fuel levels for a fixed route; each scored route passes the official evaluator.

The best has 60 distinct stops including the uncredited start, 44 material stops and 15 refuelling stops. The official evaluator checks the last arrival deadline, not the end of the last stay. The final credited stay follows day 1827.

## Convergence and verification

### Mine the Belt

![Search history or final frontier](../../charts/mine-the-belt.png)

Official evaluator values; running minimum

Best shown at evaluation 9,523, log elapsed 7m 36.12s. First occurrence in the plotted stream.

| Mark | Evaluation | Log elapsed | Score | Logged stage |
|---|---:|---:|---:|---|
| 1 | 1 | 2.927s | -9.43982031793 | initial/graph |
| 2 | 7 | 2.956s | -9.82772681162 | initial/graph |
| 3 | 626 | 1m 34.46s | -10.362747236 | sweep/0/117/0/polish |
| 4 | 1,563 | 3m 45.62s | -10.6147411612 | sweep/0/308/5/polish |
| 5 | 9,523 | 7m 36.12s | -11.0463003256 | paired/7598/9431/1/1/24-26/46-49 |

Source log: `03 Mining/evaluations.csv`. **1 vector · official replay -11.0463003256.**   [Detailed replay](../../replay/mine-the-belt.json).

## Timing

Research/setup 112.926 s, implementation 255.719 s and optimization/search 538.071 s. Latest recorded milestone 906.716 s; transfer audit. Optimization interval includes the completed transfer audit.

## Files

[Full external archive](https://drive.google.com/file/d/12DUe6uD7TsGpXMg8Maf4xD0586TQoOT6/view?usp=sharing) (original optimizer, final vectors, method report and available histories). Original report: `results-chatgpt/03 Mining/approach.md`. [Independent audit](../../verification.md). Public ranks are estimates, and no vectors were submitted.

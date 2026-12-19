# Mine the Belt

ESA Space Optimization Competition 2022. **Independent local replay passed.**

A huge padded chromosome is replaced by a route graph and a continuous timing problem. The key is balancing the three mined materials against the time cost of refuelling.

## Problem specification

### Mine the Belt

A spacecraft must harvest three material types from a catalogue of 10,000 asteroids, using other asteroids to replenish its propellant. Visiting a body consumes travel time and fuel, and productive stays compete with both travel and refueling for the mission's time budget. The sequence, arrival epochs and stay durations are optimized jointly; the scalar reward is the minimum of the three material yields. The published encoding includes the entire asteroid permutation and two timing arrays, although a practical solution visits only a small fraction of the catalogue. The constraint interface returns one permutation residual and 9,999 inequality slots for visiting epochs; other physical and fuel validity checks are incorporated in evaluation.

- **Decision variables:** 30,000 (10,000 integer asteroid indices and 20,000 continuous arrival/stay parameters, including unused padding.)
- **Problem type:** Mixed-integer routing and scheduling
- **Objectives:** 1. Negative smallest total of the three collected materials.
- **Explicit constraints:** 1 equality, 9,999 inequality. 1 equality and 9,999 inequality slots; physical feasibility and fuel limits enforced by the evaluator. Unused sequence slots are padding.
- [Official problem and leaderboard](https://optimize.esa.int/challenge/spoc-mining/p/mine-the-belt) · [Official evaluator](https://api.optimize.esa.int/media/problems/spoc-mining-mine-the-belt-1679404403080.py).

## Outcomes (18 December 2026)

| Problem | Local | Public best | Estimated rank |
|---|---:|---:|---|
| Mine the Belt | −11.046300325581022 | −10.82479917043413 | 1st of 34 |

## Approach and refinements

- **Screen transfers using orbital structure.** The problem's 30,000-entry encoding was too large and sparse to search directly. The optimizer propagated asteroid orbits and used a compiled Lambert solver for prograde, zero-revolution transfers between nearby bodies. To compare fuel use with route duration, the cost of velocity change was translated into the time needed to replace that propellant at a fuel asteroid. Two networks contained respectively about 24.6 and 50.1 million directed candidate transfers.
- **Construct material-balanced routes.** Search states represented a candidate asteroid and day, rather than a full padded chromosome. Dynamic programming retained promising partial routes under changing prices for fuel and each material, assigning a high value to scarce materials that would otherwise make the minimum yield small. The final route collected mainly material type 2 early in the mission and then moved inwards to acquire materials 0 and 1. Each retained label carries the three accumulated mining amounts, remaining fuel and a predecessor history. The search keeps a bounded number of labels in circular time slots, so this is not exhaustive resource-constrained dynamic programming.
- **Replace route sections jointly.** A beam search explored forward and backward replacements of route segments. An individually attractive change was not always beneficial when the objective depended on the least collected material, so replacements at disjoint positions were paired to compensate for losses in one material or fuel budget. The last paired changes increased the yield floor from about 10.93868 to 11.04630.
- **Optimize timing on the fixed route.** With the sequence fixed, a primal–dual interior-point optimization adjusted arrival and stay times, harvested quantities and fuel levels, maximizing a common lower bound across the three yields. This removes the discrete part of the decision from the continuous timing problem. The original evaluator then validated the full padded solution, including the constraints ignored by simpler transfer-screening approximations.

The best has 60 distinct stops including the uncredited start, 44 material stops and 15 refuelling stops. The official evaluator checks the last arrival deadline, not the end of the last stay. The final credited stay follows day 1827.

### Implementation evidence

The relevant source files below were inspected in the full experiment archive, relative to this challenge’s folder. The original report (approach.md) provides the reported chronology and milestone outcomes. This was a targeted source-code cross-check, not an independent rerun of the original optimization.

- dp.cpp — bounded-memory time-expanded labels
- physics.py and physics.cpp — flight-cost model and derivatives
- paired.py — compensating disjoint fragment selection
- polish.py — primal–dual fixed-sequence optimization

## Convergence and verification

### Mine the Belt

![Search history or final frontier](../../charts/mine-the-belt.png)

Official evaluator values; running minimum

Best shown at evaluation 9,523, elapsed search time 7m 36.12s. First occurrence in the plotted stream.

| Mark | Evaluation | Elapsed search time | Score | Logged stage |
|---|---:|---:|---:|---|
| 1 | 1 | 2.927s | -9.43982031793 | initial/graph |
| 2 | 7 | 2.956s | -9.82772681162 | initial/graph |
| 3 | 626 | 1m 34.46s | -10.362747236 | Route sweep and timing refinement |
| 4 | 1,563 | 3m 45.62s | -10.6147411612 | Route sweep and timing refinement |
| 5 | 9,523 | 7m 36.12s | -11.0463003256 | Paired route exchanges |

**1 vector · official replay -11.0463003256.**   [Detailed replay](../../replay/mine-the-belt.json).

## Timing

Research/setup 112.926 s, implementation 255.719 s and optimization/search 538.071 s. Latest recorded milestone 906.716 s; transfer audit. Optimization interval includes the completed transfer audit.

## Files

[Full external archive](https://drive.google.com/file/d/12DUe6uD7TsGpXMg8Maf4xD0586TQoOT6/view?usp=sharing) (original optimizer, final vectors, method report and available histories). The complete source report is in the archive. [Independent audit](../../verification.md). Public ranks are estimates, and no vectors were submitted.

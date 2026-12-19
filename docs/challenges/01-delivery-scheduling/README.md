# Delivery Scheduling

ESA Space Optimization Competition 2022. **Independent local replay passed.**

A difficult multi-material allocation problem becomes manageable by separating station-window selection from binary asteroid assignment.

## Problem specification

### Delivery Scheduling

The task couples a schedule for twelve delivery stations to the allocation of 340 asteroids. A station is active only during its chosen window, and selecting a station and transfer opportunity for an asteroid determines both its arrival time and contribution to the three material inventories. The objective maximizes the smallest of the 36 station–material totals, so improving an already well-supplied station is irrelevant unless it frees resources for a bottleneck. Each asteroid must occur once, the opportunity must exist, handover gaps must be long enough, and assigned arrivals must fall inside the appropriate window. The evaluator reports the negative of the minimum total.

- **Decision variables:** 1,044 (24 real-valued time-window endpoints and 1,020 integer-coded asteroid/station/opportunity fields.)
- **Problem type:** Mixed-integer scheduling
- **Objectives:** 1. Negative minimum delivered material quantity (maximin allocation).
- **Explicit constraints:** 2 equality, 2 inequality. 2 equality and 2 inequality residuals, plus bounds and assignment validity.
- The evaluator's get_nix() reports 680 integer components, but its actual documented chromosome and decoder use three integer-coded fields per asteroid (1,020 fields). The count here describes the encoding.
- [Official problem and leaderboard](https://optimize.esa.int/challenge/spoc-delivery-scheduling/p/delivery-scheduling) · [Official evaluator](https://api.optimize.esa.int/media/problems/spoc-delivery-scheduling-delivery-scheduling-1679475416464.py).

## Outcomes (18 December 2026)

| Problem | Local | Public best | Estimated rank |
|---|---:|---:|---|
| Delivery Scheduling | −9.593937873840332 | −9.593932151794434 | 1st of 20 |

## Approach and refinements

- **Search over station windows.** Rather than mutating all 1,044 decision variables together, the optimizer split the problem into a window-selection outer search and a transfer-assignment inner search. Simulated annealing explored permutations of the twelve stations and their eleven handovers, allowing a one-day separation. Adaptive prices attached more value to scarce station–material combinations, and the best eligible weighted transfer of each asteroid provided an inexpensive way to rank new window configurations.
- **Optimize the assignments.** For a fixed set of windows, the allowable choices for an asteroid are known. A linear programming relaxation provided an upper bound and helped screen alternatives; the HiGHS solver then solved the binary assignment problem by maximizing a shared lower bound on all 36 station–material totals. Restricted transfer sets, shifted window boundaries and a constraint programming solver with satisfiability techniques (CP-SAT) were explored. The best feasible design came from a fixed order and cuts with unrestricted eligible transfers. The model uses one binary variable per eligible transfer opportunity and one continuous variable for the common material floor. When handovers are flexible, monotone threshold flags enforce the one-day gap without making the flags binary themselves.
- **Refine the numerical evaluation.** The original winning schedule in asteroid-identifier order matched the public leader. The evaluator accumulates material in single-precision floating-point arithmetic, so reordering additions of the same quantities can change the last few digits. An exact subset dynamic program considered all possible orders of the 24 additions at the bottleneck station, retaining the best cumulative sum for every subset. This raised the reported score by about 0.000005722 without increasing the physical delivery.

The strict improvement is a floating-point effect, not additional physical material. The schedule's global optimality has not been proved.

### Implementation evidence

The relevant source files below were inspected in the full experiment archive, relative to this challenge’s folder. The original report (approach.md) provides the reported chronology and milestone outcomes. This was a targeted source-code cross-check, not an independent rerun of the original optimization.

- windows.py — annealing and adaptive search
- search.cpp — window search kernel
- finish.py — relaxation and mixed-integer assignment matrix
- ordering.py — subset recurrence for float32 ordering
- solve.py — fresh exploration and champion-window reconstruction

## Convergence and verification

### Delivery Scheduling

![Search history or final frontier](../../charts/delivery-scheduling.png)

Official evaluator values; running minimum

Best shown at evaluation 145, elapsed search time 14m 55.24s. First occurrence in the plotted stream.

| Mark | Evaluation | Elapsed search time | Score | Logged stage |
|---|---:|---:|---:|---|
| 1 | 1 | 1m 23.73s | -3.18668675423 | Linear-programming window search (seed 101) |
| 2 | 2 | 1m 23.74s | -8.8195142746 | Linear-programming window search (seed 101) |
| 3 | 3 | 1m 23.77s | -9.17920207977 | Linear-programming window search (seed 101) |
| 4 | 27 | 2m 44.23s | -9.52369117737 | Linear-programming window search (seed 301) |
| 5 | 145 | 14m 55.24s | -9.59393787384 | Subset dynamic programming (station 7, material C) |

**1 vector · official replay -9.59393787384.**   [Detailed replay](../../replay/delivery-scheduling.json).

## Timing

Research/setup 106.859 s, implementation 102.965 s and optimization/search 993.280 s. Latest recorded milestone 1,203.103 s; search stopped. Final replay and packaging not timed in the preserved report.

## Files

[Full external archive](https://drive.google.com/file/d/12DUe6uD7TsGpXMg8Maf4xD0586TQoOT6/view?usp=sharing) (original optimizer, final vectors, method report and available histories). The complete source report is in the archive. [Independent audit](../../verification.md). Public ranks are estimates, and no vectors were submitted.

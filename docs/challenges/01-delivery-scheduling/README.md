# Delivery Scheduling

SpOC 2022. **Independent local replay passed.**

A difficult multi-material allocation problem becomes manageable by separating station-window selection from binary asteroid assignment.

## Problem specification

### Delivery Scheduling

24 station-window endpoints and 340 asteroid triplets. Assign each asteroid, its delivery station, and a transfer opportunity. Maximize the weakest station/material delivery total. 2 equality and 2 inequality residuals, plus bounds and assignment validity.

- Decision-vector length 1,044, including padding where applicable.
- 1 objective(s).
- [Official problem and leaderboard](https://optimize.esa.int/challenge/spoc-delivery-scheduling/p/delivery-scheduling) · [Official evaluator](https://api.optimize.esa.int/media/problems/spoc-delivery-scheduling-delivery-scheduling-1679475416464.py).

## Outcomes (18 December 2026)

| Problem | Local | Public best | Estimated rank |
|---|---:|---:|---|
| Delivery Scheduling | −9.593937873840332 | −9.593932151794434 | 1st of 20 |

## Approach and refinements

- **Window search.** Simulated annealing over station orders and handovers uses adaptive prices for scarce materials. A linear relaxation screens candidate windows.
- **Integer assignment.** HiGHS maximizes the common floor across 36 station-material totals, allowing at most one transfer per asteroid. Relaxed choice sets, shifted boundaries and CP-SAT were tried. The winning MILP used unrestricted eligible transfers for its fixed windows.
- **Numerical polish.** An exact subset dynamic program orders the 24 additions at the bottleneck station to maximize the float32 sum. The ID-ordered schedule equals the public best. Reordering the same 314 transfers yields the entire reported 0.000005722 advantage.

The strict improvement is a floating-point effect, not additional physical material. The schedule's global optimality has not been proved.

## Convergence and verification

### Delivery Scheduling

![Search history or final frontier](../../charts/delivery-scheduling.png)

Official evaluator values; running minimum

Best shown at evaluation 145, log elapsed 14m 55.24s. First occurrence in the plotted stream.

| Mark | Evaluation | Log elapsed | Score | Logged stage |
|---|---:|---:|---:|---|
| 1 | 1 | 1m 23.73s | -3.18668675423 | lp9.55709594_flex0_seed101 |
| 2 | 2 | 1m 23.74s | -8.8195142746 | lp9.55709594_flex0_seed101 |
| 3 | 3 | 1m 23.77s | -9.17920207977 | lp9.55709594_flex0_seed101 |
| 4 | 27 | 2m 44.23s | -9.52369117737 | lp9.62010345_flex130_seed301 |
| 5 | 145 | 14m 55.24s | -9.59393787384 | subset_dp_station7_C |

Source log: `01 Delivery Scheduling/evaluations.csv`. **1 vector · official replay -9.59393787384.**   [Detailed replay](../../replay/delivery-scheduling.json).

## Timing

Research/setup 106.859 s, implementation 102.965 s and optimization/search 993.280 s. Latest recorded milestone 1,203.103 s; search stopped. Final replay and packaging not timed in the preserved report.

## Files

[Full external archive](https://drive.google.com/file/d/12DUe6uD7TsGpXMg8Maf4xD0586TQoOT6/view?usp=sharing) (original optimizer, final vectors, method report and available histories). Original report: `results-chatgpt/01 Delivery Scheduling/approach.md`. [Independent audit](../../verification.md). Public ranks are estimates, and no vectors were submitted.

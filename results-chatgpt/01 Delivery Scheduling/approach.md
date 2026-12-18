# ESA SpOC Delivery Scheduling

**Estimated first place by full-precision local score.** At 17:07 UTC on 18 December 2026, ESA's [public leaderboard](https://optimize.esa.int/challenge/spoc-delivery-scheduling/p/delivery-scheduling) listed 20 entrants. Lower scores are better. No submission was made.

| Result | Score |
| --- | ---: |
| Local best, evaluation 145 | −9.593937873840332 |
| Public leader | −9.593932151794434 |
| Local schedule in asteroid ID order, evaluation 144 | −9.593932151794434 |
| Public second | −9.571030616760254 |

**The margin comes entirely from floating-point summation.** Both local vectors deliver exactly the same 314 asteroids. Station 7 receives 9.593933 of material C in exact decimal arithmetic. ESA allows the assignment triples in any order. Its evaluator adds them sequentially using float32. Reordering the 24 triples at station 7 improved the official score by 0.0000057220458984375. Both scores display as −9.594 to three decimals.

## Search

1. **Place the windows.** Simulated annealing changed the station order and 11 handovers, reserving one day between stations. Adaptive weights priced scarce materials at each station. Each asteroid's best weighted option supplied a fast estimate for comparing windows.
2. **Choose transfers.** A linear relaxation screened proposals. HiGHS then selected binary transfers, at most one per asteroid, maximizing a common floor on all 36 station-material totals. I tested restricted choices, shifts of multiple boundaries, and CP-SAT feasibility. The winning run used a fixed order and cuts, unrestricted choices within them, a floor of 9.593928 and seed 10030.
3. **Order the rows.** For every subset of station 7's deliveries, a dynamic program retained the largest possible float32 sum of C. Addition is monotone, so it suffices to try each possible final term against the best smaller subset. This optimizes the order for this schedule. Global schedule optimality remains open.

The unmodified [ESA evaluator](https://api.optimize.esa.int/media/problems/spoc-delivery-scheduling-delivery-scheduling-1679475416464.py) returned both equalities zero, gap residual −0.01100003719329834 and zero arrivals outside windows. All 1,044 entries passed bounds. The shortest handover gap was 1.011 days.

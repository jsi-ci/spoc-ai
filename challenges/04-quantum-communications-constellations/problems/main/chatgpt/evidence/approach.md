# Quantum Communications Constellations

**Local score −6,484.757538 · estimated rank 1st · 18 December 2026**

ESA’s [public leaderboard](https://optimize.esa.int/challenge/spoc-2-quantum-communications-constellations/p/quantum-communications-constellations) displayed −6,466.645, −6,451.437 and −6,444.772 in the first three places. The local result leads the displayed best by **18.113 points**. The comparison is unofficial. No solution was uploaded to ESA.

## How the search worked

1. **Find repeating orbits.** ESA samples ten annual snapshots. Small changes in orbital radius can move a satellite far along its orbit a year later. I used SGP4 rates to tune the annual angular advance relative to the planet, then adjusted the semi-major axis when mutating inclination or eccentricity. I tested equatorial, inclined and polar patterns. Near-equatorial inner constellations worked particularly well.
2. **Choose rover sites jointly.** The search propagated each Walker constellation once per geometry and computed shortest paths from the seven motherships together. A branch-and-bound search picked four mutually compatible rover sites. The initial search considered all 100 sites. Later stages focused on 29 promising sites. The final set used sites 33, 60, 63 and 99 in 71 designs, and sites 19, 33, 63 and 99 in the other 29.
3. **Vary the cost.** Parallel evolutionary searches exchanged entire constellations across budgets. Annealing refined the orbital elements. For a fixed route, each link contributes a term in minus log quality. I estimated how often each constellation was used, allocated quality spending in proportion to these counts and recomputed routes after each adjustment. This produced many trade-offs from each good geometry.
4. **Choose the set.** I removed infeasible and dominated points. Dynamic programming maximized two-dimensional hypervolume over the screened candidates with at most 100 designs. After sorting by increasing infrastructure cost, appending point *i* after *j* adds the area (J1ⱼ − J1ᵢ) × (1.4 − J2ᵢ), starting at J1 = 1.2. The recurrence is exact for that finite archive. The orbital search remains heuristic.

## Verification

The screen uses single-precision path labels and treats rovers as terminals. I used ESA’s [unmodified evaluator](https://api.optimize.esa.int/media/problems/spoc-2-quantum-communications-constellations-quantum-communications-constellatio_BpXhIVq.py) for all 100 final vectors, including its full NetworkX graph, separation formulas and PyGMO score of −10,000 times hypervolume. The largest absolute J1 difference from screening was 5.70 × 10⁻⁹ or less.

All 100 were nondominated and feasible. The minimum reported separations were **3,244.114 km** for rovers and **261.438 km** for the satellite constraint, above the 3,000 km and 50 km thresholds. Replaying the saved JSON reproduced every objective and constraint and the score **−6484.75753784174**. These checks cover ESA’s sampled epochs. Continuous operation between samples was outside the scoring model.

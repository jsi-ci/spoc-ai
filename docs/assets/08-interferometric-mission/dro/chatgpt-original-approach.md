# ESA Interferometric Mission

Local results on 18 December 2026 • Lower scores are better

| Problem | Local ESA score | Public best | Estimated place | Search evaluations |
|---|---:|---:|---|---:|
| [Tiny DRO](https://optimize.esa.int/challenge/spoc-3-interferometric-mission/p/tiny-observatory-in-dro) | −0.14285714285714285 | −0.14285714285714285 | Joint 1st by score, likely row 8 | 7 |
| [Large DRO](https://optimize.esa.int/challenge/spoc-3-interferometric-mission/p/large-observatory-in-dro) | −1.9851279000594886 | −1.9232599643069601 | 1st | 228,092 |
| [Large HALO](https://optimize.esa.int/challenge/spoc-3-interferometric-mission/p/large-observatory-in-halo) | −1.7209994051160025 | −1.5960737656157051 | 1st | 221,257 |

**Estimated combined rank is 1st.** The public scores were unchanged between 19:35:45 and 19:45:31 UTC. ESA assigns points by row. Putting the new Tiny tie after all seven existing entries gives 34.1111 points, ahead of the next entrant's recalculated 33.4444. The current leader has 36.5556 before inserting a new entrant. The seven Tiny ties appear in chronological order. How ESA would place another tie was not independently confirmed. No submission was made.

## What the search optimizes

The [challenge description](https://optimize.esa.int/challenge/spoc-3-interferometric-mission/About) and [repository README](https://github.com/esa/SpOC3/tree/main/Challenge%202%20Interferometric%20Mission) show a maximum. The three downloadable evaluators instead negate the **minimum** of the three sums of plane fill factors. I followed the evaluators, including the same 1.23 divisor at both later epochs, strict cropping and asymmetric edge cells.

For each projected plane, count distinct nonzero displacement vectors up to sign. A count of *d* gives *2d + 1* occupied autocorrelation entries, including zero. For grid width *g*, divide by *(2g − 1)²*. This replaces the FFT during search. The untouched ESA programs then scored every logged formation locally. All 449,356 scores matched exactly.

| Best formation | Epoch 0 | Epoch 1 | Epoch 2 | First occurrence in search |
|---|---:|---:|---:|---|
| Tiny DRO | 30 | 30 | 30 | 7 |
| Large DRO | 1,668 | 1,670 | 1,667 | 192,232 |
| Large HALO | 1,475 | 1,445 | 1,445 | 172,780 |

The counts sum the three planes separately, treating opposite displacements as one. Large DRO beats the public bottleneck by 52 such displacements. Large HALO gains 105.

## How the solutions were found

**Tiny DRO.** The propagation is linear in six initial coordinates. I sampled six well-conditioned position coordinates and rejected states leaving the grid. Five satellites yield at most ten unordered pairs per plane. The seventh formation attained all ten on every plane at every epoch, proving optimality at −63/441.

**Large DRO.** I represented a satellite by nine cell indices. Each cell gives an interval constraint on a linear combination of the initial state. Eliminating the six independent coordinates leaves three residual equations. A small set of linear inequalities tests whether the intervals can satisfy those equations together. For a move, hold 39 satellites fixed, compute the missing baselines each new projected cell could contribute, then join promising positions across the three epochs subject to those inequalities. Simulated annealing, varying epoch weights and restarts helped balance the three sums. All 40 satellites remain visible.

**Large HALO.** Keeping every satellite visible strongly restricts the second observation. I searched formations in which a few satellites leave the grid at the last observation. For these satellites I solved directly for initial states from the first two positions and verified that they leave the final grid. The best formation keeps 40, 40 and 37 satellites. Precomputing which pairs of later positions admit an initial position made deeper searches practical. The final pass perturbed a few satellites at a time and repaired each formation using the same baseline counts.

The saved vectors use linear programming to maximize distance from cell boundaries for continuously visible satellites. Both large results are feasible local records, with no proof of global optimality.

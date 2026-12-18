# Luna Tomato Advertising

**Score 28 · MSE 0.0492619926333055 · estimated joint first by score**

ESA’s unmodified evaluator accepted 28 spacecraft on 22 orbits, with at most three on any orbit. The fleet uses one distant retrograde and 27 Lyapunov spacecraft. It accumulated 133.50000004 squared-error units across 2,710 samples. The limit is 135.5.

The [public tie-breaker leaderboard](https://optimize.esa.int/challenge/spoc-4-luna-tomato-advertising/p/tie-breaker) showed 28, 29, 29, 29, 32, 34, 35, 36, 37 and 42 on 18 December 2026 at 21:33:34 UTC. A score of 28 matches the leader. No submission was made. This comparison concerns the public problem ranking. The [competition deadline](https://www.esa.int/gsp/ACT/news/spoc-2026/) was 30 June 2026.

## How the search worked

1. **Turn phases into pulse patterns.** Between sample crossings, most phase changes leave the signal unchanged. I enumerated crossings using the official phase formulas, including the second pulse train. Screening for a gain of at least 28 samples over an empty signal retained 293,888 individual patterns.
2. **Choose complementary patterns.** I solved a relaxed coverage problem with SciPy and HiGHS. Its prices favor spacecraft that cover samples that are hard to reach. A Python driver used a C++ graph search to swap overlapping patterns, sometimes accepting worse moves to escape local minima. I also solved smaller mixed-integer problems to change several orbits at once.
3. **Tune the pulse edges.** I tested the narrow linear transitions in the official windows and optimized the phase within each interval by least squares. Every full candidate was checked with ESA’s `udp.fitness`. I used lower MSE to choose among equal feasible scores.

| Spacecraft | Lowest measured MSE | Feasible |
| ---: | ---: | :--- |
| 27 | 0.058487085 | No |
| 28 | 0.049261993 | Yes |
| 29 | 0.045756458 | Yes |

The search is heuristic. I found no feasible 27-spacecraft fleet and have no proof of optimality. The CSV includes all official fitness calls, including repeats. Internal graph moves and fractional solver states use separate approximations. The [official evaluator](https://api.optimize.esa.int/media/problems/spoc-4-luna-tomato-advertising-tie-breaker-1774861966944.py) and all three datasets were accessible. A missing README illustration had no effect on the generated target.

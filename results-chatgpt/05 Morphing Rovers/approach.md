# Morphing Rovers

**1.364320993423462 · 30 of 30 samples recovered · estimated first place**

The same 19,133 numbers controlled all 30 missions. ESA’s [public leaderboard](https://optimize.esa.int/challenge/spoc-2-morphing-rovers/p/morphing-rovers) had 19 entries on 18 December 2026. Its lowest score was 1.8563424348831177, so this local result was 26.50% lower. No submission was made. The [2023 event](https://act.esa.int/projects/spoc-2023/) has ended.

## How it works

The four terrain masks each use four parameters for level, forward slope, sideways slope and curvature. I first evolved these parameters with direct steering toward the target. Then I compared promising masks using routes optimized for each design. The controller always requests the best available mode. The simulator enforces the delay and cooldown.

The 30 initial bearings are distinct. A recurrent network reads the bearing on the first step, remembers its sector and uses the fraction of distance remaining to select steering corrections. Its 40 recurrent units alternate between identifying the route and reading a correction, holding that correction between updates. This makes 30 corrections per route possible within the prescribed architecture. The controller uses only permitted observations at runtime. It is specialized to the published missions and has no demonstrated ability to generalize to unseen ones.

For each route, beam search tries many turns at each distance threshold. It keeps fast paths while reserving space for alternatives on different sides of terrain features. Python coordinates the search and a C++ kernel simulates the 11 × 11 terrain patches in parallel. Small numerical differences can change the rounded map cell, so I rechecked promising alternatives with ESA’s simulator. Eight of nine individual replacements improved the score.

| Stage | ESA mean | Samples |
|---|---:|---:|
| Direct steering and constant masks | 2.272640 | 27 |
| Evolved ten-band steering | 1.613468 | 28 |
| Ten-band beam search | 1.488724 | 29 |
| Thirty-band recurrent controller | 1.433217 | 30 |
| Wider beams and refined masks | 1.382524 | 30 |
| Final combined rover | **1.364321** | **30** |

The unmodified [ESA evaluator](https://api.optimize.esa.int/media/problems/spoc-2-morphing-rovers-morphing-rovers-1681397490623.py) returned the same final value in four complete local runs, including an AVX2 check. The longest mission took 464 moves. Only full ESA fitness values are used for the leaderboard comparison.

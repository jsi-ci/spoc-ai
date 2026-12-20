# Torso Decompositions · optimization results

All three populations scored better than the public leaders in the [ESA challenge](https://optimize.esa.int/challenge/spoc-3-torso-decompositions/About). I retrieved the standings twice on 18 December 2026. The second ESA response, at 20:17:44 UTC, was identical to the first. Lower problem scores win.

| Board | Vertices | Vectors | Official local score | Public best | Improvement | Estimated place |
|---|---:|---:|---:|---:|---:|---:|
| [Small](https://optimize.esa.int/challenge/spoc-3-torso-decompositions/p/small-graph) | 1,357 | 16 | −1,829,923 | −1,829,919 | 4 | 1st of 15 |
| [Medium](https://optimize.esa.int/challenge/spoc-3-torso-decompositions/p/medium-graph) | 1,399 | 20 | −1,755,492 | −1,745,122 | 10,370 | 1st of 11 |
| [Large](https://optimize.esa.int/challenge/spoc-3-torso-decompositions/p/large-graph) | 2,426 | 20 | −5,503,437 | −5,493,062 | 10,375 | 1st of 12 |

These places include one hypothetical new entrant. Under the [official scoring rules](https://github.com/esa/SpOC3#scoring-and-winner-selection), first place on each problem earns 10, 40/3 and 160/9 points respectively. That gives **41.111111 points and estimated first place on the combined Torso board**, whose current leader has 38.444444 points. This comparison covers Torso only. The wider SpOC event required other challenges and closed on 30 June 2024. The public boards still reflect later entries. Nothing was submitted.

## How the solver works

An eliminated vertex joins its remaining neighbors into a clique. For an entire connected eliminated component, the fill therefore makes its external boundary a clique. The search tries to eliminate as few vertices as possible while limiting the size of those boundaries and the subsequent elimination degrees.

**Small.** Eight square grids attach by single corners to a tree. For each width from 1 through 15, the solver sweeps the grids that fit. In larger grids it preserves a triangle at the attachment and an additional corner. When the target width is one below the side length, two vertices at an adjacent corner fit. A local chordal ordering saves the attachment for last. A final one-vertex torso covers width zero.

**Medium.** Eight vertices link a dense 370-vertex region to the remaining 1,029 vertices. The solver searches the regions separately, with those eight vertices held until the end for most candidates. It groups vertices with identical closed neighborhoods, anneals weighted elimination orders and searches for interiors with small external boundaries. It also lets the eight vertices move after the dense region has been eliminated. This reduced the best full-graph width from 274 in the initial sweep to 220.

**Large.** Three cliques contain 300, 400 and 500 vertices. At high widths, the solver removes vertices with few external neighbors and uses dynamic programming to choose which shared neighbors to expose. Around width 128, it removes some neighboring low-degree vertices with the cliques. At smaller widths, a minimum cut trades the number of retained interior vertices against the size of their boundary. Every resulting permutation is checked for excessive fill.

**Selecting the population.** A Python bitset simulator records elimination degrees and reuses them across thresholds. A degree over 500 at any step triggers the official 501 penalty. After discarding dominated pairs, sort by increasing threshold. Adding a pair with threshold t and width w after a pair of width v contributes (n − t)(v − w) to the hypervolume. For the first pair use v = n. Dynamic programming maximizes this sum for at most 20 vectors. Selection is exact over the generated candidates. Global optimality remains unproved.

## Verification and coverage

ESA’s original Python functions `udp.fitness` and `combine_scores` ran locally on all 56 selected vectors and their three populations. A separate replay from the saved JSON files reproduced every objective pair and score. The main search logged 214,230 complete vector and threshold evaluations across 645 generated orders, including repeats. Intermediate orders on individual graph regions and partial dynamic programming states have no challenge score and are excluded from that count.

I used the official statement, figures, graph files, scoring code, file format, public standings and ranking rules. Each graph matched its [official repository copy](https://github.com/esa/SpOC3/tree/main/Challenge%201%20Torso%20Decompositions/data) byte for byte. Two legacy ESA event links returned HTTP 404. The repository provided the rules and timeline, and all three evaluators, inputs and public boards were accessible. I excluded competitor solutions and solution descriptions.

## Measured wall time

On 18 December 2026 the clock began at the first timed tool action. These consecutive UTC intervals count parallel work once. Initial graph-specific implementation overlapped research. Solver improvements continued during optimization. The timings describe wall-clock phases and cannot isolate CPU time spent writing each solver.

| Phase | Start UTC | End UTC | Seconds |
|---|---|---|---:|
| Official research, data and setup | 20:03:57.401 | 20:08:06.183 | 248.782 |
| Shared implementation before the first run | 20:08:06.183 | 20:08:48.138 | 41.955 |
| Optimization, tuning and interim checks | 20:08:48.138 | 20:17:02.277 | 494.140 |
| Final Large verification | 20:17:02.277 | 20:17:28.351 | 26.073 |
| Packaging work and leaderboard refresh | 20:17:28.351 | 20:18:13.763 | 45.413 |
| Fresh replay from the saved JSON | 20:18:13.763 | 20:18:46.224 | 32.461 |
| Log audit, regeneration and documentation | 20:18:46.224 | 20:21:28.202 | 161.977 |

The measured elapsed time through documentation was **1050.801 seconds**. The first official check of each final population had finished after **810.950 seconds**. Archive validation and file delivery followed. The accompanying chat reports the final total including those steps.

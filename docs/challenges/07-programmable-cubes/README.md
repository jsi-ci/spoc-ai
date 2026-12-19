# Programmable Cubes

ESA Space Optimization Competition 2024. **Independent local replay passed.**

Bidirectional assembly searches turn a single long, difficult construction sequence into two matching partial layouts, followed by path shortening.

## Problem specification

### Programmable Cubes — International Space Station (ISS)

The starting configuration contains 148 typed programmable cubes that must be rearranged to form the International Space Station (ISS) target. Each command selects a cube and a permitted pivot operation, with legality determined by the current local geometry and overall connectivity. The target distinguishes cube types, so reaching a target location with the wrong type does not count as a full match. Candidate command sequences are decoded and simulated in order, and the score rewards the quality of the final typed layout and fewer commands. The simulator handles illegal transitions and the command limit; there are no separate equality or inequality residuals.

- **Decision variables:** 12,001 (12,001 integer command fields (up to 6,000 command pairs plus a stop marker).)
- **Problem type:** Discrete command planning
- **Objectives:** 1. Target-layout mismatch and command economy combined into a scalar score.
- **Explicit constraints:** 0 equality, 0 inequality. Discrete command legality, state evolution, command limits and stop marker. Enforced through bounds, encoding, or fitness; no separately returned residual.
- [Official problem and leaderboard](https://optimize.esa.int/challenge/spoc-3-programmable-cubes/p/iss) · [Official evaluator](https://api.optimize.esa.int/media/problems/spoc-3-programmable-cubes-iss-1737044022682.py).

### Programmable Cubes — James Webb Space Telescope (JWST)

This larger programmable-cube instance asks for an assembly of the James Webb Space Telescope (JWST), using 643 typed cubes. The same legal movement model and scalar fitness as the International Space Station instance apply. The challenge is to plan a long sequence of interdependent moves while intermediate configurations remain legal; the positions available to a cube change whenever its neighbors move. A full typed match establishes the desired assembly, while shorter valid sequences receive a better score. The increased size makes direct search over complete command sequences impractical and favors search methods that organize or decompose the structure.

- **Decision variables:** 60,001 (60,001 integer command fields (up to 30,000 command pairs plus a stop marker).)
- **Problem type:** Discrete command planning
- **Objectives:** 1. Target-layout mismatch and command economy combined into a scalar score.
- **Explicit constraints:** 0 equality, 0 inequality. Discrete command legality, state evolution, command limits and stop marker. Enforced through bounds, encoding, or fitness; no separately returned residual.
- [Official problem and leaderboard](https://optimize.esa.int/challenge/spoc-3-programmable-cubes/p/jwst) · [Official evaluator](https://api.optimize.esa.int/media/problems/spoc-3-programmable-cubes-jwst-1737044036375.py).

### Programmable Cubes — Enterprise

Enterprise is the largest programmable-cube assembly instance, involving 1,472 typed cubes and the same local pivot commands as the smaller spacecraft. The task is a high-dimensional discrete planning problem in which a legal action depends on the evolving connected configuration. The scorer judges progress towards the precise typed target and rewards economical command sequences. Its nominal vector includes a large amount of unused padding once the stop marker is reached. The solver must conserve connectivity and maneuverable surface access while bringing cubes of every type to their intended positions.

- **Decision variables:** 200,001 (200,001 integer command fields (up to 100,000 command pairs plus a stop marker).)
- **Problem type:** Discrete command planning
- **Objectives:** 1. Target-layout mismatch and command economy combined into a scalar score.
- **Explicit constraints:** 0 equality, 0 inequality. Discrete command legality, state evolution, command limits and stop marker. Enforced through bounds, encoding, or fitness; no separately returned residual.
- [Official problem and leaderboard](https://optimize.esa.int/challenge/spoc-3-programmable-cubes/p/enterprise) · [Official evaluator](https://api.optimize.esa.int/media/problems/spoc-3-programmable-cubes-enterprise-1737043826459.py).

## Outcomes (18 December 2026)

| Problem | Local | Public best | Estimated rank |
|---|---:|---:|---|
| Programmable Cubes — International Space Station (ISS) | −0.992452087008; 148/148 cubes | −0.991190476190 | 1st of 8 |
| Programmable Cubes — James Webb Space Telescope (JWST) | −0.990902740741; 643/643 cubes | −0.981553044444 | 1st of 8 |
| Programmable Cubes — Enterprise | −0.994376338028; 1,472/1,472 cubes | −0.986096338028 | 1st of 8 |

## Approach and refinements

- **International Space Station (ISS).** The initial layout and the required typed target were both explored: a forward beam constructed reachable partial layouts, while a backward beam tried moves in reverse from the desired configuration. Minimum-cost matching between equal-type cubes estimated how far a partial layout remained from the other side. Connectivity checks filtered illegal moves. The two searches could join at a matching intermediate configuration, producing a complete legal sequence of 347 commands rather than requiring a forward search to land exactly on the target. The source explicitly uses Tarjan articulation points to prohibit moving cubes whose removal would disconnect the structure.
- **James Webb Space Telescope (JWST) and Enterprise.** For the two larger structures, the method identified positions accessible from both the initial and target assemblies with breadth-first search (BFS). Matching prices guided the assignment of cubes to useful positions, while penalties for blocking later movements and local relocation of obstructing cubes helped resolve access conflicts. This made search over the growing structure more tractable than applying the same unstructured command search to tens of thousands of encoded positions. Full typed matches were constructed for each target. When both sides agree on cube types at all occupied positions, the target-side path is reversed and its commands inverted to produce the complete construction.
- **Shorten the resulting paths.** After establishing a legal full assembly, the solver optimized smaller sections of an existing command sequence. With other commands fixed, the moving cube sees a time-dependent surface of permissible locations. Dynamic programming found a shorter route through that surface and considered exchanging the destinations of equal-type cubes. Alternating the time direction and window size exposed further shortcuts without sacrificing the final arrangement.

The final layouts have complete typed matches (148, 643 and 1,472 cubes) using 347, 1,910 and 3,906 commands respectively. The original report records a corrected search-bound assertion and all 6,163 commands checked independently.

### Implementation evidence

The relevant source files below were inspected in the full experiment archive, relative to this challenge’s folder. The original report (Approach.md) provides the reported chronology and milestone outcomes. This was a targeted source-code cross-check, not an independent rerun of the original optimization.

- iss_search/iss.cpp — bidirectional beam, assignment costs and articulation tests
- meet/core.cpp — same-type reachability, randomized unblocking and inverted commands
- native/construct.cpp — assignment-guided construction
- polish/polish.cpp — time-dependent path shortening

## Convergence and verification

### Programmable Cubes — International Space Station (ISS)

![Search history or final frontier](../../charts/iss.png)

Complete command vectors, including partial matches and replays. Archived report states all search scores were independently scored by the original evaluator.

Best shown at evaluation 7,522, elapsed search time 6m 0.63s. First occurrence in the plotted stream.

| Mark | Evaluation | Elapsed search time | Score | Logged stage |
|---|---:|---:|---:|---|
| 1 | 1 | 1.325s | -0.234136390359 | ISS search |
| 2 | 3 | 3.894s | -0.281407407407 | ISS search |
| 3 | 7 | 9.546s | -0.988558495003 | ISS search |
| 4 | 80 | 1m 43.09s | -0.990711934156 | ISS search |
| 5 | 7,522 | 6m 0.63s | -0.992452087008 | Final assembly campaign |

**1 vector · official replay -0.992452087008.**   [Detailed replay](../../replay/iss.json).

### Programmable Cubes — James Webb Space Telescope (JWST)

![Search history or final frontier](../../charts/jwst.png)

Complete command vectors, including partial matches and replays. Archived report states all search scores were independently scored by the original evaluator.

Best shown at evaluation 240, elapsed search time 6m 6.04s. First occurrence in the plotted stream.

| Mark | Evaluation | Elapsed search time | Score | Logged stage |
|---|---:|---:|---:|---|
| 1 | 1 | 0.489s | -0.191554377778 | Bidirectional matching |
| 2 | 2 | 6.897s | -0.442403518519 | Reverse search |
| 3 | 3 | 1m 4.63s | -0.984167911111 | Reverse search |
| 4 | 15 | 2m 6.09s | -0.98644937037 | Path shortening |
| 5 | 240 | 6m 6.04s | -0.990902740741 | Final assembly campaign |

**1 vector · official replay -0.990902740741.**   [Detailed replay](../../replay/jwst.json).

### Programmable Cubes — Enterprise

![Search history or final frontier](../../charts/enterprise.png)

Complete command vectors, including partial matches and replays. Archived report states all search scores were independently scored by the original evaluator.

Best shown at evaluation 176, elapsed search time 6m 50.53s. First occurrence in the plotted stream.

| Mark | Evaluation | Elapsed search time | Score | Logged stage |
|---|---:|---:|---:|---|
| 1 | 1 | 0.295s | -0.213869921753 | Bidirectional matching |
| 2 | 2 | 18.513s | -0.437535492958 | Reverse search |
| 3 | 3 | 1m 21.99s | -0.989751862285 | Reverse search |
| 4 | 9 | 1m 59.45s | -0.991495399061 | Reverse search |
| 5 | 176 | 6m 50.53s | -0.994376338028 | Final assembly campaign |

**1 vector · official replay -0.994376338028.**   [Detailed replay](../../replay/enterprise.json).

## Timing

Research/setup 164.928 s, implementation 95.375 s and optimization/search 439.776 s. Latest recorded milestone 700.079 s; last search evaluation. Subsequent delivery time not recorded.

## Files

[Full external archive](https://drive.google.com/file/d/12DUe6uD7TsGpXMg8Maf4xD0586TQoOT6/view?usp=sharing) (original optimizer, final vectors, method report and available histories). The complete source report is in the archive. [Independent audit](../../verification.md). Public ranks are estimates, and no vectors were submitted.

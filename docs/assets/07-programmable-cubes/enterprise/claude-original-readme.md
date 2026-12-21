# SpOC-3 Programmable Cubes — optimisation approach and results

## What the problem rewards
Fitness `f = -(F - F0)/(1 - F0)`, with `F = 0.9·C/N + 0.1·(1 - L/Lmax)`. Each missing cube costs about `1/(N - C0)`
(ISS 0.0079, JWST 0.0020, Enterprise 0.00088). Each command costs `0.1/(1 - F0)/Lmax`
(ISS 2.2e-5, JWST 4.8e-6, Enterprise 1.4e-6). So completing the target comes first, and the move count comes second.
Illegal commands still count, so every solution produced here contains only legal moves.

## Pipeline (all code in `code/src`)
1. **Exact simulator in C** (`core.h`). It re-implements `ProgrammableCubes` and `CubeMoveset.py` on an occupancy grid,
   including the "first matching pattern wins" rule and the cut-vertex test. It was cross-checked against the official
   UDP on random command sequences (thousands of legal and illegal moves, ISS and JWST): final positions were identical.
   Every reported score was then re-computed with the unmodified official UDP (`official_eval.py`).
2. **Constructive planner** (`plan.h`, `pl.h`). It works on macro-moves: one movable cube travels to one target cell
   along an exact shortest path, found by BFS over that cube's legal commands with the rest of the ensemble fixed.
   A cube that is not a cut vertex can follow any such path without disconnecting the ensemble.
   * **Candidate score**: path length, plus a weighted reduced cost from a Hungarian assignment of misplaced cubes to empty
     target cells (proxy cost `α·d* + (1-α)·L1`, where `d*` is the free-space move metric that allows diagonal 180° pivots),
     plus small shape-based terms and Gumbel noise.
   * **Dynamic assembly DAG** (the main fix for the thick JWST mirror and the Enterprise saucer). The still-empty target
     cells are disassembled offline under the real move rules, with already placed cells held fixed. Each cell's exit
     corridor (swept cells) and supporting cells become precedence constraints, and a cell may be filled only when the
     constraints allow it. This prevents sealing holes that pivot moves can never enter again.
   * **Invariants**: a relaxed-reachability check (placed cubes are obstacles, misplaced cubes are removable) and a local
     entry-move check reject fills that would cut off an empty target cell or trap a misplaced cube.
   * **Fallbacks when no productive move exists**, in this order: clear misplaced cubes that block a DAG corridor;
     a verified three-step repair (park a placed cube, fill the hole, return the cube); **hole migration** (a relay chain of
     same-type placed cubes moves a sealed hole outward until a free cube can fill it, found by Dijkstra over hole
     positions); a relocation that unlocks a productive move; last-resort recovery. A Zobrist visited-state table
     prevents revisiting configurations.
3. **Optimiser** (`opt3.c`): random restarts with randomly sampled planner parameters, plus a large-neighbourhood search
   that keeps a random prefix of the incumbent (optionally biased towards its end) and re-plans the rest with a new seed and
   parameters. Every candidate is **truncated at its best-scoring prefix**, which matters for incomplete runs. Every evaluated
   candidate is logged.
4. **Post-processing** (`postopt.c`): merges separate macros of the same cube into one shortest path, removes round trips,
   and re-validates by full simulation. **End-game continuation** (`endgame.c`): replays a solution and continues it with
   the end-game tools.

What did not work (tried and abandoned): pure greedy (deadlocks), static onion layers, a static disassembly DAG
(it becomes infeasible as the real state diverges), planning in reverse (target → initial), and a meet-in-the-middle
hybrid. The last two failed because the hard part of the reverse problem is the cut-vertex chains of the initial tree.

## Results (official UDP fitness, measured on this machine)
See `summary.json` and `RESULTS.md` (written by `finalize.py`) for the final numbers and leaderboard comparison.

## Reproduce
```
pip install numpy numba scipy matplotlib
# copy the official files (programmable_cubes_UDP.py, CubeMoveset.py, problems/, data/) from
# github.com/esa/SpOC3 "Challenge 3 Programmable Cubes" into code/official/
sh code/build.sh && sh code/run_all.sh
```
Solutions are random-seeded but deterministic for a given seed and parameter row in the CSV logs.

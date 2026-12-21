# Retrospective report: SpOC-3 "Programmable Cubes" optimisation experiment

This report is supplied identically in the chat and as `explanations.md`. I prepared it on 2026-12-21 (from 08:42 CET), after the experiment had ended at 02:49:51 CET.

While preparing it, I ran no optimisation, simulation or objective-function evaluation. I only inspected the workspace read-only:
- listed files and read code and logs;
- computed MD5 checksums;
- diffed the official code files;
- counted moves in solution files;
- computed descriptive statistics over the existing CSV logs;
- recomputed the FNV-64 fingerprints of three solution files.

The only change to the workspace is this new file, `/home/claude/spoc3/explanations.md`. No existing artifact was modified.

## 0. Evidence conventions

- **[F]**: verified for this report from a preserved file (path given).
- **[T]**: recorded in the session transcript at the time, either as visible tool output or in my own messages summarising tool output. The raw output is no longer available and was not saved to a file, so it cannot be re-checked now.
- **[I]**: retrospective interpretation.
- **[U]**: uncertain or unavailable.

Paths are relative to `/home/claude/spoc3/` unless they start with `/`. Times are CET (UTC+1). The experiment ran from 2026-12-20 23:17:53 to 2026-12-21 02:49:51 [F: `/home/claude/.t_start`; the end time is the start plus 12,718 s, the last elapsed-time printout].

---

## 1. Experimental setting

### 1.1 Problem and objective
- **Instances** [F: `official/problems/*.json`]:
  - ISS: N = 148 cubes, 3 types, L_max = 6,000 commands.
  - JWST: N = 643 cubes, 6 types, L_max = 30,000.
  - Enterprise: N = 1,472 cubes, 10 types, L_max = 100,000.
- **Fitness**: f = −(F − F0)/(1 − F0), with F = 0.9·C/N + 0.1·(1 − L/L_max).
  - C is the number of target cells occupied by a cube of the correct type.
  - L is the number of commands before the first −1. Illegal commands also count in L.
  - [T: challenge page; F: `official/programmable_cubes_UDP.py`]
- **F0 offsets**: 0.233784 / 0.300156 / 0.305435. These imply C0 = 22 / 143 / 336 cubes already correct at the start [F: arithmetic on the JSON constants].

### 1.2 Sources of the official code and data
- **GitHub copy**: esa/SpOC3, shallow clone at commit `b45d23bb1950212510fde3d7b6159e9f9f6fbad4` (2025-01-16), in `/home/claude/ext/SpOC3`. Copied to `official/`; the UDP and `CubeMoveset.py` there are byte-identical to the clone [F: diff].
- **Platform copy**: the workspace shell could not reach `api.optimize.esa.int` (curl failed) [T]. I retrieved the three platform evaluation files with a web-scraping tool and saved them as `/home/claude/ext/official/{iss,jwst,enterprise}_official.py`.
- **Re-check for this report** [F: diff]:
  - The three platform files differ from each other only in their last line, `udp = programmable_cubes_UDP('<name>')`.
  - Against the GitHub UDP, they differ only in a header-comment spelling, the `folder_path`/`sys.path` setup, the JSON path line, and the trailing instance creation. The evaluation logic is identical.
- **Not retrieved from the platform**: `CubeMoveset.py` and the data files (`.npy`). The GitHub versions were used.
  - During the experiment I checked that C0 computed from the data matched `fitness_offset`. Both the data and the problem JSONs came from GitHub, so that check shows the repository is internally consistent, not that it equals the platform's data [I].
  - This corrects my end-of-experiment statement that the data "match the official problem settings exactly" (see Section 11).

### 1.3 Leaderboard snapshot used for comparison
The leaderboards were read once, on 2026-12-20 at about 23:18 CET, with the web-scraping tool [T]. Scores are as displayed, rounded to 3 decimals.

| Rank | ISS | JWST | Enterprise |
|---|---|---|---|
| 1 | anonymous2905 −0.991 | anonymous1561 −0.982 | anonymous1561 −0.986 |
| 2 | anonymous3651 −0.990 | anonymous8354 −0.981 | anonymous8354 −0.985 |
| 3 | anonymous8354 −0.986 | anonymous2905 −0.979 | anonymous2905 −0.979 |
| 4 | anonymous1837 −0.981 | anonymous3651 −0.954 | anonymous3651 −0.978 |
| 5 | anonymous2725 −0.975 | anonymous2725 −0.875 | anonymous2725 −0.902 |
| 6 | anonymous7483 −0.830 | anonymous1837 −0.864 | anonymous1837 −0.546 |
| 7 | anonymous7658 −0.179 | anonymous7658 −0.043 | anonymous7658 −0.009 |
| 8 | anonymous2552 0.186 | anonymous2552 0.185 | anonymous2552 0.199 |

The combined-leaderboard formula is not published [T]; no combined rank is estimated.

### 1.4 Computing environment
- **Hardware**: 2 CPU cores, no GPU [T: environment description; `nproc` returns 2 now].
- **Software installed now**: Python 3.13.18, numpy 2.5.3, numba 0.68.1, scipy 1.18.1, gcc 13.3.0 (Ubuntu 24.04), Linux 6.18.44 [F]. These are assumed to be the versions used during the experiment. The version printout from the start of the session is no longer available [U].
- **Compilation**: all C code was compiled with `gcc -O3 -march=native` (with `-lm`) [T: build commands; `deliverables/code/build.sh`].
- **Worker restart**: the worker process restarted once, at about 02:31. Both running campaigns survived; `ps` showed them still running afterwards [T].

---

## 2. Chronological summary of the approaches attempted

Times come from timing markers and file modification times where available [F]; otherwise they are reconstructed from the order of the transcript [T]. A modification time shows only a file's last change.

| # | Time | Approach / action | Recorded outcome |
|---|---|---|---|
| 1 | 23:17:53–23:22:43 | **Research**: challenge pages, leaderboards, GitHub clone, platform code via scraper, diffs. | Platform logic identical to GitHub [T, re-checked F]. |
| 2 | 23:22–23:23 | **Data export and lower bounds**: assignment bounds with L1 and with the free-space move metric d* (allows 180° diagonal pivots). | L1 bounds 478 / 2,139 / 4,491 moves; d* bounds 276 / 1,372 / 2,787. Moves needed (with C = N) to round strictly better than the leaders: ≤ 390 / ≤ 3,674 / ≤ 9,376 [T]. |
| 3 | 23:23 | **Exact C simulator** (`src/core.h`, `src/sim.c`) and cross-check against the official UDP (`src/test_sim.py`): 3 ISS sequences of 3,000 random commands, 1 JWST sequence of 6,000. | Final positions identical in all 4 tests [T]. Enterprise was never cross-checked this way [T]. |
| 4 | 23:24 | **Greedy v1** (`src/greedy.c`): repeatedly moves the (movable misplaced cube, nearest empty same-type target) pair with the smallest exact BFS path length. | Deadlocked on all three problems. Partial outputs survive: `/tmp/iss_1..3.txt` (377 / 418 / 389 moves), `/tmp/jwst_1.txt` (1,414), `/tmp/ent_1.txt` (3,815) [F]. Correct-cube counts not retained [U]. |
| 5 | 23:24–23:26 | **Diagnostics and planner v2** (`src/greedy_diag.c`, `src/planner.c`, `src/planner_diag.c`): outside-reachability ("virtual reach") invariant, neighbour bonus, candidate slack. | Still deadlocked. Causes found: enclosed (sealed) target cells, trapped misplaced cubes, chains of misplaced cut-vertex cubes [T]. |
| 6 | ≈23:27–23:35 | **Planner library** `src/pl.h` plus restart driver `src/run.c`; recovery by parking; anti-cycling exclusions. | `/tmp/test_iss.csv`: 5 runs, 134–140 of 148 correct, recovery counter at its cap of 301 (cycling) [F]. |
| 7 | 23:35–≈23:45 | **Onion layers** of the target (`src/layers.c`; 6- then 26-neighbourhood), local entry-move check, exact escapability test, progressive candidate widening. | Still failing; the onion constraint created its own deadlocks [T]. `src/initchk.c`: 23 of 126 misplaced ISS cubes immobile at the start, about 20 % on the larger problems [T]. |
| 8 | ≈23:45–23:59 | **Relaxed-reachability invariant, onion off, static disassembly DAG**, soft-DAG fallback, least-damage forced moves. | First complete ISS solutions: 576–622 moves in fixed-parameter tests [T]. With random parameters (`/tmp/t.csv`): 36 runs, 33 complete, best 538 moves [F]. Official check of a 558-move solution: −0.987862 [T]. |
| 9 | 23:59–00:01 | **Analysis**: `src/anal.py`; JWST single run. | The greedy's realised assignment had Σd* = 380 and ΣL1 = 634, against optimal matchings of 276 / 478 [T]. JWST: 525/643 at 2,012 moves, deadlocked (`/tmp/tj.csv`) [F]. |
| 10 | 00:00–00:02 | **Hungarian assignment guidance** (`src/assign.h`): reduced cost weighted by λ in the candidate score. | `/tmp/t2.csv`: 40 runs, 23 complete, best 543 [F]. |
| 11 | ≈00:05–01:15 | **JWST robustness series**, all in `pl.h` (see below). | None completed JWST. Surviving end states: `/tmp/dbg3_jwst.log` 624/643 (forced 11, recovery cap hit), `/tmp/j_dag1s2.log` 630/643 (forced 20), `/tmp/j_dag0.log` with DAG off 569/643 (forced 39) [F]. Other outcomes [T]. |
| 12 | 01:18–01:22 | **Reverse planning** (plan from target to initial; `plan.h` reverse mode, `src/revrun.c`, `src/revdump.c`) and a **meet-in-the-middle hybrid** (`src/revstop.c`, `src/fwdrun.c`, `src/hybrid.py`). | No reverse run completed [F: `revrun` writes a chromosome only on completion, and none exists]. Hybrid (3 ISS seeds): reverse parts 386 / 361 / 427 moves, forward parts 611 / 622 / 820 moves, no combined chromosome produced [F: `/tmp/hy_ISS_*`]. |
| 13 | 01:28–02:02 | **Neighbourhood diagnostics** (`src/dbg5.c`; showed checkerboard-like holes in the JWST mirror), strict-support entry check, sweep bias, corridor blocker clearing, fallback statistics, DAG-aware relocation before the DAG-off fallback, recovery-cap test. | ISS complete at 567 moves (`/tmp/i1.log`) [F]. JWST still cycling at 622 / 624 with recovery counts 1,406 / 1,048 under a cap of 3,000 (`/tmp/j1.log`, `/tmp/j2.log`) [F]. Enterprise test: 1,451/1,472 at 6,850 moves when stopped (`/tmp/e1.log`) [F]. |
| 14 | 02:03 | **Optimiser driver** `src/opt.c` (restarts, LNS, best-prefix truncation, CSV logging); 60 s smoke test. | `/tmp/opt_iss_test.csv`: 13 rows, best 511 moves [F]. |
| 15 | 02:04:38 | **Logged campaigns start**: ISS c1 and Enterprise c1 with binary `src/opt`. | See Section 3.6. |
| 16 | 02:04–02:11:26 | **New end-game tools** in `pl.h`: hole migration, two exclusion-retry bug fixes, verified three-step repair, recovery-cap check. | Last modification of `src/pl.h` at 02:11:26 [F]. Outcomes [T]. |
| 17 | 02:13–02:14 | `src/opt2.c` (LNS cut bias, `no_force` argument); `src/postopt.c` (macro merging). | postopt: ISS unchanged at 470; Enterprise 7,642 → 7,612 moves [T; F: `solutions/Enterprise_post.txt` has 7,612 moves]. |
| 18 | 02:17–02:18 | **End-game continuation** (`src/endgame.c`) on the Enterprise solution. | +76 moves, 1,465 → 1,471 correct; official −0.98805092 [F: `logs/Enterprise_stage2.csv`, `solutions/Enterprise_eg1.txt`]. Enterprise c1 stopped; JWST c1 (`src/opt2`, `no_force` = 1) started 02:18:30. |
| 19 | 02:20–02:21 | **Correlation analysis** of the ISS c1 log; `src/opt3.c` with narrowed λ and α sampling. | λ correlated +0.244 with move count over complete restarts [T]. |
| 20 | 02:25 | ISS c1 stopped after 1,260 s; ISS c2 (`src/opt3`) started from the 470-move incumbent. | [F: logs] |
| 21 | 02:27 | JWST c1 stopped after 2 evaluations (560/643; both hit the recovery cap); JWST c2 (`src/opt3`, `no_force` = 0) started. | [F: `logs/JWST_raw1.csv`, `runs/jwst_opt1.log`] |
| 22 | ≈02:31 | Worker process restart. | Campaigns survived [T]. |
| 23 | 02:32–02:35 | End-game continuation on the JWST incumbent (615/643, 3,339 moves). | +703 moves, +2 correct; score worse (−0.92875); not kept [F: `runs/jwst_endgame_try.log`, `logs/JWST_stage2.csv`]. |
| 24 | 02:44:31 | Both campaigns stopped manually; post-processing. | ISS 470 (no change); JWST 3,645 → 3,611; Enterprise 7,688 → 7,644 [F]. |
| 25 | 02:48–02:49:51 | Stage logging, official verification (`src/finalize.py`), `RESULTS.md`, zip archive. | [F] |

**Item 11 in detail** [T]: the steps were made in this order:
1. Zobrist visited-state tabu.
2. Removal of the virtual-reach invariant.
3. A "free-support" relaxed model (identical forced events; reverted).
4. Support relocation, later with real-cube verification and a per-cell attempt cap.
5. A single-unfill sealed-hole repair macro.
6. Support edges in the static DAG (more forced moves: 37 / 28).
7. Top-down disassembly keys (29 forced).
8. Forced moves disabled (stall at about 582/643).
9. Interiorness bonus (no gain).
10. Dynamic DAG.
11. Dynamic DAG with support edges.

---

## 3. The final optimisation algorithm

### 3.0 Which code produced each final solution
No single algorithm version produced all three final solutions [F]:

| Problem | Final file (MD5) | Production chain |
|---|---|---|
| ISS | `solutions/ISS_final.txt` = `ISS_c1_best.txt` = `ISS_best.txt` (`ac9f4d25…`) | Campaign ISS c1 (binary `src/opt`), evaluation 1,867 at 717.49 s: an LNS move with cut at move 438. Planner seed 5791706627681512825; λ = 2.4278, α = 0.0909, window 2, slack 3, temp 0.4582, w_nbr 0.0460, w_unlock 0.3288, w_far 0.0056, `use_entry` 1. 470 moves, 148/148. The file's FNV-64 fingerprint `a99e3d4016a95cc7` matches the log row. postopt made no change. |
| Enterprise | `solutions/Enterprise_final.txt` (`af974d0a…`) | `Enterprise_best.txt` (campaign Enterprise c1, binary `src/opt`, evaluation 2: LNS cut at 1,938; 7,642 moves, 1,465/1,472; fingerprint `9ec660b63172767f` matches) → postopt → `Enterprise_post.txt` (7,612) → `endgame`, seed 1, 400 s CPU limit → `Enterprise_eg1.txt` (7,688, 1,471/1,472) → postopt → `Enterprise_final.txt` (7,644, 1,471/1,472). |
| JWST | `solutions/JWST_final.txt` (`fd5a9234…`) | `JWST_best.txt` (campaign JWST c2, binary `src/opt3`, evaluation 3 at 1,289.89 s: LNS cut at 2,544; seed 8064223435985810194; 3,645 moves, 617/643; fingerprint `f186940fbe583048` matches) → postopt → `JWST_final.txt` (3,611 moves). |

- `src/opt` was compiled at 02:03 from a revision of `pl.h` that was **not preserved**; `src/pl.h` was changed again up to 02:11:26 [F: modification times].
- Based on the transcript, that earlier revision lacked hole migration, the verified three-step repair, the two exclusion-retry fixes and the recovery-cap check before them. Everything else is believed identical to the final `pl.h` [I/T]. This cannot be verified from files [U].
- `opt2`, `opt3`, `postopt` and `endgame` were built from the final `pl.h`/`plan.h`/`core.h`/`assign.h` [F: modification times].

The description below is the final source revision (`src/pl.h`, `src/opt3.c`, `src/postopt.c`, `src/endgame.c`; identical copies in `deliverables/code/src/` [F: `cmp`]).

### 3.1 Representation and simulator
- **Decision vector**: a sequence of (cube index, command 0–5) pairs ending in −1. Only legal moves are ever emitted. `apply_cmd` aborts the program ("BUG illegal move") if the planner ever proposes an illegal one [F: `pl.h` `push_move`].
- **Simulator** (`core.h`): a 3D occupancy grid with a 6-cell margin.
  - Pivot patterns are copied from `CubeMoveset.py`, including the rule that the first matching pattern wins.
  - The connectivity test mirrors the official BFS (`is_removable`).
  - Articulation points (cut vertices) are computed for all cubes at once with an iterative Tarjan algorithm (`compute_ap`).
- **Scoring in C** (`score_of` in `opt3.c`) implements the official formula. It matches the official UDP for the verified final solutions (e.g. ISS: −0.98977660 in the log vs −0.9897766019988 official) [F].

### 3.2 Constructive planner (macro-moves)
**State and macro-move.** A macro-move sends one non-cut-vertex misplaced cube along an exact shortest path to an empty target cell of its type. The path comes from a BFS over the cube's legal commands with all other cubes fixed (`plan.h` `bfs_cube`, `bfs_cube_full`). Because the rest of the ensemble stays connected when this cube is removed, every step along the path is legal.

**Per-run initialisation.**
- `reset_state` restores the official initial configuration.
- `ctx_new` performs one-time precomputation:
  - Onion layers (`compute_layers`). Unused, because `onion_nb` = 0.
  - A static disassembly DAG (`compute_dag`, seed 1). Not used for gating, because `dyn_dag` = 1; it only prints "DAG: N edges".
  - The target centroid.
- `run_greedy` resets the visited-state set, exclusions, tabu list, priority cell and support-attempt counters.

**One step (`greedy_step`)** [F: `pl.h` lines ≈900–948]:
1. If every cube is correct, stop (success).
2. If λ > 0 and the assignment is invalid or `reassign` steps old, recompute the Hungarian assignment per type. The cost is `proxy` = α·d* + (1−α)·L1, where d* = max(largest coordinate difference, ⌈L1/2⌉).
3. Recompute the dynamic DAG if it is invalid or 20 steps old (`dd_every` = 20).
4. Take a relaxed-reachability snapshot and compute articulation points.
5. **First pass**: for every movable misplaced cube (shuffled, then ordered by a cached distance estimate), run a BFS up to the current best distance + `slack`. Goal cells must match the cube's type and be allowed by the DAG. This yields the best distance.
6. **If no productive move exists**, apply these fallbacks in order:
   1. Drop the anti-cycling exclusions and retry.
   2. Recompute the DAG and retry.
   3. `clear_blockers`: move a misplaced cube that occupies, or lies in the exit corridor of, a DAG-allowed empty target cell.
   4. If the recovery counter exceeds `recov_cap`, fail.
   5. `lookahead_repair`: a verified 3-step macro (park a placed cube, fill a hole with a free cube, return the parked cube to a DAG-allowed target of its type).
   6. `hole_migrate`: a relay chain of same-type placed cubes moves a hole until a free cube can fill it. It runs Dijkstra over hole positions (≤ 50 expansions, ≤ 256 nodes); relay edges are same-type non-cut-vertex cubes within L∞ ≤ 3 that reach the hole within 8 moves; the goal test is whether one of the 4 nearest movable same-type cubes reaches it within 60 moves.
   7. A DAG-aware relocation (`recover` in productive-only mode).
   8. Retry once with the DAG disabled.
   9. `do_recovery`: `repair_holes` (single unfill macro), then up to 30 `recover` relocations until a productive move exists. It fails when `recov` > `recov_cap` or no option remains.
7. **Otherwise, collect candidates** (`greedy_collect_and_move`). The BFS depth limit widens over {best + slack + window, +4, +10, ∞}. Each (cube, goal) pair gets the score

   s = d − w_nbr·(occupied neighbours of goal) − w_unlock·[cube is a leaf attached to a misplaced cut vertex] + w_far·(distance of goal from target centroid) + λ·max(0, proxy − u_c − v_g) − 1000·[goal is the priority cell] + w_sweep·(…) − w_int·(…) + noise

   - u_c, v_g are Hungarian dual values.
   - Noise is −temp·ln(U) if temp > 0, otherwise 10⁻⁶·U.
   - w_sweep = w_int = 0 in every logged run.

   The 600 best-scoring candidates are checked with `move_damage`, and the first with zero damage is executed.
   - If none has zero damage, `support_relocate` tries to make the endangered cells reachable (≤ 1,200 options, verified with real cubes).
   - Next, exclusions are dropped and collection retried.
   - Finally: if `no_force` = 1 or no candidate exists, call `do_recovery`. Otherwise execute the least-damaging candidate among the first 64 per widening level (a "forced" move).

**Constraint handling.**
- **Legality** is guaranteed by construction (legal BFS edges; cut-vertex test).
- **Types**: a goal must have the cube's type.
- **Move budget**: L_max (`C->fail`).
- **Assembly precedence** comes from the dynamic DAG (`compute_dag_dynamic`):
  - Correctly placed target cells are held fixed.
  - The remaining target cells are removed one at a time, each preferably by a direct exit move into the outside region, otherwise by a BFS exit of at most 12 moves.
  - Each cell's exit corridor (destination cells plus the pattern cells that must be empty) yields edges "this cell before the corridor cells".
  - Support edges (`dd_support` = 1): still-unremoved target cells that support a move on the exit path must be filled before this cell.
  - Cells with no exit are removed without edges.
- **Damage function** (`move_damage`):
  - (a) Relaxed reachability, with correctly placed cubes as obstacles and any cube or target cell as support (`rr_free_support` = 0). Each empty target cell or misplaced-cube position that becomes unreachable costs 3.
  - (b) If `use_entry` = 1, each nearby empty target cell (L∞ ≤ 3) that loses its last relaxed entry move costs 2.
  - (c) The outside-reachability check is disabled (`use_vreach` = 0).
- **Anti-cycling**:
  - a Zobrist visited-state set (2²¹ slots);
  - exclusions after a parking move (the parked cube, and the cell it vacated);
  - a 64-entry tabu list of parking (cube, cell) pairs;
  - a cap of 2 support attempts per cell;
  - `recov_cap`.

**End of a run.** A run ends on success, on failure of the fallback chain, or when the move budget is exhausted.

### 3.3 Optimisation driver (`opt3.c`; `opt.c`/`opt2.c` differ only as noted in 3.5)
- **Initialisation**: an optional incumbent file, used only in ISS c2 (`ISS_c1_best.txt`).
- **Each evaluation**:
  1. Sample planner parameters (Section 3.5).
  2. **LNS** with probability `p_lns` when an incumbent exists:
     - draw a cut position u·L_incumbent, with u uniform; if `cut_bias` > 0, then with probability 0.6 u is replaced by u^(1/(1+cut_bias)), which favours later cuts;
     - replay the incumbent's prefix;
     - complete the solution with the planner under the new parameters and seed.
  3. Otherwise, a **restart** from the initial configuration.
- **Best-prefix truncation**: re-simulate the generated move list, score every prefix (the empty prefix scores 0), and keep the best prefix.
- **Acceptance** (elitist): replace the incumbent if the score improves by more than 10⁻¹² or is equal with fewer moves.
- **Logging**: one CSV row per evaluation, in iteration order (columns in Section 6.2).
- **Stopping**: a wall-clock limit `tlim`. In practice every campaign was stopped manually before its limit (Section 3.6).

### 3.4 Post-processing and end-game continuation
- **`postopt.c`** (≤ 20 rounds, first improvement), checked by full re-simulation:
  1. drop illegal or no-op moves;
  2. for each macro (maximal run of moves by one cube), find that cube's next macro;
  3. if the cube returns to its start, try deleting both macros;
  4. otherwise replace both with a BFS shortest path from the start to the final position (depth limit: old length − 1).
  5. Accept only if no move becomes illegal and the correct count does not drop.
- **`endgame.c`**: replays a solution, prints an analysis of the remaining defects, then continues with `greedy_step`. Settings: w_nbr 0.3, slack 2, temp 0, w_unlock 0.5, w_far 0, check_trap 2, park_depth 12, λ 1.0, α 0.5, reassign 10, window 2, `no_force` = 1, `recov_cap` = 150 (the context's recovery counter starts at 0). It stops at a CPU-time limit or when `greedy_step` stops returning progress, and writes the full continued sequence **without** best-prefix truncation. In the JWST run it stopped on the recovery cap (`recov 151`) [F]. For the Enterprise run the stop reason was not recorded [U]; a first unsaved run (240 s limit) and the saved run (400 s) reported the same result [T], which suggests it stopped before the time limit [I].

### 3.5 Parameter settings
**Sampled per evaluation** [F: source]:

| Parameter | `opt` (ISS c1, Enterprise c1) | `opt2` (JWST c1) | `opt3` (ISS c2, JWST c2) |
|---|---|---|---|
| w_nbr | U[0, 0.6] | same | same |
| slack | U{0, 1, 2, 3} | same | same |
| temp | 0 w.p. 0.3, else U[0, 1] | same | same |
| w_unlock | U[0, 1.5] | same | same |
| w_far | U[−0.2, 0.2] | same | same |
| λ | 0 w.p. 0.15, else U[0.3, 3.3] | same as `opt` | 0 w.p. 0.4, else U[0, 1.2] |
| α | U[0, 1] | same as `opt` | U[0.4, 1.0] |
| window | U{0, …, 5} | same | same |
| use_entry | Bernoulli(0.5) | same | same |
| fixed | check_trap 2, park_depth 12, reassign 1 (N ≤ 300) or 10 | same | same |
| cut_bias / no_force from command line | not available | yes | yes |

**Fixed settings in the final `pl.h`** [F]: `dag_on` = 1, `dyn_dag` = 1, `dd_every` = 20, `dd_support` = 1, `dag_support` = 0, `dag_key` = 0, `onion_nb` = 0, `use_vreach` = 0, `use_support` = 1, `rr_free_support` = 0, `use_holemig` = 1, `pre_recover` = 1, `w_int` = 0, `w_sweep` = 0, default `no_force` = 0, default `recov_cap` = 400 (overridden by the drivers).

For the `opt` binary, `no_force` is believed to have defaulted to 0 [T/I; source not preserved, U].

The narrowed λ/α ranges in `opt3` were motivated by a median-based correlation. The parameter set that produced the ISS final solution (λ = 2.43, α = 0.09) lies **outside** those narrowed ranges [F]. Whether this contributed to ISS c2 finding no improvement is unknown [U].

### 3.6 Campaigns and stopping
Elapsed times in the logs are relative to `runs/iss_t0` = `runs/ent_t0` = 02:04:38 and `runs/jwst_t0` = 02:18:30 [F].

| Campaign | Binary | seed0 | tlim (s) | p_lns | recov_cap | cut_bias | no_force | Ran (CET) | Rows | Best kept |
|---|---|---|---|---|---|---|---|---|---|---|
| ISS c1 | `opt` | 101 | 1,800 | 0.7 | 80 | – | 0 (believed) | 02:04:38–≈02:25:38 (last row 1,260.4 s) | 3,905 (1,215 restart, 2,690 LNS) | 470 moves, 148/148 |
| Enterprise c1 | `opt` | 201 | 1,800 | 0.5 | 600 | – | 0 (believed) | 02:04:38–≈02:18:30 (832 s) | 3 | 7,642 moves, 1,465/1,472 (−0.98283546) |
| JWST c1 | `opt2` | 301 | 2,400 | 0.6 | 400 | 0 | 1 | 02:18:30–≈02:27 | 2 | 2,876 moves, 560/643 (−0.82030) |
| ISS c2 | `opt3` | 102 | 2,400 | 0.85 | 80 | 0.5 | 1 | ≈02:25:39–02:44:31 | 2,481 (364 restart, 2,117 LNS) | no improvement over 470 |
| JWST c2 | `opt3` | 302 | 3,000 | 0.5 | 400 | 0.5 | 0 | ≈02:27:47–02:44:31 | 4 (2 restart, 2 LNS) | 3,645 moves, 617/643 (−0.93063900) |

- All five campaigns were stopped manually with `pkill` before their time limits [T: commands; F: elapsed times].
- ISS c1 completion rates: 777 / 1,215 restarts (64 %); 2,444 / 2,690 LNS runs (91 %). Complete restarts took 496–809 moves (median 572); complete LNS runs 470–753 (median 495).
- ISS c2: 273 / 364 restarts complete (min 486, median 558); 1,919 / 2,117 LNS runs complete (min 470, median 485).
- Across both ISS campaigns, 14 distinct 470-move chromosomes were found (by fingerprint) and none shorter [F: logs].

---

## 4. Principal difficulties and the observable responses

1. **The ESA server was unreachable from the shell** [T]. I fetched the platform UDP files with a scraper and used GitHub for `CubeMoveset.py` and the data (Section 1.2).
2. **Speed and exactness of simulation.** The official Python simulator is slow, so I re-implemented it in C and cross-checked it on random sequences (Section 2, item 3) [T]. Every final score was re-computed with the unmodified official UDP [F: `deliverables/summary.json`].
3. **Deadlocks in greedy construction** [T]:
   - sealed interior target cells;
   - misplaced cubes trapped in gaps;
   - chains of misplaced cut-vertex cubes;
   - free cubes with no open goal of their own type.

   Responses, in order: reachability invariants (virtual → relaxed), the entry check, escapability, onion layers (later dropped), the disassembly DAG (static → soft → dynamic, with support edges), recovery and parking, and anti-cycling (exclusions, Zobrist set, tabu list, caps).
4. **Recovery cycles** [T]. Parking-and-refill 2-cycles and other loops were countered with exclusions, the visited-state set and attempt caps. Later the exclusions themselves caused deadlocks (the only productive move was the excluded one), which was fixed by retrying without them (two code paths).
5. **Forced moves sealing holes in the thick JWST mirror** [T; partial F in scratch logs]. Isolated empty cells whose four in-plane neighbours were already filled became impossible to enter. Responses: support relocation, a `no_force` option, DAG support edges, a strict-support entry check, sweep and interiorness biases (no gain), and hole migration (effective on Enterprise, limited on JWST).
6. **Inefficiency of the realised assignment** [T]: Σd* = 380 vs the optimal 276. Response: Hungarian guidance. Later log analysis suggested that a high λ hurt on ISS, and `opt3` narrowed λ (but see the caveat in Section 3.5).
7. **Run time on the large instances**: about 190–380 s per Enterprise evaluation and about 230–300 s per JWST evaluation (from the row timestamps) [F]. Responses: best-prefix truncation, LNS from late cuts, end-game continuation on stored solutions.
8. **Misleading fixed-parameter test harness** [T]. Some end-game changes looked harmful in the fixed-parameter harness (`src/dbg3.c`), while the campaign logs showed good completion rates for the randomised driver; decisions then relied on the campaign statistics.
9. **Worker restart at about 02:31** [T]. No data loss was detected; the processes continued.

---

## 5. Abandoned or replaced approaches, and the recorded evidence

| Approach | Status | Evidence |
|---|---|---|
| Greedy v1 (nearest pair) | Replaced | Deadlocked on all three problems; partial outputs of 377–418 moves (ISS) [F]; correct counts unavailable [U]. |
| Virtual (outside) reachability invariant | Disabled (`use_vreach` = 0) | Rejected moves because of support lost from transient cubes [T]. |
| Onion layers (6- and 26-neighbourhood) | Disabled (`onion_nb` = 0); code kept | Created deadlocks when deep cells were temporarily inaccessible [T]. |
| Static disassembly DAG | Replaced by the dynamic DAG; still computed | Became infeasible as the real state diverged from the pure target; at a recorded JWST stall only 14 cells were DAG-allowed against 61 reachable [T]. |
| Soft DAG (ignore the DAG when stuck) | Kept only as a late fallback | Fallbacks fired 205 times after 530/643 on JWST [T]. |
| Free-support relaxed model | Reverted (`rr_free_support` = 0) | Identical forced events to the default model [T]. |
| Support edges in the static DAG | Disabled (`dag_support` = 0) | More forced moves (37 / 28) [T]. |
| Top-down disassembly keys | Unused (`dag_key` = 0) | 29 forced moves [T]. |
| Forbidding forced moves (`no_force` = 1) on JWST | Abandoned for JWST | Stall at about 582/643 [T]; JWST c1 runs stalled at 560/643 with the recovery cap hit [F: `logs/JWST_raw1.csv`]. |
| DAG off entirely | Abandoned | 569/643, 39 forced (`/tmp/j_dag0.log`) [F]. |
| Interiorness bonus w_int; sweep bias w_sweep | Unused (0) | No improvement [T]. |
| Reverse planning (target → initial) | Abandoned | No completed reverse run [F inference]; ISS reverse runs reached 141–144/148 [T]. |
| Meet-in-the-middle hybrid | Abandoned | Forward parts never reached the meeting configuration (3 seeds); no combined chromosome [F]. |
| High assignment weight λ | Narrowed in `opt3` | λ correlated +0.244 with move count in ISS c1 restarts [T]; yet the best ISS solution used λ = 2.43 [F]. |
| Recovery cap of 3,000 | Reverted to size-dependent caps (80 / 400 / 600) | JWST cycled at 622–624 with more than 1,000 recoveries [F: `/tmp/j1.log`, `/tmp/j2.log`]. |
| End-game continuation on JWST | Result not kept | 3,339 → 4,042 moves for +2 cubes; −0.92875 vs −0.92810 [F]. |
| Hole migration | **Retained** | Enterprise 1,465 → 1,471 correct (+76 moves) [F stage log; T]. |

---

## 6. Generated files

### 6.1 Inventory and purpose (workspace `/home/claude/spoc3/`) [F]

| Location | Contents | Purpose | In zip? |
|---|---|---|---|
| `official/` | GitHub copy of `programmable_cubes_UDP.py`, `CubeMoveset.py`, `problems/`, `data/` | Official evaluator used for all verification | No (obtain from GitHub, commit `b45d23b`) |
| `data/{ISS,JWST,Enterprise}.txt` | Plain-text problem files (initial and target positions with types) | C input. Produced by inline Python at 23:22; `src/export_data.py` (written 02:28) reproduces the format [I] | No |
| `data/*_rev.txt` | Reversed problems | Reverse planning (abandoned) | No |
| `src/core.h`, `plan.h`, `pl.h`, `assign.h` | Final simulator and planner library | Used by `opt2`, `opt3`, `postopt`, `endgame` | Yes (`code/src/`) |
| `src/opt.c` | Source of the campaign-1 driver | **Compiling it with the final `pl.h` does not reproduce the `src/opt` binary** | Yes |
| `src/opt2.c`, `src/opt3.c` | Later drivers | JWST c1 (`opt2`); ISS c2 and JWST c2 (`opt3`) | `opt3.c` only |
| `src/postopt.c`, `src/endgame.c` | Post-processing, end-game continuation | Final stages | Yes |
| `src/sim.c`, `src/test_sim.py`, `src/official_eval.py` | C replay tool, cross-check, official-UDP wrapper | Verification | Yes |
| `src/finalize.py`, `src/export_data.py` | Verification and log assembly; data export | Deliverables | Yes |
| `src/greedy*.c`, `planner*.c`, `run.c`, `layers.c`, `initchk.c`, `bfsdist.c`, `anal.py`, `dbg*.c`, `rev*.c`, `fwdrun.c`, `hybrid.py` | Development and diagnostic code | History only | No |
| `src/<name>` (binaries) | Executables, including **`src/opt`, the only surviving artefact of the earlier planner revision** | Exact re-runs on this machine | No |
| `logs/ISS_raw.csv`, `ISS_raw2.csv`, `Enterprise_raw.csv`, `JWST_raw1.csv`, `JWST_raw2.csv` | Raw campaign logs | Merged into the deliverable CSVs | No (merged) |
| `logs/*_stage2.csv` | Post-processing and end-game rows | Merged into the deliverable CSVs | No (merged) |
| `runs/*_t0`, `runs/*_opt*.log`, `runs/jwst_endgame_try.log` | Time origins; stderr of campaigns (improvements only); JWST end-game analysis | Provenance | No |
| `solutions/` | `ISS_best`, `ISS_c1_best`, `ISS_final` (identical, 470 moves); `JWST_best` (3,645), `JWST_final` (3,611); `Enterprise_best` (7,642), `Enterprise_post` (7,612), `Enterprise_eg1` (7,688), `Enterprise_final` (7,644) | Final and intermediate chromosomes | Finals only |
| `deliverables/` | `README.md`, `RESULTS.md`, `summary.json`, `{P}_evaluations.csv`, `{P}_solution.json` (full-length decision vectors), `solutions/*_final.txt`, `code/` (`build.sh`, `run_all.sh`, `src/`) | Delivered package | Yes |
| `SpOC3_Programmable_Cubes_deliverables.zip` | 30 entries, MD5 `883f981e…` | Delivered archive | – |
| `explanations.md` | This report (new) | Documentation | No |

Outside the project folder:
- `/home/claude/ext/SpOC3` (the clone) and `/home/claude/ext/official` (platform files);
- `/home/claude/.t_*` (timing markers);
- `/tmp/*` (development scratch, listed in Section 7; partly overwritten and not durable).

### 6.2 Evaluation log columns (`deliverables/{P}_evaluations.csv`) [F]
`evaluation` (sequential row number in the merged file), `campaign`, `elapsed_s`, `method` (restart / lns / stage text), `rng_seed` (planner seed), `lns_cut`, the sampled parameters, `use_entry`, `run_complete`, `recoveries`, `moves_generated`, `moves_kept` (after best-prefix truncation), `correct_cubes`, `chromosome_fnv64` (fingerprint, not the chromosome), `score` (computed by C; official only for stage rows).

### 6.3 Which files are needed
- **To re-verify the final scores** (sufficient):
  - the final chromosomes (`deliverables/solutions/*_final.txt` or `deliverables/*_solution.json`);
  - the official UDP, `CubeMoveset.py`, `problems/` and `data/` (GitHub commit `b45d23b`);
  - `src/official_eval.py`, or a direct call to `udp.fitness`.
- **To re-run only the final stages** from preserved intermediates (determinism assumed but untested, [U]):
  - `src/postopt.c`, `src/endgame.c` with the final headers, and `data/*.txt`;
  - `solutions/ISS_c1_best.txt`, `JWST_best.txt`, `Enterprise_best.txt`;
  - the chain Enterprise: postopt → endgame (seed 1) → postopt.
  - These intermediates are **not in the zip**.
- **To regenerate from scratch**:
  - JWST: `opt3` with seed 302 and the arguments in Section 3.6, up to evaluation 3, then postopt.
  - ISS and Enterprise: require the **`src/opt` binary** (workspace only), because its source revision was not kept. Run seed 101 up to evaluation 1,867 (ISS) or seed 201 up to evaluation 2 (Enterprise), then the stages above.

---

## 7. Completeness of the evaluation logs

**Conclusion: the logs contain a subset**. That subset is neither all objective-function evaluations of the experiment nor only those of the final algorithm. [F/I]

**Included**:
- one row per planner run in the five logged campaigns, which used **three** binaries (`opt` = earlier revision, `opt2`, `opt3`): ISS 3,905 + 2,481, JWST 2 + 4, Enterprise 3 rows [F];
- 5 summary rows for post-processing and end-game stages: ISS 1, JWST 2, Enterprise 2 [F].
- Totals: ISS 6,387, JWST 8, Enterprise 5 rows.

Each campaign row stores the C-computed score of the best prefix, not one objective-function call.

**Not included**:
1. **All development-phase runs** (23:24–02:03), from greedy, planner, `run.c`, the `dbg*` harnesses, reverse and hybrid planning. Surviving fragments cover at least 81 such runs in `/tmp/test_iss.csv` (5), `/tmp/t.csv` (36), `/tmp/t2.csv` (40), plus `/tmp/tj.csv` (1). Many other single runs printed only to the terminal. The total number is **unknown** [U]; my earlier "roughly a hundred" was an estimate.
2. The `opt` smoke test (`/tmp/opt_iss_test.csv`, 13 rows).
3. The first, unsaved Enterprise end-game run (02:17).
4. The per-prefix score computations inside each campaign evaluation (thousands per run), and the candidate validations inside `postopt`.
5. The calls to the official UDP: **20 by my enumeration of the transcript** [T]:
   - 4 random cross-check sequences;
   - 1 check of the 558-move ISS solution;
   - 2 in `anal.py`;
   - 1 Enterprise end-game check;
   - 4 for stage logging;
   - 4 for correct-cube counts;
   - 4 in `finalize.py` (one attempt crashed after evaluating ISS).

   Only 5 of these appear, as scores of the stage rows. The hybrid runs used the official simulator class but never the fitness function [F inference: no `/tmp/hy_ISS_*_chrom.txt`].

**Timing caveat**: the `elapsed_s` of stage rows is the time the row was **written**, not when the evaluation ran. For example, the JWST end-game ran 02:32:44–02:35:19 (about 854–1,009 s after the JWST origin) but is logged at 1,810 s [F]. Campaign-row times are measured at completion of each evaluation [F: code].

---

## 8. Limitations affecting reproducibility

1. **Lost source revision**: the ISS final solution and the Enterprise starting solution come from `src/opt`, built from an unpreserved `pl.h`. The delivered `code/src/opt.c` with the final `pl.h` is a different program. The binary survives only in the workspace [F].
2. **Wall-clock limits and manual stops**: the number of evaluations, and hence the incumbent at the end, depends on machine speed and on when each campaign was stopped. In principle the k-th evaluation is deterministic given the seed (the driver uses time only to stop) [I]. No replicate run was made to confirm this [U].
3. **CPU-time limit in `endgame`**: the result could depend on machine speed if the limit is binding. The stop reason for Enterprise was not recorded [U].
4. **Compiler and floating point**: `-march=native` and floating-point scoring (logarithmic noise, proxy costs) may change decisions on other hardware or compilers [U].
5. **Hidden global state**: the planner keeps static state across runs within one process (reset in `run_greedy`/`ctx_new`); this was not audited for complete reset [U].
6. **`run_all.sh` is an approximate reconstruction**: it was never executed. It differs from what was actually run: one binary instead of three, different time budgets for ISS and Enterprise, and it omits the second postopt for Enterprise [F].
7. **Platform data**: platform data and `CubeMoveset.py` were not retrieved; only the platform UDP logic was confirmed identical [F].
8. **Development provenance**: many intermediate code versions are not preserved; only last modification times exist. Development outputs in `/tmp` are partial, overwritten and not durable [F].
9. **Leaderboard snapshot**: the leaderboard was read once and only rounded values are shown. Rank estimates may change, and hidden decimals decide ties [I].
10. **Leftover debug code**: `pl.h` still contains debug code guarded by environment variables (`DBG_CANDS`, `DBG_NBHD`, `DBG_FORCED`), inactive in all logged runs [F code; T commands].
11. **Workspace retention**: the workspace is reachable for a limited period (up to 30 days); files not in the zip may be lost.

---

## 9. Final verified results and their interpretation

Official UDP fitness, re-computed at 02:48–02:49 by `src/finalize.py` [F: `deliverables/summary.json`]:

| Problem | Moves | Correct | Official fitness | Displayed | Leader | Rank estimate [I] |
|---|---|---|---|---|---|---|
| ISS | 470 | 148/148 | −0.9897766020 | −0.990 | −0.991 | 2nd–3rd: shows the same −0.990 as current 2nd place; first place would need ≤ ~436 moves to tie the display and ≤ 390 to beat it |
| JWST | 3,611 | 617/643 | −0.9308009407 | −0.931 | −0.982 | 5th (between −0.954 and −0.875) |
| Enterprise | 7,644 | 1,471/1,472 | −0.9881142723 | −0.988 | −0.986 | 1st |

Nothing was submitted to the competition website [T].

**Measured wall-clock phases** [F: markers]:
- Research: 23:17:53–23:22:43 (290 s).
- Implementation and development: until campaign launch at 02:04:38 (9,715 s).
- Optimisation: 02:04:38–02:44:31 (2,393 s). This interval also included development of the end-game tools and some deliverable writing (`README.md` and scripts at 02:28–02:37).
- Verification and deliverables: until the zip archive was complete at 02:49:51.
- Total: 12,718 s (3 h 31 m 58 s). `RESULTS.md` states 3 h 31 m 43 s because it was written 15 s before the zip finished.

---

## 10. Uncertain or unavailable information (consolidated)

- The exact source of `pl.h` used by `src/opt`, and its `no_force` default.
- Correct-cube counts and full outputs of many development runs (raw outputs not retained).
- The total number of development runs.
- Whether planner runs are bit-reproducible, and whether results transfer across compilers or hardware.
- Why the Enterprise end-game run stopped.
- Software versions at the start of the session (only current versions recorded).
- Platform-side data files and `CubeMoveset.py` content.
- Hidden decimals of the leaderboard scores.

## 11. Corrections to statements made at the end of the experiment

1. "Its baseline values match the official problem settings exactly." Only the GitHub data and the GitHub JSON were compared (Section 1.2).
2. The deliverable `README.md` lists only part of the fallback chain. It omits support relocation, forced moves, the DAG-off retry and `repair_holes` (Section 3.2 gives the full order from the code).
3. `RESULTS.md` attributes the method to `opt3`, but the ISS final solution and the Enterprise starting solution came from the earlier `opt` revision (Section 3.0). `RESULTS.md` does note the earlier revision for those campaigns' rows.
4. `run_all.sh` is not an exact replay and was never executed (Section 8.6).
5. "Roughly a hundred diagnostic runs" was an estimate; the true number is unknown (Section 7).
6. The reported total time of 3 h 31 m 43 s predates zip completion at 3 h 31 m 58 s (Section 9).

# ESA Programmable Cubes · Retrospective experimental report

**Experiment date** 18 December 2026. All times are UTC. Paths below are relative to the `Programmable_Cubes/` directory in `Programmable_Cubes.zip`.

**Evidence and scope.** The original scratch files were no longer present in the workspace for this retrospective. I used the conversation’s recorded source code, commands, console outputs, run summaries, file listings and packaging records. I could not independently reopen the archive. “Recorded” means supported by that history. For some intermediate settings and failures, the only available evidence is the original workers’ retrospective accounts. I label interpretation and uncertainty separately. I performed no new optimization, simulation or objective evaluation and changed no experimental artifact.

## 1. Recorded outcome

The original final replay used ESA’s problem-specific Python evaluators. Lower fitness is better. A separate check reported that all 6,163 commands were legal.

| Problem | Correct cubes | Commands | Local fitness | Public leader at the time | First best CSV row |
|---|---:|---:|---:|---:|---:|
| ISS | 148/148 | 347 | −0.9924520870076426 | −0.9911904761904762 | 7,522 |
| JWST | 643/643 | 1,910 | −0.9909027407407408 | −0.9815530444444445 | 240 |
| Enterprise | 1,472/1,472 | 3,906 | −0.9943763380281690 | −0.9860963380281690 | 176 |

The recorded `boards.json` snapshot at 19:29:10 showed eight entries per problem. Each local result would have ranked first. The projected combined score was 41.1111 points against the then-leader’s 36.0. These are historical projections. No competition submission was made, and optimality was not established. Sources include `results/scores.json`, `checks/final.csv`, the recorded output of `check_moves.py` and the [ESA challenge](https://optimize.esa.int/challenge/spoc-3-programmable-cubes/About).

## 2. Chronology of the search

Several searches ran concurrently. The sequence below follows recorded milestones. Adjacent runs were sometimes independent experiments.

1. **19:18–19:22, problem analysis.** The experiment retrieved ESA’s rules, move patterns, input arrays, scoring modules and public scores. The recorded search excluded competitor solutions and tutorial solution examples. It examined coordinate ranges, type counts, overlap and assignment distances. These were diagnostics. The command counts equivalent to the public leaders’ scores under perfect overlap were 405, 3,873 and 9,657. The leaders’ actual paths were never inspected.
2. **From 19:22:44, ISS beam search.** The original beam reached 514 commands in run `a`. An obstacle-aware variant reached 459 in `b`. Single-cube trajectory refinement reached 400 in `c` and 386 in `d`. Allowing identical cubes to exchange roles produced run bests of 363, 358, 354 and 352 in `e–h`. Run `f` was a separate branch. The recorded lineage to the 352-command checkpoint was `b` row 18 → `d` 156 → `e` 66 → `g` 550 → `h` 55. Run `g` had already reached 354 at row 390, but row 550 supplied the continuation.
3. **From 19:23:13, alternative planners.** The `meet/` experiments tried greedy surface matching with randomized unblocking, then assignment-guided move search. In parallel, `reverse/` developed paired surface routing with explicit recovery for trapped cubes. Its `test3` and `test4` produced complete JWST and Enterprise routes of 3,324 and 7,118 commands. The first recorded official checks also confirmed the 400-command ISS route.
4. **From approximately 19:25, route shortening.** In `polish/`, the JWST run bests were 2,542 → 2,341 → 2,104 → 1,972 → 1,952 commands. Enterprise progressed through 5,010 → 4,180 → 4,029 → 4,005. The integrated search also used intermediate checkpoints while these runs continued. The Enterprise adaptive input had 4,061 commands. Its exact source pass was not recorded in the selection script.
5. **19:27–19:30, integrated optimization.** The `campaign/*adapt` runs began at 352, 1,972 and 4,061 commands and reached 348, 1,953 and 3,984. Separate `*fresh` runs tested construction from the original arrays. The final runs started at 19:28:32 from the 348-command ISS adaptive route, the 1,952-command JWST route from `polish/jwst5.json`, and the 3,984-command Enterprise adaptive route. The last search evaluation completed at 19:30:04.541. Final replay, legality checks and packaging followed.

## 3. Algorithm and parameters

**Objective and constraints.** For typed overlap `C`, cube count `N`, issued commands `L`, command limit `M` and problem offset `F0`, ESA minimizes `−[0.9(C/N) + 0.1(1 − L/M) − F0] / (1 − F0)`. The limits are 6,000, 30,000 and 100,000 commands. Vectors contain zero-based cube ID and command pairs, with commands 0–5 and a terminating cube ID of −1. An illegal command still consumes a step. At full overlap the objective improves strictly as the path shortens.

**Construction.** Both construction methods grow paths from the initial and target configurations. They check support and collision patterns in the rotation plane and exclude moves that disconnect the face-adjacency graph. Tarjan’s articulation-point algorithm identifies critical cubes. When the two configurations agree by position and type, the solver maps interchangeable IDs at the meeting positions, reverses the target-side path and inverts each rotation. An unsuccessful join can yield a forward-only candidate.

- **ISS.** The beam method updates a within-type Hungarian assignment after each move. Its heuristic combines Manhattan distance, a displacement lower bound, squared Euclidean distance, conflicts and mobility penalties. Run `a` used seed 54312, beam width 26 and a 30-second cap. Run `b` used seed 149012, width 20 and a 120-second cap. Both used branching factor 6 and depth limit 620. The integrated constructor uses width 20, branching 6, depth 620 and a 120-second deadline per attempt.
- **JWST and Enterprise.** Breadth-first searches find common reachable positions for equal-type cubes. Hungarian assignment prices discount expensive remaining matches. The heuristic also weighs backward motion, crowding, random noise and the risk of trapping nearby cubes. The early complete runs used seed 1, sample size 96 per side, backward bias 0.6, price multiplier 1, noise 0.7, density factor 0.5 and trapping weight 0.4. Search depth began at 4 or 6 and expanded to 10 and 28. Later code allowed depth 100 for at most 12 remaining pairs. When normal pairing failed, the solver tried moving nearby blockers. At that point it stopped if the fallback count exceeded `N`, path length exceeded `9N`, or recovery failed.
- **Initialization of the final runs.** `optimize.py` normally tries up to four constructions with consecutive seeds, stopping at the first complete match. The reported final runs instead loaded `seeds/ISS.json`, `seeds/JWST.json` and `seeds/Enterprise.json`. All three used Python seed 92084. The seed files contain paths, not random numbers.

**Local search.** The dynamic program temporarily removes one cube’s moves. The other moves form a time-ordered sequence of changing obstacles and supports. Waiting costs zero and each additional maneuver costs one. The planner tracks the cheapest reachable position at each stage. If an identical cube would move onto the tracked cube, it can omit that command and exchange identities. The revised path is checked for connectivity. The later kernel adds constraints at failed transitions and allows up to 12 planning attempts per subproblem. It can also reconsider stationary cubes.

**Adaptive control.** `Search.schedule` alternates time direction and randomizes cube order. Some forward passes prioritize longer trajectories. The five operators use the following settings in `optimize.py` and `native/timeline.cpp`.

| Operator | Search margin | Window padding in commands | Trajectory segment |
|---|---:|---:|---|
| 0 | 1 | 100,000 | Whole |
| 1 | 2 | 100 | Whole |
| 2 | 2 | 200 | Random length 2–6 |
| 3 | 3 | 300 | Whole, restricted on forward passes to cubes with at most three moves |
| 4 | 0 | 100,000 | Random length 3–8 |

The first five rounds try each operator once. Subsequent choices use discounted log improvements, an exploration bonus and random perturbation. The reward is the natural logarithm of one plus the commands saved. The discount is 0.83 and the exploration coefficient is 2.5. The controller samples from up to four distinct, equally short complete paths. A shorter complete path replaces the pool. The Python controller called the official evaluator on the starting path and each returned proposal. The final budgets were 240, 50 and 28 rounds respectively, plus one starting evaluation each. The winning rows within the three `*final.csv` files were 221, 51 and 29. The fixed budgets continued even after the public scores had been beaten.

## 4. Difficulties, alternatives and evidence

| Recorded difficulty or alternative | Response and observed result |
|---|---|
| Greedy matching left incompatible configurations. | In the first `meet/` trials the forward paths matched only 38 ISS, 245 JWST and 582 Enterprise cubes. The assignment-guided variant found a complete 796-command ISS path. Neither variant supplied a final checkpoint. |
| Dense structures trapped unmatched cubes. | `reverse/test1` and `test2` returned 367/643 and 837/1,472 matches. The recovery-enabled version completed both in `test3` and `test4`. Later randomized trials still sometimes failed to meet. |
| Reordering adjacent transit blocks had limited returns. | The separate block-reordering and splitting branch reached 2,513 JWST and 5,019 Enterprise commands in `test14` and `test15`. The final paths came through single-cube replanning. |
| Connectivity and spatial pruning caused implementation failures. | The ISS development account reports a failed first sweep of `c` and a correction for components reconnected by a landing cube. The original failed trace is unavailable. The JWST console recorded an occupancy assertion in `Plan::generate` during `jwst2`. Three rows survived, including the input. Exchange transitions received the same spatial bound as ordinary moves, and `jwst3` resumed from 2,341 commands. |
| Short fresh runs differed from the retained solutions. | With seed 1 and two refinement rounds, `*fresh` ended at 444, 2,401 and 4,646 commands. These runs tested the integrated pipeline with a smaller budget. |

**Retrospective interpretation.** The results are consistent with recovery helping the construction phase and identity exchanges creating more shortening opportunities. Seeds, parameter settings, budgets and starting paths changed together. The records do not isolate causal effects or establish that any operator is generally superior.

## 5. File inventory and reproduction requirements

The recorded packaging check counted 214 files before adding `SHA256SUMS`. The inventory groups repeated files by naming pattern. The separate downloads were `Programmable_Cubes.zip`, `Approach(5).md` and the three `*_evaluations.csv` files. The Markdown file inside the archive was named `Approach.md`.

| Files or directory | Purpose |
|---|---|
| `README.md`, `Approach.md`, `requirements.txt`, `SHA256SUMS` | Run instructions, original method summary, pinned Python packages and integrity hashes. |
| `boards.json`, `fetchboards.py` | Historical public scores and anonymized ranks, plus an optional read-only retrieval script. Refreshing would obtain a different observation date. |
| `official/` | ESA’s `iss.py`, `jwst.py`, `enterprise.py`, `CubeMoveset.py`, three problem JSON files, and four NumPy arrays per problem for initial and target coordinates and types. `SOURCES.md` and `LICENSE` document provenance and licensing. |
| `optimize.py`, `native/` | Python controller, `beam.cpp` for ISS, `construct.cpp` for paired routing, `timeline.cpp` for refinement and `grid.h` for grid operations. |
| `verify.py`, `replay.py`, `check_moves.py` | Bounds checking and official scoring, replay of winners or numbered CSV rows, and individual command legality checking. |
| `gather.py`, `consolidate.py` | Decode raw logs, associate search rows with official replays, check consistency and assemble the consolidated files. |
| `results/` | Per problem, a full-length JSON vector, a `*_compact.json` vector ending at the first sentinel, and a `*_evaluations.csv` history. `scores.json` holds scores, ranks, row numbers and timing boundaries. |
| `seeds/`, `campaign/` | Three starting vectors for the final runs. Each problem’s `adapt`, `fresh` and `final` runs have a CSV and best-vector JSON. |
| `checks/`, `audit/` | Early winning vectors, three `*start.json` adaptive inputs, `initial.csv` and `final.csv` milestone checks, and three numbered replay batches per problem. A batch can contain only a header if nothing remained to check. |
| `iss_search/` | `optimize_iss.py`, `iss.cpp`, README, `h_best.json` and paired CSV/JSON records for `a–h`, `i_beam` and `i`. The latter two tested reproduction and further refinement. |
| `meet/` | `core.cpp`, `dual.cpp`, `run.py`, `build.sh`, `dual.sh` and per-problem CSV/JSON outputs for `v1` and `d1`. |
| `reverse/` | README, `solve.py`, `base.cpp`, `v1.cpp`, `route.cpp` and 15 test directories. Each contains `run.json`, `evaluations.csv`, compressed `sequences.bin` and `best.json`. |
| `polish/` | README, `run.py`, `build.sh`, `board.h`, `original.cpp`, `polish.cpp` and CSV/JSON pairs for `jwst1–5` and `ent1–4`. |

The execution history also shows temporary research downloads, geometry diagnostics, build products, dependency directories, caches, console logs and an extracted test copy. The archive excluded these working materials. Their exhaustive individual filenames and contents are unavailable.

**To verify the published vectors**, use the full JSON files, the official data and modules, Python dependencies, `replay.py`, `verify.py` and `gather.py`. The optional legality check uses `check_moves.py`. **To repeat final refinement**, also use `optimize.py`, the native timeline and grid sources, the three seed vectors and a C++20 compiler. **To reconstruct the earlier search**, retain the construction kernels, experimental directories and raw run records. The consolidated CSVs are sufficient to recover individual recorded command sequences. Use a CSV reader that preserves long fields. The recorded maximum Enterprise command field was 34,846 characters.

## 6. Evaluation coverage

**The consolidated logs cover multiple development stages, direct official evaluations and separate verification calls.** They include failed joins, repeated candidates and tied paths. They are broader than the final algorithm’s history.

| Problem | Fast search | Direct official search | Official replays of fast search | Milestone checks | Total rows |
|---|---:|---:|---:|---:|---:|
| ISS | 3,608 | 325 | 3,608 | 2 | 7,543 |
| JWST | 82 | 75 | 82 | 2 | 241 |
| Enterprise | 65 | 45 | 65 | 2 | 177 |
| **Total** | **3,755** | **445** | **3,755** | **6** | **7,961** |

For a publication, report **4,200 search evaluations and 3,761 additional verification calls**. The official evaluator was called 4,206 times across both categories. The original analysis counted 3,913, 149 and 102 distinct command sequences within the respective problem logs. Repeated checks therefore cannot be treated as independent trials.

The CSV stages are `search`, `official`, `udp-replay` and `verification`. The original consolidation matched every retained fast score to an official replay by source file and row. It checked equal command counts and typed overlap, with absolute score differences below 1e-13. Each consolidated row includes a chronological number, elapsed seconds, score and complete command representation. Decode each space-separated integer with `divmod(code, 6)`, concatenate the pairs and append −1.

**Coverage limit.** The evidence supports completeness for explicitly scored candidates in the retained runs. It cannot certify every objective computation in every process. Beam nodes, assignment estimates, rejected local changes, intermediate feasible paths and unfinished sweeps generally used local costs or legality tests. They were not logged as separate full fitness evaluations. Arithmetic consistency checks on stored scores and per-command checks were also outside the search count. There was no independent global call counter.

## 7. Reproducibility limits

The recorded environment was Linux, Python 3.12.16, g++ 14.2, NumPy 2.3.5, Numba 0.68.1, llvmlite 0.50.0, Matplotlib 3.10.8 and SciPy 1.17.0. Compilation used native CPU optimization. Compiler differences, random streams, tie ordering and wall-time caps can change regenerated paths. The original ISS reproduction check matched the first 18 beam schedules. A complete independent regeneration of all three winning paths from the original arrays was not documented. Some development code was consolidated, and the precise failing JWST version was not preserved separately.

The original measured wall time was **13 min 44.602 s**, from 19:18:24.462 to 19:32:09.064. Research occupied 164.928 s, initial implementation 95.375 s, optimization 439.776 s, and final verification, packaging and delivery 124.523 s. These are elapsed intervals. Later programming and verification overlapped search. Problem clocks began at each problem’s first run, while individual run clocks restarted. Summing worker durations would double-count time.

The strongest reproducibility claim is that the saved vectors passed the recorded official local checks. The experiment demonstrates scores on three fixed instances. It does not establish optimality, a distribution of expected results over independent seeds, or an official leaderboard placement.

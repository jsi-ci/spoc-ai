# Retrospective report: optimization experiment on ESA SpOC 3 "Torso Decompositions"

Experiment date: 21 December 2026, 09:00:36 to 12:00:40 (Europe/Ljubljana). It was carried out by Claude, an AI assistant (session model: Claude Opus 5.5), in one chat session. This report was written afterwards from existing files and the conversation.

## 0. Scope, conventions and corrections

**No new optimization or scoring was done for this report.** Existing logs and stored solutions were only read and compared. SHA-256 hashes of the 569 workspace files were identical before and after the work (the Python environment and the cloned repository's git data were not hashed).

**Evidence labels**

- **[V] Verified:** read directly from a file, the code or a recorded output.
- **[I] Interpretation:** an inference or explanation made in retrospect.
- **[U] Uncertain or unavailable:** not recorded, or not recoverable.

**Where evidence is located**

- **Package:** inside `torso_spoc3.zip`.
- **Workspace:** in the session's working directory, not delivered.
- **Chat:** visible only in the conversation.

"Row N" means the `evaluation` number in `evaluations_small.csv`, `evaluations_medium.csv` or `evaluations_large.csv`. Scores are negative hypervolumes, so lower is better. "Archive score" means the score of the best 20 points collected so far.

**Final result [V]** (`official_scores.json`, scored with ESA's evaluator)

| Problem | Score | Listed first place at the time |
|---|---|---|
| Small | -1,829,923 | -1,829,919 |
| Medium | -1,753,548 | -1,745,122 |
| Large | -5,501,442 | -5,493,062 |

**Corrections to the earlier `REPORT.md`.** The audit for this report found these statements incomplete or misleading:

1. `REPORT.md` lists what the logs omit, but leaves out 6,988 re-rooting candidates that were scored and never logged one by one (section 6).
2. It says the seeds and settings are in the logs. The driver's command-line seeds are not, some parameters are rounded, and the starting tree of the "global" runs is not recorded (section 7).
3. It says each width of the small graph "is optimised on its own". Such runs were made, but none produced a new solution. Every nontrivial small point comes from one run over all widths (row 4).
4. It describes one algorithm for all three graphs. The small result came from the earlier annealer without twin reduction, and 6 of the 20 large points did not come from the final annealer (section 2.8).

## 1. Chronological summary

Clock times come from log rows, file timestamps and stamp files. **[V]** unless marked.

| Time | Step | Recorded outcome |
|---|---|---|
| 09:00:36 to 09:06:40 | Read the challenge pages, obtained the evaluators and graphs, analysed graph structure | Small: eight square grids joined by trees. Large: cliques of 300, 400 and 500 vertices |
| 09:06:40 | Prototype 1 (`test1.py`, small): annealing on the elimination tree for one width at a time | Almost no progress |
| about 09:07 | Prototype 2 (`test2.py`, two versions): cost summed over many widths | Improved, but far from the final result |
| 09:09:40 | Prototype 3 (`test3.py`): re-rooting before annealing | Loss of 11,526 on small, equal to the final small result |
| 09:12:09 | Archive and CSV logging introduced; `run_small.py` started | Small reached -1,829,923 at 09:13:25 (row 4) and never improved again |
| 09:12 to 09:14 | Unreduced annealer on medium and large (`test4.py`, `test5.py`) | Archive: medium -1,692,742, large -5,469,939 |
| 09:14:33 | Twin analysis (`ana4.py`) | Medium: 502 twin pairs and 5 groups of four |
| 09:16 to 09:24 | Weighted, twin-reduced annealer with heat-bath jumps; settings tested (`test6.py`, `test7.py`) | Archive: medium -1,742,774, large -5,476,271 |
| 09:24:08 | Randomised driver `optimize.py` launched. The large run failed on a degree-limit check and was relaunched before 09:34:38 | Medium passed the listed first place at 09:30:05 (row 26) |
| 09:49 to 09:52 | Faster kernel with delayed ancestor updates written, checked and installed | Large passed the listed first place at 09:52:36 (row 24) |
| 10:09:02 | "Band" mode added, runs relaunched | By 10:38: medium -1,750,752, large -5,500,546 |
| 10:38 to 11:00 | Longer runs; restarts and a grid-by-grid search on small | Nothing better found for small |
| 11:00 to 11:10 | Packaged code tested from an empty state | Small -1,829,923, medium -1,740,365, large -5,494,989 |
| 11:10 to 11:39 | Those archives continued as a second lineage | Medium -1,751,527, large -5,496,273 |
| 11:39:12 | Lineages merged (`merge.py`) | Medium -1,750,856 to -1,753,288; large -5,501,419 to -5,501,442 |
| 11:39 to 11:58:28 | Final runs, then stopped by hand | Medium improved to -1,753,548; large unchanged |
| 11:58:28 to 12:00:40 | Official scoring, log consolidation, packaging | Final files |

## 2. The final algorithm

Sources: `src/wsa.py`, `src/optimize.py`, `src/archive.py`, `src/common.py`, `src/torso_core.py`. **[V]** unless marked.

### 2.1 Representation and objective

A vertex order defines an elimination tree. For vertex v, D(v) is the degree the evaluator sees when v is removed. For a width w, a vertex must go in front of the torso exactly when it, or one of its ancestors, has D > w. The number of such vertices is t(w). One order therefore gives a solution for every width.

The annealing cost is a weighted sum of t(w) over a chosen set of widths, plus eps times the sum of D(v). The second term is a small penalty that favours low degrees.

**Twin reduction.** Vertices with identical closed neighbourhoods are merged into one weighted node. This reduces medium from 1,399 to 882 nodes and large from 2,426 to 1,709. Small has no such twins.

### 2.2 Initialization

1. A minimum-degree order with random tie-breaking. A min-fill option exists in `greedy_order` but was never called.
2. Re-rooting. The completed graph is re-ordered by maximum cardinality search to end at different vertices, and the order with the smallest sum of t(w) is kept. The driver tries 80 random end vertices; the early tests used 60, and small used all 1,357.
3. Later runs usually start from an archived order instead.

### 2.3 Search operators

- **Rotation (90% of iterations).** A random node is rotated above its parent, which changes the degrees of only those two nodes. It is accepted by the Metropolis rule.
- **Jump (10%).** A node moves up or down through many rotations. The maximum length is drawn from a heavy-tailed distribution capped at 50, 100 or 300. The stopping position is then sampled with probability proportional to exp(-cost/T), and the remaining rotations are undone.
- **Cooling.** The temperature falls geometrically from T0 to T1, updated every 1,024 iterations.
- **Result.** Each run returns the best tree it saw on its target widths, or its starting tree if nothing improved.

### 2.4 Local search and intensification

There is no separate descent procedure. Intensification comes from low final temperatures and from the focus and band modes, which restart from archived solutions.

| Mode | Target | T0 (log-uniform) | T1 | eps | Iterations, before `scale` |
|---|---|---|---|---|---|
| Global | All selected widths, half the time shifted by up to 3 | 1 to 12 | 0.05, 0.1, 0.3 | 0, 0.01, 0.02, 0.05 | 2e7, 5e7, 1e8 |
| Band | 2 to 7 adjacent selected widths | 0.4 to 7 | 0.05, 0.1 | 0, 0.005, 0.01, 0.02 | 1e7, 3e7, 6e7 |
| Focus | One width, with nearby widths as guidance | 0.15 to 5 | 0.03, 0.08, 0.15 | 0, 0.003, 0.01, 0.03 | 1e7, 3e7, 6e7 |

In band and focus mode, T1 is also capped at T0/2. Global runs start from a fresh order with probability 0.4, and band runs with probability 0.15. The multiplier `scale` was 1 to 4.

### 2.5 Archive and selection of the 20 points

The archive stores the best order for every width: 0 to 39 on small, 0 to 500 on medium and large. A dynamic programme selects at most 20 widths that maximise the hypervolume for the stored t(w) values.

### 2.6 Constraint handling

- **Degree cap of 500:** rotations that would exceed it are rejected. Twin merging that would exceed it is retried with a different placement, or the run is skipped. The archive refuses any order above the cap.
- **Valid permutations:** guaranteed by the tree representation and checked again when the submission files were built.
- **At most 20 vectors:** enforced by the selection step. Small uses only 16.

### 2.7 Stopping criteria

- **Each annealing run:** a fixed number of iterations.
- **The driver:** a wall-clock limit, checked only between runs.
- **The experiment:** a manual decision at 11:58:28 (`t_opt_end.txt`). There was no predefined convergence test. The recorded context is slowing gains and all three scores being ahead of the leaderboard.

### 2.8 Which runs produced the final solutions

Found by comparing the archived orders with the logged orders byte by byte. **[V]**

| Problem | Source of the selected points |
|---|---|
| Small (16) | Row 4 supplies 15 points: unreduced annealer in `run_small.py`, widths 1 to 16 equally weighted, 3e8 iterations, T0 = 3, T1 = 0.2, seed 1, no jumps. The w = 0 point comes from row 1 |
| Medium (20) | 16 different rows: 9 points from global runs, 7 from focus, 2 from band, 2 from the settings test in `test7.py` (row 17). Four of the points come from lineage 2 |
| Large (20) | 13 different rows: 9 points from global runs, 2 from focus, 1 from band, 2 from the settings test in `test6.py` (row 7), 4 from the unreduced annealer (rows 5 and 6), 1 from a re-rooted order (row 24), 1 from the first minimum-degree order (row 1). Three of the points come from lineage 2 |

## 3. Principal difficulties and responses

The evidence is **[V]**; the explanations are **[I]**.

| Difficulty | Evidence | Response |
|---|---|---|
| Optimizing one width gave no useful signal | `test1.py`: t = 1,352, 1,348 and 1,344 at widths 4, 8 and 12. The final values are 1,012, 776 and 352 | Cost summed over many widths |
| The tree was rooted at the hardest region | `test2.py`: t(14) stayed at 1,251 or more. The final value is 118 | Re-rooting. In `test3.py` the loss fell from 18,004 after re-rooting to 11,526 after annealing |
| Twin vertices had to move one at a time | Similar settings without jumps (T0 = 1, 2e7 iterations): medium -1,688,421 unreduced and -1,700,563 reduced; large -5,434,465 and -5,451,612 | Twin reduction |
| Vertices moved slowly along long tree paths | Test without jumps: medium -1,700,563. With jumps and fewer iterations: -1,713,360 | Jumps with sampled stopping positions |
| Large run failed on the degree cap | `AssertionError` in chat. The failed run's log was overwritten by the relaunch | Guard added to twin merging |
| Kernel speed | `test8.py`, under CPU contention: 2.12 to 1.80 microseconds per rotation on medium, 2.90 to 1.91 on large | Delayed ancestor updates |
| Progress stalled on medium | Lineage 1 improved by only 104 between 10:38 and 11:10 | Second lineage and merge, which gained 2,432 |
| Uncertain optimality on small | Only runs with seed 1 had reached the best value | Restarts and grid-by-grid search |
| ESA's site blocked from the workspace shell | HTTP 403 in chat | Pages and evaluators read through a web-fetching service |

## 4. Abandoned or replaced approaches

All figures are **[V]**. Most settings were run once with one seed, so differences between them are indicative only **[I]**.

- **Single-width annealing from a minimum-degree order.** Replaced; figures in section 3. Not in the CSV.
- **Multi-width annealing without re-rooting (small).** The sum of t(w) was 22,516 to 22,887 with widths up to 16, and 19,780 to 20,224 with widths up to 32. With re-rooting it was 11,526 to 11,945, except for one run at T0 = 10 that gave 17,982. The first range sums widths 0 to 16; the other figures sum widths 0 to 17.
- **Unreduced annealer on medium and large.** Replaced by the weighted version after four runs per graph (rows 3 to 6 in each log). It was not discarded entirely: four final large points come from it. It also remained the method behind the small result.
- **Metropolis acceptance of whole jumps.** Replaced by sampling the stopping position. The two were not compared in isolation **[U]**.
- **Earlier kernel with immediate ancestor updates.** Replaced by the faster version. One comparison run per graph gave the same best cost and the same rotation count.
- **Band mode.** Kept, but its probability was reduced. In lineage 1 it raised the archive by 53 on medium (10 runs) and 336 on large (7 runs). In lineage 2 it added nothing (3 runs).
- **Single-width runs on small.** 71 logged runs, 53 with the unreduced annealer and 18 with the weighted one. All returned an order already in the log.
- **Restarts on small** (`verify_small.py`). Seed 1001 ended at a loss of 11,732. Seed 1002 had reached 11,976 when it was stopped. The best known loss is 11,526.
- **Grid-by-grid search on small** (`small_blocks.py`). One complete round over 76 grid and width pairs: 45 equalled the archive and none was better. It was then stopped.

## 5. Generated files

### 5.1 In the package

| File | Purpose |
|---|---|
| `REPORT.md` | Earlier results report; see the corrections in section 0 |
| `requirements.txt` | Dependencies, without version numbers |
| `src/torso_core.py` | Graph loading, minimum-degree order, re-rooting, unreduced annealer, fast evaluator |
| `src/wsa.py` | Twin reduction and weighted annealer (final kernel) |
| `src/archive.py` | Archive, CSV logging, 20-point selection |
| `src/common.py` | Wrappers for the unreduced annealer and re-rooting |
| `src/optimize.py` | Final driver for medium and large |
| `src/run_small.py` | Driver that produced the small result |
| `src/merge.py` | Merges two archives |
| `src/official_check.py` | Rebuilds the submission from the archive and scores it with ESA's code |
| `src/verify_small.py`, `src/small_blocks.py`, `src/twin_analysis.py` | Supporting checks and analysis |
| `official_eval/` | ESA's three evaluators, the graph files and the repository licence |
| `<problem>/submission_<problem>-graph.json` | **The final solutions**, ready to submit |
| `<problem>/official_scores.json` | Official score and (width, t) pairs |
| `<problem>/evaluations_<problem>.csv` | Consolidated log of both lineages |
| `<problem>/evaluated_orders_<problem>.npz` | The vertex order behind every CSV row |
| `small/block_search_log.txt` | Output of the grid-by-grid search |
| `runs/<problem>/archive.npz` | Final archive: best order for each width |
| `runs/<problem>/evaluations.csv`, `t0.txt` | Lineage 1 log and its start time |

`REPORT.md` and the three CSV files were also delivered separately as identical copies.

### 5.2 Only in the workspace

These were not delivered, and the workspace is not permanent storage:

- Console logs of the runs (`medium1.log` to `medium6.log`, `large1.log` to `large5.log`, `small.log`, `small_verify.log`, and two logs in `lin2/`)
- Prototype and test scripts (`test1.py` to `test9.py`), analysis scripts (`ana.py` to `ana4.py`) and `patch_lazy.py`, which generated the faster kernel
- `consolidate.py` and `mkreport.py`, which built the final logs and report
- `lin2/`, the second lineage
- Time stamp files (`t_start.txt`, `t_research_end.txt`, `t_impl_end.txt`, `t_opt_end.txt`)

### 5.3 What is needed to reproduce the final solution

- **To check the scores:** `submission_*.json` and `official_eval/`. `official_check.py` does not read the submission files. It rebuilds them from `runs/<problem>/archive.npz` and overwrites the existing JSON files, so work on a copy.
- **To rebuild the solutions without searching:** `runs/<problem>/archive.npz` and `src/`. The orders in `evaluated_orders_*.npz` are an independent route.
- **To rerun the small search:** `python src/run_small.py 60 1` from an empty `runs/` directory. This was tested once: rows 84 to 87 contain exactly the same orders as rows 1 to 4 **[V]**.
- **To rerun the medium and large searches:** `src/` and `official_eval/` allow a similar search, but not an exact replay (section 7).

## 6. Do the logs contain all objective function evaluations?

**No. They contain a subset, and it is not limited to the final algorithm.** The CSV files hold every complete order that a program passed to `Archive.submit` between 09:12:09 and 11:55:57. That covers the unreduced annealer, the settings tests, the final driver, both lineages and the merge. **[V]**

| Type of evaluation | Amount | In the CSV? |
|---|---|---|
| Complete orders submitted to the archive | 292 rows: small 87, medium 125, large 80 | Yes, with the order stored |
| Re-rooting candidates, each scored at all widths | 6,988 within logged steps: small 5,428, medium 940, large 620 | No, only the winner of each step |
| Annealing moves, scored incrementally | About 2.42e10 forward rotations | Only as a count per run; undo rotations are not counted |
| Prototype runs before logging (`test1.py` to `test3.py`) | 19 runs, 3 short warm-ups and 1,357 re-rooting candidates | No |
| Speed and consistency tests (`test8.py`, `test9.py`) | 26 runs | No |
| Repeated initialization in `test6.py` and `test7.py` | 180 re-rooting candidates and 2 warm-ups | No |
| Large run that failed the degree check | 1 run | No |
| Runs interrupted when processes were stopped | Up to 15 **[I]**, from the missing end lines in the console logs | No |
| Grid-by-grid search on small (partial graphs) | Number of evaluations not recorded **[U]** | No, summary only |
| ESA's evaluator | 164 decision vectors in four sessions | No. The package keeps only the last score for each problem, in `official_scores.json` |

Further points for anyone analysing the logs **[V]**:

- The 292 rows contain 185 different orders: small 12, medium 105, large 68. Many runs returned their starting order, and 13 rows are re-evaluations during the merge.
- `score_single_solution` is the best front of up to 20 points obtainable from that one order. `score_archive_after` is the score of that lineage's archive after the row.
- Row scores come from the fast evaluator, not ESA's code. The two agreed in every recorded comparison.
- On small, the labels `SA-global`, `SA-all-widths` and `SA-single-width` cover both annealers. Rows from the weighted annealer have an `eps` entry in `parameters_json`; the others do not.
- Gains shown in the console logs can include an improvement from the fresh starting order. The large archive passed the listed first place at row 24, a re-rooted minimum-degree order that had not been annealed.

## 7. Limitations affecting reproducibility

**Exact replay of medium and large is not possible from the saved material. [V]**

- Driver runs were limited by wall-clock time and stopped by hand, so the number of runs depends on machine speed and load.
- Each run depends on the archive at that moment. Two medium drivers also worked on the same archive at the same time (`medium1.log` and `medium2.log` overlap).
- The starting tree of the 42 global runs is not logged. Focus and band rows record only the width it came from.
- T0 and the weights are rounded to 4 decimals in the CSV, and T1 to 5.
- `optimize.py` was changed twice during the experiment and `wsa.py` also changed. Only the final versions were kept as files, and there was no version control. The band-mode change also altered the sequence of random numbers.
- The driver's command lines appear only in the chat. For the record, with arguments `seconds seed pglob scale pband`:

| Launch | Medium | Large |
|---|---|---|
| 09:24 | `1500 11` | `1500 21` (failed), then `1800 21 0.5` |
| about 09:42 | `2400 12 0.5 2` | |
| 09:52 | `3000 32 0.4 3` | `3000 31 0.6 3` |
| 10:09 | `3000 42 0.3 2 0.5` | `3000 41 0.3 2 0.5` |
| 10:38 | `3000 52 0.2 3 0.15` | `3000 51 0.7 4 0.2` |
| 11:00, clean copy | `60 1` | `60 1` |
| 11:10, lineage 2 | `1700 777 0.4 2 0.2` | `1700 778 0.6 3 0.2` |
| 11:39 | `1000 901 0.25 2 0.2` | `1000 902 0.4 2 0.25` |

Omitted arguments took the defaults: pglob 0.3, scale 1 and, from 10:09, pband 0.4. The small-graph launches were `run_small.py 1500 1`, `verify_small.py 900 1000`, `small_blocks.py 1500 5` and, in the clean copy, `run_small.py 60 1`.

**Environment.** `requirements.txt` has no version numbers. The installed versions were Python 3.13.18, numpy 2.5.3, numba 0.68.1, llvmlite 0.50.0, networkx 3.7, torch 2.16.0, pygmo 2.20.0, loguru 0.8.0 and matplotlib 3.11.2. **[V]** The machine had 2 virtual CPU cores (Intel Xeon, 2.1 GHz) and 15 GB of memory. At times three processes shared the two cores, which affects all elapsed times. **[V]** Whether other processors or library versions give identical annealing paths was not tested. **[U]**

**Packaged code.** The packaged `torso_core.py` and `run_small.py` differ from the executed files only by the removal of inactive code. `official_check.py` was extended to write the submission files. **[V]**

**Origin of ESA's files.** The graph files come from ESA's GitHub repository (commit `b45d23b`), and their edge lists match those on ESA's site. The evaluators were obtained through a web-fetching service, and whether they are byte-identical to ESA's originals was not checked independently. **[U]**

**Experimental design. [I]**

- Settings were chosen adaptively on the same three graphs used for the final results. No held-out instances or fixed protocol were used.
- There were no repeated independent trials, so the data do not support statistical claims about average performance or about the value of individual components.

**Strength of the claims**

- Rankings are estimates, because nothing was submitted. The points rule for the combined leaderboard was inferred from the listed scores. **[I]**
- The small result is not proven optimal. Its support is a regular formula that holds for all 76 grid and width pairs, plus the unsuccessful attempts to improve it. **[I]**
- On large, the six selected points with width 299 or more equal the lower bound given by the three separate cliques. The other points have no such guarantee. **[V]**

**Not recorded. [U]** The full reasoning behind each manual decision was not logged; only the short explanations given in the chat exist. The exact time of the 09:34 relaunch and the amount of computing lost in interrupted runs are also unknown.

# Retrospective methods report on ESA SpOC 3 Torso Decompositions

**Experiment date:** 18 December 2026  
**Evidence reviewed:** 20 December 2026

## Scope and evidence

This report describes the completed experiment on the Small, Medium and Large graphs. I inspected the supplied `09 Torso Decompositions.zip`, the earlier conversation, source excerpts and execution outputs. I did not run the optimizer, evaluators or scoring routines, or change any experimental artifact.

All 159 entries in `SHA256SUMS` matched the supplied files. For each graph, the original and replay `solution.json` files were byte-identical. Their saved fitness pairs and population scores agreed. I also traced the selected CSV references to the saved vectors. These are checks of existing records. They do not independently establish the mathematical correctness of the evaluator.

**Evidence convention.** Recorded scores and counts below come from the files unless identified as development observations. The algorithm description refers to the archived source. Development observations come from the original execution history, which includes versions predating that source. Interpretations and unresolved questions are marked explicitly. Paths are relative to the project folder inside the ZIP.

## 1. Results and chronology

The official local score is the negative hypervolume of the objective pairs relative to (n, n), where n is the vertex count. Lower values rank higher. The public comparison uses the saved 18 December standings, last checked at 20:17:44 UTC.

| Problem | Vertices | Selected vectors | Official local score | Public best | Estimated rank after insertion |
|---|---:|---:|---:|---:|---:|
| Small | 1,357 | 16 | −1,829,923 | −1,829,919 | 1 of 15 |
| Medium | 1,399 | 20 | −1,755,492 | −1,745,122 | 1 of 11 |
| Large | 2,426 | 20 | −5,503,437 | −5,493,062 | 1 of 12 |

Sources are `results/<problem>/verification.json`, `standings/scores.json` and `standings/comparison.json`. The estimated combined Torso score was 41.111111 points versus 38.444444 for the public leader. No submission was made. These are hypothetical placements on the Torso boards only. The original competition closed on 30 June 2024.

### Recorded progression

The work began with the official statement, input graphs, evaluator source, scoring rules and leaderboard metadata. Structural inspection identified grids on Small, a narrow connection between two regions on Medium, and three large cliques on Large. Development then proceeded in parallel.

The table orders milestones by the shared clock in `results/started.txt`, which began at 20:08:48.138 UTC. Times are rounded to hundredths of a second. IDs are local to each problem’s `results/<problem>/evaluations.csv`. A population row records the best set selected from the accumulated candidate pool. An official row in this table means a `verified` population score.

| Elapsed seconds | Problem and row | Recorded milestone | Score |
|---:|---|---|---:|
| 0.32 | Small 17 | Grid construction and population selection | −1,829,923 |
| 4.34 | Small 34 | Official confirmation | −1,829,923 |
| 52.00 | Large 7,511 | Initial clique-removal trials | −5,425,259 |
| 72.62 | Large 7,567 | Added minimum-cut constructions for small widths | −5,495,376 |
| 104.36 | Large 45,602 | Denser sweep of clique-removal targets | −5,497,800 |
| 116.65 | Medium 11,538 | Initial greedy orders with fixed connecting vertices | −1,710,816 |
| 221.34 | Large 80,106 | Added restricted contact budgets and knapsack selection | −5,500,828 |
| 256.78 | Medium 27,808 | Added regional annealing, separator search and improved dense plans | −1,752,148 |
| 384.44 | Medium 97,599 | Movable connecting vertices, refined dense plans and finer width sweep | −1,755,492 |
| 384.91 | Large 106,608 | Added compatible cuts for the two smaller cliques | −5,502,131 |
| 393.96 | Medium 97,620 | Official confirmation | −1,755,492 |
| 416.85 | Large 106,630 | Official confirmation of the intermediate set | −5,502,131 |
| 434.94 | Large 109,131 | Allowed low-degree vertices in one clique’s removed region | −5,502,302 |
| 490.23 | Large 116,647 | Extended this construction to both smaller cliques | −5,503,437 |
| 519.78 | Large 116,669 | Official confirmation of the final set | −5,503,437 |

Large rows 106,609 and 116,648 repeat population selection before verification. A separate replay under `recheck/` subsequently reproduced all three final scores from the saved JSON files.

**Interpretation.** The progression shows when the accumulated results improved. Multiple changes occurred between checkpoints, and earlier candidates remained eligible. The differences cannot be attributed uniquely to individual operators.

## 2. Final algorithm

### Shared representation, constraints and selection

For a graph with n vertices, a decision vector contains a permutation of vertex IDs 0 through n−1 followed by an integer threshold t between 0 and n−1. Eliminating a vertex connects every pair of its remaining neighbors. The torso is the suffix starting at zero-based position t. Its width w is the largest elimination degree in that suffix.

`engine.py` checks permutation membership, length and threshold bounds. Its `degrees` function uses integer bitsets and reuses previously filled cliques. A degree above 500 anywhere in the order, including before t, triggers width 501. No primary search row recorded width 501. The archived official modules return the pair [w, t].

`Run.add` logs the proposed threshold. With profiling enabled, it scans the degree sequence backward and records additional thresholds where the suffix maximum changes, plus threshold zero when needed. The final `optimize.py` enables profiling for Medium and for Large methods other than `closure_*`. The same permutation can therefore supply several decision vectors.

`Run.finish` retains the first recorded representative of each distinct (t, w) pair. `choose` removes dominated pairs and uses dynamic programming to choose at most 20 vectors. In increasing threshold order, appending (t, w) after width v contributes (n − t)(v − w) to positive hypervolume, with v = n for the first point. The reported score is the negative of the selected total. This selection is exact over the recorded pool. The search did not establish global optimality.

For official checks, `Run.finish` calls the relevant ESA module’s `udp.fitness` for each selected vector, compares both objectives and calls `combine_scores` with reference point (n, n). The population score must agree with the selection calculation.

### Small graph

`small_solver.py` identifies vertices on four-cycles, separates the eight square grids of side 8 through 15, and reconstructs coordinates using distances from two corners. The remaining 257 vertices form a tree.

For each target k from 15 down to 1, grids of side s ≤ k remain intact and use a row sweep ending at the tree attachment. Larger grids retain the triangle i + j < k at the attachment and the far corner. When k = s − 1, two vertices at an adjacent corner replace the far corner. All discarded grid vertices precede the threshold.

The solver completes the local graph with fill edges and repeatedly removes a vertex whose remaining neighbors form a clique, reserving the attachment until last. Reverse breadth-first order removes tree children before parents. Width zero reuses the width-one permutation with t = 1,356. The fixed construction stops after 16 vectors. There is no randomized local search.

### Medium graph

**Initialization.** `medium_core.py` uses first appearance in the edge list to split 370 dense-side vertices from 1,029 sparse-side vertices. Eight dense-side vertices have neighbors across the split. Most constructions hold these anchors until the end and treat them as a clique. `boundary.py` groups sparse vertices with identical closed neighborhoods into 513 classes weighted by their sizes.

The dense greedy walks combine live neighborhood size, newly exposed vertices and random noise. The 12 (expansion, noise) settings in `medium_core.table` are (0, 0.1), (0, 3), (0, 7), (0.2, 2), (1, 4), (2, 5), (100, 1), (100, 400), (0, 0.1), (1, 3), (100, 0.1) and (100, 170). The last four begin with a fixed 34-vertex chain. Sparse initialization in `medium_solver.baseline` uses (noise, expansion) settings (0, 0), (2, 0), (0, 1), (3, 3), (20, 100) and (500, 100). Both use the zero-based trial number as the Python seed.

**Dense search.** `dense_search.cpp` starts from the chain-first walk with seed 8. It proposes swaps with probability 0.35 and insertions otherwise, biasing some positions toward peak degree. It recomputes the changed interval, uses a temperature-dependent allowance for worsening the sum of exponential degree penalties, and periodically returns to the best penalty found.

| Stage | Iteration budget | Fixed initial positions | Seed | Penalty coefficient | Cycle and temperature |
|---|---:|---:|---:|---:|---|
| Initial | 365,000 | 94 | 2003 | 0.8 | 25,000 steps, 0.38 exp(−5f) |
| Refinement | 850,000 | 34 | 12179 | 0.44 | 110,000 steps, 0.17 exp(−4f) |

Here f is the fraction of the current cycle completed. Refinement starts from the first stage’s last saved width improvement. A separate search restarts from the original order with seed 2003 and makes six alternating sweeps over protected region sizes 1–220. It exchanges inside and outside vertices to reduce neighborhood coverage, then tests a greedy elimination order inside the region. Each size receives 12,000 proposals, tripled at multiples of five. Starting temperatures cycle through 5, 2 and 0.6 with linear cooling. The saved `dense_plans.txt` contains 43 plans.

**Sparse ordering.** `refine.py` starts five searches from the first sparse baseline. `order.cpp` tracks connected components of eliminated vertices, proposes 40% swaps and 60% insertions, and favors moves near the current peak. A weighted exponential degree penalty governs acceptance. The best order is retained by width, with penalty breaking ties. Temperatures change geometrically every 1,000 iterations.

| Stage j | Iterations per search | Temperature start → target | Coefficient |
|---:|---:|---|---|
| 0 | 750,000 | 0.58 → 0.02 | b |
| 1 | 1,450,000 | 0.185 → 0.002 | b |
| 2 | 1,750,000 | 0.105 → 0.001 | 1.35b |
| 3 | 1,900,000 | 0.055 → 0.0002 | 1.75b |

The five b values are 0.35, 0.6, 1.0, 0.25 and 1.2. Search i at stage j uses seed 39047i + 631j + 7. Each stage continues from its predecessor. The original `refine.py` output reported final regional widths of 222, 222, 225, 223 and 222.

`relax.py` makes the anchors movable, first removing classes whose live neighborhoods are cliques. Six searches start from final sparse checkpoints indexed by i modulo 5. Each runs 12 stages of 390,000 iterations with seed 12i + j + 111. Coefficients are 0.17, 0.23, 0.33, 0.41, 0.53 and 0.78. Starting temperatures cycle through 0.4, 0.31, 0.52 and 0.24 by (i + j) modulo 4, overridden to 0.13 for the first two stages of even-indexed searches. The target is 0.001.

**Sparse separators and assembly.** `cutsearch.py` and `separator.cpp` perform nine sweeps over class counts 5, 8, …, 176. Each starts in increasing neighborhood-size order and carries the best order forward. Each size gets 560,000 exchange attempts, seeded by 1000 × trial + size. Initial temperatures are 1.05 for even trials and 1.5 for odd trials, cooling geometrically toward 0.065. The cost rewards larger retained classes and penalizes their external boundary. Every third proposal favors a vertex already covered by the current neighborhood.

`medium_solver.py` combines the longest feasible regional orders for each width budget. Vertices outside the protected regions and their boundaries can go before the threshold. The fixed-anchor sweep ran from 222 down to 7. Separate movable-anchor orders supplied zero-threshold alternatives. The final set used 19 fixed-anchor vectors and one movable-anchor vector, `open_5_0`.

### Large graph

`large_solver.split` identifies and checks cliques of 300, 400 and 500 vertices. The other 1,226 vertices form the low-degree region. Removing part of a clique can expose outside neighbors that subsequently become mutually adjacent. The methods vary which external contacts they allow and which vertices they remove before the threshold.

| Method and source | Construction and stopping rule | Vectors in final set |
|---|---|---:|
| `satellite` in `large_solver.py` | Remove vertices adding no new contacts first. Otherwise rank contact sets by cost per newly available vertex, adding 10 per contact outside the 500-clique. Use degree-based residual elimination. The final sweep covers 499 down to 124 by 5. | 5 |
| `closure` in `large_alt.py` | Use minimum cuts to trade retained low-degree interior size against boundary size. Vary allowed contacts using components of size at least 30 and more than twice their boundary size. Refine the trade-off while a new cut improves the connecting line. Keep boundaries up to 180 and eliminate the interior before its boundary. | 7 |
| `cover` in `large_sat.py` | Restrict external contacts to the 500-clique. Enumerate shared contact patterns by component and combine budgets with knapsack dynamic programming. Sweep 298 down to 162 by 2. | 5 |
| `joint` in `large_joint.py` | Build bipartite contact graphs and use a NetworkX minimum-fill tree decomposition with asserted width at most 8. Optimize contact budgets on its bags. Choose the 400-clique prefix first, then a compatible 300-clique prefix. Delay selected low-degree neighbors. Sweep 138–190. | 2 |
| `bridge` and `paired` in `large_bridge.py` | Allow low-degree vertices to join one or both removed regions. Use minimum cuts at 18 prices from 1 to 250, with capacities 1000−price, 1000 and 10⁸. Trim paired regions greedily while the boundary budget permits. Target 124–138 where feasible. | 0 and 1 |

The 18 prices in `large_bridge.families` are 1, 5, 10, 15, 20, 25, 30, 35, 40, 50, 60, 80, 100, 120, 150, 180, 210 and 250. The final Large population therefore combined five method families. Target labels are construction parameters. Actual widths and thresholds come from the logged vectors. The archived generators stop when their finite schedules are exhausted. The overall development process was adaptive. No prespecified experiment-wide time limit, evaluation budget or convergence test is documented.

## 3. Difficulties and observed responses

| Difficulty | Recorded response and evidence |
|---|---|
| The challenge page required JavaScript, and its dependency summary was incomplete. | The original run retrieved public metadata through ESA’s GraphQL service and downloaded the three evaluator modules. After package visibility problems, dependencies were installed into a workspace directory. The CPU PyTorch build was used. Two legacy event pages returned HTTP 404. |
| Eliminating vertices before the threshold still creates fill and can trigger the global cap. | The simulator processes the entire permutation. Large row 3,504 targeted width 200 but recorded 215. Row 83,607 targeted 145 but recorded 146. The search used observed widths for selection. |
| Medium’s preliminary region split left ten connecting vertices. | Development tests moved from 368 dense-side vertices to 370, reducing the anchor count to eight. The final code asserts the split. |
| Two Medium implementations initially disagreed by one degree. | The original diagnostic printed 286 versus 287, 266 versus 267, 235 versus 236 and 225 versus 226. The Python partial-order calculation was changed to exclude the vertex’s own bit. Later paired diagnostics agreed. This correction concerned regional search. |
| Fixing Medium’s anchors restricted the full-graph order. | At t = 0, Medium rows 11,263, 11,539 and 34,301 recorded widths 274, 222 and 220. The last came from the movable-anchor search. |
| A proposed threshold could discard an unnecessary vertex. | Large row 111,136 recorded `paired_128` at t = 1,009. Row 111,265 reused the permutation at t = 1,008 with the same width 128. The latter was selected. |

**Interpretation.** These examples support validating the full order and considering multiple thresholds. They do not measure the independent causal effect of each change.

## 4. Superseded approaches and negative evidence

- **Small.** The initial triangle-plus-far-corner construction had a predicted score of −1,829,915 in the development notes. The adjacent-corner exception was introduced before full scoring. The earlier value was a calculation, not a logged population evaluation. Only the revised construction has an official result.
- **Medium.** Exploratory minimum-degree and minimum-fill tests on the preliminary sparse region with ten anchors gave regional widths 290 and 274. The first complete greedy population scored −1,710,816. Greedy ordering survived as initialization and local processing. Development records show dense regional widths improving through 112, 101 and 91. The 850,000- and 1,600,000-iteration refinement trials both reported 91. An earlier alternative refinement was last observed at 101, but its final process summary was unavailable.
- **Large.** A less restricted contact-enumeration prototype ended with exit code 137. The cause was not established. Component budgets, tree decomposition and minimum cuts were subsequently used. The one-sided bridge construction improved the accumulated score to −5,502,302, then disappeared from the final selection after paired cuts were added. Earlier greedy and closure candidates remained useful.

These development observations are not a complete trial registry. Regional widths, predicted scores and verified full-population scores are different measurements.

## 5. File inventory and reproduction requirements

The project contains 159 files listed in `SHA256SUMS` plus the manifest itself. The supplied ZIP also contains macOS metadata, including `.DS_Store` and `__MACOSX/` entries. These have no solver role. The following groups account for the project files.

| Files | Purpose and necessity |
|---|---|
| `README.md`, `Approach.md`, `small_notes.md`, `SHA256SUMS` | Usage, original results and timing, Small construction details, and file integrity. Documentation and provenance. |
| `requirements.txt` | Pinned direct dependencies for the recorded environment. Needed to recreate the documented software setup. |
| `engine.py`, `optimize.py` | Graph loading, simulation, logging, population selection, verification and solver dispatch. Required for the packaged optimization workflow. |
| `small_solver.py` | Complete Small generator. |
| `medium_core.py`, `medium_solver.py`, `boundary.py`, `cutsearch.py` | Medium split, dense plans, sparse classes, cached region processing and assembly. Required for normal Medium generation. |
| `dense_plans.txt`, `partial/cuts_*.json`, `partial/sparse_*.json`, `partial/open_*.json` | Dense plans and 9 cut files, 20 fixed-anchor checkpoints and 72 movable-anchor checkpoints. Preserve these for the recorded cached search. |
| `dense_search.cpp`, `order.cpp`, `separator.cpp`, `refine.py`, `relax.py` | Native search kernels and additional Python drivers for rebuilding Medium caches. Used with `medium_core.py`, `boundary.py` and `cutsearch.py`. Compiled binaries are not bundled. |
| `large_solver.py`, `large_alt.py`, `large_sat.py`, `large_joint.py`, `large_bridge.py` | The six Large construction families described above. All five modules are used by the full generator. |
| `official/__init__.py`, `official/small.py`, `official/medium.py`, `official/large.py`, `official/LICENSE` | Package marker, ESA evaluator modules and repository license. The corresponding evaluator is required for official scoring. |
| `official/data/spoc3/torso/easy.gr`, `medium.gr`, `hard.gr` in the same directory | Original edge lists for Small, Medium and Large respectively. Required for generation and evaluation. |
| `results/started.txt` and `recheck/started.txt` | Separate wall-clock origins for the original campaign and saved-solution replay. |
| `results/<problem>/solution.json`, `verification.json`, `evaluations.csv` | Final decision vectors, recorded score with ordered fitness pairs and source row IDs, and primary log. Each of `small`, `medium` and `large` has all three files. |
| `recheck/<problem>/solution.json`, `verification.json`, `evaluations.csv` | Corresponding outputs from the separate replay. Evidence for repeatability of scoring. |
| `check_solution.py`, `audit.py`, `logs.py` | Replay saved solutions, inspect or reconstruct logged records, and merge the two runs respectively. |
| `standings/scores.json`, `comparison.json`, `leaderboard.md`, `compare.py`, `refresh.py`, all under `standings/` | Public snapshot, calculated placements, explanatory notes, ranking calculation and optional online retrieval. Only the snapshot and comparison code are needed to reproduce the historical ranking calculation. |

**Minimum files by purpose.** The three primary `solution.json` files contain the exact final populations. The supplied replay program also reads the corresponding `verification.json` files and needs `engine.py`, the official modules, graph data and dependencies. It does not need the search caches. Regenerating candidates needs the problem-specific generators and data. Rebuilding Medium’s caches additionally needs the native sources, drivers and compiler. Reconstructing the historical selection from logged candidates requires the primary CSVs.

**Other recorded outputs.** The original delivery included `TorsoDecompositions.zip`, a separate Markdown copy saved as `Approach(6).md`, and `small_evaluations.csv`, `medium_evaluations.csv` and `large_evaluations.csv`. The three merged CSVs are outside the supplied ZIP. The original delivery record gives 68, 97,662 and 116,711 data rows respectively. `logs.py` preserves the original run IDs and times while renumbering references and aligning the clocks.

The original workspace also held temporary files. `research/` contained retrieved pages, scripts, graph comparisons, installation logs, trial outputs, timestamps and packaging checks. `boards/` held public metadata and scoring checks. `smallwork/`, `medwork/` and `largework/` held structural analyses, prototypes and intermediate outputs. `deps/` and `tooling/` held local software, and `testpack/` held a validation extraction. These directories are absent from the supplied archive. An exhaustive file-by-file inventory of overwritten or discarded scratch material is unavailable.

## 6. What the evaluation logs cover

**Finding.** The CSVs cover several successive versions of the complete-solution search, population selections and explicit official checks. They also document a separate replay. They are broader than a final-algorithm-only log. They do not capture every internal objective or surrogate calculation performed during development.

I counted existing rows by stage, followed permutation references, decoded stored permutation bytes and counted distinct combinations of permutation and threshold within each problem. No widths or hypervolumes were recomputed for this report.

| Primary log measure | Small | Medium | Large | Total |
|---|---:|---:|---:|---:|
| `search` rows | 16 | 97,596 | 116,618 | 214,230 |
| Rows storing a full permutation | 16 | 341 | 288 | 645 |
| Distinct permutations | 15 | 294 | 283 | 592 |
| Distinct decision vectors | 16 | 84,010 | 114,117 | 198,143 |
| `population` rows | 1 | 3 | 9 | 13 |
| `official` vector checks | 16 | 20 | 40 | 76 |
| `verified` population checks | 1 | 1 | 2 | 4 |
| All primary rows | 34 | 97,620 | 116,669 | 214,323 |

The permutation and distinct-vector counts are subsets or deduplications of the search rows. They must not be added to the row totals.

- **Search.** Each call to `Run.add` computes one elimination profile and stores the permutation as Base64-encoded, zlib-compressed little-endian 16-bit vertex IDs. Additional thresholds refer back with `@` and an earlier ID. The 214,230 search rows therefore include 213,585 reference rows. The score for one vector is −(n − t)(n − w).
- **Population.** The `population` rows record selected sets and their negative hypervolume, with space-separated vector IDs. Intermediate dynamic programming states are omitted.
- **Official.** Each `official` row corresponds to a logged `udp.fitness` call. Its scalar score is calculated by the wrapper from the returned pair. Each `verified` row corresponds to `combine_scores`. Large’s 40 primary vector checks cover two populations of 20.
- **Replay.** The replay added 56 search rows, three population rows, 56 official vector checks and three verified population checks. All replay vectors already occurred in the primary search. Across both runs, the records document **132 official vector calls and seven official population calls**, with 214,441 CSV rows of all kinds.

The logs omit individual annealing proposals, rejected moves, regional order scores, separator costs, min-cut calls, exploratory arithmetic and intermediate selection states. They also do not record every possible threshold of every permutation. Original audit utilities checked score arithmetic separately. There is no independent, process-wide trace proving that every full-objective invocation passed through the logger. The most defensible publication wording is **214,230 logged primary vector–threshold records, representing 198,143 distinct complete decision vectors**.

## 7. Reproducibility and limitations

1. **Saved-result reproducibility is the strongest finding.** The original replay reproduced all 56 selected vectors’ objective pairs and three population scores. The earlier `audit.py --regenerate` output also reported regeneration of the selected orders from the caches. That check compares orders by method label. It does not demonstrate an identical full search trajectory or an independent rebuild of every cache.
2. **The experiment was cumulative.** `Run` reloads earlier search records and retains the first representative of an objective pair. The final generator omits some exploratory trials. A fresh run can therefore have different IDs, timings, candidate counts or tied representatives. The original source history and every trial configuration were not archived.
3. **The solver is instance-specific.** It uses the grid dimensions, the Medium edge-list ordering, fixed regional sizes, clique sizes and numerical thresholds. Changing vertex labels or edge-list order can affect decomposition and tie-breaking. No generalization experiment is documented.
4. **The environment is partly specified.** The recorded platform was x86-64 Linux, CPython 3.12.16 and CPU PyTorch. `requirements.txt` pins PyTorch 2.6.0+cpu, Matplotlib 3.10.8, NumPy 2.3.5, SciPy 1.17.0, Loguru 0.8.0, PyGMO 2.20.0, NetworkX 3.7 and igraph 1.0.0. Native stages used g++ 14.2.0 and machine-specific optimization. Fixed seeds do not eliminate compiler, floating-point, library or tie-order differences. No full environment image or transitive dependency lock is included.
5. **Timing is wall-clock evidence.** The original completion record reports 1,089.300 seconds from the first timed action through file delivery. Recorded phases were 248.782 seconds for research and setup, 41.955 for shared implementation before the first run, 494.140 for optimization and continued development, and 304.423 for final verification, packaging and delivery. `Approach.md` ends its detailed breakdown earlier, at 1,050.801 seconds through documentation. Parallel work prevents attribution of exclusive development or CPU time to each method.
6. **Performance claims are limited to the recorded instances and snapshot.** No proof of global optimality, independent repeated full campaigns, uncertainty intervals or controlled operator comparisons are available. The saved rankings describe the public standings on the experiment date. They do not confer an official competition result.

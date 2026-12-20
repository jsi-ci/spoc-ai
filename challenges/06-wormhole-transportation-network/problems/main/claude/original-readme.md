# SpOC 2 – Wormhole Transportation Network: solver and results

**Best score: 273.3218664798187.** That is 0.01296 below the current #1 on the public leaderboard (anonymous2905, 273.3348211950215, displayed as 273.335). All constraints are satisfied, checked with the unmodified official UDP: origin violations 0, path violations 0, window constraint −1.55·10⁻⁶ ≤ 0. Nothing was submitted to the platform.

## 1. What actually decides the score

* The window constraint couples only the earliest ship (0, delay −0.9514) and the latest ship (11, delay +0.9479). Together they must shift their arrival times by 0.89937 (ship 0 forward, ship 11 backward). That takes about 330 hops each over low-variance wormholes. The other ten ships need 0–0.27, so their variance stays far below the maximum. The score is therefore `max(var ship 0, var ship 11)`.
* Each edge has mean ∈ [−0.002, 0.002] and variance ≥ 2.6·10⁻⁶. A 10× penalty applies to the second visit of a node by any ship, ordered by time. So a solution is two (almost) node-disjoint long paths that collect "fast" low-variance edges in opposite time directions.

## 2. Exact model of the critical pair

The two ships are modelled as a binary flow MIP:

* min `z`, subject to `z ≥ Σ variance` for each of the two ships
* `mean gain(ship 0) + mean loss(ship 11) ≥ 0.89937`
* flow conservation from the origin sets to node 105
* at most one 1×-visit and one 10×-visit per node, where a 10×-visit requires an earlier 1×-visit; ship 11 may take the 10× slot of a node used by ship 0
* hop limits
* subtour-elimination cuts, separated by max-flow

Every feasible solution of the real problem maps onto this model at the same or higher cost, so its bounds are valid for the whole problem.

## 3. Algorithm (`wormhole_solver.py`)

0. **Baseline**: a label-correcting DP (numba) builds elementary low-variance paths for all 12 ships. This gives about 285.4 in one minute.
1. **LP column generation** over all 2 × 2 × 1,998,600 columns. Potentials of nodes without flow are re-optimised by Bellman-Ford over every edge, so pricing is exact.
2. **Root subtour cuts** raise the LP from 263.27 to **272.53623**. This is a **certified lower bound** for the complete problem: the duals are made feasible for all ≈8 million columns, with a minimum reduced cost of 0.
3. **Arc filter**: only arcs on an origin→destination walk with total reduced cost ≤ 1.0 can appear in a solution within 1.0 of the bound. This leaves about 27k of the 8M columns. All 2- and 3-cycles among them are cut up front.
4. **Two parallel search processes** on the exact pair MIP (HiGHS 1.16):
   * joint branch-and-cut bursts; a burst is interrupted 3 s after an incumbent with loops appears, its cuts are added and the burst restarts;
   * **exact repair**: one ship's path is fixed and the other is re-optimised to proven optimality;
   * **exact polishing**: alternating single-ship MIPs, "max mean s.t. variance ≤ Z" then "min variance s.t. mean ≥ rest", which move time shift between the ships until no step lowers `max(var)`;
   * **exact LNS**: random or segment or cluster subsets of both paths stay fixed and the rest is solved to optimality, with adaptive neighbourhood size.
5. The **ten other ships** are routed by the DP on the remaining nodes into one common window of width 1. Routes are reused when they don't conflict.

Every complete solution is scored by the unmodified official `udp.fitness` and appended to `results/evaluations.csv`.

### Disclosure: seeded cut pool

The final run loads `subtour_cut_pool_from_development.pkl`: 1,210 subtour-elimination cuts collected by development runs. These are valid inequalities, not solutions, and the run starts with no incumbent. Without them the joint MIP needed far longer to produce loop-free near-optimal pairs. Four earlier full attempts without the pool or without polishing are kept in `results_aborted_attempt1-4/`.

## 4. Results and comparison

| | score |
|---|---|
| **this work (final run)** | **273.3218664798187** (found after 955 s of a 3,600 s run; 273.3348211950215, equal to #1, after 617 s) |
| leaderboard #1 anonymous2905 | 273.3348211950215 |
| #2 anonymous3269 | 273.6377 |
| #3 anonymous3651 | 274.1285 |
| #4 anonymous8662 | 274.194 |
| #5 anonymous2725 | 297.847 |
| certified lower bound | 272.53623 (gap 0.80, 0.29 %) |

**Estimated ranking: 1st.** The score is strictly lower than every public entry; it would display as 273.322 against 273.335. The full-precision leader score was read from the challenge page's own leaderboard data.

How far from optimal? The certified lower bound is 272.53623, so the remaining gap is at most 0.785 (0.29 %). Optimality is **not** proven. During development the old score 273.33482 looked locally optimal: exact search on a union of 107 near-optimal paths and LNS neighbourhoods of up to 96 % of the arcs found nothing better. The exact polishing step then found 273.32187. A Lagrangian-decomposition bound (bundle method over node prices, exact single-ship MIPs) was also computed; it was not finished and is not part of the claim.

## 5. Files

* `wormhole_solver.py`: complete solver. Run `python wormhole_solver.py --out results --time 3600 --cut-pool subtour_cut_pool_from_development.pkl`.
* `official/udp_wormhole.py`: official evaluation code, unmodified (sha256 2fbe1dd5…d098).
* `verify_solution.py`: re-scores `results/best_solution.json` with the official UDP in a fresh process.
* `requirements.txt`: pinned dependencies (Python 3.13).
* Data: download `database.npz` from https://api.optimize.esa.int/data/spoc2/wormholes/database.npz into `data/spoc2/wormholes/`.
* `results/`:
  * `evaluations.csv`: every evaluated solution of the final run, with evaluation number, elapsed time, stage, score, constraint values, best-so-far, hops per ship and all 12 paths;
  * `best_solution.json`: in submission format;
  * `best_chromosome.npy`;
  * `summary.json`;
  * `run.log`;
  * `progress.png`.
* `all_evaluations.csv`: every official evaluation of the whole project (development runs, aborted attempts, final run), with a `run` column.
* `plot_progress.py`: draws `progress.png` from a CSV log.
* `development_scripts.zip`: the exploratory scripts (bounds, decomposition, LNS, proof attempts), for transparency only.

## 6. Measured wall-clock time

| phase | from → to (UTC, 20 Dec 2026) | duration |
|---|---|---|
| research: problem page, evaluator, data | 17:11:54 → 17:27:48 | 15 min 54 s (about 12 min of it spent getting `database.npz`, because the workspace could not reach api.optimize.esa.int and the user supplied the arrays) |
| implementation and development | 17:27:48 → 21:41:19 | 4 h 13 min 31 s (model, bounds, exploratory optimisation runs, proof attempts, one session restart, smoke tests and 4 aborted final-run attempts; these are interleaved and not separable) |
| optimisation: final run | 21:41:19 → 22:41:25 | 1 h 0 min 6 s (solver clock 3,600.1 s; 2 cores) |
| packaging | 22:41:25 → end | see the reply that delivered these files |

# Retrospective report: ESA SpOC-2 "Wormhole Transportation Network" optimisation experiment

The experiment ran on 20 December 2026; all times are UTC. This report was written afterwards from the existing artifacts only. While writing it I ran no optimisation and no objective-function evaluation, and changed no experimental artifact. The only actions were read-only: file listings, checksums, reading CSV and pickle files, and comparing stored paths.

## 0. Sources, labels and units

**Labels used throughout**
- **[V] verified:** stated in a file, log or recorded tool output named next to it.
- **[I] interpretation:** an assessment made in this retrospective.
- **[U] uncertain or unavailable.**

**Sources**
- **TL:** `/home/claude/wtn/timeline.log`, 17 time markers [V]. Each marker was written by a shell command at the moment that command ran, so a marker can lag the event it names by seconds to about a minute.
- **FL / FE:** `final/results/run.log` and `final/results/evaluations.csv` of the final run [V].
- **Tr:** tool outputs recorded in the session transcript [V]. Several development log files were later overwritten, so for those runs the transcript is the only record.
- **Code:** files under `/home/claude/wtn/` (paths below are relative to it).

**Units**
- "Score" is the official fitness: 10⁴ × the largest accumulated variance of any ship.
- The code uses variance × 10⁴ ("score units") and mean × 10³ ("mean units").
- Times marked "≈" are inferred from clocks printed in tool outputs, not from TL.

**Environment [V]**
- Hardware: cloud workspace with 2 vCPU (Intel Xeon @ 2.30 GHz, KVM), 15 GiB RAM, Linux.
- Software: Python 3.13.18, NumPy 2.5.3, SciPy 1.18.1, HiGHS (highspy) 1.16.1, Numba 0.68.1, NetworkX 3.7, Matplotlib 3.11.2, Loguru 0.8.0.
- PySCIPOpt 6.3.0 / SCIP 10.0 was used in one development test only.
- The official evaluator says it was written and tested with Python 3.10.8 and NumPy ≥ 1.24.2.

---

## 1. Chronological summary of the approaches attempted

### 1.1 Timeline

| # | Time (UTC) | Approach / activity | Recorded outcome | Evidence |
|---|---|---|---|---|
| 1 | 17:11:54 – 17:27:48 (TL) | **Research.** Problem and About pages read via Firecrawl. The shell download of the evaluator was refused by the workspace egress proxy (HTTP 403 for api.optimize.esa.int), so the evaluator came via Firecrawl `rawHtml`. `example.npy`, `submission_helper.py` and the database's zip metadata (size, member CRC32s) were read through the built-in browser on the user's Mac. The built-in-browser download of `database.npz` produced no file. The user then attached the 7 member arrays (17:26:00, TL). | Instance: 10,000 nodes, 1,998,600 directed edges, jump limit 500, window 1, destination 105, 12 ships × 14 origin nodes, delays −0.951…+0.948. Means in [−0.002, 0.002], variances in [2.6·10⁻⁶, 3.9·10⁻³]. | Tr; `build_db.py`; `analyze1.py` |
| 2 | ≈17:28 – 17:38 | **Two-ship flow LP by column generation** (`lp1.py`), then `model.py`/`root.py`. These added second-visit (10×) columns, node-capacity rows, Bellman–Ford ("smoothed") pricing, and max-flow subtour cuts. | `lp1.py` v1: 301.83 after 111 s, not converged, killed. v2: 263.33 after ≈98 s, not converged. `root.py`: LP 263.2656 (with 10× columns) in ≈13 s; with subtour cuts 272.5362 at 28.5 s. | Tr; `root1.log`; TL 17:38:20 |
| 3 | ≈17:38 – 17:40 | **Reduced MIP** (`mip1.py`, 29,567 binaries: columns with reduced cost ≤ 0.3). | Optimal 272.8945 in 32.5 s, but ship 11's arc set was disconnected (4 violated subtour sets), so it was not a valid pair. | Tr |
| 4 | ≈17:41 – 17:58 | **First pipeline** `run/wormhole_solver.py` v1: DP heuristic + LP + cuts + MIP rounds with lazily added cuts. Runs dev1 and dev2. | dev1 crashed after evaluation #1 (285.2088, window +2.40·10⁻³, infeasible). dev2: DP evaluations 286.0168 / 291.2335 / 285.3539 (feasible); lower bound 272.53623 at 217.5 s; MIP rounds z = 272.8946 (18 s) and 273.0475 (125 s). Evaluations #4–#20 were partial solutions with subtours, all infeasible (window +0.098 … +0.593). | `run/dev1`, `run/dev2/evaluations.csv`; `run/wormhole_solver_v1.py` (= dev2 code) |
| 5 | ≈17:58 – 18:28 | **Alternatives for the coupled MIP**: up-front 2/3-cycle cuts; SCIP branch-and-cut; HiGHS restart loop (`mipdev.py`); perturbed Lagrangian diving (`harvest.py`); alternating exact single-ship solves (`alt.py`); iterated local search with priced node stealing (`ils.py`, `ils2.py`); Lagrangian decomposition bound (`dec.py`); branch-and-bound on node ownership (`bnb.py`); construct–merge–solve (`cmsa.py`). | Details in §4. Best pair cost in this phase: 273.380461 (repair inside `bnb.py`). | Tr; `/tmp/alt/*.pkl` |
| 6 | 18:28:38 (TL) – ≈18:54 | **Cooperating joint MIP processes** (`joint.py`) with exact repair. Also `enum1.py` (path enumeration), `pat.py`/`gap1.py` (gap analysis), `pol.py` (polishing), `mim.py` (meet-in-the-middle matching), `lns.py` (exact large-neighbourhood search). | joint: 273.377432 (process 2 at 888 s). Polishing and meet-in-the-middle: no improvement. LNS, after a bug fix (§3): **273.334821** at 68.4 s. | `/tmp/joint/ub2.pkl`, `/tmp/lns/b1.pkl`; TL 18:54:09 |
| 7 | ≈18:54 – 19:16 | **Filtering and probing** (`probe.py`), a test of HiGHS time-limit semantics, LNS on filtered columns, a "reference producer" (`joint2.py`) plus LNS reference mode. Leaderboard read at full precision. | Path filter: ≈108k → 17.1k columns. 3 of 538 incumbent arcs could be fixed. No further improvement. Leader = 273.3348211950215, the same value as the development incumbent. | Tr; `/tmp/alt/F.pkl`, `probe.pkl`; TL 19:15:54 |
| 8 | ≈19:16 – 19:48 | **Lagrangian decomposition with a bundle method** (`dec2.py`) at Z = 273.3347. **Exact MIP on the union** of 107 near-optimal single-ship paths (`merge2.py`). | Best residual "excess" 0.2908 score units; positive, so nothing proven. Union MIP infeasible for z ≤ 273.3347 (74.4 s). | `run/dec2.out`, `dec3.out`, `merge.out`; TL 19:48:14 |
| 9 | 19:48 – ≈20:34 | **Optimality-proof attempt**: `dec4.py` (arc elimination + valid inequalities), `jproof.py` (joint MIP with those inequalities), `dec5`–`dec7`. | A spurious "PROVEN" caused by a bug was discarded. Excess 0.2743 → 0.2033. `jproof` found no integer solution and its bound did not move in > 1,450 s. dec5–dec7 brought no improvement and stopped on safety assertions. Abandoned. | `run/dec4.out` … `dec7.out`, `jproof.out`, `/tmp/dec/jproof1.log` |
| 10 | ≈20:34 – 20:40 | **Session worker restart.** | `jproof.py` (suspended) survived; dec7 workers became defunct. | Tr; TL 20:40:40 |
| 11 | 20:40:40 – 21:41:19 (TL) | `final/wormhole_solver.py` written; smoke tests 1–2; final-run attempts 1–4. | Attempts 1–3 never improved on the DP baseline (285.3539). Attempt 4 reached 273.9874 before it was stopped. | `final/smoke`, `final/results_aborted_attempt1…4`; TL |
| 12 | 21:41:19 – 22:41:25 (TL) | **Final run** (attempt 5), 3,600 s budget. | 28 official evaluations, all feasible. 273.334821 at 617.3 s; **273.3218664798187** at 954.7 s; no improvement afterwards. | FL, FE, `final/results/summary.json` |
| 13 | 22:41:25 – 22:42:49 (TL) | Packaging: progress plot, merged log, README, zip. | — | TL |

### 1.2 Wall-clock accounting [V from TL; phase boundaries are manual markers]

| Phase | Interval (UTC) | Duration |
|---|---|---|
| Research (much of it spent obtaining the data file, from the first refused download shortly after 17:12 until 17:26:00) | 17:11:54 – 17:27:48 | 15 min 54 s |
| Implementation and development (exploration, proof attempts, final-solver construction, smoke tests, aborted attempts; these are interleaved and not separable) | 17:27:48 – 21:41:19 | 4 h 13 min 31 s |
| Final optimisation run | 21:41:19 – 22:41:25 | 1 h 00 min 06 s (solver clock 3,600.08 s, FL) |
| Packaging | 22:41:25 – 22:42:49 | 1 min 24 s |
| **Total** | 17:11:54 – 22:42:49 | **5 h 30 min 55 s** |

This retrospective was prepared after 22:59 UTC and is not included in these figures.

---

## 2. The final optimisation algorithm

The final algorithm is `final/wormhole_solver.py` (sha256 337d1c32…2ab2). The file was last modified at 21:41 UTC, immediately before the final run was launched, and not afterwards [V file mtime, TL]. It is therefore the code of the final run.

### 2.1 Reduction to two critical ships

- The window constraint requires all arrival times to lie within 1. The earliest ship (0) and the latest ship (11) must together shift their arrival times by NEED = (delay₁₁ − delay₀ − 1) × 10³ = 899.371 mean units [V FL line 1].
- The other ten ships end with much lower variance. In the final solution they score 16.5–217.7 against 273.32 for ships 0 and 11 [V `summary.json`].
- The search therefore optimises ships 0 and 11 exactly and routes the rest heuristically. That this decomposition loses nothing at the optimum is an assumption supported by these numbers, not a proof [I].

### 2.2 Two-ship model (class `Model`)

**Variables**
- `z` (continuous).
- Per ship k ∈ {0, 11} and edge e: a first-visit column (variance factor 1) and a second-visit column (factor 10).
- One start column per origin node.
- Edges leaving the destination are excluded.

**Rows**
- **Objective:** min z, with z ≥ Σ factor·variance for each ship.
- **Time shift:** Σ mean·sign ≥ NEED, where sign = +1 for ship 0 and −1 for ship 11.
- **Path structure:** hops ≤ 500 per ship; exactly one start per ship; flow conservation with sink 105.
- **Node capacity:**
  - C: at most one first visit per node over both ships;
  - W: second visits ≤ first visits;
  - W0: a second visit by ship 0 requires ship 0's own first visit.
- **Subtour elimination:** flow of ship k into set S, plus starts inside S, ≥ first-visit flow out of u ∈ S. Separated exactly by max-flow (`Model.separate`; ε = 0.02 at the root, 0.5 for integer points; ≤ 80 cuts per call).

**Data:** means and variances are cast to float32 and then to float64, mirroring the evaluator's float32 cast [V code].

**Not in the model [V code]:**
- ships 1–10;
- third or later visits of a node;
- the visit pattern "ship 11 visits first, ship 0 visits second", which is excluded by row W0;
- time ordering of visits. Which ship pays 10× at a shared node is fixed by the rows, not by time.

**Exact pair cost.** Outside the MIP, a two-ship cost `pair_cost` replicates the evaluator's time-ordered revisit penalty (factor 10^min(order, 10)) for ships 0 and 11 only. It is the surrogate objective used inside the workers [V code].

### 2.3 Initialisation

1. **DP baseline (main process).** A label-correcting dynamic program (`_dp`, Numba) builds elementary low-variance paths.
   - Cost per edge: variance − λ·sign·mean.
   - Critical ships use λ ∈ {0.6, 0.7}, and ship 0's share of NEED is 0.5 or 0.51; ship 11 avoids ship 0's nodes and covers the rest.
   - The other ships are routed by `fill_others`.
   - This produced evaluations #1–#2 [V FE].
   - The DP solutions are **not** passed to the search workers; they only supply initial logged solutions and reusable routes for ships 1–10 [V code: `search_process` receives only `ub0`].
2. **LP column generation.**
   - Initial columns, with λ = 0.61: first-visit columns with variance − λ·sign·mean < 0.8 and variance < 4 score units; 10× columns with variance < 0.15; the 1,500 cheapest arcs out of origins; the 400 cheapest arcs into node 105.
   - Interior-point method first, then simplex.
   - Pricing: exact pricing over all 7,994,400 columns via Bellman–Ford re-optimisation of node potentials, plus columns with reduced cost < 0.25 (≤ 20,000 per round).
   - At most 40 rounds; stopped when no improving column remained (4 rounds in the final run) [V FL].
3. **Root subtour cuts** until no violated cut remained and nothing priced (8 rounds, 86 cuts in the final run) [V FL].
4. **Dual certification** (`certified_duals`): the duals are made feasible for all columns, and the dual objective gives LB = 272.53623.
   - Recorded: "min reduced cost over all 7994400 columns 0.0e+00, absorbed 4.5e-13" [V FL].
   - This is a numerical bound for the model of §2.2. Its validity for the full problem is limited (§8, item 1).
5. **Arc filter** (`path_filter`, gap = 1.0): a column is kept only if some origin → 105 walk through it has total reduced cost ≤ 1.0. Kept columns per (ship, visit type): (0, first) 13,119, (0, 10×) 64, (11, first) 13,985, (11, 10×) 56 [V FL].
6. **Initial cuts:** all 2- and 3-cycles among the kept columns, plus the 86 root cuts, plus the 1,210 cuts from `subtour_cut_pool_from_development.pkl`, giving 2,714 initial cuts [V FL]. The pool is a development product (§5, §7).
7. **Workers start without an incumbent**, with cutoff ub₀ = LB + 1.5 × gap = 274.036 [V code; FL "current 274.03623"].

### 2.4 Search operators and local-search mechanisms (function `search_process`, two processes)

Each worker holds the filtered two-ship MIP with binary columns. HiGHS settings: 1 thread, relative gap 0, absolute gap 10⁻⁴.

- **Joint branch-and-cut burst.** Worker 0 runs one when it has no incumbent; worker 1 also runs one with probability 0.12 per iteration.
  - The full MIP is solved with cutoff z ≤ best − 10⁻⁴, a time limit of 150 s, and an interrupt 3 s after the first improving incumbent.
  - The incumbents are separated: violated subtour cuts are added; connected pairs are reported.
  - Ships with a connected path inside an otherwise disconnected incumbent are queued for repair.
  - If a ship has no connected path, its loop-free main trail is used as a fallback.
- **Exact repair.** For up to the 3 lowest-z queued paths (tabu by path): fix one ship's path, solve the MIP for the other ship to optimality.
  - Time limit 60 s; cutoff best − 10⁻⁴, or ub₀ + 3.0 if no incumbent exists.
  - Produced evaluations #3–#4 [V FL].
- **Exact large-neighbourhood search (LNS).** One of three neighbourhood types is chosen uniformly:
  - random arcs;
  - random segments of 5–29 consecutive arcs;
  - a cluster grown by breadth-first search around a random node (≤ 4 path neighbours + 1 other neighbour per step).

  The chosen columns are freed and all others fixed to 1. The sub-MIP is solved to optimality: time limit 25 s; cutoff current − 10⁻⁴ (with probability 0.15, current + 0.02 − 10⁻⁴). The number freed starts at 380 and adapts: × 0.93 if the solve took > 18 s, × 1.06 if < 8 s, kept within [30, 0.96·|path columns|].
- **Exact polishing** (`polish` with `ShipSolver`). Applied once to every new current pair:
  - Step 1: maximise one ship's mean gain subject to its variance ≤ Z = best − step, with the other ship's nodes banned.
  - Step 2: minimise the other ship's variance subject to the remaining mean requirement.
  - The ship order is random. Step size starts at 0.04 and is divided by 3 after an unsuccessful attempt; polishing stops below 0.002.
  - Each single-ship MIP: time limit 30 s, absolute gap 10⁻⁵, up to 30 cut rounds.
  - Every feasible candidate pair is reported, including worse ones. Produced evaluations #5–#28 [V FL].
- **Cooperation.** Every 10 iterations (or while no incumbent exists), a worker writes its best pair and new cuts to `results/tmp/w<id>.pkl`, reads the other worker's cuts, and adopts the other's best if it is lower by more than 0.02 [V code].

### 2.5 Completion, official evaluation and logging

- Every connected pair a worker reports is sent to the main process.
- The main process skips pairs already seen (deduplication key: the two paths).
- It routes ships 1–10 with `fill_others` into a common window of width 1 centred on the midpoint of the two critical arrivals:
  - safety margin ("pad") 0.5 mean units;
  - routing order 1, 10, 2, 9, 3, 8, 4, 7, 5, 6;
  - old routes are reused when they remain valid; otherwise DP with λ ∈ {0.5, 0.65}, hop horizon ≤ 360, edge cost filter < 1.0;
  - all twelve paths are node-disjoint apart from node 105.
- Each completed 12-ship solution is scored with the unmodified `udp.fitness` and appended to `evaluations.csv`. The row holds the evaluation number, elapsed seconds since solver start, stage, score, feasibility, constraint values, best-so-far, hops per ship and all 12 paths [V code, FE].

### 2.6 Constraint handling

| Constraint | Handling |
|---|---|
| Origin node | By construction: start columns and DP starts only at the ship's origin nodes. |
| Valid path | By construction: only database edges are used; integer arc sets are turned into paths by Euler trails (`trails`), and a pair is reported only if both arc sets are connected. |
| Arrival window | Ships 0/11: linear time-shift row in float64 on float32-cast data. Ships 1–10: DP into the common window with a 0.5·10⁻³ margin. Feasibility is finally decided by the official evaluator; in the final run all 28 evaluations were feasible [V FE]. **There is no explicit float32 safety margin for the 0/11 pair.** The best solution's window value is −1.55·10⁻⁶ [V `summary.json`]. |
| Jump limit | Hop rows ≤ 500 (ships 0/11); DP horizon ≤ 360 (others). The longest path in the final solution has 339 nodes [V `summary.json`]. |
| Revisit penalty | Ships 0/11: second-visit columns and capacity rows in the MIP; exact time-ordered cost via `pair_cost`. Others: kept disjoint from everything. Official scoring applies the exact rule. |

### 2.7 Parameter settings (final run)

| Parameter | Value | Source |
|---|---|---|
| Command line | `python wormhole_solver.py --out results --time 3600 --cut-pool subtour_cut_pool_from_development.pkl` | TL, `results_stdout.log` |
| `--gap` (arc filter) | 1.0 (default) | code |
| `--seed` | 1 (default); worker RNG seed 1000·seed + worker id; HiGHS `random_seed` drawn from it | code |
| Initial cutoff | LB + 1.5·gap | code |
| Joint burst | 150 s, interrupt 3 s after an incumbent; probability 0.12 per iteration (worker 1) | code |
| Repair | ≤ 3 paths, 60 s each | code |
| LNS | 25 s; freed size 380 initially, ×0.93 / ×1.06, bounds [30, 0.96·n]; cutoff relaxation +0.02 with probability 0.15 | code |
| Polishing | step 0.04 → ÷3 → stop < 0.002; single-ship solves 30 s, abs gap 10⁻⁵, ≤ 30 cut rounds | code |
| MIP gaps | worker MIP rel 0, abs 10⁻⁴ | code |
| Threads | 1 per worker, 2 workers | code |
| Sharing | every 10 iterations; adopt if better by > 0.02 | code |
| DP | λ ∈ {0.6, 0.7} (critical), {0.5, 0.65} (others); H ≤ 360; cmax 1.0; pad 0.5 | code |

All parameter values were chosen during development on this same instance (§7).

### 2.8 Stopping criteria

- Hard wall-clock deadline: solver start + `--time` = 3,600 s.
- HiGHS time limits are capped at the remaining time.
- Workers leave their loop at the deadline.
- The main process ends when both workers report done, or 60 s after the deadline (120 s queue timeout).
- It then re-scores the best chromosome, writes `best_solution.json` and `summary.json`, and stops [V code; FL final line at 3,600.08 s].
- There is no convergence-based stopping rule.

### 2.9 What the final run did [V FL, FE]

- Evaluations #1–#2: DP baseline (286.0168, 285.3539) at 34–59 s.
- 61–104 s: LP rounds, root cuts, LB, filter.
- #3 274.8409 (324.5 s) and #4 273.9874 (414.7 s): exact repair.
- #5–#28: exact polishing. #9 273.334821 at 617.3 s; #16 **273.3218664798187** at 954.7 s; last evaluation #28 at 1,804.1 s.
- From 1,804 s to 3,600 s, LNS iterations (up to iteration 180 in worker 0, 70 in worker 1) and joint bursts found no new pair below their cutoffs, so nothing further was evaluated.
- Worker 0 polished 273.98739 → 273.32187 in 680 s; worker 1 polished 274.84093 → 273.32187 in 1,422 s.
- **Which worker produced evaluation #16 is unavailable [U]**: the stage tag carries no worker id.
- The 28 rows are 28 distinct (ship 0, ship 11) pairs [V, read-only comparison]. Evaluation #9's pair is identical to the development LNS incumbent stored in `/tmp/lns/b1.pkl` and `b2.pkl` [V, read-only comparison].

---

## 3. Principal difficulties and the changes made in response

| Difficulty | Observable symptom | Response |
|---|---|---|
| No network access to api.optimize.esa.int from the workspace | Shell download refused with HTTP 403 by the egress proxy [V Tr]. The built-in-browser download produced no file in the user's Downloads folder; a later search for the user's download found nothing on the linked Mac [V Tr]. | The user attached the 7 member arrays. Sizes and CRC32 of each member matched the zip central directory read from the server [V Tr]. `build_db.py` rebuilt `database.npz` (byte content differs from the server archive; §7). |
| Slow LP convergence | `lp1.py`: 301.83 after 111 s, still far from converged [V Tr]. | Bellman–Ford re-optimisation of potentials of nodes without flow ("smoothed pricing") gave convergence in ≈13 s [V Tr]. |
| Integer solutions with disconnected loops (subtours) | `mip1.py` and dev2 MIP solutions not connected; dev2 evaluations #4–#20 infeasible [V Tr, CSV]. | Lazy max-flow cuts in restart rounds; all 2- and 3-cycles cut up front; repair of half-connected incumbents; fallback main trail; development cut pool. |
| HiGHS discards its search tree at every cut round | Each round 90–200 s; few cuts per round [V Tr]. | SCIP branch-and-cut with a Python separator was tested and rejected (§4). Kept HiGHS with interrupt-and-restart bursts plus exact repair, LNS and polishing. |
| Completion of ships 1–10 violated the window | dev1 evaluation #1: window +2.40·10⁻³ [V `run/dev1`]. | `fill_others` changed to a common window centred on the two critical arrivals [V Tr]. |
| HiGHS improving-solution callback missed solutions found in presolve | LNS sub-MIPs returned "Optimal" but improvements were lost [V Tr]. | Also read the final solution when `primal_solution_status == 2`. Applied to `lns.py`, `ils2.py`, `bnb.py` and the final solver. The first fixed LNS run then found 273.334821 [V Tr]. Results of earlier development runs that relied only on the callback may have missed solutions [I]. |
| HiGHS `time_limit` semantics misread | `/tmp/tl.py`: the limit applies per `run()`, while `getRunTime()` is cumulative, so the code's "cumulative" limits grew over time [V Tr]. | Changed to per-run limits in development scripts. Earlier development runs therefore had effectively growing time limits [V Tr]. |
| Restart loop bug in `joint.py` | ≈220 empty restarts within ≈90 s [V Tr]. | Interrupt flag reset on every callback. |
| HiGHS thread pool inherited across `fork` | Smoke test 1: worker solves returned "Not Set" instantly, ≈90,000 iterations per worker, no search [V Tr]. | `highspy.Highs.resetGlobalScheduler(True)` at worker start; a warning is logged if HiGHS returns an error status. |
| Final solver found no connected pair early on | Attempts 1–3: no incumbent or repair success in 402–564 s [V aborted-attempt `run.log`s]. | Attempt 2: fallback repair. Attempt 3: development cut pool. Attempt 4: filter gap 0.8 → 1.0 and initial cutoff LB + gap → LB + 1.5·gap, which gave the first connected pairs (274.84, 273.99). Attempt 5: exact polishing, which produced all later improvements [V]. |
| Unreliable proof machinery | `dec4.py` reported "PROVEN" with excess −278.0 (LP filter without objective costs); solver statuses gave invalid bounds (assertion failures in dec4/dec5/dec7) [V Tr]. | Bug fixed; safety assertions added; the proof attempt was abandoned without a result. |
| Session worker restart | Processes partly lost (dec7 workers defunct) [V Tr]. | State recovered from files; work continued with the final solver. |

---

## 4. Abandoned or replaced approaches, with recorded evidence

All pair costs below are surrogate values from `pair_cost`, not official evaluations, unless stated otherwise [V code: none of these scripts calls the evaluator].

| Approach (script) | Recorded performance | Fate |
|---|---|---|
| Plain column generation, no smoothing (`lp1.py`) | 301.83 after 111 s; 263.33 after ≈98 s, unconverged [V Tr] | Replaced by smoothed pricing (kept in final). |
| Reduced MIP without lazy cuts (`mip1.py`) | 272.8945 with disconnected arc set [V Tr] | Replaced by MIP + lazy cuts. |
| Pipeline v1 MIP rounds (`run/wormhole_solver_v1.py`, dev2) | Only partial solutions; best feasible 285.3539 (DP) [V CSV] | Replaced. |
| SCIP branch-and-cut, Python separator (`scip_test.py`) | 90 s: primal 278.6075, dual 272.7141, 368 nodes; 72 s of the 90 s spent in separation [V Tr] | Abandoned (Python separation too slow) [I]. |
| HiGHS restart loop with cycle cuts (`mipdev.py`) | Rounds of 93–202 s; incumbents 273.08–273.34 with subtours; connected 274.0238 and 273.5013 [V Tr] | Superseded by cooperating processes and repair. |
| Perturbed Lagrangian diving (`harvest.py`) | 3 connected pairs in ≈50 s [V Tr] | Abandoned (slow). |
| Alternating single-ship exact solves (`alt.py`) | e.g. 273.5013 → 273.4049 [V Tr] | Idea kept as exact repair and polishing. |
| Iterated local search with priced node stealing (`ils.py`, `ils2.py`) | Best 273.3862 [V Tr; `/tmp/alt/best1.pkl`] | Abandoned; its polishing step was later adopted. |
| Lagrangian decomposition, subgradient (`dec.py`) | Excess 0.6867 after one iteration at Z = 273.335 [V Tr] | Replaced by the bundle method. |
| Branch-and-bound on node ownership (`bnb.py`) | Root excess 0.766 → 0.605 in 3 iterations, ≈19 s per sub-solve; repair found 273.380461 [V Tr; `/tmp/alt/bbest.pkl`] | Abandoned (slow). |
| Construct–merge–solve (`cmsa.py`) | 2 iterations in ≈215 s; no improvement on 273.3805 [V Tr] | Abandoned. |
| Cooperating joint MIP processes (`joint.py`) | 273.377432 at 888 s [V Tr; `/tmp/joint/ub2.pkl`] | Kept in modified form as joint bursts. |
| Enumeration and meet-in-the-middle (`enum1.py`, `mim.py`) | e.g. 127,012 / 10,488 paths within excess 0.05; no disjoint pair below 273.38 among 157k × 150k listed paths [V Tr] | Abandoned. |
| Ownership-fixed LP and gap analysis (`pat.py`, `gap1.py`) | LP 272.95 for the 273.3805 ownership pattern; ship 0 single-ship LP 272.52 against its path at 273.15 [V Tr] | Diagnostic only. |
| Polishing an incumbent (`pol.py`) | No improvement on 273.38046 in 230 s [V Tr] | The same idea later succeeded in the final run (§2.9). |
| Exact LNS (`lns.py`) | 273.334821 after the callback fix [V Tr; `/tmp/lns/b1.pkl`] | Kept in final. |
| Arc probing (`probe.py`) | 3 of 538 incumbent arcs removable in 418 s [V Tr] | Abandoned; path filter kept. |
| Reference producer + LNS reference mode (`joint2.py`) | No improvement in the observed minutes [V Tr] | Abandoned. |
| Bundle-method decomposition bound (`dec2.py`, `dec3`) | Best excess 0.2908 at Z = 273.3347 [V `dec3.out`] | Continued as dec4. |
| Union-of-paths exact MIP (`merge2.py`) | Infeasible for z ≤ 273.3347 on 2,027 columns (74.4 s) [V `merge.out`] | Evidence only; proves nothing outside that column subset. |
| Proof attempt (`dec4.py`–`dec7`, `jproof.py`) | Excess 0.2033 at best (> 0, no proof); `jproof` without result after > 1,450 s [V] | Abandoned. |
| Final-solver attempts 1–4 | Best official scores 285.3539, 285.3539, 285.3539, 273.9874 [V CSVs] | Replaced by attempt 5. |

---

## 5. Generated files

### 5.1 Delivered (package `wormhole_solver_package.zip`, 36 entries, and separate copies)

| File | Purpose |
|---|---|
| `wormhole_solver.py` | Final solver (code of the final run). |
| `official/udp_wormhole.py` | Official evaluator as obtained (sha256 2fbe1dd5…d098); also includes a `__pycache__/*.pyc` byproduct. |
| `subtour_cut_pool_from_development.pkl` | 1,210 subtour cuts collected from development runs (`/tmp/alt/bcuts.pkl`, `/tmp/alt/cuts1.pkl`, `/tmp/dec/cuts0.pkl`, `cutsm.pkl`, `cutsp1.pkl`, `cuts4.pkl`); loaded by the final run. |
| `requirements.txt` | Package versions used. |
| `verify_solution.py` | Re-scores a submission JSON with the official evaluator. |
| `plot_progress.py` | Draws `progress.png` from a CSV log. |
| `collect_logs.py` | Builds `all_evaluations.csv`. |
| `results/evaluations.csv` (also delivered as `final_run_evaluations.csv`) | All 28 official evaluations of the final run. |
| `results/best_solution.json`, `results/best_chromosome.npy` | Best solution in submission format and as an array. |
| `results/summary.json` | Final score, constraints, per-ship cost, arrival times, hops. |
| `results/run.log` | Final-run log. |
| `results/progress.png` | Score versus time (regenerated after the run with the x-axis extended to 3,600 s). |
| `all_evaluations.csv` | 61 official evaluations from 8 runs (dev1, dev2, smoke test 2, attempts 1–4, final), with a `run` column. |
| `results_aborted_attempt1…4/` | `run.log`, `evaluations.csv`, `best_chromosome.npy` of the aborted attempts. |
| `development_scripts.zip` | The 25 scripts in `run/`, including `wormhole_solver_v1.py`. |
| `README.md` | Method and results description (see §8 for statements needing correction). |

### 5.2 Only in the workspace (not delivered)

- `timeline.log`: the source of all timing figures.
- `final/results/root.pkl` (root duals, filtered columns, cuts).
- `final/results_stdout.log`.
- `final/smoke/` (smoke test 2).
- `run/dev1`, `run/dev2`, `run/devroot` (including `highs.log`).
- `run/*.out` development logs (several overwritten by later runs).
- Early scripts and outputs in `/home/claude/wtn/`: `analyze1.py`, `build_db.py`, `lp1.py`, `model.py`, `root.py`, `mip1.py`, `root1.log`, `rootcut1.pkl`, `root_dual*.npz`.
- `/tmp/{alt,dec,lns,joint,mipdev,harv}/` state files (development incumbents, cuts, decomposition state).
- `/tmp/{dbg,cnt,an,tl}.py`.
- The rebuilt `data/spoc2/wormholes/database.npz`.

The workspace is reachable for up to 30 days; retention of `/tmp` is not guaranteed [I].

### 5.3 What is needed

- **To verify the final solution:** `results/best_solution.json` (or `best_chromosome.npy`), `official/udp_wormhole.py`, ESA's `database.npz` (not in the package; obtain from the official URL into `data/spoc2/wormholes/`), the evaluator dependencies, and optionally `verify_solution.py`.
- **To re-run the final algorithm:** `wormhole_solver.py`, `official/udp_wormhole.py`, `subtour_cut_pool_from_development.pkl`, `database.npz`, the `requirements.txt` environment, ≥ 2 CPU cores, and the command line in §2.7. Re-running is not guaranteed to reproduce 273.3218664798187 (§7).
- **Not needed for either:** development scripts, aborted-attempt directories, `all_evaluations.csv`, plotting and log tools. These document the history.

---

## 6. Completeness of the evaluation logs

| Category of evaluation | Count | In a CSV log? |
|---|---|---|
| Official `udp.fitness` on complete 12-ship solutions, via the solvers' evaluator, in retained run directories | 61: dev1 1, dev2 20, smoke test 2: 2, attempts 1–4: 2/2/2/4, final 28 [V] | Yes: per-run `evaluations.csv` and `all_evaluations.csv` |
| Same, in smoke test 1 | 2 [V Tr] | No: its directory was deleted by `rm -rf smoke` at the start of smoke test 2 |
| Re-scoring of the best chromosome at the end of each completed run (`main`) | 3: smoke 1, smoke 2, final | No: only in the `FINAL` log line |
| `verify_solution.py` re-scoring | 1 | No: output only in Tr |
| Evaluator internals (`_compute_arrival_gaps`, `_accumulate_variances`) on dev1's evaluation #1 (`/tmp/dbg.py`) and for `summary.json` | 1 + 3 | No |
| Two-ship surrogate objective (`pair_cost`) in all development searches and inside the final-run workers | Not recorded [U] | No |
| LP/MIP objective computations inside HiGHS/SCIP | Not recorded | No (partly in solver logs) |

**Assessment [I, based on the counts above]:** the logs hold **some other subset**, not all evaluations and not only the final algorithm's.

- **Final run.** `results/evaluations.csv` contains every official evaluation the final algorithm made during its run (28), except the end-of-run re-scoring of the already logged best solution.
  - Candidate pairs that workers judged with the surrogate and did not report (disconnected, above the cutoff, or failing the window condition) are not logged.
  - By design, a pair reported again is not re-evaluated, so each row is a distinct pair.
- **Whole project.** `all_evaluations.csv` contains 61 of the 63 official complete-solution evaluations, the missing two being smoke test 1. It contains none of the surrogate evaluations, which carried most of the search during development, including the development discovery of 273.334821.
- **Time column.** `elapsed_s` counts from the start of each run, not from the start of the experiment.

---

## 7. Limitations affecting reproducibility

1. **Data provenance.** The database was rebuilt from arrays attached by the user. The match with ESA's archive was checked by per-member size and CRC32 against the server's zip directory [V], not by a cryptographic hash. The rebuilt archive (sha256 ffb6c278…) differs bytewise from the server's (sha256 e256666a…) because it was recompressed [V]. The package does not include the database.
2. **Evaluator provenance.** The evaluator text was extracted from a Firecrawl `rawHtml` response. Its length (28,300 characters) matched the text the browser rendered from the official URL [V]; no byte-level hash comparison with the server was made [U]. ESA's example chromosome was **not** scored with `fitness()`; only the six short example paths were checked for valid edges [V Tr].
3. **Numerical environment.**
   - The experiment used NumPy 2.5.3 and Python 3.13; the evaluator states Python 3.10.8 and NumPy ≥ 1.24.2.
   - NumPy 2 changed scalar type promotion, which could change float32/float64 results at the last digits [I].
   - The best solution's window value is only −1.55·10⁻⁶ [V], so a different evaluation environment could in principle change feasibility [U].
   - The leader's published score equals, to all 16 digits, the local official score of the identical development pair (final evaluation #9). This is consistent with the platform using the same arithmetic but does not prove it [I].
4. **Non-determinism.**
   - Control flow depends on wall-clock time (time limits, interrupts, deadline), two asynchronous processes and file-based sharing; fixed seeds do not make a run repeatable.
   - Attempt 4 and the final run produced the same first four 12-ship solutions at similar times (#3 at 318.3 s vs 324.5 s, #4 at 408.7 s vs 414.7 s) [V, read-only comparison]. This indicates approximate repeatability on the same machine up to the point where the code differed.
   - The final configuration was run once; run-to-run variance is unknown [U].
5. **Not a from-scratch run.** The final run loaded 1,210 cuts generated by development runs on the same instance. Those runs were interactive, partly affected by the time-limit and callback bugs, and their exact code states and outputs were not preserved, so the cut pool cannot be regenerated exactly. The effect of the pool alone was not isolated (§8, item 4).
6. **Tuning on the test instance.** All parameters and design choices were made after observing behaviour on this single instance; there is no held-out instance and no repeated-run statistics.
7. **Code versions.**
   - Preserved: the final solver, `wormhole_solver_v1.py` (= dev2 code), and the last state of each development script.
   - Not preserved: the code of dev1 and of final-run attempts 1–4. It is reconstructable only from edit commands in Tr.
   - Several development scripts were edited between runs.
8. **Overwritten or deleted outputs.** `run/lns1.out`, `lns2.out`, `joint1.out`, `joint2.out` and others were overwritten by later runs, including the LNS run that found 273.334821 (its output survives only in Tr). `final/smoke` from smoke test 1 was deleted.
9. **Post-run changes.** After the final run ended:
   - `results/tmp/` (worker share files `w0.pkl`, `w1.pkl`) was deleted before packaging;
   - `progress.png` was regenerated with an extended axis;
   - `README.md` was edited;
   - `all_evaluations.csv` was created.

   `evaluations.csv`, `run.log`, `best_solution.json`, `best_chromosome.npy` and `summary.json` were not changed [V mtimes]. The delivered `progress.png` differs bytewise from the workspace copy (sha256 3ae9e18a… vs c1cbb090…) although the two images look identical; the cause is unknown [U].
10. **Hardware dependence.** Results depend on 2 cores at ≈2.3 GHz within a 3,600 s budget. During the final run a suspended development process (`jproof.py`, stopped with SIGSTOP) still held ≈1.9 GB of memory. No other active computation was observed at the last process check before the run, but the machine was not monitored throughout [U].
11. **Timing records.** Phase boundaries are manually written markers. Development activities were interleaved and include idle waiting between tool calls.
12. **Ranking.** No submission was made. The ranking (1st, 0.01295 below 273.3348211950215) is an estimate from leaderboard data read on 20 December 2026 [V Tr]; platform re-evaluation and acceptance are untested [U].

---

## 8. Statements in earlier deliverables that this review could not confirm or found inaccurate

1. **"Certified lower bound for the complete problem" (README §3–§4, the earlier chat reply, and the run log's wording).**
   - The bound 272.53623 is numerically certified for the two-ship model as implemented [V FL].
   - That model, however, excludes visits beyond the second and the pattern "ship 11 first, ship 0 second" at a shared node (row W0), and ignores time ordering in assigning the 10× penalty [V code].
   - The README's sentence "Every feasible solution of the real problem maps onto this model at the same or higher cost" was therefore **not established**. The bound, and the stated maximum optimality gap of 0.29 %, hold for the full problem only under the unverified assumption that an optimal solution uses none of the excluded patterns [I].
2. **"Four earlier full attempts" (README §3).** These were aborted partial runs of 402–1,080 s [V aborted logs, TL].
3. **"LNS neighbourhoods freeing up to 96 % of the arcs" (README §4).** 96 % is the code's upper limit. The transcript shows up to 584 of about 661 path columns (≈88 %) freed in logged iterations of the run that found 273.334821. Larger neighbourhoods in unlogged iterations are possible but unrecorded [U].
4. **"Without them [the cut pool] the joint MIP needed far longer" (README disclosure).** Evidence is limited [I]:
   - attempts 1–2 (no pool) found no connected pair in ≤ 564 s;
   - attempt 3 (with pool) also found none in 402 s;
   - connected pairs first appeared in attempt 4, which also changed the filter gap and the initial cutoff.
5. **Evaluator check on ESA's example.** An earlier progress message said the evaluator would be run on ESA's example; it was not (limitation 2).
6. **"Their checksums match ESA's server copy exactly" (earlier chat reply).** The match is per-member CRC32 of the uncompressed arrays, not a hash of the archive (limitation 1).
7. **"An independent competitor reached exactly the same value."** The value is identical [V]. Whether the leader's solution is the same pair is unknown [U].

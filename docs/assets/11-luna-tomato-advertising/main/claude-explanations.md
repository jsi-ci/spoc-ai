# Retrospective report: optimization experiment on ESA SpOC 4 "Luna Tomato Advertising" (tie-breaker)

Report date: 21 December 2026. No optimization, objective evaluation or algorithm change was made for this report. Existing files were only read.

## 0. Scope, evidence labels and main facts

**Labels**

- **[file]**: verified in a saved file or in the code.
- **[chat]**: verified only in execution output shown in the conversation; not saved in a file, or no longer on disk.
- **[interpretation]**: a retrospective explanation, not a recorded fact.
- **[unavailable]**: not recorded or not recoverable.

**Clock.** "s" means `elapsed_s` in `evaluations.csv`. Zero is 12:30:26 CET, 4.1 min after the task started at 12:26:20 [file: `OPT0.txt`, `T0.txt`].

**Terms.** A *fleet* is a complete candidate solution. *K* is its number of spacecraft. A *column* is one distinct (orbit, phase) choice. *Mismatches* are wrong samples out of 2,710; a fleet is feasible at 135 or fewer. *Reduced cost* is a column's price in the linear program (LP); low values mark promising columns.

**Main facts**

- Best result: score 28, MSE 0.0498155, 135 mismatches [file: `best_solution.json`]. It has 118 missed "on" samples and 17 false "on" samples, using 1 DRO and 27 Lyapunov spacecraft [chat].
- No feasible fleet with 27 spacecraft was found. The lowest recorded value at K = 27 is 163 mismatches [file: `evaluations.csv`, run `q1`].
- In the whole log, exactly two rows are feasible at K = 28: one from a prototype and one from the delivered program [file].
- The code was written, and decisions taken, by the AI assistant Claude (Claude Opus 5.5) in one interactive session. Reasons for decisions are known only from the assistant's messages; anything beyond them is interpretation.

## 1. Chronological summary

| # | Time | Approach | Code | Recorded outcome |
|---|---|---|---|---|
| 1 | 12:26–12:30 | Read official materials; list all distinct columns | `enum.cpp` | 12,302,407 distinct columns [chat] |
| 2 | 2–102 s | Iterated local search with exact best replacement | `lns.cpp` | 160 at K=28; 177 at K=27 [file] |
| 3 | 177–305 s | Simulated annealing with Gibbs moves, 357,172 columns | `gibbs.cpp` | 182 and 174 at K=27 [file] |
| 4 | about 12:35–12:37 | LP relaxation by column generation | `lp.py`, `rc.py` | Bounds for K=24 to 29: 209.2, 179.9, 152.1, 125.7, 101.0, 78.7 [chat] |
| 5 | 403–489 s | Annealing on columns filtered by reduced cost | `gibbsf.cpp` | 148 and 149 at K=28 [file] |
| 6 | 496–1,160 s | Longer, colder annealing | `gibbsf.cpp` | 142, 139, 138 at K=28; 163 at K=27 [file] |
| 7 | 987–2,062 s | Parallel tempering | `pt.cpp` | 139, 136, 138, 138 at K=28; 164 at K=27 [file] |
| 8 | 2,086–2,089 s | Tempering started from the 136 fleet, wider pool | `pt.cpp`, run `p6` | **135 at K=28: first feasible 28** [file] |
| 9 | 2,150–2,648 s | Tempering at K=27; triple cuts on the LP | `pt.cpp`, `cuts.py` | 164 and 167 [file]; bound raised from 125.7 to 128.2 [chat] |
| 10 | 2,649–2,889 s | Pool extended with columns that share false samples | `pool.cpp`, `pt2.cpp` | 163 and 164 at K=27 [file] |
| 11 | about 13:19–13:29 | LP bound per combination of dense orbits | `skel.py` | Hit its time limit; partial results only [chat] |
| 12 | 13:33–13:38 | Exact branch-and-cut-and-price, K=27, limit 135 | `bnb.py` | Tree closed, 18 nodes, 296 s [file: `b27.log`] |
| 13 | 3,897–4,615 s | Tempering with dense orbits forced in, K=27 | `pt3.cpp` | Best 167 [file] |
| 14 | 13:40–14:30 | Exact search, K=27, limit 140 | `bnb.py` | Not finished: 5 nodes open at the time limit [file: `b27u140.log`] |
| 15 | 4,577–4,592 s | Short test of the first Python version | `luna_opt.py` | Feasible at 31, 30 and 29 [file] |
| 16 | about 13:47–14:00 | Checks of the exact search against HiGHS | `mkpool.py`, `bnb.py` | See section 7 |
| 17 | 5,398–5,790 s | First full Python run | `luna_opt.py` (earlier version) | Feasible to 29; 139 at K=28; stopped [file] |
| 18 | 14:07–14:10 | Python kernel rewritten for speed | `luna_opt.py` | 31,927 to 118,843 moves/s [chat] |
| 19 | 14:11–14:33 | **Final from-scratch run** | `luna_opt.py` (delivered) | **Feasible 28 after 1,321.2 s of the run** [file] |
| 20 | 7,236–7,436 s | Pools priced with orbit 165 fixed, K=28 | `skpool.py`, `pt3.cpp` | 144, 140, 140, 144 [file] |
| 21 | 7,464–7,674 s | Same idea at K=27 | `skpool.py`, `pt3.cpp` | 167, 169, 170 [file] |
| 22 | 14:38–14:44 | Exact search, K=27, limit 135.5 | `bnb.py` | Tree closed, 18 nodes, 362 s [file: `cert27.log`] |
| 23 | to 15:02 | Official rescoring of logged fleets; packaging | `merge.py`, `finalize.py` | 54,705 rows [file] |

Some stages overlapped because two CPU cores were used in parallel. Appendix A lists the settings of every logged prototype run.

## 2. Final optimization algorithm

Source: `luna_opt.py`, SHA-256 `f1d78c34…dc618f`. Everything in this section is [file] unless labelled.

**Command used** [chat]: `python3 deliver/luna_opt.py --official official --out run_final --time 2700 --workers 2 --seed 1 --k-min 28`

### 2.1 Representation

- Each spacecraft covers a set of 10-sample boxes on a 2,710-sample grid. Its signal changes only when a box edge crosses a sample, so phase is reduced to the midpoints of the intervals between such crossings.
- Intervals narrower than 4e-6 rad are skipped. Columns with a stand-alone net gain below 10 samples are dropped. This left 3,158,509 columns.
- If the two occultation trains of one spacecraft overlap, their union is counted.

### 2.2 LP relaxation and column pools

- For each K, a covering LP minimizes missed "on" samples plus false "on" samples charged per spacecraft, with at most K spacecraft. HiGHS solves it by column generation (pricing tolerance 0.01).
- Columns with reduced cost up to 2.0 form the *tight* pool; up to 4.0, the *wide* pool.

| K | LP bound (mismatches) | Tight pool | Wide pool | First feasible (run time) |
|---|---|---|---|---|
| 32 | 27.99 | 25,075 | 155,125 | 40.4 s |
| 31 | 42.31 | 18,841 | 99,168 | 50.1 s |
| 30 | 59.33 | 15,758 | 65,104 | 59.5 s |
| 29 | 78.80 | 13,601 | 48,922 | 73.6 s |
| 28 | 101.01 | 12,134 | 37,613 | 1,321.2 s |

### 2.3 Initialization

- *Fresh* segment: each of 8 replicas is built greedily from an empty fleet, always adding a column with the highest current gain; ties are broken at random.
- *Polish* segment: all 8 replicas start from the best fleet of that worker's preceding fresh segment.
- No solution from earlier runs is loaded.

### 2.4 Search operators

- **Move:** remove one randomly chosen spacecraft and draw a replacement from the entire pool. Two slice-sampling draws are made: a threshold is set at the current gain plus T·ln(u), and a column at or above it is chosen uniformly. By design this targets the Boltzmann distribution exp(gain/T).
- Marginal gains of all pool columns and the exact mismatch count are updated incrementally after every change.
- **Replica exchange:** after each sweep (4K moves per replica), neighbouring temperatures may swap by the Metropolis rule, on alternating pairs.
- There is no crossover, and no fleets are exchanged between workers. The shared "best so far" value is only printed.

| Setting | Fresh | Polish |
|---|---|---|
| Pool | tight | wide |
| Duration | 200 s | 50 s |
| Temperatures (8, geometric) | 0.35 to 1.05 | 0.33 to 0.85 |

Other settings: 60 sweeps between scored candidates; K starts at 32; 2 workers. Worker seeds are 1000·seed + 50·K + worker index, i.e. 2400 and 2401 at K = 28.

### 2.5 Local search

After every 60 sweeps, one of the four coldest replicas is copied and quenched at zero temperature. A random spacecraft is removed and replaced by one of the best available columns, with ties accepted. The quench ends when a batch of 2K moves brings no improvement.

### 2.6 Constraint handling

- **MSE limit:** K is fixed and mismatches are minimized until the official MSE is at most 0.05. No penalty term is used.
- **At most 5 spacecraft per orbit:** a draw from a full orbit is rejected.
- **Bounds:** phases lie strictly inside (0, 2π) by construction. Bounds and the per-orbit limit are also asserted before each official evaluation.

### 2.7 Scoring and stopping

- Scored fleets (each new best of a segment, and each quenched replica) are evaluated with ESA's `fitness` and logged.
- For a given K, all workers stop once any fleet meets the official limit. K is then reduced by one.
- The program ends at `--k-min`, when the time budget is used up, or when no feasible fleet is found for some K. The final run ended because K = 28 was solved and `--k-min` was 28; it did not try 27.

### 2.8 How the final solution arose

At K = 28, worker 1 found it in its fifth polish segment (`polish5`), as evaluation 2,914 of 2,916 in `final_run_evaluations.csv` and row 52,029 of `evaluations.csv`. The preceding fresh segment had reached 141.

## 3. Principal difficulties and observable responses

| Difficulty | Evidence | Response |
|---|---|---|
| The workspace could not reach ESA's site | HTTP 403 from the proxy [chat] | Page read in a browser; evaluator and data taken from ESA's GitHub repository, with SHA-256 hashes matching the live site [chat] |
| Slow moves with a large pool | About 2,900–6,300 moves/s on 357,172 columns [file: `ge1.txt`, `ge2.txt`] | Reduced-cost filtering; about 90,000–181,000 moves/s on pools of 11,800–22,800 columns [file: `he1.txt`, `he3.txt`–`he5.txt`, `eL28a.txt`] |
| Large spread between annealing runs | 163 to 185 at K=27 [file: `he5.txt`] | Change to parallel tempering |
| Stagnation at 136 to 139 for K=28 | Runs `p1`, `p2`, `p4`, `p5` [file] | Restart from the 136 fleet with a wider pool, which gave 135 [file: `p6`] |
| The filter ignored false samples shared by several spacecraft | Pairs up to 7.6 units better than priced [chat: `share2`] | Pool extended (`pool.cpp`, `pt2.cpp`); no clear gain |
| Good solutions all used the same dense orbit (165) | `ana2.py` output [chat] | LP ranking and forced-orbit runs; no improvement [file: `skel.txt`] |
| Exact search crashed and cut separation was slow | Error trace [chat] | Row data stored directly; separation moved to C (`sep.c`) |
| Exact search reported "none" at exactly the known optimum | Checks at 705, 408 and 565 [chat] | Traced to rounding ties: with the limit raised by 0.5, all three optima were found. The certificate was rerun at 135.5 |
| Official and internal mismatch counts disagreed | 156.91 against 158 [chat] | Cause: the evaluator's 1e-6-wide box edges. Intervals under 4e-6 rad are now skipped and the official MSE decides feasibility |
| First Python version was slow | 31,927 moves/s [chat] | Kernel rewritten twice; exact Boltzmann draws replaced by slice sampling |
| Worker processes survived the stop command | Process list and mixed console output [chat] | Stopped later by process ID; effects in sections 6 and 7 |
| Four test runs crashed | Segmentation faults [chat] | A file-name variable had been overwritten, so the pool files were never written; fixed and rerun |

## 4. Abandoned or replaced approaches

Best values are mismatches. **Comparisons between methods are indicative only**, because run length, pool, K, seed and machine load all differed.

| Approach | Evidence | Fate |
|---|---|---|
| Iterated local search | 160 (K=28), 177 (K=27), about 100 s each [file] | Replaced by Gibbs annealing |
| Annealing on an unfiltered pool | 182, 174 (K=27), about 30 s per restart [file] | Replaced by filtered pools |
| Annealing on filtered pools | Best 138 (K=28, 332 s restart), 163 (K=27) [file] | Replaced by tempering |
| Tempering with 16 replicas | 139 (K=28, 180 s) [file] | Replaced by 8 replicas and a colder range |
| Pools with shared-false-sample columns | 163, 164 (K=27), against 164, 164, 167 without them [file] | Not in the final program |
| Forced dense orbits | 167 to 199 (K=27, up to 60 s each) [file] | Not in the final program |
| Pools priced with orbit 165 fixed | 140 to 144 (K=28, 50 s each) [file] | Not adopted; tested while the final run was already under way |
| First Python kernels (exact Boltzmann draws) | 139 at K=28 before the run was stopped [file] | Replaced by slice sampling; source not kept |
| Exact search with limit 140 | 5 nodes open after 3,021 s; a resumed run was stopped by the assistant [file: `b27u140.log`, `b27r.log`] | Replaced by the 135.5 run |

[interpretation] The largest visible improvement came with reduced-cost filtering, but this was not tested in a controlled comparison.

## 5. Generated files

### 5.1 Delivered files

| File | Purpose | Needed to check the solution | Needed to rerun the search |
|---|---|---|---|
| `best_solution.json` | Final fleet, score and 4,674-value decision vector | **Yes** | No |
| `luna_opt.py` | Final optimizer | Only if `verify.py` is used | **Yes** |
| `luna_tomato_optimizer.zip` | Complete package (32 files) | Yes (contains the items below) | **Yes** |
| `README.md` | Description, results and timing | No | No |
| `evaluations.csv` | Merged log, 54,705 rows; not in the zip | No | No |

Inside the zip:

| Item | Purpose | Needed for |
|---|---|---|
| `official/` | ESA evaluator, three orbit databases, licence | Check and rerun |
| `verify.py` | Rescores a saved solution | Check (convenience) |
| `requirements.txt` | Minimum package versions | Check and rerun |
| `best_x.npy` | Decision vector as a NumPy array | Neither (duplicate) |
| `final_run_evaluations.csv` | Log of the final run, 2,916 rows | Neither (evidence) |
| `final_run.log` | Filtered console log of the final run | Neither (evidence) |
| `lower_bound/` (8 files) | Exact search for K = 27, with its log | Only the lower-bound claim |
| `prototype_cpp/` (11 files) | Prototype search and pool-building code, plus `merge.py` | Neither (history) |

### 5.2 Files left only in the temporary workspace

- **Raw prototype logs:** `logs/*.csv` (40 files), console outputs and `skel.txt`.
- **Python-run records:** `run_final/`, `r_test/`, `logs_aborted/final_attempt1.csv`, and the raw `run_final.log`.
- **Column pools:** binary files such as `f28_2.bin` and `pool27_a.bin`.
- **Exact-search logs:** `b27.log`, `b27u140.log`, `b27r.log`.
- **Scripts not in the zip:** `ana.py`, `ana2.py`, `bench.py`, `cuts.py`, `enum.cpp`, `finalize.py`, `look.py`, `loop.sh`, `mkpool.py`, `prof.py`, `share.cpp`, `share2.cpp`, `skrun.sh`, `testbnb.py` and `var.py`. `export.py` is in the zip in adapted form.

This workspace is temporary. **If these files matter for the publication, they should be archived now.**

## 6. Do the logs contain all objective evaluations?

**No. `evaluations.csv` is a subset: it holds neither all evaluations nor only those of the final algorithm.**

### 6.1 What it contains [file]

| Stage | Rows |
|---|---|
| C++ prototypes | 51,380 |
| Short test of `luna_opt.py` | 7 |
| First, stopped run of `luna_opt.py` | 402 |
| Final run | 2,916 |
| **Total** | **54,705** (54,687 distinct fleets) |

- Prototype rows are selected fleets: local-search results, periodic snapshots, new bests and quenched replicas.
- Prototypes did not call ESA's `fitness` while searching. Their `official_mse` and `official_score` were added afterwards by `merge.py`.
- The internal and official values differ in 1,121 rows, all from prototypes, where a phase lies on a box edge. The official columns should be used.

### 6.2 What it does not contain

- **Internal evaluations.** Every search move yields a complete fleet whose mismatch count is computed exactly. Console records imply at least 7.4 × 10⁸ such moves in the annealing and tempering prototypes. The final run made roughly 0.8 to 1.6 × 10⁸ more at K = 28 (derived from its row count and settings). Neither figure includes the local search or the first Python run.
- **Evaluations by a surviving worker.** After the first Python run was stopped, one worker kept calling `fitness`, but its results were never saved. It reported a best of 136 at K = 28 [chat]. The number of evaluations is [unavailable].
- **Two evaluations that triggered the consistency check** and ended their workers (156.91 and 154.04 mismatches) [chat].
- **Repeat scoring by the Python driver:** one extra call per solved K (5 in the final run, 4 in the first run, 3 in the short test).
- **Checks:** 5 calls on an arbitrary test vector, 2 on prototype solutions, 1 on the final solution, 3 on phase-shifted copies of it, and 2 through `verify.py` [chat].
- **Package test:** 13 scored fleets plus 4 repeat calls, kept only in a temporary folder.
- **Rescoring:** a first pass was interrupted after at least 2,227 rows and restarted. These were repeats of logged fleets.
- **Lost or dropped rows:** 4 truncated prototype rows were dropped by `merge.py`. Rows still in memory when runs were stopped may also be missing; their number is [unavailable].

### 6.3 Final run only

`final_run_evaluations.csv` contains every fleet the final run's workers scored officially: its 2,916 rows match the program's own count. It omits the 5 repeat calls and all internal move evaluations.

## 7. Limitations affecting reproducibility

**Search outcome**

1. **Few successes.** The delivered version reached 28 in the only full run made with it. The success rate and the distribution of run times are unknown.
2. **Timing-dependent results.** Segments end by wall-clock time and workers stop each other, so the same seed need not give the same result on another machine or under another load. Bitwise repeatability was not tested.
3. **Shared machine.** The final run overlapped with the exact search, prototype tests and, early on, the surviving worker. Its 1,321 s is therefore not a clean timing. The kernel speeds in section 1 were also measured with other jobs running.
4. **Tuning on the same instance.** Temperatures, pool sizes and durations were chosen from earlier runs on this single problem. The leaderboard's best score, 28, was known from the start.
5. **Manual step in the prototype result.** The first feasible 28 came from a restart chosen by the assistant, not from one automatic procedure.

**Solution precision**

6. **Phases need high precision.** Shifting all phases by 1e-6 rad left the MSE unchanged; a shift of 1e-5 rad gave 0.05056, which is infeasible [chat]. Published phases should keep the digits in `best_solution.json`.

**Software and records**

7. **Versions are not pinned.** `requirements.txt` gives minimum versions only. Installed: Python 3.13.18, NumPy 2.5.3, Numba 0.68.1, llvmlite 0.50.0, highspy 1.16.1, heyoka 7.15.0, SciPy 1.18.1, Matplotlib 3.11.2.
8. **Hardware.** Two Intel Xeon cores at 2.10 GHz with AVX-512, 15 GB memory, no GPU [chat]. The delivered Python code was not run on any other platform. The annealing and tempering prototypes need AVX-512.
9. **Missing versions.** The earlier versions of `luna_opt.py` and `bnb.py` were overwritten and are [unavailable] as files. Parts of them appear in the conversation.
10. **Prototype runs cannot be repeated from the zip alone.** Pool files, launch scripts and exact commands are missing from it; the commands are in the conversation and Appendix A.
11. **Approximate log times.** Start offsets of the three Python runs in the merged log were reconstructed from file times.
12. **Time breakdown.** The research, implementation and optimization minutes in the README assign overlapping periods to one main activity. The total and the timestamps are measured; the assignment is [interpretation].

**Lower-bound claim (no 27)**

13. **Not a complete proof.** The exact search charges false samples per spacecraft, so it does not exclude fleets that share them. It also omits phases on the box edges.
14. **Limited checking.** The exact search agreed with HiGHS on four small instances: the planted 28-spacecraft case and the 705, 408 and 565 cases. A 27-spacecraft instance ended at its time limit without a verdict. A 24-spacecraft instance was tested only at limits affected by rounding ties. `bnb.py` was edited after these checks (resume option added, unused code removed) and they were not repeated.

## 8. Corrections to the delivered README

The README was not changed. For publication, this report should take precedence on these points:

- Its list of unlogged evaluations is incomplete. It omits the surviving worker, the two failed checks, the driver's repeat calls and the verification calls.
- It calls `final_run.log` the console log. The file was filtered: error traces and a warning, including output from the surviving worker, were removed. The raw log is `run_final.log` in the workspace, but that worker's "136" line is no longer in it; it survives only in the conversation.

## Appendix A. Settings of all logged prototype runs

Settings come from the commands in the conversation [chat]; rows and best values from `evaluations.csv` [file]. "rc" is the reduced-cost limit of the pool. For `gibbs` and `gibbsf`, length is restarts × moves per restart.

| Run | Program | K | Pool (columns) | Temperature | Length | Seed | Rows | Best |
|---|---|---|---|---|---|---|---|---|
| `t28_1` | lns | 28 | gain ≥ 25 | acceptance 2.0 | 100 s | 1 | 2,946 | 160 |
| `t27_2` | lns | 27 | gain ≥ 25 | acceptance 2.0 | 100 s | 2 | 3,108 | 177 |
| `g1` | gibbs | 27 | gain ≥ 25 (357,172) | 3 to 0.7 | 4 × 10⁵ moves | 1 | 833 | 182 |
| `g2` | gibbs | 27 | gain ≥ 25 (357,172) | 2 to 0.7 | 3 × 2·10⁵ | 2 | 629 | 174 |
| `h1` | gibbsf | 28 | rc ≤ 3 (22,765) | 1.6 to 0.5 | 4 × 10⁶ | 1 | 810 | 148 |
| `h2` | gibbsf | 28 | rc ≤ 6 (84,448) | 1.6 to 0.5 | 3 × 10⁶ | 2 | 615 | 149 |
| `h3` | gibbsf | 28 | rc ≤ 3 (22,765) | 1.0 to 0.45 | 2 × 10⁷ | 11 | 404 | 142 |
| `h4` | gibbsf | 28 | rc ≤ 2 (11,828) | 1.0 to 0.45 | 3 × 10⁷ | 12 | 607 | 139 |
| `L28_a` | gibbsf | 28 | rc ≤ 2 (11,828) | 0.95 to 0.45 | 6·10⁷ per restart; stopped in the 2nd | 101 | 265 | 138 |
| `h5` | gibbsf | 27 | rc ≤ 2 (11,831) | 0.95 to 0.45 | 4 × 10⁷ | 12 | 808 | 163 |
| `p1` | pt, 16 replicas | 28 | rc ≤ 2 | 0.5–1.1 | 180 s | 1 | 1,057 | 139 |
| `p2` | pt, 8 replicas | 28 | rc ≤ 2 | 0.35–1.05 | 280 s | 2 | 2,827 | 136 |
| `p3` | pt, 8 | 27 | rc ≤ 2 | 0.35–1.05 | 280 s | 3 | 2,873 | 164 |
| `p4` | pt, 8 | 28 | rc ≤ 3 | 0.35–1.05 | 585 s | 4 | 4,256 | 138 |
| `p5` | pt, 8 | 28 | rc ≤ 2 | 0.35–1.0 | 585 s | 5 | 6,516 | 138 |
| `a28_1000` | pt, 8 | 28 | rc ≤ 2 | 0.35–1.0 | stopped early (200 s planned) | 1000 | 847 | 145 |
| `p6` | pt, 8, started from `p2` | 28 | rc ≤ 4 | 0.33–0.85 | 3 s (target reached) | 77 | 20 | **135** |
| `a27_2000` | pt, 8 | 27 | rc ≤ 3 (21,574) | 0.35–1.05 | 300 s | 2000 | 2,576 | 164 |
| `a27_2001` | pt, 8 | 27 | rc ≤ 3 (21,574) | 0.35–1.05 | stopped early (300 s planned) | 2001 | 1,732 | 167 |
| `q1` | pt2, 8 | 27 | rc ≤ 2 plus sharing (12,756) | 0.35–1.05 | 240 s | 1 | 2,714 | **163** |
| `q2` | pt2, 8 | 27 | rc ≤ 1.5 plus sharing (7,907) | 0.35–1.05 | 240 s | 2 | 3,422 | 164 |
| `k1_1`, `k1_2` | pt3, 8, orbit 165 forced | 28 | rc ≤ 1 (4,139) | 0.35–1.0 | 50 s each | 11, 21 | 863, 887 | 144, 140 |
| `k2_1`, `k2_2` | pt3, 8, orbit 165 forced | 28 | rc ≤ 2 (12,313) | 0.35–1.0 | 50 s each | 12, 22 | 597, 555 | 140, 144 |
| `za_1`, `za_2` | pt3, 8, orbit 165 forced | 27 | rc ≤ 2.5 (17,624) | 0.35–1.0 | 70 s each | 1, 2 | 574, 563 | 167, 169 |
| `zb_3` | pt3, 8, orbits 165 and 169 forced | 27 | rc ≤ 2.5 (16,216) | 0.35–1.0 | 70 s | 3 | 632 | 170 |

Forced-orbit runs `s27_*` used pt3 with 7 replicas, K = 27, temperatures 0.38–1.1, 60 s each, and a pool of 22,423 columns (rc ≤ 3 plus sharing). Best mismatches by forced orbits:

| Forced orbits | Best | Forced orbits | Best |
|---|---|---|---|
| 163, 165 | 175 | 169 | 167 |
| 165, 169 | 167 | 164, 169 | 170 |
| 162, 165 | 167 | 179 | 199 (official 198.55) |
| 164, 165 | 168 | 163, 166 | 173 |
| 163, 165, 169 | 171 | 163, 164 | 174 |
| 165, 171 | 171 | 171 (stopped early) | 175 |

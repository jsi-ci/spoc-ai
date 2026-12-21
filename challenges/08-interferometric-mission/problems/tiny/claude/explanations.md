# Retrospective report: SpOC‑3 "Interferometric Mission" optimisation experiment

This report was written on 21 Dec 2026, after the experiment ended. It draws on the conversation record and on the code, execution outputs and files in the workspace `/home/claude/spoc3`.

To prepare it I ran no optimisation and no objective-function evaluations, and changed no experimental files. I used only read-only inspection: directory listings, file contents, checksums, `diff`, file modification times, and package-version queries.

## 0. Evidence conventions

Each statement carries one of four tags:

- **[V] Verified.** Confirmed while preparing this report, from a file, from code, or from an execution output still visible in the conversation. The file, line or log is cited.
- **[R] Recorded at the time; raw output no longer available.** Stated in a chat message or in `README.md` during the experiment. The console output behind it has since been cleared from the session, and checking it again would mean re-running code.
- **[I] Interpretation.** Reasoning after the fact, not a direct measurement.
- **[U] Unavailable or uncertain.** The information does not exist, or cannot be established.

**Times.** All times are local (CET, UTC+1) on 21 Dec 2026. The `elapsed_s_since_campaign_start` column in the logs counts from `impl_start` (00:22:02, in `phases.txt`), not from the task start at 00:15:09.

**Scores.** The score is −(min over the three epochs of the XY+XZ+YZ distinct-difference count) / 1681 for the large problems, and / 441 for tiny. Below, results are given as that integer "min count". For example, 3315 means −3315/1681 = −1.972040.

## 1. Chronological summary of the approaches attempted

| Time | Step | Engine and settings | Result | Evidence |
|---|---|---|---|---|
| 00:15:09 | Task start | – | – | `t_start.txt` = 1797808509 [V] |
| 00:15–00:20 | Challenge pages and leaderboards scraped (Firecrawl). `esa/SpOC3` cloned. Official evaluation files and submission helper fetched through Firecrawl, because the shell could not reach `api.optimize.esa.int`. Conda environment with heyoka.py 3.2.0 created. | – | Leaderboards: tiny 7 × −0.143; DRO #1 −1.923; HALO #1 −1.596 | Scrape outputs in conversation [V]; `phases.txt` research_end 00:20:00 [V] |
| 00:20–00:22 | State-transition-matrix (STM) analysis, `code/analyze.py` | – | Dynamics linear; DRO out-of-plane (z) motion decoupled; halo has a real eigenvalue pair of about 1.19/0.84 | [R] console output cleared |
| 00:22–00:23 | numpy re-implementation of the fitness (`code/fasteval.py`) and validation against the official function (`code/test_eval.py`, `code/test_eval2.py`) | – | Agreement reported | [R] |
| 00:23 | v1 single-chain SA engine `code/sa.c`; tiny test run | `sa`, 10 s, T 2→0.05, λ 0.1, seed 1 | 63 (the maximum) | `logs/run_summary.csv`, row `tiny,test_s1` [V] |
| 00:24–00:25 | First large-problem runs | `sa`, 60 s, T 6→0.3, λ 0.1, seed 1 | DRO 3263, HALO 2729; official fitness −1.941106484 and −1.623438430 | `work/t_dro1.log`, `work/t_halo1.log` [V] |
| 00:25–00:32 | Tuning batch `tune1`, 14 runs | `sa`, 60 s, seed 11; T0 ∈ {3, 6, 12}, T1 ∈ {0.1, 0.3, 1.0}, λ ∈ {0, 0.03, 0.1, 0.3} (partial grid) | DRO 3225–3273; HALO 2675–2763 | `work/tune1.log`, `work/batch_results.csv` [V]. Traces and solution files were overwritten (§3) [V] |
| Before 00:32:46 | v2 SA engine `code/sa2.c`: adds the "keep-5-of-9" direction moves and drops v1's integer-cell jump move | – | – | Code [V]. Exact creation time not recorded [U] |
| 00:32:46–00:44:54 | `cmp1`: v1 vs v2, 4 seeds × 2 problems | `sa` / `sa2`, 90 s, T 6→0.2, λ 0.1 | See §4.1 | `work/cmp1.log` [V] |
| 00:38:34 | Soft-min objective option added to `sa2.c`; binary rebuilt during `cmp1` | – | – | `code/sa2` mtime [V] |
| 00:44:38–00:47:38 | `soft1`: soft-min objective, τ = 8 | `sa2`, 90 s, seeds 21–24 | See §4.3 | `work/soft1.log` [V] |
| 00:51:59–01:01:59 | `long1`: 600-s anneals | `sa2`, T 6→0.15, λ 0.1, seed 31 | HALO 2721, DRO 3277 | `work/long1.log` [V] |
| 00:57:54 | v3 SA engine `code/sa3.c` built (faster incremental evaluation) | – | – | mtime [V] |
| 01:02 | `v3check` | `sa3`, seed 5. Halo: 20 s, T 2→0.4, λ 0.02. Tiny: 5 s, T 2→0.05, λ 0.1 | HALO 2385, tiny 63 | `run_summary.csv` [V]. Agreement with the official function [R] |
| 01:03:15–01:09:15 | `sched1`: cold annealing schedule | `sa3`, 120 s, T 2→0.4 | HALO 2567 / 2589 / 2669 / 2603; DRO 3281 / 3269 | `work/sched1.log` [V] |
| 01:09:30–01:11:31 | `pt1`: parallel-tempering engine `sa4`, with a replica-swap bug | 120 s, seed 51. Halo: 12 replicas, T 0.5–6, λ 0.02. DRO: 10 replicas, T 0.4–3, λ 0.05 | HALO 2591, DRO 3253 | `work/pt1.log` [V] |
| 01:11:37 | Swap bug fixed; `sa4` rebuilt | – | – | `code/sa4` mtime 01:11:37 [V] |
| 01:11:37–01:13:37 | `pt2`: fixed PT, same settings, seed 52 | `sa4` | HALO 2699, DRO 3259 | `work/pt2.log` [V] |
| 01:14:00–01:34:00 | `ptlong1`: 20-min PT from random initial states, seed 61 | `sa4`. DRO: 10 replicas, T 0.4–2.5, λ 0.05. Halo: 12 replicas, T 0.6–5, λ 0.02 | DRO 3295, HALO 2791 | `work/ptlong1.log` [V] |
| 01:34:50 | Checkpoint: LP re-centring, official evaluation, results written | `finalize.py`, `solve.save_result` | Tiny −0.142857143 (from `tiny_test_s1`); DRO −1.960142772; HALO −1.660321237 | `logs/official_evals.jsonl` [V] |
| 01:34:59–02:10:16 | `ptlong2` (production): 35-min PT seeded with the raw `ptlong1` best, seed 71, run through `code/solve.py --keep-best` | `sa4`, same temperature ladders and λ as `ptlong1` | DRO 3315, HALO 2805; official −1.972040452 and −1.668649613 | `work/ptlong2_dro.log`, `work/ptlong2_halo.log`, `phases.txt` [V] |
| 02:10:23–02:13:10 | Verification (`verify.py`), log assembly, README, smoke test of `solve.py` on tiny (5 s, `sa3`, seed 3; result not saved), packaging | – | All three solutions verified and within bounds | `logs/official_evals.jsonl`, `phases.txt` [V] |

Total wall-clock time from 00:15:09 to 02:13:10 was 1 h 58 min 01 s [V, `t_start.txt`, `phases.txt`].

## 2. The final optimisation algorithm

### 2.1 Where each delivered solution came from [V]

| Problem | Delivered file | Produced by | Official fitness |
|---|---|---|---|
| Tiny | `results/tiny_best.json` | v1 SA `code/sa.c`, run through `code/driver.py` (run `tiny_test_s1`, 10 s), then LP re-centring | −0.142857143 |
| DRO | `results/dro_best.json` | PT `code/sa4.c`: run `ptlong1_j1_s61` (1200 s, random start), then `ptlong2_s71` (2100 s, seeded with that result), then LP re-centring | −1.972040452 |
| HALO | `results/halo_best.json` | Same pipeline: `ptlong1_j0_s61`, then `ptlong2_s71`, then LP re-centring | −1.668649613 |

Source: the `note` field in `logs/official_evals.jsonl` (for example `checkpoint:work/tiny_test_s1.txt` and `ptlong2:dro_ptlong2_s71.txt`).

**The tiny solution did not come from the final PT algorithm.** PT was never run on tiny. The v3 SA engine (`sa3`) also reached the maximum of 63 on tiny, in two 5-s runs (`v3check_s5` and `smoketest_s3`) [V].

### 2.2 Model and representation [V, from code]

- **Decision vector.** The official 6N chromosome. Internally the engines hold N × 6 satellite states (dr, dv).
- **Dynamics as a linear map.** A satellite's position at epoch k is L_k · s, where s is its 6-vector state. L_0 is STM_0[:3] (the identity), and L_k = STM_k[:3] / 1.23 for k = 1, 2 (`code/fasteval.py`, `build_L`). The STMs come from the loaded official UDP. The engines read L_k, the 6×6 inverse maps for each pair of epochs, and the move directions from a text config (`work/<problem>_v2.cfg`).
- **Grid cells.** The official rule is replicated: a satellite is in the grid only if all three coordinates lie in (−1, 1), and its cell index is `(int)(p*G/2 + G/2)` (`code/sa4.c` `codes_of`, lines 70–76).
- **Counting distinct differences.** For each (epoch, plane) the engine keeps a count for every canonical half-plane difference code |e_i − e_j|, where a cell (a, b) is encoded as e = a·2G + b. An epoch's score is 2·(D_XY + D_XZ + D_YZ) + 3 when at least one satellite is in the grid, where the +3 is the zero difference in each plane (lines 77–108). This is equivalent to the official `count_nonzero` of each autocorrelation. Agreement with the official evaluator is verified for the finalised solutions (§6).
- **Objective used during search.** f = m + λ·Σ_k S_k, where S_k is the epoch score and m = min_k S_k, for λ ≥ 0. A soft-min is used when λ < 0 (lines 110–117). The final runs used λ = 0.05 for DRO and λ = 0.02 for HALO. The best solution is tracked by m alone.

### 2.3 Initialisation [V]

- **`random_state`** (`sa4.c` lines 134–142):
  1. Pick a random pair of epochs: (0,1), (0,2) or (1,2).
  2. Draw positions at both epochs uniformly in [−0.98, 0.98]^6, in grid units.
  3. Map to a state with the precomputed 6×6 inverse.
  4. Accept if the state is within bounds; otherwise retry, up to 1000 times. If all tries fail, fall back to the midpoint of the bounds plus N(0, 10⁻⁶) noise.
- **`ptlong1`.** Each replica was initialised independently, with `random_state` for all N satellites.
- **`ptlong2`.** All replicas started from the same state file: the raw (not LP-centred) best of `ptlong1`, i.e. `work/dro_ptlong1_j1_s61.txt` or `work/halo_ptlong1_j0_s61.txt` (`sa4.c` lines 226–238; launch commands in the conversation).

### 2.4 Search operators [V]

Source: `propose`, `sa4.c` lines 144–161, with default probabilities at line 27. The `SA_PROBS` environment override was never set in any recorded run (no job file contains `probs`, and `solve.py` does not set it).

Each step picks one satellite uniformly at random and applies one of four operators. CELLW = 2/G is one cell width.

1. **Re-insertion, p = 0.03.** The satellite gets a new `random_state`.
2. **Direction move, p = 0.37.** Pick one of a set of precomputed state-space directions. Each direction moves one of the 9 epoch-coordinates by one unit while keeping 5 others fixed. Directions were kept only if the 3 dependent coordinates move at most 3 units per unit step, and duplicates were removed. This leaves 34 directions for DRO and 213 for HALO (line 31 of `work/dro_v2.cfg` and `work/halo_v2.cfg`). The step is ±CELLW·u, with u ~ U(0.5, 1.5) with probability 0.7, otherwise log-uniform on [0.1, 4].
3. **Pair-Gaussian move, p = 0.30.** Pick a random pair of epochs and add N(0, σ²) to all six pair coordinates, with σ = CELLW × log-uniform[0.25, 6].
4. **Single-epoch Gaussian move, p = 0.30.** Add N(0, σ²) to one epoch's three coordinates, holding the other epoch of the pair exactly fixed.

### 2.5 Acceptance and replica exchange [V]

- **Acceptance.** Metropolis criterion on f (line 186).
- **Shortcuts.** A proposal that leaves every cell unchanged is accepted without recomputing the objective (line 176). An out-of-bounds proposal is rejected without evaluation (line 169).
- **Undo.** A rejected move is reversed from stored indices rather than recomputed (lines 189–199).
- **Parallel tempering.**
  - Replicas sit on a geometric temperature ladder, T_t = Tmin·(Tmax/Tmin)^(t/(nrep−1)).
  - In each round, each replica makes `sweep` = 2000 steps at its own temperature.
  - Neighbour swaps then alternate between even and odd pairs, using a round counter. A swap is accepted with probability min(1, exp((f_b − f_a)(1/T_a − 1/T_b))) (lines 243–263).
- **Final settings.** DRO: 10 replicas, T ∈ [0.4, 2.5]. HALO: 12 replicas, T ∈ [0.6, 5]. Sweep 2000 for both.
- **Swap acceptance in `ptlong2`.** DRO 45,417 of 242,919 (18.7 %); HALO 32,593 of 256,272 (12.7 %) (`work/ptlong2_*.log`).

### 2.6 Local search mechanisms [V / I]

There is no separate local-search procedure [V]. [I] The coldest replicas do the refinement, and the direction moves are the most local operator. The LP step (§2.7) does not change the objective.

### 2.7 Constraint handling [V]

- **Box bounds.** A proposal is rejected unless −1 < dr < 1 and −9.99999 < dv < 9.99999, with strict inequalities (`in_bounds`, plus the lo/hi lines of each config).
- **Grid membership is not a constraint.** As in the official code, a satellite outside the grid simply contributes nothing at that epoch. Satellites in the grid at t = 0, T and 2T: final HALO 40 / 39 / 36, DRO 40 / 40 / 40, tiny 5 / 5 / 5. Largest |dv|: DRO 7.211, HALO 5.565, tiny 3.931 [V, conversation output].
- **LP re-centring after the search** (`code/finalize.py`). For each satellite, a linear program maximises a margin t subject to:
  - every in-grid coordinate lying inside its cell interval with margin t;
  - at epochs where the satellite is outside the grid, staying outside along its most-violating axis by at least t;
  - |dv| ≤ 10 − t and |dr| ≤ 1 − t.

  The LP is solved with HiGHS via scipy. The re-centred state is accepted only if the per-plane counts are unchanged. Bounds are then asserted, and the official fitness is computed and logged.
- **Resulting minimum margins.** DRO 3.036e‑3 and HALO 8.128e‑3, against a cell width of 0.0952 [V, `work/ptlong2_*.log`]. Tiny 2.1e‑2 [R]: this figure is from the README, and the 01:34:50 console output it came from was not retained.

### 2.8 Stopping criteria [V]

- **Only a wall-clock limit**, checked after every PT round (line 270): 1200 s for `ptlong1`, 2100 s for `ptlong2`. There was no convergence-based stopping rule.
- **When the last improvements came** (from `logs/*_evaluations_log.csv`):

| Run | Last improvement at proposal | At time | Of run length |
|---|---|---|---|
| DRO `ptlong1` | 436,781,019 | 839.9 s | 1200 s |
| HALO `ptlong1` | 542,545,862 | 1031.8 s | 1200 s |
| DRO `ptlong2` | 578,980,030 | 1102.8 s | 2100 s |
| HALO `ptlong2` | 900,168,247 | 1669.7 s | 2100 s |

- **Ending the campaign.** [I] Stopping after `ptlong2` was a manual time-budget decision. No campaign-level stopping rule is recorded.

### 2.9 Throughput [V]

Proposals per second, from `run_summary.csv` (each run's proposal count divided by its duration):

| Engine | Runs | Proposals per second |
|---|---|---|
| `sa4` PT | final runs (`ptlong1`, `ptlong2`) | 500–533 k |
| `sa4` PT | all 4 halo runs (including `pt1`, `pt2`) | 518–570 k |
| `sa2` | all 9 halo runs | 186–219 k |
| `sa3` | all 5 halo runs | 434–475 k |

So `sa3` made roughly 2.0–2.6× as many proposals per second as `sa2` on halo. This is not a controlled speed benchmark: proposal rates also depend on the temperature schedule and acceptance rate, which differed between these runs [I].

## 3. Principal difficulties and observable responses

1. **The first page fetch did not return the challenge text.** The rendered page was then obtained with the Firecrawl scraper. The cause, given at the time as JavaScript rendering, is [R]; the scrape outputs are [V].
2. **The shell could not reach `api.optimize.esa.int`.** The evaluation files were fetched as raw text through Firecrawl and written to `official/`. They are byte-identical to `esa/SpOC3` `problems/golomb_{simple,medium,hard}.py` [V, `diff`].
3. **heyoka 3.2.0, which the challenge requires, was not available from PyPI** (reported at the time as "only ≥ 7.11" [R]). It was installed with micromamba 2.10.0 from conda-forge into `/opt/spoc3env`. Installed versions: Python 3.11.17, heyoka 3.2.0, pygmo 2.19.7, numpy 1.26.4, scipy 1.17.1 [V]. The create command also installed pillow, matplotlib and numba; numba was not used.
4. **The page text and the evaluation code define the objective differently.** The page says −max over epochs. `official/large_halo.py` line 506 reads `return [-min(fill_factor)] # Return worst of all three observations`. The code's −min was optimised [V].
5. **The first validation of the numpy re-implementation was uninformative**, because random chromosomes almost all scored 0. A second validation used in-grid states (`test_eval2.py`) [R].
6. **File names collided between concurrent jobs.** `code/batch.py` built the output name from tag, problem and seed only, and all `tune1` jobs shared seed 11. The traces and solution files of 14 runs were overwritten. `code/batch2.py` added a job index to the name (`f"{tag}_j{i}_"`) [V, code].
7. **The CPU was oversubscribed for a short time.** `soft1` was launched while the last two `cmp1` jobs were still running. Modification times put the overlap at about 9–16 s: `cmp1` j14 and j15 ended at 00:44:47 and 00:44:54, and `soft1` j0 and j1 started at about 00:44:38 [V]. At the time this was described in chat as about 40 s. Nothing was re-run.
8. **Single-chain SA stagnated on longer runs.** The 600-s runs were no better than 90-s runs. The traces show the halo best was found at T = 1.42 (t = 234 s) and the DRO best at T = 0.64 (t = 363 s), with no improvement afterwards [V, logs]. In response, a cooler schedule (`sched1`) and then parallel tempering were tried.
9. **Halo needs a hot start.** `sched1` with T0 = 2 gave 2567–2669, against 2657–2729 with T0 = 6 in 90-s runs. The halo PT ladder therefore kept a hot top temperature (Tmax 5–6) [V].
10. **λ·ΣS_k rewarded the non-binding halo epoch.** The halo test run's epoch sums were [2995, 2729, 2729] (`work/t_halo1.log`), so the t = 0 epoch had slack. λ was reduced to 0.02 for halo, and a soft-min objective was tested. The numbers are [V]; the motivation is [I].
11. **PT replica-swap bug.** Swap parity was taken from `it/sweep`, which equals round × nrep and is always even when nrep is even. Only pairs (0,1), (2,3), … ever exchanged.
    - Evidence: the last sample of `pt1` halo lists replica minima "2269 2263 2363 2351 2539 2481 2489 2461 …". The coldest replica was stuck at 2269, and the best (2591) was found at T = 1.94.
    - After the fix, `pt2` shows a monotone profile, "2699 2683 2681 2679 2653 …" [V, `work/halo_pt1_j0_s51_trace.csv` and `work/halo_pt2_j0_s52_trace.csv`].
    - Fix: an explicit round counter (`sa4.c` lines 242–244 and 258).
12. **Evaluation speed.** Cells were re-encoded as integer codes and rejected moves were undone from stored indices, in v3 and v4 [V, code; throughput in §2.9].
13. **The score had to survive floating-point differences on another machine.** This led to the LP re-centring step [V].
14. **Logging every candidate was not feasible** at billions of proposals. The engines write event-based traces instead: every new best, a sample every ~2 s, and final counts [V].
15. **The halo problem's structure caps its XZ score at t = T.** XZ(t = T) was 649 in `halo_test_s1` and is 609 in the final solution [V]. [I] The explanation is the coordinate coupling found with `code/feasible_frac.py`, whose output was not retained [R].

## 4. Abandoned or replaced approaches and recorded evidence

Every comparison here uses 1–4 seeds, and no statistical tests were run. Numbers come from `work/batch_results.csv` and the batch logs [V].

### 4.1 v1 SA replaced by v2 (direction moves)

Batch `cmp1`: 90 s, T 6→0.2, λ 0.1, seeds 21–24.

| Engine | HALO | DRO |
|---|---|---|
| v1 `sa` | 2719, 2657, 2711, 2701 (mean 2697.0) | 3261, 3245, 3263, 3251 (mean 3255.0) |
| v2 `sa2` | 2721, 2699, 2699, 2681 (mean 2700.0) | 3229, 3263, 3251, 3251 (mean 3248.5) |

[I] No measurable difference. The v2 move set was carried forward into v3 and v4.

### 4.2 Temperature and λ grid, `tune1`

v1 engine, 60 s, single seed 11. Traces lost; best values only.

| T0 | T1 | λ | DRO | HALO |
|---|---|---|---|---|
| 12 | 0.3 | 0.1 | 3273 | 2727 |
| 3 | 0.3 | 0.1 | 3271 | 2675 |
| 6 | 1.0 | 0.1 | 3225 | 2695 |
| 6 | 0.1 | 0.1 | 3245 | 2753 |
| 6 | 0.3 | 0.0 | 3247 | 2763 |
| 6 | 0.3 | 0.3 | 3247 | 2705 |
| 6 | 0.3 | 0.03 | 3247 | 2689 |

The halo run that reached 2763 was the best halo result at that point. Its solution file was overwritten [V].

### 4.3 Soft-min objective, not adopted

- **τ = 8** (`soft1`: `sa2`, same seeds and schedule as `cmp1`). HALO 2691, 2729, 2631, 2675 (mean 2681.5). DRO 3277, 3245, 3231, 3245 (mean 3249.5). The `cmp1` v2 means for comparison are 2700.0 and 3248.5. Caveat: halo jobs j0 and j1 overlapped other jobs on the CPU for about 9–16 s.
- **τ = 4** (in `sched1`, cold schedule). HALO 2589 and 2603, against 2567 and 2669 with λ = 0.02.

### 4.4 Longer single-chain SA, replaced

`long1`, 600 s, one seed each: HALO 2721, DRO 3277.

### 4.5 Cold-start SA

`sched1`: `sa3`, T 2→0.4, 120 s.

| Problem | Objective | Seed 41 | Seed 42 |
|---|---|---|---|
| HALO | λ = 0.02 | 2567 | 2669 |
| HALO | τ = 4 | 2589 | 2603 |
| DRO | λ = 0.05 | 3281 | 3269 |

Abandoned for halo. For DRO this produced the best SA result (3281), which PT later exceeded.

### 4.6 The v3 engine and cyclic re-annealing

`sa3` remains available as `solve.py --method sa` but was not used for the final DRO or HALO solutions. Its cyclic re-annealing option was implemented but never used: no run passed `ncycles` > 1 (job files; `solve.py` default `--cycles 1`) [V].

### 4.7 v1 integer-cell jump move

This move made up 20 % of proposals in v1 only, and was dropped from v2 onwards [V, `sa.c`, `sa2.c`].

### 4.8 Buggy PT (`pt1`) replaced by fixed PT (`pt2`)

At 120 s: HALO 2591 → 2699, DRO 3253 → 3259. The two runs used different seeds (51 and 52) [V].

### 4.9 Recorded evidence on PT versus SA [I]

- **At 120 s, DRO:** cold-schedule SA (`sa3`) scored 3281 and 3269, fixed PT 3259. SA was better.
- **At 120 s, HALO:** fixed PT scored 2699, cold `sa3` 2567–2669, and hot `sa2` (90 s) 2657–2729.
- **Long runs:** PT's advantage only appeared there. The 20-min PT runs reached 3295 and 2791, against 3277 and 2721 for the 600-s SA runs.
- **Caveat:** budgets, seeds and initialisation differ between these runs, and there was no controlled replication.
- **The final gain is confounded too.** The improvement from `ptlong2` over `ptlong1` cannot be separated from the extra run time (55 min of PT in total).

### 4.10 Methods not implemented [V, from the code inventory]

No population-based, crossover, large-neighbourhood or exact combinatorial method was implemented.

## 5. Generated files: purpose and role in reproduction

### 5.1 Downloaded or official inputs

- `official/tiny_dro.py`, `official/large_dro.py`, `official/large_halo.py`: the official UDPs, unmodified. Identical to `ext/repo/Challenge 2 Interferometric Mission/problems/golomb_simple.py`, `golomb_medium.py` and `golomb_hard.py` [V].
- `official/submission_helper.py`: the official helper, used to write the submission-format JSON files.
- `ext/repo/`: shallow clone of `esa/SpOC3`. It also contains `Tutorial.ipynb` and `data/`; only the problem files were used.
- Outside the project folder:
  - `/opt/mm` (micromamba);
  - `/opt/spoc3env` (the conda environment);
  - `/tmp/cf/repodata.json.zst` (the conda-forge index used to find packages);
  - Firecrawl result files under `/tmp/claude-tool-results/` (the scraped evaluation files).

### 5.2 Code (`code/`)

| File | Purpose | Role in final results | In deliverables zip |
|---|---|---|---|
| `load_udp.py` | Runs the official files in isolated namespaces; maps problem ids | Needed | Yes |
| `fasteval.py` | numpy re-implementation of the fitness; `build_L`; state ↔ chromosome conversion | Needed | Yes |
| `finalize.py` | LP re-centring, official evaluation, logging of official calls | Needed | Yes |
| `solve.py` | End-to-end entry point: compile, configure, run `sa3`/`sa4`, finalise, save | Used for `ptlong2` and the smoke test | Yes |
| `verify.py` | Official re-evaluation of `results/` | Verification | Yes |
| `sa4.c` (+ binary `sa4`) | Parallel-tempering engine (final) | Final DRO/HALO | Source only |
| `sa3.c` (+ `sa3`) | Faster SA; also compiled by `solve.py` | `v3check`, `sched1`, smoke test | Source only |
| `sa2.c` (+ `sa2`) | v2 SA | `cmp1`, `soft1`, `long1` | Source only (history) |
| `sa.c` (+ `sa`) | v1 SA | Test runs, `tune1`, `cmp1`; **produced the delivered tiny solution** | Source only |
| `driver.py` | v1 config writer (`work/<problem>.cfg`) and runner | Test runs, `tune1`, tiny | Yes |
| `driver2.py` | v2+ config writer (`work/<problem>_v2.cfg`, with directions) and runner | `cmp1` through `ptlong1`, via `batch2.py` | Yes |
| `batch.py` | Parallel runner for `tune1` (has the file-name collision bug) | `tune1` only | No |
| `batch2.py` | Parallel runner with job-indexed names; adds timestamps from `long1` on | `cmp1` through `ptlong1` | Yes |
| `assemble_logs.py` | Builds `logs/*.csv` from the traces | Logs | Yes |
| `environment.yml` | Conda environment specification | Reproduction | Yes |
| `package.sh` | Builds the deliverables folder and zip | Packaging | No |
| `analyze.py`, `feasible_frac.py`, `show.py` | STM analysis, coupling and feasibility analysis, ASCII projection plots | Analysis only | No |
| `test_eval.py`, `test_eval2.py` | Validate `fasteval.py` against the official function | Validation only | No |

### 5.3 Working files (`work/`, 123 entries; not in the zip)

- `<problem>.cfg`: v1 configs. `<problem>_v2.cfg`: v2+ configs with move directions. The dro and halo v2 configs were rewritten at 01:35 by `solve.py`, and the tiny one at 02:12.
- `jobs_*.json`: job definitions for the batches `tune1`, `cmp1`, `soft1`, `long1`, `sched1`, `pt1`, `pt2` and `ptlong1`.
- `*.log`: batch result lines and stdout. Files: `t_dro1`, `t_halo1`, `tune1`, `cmp1`, `soft1`, `long1`, `sched1`, `pt1`, `pt2`, `ptlong1`, `ptlong2_dro`, `ptlong2_halo`.
- `batch_results.csv`: one row per batch job. The column layout is mixed: the `tune1` rows written by `batch.py` have 10 fields, later rows 13–15, and start/end timestamps begin with `long1`.
- `<problem>_<run>_s<seed>.txt`: the raw best state of each run, N × 6, before LP re-centring.
- `<problem>_<run>_s<seed>_trace.csv`: each run's engine trace, the source of the assembled logs. For PT runs, the sample rows hold the per-replica minima in the last column. That column is dropped from the assembled logs.
- `*_tune1_s11.txt` and `*_tune1_s11_trace.csv`: overwritten. Which concurrent job's output they hold is unknown [U].

### 5.4 Results (`results/`)

- `<problem>_best.json`: problem id, official fitness, and the LP-centred chromosome.
- `submission_<problem-id>.json`: files in the website's submission format. Not submitted.

### 5.5 Logs (`logs/`)

- `<problem>_evaluations_log.csv`: tiny 29 data rows, DRO 9,883, HALO 10,033.
- `run_summary.csv`: 60 runs (46 traced runs plus 14 `tune1` summary rows).
- `official_evals.jsonl`: 12 entries.
- `log_summary.json`.

### 5.6 Other files

- `README.md`: the report delivered with the results. Its copy in the zip has the same MD5 [V].
- `phases.txt`: phase timestamps. `t_start.txt`: task start time.
- `deliverables/spoc3_interferometric/` and `deliverables/spoc3_interferometric.zip`: the package (37 entries).
- `/home/claude/spoc3_retrospective/explanations.md`: this report, written separately from the experiment files.

### 5.7 What is needed for reproduction

**(a) To re-evaluate the delivered solutions:**
- `results/*_best.json` (or the submission JSON files);
- the three official problem files;
- `load_udp.py`, `fasteval.py`, `finalize.py` (imported by `verify.py`) and `verify.py`;
- an environment with heyoka 3.2.0.

Note the hard-coded path issue in §7.

**(b) To re-run the final algorithm for DRO and HALO:**
- everything in (a), plus `solve.py`, `sa4.c`, `sa3.c` (`solve.py` compiles both), `official/submission_helper.py` and gcc;
- two stages:
  1. random start, seed 61, 1200 s;
  2. seed 71, 2100 s, started from the raw best of stage 1.

The stage-1 state files used were `work/dro_ptlong1_j1_s61.txt` and `work/halo_ptlong1_j0_s61.txt`, which are not in the zip. They can be recovered from the last `new_best` row of runs `ptlong1_j1_s61` and `ptlong1_j0_s61` in the logs: that row is in chromosome order and converts with `fasteval.chrom_to_states`. [I] Both are written with `%.17g` from the same in-memory state, so they should match exactly. This was checked by reading the code, not by comparing the files.

Stage 1 was originally launched through `batch2.py` and `driver2.py`, which call `sa4` with the same arguments, in the same order, as `solve.py` does [V, code].

**(c) To reproduce how the delivered tiny solution was made:**
- `sa.c`, compiled to `code/sa`;
- `driver.py`;
- `work/tiny.cfg`, the v1-format config, which `driver.write_config` can regenerate.

The README's tiny command uses `sa3` instead (§8).

## 6. Do the logs contain every objective-function evaluation?

**No.** The logs hold:
- a sparse subset of events from **all 46 traced engine runs**, covering every algorithm version, not only the final one;
- **12 of about 1,820 official-evaluator calls**.

They contain neither all evaluations of the whole experiment nor all evaluations of the final algorithm.

1. **Engine proposals.** The traced runs made 4,744,097,280 proposals in total (the sum of the `end` rows) [V]. No proposal is logged individually. Logged events:
   - `new_best`, with the full chromosome: tiny 12 rows, DRO 7,132, HALO 7,152;
   - `sample`, about every 2 s, without a chromosome: tiny 8, DRO 2,725, HALO 2,849;
   - `init`: 9 rows, written only by `sa3` runs;
   - `end`: 46 rows.
2. **The `eval` columns count proposals, not objective computations.** The count includes:
   - out-of-bounds proposals, which are rejected before any evaluation;
   - proposals that change no cell, for which the objective is not recomputed.

   The number of actual incremental objective computations was not recorded [U]. Earlier wording in the README and chat ("4.74 × 10⁹ candidate solutions evaluated") should read "proposals".
3. **The 14 `tune1` runs** (840 nominal core-seconds) have no trace rows. Only their best counts are in `run_summary.csv`, and their proposal counts were not recorded [U].
4. **Scores in engine rows come from the C engine**, as −count/W, not from the official evaluator. Official values appear only in the `official_eval` rows.
5. **PT logging is partial.** Only improvements of the global best are logged. Per-replica states are never logged, and per-replica minima exist only in the raw traces in `work/`.
6. **`ptlong2` traces begin without an `init` row.** A `new_best` row appears only when the seeded value is exceeded: 9 rows for DRO, 5 for HALO. The starting state is the last `new_best` row of `ptlong1`.
7. **Official-evaluator calls.**
   - Logged: 12 calls, from 01:34:50 to 02:12:53, covering 6 distinct chromosomes (initial tiny, `ptlong1` DRO and HALO, final DRO and HALO, smoke-test tiny).
   - Not logged [R; counts from the scripts and the command history]:
     - 900 calls in `test_eval.py` (300 per problem);
     - 900 calls in `test_eval2.py`;
     - 8 early checks: `driver.py` check of the 3 test runs, 3 command-line `finalize.py` tests at about 00:40, and 2 in `v3check`.

     That makes about 1,808 calls in total.
8. **Evaluations by the numpy re-implementation** were not logged. These include the validation scripts, the before/after checks in `finalize.py`, `verify.py`, and `show.py`.
9. **Some run results were never checked with the official evaluator:** the bests of `cmp1`, `soft1`, `long1`, `sched1`, `pt1`, `pt2` and `tune1`. They are engine values only. [I] Every engine value that was checked agreed exactly with the official result (test runs, `v3check` [R], checkpoint, final).

## 7. Limitations affecting reproducibility

1. **Wall-clock termination.** Every engine stops on elapsed time. The SA engines (`sa`, `sa2`, `sa3`) also set temperature from elapsed time, so their trajectories depend on machine speed and load.

   [I] From reading `sa4.c`: its temperatures are fixed, and its random-number use does not depend on time. With the same binary, config, seed and initial state, a rerun should therefore follow the same trajectory round by round, and only the stopping round would differ. This was not tested.

   The `ptlong1` bests came 73 % (DRO) and 87 % (HALO) of the way through the runs, so a slower machine might not reach them within 1200 s.
2. **Floating-point dependence.** The engines were compiled with gcc 13.3.0 `-O3 -march=native` on an "Intel(R) Xeon(R) Processor @ 2.30GHz" [V]. Results depend on libm `exp` and `log`, and on the STMs, which heyoka integrates when the UDP is loaded. Round-off differences on another platform could change cell assignments during the search and make trajectories diverge. The delivered solutions themselves are protected by the LP margins.
3. **Hard-coded absolute paths.** `/home/claude/spoc3` appears in `finalize.py` (`log_official` writes to `/home/claude/spoc3/logs/`), and also in `driver.py`, `driver2.py`, `batch.py`, `batch2.py`, `assemble_logs.py`, `package.sh` and the analysis and test scripts [V]. `solve.py` and `verify.py` import `finalize`, so on another machine they will try to write to that path.
4. **The stage-2 starting files are missing from the zip.** They are recoverable from the logs (§5.7).
5. **The configs used by `ptlong1` were overwritten** at 01:35 by `solve.py`. Their regeneration is deterministic, and `driver2.directions` and `solve.move_directions` are equivalent [V, code], so they are presumed identical. This cannot be checked byte for byte [U].
6. **The `tune1` traces and solutions are lost.**
7. **The tiny solution's provenance** (v1 engine through `driver.py`) differs from the README's tiny reproduction command, which uses `sa3`.
8. **heyoka 3.2.0 is only available from conda-forge.** The actual environment also contains numba, which is not in `environment.yml` and was not used.
9. **The machine had only 2 cores**, with two concurrent runs per batch and one short overlap of four processes (§3 item 7). This affects the time-limited runs.
10. **Comparisons rest on few seeds**, and the long-run PT-versus-SA comparison is confounded (§4.9).
11. **Leaderboards are a snapshot** taken at the start of the experiment. Nothing was submitted, so the rankings are estimates.
12. **`SA_PROBS` was not set** in any recorded command. Shell environment variables at run time were not recorded as such.

## 8. Corrections to statements made earlier (README or chat)

- **"Candidate solutions evaluated" (4.74 × 10⁹)** should read "proposals" (§6 item 2).
- **CPU overlap.** "About 40 s" in chat. Modification times indicate about 9–16 s.
- **v3 speed-up.** "About 2.5×" in chat, from 458 k vs 184 k proposals per second. Across all halo runs the ranges are `sa3` 434–475 k/s and `sa2` 186–219 k/s, i.e. roughly 2.0–2.6×, and not a controlled benchmark (§2.9).
- **README tiny reproduction command.** It uses `sa3`, but the delivered tiny solution came from `sa` v1.
- **Stale header in `sa4.c`** (lines 1–9). The header comment still describes `sa3`'s usage and cyclic re-annealing, which `sa4` does not have. The actual usage is at line 203.
- **README stage-1 reproduction commands.** They use `solve.py`, but the actual stage-1 runs went through `batch2.py` and `driver2.py`, an equivalent call to `sa4`.
- **README "~10 early checks".** The command history shows 8 identifiable calls.

## 9. Information that is uncertain or unavailable

- **Console outputs no longer retained.** These numbers survive only in chat messages or `README.md` [R]:
  - `analyze.py` (eigenvalues);
  - `feasible_frac.py` (the coupling matrix, for example "y(2T) ≈ 9.8·x₀ + 8.9·x₁ + …");
  - `test_eval.py` and `test_eval2.py` (mismatch counts);
  - `show.py` grids;
  - the `finalize.py` tests at about 00:40;
  - the official values from `v3check`;
  - the tiny margin of the delivered solution;
  - the combined-leaderboard fit, run as inline code that was not saved (README reports a best-fit error of 2.8 points);
  - the process listings behind the overlap observation.
- **The first web fetch.** The exact output and the reason it failed [U].
- **The exact time `sa2.c` was first created** [U]; its current modification time is after the soft-min edit.
- **`tune1`:** proposal counts, traces and solutions, and which job's output remains in `work/*_tune1_s11.*` [U].
- **The number of actual objective computations** in the engines, as opposed to proposals [U].
- **Byte identity of the `ptlong1` configs** with the files on disk now [U].
- **The combined-leaderboard formula** [U].
- **Whether the official server would reproduce the local scores** [U]. Nothing was submitted. [I] It is likely, given that the code is identical and the LP margins are at least 3 % of a cell width.
- **Any leaderboard changes after the snapshot** [U].

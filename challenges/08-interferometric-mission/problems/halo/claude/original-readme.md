# SpOC-3 Interferometric Mission: optimiser and results

Challenge: <https://optimize.esa.int/challenge/spoc-3-interferometric-mission/About> (ESA ACT, GECCO 2024).
All scores below were computed locally with the **unmodified official evaluation code** (`official/*.py`, identical to the files served by optimize.esa.int and to `esa/SpOC3` on GitHub) running under heyoka 3.2.0. **Nothing was submitted** to the competition website.

## Results

| Problem | Our score (official evaluator) | Distinct-difference sums per epoch (t=0, T, 2T) | Public #1 (21 Dec 2026) | Estimated rank |
|---|---|---|---|---|
| Tiny observatory in DRO (5 sats, 11×11) | **−0.142857** (shown as −0.143) | 63 / 63 / 63 | −0.143 (all 7 entrants tied) | Tied 1st on score. This is the theoretical maximum: 3 planes × (5·4+1) / 21² = 63/441. If ties are ordered by submission date, a new entry would be *listed* 8th. |
| Large observatory in DRO (40 sats, 21×21) | **−1.972040** (shown as −1.972) | 3315 / 3315 / 3315 | −1.923 (anonymous3651) | **1st**, +0.049 ahead (3315 vs ≤ 3233 distinct differences) |
| Large observatory in HALO (40 sats, 21×21) | **−1.668650** (shown as −1.669) | 2809 / 2805 / 2805 | −1.596 (anonymous7483) | **1st**, +0.073 ahead (2805 vs 2683) |

**Combined leaderboard (estimate only).** The page does not publish its formula, and I could not reproduce the published combined scores with simple rank- or score-based formulas (best fit left an error of 2.8 points). With 1st place on both large problems and the maximum score on the tiny one, these results would very likely rank **1st on the combined leaderboard**. The current combined leader, anonymous3651 (36.556), is 1st only on DRO.

Leaderboards were captured on 21 Dec 2026. Tiny: 7 × −0.143. DRO: −1.923, −1.922, −1.920, −1.915, −1.911, −1.738, −0.932. HALO: −1.596, −1.595, −1.570, −1.568, −1.563.

The final chromosomes are in `results/<problem>_best.json`. Files in the website's submission format (made with the official `submission_helper.py`) are in `results/submission_*.json`. `python code/verify.py` re-evaluates all three with the official UDPs.

## What the official code actually computes

* **The objective is the *worst* epoch, not the best.** The web text says `f = −max_i Σ_s f_i,s`, but the evaluation code returns `-min(fill_factor)`. I optimised the code's definition. Our three epoch sums are equal or nearly equal, so the score would be the same or higher under the text's definition.
* **The dynamics are linear.** A satellite's positions at t = 0, T, 2T are `STM_k[:3] @ (dr, dv)`, divided by 1.23 for k ≥ 1. The STMs are integrated once by heyoka. The 1e‑4 scaling factor cancels, so each satellite is one point on a fixed 6‑D linear sheet in 9‑D "grid-coordinate space" (3 epochs × 3 axes).
* **Fill factor = distinct difference vectors.** `count_nonzero(correlate(xy, xy)) / 41²` counts the distinct difference vectors of the occupied cells in each projection, including (0,0). Score = −min over epochs of (XY + XZ + YZ) / 1681 (or / 441 for tiny). Satellites in the same projected cell count once. A satellite outside (−1, 1) on any axis disappears from all three planes at that epoch.
* **The orbits constrain the solution space.** DRO: z decouples from (x, y). The in-plane drift mode makes y(2T) ≈ 9.8·x₀ + 8.9·x₁ + …, so each satellite effectively lives in a thin slab. Halo: (x, z) at t = T are both driven mainly by z₀. That squeezes the XZ projection at t = T into a diagonal band, which is why halo scores are lower. The final halo solution deliberately parks satellites outside the grid at later epochs: 40 / 39 / 36 are in the grid at t = 0 / T / 2T. All 40 DRO satellites stay in the grid at every epoch.

## Optimisation approach

1. **Exact incremental evaluator in C** (`code/sa3.c`, `code/sa4.c`). For each (epoch, plane) it keeps a count for every half-plane difference vector. A 2‑D cell (a, b) is encoded as `e = a·2G + b`, so a canonical difference is just `|e_i − e_j|`. Moving one satellite costs O(N) per changed epoch, and rejected moves are undone from stored indices. Throughput is about 0.5 M candidate solutions per second per core. Cell assignment replicates the official crop and `astype(int)` truncation exactly.
2. **Move set in "position" coordinates rather than raw (dr, dv):**
   * Gaussian moves of the satellite's positions at two chosen epochs (the third follows from the dynamics). Scales run from 0.25 to 6 cells.
   * Moves that change one epoch while keeping another epoch's position exactly fixed.
   * Moves along precomputed directions that shift one of the 9 grid coordinates while holding 5 others fixed (34 directions for DRO, 213 for halo).
   * Occasional uniform re-insertion of a satellite.
   Bounds (|dr| < 1, |dv| < 10) are always enforced.
3. **Objective for the search:** `min_epoch + λ·Σ_epochs`, with λ = 0.05 (DRO) or 0.02 (halo), so the non-binding epochs still steer the search. A soft-min variant made no measurable difference.
4. **Search algorithm.** Simulated annealing found good solutions quickly (beating both public #1 scores within 60 s). Longer anneals stalled: the useful temperature window is narrow, and below T ≈ 0.5 the chain freezes. **Parallel tempering** (`sa4`: 10–12 replicas on a geometric ladder, DRO T ∈ [0.4, 2.5], halo T ∈ [0.6, 5], neighbour swaps every 2000 moves per replica) kept improving. A 20‑min PT run followed by a 35‑min PT run seeded from its result gave the final solutions.
5. **Robustness: LP re-centring** (`code/finalize.py`). For each satellite, a linear program maximises the minimum distance to every boundary of its 9 cells (and to the velocity bounds) without changing any cell. Every satellite now sits at least 3.0e‑3 (DRO), 8.1e‑3 (halo) or 2.1e‑2 (tiny) grid units from any boundary, which is ≥ 3 % of a cell. Platform-level floating-point differences cannot change the score. The result is then checked with the official `udp.fitness`.

What did not help: a cold start (T0 = 2) for halo was clearly worse. Soft-min vs min+λ·sum, and v1 vs v2 move sets, were within seed noise. Anneals of 600 s were no better than 90 s ones. The first PT version had a replica-swap parity bug (only pairs (0,1), (2,3)… ever swapped). It was found from the replica traces and fixed.

## Files and how to reproduce

```
code/solve.py          end-to-end: compile C engines, run SA/PT, LP re-centre, verify, write results
code/verify.py         re-evaluate results/*.json with the official UDPs
code/sa3.c / sa4.c     simulated annealing / parallel tempering engines (final versions)
code/finalize.py       LP re-centring + official verification + official-eval logging
code/fasteval.py       numpy re-implementation of the fitness (0 mismatches vs official on 900 in-grid random states + 900 unconstrained random chromosomes)
code/load_udp.py       loads the unmodified official problem files
code/assemble_logs.py  builds the CSV logs from the engine traces
code/environment.yml   conda environment (heyoka.py 3.2.0 exists only on conda-forge)
code/sa.c, sa2.c, driver*.py, batch2.py   earlier engine versions and experiment drivers (history)
official/              official evaluation code + submission helper (unmodified)
results/               best chromosomes + submission-format JSON files (not submitted)
logs/                  CSV logs (see below)
```

```bash
micromamba create -n spoc3 -f code/environment.yml && micromamba activate spoc3   # plus gcc
python code/solve.py --problem tiny --method sa --seconds 10 --seeds 1 --T0 2 --T1 0.05 --lam 0.1
python code/solve.py --problem dro  --method pt --seconds 1200 --seeds 61 --Tmin 0.4 --Tmax 2.5 --nrep 10 --lam 0.05
python code/solve.py --problem dro  --method pt --seconds 2100 --seeds 71 --Tmin 0.4 --Tmax 2.5 --nrep 10 --lam 0.05 --init work/dro_solve_s61.txt --keep-best
python code/solve.py --problem halo --method pt --seconds 1200 --seeds 61 --Tmin 0.6 --Tmax 5 --nrep 12 --lam 0.02
python code/solve.py --problem halo --method pt --seconds 2100 --seeds 71 --Tmin 0.6 --Tmax 5 --nrep 12 --lam 0.02 --init work/halo_solve_s61.txt --keep-best
python code/verify.py
```

The engines are seeded, but their schedules are wall-clock based (`--seconds`), so reruns on another machine follow different trajectories. Expect similar but not bit-identical scores.

## Logs

* `logs/<problem>_evaluations_log.csv`: one file per problem, merging all traced runs in time order. Columns: run id, evaluation number in the run, cumulative evaluation number, elapsed time in the run and since the campaign start, temperature, current and best min-epoch counts, score, event, and the full chromosome (6N values in official `x` order). The chromosome is included for the initial state and **every improvement of a run's best**. There are also periodic samples (every ~2 s) and each run's final evaluation count. Every call of the official evaluator made during finalisation and verification is in the same file (event `official_eval`), with its full chromosome.
* `logs/run_summary.csv`: one row per optimisation run (60 runs) with start time, duration, evaluation count and best score.
* `logs/official_evals.jsonl`, `logs/phase_timestamps.txt`, `logs/log_summary.json`.

**Limitations of the log:**

* **Not every candidate is logged.** The engines evaluated **4.74 × 10⁹ candidate solutions** (12,160 core-seconds). Logging each with 240 parameters would take terabytes, so only the events listed above are kept, plus exact evaluation counts. Each candidate is one previous solution with one satellite moved.
* **14 early tuning runs lost their traces.** In batch `tune1` (60 s each), concurrent jobs with identical file names overwrote each other's traces and solution files. Their best scores (from engine stderr) are kept in `run_summary.csv`. They include a halo run that reached 2763 at the time, whose solution was lost.
* **Validation calls aren't logged with parameters.** About 1,800 official-evaluator calls on random states, used only to validate `fasteval.py`, plus ~10 early checks before logging existed, are not in the log.

## Time (measured wall clock, start 2026‑12‑21 00:15:09 CET)

| Phase | Interval | Duration |
|---|---|---|
| Research: challenge pages, leaderboards, official code, environment (heyoka 3.2.0 via conda-forge), STM analysis | 00:15:09 – 00:22:02 | 6 min 53 s |
| Implementation + tuning experiments (evaluator, SA v1–v3, PT, LP; calibration runs; first 20‑min PT run) | 00:22:02 – 01:34:59 | 72 min 57 s |
| Production optimisation (35‑min seeded PT runs on 2 cores) | 01:34:59 – 02:10:16 | 35 min 17 s |
| Verification, logs, write-up, packaging | 02:10:23 – 02:13:10 | 2 min 47 s |
| **Total** | 00:15:09 – 02:13:10 | **1 h 58 min 1 s** |

Optimisation compute, measured from the run traces: 12,160 core-seconds (3.4 core-hours) on a 2‑core machine. That splits into tiny 20 s, DRO 5,940 s and halo 6,200 s, overlapping the implementation phase. Both public #1 scores were already beaten by the first 60‑s test runs (about 3 min into the implementation phase).

## Access issues

* The shell could not reach `api.optimize.esa.int`, so the evaluation files and submission helper were fetched with a web scraper. The three problem files are byte-identical to `esa/SpOC3` on GitHub (`problems/golomb_{simple,medium,hard}.py`).
* heyoka 3.2.0, which the challenge requires, is not on PyPI (only ≥ 7.11). It was installed from conda-forge with micromamba (Python 3.11, pygmo 2.19.7, numpy 1.26.4).
* The combined-leaderboard formula is not published (see above). Rankings are estimates against the leaderboards captured on 21 Dec 2026.
* No competitor code, solution descriptions or other entrants' solutions were consulted, and nothing was submitted.

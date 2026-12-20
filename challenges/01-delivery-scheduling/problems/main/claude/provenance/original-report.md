# ESA SpOC Delivery Scheduling: approach and results

## Result

| | |
|---|---|
| Best score (minimum mass) | **9.593933** |
| Official evaluator output | fitness -9.593932 (32-bit rounding), all four constraints satisfied |
| Station order | 2, 3, 9, 4, 10, 11, 7, 6, 1, 8, 12, 5 |
| Asteroids delivered | 300 of 340 |
| Smallest gap between windows | 1.011 days |

Nothing was submitted to the competition site.

### Comparison with the public leaderboard (read again at the end of the run, 19 December 2026)

| Rank | User | Score | Submitted |
|---|---|---|---|
| 1 | anonymous3651 | -9.594 | 9 Feb 2023 |
| - | **this work** | **-9.593933 (displays as -9.594)** | not submitted |
| 2 | anonymous7790 | -9.571 | 7 Oct 2022 |
| 3 | anonymous7059 | -9.540 | 16 Sep 2022 |
| 4 | anonymous2905 | -9.526 | 7 Jul 2022 |

**Estimated ranking: level with first place at the three decimals shown, so 1st or 2nd.** The leader's unrounded score is not public, so a strict win cannot be claimed. If the scores are identical, the earlier submission may be listed first.

## Approach

1. **Split the problem.** Once the station order and the 11 cut times between windows are fixed, the rest is a max-min assignment. Its linear relaxation (LP) gives an upper bound on any real schedule with those windows.
2. **Outer search.** A custom interior-point solver evaluates that LP in about 0.4 ms. Parallel tempering over orders and cut times used it as the objective. Three independent runs converged on the same order, with an LP bound near 9.633.
3. **Integer tempering.** Real assignments were annealed with ejection chains: insert an asteroid, push out the one that best rebalances that station, repeat until the loop closes. This stalled at 9.591461.
4. **Exact search.** Window edges have only a few useful positions, which gives 396 window patterns over the four best orders. For each pattern, branch-and-price selects one complete "load" of asteroids per station. A fast exact pricer generates the loads, and a bound discards patterns that cannot reach the target. This found 9.593933.

### How close to optimal is it?

The evidence suggests 9.593933 is at or very near the optimum, but this is **not a complete proof**:

- At a target of 9.593934, 395 of the 396 patterns were ruled out. One has not been checked (LP bound 9.618). The pattern holding the best solution has one branch closed without strict proof.
- A second search left all window edges of the best order free by up to 1.2 days. It found nothing better, but was stopped with 9 branches open and 10 closed without strict proof.
- Wider window variants were only partly scanned: 80 ruled out, 8 open, the rest not run.
- Other station orders were covered by the heuristic search only.

## Running the code

```
pip install -r requirements.txt      # also needs g++ with C++17 and zlib
python run.py --verify-only          # re-score the delivered solution
python run.py --quick                # smoke test, about 8 minutes on 2 cores
python run.py                        # full search, several hours
```

The driver and exact search are Python; the inner loops are C++ that `run.py` compiles. `--quick` was tested end to end and reached 9.526191 in 467 s. **The full default run was not tested end to end**: the 9.593933 result came from running these stages step by step with tuning in between. `exploratory/` holds earlier solvers that produced some of the logged runs.

## Logs

Elapsed time counts from the first optimization run.

| File | Rows | Content |
|---|---|---|
| `solutions_log.csv` | 659 | Every complete schedule a run returned, with its full assignment and official score |
| `patterns_log.csv` | 677 | Exact-search decisions per window pattern |
| `schedules_log_part1` to `part6.csv.gz` | 9,352,580 | Every order and cut-time candidate whose LP was solved in the outer search |

In the schedule log, stations 10, 11 and 12 are written A, B and C. `lp` marks an LP value; `ub` marks an upper bound at the moment a candidate was rejected. These are bounds, not scores of complete solutions.

**Not logged row by row:**

- about 182 billion incremental moves inside integer tempering (only each run's best schedule is logged)
- at least 11.1 million outer candidates rejected by a quick bound before their LP was solved
- LPs solved while enumerating patterns, and nodes inside the exact searches
- the last buffered rows of one outer run (seed 11), lost when it hit its time limit
- a HiGHS calibration run (9.584226) and the smoke test (9.526191)

## Time

Wall-clock from start to this report: **6 h 22 min 08 s**.

| Phase | Time | Basis |
|---|---|---|
| Research: official materials, data profiling | 0 h 02 min 43 s | timestamps |
| Optimization runs | 5 h 24 min 26 s | 12565 s from run logs, 6902 s from durations the other runs printed or the time limits they ran to |
| Packaging smoke test | 0 h 07 min 47 s | printed by the test |
| Implementation, debugging, analysis, waiting and restarts | 0 h 47 min 10 s | remainder |

Coding and optimization alternated throughout, so the last row is what is left after the measured runs. It includes four workspace restarts and periods when coding errors left one of the two cores idle. The best solution appeared 14,047 s (3 h 54 min) after the first optimization run.

## Access limits

- The workspace could not reach `api.optimize.esa.int` directly. The official evaluator, database and submission helper were fetched through a web-reading tool; the evaluator and database are used unmodified.
- No existing solutions or solution write-ups for this challenge were consulted.
- Hardware: 2 CPU cores, 15 GB memory, no GPU.

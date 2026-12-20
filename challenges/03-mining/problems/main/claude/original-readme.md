# Mine the Belt (ESA SpOC): solver and results

**Best score: -11.396779** (lower is better), computed with ESA's unmodified evaluator on pykep 2.6.
All stated rules hold: unique integer asteroid ids, arrivals before day 1827, stays of 1 to 60 days at every counted visit, tank never below zero.
Nothing was submitted to the website.

| Leaderboard, read 20 Dec 2026 | Score |
|---|---|
| **This solution (estimated rank 1 of 35)** | **-11.397** |
| 1. Erion | -10.825 |
| 2. anonymous2947 | -10.752 |
| 3. anonymous3651 | -10.687 |
| 4. anonymous7790 | -10.663 |
| 5. anonymous9595 | -10.506 |

The route makes 53 visits after the start asteroid: 14 of each material and 11 fuel stops. It collects 11.3968 of all
three materials, arrives at the last asteroid on day 1827.0 and ends with an empty tank.

## Approach

1. **Fast physics.** Ephemerides and the Lambert solver are rewritten as vectorized Numba code (about 0.1 microseconds per
   transfer). They agree with pykep to about 1e-7 m/s on usable transfers.
2. **Transfer table.** For 7,809 asteroids (mass 0.3 or more) and every second day, the 48 most valuable next targets are stored.
   A linearized relative-motion filter proposes them and exact Lambert arcs refine them.
3. **Route search with prices.** Material, fuel and time get prices. A backward dynamic program over all asteroids and dates gives
   the future value of being anywhere at any time. A forward beam search then builds real routes (no revisits, real tank) guided by it.
4. **Exact timing.** For each complete route, an interior-point optimizer sets all arrival times, stays and refuelling to maximize the
   smallest material total. It takes 1 to 2 ms and also returns the local prices.
5. **Local search.** A stretch of the route is removed and rebuilt with steps 3 and 4, accepted by simulated annealing.
6. **Crossover.** A population of routes is improved by joining the start of one to the end of another, or by rebuilding a whole
   head, middle or tail. Two populations were evolved separately and then merged. A final scan tries all possible start asteroids.

## Progress

| Score reached | Time since the first evaluation |
|---|---|
| -10.825 (current leader) | 7.8 min (evaluation 14,534) |
| -11.0 | 13.3 min (evaluation 28,062) |
| -11.2 | 32.5 min (evaluation 115,250) |
| -11.3 | 137.9 min (evaluation 893,911) |
| -11.396779 | 209.7 min (evaluation 1,475,879) |

## Measured time (2 CPU cores, no GPU)

| Phase | Wall-clock |
|---|---|
| Research (official pages, evaluator, data) | 0 h 06 min 16 s |
| Implementation, testing, transfer table (770 s), packaging | 0 h 44 min 08 s |
| Optimization (an optimizer process was running) | 3 h 22 min 58 s |
| **Total, task start to deliverables ready** | **4 h 13 min 22 s** |

Coding continued while the optimizer ran; that overlap is counted as optimization only.

## Evaluation log

`evaluations.csv` has 1,520,238 rows: number, seconds since the first evaluation, stage, operator, score, best so far, and the route.

- One row is one **complete route** after timing optimization. Partial routes inside the beam search are not rows.
- The representation is the visiting order. Full arrival and stay times are given for the best solution only (`best_schedule.csv`).
- Not logged: a few timing tests on toy routes before logging existed, and roughly 260 diagnostic re-timings of routes already in the log.

## Run it

```
conda env create -f environment.yml && conda activate mtb
python solve.py            # full pipeline, about 2.1 h (estimated) on 2 cores (tested with 16 GB RAM)
python solve.py --quick    # about 10 min smoke run
python verify.py best_solution_submission_format.json -v    # re-score the delivered solution with ESA's evaluator
```

## Limits

- The delivered score came from a development run: code was improved between stages, and an early version had leftover workers
  sharing the CPU. `solve.py` runs the final versions of the same stages, but the full version was not re-run from scratch.
  Runs are time-limited, so a new run will give a similar score, not an identical route.
- The search is heuristic. There is no proof that -11.3968 is optimal.
- The shell had no access to `api.optimize.esa.int`, so the evaluator and asteroid data were fetched through a web-reading tool.
  The data file has the expected 10,000 rows and the evaluator reproduces ESA's published example.
- The evaluator has small gaps (for example, it would not notice a repeated id in the last position). They were not used.

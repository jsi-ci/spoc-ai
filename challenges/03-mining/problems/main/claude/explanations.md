# Retrospective report: "Mine the Belt" optimization experiment

Experiment: 19 December 2026, 23:59 to 20 December 2026, 04:12 (Europe/Ljubljana). Report written 20 December 2026, about 15:00. No optimization or objective evaluation was run for this report. It is based on read-only inspection of files, logs and timestamps, plus the chat history.

**Evidence labels**

- **[V]** Verified for this report from a surviving file, log, timestamp or hash.
- **[C]** Stated in the chat at the time, but the underlying console output is no longer available.
- **[I]** Retrospective interpretation.
- **[U]** Uncertain or unavailable.

**File locations.** `W/` is the experiment workspace (`/home/claude/mtb/`), most of which was not delivered. `Z/` is the delivered archive `mine_the_belt_code.zip`. Scores use the leaderboard sign (lower is better). Raw log parts in `W/out/logs/` store the same values as positive numbers.

## 0. Key facts and corrections to earlier statements

- Final score: **-11.396779161129944**, from ESA's evaluation code run locally with pykep 2.6.4. The route has 53 counted visits after start asteroid 1308. [V: `best_final.pkl`, `official_check_4089.csv`]
- The solution was never submitted, so no server-side score exists. Rank 1 of 35 is an estimate against the leaderboard as read on 20 December 2026.

Preparing this report showed that four earlier statements need correction:

1. **The evaluation log is not complete.** I said in the chat that it was. At least 2,567 evaluations from the last stage were overwritten, and 37,350 logged evaluations from a separate software test were never included (section 6). `README.md` does not mention either.
2. **`solve.py` does not reproduce the experiment's structure.** `README.md` says it runs "the final versions of the same stages". In fact it evolves one population. The experiment evolved two and then merged them.
3. **The two populations were separate but not fully independent.** Both were started partly from the same beam-search routes (`pool_c.pkl`, `pool_d.pkl`).
4. **"Implementation" time in `README.md` is a remainder**, not a direct measurement (section 7).

## 1. Chronological summary of approaches

Times come from file timestamps and log offsets relative to `W/out/t_opt_start.txt` (00:23:59). Best scores come from the named log parts. [V, except where marked]

| Local time | Approach | Best score in that run | Evidence |
|---|---|---|---|
| 23:59-00:05 | Official pages, evaluator and data read; ESA example reproduced [C] | none | `timeline.txt` |
| 00:05-00:24 | Fast orbit and Lambert code; timing optimizer; transfer table (770 s) | none | `table_build.log` |
| 00:24-00:25 | Price tuning (14 iterations), then three beam searches (width 300, 300, 1500) | -10.698700 | `init_1542.csv` |
| 00:26-00:27 | First window search, guided directly by the timing optimizer's multipliers. Both processes stopped early | -10.698700 (no gain) | `lnst0_1553.csv`, `lnst1_1554.csv` |
| 00:29-00:34 | Window search with a slack-aware objective (fixed weight 0.3) and blended prices; 2 x 240 s | -10.938308 | `lnst0_1580.csv`, `lnst1_1581.csv` |
| 00:34-00:42 | Wide beams with random prices, version 1; 2 x 420 s | -11.016952 | `beamsa_1597.csv`, `beamsb_1598.csv` |
| 00:42-00:49 | Same window search from two beam routes; 2 x 420 s | -11.096593 | `lnsu0_1609.csv`, `lnsu1_1610.csv` |
| 00:49-00:59 | Annealed window search with a cheaper look-ahead; 2 x 540 s | -11.215065 | `lnsv0_1619.csv`, `lnsv1_1620.csv` |
| 01:01-01:11 | Wide beams, version 2; 2 x 540 s | -11.016952 | `beamsc_1643.csv`, `beamsd_1644.csv` |
| 01:11-01:35 | One 720 s annealing cycle from each of four different routes | -11.235665 | `A0` to `A3` parts, `campaign1.log` |
| 01:35-01:38 | First crossover test on a population of routes | -11.286016 | `mem0_1788.csv`, `mem1_1787.csv` |
| 01:38-02:06 | Population runs 1 to 3 (overlapping, see 3.8) | -11.286016 | `memetic1.log` to `memetic3.log` |
| 02:06-02:16 | Run 4: crossover attempted in 90% of generations | -11.286016 | `memetic4.log` |
| 02:16-02:37 | Run 5: wide tail rebuild added | -11.286016 | `memetic5.log` |
| 02:27-02:54 | Run 6: global prices for long windows | -11.316059 | `memetic6.log` |
| 02:55-03:21 | Run 7: second population, started only from beam routes; head and middle rebuilds added | -11.386921 | `memetic7.log` |
| 03:20-03:52 | Run 8: both populations merged | -11.386921 | `memetic8.log` |
| 03:52 | Scan of all possible start asteroids | -11.396733 | `final_4055.csv` |
| 03:52-03:59 | Same scan on 16 saved routes, then 2 x 420 s of low-temperature window search | -11.396779 | `C0_4074.csv`, `fin_*.pkl` |
| 04:01-04:11 | Reduced software test of the delivered pipeline, not part of the result | -10.791039 | `/tmp/smoke.log` |

The log first passes the leader's -10.825 at evaluation 14,534, 465 s after the optimization start. [V: `best_history.csv`]

**Where the final route came from.** [V]

- Run 7 started from exactly the 53 routes in `W/cache/pool_a.pkl` to `pool_d.pkl`. The 53 rows of `meminit_2074.csv` match them exactly.
- Run 7 found the -11.386921 route through a crossover join (evaluation 1,175,453, operator `window L=0`).
- Run 8 improved that route only by re-timing it (about 2e-9).
- The start scan changed the start asteroid from 3765 to 1308, giving -11.396733.
- The last window search changed three visits, positions 23 to 25, from (8651, 5131, 6941) to (5131, 9221, 5303), giving -11.396779.

The window searches, the campaign and population runs 1 to 6 are therefore not ancestors of the final route. They did shape the code that found it. The parent of each individual route inside run 7 was not recorded. [U]

## 2. Final algorithm

"Final" means the code in `Z/`. Apart from default paths, its modules are identical to those in `W/src/`. `lns.py` was last edited at 02:54:55, just before run 7, and `nlp.py`, `search.py` and `memetic.py` earlier. Runs 7 and 8 and the last stage therefore used the delivered search code. [V]

**Problem form.** Choose a visiting order, arrival times and stays to maximize J, the smallest of the three material totals. Constraints are a refillable fuel tank and a 1827-day window.

### 2.1 Initialization

1. **Transfer table** (`table.py`). Covers the 7,809 asteroids of mass 0.3 or more and departures every 2 days. It stores 48 targets per entry (14, 8, 14 and 12 for types 0 to 3). A linearized relative-motion filter tests 12 flight times from 3 to 31 days. Exact zero-revolution Lambert arcs then refine the candidates to 0.25-day steps.
2. **Price tuning** (`init_routes.py`). 14 iterations of a backward dynamic program over all table asteroids and dates, adjusting material and fuel prices. Final values: materials 0.3011, 0.4118, 0.2871; fuel 0.3342. Revisit penalties were set on 121 asteroids. [V: `prices.pkl`]
3. **Wide beam search** (`explore_beams.py`). Prices are drawn around fixed centres (0.293, 0.405, 0.302; fuel 0.35). Beam width is 2000, 4000 or 8000, with 2, 6 or 12 states allowed per asteroid and day. The best route of each setting enters a pool of at most 20.

### 2.2 Timing optimizer (`nlp.py`)

For a fixed visiting order, a primal-dual interior-point method sets all departure times, arrival times, mined amounts and fuel levels.

- It maximizes `F = (1-rho)*J + rho*(0.30*m0 + 0.40*m1 + 0.30*m2 + 0.0061*unused days + 0.34*final fuel)`. With rho = 0 this is the true objective J.
- Derivatives use finite differences with a 0.02-day step.
- It stops when the complementarity gap is below 1e-6 and residuals are below 1e-7, or after 80 iterations. The start scan uses 1e-8 and 120 iterations. A result that hits the iteration limit is still accepted if the gap is at most 1e-2 and residuals are at most 1e-3, and is then checked by the exact simulator.
- Its multipliers supply local prices for time, fuel and materials.

### 2.3 Local search (`lns.py`)

Each step removes a stretch of the route and rebuilds it.

1. Pick a random end visit, or the open end of the mission.
2. Pick window lengths: a maximum of 3, 5, 7, 9, 12, 16 or 22 visits (probabilities 0.13, 0.22, 0.22, 0.17, 0.13, 0.08, 0.05) plus shorter random ones. Tails use 2 to 17.
3. Run a backward dynamic program over the window, then a beam search of width 40, 100 or 250 guided by it.
4. Re-time up to 12 complete candidates per window length over the whole mission.
5. Accept the best by F, using simulated annealing with an exponential threshold.

Prices blend fixed nominal values with the route's own multipliers. The multiplier weight is `0.6*max(0, 1 - L/12)`, so windows of 12 or more visits use nominal prices only.

### 2.4 Population search (`memetic.py`)

| Operator | Description |
|---|---|
| Crossover | Joins the start of one route to the end of another: up to 28 joins per generation, at most 2 per ordered pair, beam width 150 |
| Stretch rebuild | Rebuilds a tail, head or middle (13 to 27 visits) with beam width 300 or 800 |
| Mutation | Re-anneals one existing route, also used when the other operators give no acceptable child |

- Stretch rebuild is tried with probability 0.4 and crossover with probability 0.51.
- Each child gets a short local search: 45 s in runs 7 and 8, or 67.5 s for mutation.
- Population size was 16 in run 7 and 30 in run 8. Only one route is kept per group sharing at least 85% of visits.
- The working rho is 0.25. Temperatures fall from 0.004, 0.008 or 0.010 (crossover, stretch rebuild, mutation) to 0.0012.

### 2.5 Final stage (`final_polish.py`, `finish.py`)

All unvisited asteroids are screened as start points and the 150 cheapest are fully re-timed. This was applied to 16 saved routes. The best then received two 420 s window searches (rho 0.35 to 0.02, temperature 0.006 to 0.0008), each followed by another scan.

### 2.6 Constraint handling

| Constraint | Handling |
|---|---|
| Each asteroid visited once | Enforced during route construction by blocked and visited lists |
| Fuel between 0 and 1 | Checked in the beam search; inequality constraints in the timing optimizer |
| Final arrival by day 1827, stay of at most 60 days, flight of at least 0.5 days | Inequality constraints in the timing optimizer |
| Safety margin | 1e-6 on fuel and final date |
| Any remaining violation | The exact simulator scores the route 0 |
| Stay of at least 1 day | **Not enforced by the optimizer**, only checked afterwards by `verify.py`. The shortest counted stay in the final route is 13.52 days |

### 2.7 Stopping criteria

Every search stage stops on a **wall-clock limit**, not on convergence or an evaluation count. The decision to end the experiment was a judgement: run 8 completed 63 generations with no better route. [V for the record, I for the reason]

### 2.8 Commands used for the stages that led to the final route

| Stage | Settings |
|---|---|
| Beams, version 1 | 420 s, seeds 11 and 12 |
| Beams, version 2 | 540 s, seeds 21 and 22 |
| Run 7 | `--time 1500 --tl 45 --seed 91 --size 16 --share 0.85` |
| Run 8 | `--time 1800 --tl 45 --seed 101 --size 30 --share 0.85` |
| Final stage | `finish.py 16 420 2 2001` |

These are in the chat history only. No run manifest was saved.

## 3. Principal difficulties and observable responses

1. **File access.** The shell could not reach `api.optimize.esa.int`. The evaluator and data were fetched with a web-reading tool instead. [C] The data file has 10,000 rows. [V]
2. **Unreliable fast arcs.** Some Lambert solutions for very fast or over-180-degree arcs were wrong or undefined. `astro.py` now rejects arcs over 180 degrees and non-converged solutions. A later check on 1,183 usable transfers found a maximum difference from pykep of 1.40e-07 m/s. [V: `/tmp/smoke.log`]
3. **Uninformative prices.** The first good route had unused time and was limited by the mass of one material, so its multipliers collapsed. [C] The rho term was added to the timing objective. The first search without it gained nothing; the first full run with it reached -10.938308. [V] Bugs were fixed in the same interval (a blocked window start and an empty window list), so the gain cannot be assigned to the rho term alone. [I]
4. **Valid routes scored as infeasible.** Converged schedules broke the fuel or date limit by about 1e-8. [C] The 1e-6 margin was added at 01:34. Zero-score rows fell from 11.09% (32,194 of 290,337) in the main window-search runs before the fix to 1.98% (23,768 of 1,202,214) in the population and final low-temperature runs after it. [V] The operators also changed, so this is not a controlled comparison. [I]
5. **Expensive look-ahead.** The window dynamic program dominated run time. [C] It was changed to use half the table columns (00:49) and to skip unreachable states (01:54).
6. **Crossover reproduced known routes.** Run 4 printed 16 generations and all were mutations. [V] The novelty rule was relaxed and stretch rebuilds were added.
7. **Poor long rebuilds.** In run 5, none of 33 printed generations used the new tail rebuild, although it was enabled. [V] The cause was judged to be local multipliers applied to long windows. [C] After long windows were switched to global prices, run 6 printed 11 tail rebuilds in 47 generations.
8. **Leftover worker processes.** Stopping a parent process left its workers running. Log times show the workers of runs 1, 2 and 3 all active from about 01:56 to 02:06, and those of runs 5 and 6 together from 02:27 to 02:37, on two cores. Throughput was 24 to 35 logged routes per second per worker in runs 1 to 3 and 83 to 86 in run 4. [V] Workers from different runs also wrote to the same population folder, so runs 1 to 3 are not separate experiments.
9. **Stagnation.** In run 6, eight further crossovers ended at the same -11.316059 route. [V] A second population was then started from beam routes only.
10. **Session interruption.** The session was restarted during run 7. The run continued and its log shows no gap. [V]
11. **Overwritten log.** This was not noticed during the experiment (section 6).

## 4. Abandoned or replaced approaches

| Approach | Replaced by | Recorded evidence |
|---|---|---|
| Window search using raw multipliers | Blended prices and rho term | No gain in 1,964 logged evaluations; both processes ended early [V] |
| Fixed rho = 0.3, with workers adopting each other's best route | Annealed rho and temperature | From the same two start routes: -11.0556 and -11.0966 before, -11.2151 and -11.0814 after. **Mixed:** one start improved and the other got worse. Run time also rose from 420 to 540 s [V] |
| Constant balance penalty in wide beams | Penalty growing with mission time | No difference in best score: -11.016952 in both versions [V] |
| Strong balance penalty (0.16) | Weights of 0.015 to 0.1 | Best with 0.16 was -10.3926, against -11.0170 with 0.03 or 0.06 [V] |
| Campaign rounds B and C | Crossover search | **Never ran.** Stopped after the four first cycles, so there is no performance evidence [V] |
| Shrinking the asteroid set by estimated value | Not adopted | Judged to save little [C]; the measurements are no longer available [U] |
| Continuing the first population | Second population, then merge | First population -11.316059 after several runs; second -11.386921 in one 1,500 s run [V]. The second also used improved operators, so this does not isolate the effect of restarting [I] |
| Merging as a source of improvement | Kept, but unproductive | 63 generations, no better route [V] |

No approach was tested with repeated seeds under equal conditions. The comparisons are observations from one evolving run, not controlled experiments. [I]

## 5. Generated files

### 5.1 Delivered files

| File | Purpose |
|---|---|
| `README.md` | Short description and results; needs the corrections in section 0 |
| `mine_the_belt_code.zip` | Code, evaluator, data and final solution |
| `evaluations.csv.zip` | Merged evaluation log, 1,520,238 rows |
| `best_solution_submission_format.json` | Final 30,000-entry decision vector; the authoritative solution |
| `best_schedule.csv` | Readable schedule of the final route |

### 5.2 Contents of `mine_the_belt_code.zip`

| File | Purpose |
|---|---|
| `mine_the_belt_official.py`, `data/spoc/mining/candidates.txt` | ESA evaluator and asteroid data |
| `astro.py`, `table.py`, `search.py`, `nlp.py` | Orbits and transfers, transfer table, route search, timing optimizer |
| `init_routes.py`, `explore_beams.py` | Price tuning and starting routes |
| `lns.py`, `campaign.py`, `memetic.py` | Local search, its driver, population search |
| `final_polish.py`, `finish.py` | Start scan and last stage |
| `evlog.py`, `package.py`, `verify.py`, `test_astro.py` | Logging, export, official check, pykep comparison |
| `solve.py`, `environment.yml` | One-command pipeline and dependencies |
| `README.md`, `best_schedule.csv`, `best_solution_submission_format.json` | Copies of the delivered files |

### 5.3 Workspace files that were not delivered

| File | Purpose |
|---|---|
| `W/cache/t[jtd]_7809_2_48.bin`, `H.npy` | Transfer table and value function |
| `W/cache/prices.pkl`, `beam_*.pkl`, `pool_[a-d].pkl` | Tuned prices and starting routes |
| `W/out/logs/*.csv` | Raw log parts per process |
| `W/out/*.log` | Console logs of the table, campaign and population runs |
| `W/out/best_*.pkl`, `milestone_*.pkl`, `fin_*.pkl`, `old/`, `pop*/` | Saved routes and populations |
| `W/out/t_start.txt`, `t_opt_start.txt`, `timeline.txt` | Recorded timestamps |
| `W/deliver/results/best_history.csv`, `evaluations.csv` | Score history and uncompressed log |
| `W/src/dbg*.py`, `prof_*.py`, `test_*.py`, `explore.py`, `extract_official.py`, `timing.py`, `make_readme.py` | Diagnostics, tests and report helpers |
| `/tmp/smoke/`, `/tmp/smoke.log` | Reduced software test |
| `/tmp/search_old.py`, `/tmp/lns_old.py` | Two earlier code versions |

### 5.4 What is needed for reproduction

- **To confirm the final score:** `mine_the_belt_official.py`, `candidates.txt`, `best_solution_submission_format.json`, and Python with pykep 2.6. `verify.py` is a convenience. All were delivered.
- **To re-run the delivered method:** the Python modules, evaluator and data in the archive. The table, prices and starting routes are regenerated.
- **To retrace the actual path to this route:** also `pool_a.pkl` to `pool_d.pkl`, the transfer table, the commands in section 2.8 and the workspace snapshots. These were not delivered, and even with them an identical route is not guaranteed (section 7).

## 6. Completeness of the evaluation logs

**Assessment: `evaluations.csv` is a large but incomplete subset.** It is neither every objective evaluation of the experiment nor only those of the final algorithm.

**What a row is.** One complete route after timing optimization, with its true J from the internal simulator. Evaluation numbers were assigned afterwards by sorting completion times across parallel processes.

**What it contains.** [V]

| Subset | Rows |
|---|---|
| Final code: runs 7 and 8 and the last stage | 502,087 |
| Earlier window searches, campaign and population runs | 992,840 |
| Wide beams, versions 1 and 2 | 16,800 |
| First three beams | 1,200 |
| Debugging and profiling | 7,304 |
| ESA evaluator checks | 7 |
| **Total** | **1,520,238** |

Of these rows, 995,246 routes are distinct and 56,654 rows have score 0, meaning the timing optimizer failed or the schedule was infeasible. These two causes are not distinguished.

**What is missing.**

| Missing evaluations | Number | Basis |
|---|---|---|
| Start scans overwritten in `finish.py` | 2,567 | 18 scans of 151 routes used one file name, opened in overwrite mode. Only the last 151 rows survive in `final_4069.csv` [V: code and file; the count of 18 is from the chat output] |
| Reduced software test | 37,350 logged separately, plus 755 overwritten | `/tmp/smoke/out/logs/`; the same overwriting applies to 5 of its 6 scans |
| Diagnostic re-timings without logging | about 260 | Counted from the scripts, assuming each ran to completion [I] |
| Timing tests on toy routes before logging existed | 16 in the completed run, plus an unknown number in a failed first run | `test_nlp.py` [U] |
| Unlogged calls to the ESA evaluator | about 15 | Counted from the commands in the chat [I] |

The overwritten rows include the very last re-timing, which gave the full-precision final value. The same route appears in the log at six decimals (evaluation 1,475,879) and again as an ESA evaluator check.

**Never logged, by design.** Partial routes in the beam search, dynamic-programming values, single transfers, and the iterations inside each timing optimization. If a publication defines an objective evaluation at that level, this log cannot supply the count. [U]

**Integrity of the rest.** Row counts match the printed counters for the four campaign workers, runs 7 and 8, and the two last window searches. The interrupted runs 1 to 6 printed no final counter, so they cannot be checked the same way. No log part ends in a truncated line.

## 7. Limitations affecting reproducibility

1. **Wall-clock dependence.** Time limits and annealing schedules follow elapsed time, so results depend on CPU speed and load.
2. **Parallel interaction.** Workers share a population folder asynchronously. Fixed seeds do not make the run deterministic.
3. **One run only.** There are no repeated full runs, so there is no estimate of variance or success rate.
4. **Pipeline mismatch.** `solve.py` uses one population with different time settings. It was never run in full. Only the reduced test was run (asteroids of mass 0.75 or more, 590 s, -10.791039). The 2.1 h full run time is an estimate.
5. **Code history.** No version control was used. Earlier versions survive only as chat edits and two files in `/tmp`. Wide beams version 1 used an earlier beam formula, so its pools cannot be regenerated exactly with the delivered code.
6. **Undelivered inputs.** Starting pools, table, raw logs and snapshots exist only in a temporary workspace.
7. **Lost console output.** The output of price tuning, beam version 1, early local searches, profiling and diagnostics was not saved, so some design reasons rest on chat statements only.
8. **Environment.** Used: Python 3.11.18, pykep 2.6.4, numba 0.68.1, llvmlite 0.50.0, numpy 2.4.6, scipy 1.17.1, on 2 cores of an Intel Xeon at 2.30 GHz with 15 GB of memory. `environment.yml` leaves numpy, scipy and matplotlib unpinned, and was not itself tested by building a new environment from it. Compiled fast-math code may give small differences on other processors.
9. **Hand-set constants.** Nominal prices, beam widths, schedules and thresholds were set by hand. No systematic tuning study exists.
10. **Time accounting.** Optimization (3 h 22 min 58 s) is the union of periods between each process's first and last logged evaluation, excluding debugging and official checks. Research was 6 min 16 s. Implementation (44 min 08 s) is the remainder of the total, 4 h 13 min 22 s. Some coding overlapped with optimization.
11. **Authorship.** The code, design decisions and this report were produced by an AI model (Claude Opus 5.5) in one interactive session. The report is therefore not an independent audit. Only official ESA pages were fetched for the challenge [C], but prior exposure to related material in the model's training data cannot be ruled out. [U]
12. **Optimality.** The method is heuristic, and no valid bound on the optimum was established.

**Input file hashes (SHA-256)** [V]

- `mine_the_belt_official.py`: `51cc148f83585066d2202d4fc18e44484013076acac24931aff53176ca26c892`
- `candidates.txt`: `3f11d48047989efc28d1a7a3faa900a6706ee860e4aa9fd515974f05da784df3`
- `best_solution_submission_format.json`: `c2ec5492ec0fd0c8ed5efda194790d2eeda9c6fb7e0d2d8c263826f235679a06`

# Retrospective report: ESA SpOC "Delivery Scheduling" optimization experiment

Prepared 20 December 2026 from saved files and the conversation history. No optimization, scoring or code change was performed for this report. The checks were limited to reading, counting, text matching and hashing existing files.

**Evidence labels**

- **[V]** Verified: read from a saved file while preparing this report.
- **[C]** Conversation only: stated or visible in the chat at the time, but not preserved in a file. Many early command outputs are no longer visible in the conversation, so these items cannot be re-checked.
- **[I]** Interpretation made in retrospect.
- **[U]** Uncertain or unavailable.

**Conventions.** Clock times are CET, 18-19 December 2026. "T" is seconds since the first optimization run (21:23:39), the same clock as the logs. "LP value" is the linear-relaxation upper bound for a fixed station order and fixed windows. "Score" is the minimum mass of a complete schedule; the official fitness is its negative. Unless stated otherwise, paths refer to the experiment workspace (`src/`, `runs/`, `work/`, `final/`).

## Summary

- Best score: **9.593933**; official fitness -9.593932 with all constraints satisfied (`solutions_log.csv`, row 659) [V].
- It was found at T = 14,047 s (01:17:46) by branch-and-price on one window pattern (`runs/pbp.sol`, `runs/sA935_1.jsonl`) [V].
- The public leaderboard's top entry was displayed as -9.594. Its unrounded value is unknown [U].
- The work was carried out by an AI model (Claude Opus 5.5) on 2 CPU cores. The user supplied the task and asked one progress question during the run, but no algorithmic input [C].
- The logs are a **subset** of all evaluations: broader than the final algorithm, but not complete (section 6).

## 1. Chronology of approaches

| Clock | T (s) | Approach | Recorded outcome |
|---|---|---|---|
| 21:20-21:23 | before 0 | Official materials read, data profiled | `timing.log` [V] |
| 21:23-21:24 | 0-65 | Simulated annealing (SA) over station order and cut times, scored by LP value | Best LP 9.466 and 9.360 (`log_s1`, `log_s2`) [V] |
| 21:25-21:30 | 92-407 | SA with dual-bound screening; two starting temperatures; reheating of good schedules | Best LP 9.566 (`log_s11`), 9.510 (`log_s12`); reheating did not improve on its 9.566 start (`log_s21`) [V] |
| 21:31-21:40 | 455-1,008 | Parallel tempering (PT) and one long SA, run side by side | PT 9.63195 (`log_pt41`), SA 9.562 (`log_s51`) [V] |
| 21:40-22:05 | 1,014-2,514 | Two further PT runs | LP 9.63258 and 9.63285, same station order as the first (`pt42.out`, `pt43.out`) [V] |
| to 22:03 | 1,100-2,374 | First integer stage: SA on real assignments (48 runs), then a first integer PT (4 runs) | Best score 9.586577 (`int_test.sol`) [V] |
| about 21:52 | [U] | HiGHS MIP on one fixed window set, 100 s limit | Score 9.584, upper bound about 9.610 [C] |
| 22:06-22:10 | 2,580-2,805 | Integer PT on 12 schedules | Best 9.586863 (`int_a.sol`, `int_b.sol`) [V] |
| 22:13 | about 2,984 | CP-SAT with movable windows, 150 s limit | 9.586863, no improvement (`cpsat.sol`) [V]; bound about 9.616 [C] |
| 22:15-22:46 | 3,131-4,961 | PT with guided ejection chains; penalty-shape and parameter benchmark; window-edge move | 9.591461 at T = 3,778 (`bench_a.sol`) [V] |
| 22:50-22:57 | 5,090-5,210 | Harvesting of single-station "loads"; depth-first recombination (`master.cpp`) | No complete solution found (`m1.txt`) [V] |
| 22:59-00:10 | to about 9,980 | Branch-and-price over the pool, exact pricing, dual tie-break, window-edge branching; 60 more tempering starts | No improvement; tempering best 9.586577 (`bp1.txt`, `bp2.txt`, `pB1.sol`, `pB2.sol`) [V] |
| 00:10-00:45 | 10,009-12,101 | Fixed-window tuning (120 runs); enumeration of window patterns; scan of 305 patterns | Best still 9.591461 (`tmp_t1.sol`, `tmp_t2.sol`, `mA0.sol`, `mA1.sol`) [V] |
| 00:47-01:16 | 12,664-13,980 | Branch-and-price per window pattern at target 9.5946; pricer repaired at 01:09 | 2 of the first 101 patterns left open; 84 patterns of other orders ruled out [V] |
| 01:17 | 14,047 | Same method at target 9.5935 | **9.593933** [V] |
| 01:25-02:16 | 14,631-17,554 | Search for anything at or above 9.593934 | None found [V] |
| 02:16-03:39 | to 22,591 | Free-window exact search, packaging smoke test, wider variants of other orders | None found [V] |
| 03:39-03:42 | | Search stopped, logs and report built | `timing.log` [V] |

## 2. Final algorithm

There was no single program run that produced the result. "Final algorithm" here means the stages that led to it. `run.py` is a later consolidation of them and was never run at full length.

**Stage A: outer search (`outer_pt.cpp`) [V from code]**

- *Initialization:* random station order; cuts at 12.0, 18.1, 24.2, ... days.
- *Objective:* LP value from a custom interior-point solver (`lp.hpp`).
- *Operators:* move one cut (34%), move two adjacent cuts (12%), shift all cuts between two positions (12%), or change the order (42%). Order changes are swaps (45%), insertions (35%), segment reversals (10%) and 3-cycles (10%). The cut step has standard deviation min(1500, 40 + 12000 x temperature) ms.
- *Acceptance:* Metropolis rule, with neighbouring-temperature exchange after every 60 proposals per replica. Up to 6 stored dual vectors give a quick upper bound that rejects candidates before the LP is solved.
- *Settings [V for counts, C for temperatures and time limits]:* seeds 41, 42, 43; 10, 10, 12 replicas; temperatures 0.006-0.1, 0.005-0.07, 0.005-0.09; 480, 1,500, 1,500 s.

**Stage B: window patterns (`enum_modes.cpp`).** For each good order, boundary positions within +-2 days of the reference cuts were enumerated, using only opportunities with reduced cost below 0.008. Patterns with LP value of at least 9.618 were kept: 305 + 74 + 16 + 1 = 396 over four orders (`modesA.txt`, `modesB.txt`) [V].

**Stage C: integer tempering and load harvesting (`int_chain.cpp`) [V from code]**

- *Initialization:* each asteroid takes the option with the largest LP weight, or stays unassigned.
- *Energy:* sum over the 36 station-material pairs of max(0, Z - mass)^2.
- *Local search:* ejection chains of up to 5 insertions. An asteroid is inserted into a station, and one whose removal keeps that station's energy low is pushed out. The chain continues until it returns to the starting station, ends unassigned, or stops. The whole chain is accepted or rejected by a Metropolis test.
- *Window-edge move:* a chain may evict the asteroid that blocks a window edge. In the final scan windows were fixed, so this move could not trigger [I, from code].
- *Final-scan settings [C, consistent with `mA0.out` and `mA1.out`]:* seeds 401 and 402; 10 replicas; temperatures 1e-4 to 3e-3; 10 s per pattern; options with reduced cost below 0.01; Z at least 9.5946.
- *Harvesting:* single-station loads reaching 9.5946 in all three materials were stored. `reduce_pool.cpp` then removed dominated loads.

**Stage D: exact search per pattern (`pattern_bp.py`, `pricer.cpp`) [V from code]**

- *Question answered:* for a target Z, can 12 disjoint loads, one per station, all reach Z?
- *Master problem:* LP maximizing the number of stations covered, solved with HiGHS (dual simplex, one thread).
- *Pricing:* pool first (25 loads per station per round), then exact depth-first enumeration (40 loads per station, limit 30 million nodes per call).
- *Pruning:* a node is discarded when its Lagrangian bound is below 12 - 1e-6.
- *Branching:* on "asteroid a goes to station s", choosing the fractional value closest to 0.7; depth-first, "yes" branch first. This stage uses no random numbers.

**The winning run [V]:** pattern `23469 30731 38215 43812 48535 53208 57326 61358 65291 69581 72701` (cut times in ms), target 9.5935, 23 nodes, 206 LPs, 43.1 s. Its input pool held 959,032 distinct loads. Text matching shows where the solution's 12 loads came from:

| Origin | Stations |
|---|---|
| Harvested by integer tempering; present in saved pools from 22:50 onward | 2, 3, 9, 10, 11, 6, 1, 12 |
| Generated by the exact pricer in earlier exact-search runs | 4, 5, 8 |
| Generated by the exact pricer during the winning run | 7 |

**Constraint handling [V from code]**

| Constraint | Handling |
|---|---|
| Each asteroid used once | One state per asteroid in tempering; one packing row per asteroid in branch-and-price |
| Valid opportunity | Only database entries can be selected |
| More than 1 day between windows | Hard rule of at least 1.001 days; slightly stricter than the evaluator, which accepts exactly 1 day |
| Arrivals inside windows | Windows are set to the first and last assigned arrival |
| Unassigned asteroids | Written with station 0 (40 of 340 in the final solution) |

The search stages computed masses with their own code. The official evaluator was used only to score complete schedules afterwards, not inside the search loops.

**Stopping criteria.** Every stage stopped on a time limit, a node limit, or exhaustion of its search tree. The experiment as a whole had no convergence criterion: the last searches were stopped manually at 03:39, after the user asked why it was taking so long [C].

**Use of the leaderboard.** The targets 9.5946 and 9.5935 were chosen from the leader's displayed score of 9.594 [C]. The public ranking therefore influenced the search, although no competitor solution or method was consulted [C].

## 3. Principal difficulties and observable changes

| Difficulty | Evidence | Change made |
|---|---|---|
| Workspace could not download from ESA's server | `dl/` is empty [V]; block reported in chat [C] | Files fetched through a web-reading tool; working copies match the fetched text by SHA-256 [V] |
| Outer search stuck in different basins | SA runs ended between LP 9.36 and 9.57 [V] | SA replaced by parallel tempering |
| Large gap between LP value and real score | 9.633 against about 9.59 [V]; making one station integer lowered the bound by about 0.002-0.007 for the best order (`r0.txt`) [V] | Dedicated integer stage, later exact search |
| Integer tempering returned the same values repeatedly | 9.591461 occurs 19 times in `solutions_log.csv` [V] | Window patterns separated, loads harvested and recombined |
| Depth-first recombination too slow | 6 restarts in 102.6 s, maximum depth 8 of 12 (`m1.txt`) [V] | Replaced by branch-and-price |
| Sampled pool incomplete | Enlarging the pool changed which targets could be excluded [C] | Exact pricer added |
| Free-window LPs slow | 339 of the first 373 s spent in LPs (`bp2.txt`) [V] | Window-edge branching, then fixed-pattern search |
| Pricer bound too weak for station 2 | 530 truncated calls on one pattern (`pbp_resL1.jsonl`) [V] | Subgradient step replaced by an ellipsoid method at 01:09 |
| Memory exhaustion and restarts | Out-of-memory notice at 03:26 [C]; four resume markers in `timing.log` [V] | Checkpoints and a smaller pool for one worker |
| Resume-logic error skipped a search at least twice | Empty `pL1.cols` (01:43:21) and `pM1.cols` (01:52:14) [V] | Separate result files. One core was idle for roughly 17 min by file times [I] |

## 4. Abandoned or replaced approaches

**Outer search (best LP value) [V]**

| Approach | LP solves logged | Best LP |
|---|---|---|
| SA, all seven logs | 3,495,437 | 9.566 |
| of which one long SA (`log_s51`) | 1,402,293 | 9.562 |
| Parallel tempering (`log_pt41`), same start time | 1,226,350 | 9.632 |
| Parallel tempering, all three logs | 5,857,143 | 9.633 |

The side-by-side comparison is one run of each method, so it is indicative only [I].

**Integer stage (scores) [V]**

| Approach | Runs | Mean | Best | Fate |
|---|---|---|---|---|
| Integer SA (`int_sa.cpp`) | 48 | 9.5638 | 9.586577 | Replaced |
| Integer PT, random swaps (`int_pt.cpp`) | 16 | 9.5742 | 9.586863 | Replaced |
| CP-SAT | 1 | - | 9.586863 | Not continued |
| Ejection-chain PT, movable windows, first 14 runs | 14 | 9.5793 | 9.586863 | Developed further |
| Ejection-chain PT, 60 diverse starts (`pB1`, `pB2`) | 60 | 9.5783 | 9.586577 | Replaced by pattern scan |
| Ejection-chain PT, 305 fixed patterns (`mA0`, `mA1`) | 305 | 9.5643 | 9.591461 | Kept as load generator |

These groups used different schedules, time limits and settings. The means are not a controlled comparison.

**Ejection-chain benchmark, 8 runs of 30 s each (`work/b1_*.txt`, `b2_*.txt`) [V]**

| Setting changed from the baseline | Mean | Best |
|---|---|---|
| Baseline: squared penalty, offset 0.01, 10 replicas | 9.57939 | 9.591461 |
| Offset 0.02 | 9.57816 | 9.584226 |
| Cubic penalty (temperature range also changed) | 9.57481 | 9.580655 |
| Fourth-power penalty, offset 0.01 (12 replicas, other temperatures) | 9.57383 | 9.580655 |
| Fourth-power penalty, offset 0.02 (12 replicas, other temperatures) | 9.56287 | 9.580655 |
| Maximum temperature 0.002 | 9.57904 | 9.584400 |
| 6 replicas | 9.57664 | 9.586577 |
| Tighter options (reduced cost 0.012, window slack 300 ms) | 9.58157 | 9.586863 |
| Maximum chain length 3 | 9.57954 | 9.586863 |
| Window-edge move added | 9.57620 | 9.586577 |
| Window-edge move, reduced cost 0.012 | 9.58074 | 9.584394 |

With 8 runs per setting, most of these differences are probably within noise [I]. The window-edge move showed no clear benefit but stayed in the code.

**Exact and recombination methods**

- `master.cpp`: no complete solution in its one saved transcript [V].
- `branch_price.py`: over the first pool it ruled out 9.598 in about 4 s and 9.5946 in under 4 minutes [C]; the transcript was overwritten [U].
- Free-window search on sampled pools: ruled out 9.600, 9.598 and 9.597, and timed out at 9.596 and 9.5946 (`bp1.txt`, `bp2.txt`) [V]. These exclusions hold only for those pools.
- Dual tie-break: tested and then disabled; its output was overwritten [U].
- Free-window search with exact pricing at 9.593934: stopped unfinished, with 9 open nodes in its last checkpoint (`ckG2.json.part0`) and 10 branches closed without strict proof (`global_*.txt`, `global2_*.txt`) [V]. The transcript of its first 60 nodes was not saved [U].

**Coverage of the exact search [V].** At target 9.593934 or lower, 395 of 396 patterns have a "ruled out" record. The exception has LP value 9.618006. For the winning pattern, the first 30 nodes included one branch closed without strict proof. Of 2,206 wider variants, 80 were ruled out, 8 left open and the rest not run. The exact search has no independent certificate, so these records support near-optimality but do not prove it [I].

## 5. Generated files

**Delivered files**

| File | Purpose | Needed for the final solution? |
|---|---|---|
| `best_solution.json` | Decision vector in ESA format | **Yes**: this is the solution |
| `delivery-scheduling-code.zip` | Code, official files, small logs | **Yes**, for checking or re-running |
| `solutions_log.csv` | 659 complete schedules with official scores | No; row 659 duplicates the solution |
| `patterns_log.csv` | 677 exact-search decisions | No; evidence for section 4 |
| `schedules_log_part1` to `part6.csv.gz` | 9,352,580 outer-search LP evaluations | No |
| `REPORT.md` | Report written at the end of the experiment | No |

**Inside the zip**

| Path | Purpose |
|---|---|
| `run.py` | Consolidated pipeline; `--verify-only` re-scores the solution |
| `src/lp.hpp`, `outer_pt.cpp`, `enum_modes.cpp`, `int_chain.cpp`, `reduce_pool.cpp` | Stages A to C |
| `src/pattern_bp.py`, `exact_bp.py`, `pricer.cpp` | Stage D and the free-window search |
| `src/prep_data.py`, `official_eval.py`, `build_logs.py` | Data conversion, official scoring, log assembly |
| `src/outer_sa.cpp`, `exploratory/*` | Replaced methods, kept for traceability |
| `official/*` | ESA evaluator, database and submission helper |
| `results/*` | Solution, readable solution table, two logs, timestamps |

**Workspace files that were not delivered**

| Files | Purpose |
|---|---|
| `runs/*.cols` | Load pools |
| `runs/*.sol`, `*.jsonl`, `log_*.csv.gz`, `*.out`, `*.counts` | Raw run records behind the CSV logs |
| `runs/ck*.json*` | Search checkpoints |
| `work/*` | Pattern lists, benchmark output, scratch scripts (including the CP-SAT and HiGHS MIP scripts), compiled programs |
| `/tmp/qt/out` | Smoke-test output |

**What is needed for each level of reproduction**

1. *Check the score:* `best_solution.json`, `official/udp_official.py` and `candidates.txt`, with `run.py --verify-only`. The delivered zip is sufficient.
2. *Repeat the winning run:* also `pattern_bp.py`, `exact_bp.py`, `pricer.cpp`, the pattern line from section 2, and six pool files (134 MB in total): `pool_red2.cols`, `pG.cols`, `pH1.cols`, `pH12.cols`, `pI0.cols`, `pI1.cols`. **The pool files were not delivered.** Their combined distinct count equals the 959,032 loads reported by the winning run (`sA935_1.txt`) [V].
3. *Rediscover the solution from scratch:* `run.py` and `src/`. Whether this reaches 9.593933 is untested [U].

## 6. Completeness of the evaluation logs

**Assessment: some other subset.** The logs include abandoned methods as well as the final ones, so they are broader than "final algorithm only". They do not contain all evaluations made during the experiment.

| Evaluation type | Logged? | Amount |
|---|---|---|
| LP values in the outer search, SA and PT | Yes, except a lost tail of one run (seed 11) | 9,352,580 rows: 7,321,809 LP values and 2,030,771 bounds at rejection [V] |
| Outer candidates rejected by the quick bound | Count only | At least 11,063,314 [V] |
| Best schedule of each saved integer run | Yes | 659 rows: 48 SA, 16 first PT, 593 ejection-chain PT (305 from the final scan), 1 CP-SAT, 1 branch-and-price [V] |
| Moves proposed inside integer SA and PT | No, only totals per run | 181,827,228,160 proposals; many were discarded before a full energy calculation [V] |
| Intermediate best schedules within a run | No | [U] |
| Exact-search decisions per pattern | Yes | 677 rows, summarizing 33,945 LPs and 1,822 nodes [V] |
| Free-window exact search | Not in the CSVs; partial transcripts in `work/` | [U] for the full count |
| LPs solved while enumerating patterns | No | Count not saved [U] |
| HiGHS MIP calibration | No | Output not preserved [U] |
| Smoke test | Not in the CSVs | 322,116 LP rows, 9 schedules, 24 pattern decisions in `/tmp/qt/out` [V] |
| Calls to the official evaluator | No call counter | [U] |

Points to note when using the logs:

- Only `solutions_log.csv` contains the official objective. Its official scores were calculated when the log was assembled, not during the search.
- Values in `schedules_log` are relaxation bounds, not scores of feasible solutions.
- `elapsed_s` in `solutions_log.csv` is when a run ended, not when its best schedule was found. The CP-SAT row uses a file timestamp.
- `solutions_log.csv` does not record temperatures, replica counts or program version, and labels the 48 SA runs "integer tempering".
- `patterns_log.csv` contains 101 early decisions made with the weaker pricer and no proof tracking (`proof_complete` = no).

The original request was for a log of every evaluated solution. That was not met in the literal sense.

## 7. Limitations affecting reproducibility

1. **Time-based stopping.** Most stages stopped on wall-clock limits, often with two jobs sharing two cores. Integer SA also tied its temperature to elapsed time. The same seed may therefore give a different result.
2. **No version control.** Source files were edited in place. Earlier versions of `int_chain.cpp`, `exact_bp.py`, `pattern_bp.py`, `pricer.cpp` and others were overwritten. `pattern_bp.py` was last changed at 02:00, after the winning run, so the exact file used is not preserved [V].
3. **Parameters spread across the conversation.** Many settings exist only in the commands issued in the chat. The mapping of runs to settings in section 4 relies on command order, seeds, run lengths and matching run counts.
4. **Missing inputs.** The six pool files needed to repeat the winning run are only in the temporary workspace.
5. **Consolidated pipeline untested at full length.** Only `run.py --quick` was completed (467 s, score 9.526191) [V]. `run.py` also differs from the experiment: it builds its pool only from its own scan and search, and its starting target (best LP minus 0.0382) was calibrated on this instance.
6. **Tuning on a single instance.** All settings were adjusted on the instance being solved, with few repeats. No claim about general performance is supported.
7. **Hardware and compiler dependence.** Programs were compiled with `-march=native`, mostly with `-ffast-math`, on an Intel Xeon at 2.10 GHz with AVX-512. Floating-point paths may differ elsewhere.
8. **Software versions.** The workspace now has Python 3.13.18, NumPy 2.5.3, SciPy 1.18.1, HiGHS (highspy) 1.16.1, OR-Tools 9.15.6755 and g++ 13.3.0 [V]. Versions were not recorded during the experiment, and `requirements.txt` gives only minimums and omits OR-Tools.
9. **Timing breakdown partly unverifiable.** The total of 6 h 22 min follows from timestamps [V]. The 5 h 24 min for optimization combines 12,565 s from logs with 6,902 s entered from printed durations and time limits, some of which can no longer be checked.
10. **Incomplete optimality evidence.** See section 4. Other station orders were explored only heuristically.

**Corrections to earlier statements**

- The chat said that trimming the load pool "backfired". The empty output file and the missing run record show that this run was skipped by the resume-logic error, so **the trimmed setting was never tested** [V].
- The chat said 98 of the first 100 patterns were ruled out at 9.5946. The files show 99 of 101 [V].
- `REPORT.md` refers to about 182 billion "incremental moves". These are proposals, not completed evaluations.
- `REPORT.md` does not mention that the search targets were chosen using the leaderboard score.

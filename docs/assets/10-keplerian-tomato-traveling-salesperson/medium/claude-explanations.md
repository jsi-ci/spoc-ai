# Retrospective report: optimization experiment on the ESA SpOC 4 Keplerian Tomato Traveling Salesperson problem

Experiment date: 21 December 2026. Report written the same day, after the experiment ended. No optimization, objective evaluation or change to the experimental files was made for this report; it relies on reading stored files and the conversation record.

## 0. How to read this report

**Evidence labels**

- **[V]** Verified from a file that still exists (code, log, CSV, timestamp).
- **[T]** Verified only from console output kept in the conversation transcript. No separate file exists.
- **[I]** Retrospective interpretation. Plausible, but not tested as a hypothesis.
- **[U]** Uncertain or unavailable.

**Conventions**

- Clock times are Central European Time (UTC+1). The recorded start is 08:59:42 (`work/phases.csv`).
- Paths beginning with `work/`, `logs/` or `solutions/` are in the workspace `/home/claude/kttsp`. Most of these files are **not** in the delivered archive `kttsp_solutions.zip`. Paths beginning with `src/`, `small/`, `medium/` or `large/` are in the archive.
- "Table score" means a finish time computed from precomputed lookup tables. "Official score" means the value returned by ESA's evaluator.

**Who did the work.** An AI assistant (Claude Opus 5.5, Anthropic) wrote and ran the code through tool calls. The conversation record shows two interruptions in which the session process restarted. The assistant's decisions between runs were part of the search process and are not reproducible as an algorithm.

**Final results [V]** (`small/solution.json`, `medium/solution.json`, `large/solution.json`, `work/verify_final.txt`)

| Problem | Tomatoes | Official score (days) | Best leaderboard entry read at about 09:00 | Estimated rank |
|---|---|---|---|---|
| Small | 49 | 111.756015 | 101.209 | 6 of 17, tied with four entries at 111.756 |
| Medium | 181 | 144.705559 | 146.402 | 1 of 16 |
| Large | 1,051 | 238.095718 | 272.712 | 1 of 12 |

Ranks are estimates. Nothing was submitted, and the leaderboards were not read again at the end.

## 1. Chronological summary of the approaches attempted

### 1.1 Common foundation (09:00 to 09:53)

1. The official pages, evaluators and instances were read, and pykep 2.6.4 was installed. The marker `implementation_start` is at 09:05:22 [V].
2. A fast Lambert solver and "earliest-arrival tables" were written: for a pair of tomatoes and a departure time, the earliest feasible arrival. Waiting is free, so for a fixed visiting order and fixed exception legs, taking the earliest arrival at each step gives the earliest finish. The search therefore works on the order and on the placement of the exception legs [V: `src/kernel.py`, `src/tables.py`].

### 1.2 Small

| Time | Approach | Recorded outcome |
|---|---|---|
| about 09:09 to 09:13 | Label-setting search (dynamic programming with a beam limit) on first tables | 103.756 table score, **invalid**: the tables contained false transfers from the assistant's own solver [T] |
| about 09:16 | Same search, tables confirmed with a robust solver | 114.915 [T] |
| 09:18 to 09:35 | Exception tables rebuilt with longer flights | 114.915, unchanged [T] |
| 09:35 to 09:40 | Search without component pruning; independent simulated annealing (8 runs of 1.5 million moves) | Unpruned search lost all tours under its beam limit. Annealing reached 114.915 in 2 of 8 runs; the others gave 122.29 to 187.10 [T] |
| 09:53:44 | Final solver version, first official scoring | 114.915008 [V: `small/evaluations.csv`, row 1] |
| about 16:04 | Late check with regular flights up to 9 days instead of 6 | 111.756, showing that the earlier cap had been too tight [T] |
| 16:06 to 16:20 | Flights up to 38 days, multi-revolution exceptions, longer low-orbit flights, optimistic window edges | 111.756 in every variant [T] |
| 16:20:24 | Final official solution | 111.756015 [V: row 4] |

### 1.3 Medium

| Time | Approach | Recorded outcome |
|---|---|---|
| about 10:17 to 10:23 | Annealing from noisy inclination order, start temperatures 1.5 and 0.6 | Eight results shown, table scores 168.43 to 220.05; none could be scheduled exactly [T] |
| 10:23 to 10:30 | Annealing from cleaner order, start temperatures 0.30 and 0.12 | Six runs, 175.02 to 220.34; none schedulable [V: `work/m1.log`, `work/m2.log`] |
| 10:30 to 10:35 | Beam search, width 3,000, then 20,000, then 60,000 | Best 152.442 [V: rows 7 to 40] |
| 10:35 to 10:41 | Annealing from beam results | 148.347594 [V: row 42] |
| 10:42 to 11:00 | Automated beam and annealing loop, width 60,000 | No improvement [V: `work/loop1.log`] |
| 11:01 to 11:26 | Same loop, width 300,000, seed 2 | 146.466116, then **144.705559** at 11:09:18 [V: rows 98 and 104] |
| 11:40 to 11:46 | Window re-optimization (LNS) from stored solutions | Reached 144.705559 again, no improvement [V: `logs/medium_evaluations_lns1.csv`] |
| 15:07 to 15:32 | Loop with seed 7, then LNS | Loop best 148.347594; LNS 144.705559 [V] |
| 16:20 to 16:49 | Regular-flight cap raised from 5 to 12 days, then LNS and loop with seed 8 | LNS 144.705559; loop best 148.347594 [V] |

### 1.4 Large

| Time | Approach | Recorded outcome |
|---|---|---|
| 10:42 to 11:20 | Table construction; the general beam on a first section | All six runs dead-ended [T] |
| 11:10 to 11:39 | Beam with a phase-sweep rule for clusters, plus annealing, on the first section | 27 completed runs, 114.04 to 127.38 (partial tour) [T]; width 300,000 gave 112.47 [T] |
| about 12:12 to 12:21 | Single beam for most of the tour | Dead ends; repaired tours above 2,600 days [T] |
| 12:22 to 12:37 | Staged construction: first half, then the 90° low cluster spliced in | 133.50, then 140.76 (partial tours) [T; arrays in `work/stA_1.npy`, `work/stB_1.npy`] |
| 12:37 to 13:00 | Extension through the second half; two runs of about 8 minutes produced no tour before fixes | First complete tour, **263.206431** [V: row 1] |
| 13:18 to 13:21 | Repeated re-sweeps of the last high cluster | 53 runs, partial finish 247.17 to 256.03, against 255.58 before [V: `work/h1.log`, `work/h2.log`; T for 255.58] |
| about 13:22 to 13:37 | Re-sweep operator combined with window LNS | **254.210726** [V: row 14] |
| 13:38 to 14:55 | Rebuild of the whole second chain, with longer chain flights (4.5 instead of 2.5 days) | 248.825585 valid; 243.181 found but invalid with six exceptions [V: rows 17 and 18] |
| 15:00:02 | An earlier front section joined to the improved back half | **243.181427**, valid [V: row 20] |
| 15:00 to 15:07 | Rebuild of the first chain | 73 rebuilds, 62 of them ending at 100.582; reference 100.47; no gain [V: `work/F1.log`, `work/F2.log`] |
| 15:07 to 15:56 | General refinement, seeds 11, 12 and 13 | 241.012916, 240.802711, **238.267456** [V: rows 32, 34, 35] |
| 16:28 to 16:49 | General refinement, seed 14 | **238.095718** at 16:32:34 [V: row 38] |

## 2. The final optimization algorithm

There is no single algorithm for all three problems. They share a foundation and differ in the search. Parameters below are read from the archived code [V].

### 2.1 Shared foundation

- **Transfer solver** (`src/kernel.py`). Izzo's Lambert formulation with Householder iterations. A vectorized version proposes transfers and a scalar version confirms them. The scalar version discards any root whose flight-time equation is not satisfied to a relative 1e-9.
- **Earliest-arrival tables** (`src/tables.py`). For each usable ordered pair, one table for ΔV ≤ 100 m/s and one for ≤ 600 m/s, on a uniform grid of departure times. Values are interpolated within a window and are conservative where a window closes.
- **Exact scheduling** (`polish` in `src/common.py`). The chosen order is retimed with continuous times by scanning, bisection to 1e-11 days and step halving.
- **Scoring** (`check` in `src/common.py`). ESA's unmodified `fitness`, the bounds, and the strict solver's ΔV for each leg.

### 2.2 Constraint handling

| Constraint | Handling |
|---|---|
| Each tomato visited once | By construction: orders are always permutations |
| Leg departs after the previous arrival | By construction: earliest-arrival timing |
| ΔV ≤ 100 or 600 m/s | By table; exact scheduling uses limits reduced by 2e-7 m/s |
| Minimum flight time | Exact scheduling uses the minimum plus 1e-9 days |
| At most five exceptions | Small: a count in each label. Medium: moves needing more than five are rejected. Large: a count in each window, plus a 50-day penalty per surplus exception |
| Leg with no feasible transfer | Table search adds 12 days; such tours cannot be scheduled exactly |
| Physical validity | Unconverged Lambert roots are rejected; `verify.py` later integrated each leg numerically |

### 2.3 Small: exhaustive label-setting search

Code: `src/build_small.py`, `src/beam.py`, `src/solve_small.py`.

- **Initialization:** every tomato as a start at time 0.
- **Labels:** visited set, last tomato, exceptions used. Only the earliest time per label is kept.
- **Pruning:** more unvisited components than remaining exceptions could connect, or a time beyond 120 days. The beam limit is 400,000 labels; the run reported that no label was dropped by it [T].
- **Tables:** high orbits 0.01-day grid, flights to 38 days; low orbits 0.0025-day grid, flights to 4.6 days; exceptions limited to zero-revolution flights of 0.3 to 2.2 days, depending on type.
- **Local search:** none.
- **Stopping:** all 48 layers completed; all final labels (14) scheduled and scored.

### 2.4 Medium: randomized beam search with simulated annealing

Code: `src/build_medium.py`, `src/bigbeam.py`, `src/lsearch.py`, `src/solve_ls.py`, `src/solve_medium.py`. The reported solution came from `solve_medium.py` with seed 2, width 300,000, a 25-minute limit and environment variable `PPLUS=0.95`, using tables with a **5-day** cap on regular flights [V: `work/loop2.log`, `logs/medium_evaluations_loop2.csv`; T for the command].

- **Initialization:** a beam over partial tours that sweeps inclination upward (probability 0.95) or downward. Score = time plus a potential for each unvisited tomato (mean of its three cheapest incoming legs, times 0.25 to 1.2, times 0.85 to 1.15 per tomato). Straggler window 5.5 to 9.7°, noise 0.02, 0.1, 0.3 or 0.6. While fewer than four elite tours exist every round uses a beam; afterwards about 35% of rounds restart from one of up to 12 elite tours.
- **Annealing operators:** segment move of up to 10 tomatoes, optionally reversed (50%); reversal (25%); swap (12%); exchange of adjacent blocks (13%). Partners come from up to 14 near neighbors plus up to 5 altitude-change neighbors.
- **Annealing schedule:** 5 million iterations, geometric cooling from 0.1, 0.2, 0.35 or 0.6 to 0.01 days. A beam result within 0.6 days of the run's best gets 10 million more iterations from 0.15.
- **Exceptions:** mandatory ones are counted; spare ones are placed optimally by carrying extra arrival-time labels along the path.
- **Stopping:** wall-clock limit, checked between rounds.
- **Window LNS** (`src/lns_medium.py`, `src/lns.py`) is part of the delivered pipeline but **did not improve** the reported Medium score. It only reached the same value again.

### 2.5 Large: staged construction with re-sweeps and window LNS

Code: `src/build_large.py`, `src/pack_large.py`, `src/large_stage*.py`, `src/ringbeam.py`, `src/lsbig.py`, `src/lns.py`, `src/solve_large.py`, `src/chain2_large.py`, `src/chain1_large.py`.

- **Initialization:** three stages (first half, splice of the 90° low cluster, second half). Each uses a beam that sweeps each cluster once around its ring of orbital phases, with Held-Karp node potentials for unvisited tomatoes. If a beam dead-ends with few tomatoes missing (at most 12 or 15, depending on the program), they are added by cheapest insertion.
- **Annealing:** segment moves (55%), reversals (20%), swaps (12%), block moves (13%), with up to 14 neighbors per tomato. Moves are screened by a tabulated "cost-to-go" (finish time as a function of arrival time at each position), and candidates that pass are retimed exactly on the tables.
- **Window LNS:** 12 to 30 or 12 to 50 consecutive tomatoes reordered by a beam of width 1,000, 2,500 or 5,000 with 8 children per state. With probability 0, 0.03 or 0.1 a window of 60 to 120 tomatoes and width 8,000 or 20,000 is used. Acceptance temperature 0, 0.03, 0.1 or 0.25 days, decreasing linearly to zero.
- **Re-sweep:** in about 55% of iterations, everything from a random cut to the next low cluster is rebuilt repeatedly for 35 seconds (beam width 2,000, 8,000 or 20,000, then 2.5 million annealing iterations). The best rebuild gets 25 seconds of LNS if it is within 2.5 days of the best. Other iterations are 40 seconds of LNS.
- **Exceptions:** four are needed for altitude changes in the chosen tour structure. After each LNS call the fifth is moved to a better leg if one exists.
- **Stopping:** wall-clock limits per program (20 to 26 minutes for the last four runs). The experiment as a whole ended by decision, not by a convergence test.

**Lineage of the reported Large tour [V unless marked]**

`large_stage_a` → `large_stage_b` → `large_stage_c` (263.206) → `solve_large` seeds 1 and 2 (254.211) → `chain2_large` seed 1 (243.181, invalid) → `work/swap.py` (243.181, valid) → `solve_large` seed 11 (241.013) → seed 12, with progress exchanged with seed 13 (238.267) → seed 14 (238.096).

The final tour shares its first 208 positions, and 616 of its 1,050 directed legs, with the first complete tour. It shares 916 legs with the 238.267 tour. The sequence of programs is partly from the transcript [T].

## 3. Principal difficulties and the changes made in response

| # | Difficulty | Evidence | Observable change |
|---|---|---|---|
| 1 | The assistant's fast solver accepted unconverged roots, making an early Small result too good (103.756) | [T] | Every candidate crossing is confirmed by the scalar solver |
| 2 | ESA's evaluator accepts some transfers that do not reach the target, because pykep can return an unconverged multi-revolution root. Example: 68 m/s officially, but a miss of about 29,600 km | [V: `evidence/false_transfer_demo.py`; T for its output] | Strict root check; all reported legs integrated numerically (worst miss 2 mm or less) |
| 3 | Flight-time caps hid good solutions. Small: a 6-day cap gave 114.915 instead of 111.756. Large: a 2.5-day chain cap left many pairs unconnected | [V: scores; connected pairs rose from 599 to 926 and from 581 to 908 in `work/bl2.log`, `bl3a.log`, `c1b.log`, `c2b.log`] | Caps raised to 38 days (Small), 12 days (Medium), 4.5 days (Large chains) |
| 4 | Annealing left chain tomatoes stranded at the end of the tour | [T: leg listing of the 168.43 tour; V: `m1.log`, `m2.log`] | Beam search became the starting method, with annealing as refinement |
| 5 | Beams dead-ended in clusters and at poorly connected tomatoes | [V: `work/b2.log`; T for Large] | Straggler rules, phase-sweep rule, exemption of hard-to-reach tomatoes, insertion of leftovers, staged construction |
| 6 | 21 beam tours were scored but failed the official check. In six that were examined, three had a ΔV of about 100.000000001, and three met all constraints but fell outside the variable bounds, attributed to rounding at the minimum flight time | [V: Medium rows; T for the six; I for the bounds cause] | Small safety margins in exact scheduling |
| 7 | One late finish pushed Large tours past the end of their time-windowed tables, and scores jumped to thousands of days | [T] | Second chain optimized separately before the last cluster |
| 8 | An optimized partial chain ended at 139°, far from the next cluster, so its 201.3-day finish could not be extended | [T] | End of the chain fixed near 167° (204.5 and 204.7 days) [V: `work/C1.log`, `work/C2.log`] |
| 9 | Rebuilds dropped the fifth exception from the front of the tour, making the rest infeasible; the general Large loop also stagnated | [T] | The spare leg is passed explicitly to every rebuild |
| 10 | A 243.181-day tour used six exceptions; the official check rejected it | [V: row 17] | Front section replaced (`work/swap.py`); exception budget and penalty added |
| 11 | Two processes with separate copies of the Large tables exhausted memory | [T] | One shared memory-mapped table file (`src/pack_large.py`) |
| 12 | Operational errors: a Medium log was deleted, a start file was overwritten with an empty one, and several runs printed nothing for minutes | [T; V: 128-byte `work/stC_1.npy`] | Start rebuilt from the logged solution; diagnostics added |

**Interpretation [I].** Items 3 and 5 appear to have mattered most. After the longer-flight tables and the exception fix were both in place, Large improved by about 11 days, but the two changes were not tested separately. The explanation that false transfers account for the five lower Small leaderboard scores is a hypothesis; those solutions were not seen.

## 4. Approaches abandoned or replaced

| Approach | Replaced by | Recorded performance |
|---|---|---|
| Annealing from scratch, Medium | Beam plus annealing | 168.43 to 220.34 table scores in 14 recorded runs, none schedulable; annealing from beam results reached 148.35 at 10:36, about six minutes after the first beam run [T, V] |
| Annealing on Small | Kept only as a cross-check | 114.915 in 2 of 8 runs, on the old tables [T] |
| Downward sweep (180° to 0°), Medium | Upward sweep, used 85 to 95% of the time | Beam at width 60,000: best 166.59 downward, 152.44 upward [V: `work/b2.log`; T] |
| Narrow beams, Medium | Width 300,000 | Width 60,000 loop: 148.35. Width 300,000 loop: 144.71 with seed 2, but 148.35 with seeds 7 and 8 [V] |
| General beam on Large | Phase-sweep beam | All six test runs dead-ended [T] |
| Simple node potentials, Large | Held-Karp potentials | Not clearly better in the direct test: 114.39 to 125.48 with Held-Karp at width 30,000, against 112.47 to 117.96 with the older potentials at width 300,000. The widths differ, so this is not a fair comparison [T; V: `work/sw1.log`, `work/shk1.log`] |
| High-temperature annealing on the first chain | LNS and rebuilds | Six temperatures from 0.15 to 2.0; none beat the starting 114.04 [T] |
| One beam for most of the Large tour | Staged construction | Repaired tours above 2,600 days [T] |
| First-chain rebuild, Large | Dropped after about 7 minutes | 100.582 against a reference of 100.47 [V] |
| Removing the surplus exception by LNS (`work/fix6.py`) | Joining an earlier front section | 2,042.9 days, not schedulable [T; V: row 19] |

**Not tried:** the downward sweep on Large, alternative cluster orders on Large, and tours that use evaluator-accepted false transfers.

## 5. Generated files

### 5.1 Delivered archive `kttsp_solutions.zip`

SHA-256 `33737f46d198c6c3274b56e287ff46b3382100ce5b81145568a85943cb0cfe55` [V]. `README.md` was also sent separately.

| File | Purpose |
|---|---|
| `README.md` | Overview, results, instructions, timing |
| `environment.yml` | Conda environment (versions mostly unpinned) |
| `verify.py` | Official score plus numerical flight check |
| `run_small.sh`, `run_medium.sh`, `run_large.sh` | Pipelines |
| `leaderboard_comparison.csv` | Leaderboard snapshot with estimated positions |
| `{small,medium,large}/approach.md` | Method notes |
| `{small,medium,large}/solution.json` | Final decision vector and check results |
| `{small,medium,large}/submission.json` | Same vector in ESA's submission format; not submitted |
| `{small,medium,large}/evaluations.csv` | Merged evaluation logs (17, 191 and 38 rows) |
| `evidence/false_transfer_demo.py` | Demonstrates the evaluator issue |
| `official/evaluator_*.py`, `official/data/...` | ESA evaluators and instances; GPL-3.0 license copy |
| `src/*.py` | 24 Python modules, listed below |

### 5.2 What is needed for reproduction

**To confirm the reported scores:** `solution.json`, `official/`, `verify.py` and an environment with pykep 2.x. No optimization code is needed.

**To rerun the search:** the matching `official/evaluator_*.py`, the instance files and these modules:

| Problem | Modules |
|---|---|
| All | `kernel.py`, `tables.py`, `common.py` |
| Small | `build_small.py`, `beam.py`, `solve_small.py` |
| Medium | `build_medium.py`, `lsearch.py`, `solve_ls.py`, `bigbeam.py`, `solve_medium.py` |
| Medium, optional refinement | `lns_medium.py`, `lns.py`, `lsbig.py`, `ringbeam.py` |
| Large | `build_large.py`, `pack_large.py`, `large_stage.py`, `large_stage_a.py`, `large_stage_b.py`, `large_stage_c.py`, `ringbeam.py`, `bigbeam.py`, `lsearch.py`, `solve_ls.py`, `lsbig.py`, `lns.py`, `solve_large.py`, `chain2_large.py`; `chain1_large.py` was tried without gain |

`approach.md`, `submission.json`, `evaluations.csv` and `leaderboard_comparison.csv` are documentation and are not needed to run anything.

### 5.3 Workspace files not in the archive

| Files | Purpose | Relevance |
|---|---|---|
| `work/*.npz`, `work/large_all_*` | Lookup tables (3.5 GB for Large) | Can be rebuilt |
| `work/medium_rH_5d.npz` | Medium table with the 5-day cap | **Needed to repeat the original Medium run exactly** |
| `work/swap.py`, `work/chain_best_1.npy`, `work/chain_fixed.npy` | The front-section splice that produced the valid 243.181 tour | **Part of the Large lineage; missing from the archive** |
| `work/st*.npy`, `work/start*.npy`, `work/large_best_*.npy` | Intermediate Large tours | Needed to resume the original Large sequence |
| `work/*.log` | Console output of background runs | Evidence |
| `logs/*.csv` and `.t0` | Original logs, one per process, with start times | Source of the merged CSVs |
| `work/phases.csv`, `work/timing.py`, `work/timing.txt` | Time markers and breakdown | Evidence |
| `work/merge_logs.py` | Created the merged CSVs | Explains their added columns |
| Other `work/*.py`, `src/sa.py` | Prototypes and diagnostics | Historical |

## 6. Completeness of the evaluation logs

**Assessment: the CSV files contain neither all objective evaluations of the experiment nor only those of the final algorithm.** They contain the complete tours that the main optimization programs chose to schedule exactly, from both abandoned and final approaches, with known gaps.

**What the rows are [V]**

| | Small | Medium | Large |
|---|---|---|---|
| Rows | 17 | 191 | 38 |
| Officially scored | 17 | 185 | 37 |
| Could not be scheduled, so never scored | 0 | 6 | 1 |
| Scored and valid | 17 | 164 | 36 |
| Distinct tours (order and exception legs) | 17 | 154 | 32 |

Medium rows cover failed annealing, all beam trials, both loops and all LNS runs, not just the run that found the solution. Small rows 1 to 3 come from the earlier 6-day tables.

**What is missing**

1. **Internal evaluations.** Beam, annealing and LNS steps are scored on tables and are not listed. The column `surrogate_evaluations_in_run` sums to about 2.0e7, 6.9e10 and 3.6e10 for the three problems. For annealing it counts tested moves; for beams and LNS it is a formula (for example width × tomatoes × 12), so the totals are rough estimates.
2. **Large tours that did not improve.** The Large programs scored and logged a tour only when it beat that program's own best so far, plus the first tour of each general refinement run. Other tours appear in the console logs with a table score and `official None`.
3. **Official evaluations outside the logs.** Reconstructed from scripts and output, not counted at run time: about 70 in the late Small checks, whose logging was switched off; 6 and 1 in two diagnostic scripts; 12 in four runs of `verify.py`; and about 25 in tests of the package copy. That makes roughly 114.
4. **A deleted Medium log** covering at least eight early annealing runs. None had an official score. Their orders are lost.
5. **Partial tours** from the early Large stages, which have no official score.
6. **Single-transfer calls** to ESA's `compute_transfer` during solver validation (more than 400,000). These are not objective evaluations.

**How the merged CSVs were made [V: `work/merge_logs.py`]**

- Evaluation numbers were assigned afterwards by sorting all processes by time.
- `elapsed_s` counts from the first log of that problem, not from the start of the experiment, and includes time spent on other problems.
- The departure and flight times were **recomputed after the experiment** from the logged order and exception legs. Each recomputed finish time agreed with the logged score within 2e-5 days for all scored rows; the script's output reported no mismatches [T].
- Run names can mislead: `chain1` and `chain2` in the Large file are seeds 1 and 2 of the second-chain rebuild. The first-chain rebuild (`front1`, `front2`) produced no rows.

## 7. Limitations affecting reproducibility

**Search process**

- **Few repetitions.** Medium's 144.706 was found once from a fresh start: one of three loops at width 300,000 reached it (seed 2, not seeds 7 or 8; seed 8 used the longer-flight tables). The later LNS runs reached it from stored solutions, not from independent starts. The full Large sequence was carried out once. No statistical statement about expected performance is possible.
- **Wall-clock limits.** LNS and the Large programs stop by time, so results depend on machine speed and load even with the same seed. Medium's individual rounds are limited by iterations and are seeded; an exact repeat was not tested [U].
- **Manual steering.** Programs were changed, stopped and restarted in response to results. Parameter choices were not tuned systematically.

**Code and data**

- **No version history.** Files were edited in place. Exact code for earlier runs exists only as far as it can be reconstructed from the transcript. For example, the second-chain rebuild that led to 243.181 used a version without the later exception limit.
- **Medium table mismatch.** The delivered `build_medium.py` uses a 12-day cap; the reported solution was found with 5 days.
- **Large pipeline.** `run_large.sh` is a cleaned-up sequence. It was tested in shortened pieces with ready-made tables (249.066 days) but never run from start to finish. The original first stages used 2.5-day chain tables; the delivered scripts use 4.5-day tables.
- **Small** was rerun from start to finish in a clean copy and gave the same score [V: `/tmp/clean2/run.log`, temporary].

**Environment**

- Python 3.11.18, pykep 2.6.4, numba 0.68.1, llvmlite 0.50.0, numpy 2.4.6, scipy 1.17.1; 2 CPU cores (Intel Xeon, 2.30 GHz, AVX-512), 15 GB RAM [V]. `environment.yml` does not pin most of these.
- The kernels use relaxed floating-point rules and hardware-specific vectorization, so small numerical differences on other machines could change search paths [I].

**External sources**

- Instances came from ESA's GitHub repository (commit `e4276399b51852e6f1c08c2d0c133bd13f8f967a`) because the ESA data host was blocked. They were not compared with the copies on that host [U].
- Leaderboards are a snapshot from about 09:00. The combined-score formula was inferred from ten published values.

**Optimality**

- Small is optimal only within the tables' limits: grid resolution, angle limits and flight caps. That caution matters, because an earlier result (114.915) had also been described as exhaustive.
- Medium and Large have no optimality guarantee.

**Corrections to statements in the delivered files and earlier messages**

1. The README heads its timing section "Measured time". The total (8h 20m 35s) and the research marker (5m 40s) are recorded. The split between optimization (6h 39m) and other work (1h 35m) is approximate: `work/timing.py` assumes durations for three periods, treats logs as continuous even when debugging took place in between, and omits some short runs.
2. `large/approach.md` says Large "was still improving slowly at the end". The last improvement came at 16:32:34, and the final run then continued for about 17 minutes without another.
3. The README says the Large solution came from running the listed programs in order. It omits the `work/swap.py` step.
4. The README mentions "the first eight" deleted Medium runs. Eight are visible in the transcript; the true number may be higher [U].
5. A message sent during the experiment suggested that about 114.9 days might be the limit for real transfers on Small. That was wrong.

**Unavailable information**

- Orders of the deleted Medium runs.
- Console output of foreground runs outside the transcript.
- Exact counts of internal evaluations.
- The methods behind the leaderboard entries.
- A record of the assistant's internal reasoning suitable as evidence; the motives given in this report are inferred from the visible actions.

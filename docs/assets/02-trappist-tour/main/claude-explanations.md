# Retrospective report: optimisation experiment "Trappist Tour" (ESA SpOC)

**Experiment:** 19 December 2026, 04:05–08:16 CET. **Report:** 20 December 2026.

**Result:** official score −5,907,097.769 with 100 solutions, evaluated locally (value from the delivered README). This would rank 1st of 21 on the public leaderboard as read on 19 December 2026 (previous best −5,870,436.818). Nothing was submitted, so the score has no server-side confirmation and the rank is an estimate.

## 0. Scope, evidence and method

This report covers the "Trappist Tour" experiment only. A later experiment in the same conversation is separate and is not described here.

The report was written by the same AI assistant (Claude) that ran the experiment, so it is a self-report. No optimisation was run and no objective function was called for it, including the hypervolume function. Existing files were read, and the logs and archives were parsed with separate read-only scripts. SHA-256 checksums of all 611 files in the experiment folder were taken before and after this work and are identical.

Each statement carries one of these labels, where the source is not obvious:

| Label | Meaning |
|---|---|
| **[V]** | Verified for this report in a file that still exists |
| **[R]** | Stated in the README written at the end of the experiment, not re-verified here |
| **[C]** | Recorded in the conversation only. For this experiment the conversation survives only as a short summary, so few statements rest on it |
| **[I]** | Retrospective interpretation or inference |
| **[U]** | Uncertain or unavailable |

Paths are relative to the experiment folder `/home/claude/trappist`. `deliver/` holds the packaged version. Times are CET on 19 December 2026. "Elapsed" counts from the start of logging at 04:22:52 (`log/opt_start`).

**Terms**
- **ΔV** and **T**: the two objectives, total velocity change (m/s) and total mission time (days). Both are minimised.
- **Points**: the hypervolume enclosed by a set of tours and the reference point (2,500 m/s, 4,000 days). The official score is minus this value for the submitted tours, of which at most 100 are allowed.
- **Archive score**: the points of *all* tours logged so far, not limited to 100. It is therefore slightly higher than the score of a valid submission.
- **J**: T + λ·ΔV in days, the weighted sum used inside the search. Lower is better.
- **Window**: a 3-day range of arrival dates at the first planet.
- **LM**: Levenberg–Marquardt, a local least-squares type optimiser. **SQP**: sequential quadratic programming.

## 1. Chronological summary of the approaches attempted

Row counts and gains come from `log/part_*.csv` and the `archive_score` column of the delivered log [V]. Batches were assigned to scripts by matching times, stage names, row counts and the archives in `runs/` [I]. "Gain" is the sum of the increases credited to the rows of a batch. Batches that ran in parallel share the credit by order of arrival.

| Time | Approach | Main files | Logged rows | Gain (points) |
|---|---|---|---|---|
| 04:05–04:12 | Read the problem page, rules and official evaluator; set up the software environment | `official/`, `phases.csv` | 0 | – |
| 04:12–04:23 | Fast physics kernel, first beam search, beam settings test | `kernel.py`, `test_kernel.py`, `beam.py`, `tune.py`, `t1.log`, `t2.log` | 0 | – |
| 04:23–04:32 | **Sweep 1:** first beam search, all opening planets; stopped after 37 of 115 windows | `pool.py`, `jobs1.json`, `pool1.log` | 7,400 | 5,862,370 |
| 04:29–04:33 | Two local optimisers for complete tours; new beam that re-optimises every partial tour | `polish.py`, `lm.py`, `beam2.py`, `b2.log` | 0 | – |
| 04:33–05:11 | **Sweep 2:** new beam, all opening planets, 114 windows | `pool2.py`, `jobs2.json`, `pool2.log` | 22,800 | +20,486 |
| 05:11–05:12 | First refinement: trade-off arcs, then hypervolume step | `refine.py` | 11,559 | +1,382 |
| 05:12–05:33 | Tests of beam settings and opening pairs (not logged) | `conv.py`, `c1.log`, `c2.log` | 0 | – |
| 05:32–06:19 | **Sweep 3:** openings restricted to planets b → c, large first burns allowed; two launches | `jobs3.json`, `pool3.log`, `pool3b.log` | 24,200 | +16,390 |
| 06:19–06:21 | Second refinement | `refine.py` | 21,464 | +1,856 |
| 06:21–07:35 | **Sweep 4:** larger beam, shifted windows, 74 windows | `jobs4.json`, `pool4.log` | 14,800 | +607 |
| 06:28–06:35 | Basin hopping on the best 100 tours: one test, two rounds (parallel to sweep 4) | `mbh.py` | 213 | +1,670 |
| 06:44–06:53 | Basin hopping from a wide pool, then crossover (parallel to sweep 4) | `mbh.py`, `cross.py` | 1,482 | +1,332 |
| 07:35–07:36 | Trade-off arcs | `refine.py` | 25,925 | +203 |
| 07:36–08:07 | Two further cycles of wide basin hopping, crossover and basin hopping on the best 100 | `evo.log` | 4,072 | +917 |
| 08:07–08:08 | Final refinement | `refine.py` | 18,005 | +69 |
| 08:08–08:16 | Export, two smoke tests, packaging | `deliver/`, `out/` | 0 | – |

The rows sum to 151,920, the size of the delivered log. The final archive score is 5,907,283 points [V].

**Milestones in the log [V]**

| Evaluation | Time | Elapsed | Archive score | Event |
|---|---|---|---|---|
| 4,496 | 04:28:45 | 353 s | 5,811,012 | Above the second leaderboard entry |
| 10,601 | 04:39:16 | 985 s | 5,870,902 | Above the first leaderboard entry |
| 40,523 | 05:12:08 | 2,956 s | 5,884,004 | First refinement |
| 62,160 | 06:12:42 | 6,590 s | 5,900,012 | Sweep 3 |
| 131,958 | 07:50:20 | 12,448 s | 5,907,002 | Second crossover run |
| 151,920 | 08:08:39 | 13,547 s | 5,907,283 | End |

The last hour added 1,313 points (0.02 %) [V].

**Origin of the 100 delivered tours**

- All 100 decision vectors occur in the log [V]. Of these, 95 were first written by the hypervolume step, 3 by basin hopping and 2 by the trade-off arcs. This shows only which step polished them last.
- For each tour, the log was searched for the earliest entry with the same planet sequence and all seven encounter dates within one day. By this criterion, 45 tours go back to a beam sweep (28 of them to sweep 3), 40 to basin hopping, 14 to crossover and 1 to a trade-off arc [I]. The result depends on the tolerance: the number traced to a beam sweep is 37 with half a day and 63 with two days.
- All 100 tours open with b → c. They use 25 different planet sequences [V].

## 2. The final optimisation algorithm

The final algorithm is `run.py` with `kernel.py`, `search.py`, `beam.py`, `lm.py`, `polish.py`, `refine.py`, `mbh.py`, `cross.py` and `common.py` (all in `deliver/`). The statements in this section come from reading that code [V] unless marked otherwise.

A syntax-tree comparison shows that its functions match the last development versions. The differences are an unused import, a warning filter, the number of processes in two helper calls, and removed command-line code and superseded functions [V].

**`run.py` is a cleaned-up pipeline, not the script that produced the result.** The result came from separate scripts started by hand. Section 7 lists the differences.

### 2.1 Structure

The default stages are `broad`, `focus`, `lowdv`, `deep`, `refine`, `evolve`, `refine`, `export`. All stages store tours in `runs/*.npz`, and later stages start from everything stored there.

### 2.2 Problem representation

A tour has 27 continuous variables and a planet sequence:
- the direction of the starting point and the arrival date at the first planet;
- for each of the six following legs: the fly-by angle, the fly-by radius, the position of the burn within the leg and the leg duration.

The two objectives are combined as J = T + λ·ΔV. For each window, λ follows the trade-off between launch speed and cruise time, 0.122 days per m/s at zero excess speed and 0.0855 at 2,500 m/s, multiplied by 1.05.

### 2.3 Initialisation

No random initial population is used. For each window, a grid scan enumerates the first two encounters: arrival date, second planet, leg duration up to 180 days, and zero or one full revolution. The best 25,000 candidates (60,000 in `focus`, `lowdv` and `deep`) are optimised over six variables and start the beam search.

### 2.4 Beam search

At each depth from two to six visited planets, the beam does the following:
1. **Select** partial tours by J plus a weighted orbital energy, with a cap per set of visited planets and last planet.
2. **Re-optimise** each selected partial tour as a whole with LM (12 iterations), then select again.
3. **Extend** each one to all unvisited planets. A scan over multi-revolution transfers keeps those whose required departure velocity the fly-by can nearly deliver.
4. **Refine** each new leg with one burn (quasi-Newton method, 20 iterations).

Up to 800 complete tours per window are polished with LM (80 iterations). The best 200 are scored officially and stored.

| Setting | `broad` | `focus`, `lowdv` | `deep` |
|---|---|---|---|
| First two planets | all 42 pairs | b → c | b → c |
| First arrival date of the grid (days) | 1,239 | 1,281 (`lowdv`: 1,485) | 1,282.5 |
| Arrival date step (days) | 0.1 | 0.03 | 0.03 |
| Largest velocity mismatch, first transfer (m/s) | 700 | 2,500 | 2,500 |
| Same, later transfers (m/s) | 600 to 350 | 900 to 500 | 900 to 500 |
| Partial tours re-optimised per depth | 3,000 to 2,000 | 3,000 to 2,000 | 6,000 to 8,000, then 4,000 |
| Partial tours extended per depth | 1,500 to 1,200 | 1,500 to 1,200 | 3,000 to 4,000, then 2,500 |
| Energy weight, depth 2 to 6 | 0.35 to 0.04 | 0.35 to 0.04 | 0.50 to 0.05 |

`lowdv` repeats the `focus` settings for seven windows near the zero-launch-burn arrival date with six fixed values of λ between 0.15 and 4.

### 2.5 Local search

- **LM (`lm.py`).** It linearises the burns as vectors but keeps their lengths exact, and adds an estimate of the curvature. It is used for partial tours, for complete tours and inside the evolution stage.
- **SQP (`polish.py`).** Burns below a threshold (1 or 10 m/s) become equality constraints "burn = 0". The solver is SLSQP from SciPy.

Both are designed for the same obstacle: the length of a burn has a kink at zero, and many good tours have burns of exactly zero.

### 2.6 Refinement for the hypervolume (`refine.py`)

- **Trade-off arcs.** Every stored tour within 5 days of the front is re-optimised for five values of λ (0.06, 0.1, 0.16, 0.3, 0.8).
- **Hypervolume step.** Each of the best 100 tours is optimised with the weights of its own hypervolume contribution, i.e. the distances to its neighbours on the front. Four candidates are produced per tour (one LM, three SQP). There are up to six rounds.
- **Choice of 100 tours.** Dynamic programming finds the best subset of the stored front exactly (`best_subset` in `common.py`).

### 2.7 Evolution operators

| Operator | Description | Setting in `run.py` |
|---|---|---|
| Basin hopping (`mbh.py`) | One random change, then LM. Only improvements are accepted. Changes: move burns (25 %), perturb all variables (35 %), shift one encounter by one or two planet periods (25 %), swap two neighbouring planets other than the first (15 %) | 300 trials for each of the best 100 tours |
| Wide basin hopping | The same from many tours within 4 days of the front | 80 trials, up to 1,300 tours |
| Crossover (`cross.py`) | First part of one tour and remainder of another. Both must have visited the same planets and be at the same planet at nearly the same date (0.6-day bins). Up to 16 partners per position; the best child gets 40 trials of basin hopping | Up to 400 parents within 3 days of the front |

### 2.8 Constraint handling

| Constraint | Treatment |
|---|---|
| Each planet exactly once | Guaranteed by construction (set of visited planets; swaps keep the permutation) |
| Minimum distance to the star | Penalty of about 20 days per 1,000 km of violation, with a 20 km margin; solutions that still violate it are discarded |
| Fly-by radius, burn position, leg duration, start latitude | Bounds inside LM and SQP |
| Final check | Every stored tour is scored by the official evaluator. `common.py` also checks all bounds |

ΔV above 2,500 m/s is not forbidden. Such tours bring no points and are ignored in the final choice.

### 2.9 Stopping criteria

There is no overall convergence criterion. Beam stages end when their window list is finished, evolution after a fixed number of trials, and the hypervolume step when a round gains less than one point or after six rounds. The experiment itself ended when no further batch was started [I].

## 3. Principal difficulties and observable changes

| Difficulty | Change made | Evidence |
|---|---|---|
| The evaluator needs pykep 2.x, but the Python package index supplied version 3.1.0 | Separate conda-forge environment with pykep 2.6.4 | Downloaded file in `/tmp/pk` (04:05), environment created 04:07, note in `environment.yml` [V] |
| The official evaluator was too slow for the search | Compiled re-implementation | `kernel.py`, `test_kernel.py` [V]; 4.5 against 117 µs per tour [R] |
| Quasi-Newton optimisation stalled where the best burn is exactly zero | SQP with equality constraints, then the LM method | Descriptions in `polish.py` and `lm.py` [V]. The comparison scripts `testpol.py` and `testlm.py` left no saved output [U] |
| The energy weight in the first beam had no visible effect | New beam with re-optimisation of every partial tour and energy in the ranking | `t1.log`, `t2.log`: the four best J values are identical for all four weights in both test windows [V]; link to the change [I] |
| The first beam missed better tours | Same change | Window 1,330: best J 1,795.55 with the first beam, 1,791.02 with the new one, at about 55 s instead of 29 s per window (`t1.log`, `b2.log`) [V] |
| Good tours with a large burn after the first fly-by were cut off early | First mismatch limit raised from 700 to 2,500 m/s, openings restricted to b → c, finer date grid | 77 windows shared by sweeps 2 and 3: best J lower in 72 of them, by 5.5 days on average [V] |
| Only 100 tours may be submitted, but thousands were stored | Exact subset choice; each tour optimised for its own contribution | `common.py`, `refine.py` [V] |
| Basin hopping on the best 100 tours saturated | Wide pool and crossover added | Round 1 gained 1,148 points, round 2 gained 77 [V]; motive [I] |
| Two sweeps were interrupted | Results stored per window; sweep 3 restarted with a revised window list | `pool1.log` and `pool3.log` end in `BrokenPipeError` [V]; that the stops were deliberate [I] |
| One settings test crashed when the beam found no tour | No change to `conv.py`; the sweep scripts handle this case | `c2.log` [V] |
| Weaknesses found during the smoke tests | `run.py` changed: plain number format in `front.csv`, incomplete log lines dropped, option for a fixed seed | Comparison of `/tmp/smoke/run.py` and `deliver/run.py` [V] |

## 4. Approaches abandoned or replaced, with recorded evidence

| Approach | Recorded performance | Outcome |
|---|---|---|
| First beam search (`beam.py`) | Best J at windows 1,400 and 1,330: 1,782.40 and 1,803.34 (narrow), 1,777.71 and 1,795.55 (wide) (`t1.log`). Sweep 1 reached 5,862,370 points [V] | Replaced by `beam2.py`; 78 of 115 windows never run |
| Energy weight in the first beam | No change in the best results (`t2.log`) [V] | Replaced by a different ranking |
| Quasi-Newton optimiser for complete tours (`full_opt` in `search.py`) | No saved output [U] | Replaced by LM and SQP; kept for single legs |
| Searching all opening pairs | In sweeps 1 and 2, 98 % of the logged tours already opened with b → c [V] | Kept as stage `broad`; later sweeps use b → c only |
| Other opening pairs | See the table below | Abandoned |
| Variants of beam width, energy weight, thresholds and grid (`bc_*` and `A`–`F` in `conv.py`) | Only the definitions survive [V]. The outputs were not saved [U] | Variant `A` was used in sweep 3; sweep 4 resembles `D` |
| First window list of sweep 3 | 24 windows, 21 of them near zero launch burn: +178 points [V] | Stopped at 05:41 and restarted without the windows before day 1,281 |

**Opening pairs at two test windows** (`c1.log`, `c2.log`; J in days, λ = 0.11) [V]

| Opening | Window 1,400 | Window 1,330 |
|---|---|---|
| b → c | **1,772.16** | **1,785.50** |
| c → g | 1,784.43 | 1,802.46 |
| b → g | 1,787.01 | 1,796.12 |
| b → f | 1,790.35 | 1,794.85 |
| b → e | 1,796.96 | 1,806.62 |
| c → b | 1,799.98 | 1,806.88 |
| Nine other pairs | 1,803.32 to 1,872.63 | 1,820.75 to 1,898.60 |

Only 15 of the 42 possible pairs have a recorded result, and one of the two test runs ended in a crash. The restriction to b → c is therefore supported by these tests and by sweeps 1 and 2, but it is not proven to be optimal [I].

**Gain per method [V]**

| Method | Logged rows | Gain (points) |
|---|---|---|
| Sweep 1 | 7,400 | 5,862,370 |
| Sweep 2 | 22,800 | 20,486 |
| Sweep 3 | 24,200 | 16,390 |
| Sweep 4 | 14,800 | 607 |
| Trade-off arcs (four runs) | 72,560 | 2,815 |
| Hypervolume step (three runs) | 4,393 | 695 |
| Basin hopping (eight runs, including one test) | 4,618 | 3,685 |
| Crossover (three runs) | 1,149 | 234 |

These figures are not a controlled comparison. Each method started from the results of the earlier ones, and early methods had far more room to improve [I].

## 5. Generated files

### 5.1 Delivered files (`out/`) [V]

| File | Purpose |
|---|---|
| `submission.json` | The 100 tours in the site's format |
| `front.csv` | The same 100 tours: sequence, ΔV, time, star constraint |
| `evaluation_log.csv.gz` | Log of 151,920 official evaluations (94 MB unpacked) |
| `trappist_tour_code.zip` | Final code, official evaluator, leaderboard snapshot, phase times, solution and README |
| `README.md` | Short explanation and result summary |

### 5.2 Contents of the code package and what is needed for which purpose

| File | Purpose | Needed to verify the score | Needed to re-run the search |
|---|---|---|---|
| `results/submission.json` | Final solution | **Yes** | No |
| `official/trappist_tour_udp.py` | Official evaluator, including planet data and score function | **Yes** | **Yes** |
| `verify.py` | Re-scores the solution with the official code only | **Yes** (or an equivalent call) | No |
| `environment.yml` | Package list | **Yes** | **Yes** |
| `leaderboard.csv` | 20 public entries | Yes, as `verify.py` reads it | No |
| `results/front.csv` | Readable list of the tours | No | No |
| `kernel.py`, `search.py`, `beam.py`, `lm.py`, `polish.py`, `refine.py`, `mbh.py`, `cross.py`, `common.py`, `run.py` | Search code (Section 2) | No | **Yes** |
| `phases.csv`, `README.md` | Timing and documentation | No | No |

The final *solution and score* can be reproduced from the delivered files. The *complete search path* cannot (Section 7).

### 5.3 Files kept in the workspace but not delivered [V]

| Files | Purpose |
|---|---|
| `log/part_<process>.csv` (45), `log/opt_start` | Raw log parts and time origin |
| `runs/p1*`, `p2*`, `p3*`, `p4*` (346 files) | Tours of sweeps 1 to 4, one file per window |
| `runs/s*.npz`, `h*_r*.npz` (15) | Results of trade-off arcs and hypervolume step |
| `runs/mb*.npz`, `w*.npz`, `x*.npz` (11) | Results of basin hopping and crossover |
| `jobs1.py`–`jobs4.py`, `jobs1.json`–`jobs4.json` | Window lists and settings of the sweeps |
| `pool.py`, `pool2.py` | Programs that ran the sweeps |
| `pool1.log`, `pool2.log`, `pool3.log`, `pool3b.log`, `pool4.log`, `evo.log` | Console output of the sweeps and of the last evolution cycles |
| `t1.log`, `t2.log`, `b2.log`, `c1.log`, `c2.log` | Output of settings tests |
| `beam_dev.py`, `beam.py`, `beam2.py`, `search_new.py` in the main folder | Superseded or pre-packaging modules (`search_new.py` is identical to `search.py`) |
| `test_kernel.py`, `tune.py`, `t3.py`, `sqptest.py`, `testpol.py`, `testlm.py`, `insp.py`, `conv.py` | Tests |
| `report.py`, `mkreadme.py`, `phase.sh` | Status report, README generator, time stamps |
| `/tmp/smoke/`, `/tmp/smoke2/`, `/tmp/chk.py` | Two smoke tests of the packaged code with their own logs; audit script |

The workspace is temporary. For archiving, `log/`, `runs/`, the job lists and the development scripts would have to be exported separately.

## 6. Completeness of the evaluation log

**Assessment: the log is "some other subset".** It contains neither all objective evaluations of the experiment nor only those of the final algorithm. It holds every complete tour that the search programs passed to the logging function (`Logger.evaluate` in `common.py`), from all generations of the algorithm, between 04:23:19 and 08:08:39.

**What it contains [V]**

| Origin | Rows | Share |
|---|---|---|
| Sweep 1 with the superseded first beam | 7,400 | 4.9 % |
| Sweeps 2 to 4 with the later beam | 61,800 | 40.7 % |
| Trade-off arcs and hypervolume step | 76,953 | 50.7 % |
| Basin hopping and crossover | 5,767 | 3.8 % |
| **Total** | **151,920** | |

**What it does not contain**

1. **Internal evaluations.** The beam, LM, SQP and the evolution operators score partial and complete tours with the fast kernel. These were neither logged nor counted [V, from the code]. Their number is unavailable [U] and certainly far larger than 151,920 [I].
2. **Most complete tours of the beam.** Only the best 200 of up to 800 polished tours per window were scored officially [V].
3. **Rejected trials of the evolution stage.** Only the end result of each chain was logged. One crossover run, for example, built 44,228 children and logged 484 tours (`evo.log`) [V].
4. **Rule violations.** Tours that violated the star distance in the kernel were discarded before the official evaluation in most programs [V]. The log therefore contains no infeasible row and says nothing about how often they occurred.
5. **The kernel check.** `test_kernel.py` passes up to 20,001 vectors to the official evaluator without logging them [V]. That it was run on 20,001 vectors is stated in the README [R].
6. **Tests before and between the sweeps.** They used only the fast kernel [V].
7. **Checks after the run.** An audit re-scored 492 random rows with no mismatch [R; the script `/tmp/chk.py` still exists]. Export and `verify.py` also evaluated the 100 tours.
8. **The smoke tests.** Their 5,250 and 5,357 evaluations are in `/tmp/smoke` and `/tmp/smoke2` [V].
9. **Windows in progress when a sweep was stopped.** Tours are scored only at the end of a window, so unfinished windows left no rows [V, from the code].

**Reading the log correctly**

- Evaluation numbers and the `archive_score` column were computed at export, after sorting by elapsed time. They were not kept during the run [V].
- `archive_score` comes from the project's own formula and covers all logged tours, not a submission of 100. `single_solution_score` is also a derived column [V].
- 31,816 rows repeat an earlier decision vector exactly, 29,483 of them from the trade-off arcs, which were started repeatedly from the same stored tours. The log contains 120,104 distinct vectors [V].
- All rows are feasible, but 9,560 have a ΔV of 2,500 m/s or more and therefore bring no points [V].
- There is one gap longer than two minutes: 05:12:28 to 05:32:36. It coincides with the unlogged tests in `conv.py` [V for the gap, I for the cause].

## 7. Limitations affecting reproducibility

1. **The complete pipeline was never run from scratch.** `run.py` was tested only with `--smoke`: two windows and shortened refinement and evolution. The effect of the packaged defaults on the final score is unknown [U].
2. **`run.py` does not repeat the experiment exactly.** The known differences are [V]:
   - Sweep 1 is missing.
   - Sweep 2 had 24 additional windows near zero launch burn, which stage `broad` lacks.
   - Sweep 3 had three additional windows before day 1,281, where stage `focus` starts.
   - Sweep 4 used windows from day 1,285.5 with λ multiplied alternately by 1.3 and 0.95. Stage `deep` starts at 1,282.5 and uses 1.05.
   - The experiment had three wide basin hopping runs (1,281, 1,800 and 1,124 tours logged) and three crossover runs, the last two with 900 parents. `run.py` has one of each, with up to 1,300 tours and 400 parents.
   - The order of the stages differs.
3. **Seeds were not recorded.** Basin hopping and crossover use random numbers. The seeds were given on the command line and are not stored in any file [U].
4. **No version control.** `search.py` and `beam2.py` were edited at 05:11 and 05:12, after sweeps 1 and 2 had finished. The versions used for these sweeps are not preserved [V for the times].
5. **Missing outputs.** No console output was found for the refinement runs, the first evolution runs, the kernel check, the optimiser comparisons or most beam variants.
6. **Incomplete package.** The stored tours, job lists, development scripts and raw log parts were not delivered. The package has no option to continue from the delivered solution.
7. **Package versions are only partly pinned.** `environment.yml` fixes Python 3.12, pykep 2.6.4 and pygmo 2.19.7. The versions now installed are Python 3.12.16, pykep 2.6.4, pygmo 2.19.7, numpy 2.5.5, scipy 1.18.1, numba 0.68.1, llvmlite 0.50.0 and matplotlib 3.11.2 [V]. All but three files in the environment date from 04:07, before the run.
8. **Hardware.** The run used 2 CPU cores (Intel Xeon at 2.30 GHz) and no GPU. Most stages are limited by work, not by time, so speed should affect the duration more than the result [I]. Four windows of sweep 4 took 482 to 650 s instead of about 95 s, at the same times as evolution runs. The cause is not recorded [U].
9. **External confirmation is missing.** The score was not submitted. The leaderboard is a snapshot of 20 entries. The evaluator and the leaderboard were retrieved through a web-scraping service [C].
10. **Time accounting.** The recorded phases are research 6 m 38 s, implementation 10 m 54 s, optimisation 3 h 45 m 52 s and packaging 7 m 19 s, in total 4 h 10 m 45 s (`phases.csv`) [V]. The new beam, the optimisers and the evolution stage were written during the "optimisation" phase, so this split does not measure pure computing time.
11. **Conversation record.** Raw tool outputs of the conversation are unavailable, so the reasons for several decisions can only be inferred from code and logs. The exact AI model version is not recorded in the files [U].

**Evidence for exact reproducibility of the beam stage.** The two smoke tests recomputed windows 1,371 and 1,380 with the packaged code. The stored results are identical to the last digit to those of sweep 3, for all 200 tours per window [V]. The beam contains no random element in the code [V]. On the same machine and with the same package versions, sweeps 3 and 4 should therefore be repeatable from their job lists, which were not delivered [I]. From the basin hopping step on, the results of the two smoke tests differ [V]. At that time `run.py` took its seed from the clock, which explains the difference [I]. The delivered version uses a fixed seed by default [V].

**Corrections to the delivered README**

- It says the log covers "every solution passed to the official evaluator". This is too broad. The kernel check, export, verification, audit and smoke tests are not included [V].
- It calls large burns after the first fly-by "the biggest single gain". Sweep 3 added 16,390 points, but sweep 2 had added 20,486. Sweep 3 also changed the openings, the date grid and other limits at the same time, so the effect of the burn limit alone was not isolated [V].
- Its progress table says the search "passes 1st place" after 16 min 25 s. This refers to the archive score of all logged tours. The score of the best 100 tours at that time was not recorded [V].
- It states a median burn of 588 m/s after the first fly-by, and more than 300 m/s in 81 tours. This was not re-checked, because it would require recomputing the trajectories [R].

**What can be reproduced exactly:** the score −5,907,097.769 and its feasibility, from `submission.json` and the official evaluator with pykep 2.6.4. **What can be reproduced only approximately:** the performance of the complete algorithm, with new runs of `run.py`.

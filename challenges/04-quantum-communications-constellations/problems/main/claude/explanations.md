# Retrospective report: optimization experiment for ESA SpOC 2, Quantum Communications Constellations

Report date: 20 December 2026. The experiment ran on 19 December 2026, 18:38:56 to 21:22:35 local time (CET).

## 0. Basis of this report

No optimization, evaluation or code change was made for this report. It uses the files in the experiment workspace, arithmetic on values already stored in them, and the conversation record. SHA-256 fingerprints of 206 workspace files were identical before and after the file analysis.

Each claim carries its source:

- **[F]** verified in a file that still exists.
- **[C]** recorded only in the conversation. Most console output from the development phase was not saved and is no longer visible, so these values cannot be rechecked.
- **[I]** retrospective interpretation.

Main outcome: the final set of 100 designs scores **−6533.463** with ESA's unmodified code, and all 100 designs are feasible [F: `run/official_log.csv`]. The public leaderboard showed −6466.645 as its best score before and after the run [C]. Nothing was submitted, so first place is an estimate, not a platform result.

**Terms.** "Official evaluation" means ESA's `constellations_udp.py`. "Kernel evaluation" means the re-implementation in `kernel.c`. "Screening" means the approximate pair score inside the kernel. "η=1000 archive value" is the staircase hypervolume (×10⁴) over J2 = 0.16 to 1.40 and is not a full challenge score.

## 1. Chronological summary of the approaches

Times are CET on 19 December, from file timestamps unless marked.

| Time | Step | Recorded result |
|---|---|---|
| 18:38–18:43 | Read official materials; built a Python 3.9 / pykep 2.6.4 environment | Evaluator from the ESA website is identical to the GitHub copy used [F] |
| 18:43–18:52 | Evaluator 1: numba re-implementation (`qcc_fast.py`) | Of 60 random designs, 30 had official J1 < 1.2; 29 of these agree within 1e-5, one differs by 4.0e-4 [F: `tf.txt`]. Speed 96–989 µs per design [F] |
| 18:52–18:56 | Evaluator 2: C kernel called from Python | About 2e-8 agreement in J1 on feasible test designs [C] |
| from 18:56 | Approach A: simulated annealing of complete designs from random starts at six budgets (`explore1.py`, `search.py`) | Output not saved. A rough extrapolation of about 6,400 was stated [C]; it was never measured |
| 19:01–19:10 | Approach B: pool search. One constellation ("half") is screened against many stored partners (`pool.py`, `run1.py`, seed 0, uniform random halves) | η=1000 archive value 5839.81 [F: `pool_0.pkl`] |
| 19:11–19:13 | Analysis of good designs (`an1.py`–`an3.py`) | Near-resonant yearly drift identified; output not saved [C] |
| 19:13–19:22 | Approach C: pool search with resonant sampling and faster screening, two islands (seeds 11, 12) | 5863.07 and 5865.65 [F: `r11.log`, `r12.log`, pickles] |
| 19:23–19:28 | Low-budget stage with free η (`low.py`, seed 1, 44 levels) | Hypervolume for J2 < 0.16: 617.53 [F: `low_1.pkl`] |
| 19:29 | First assembled set, 76 designs, scored officially | **−6486.237**, all feasible [F: `dev_official_log.csv`] |
| 19:30–19:34 | Operator comparison, learned three-link costs, ideal-relay bound, cheaper fixed-rover evaluation | Output not saved [C] |
| 19:35–19:43 | Consolidated optimizer (`optimizer.py`); 32 versus 64 candidate rovers | 5856.60 (32, seed 101) and 5868.12 (64, seed 102) [F] |
| 19:44 | All development archives merged | 5874.42 [F: `dev_master.pkl`] |
| 19:44–19:53 | Full pipeline test from scratch, nominal 4 min, seed 9 | **−6497.524** officially [F: `smoke/official_log.csv`] |
| 19:53–19:55 | Final selection step rewritten | Code in `optimize.py` [F] |
| 19:55–21:08 | **Production run**, nominal 70 min, seed 2026, no warm start | **−6533.463** officially [F] |
| 21:08–21:22 | Robustness check, packaging, two clean-folder tests | −6474.501 (2 min, seed 5) and −6484.674 (1 min, seed 3) [F: `/tmp/clean/t2`, `/tmp/c2/spoc2_qcc/t`] |

## 2. The final optimization algorithm

Source: `optimize.py`, `optimizer.py`, `qcc_eval.py`, `kernel.c` [F]. Except where stated, this section is verified from the code.

### 2.1 Type and representation

The method is a hybrid, archive-based metaheuristic: multi-start "islands", crossover of constellation halves, phase-aware mutation, and simulated annealing. It is not a standard library algorithm.

- A design has 10 continuous variables, 6 structure integers (S, P, F for each constellation) and 4 rovers.
- The kernel chooses the rovers. For each design it finds the cheapest compatible quadruple exactly by a sorted branch-and-bound search. During annealing the quadruple is held fixed and re-optimized every 25 iterations.
- For J2 ≥ 0.16 the search archive has one bin per total satellite count N (16 to 140) with η₁ = η₂ = 1000, so J2 = N/100.
- For low J2 it has 60 budget levels, 0.185·((l+0.6)/60)² for l = 0 to 59, with η₁ and η₂ free.

### 2.2 Evaluation model

- SGP4/SDP4 propagation at 10 yearly epochs, the same line-of-sight and zenith rules as the official code, and shortest paths of up to 3 links (up to 4 in the final selection).
- **Differences from the official code:** paths through a rover as intermediate node are ignored; visibility thresholds carry small safety margins (30 m on the line-of-sight radius and 1.99999 instead of 2 for 1/cos θ); positions are stored in single precision; unreachable pairs receive a softer penalty than the official 10⁴.
- On the final 100 designs the largest J1 difference from the official code was 1.86e-8 [C: output of `validate.py`].

### 2.3 Initialization

Each island starts from 60,000 random pairs of resonant halves. The best 15,000 by J1 that pass the distance check are offered to an archive. The sampler (`resonant_half`) draws:

- structure S, P, F at random, with at most 70 satellites per constellation;
- altitude 1.3–1.8 (first constellation) or 2.3–3.5 (second) planet radii;
- tilt 0.25–1.05 rad, prograde or retrograde with equal probability;
- node drift near the planet's yearly rotation of 51.75° (modulo the plane symmetry) and a small yearly longitude drift.

### 2.4 Search operators

**Mutation (`mutate_half`)** applies 1 to 3 moves per half:

- phase rate, pivoting at mid-mission;
- a jump to another altitude with the same yearly phase pattern;
- inclination, or eccentricity, at constant phase rate;
- orbital phase;
- altitude at constant node and phase rate;
- with 5 % probability in block search, ±1 on S, P or F.

**Block search (crossover)** per iteration:

- up to 160 partner halves are drawn from the archive, weighted towards the front;
- 16,000 candidate halves are created, 15 % new resonant samples and 85 % mutations;
- every candidate is screened against every partner;
- the best 5,000 pairs at most are evaluated with the kernel. The logs imply this cap was reached in every production iteration [F: `run/batches_w*.csv`].

### 2.5 Local search

**Joint annealing (`anneal`, `refine`)** perturbs one or both halves at fixed budget, with Metropolis acceptance. Temperature and step size fall geometrically with elapsed wall-clock time.

| Use | Chains | Start temperature (J1) | Start step | Duration |
|---|---|---|---|---|
| Refine, phase 1 | ≥ 400 | 10^−4.3 to 10^−3.2 | 10^−1.3 to 10^−0.2 | 10 s |
| Refine, phase 2 | ≥ 500 | same | same | 25 s |
| Low budget, new designs | ≤ 240 | 2·10⁻³ | 0.7 | 8 s |
| Low budget, archive members | archive size | 10^−4.3 to 10^−2.8 | 10^−1 to 10^−0.2 | 14 s |
| Polish, η=1000 / low budget | ≤ 150 / near-front set | 10^−5 to 10^−4 | 10^−1.8 to 10^−0.8 | 20 s / 12 s |
| Final polish | 4 per selected design | 10^−5.3 to 10^−4 | 10^−2 to 10^−0.7 | 30 s per round |

Ranges are sampled log-uniformly for each call.

### 2.6 Phases and stopping criteria

The only stopping criterion is wall-clock time. There is no convergence test.

| Phase | Share of 70 min | Content | Recorded outcome [F: `run.log`] |
|---|---|---|---|
| 1 Islands | to 50 % | Islands of at least 45 s, each merged into a master archive, then 2 × (14 s block search + 10 s refine) on the master | 38 islands; island values 5846.9–5877.4, median 5856.1; master 5908.9 |
| 2 Master | to 70 % | 20 s block search + 25 s refine per round | 32 rounds over both workers; 5910.43 |
| 3 Low budget | to 90 % | `low_round`, with η-split sweeps over all levels | 48 rounds; J2 < 0.16 part 617.79 → 620.94 |
| 4 Polish | to 96 % | Low-temperature annealing with all 100 rovers | 16 rounds; 5910.46 and 620.96 |
| 5 Final selection | 336 s nominal | Select best set; refine η split on 260 budgets up to J2 = 0.30; 10 polish rounds; exact dynamic program for the best 100 | 6531.48 → 6533.12 → 6533.46 |

Two worker processes ran with independent random streams and exchanged archives through files.

**Other settings:** archive size per bin 10 (islands), 16 (master), 12 (low budget); archive margin 0.003 (islands) and 0.0025 (master); screening slack 1.2·10⁻³; 32 candidate rovers in phases 1–3 and all 100 afterwards.

### 2.7 Constraint handling

- **Rover spacing (3000 km):** hard feasibility by construction. Only compatible quadruples, by the official formula, are considered.
- **Satellite spacing (50 km):** designs below 50.5 km are rejected in the search, and below 50.2 km in the final selection. The check ignores line of sight, so it is stricter than the official rule.
- **Bounds:** eccentricity and inclination are reflected; moves with an out-of-range semi-major axis are rejected; η is clipped to [1, 1000]; structure integers are clipped or wrapped.
- **Budget:** J2 is fixed by construction through the η split.
- **Unreachable mothership–rover pairs:** penalized in J1, not removed.

## 3. Principal difficulties and the changes made

| Difficulty | Observable change |
|---|---|
| The shell could not reach ESA's download server [C] | Evaluator read through a web tool; GitHub copy used. The two are identical [F] |
| pykep 2 was not offered for the installed Python 3.13 [C] | Separate conda environment [F] |
| Official code is slow, about 0.32 s per design and process [F: timestamps in `run/official_log.csv`] | Re-implemented evaluator |
| Numba loops did not vectorize well; 278–989 µs for 48 or more satellites [F: `tf.txt`] | Kernel rewritten in C [F] |
| Programming errors: a wrong vectorized logarithm, and a crash in the first start of `run1.py` [C] | Corrected before the recorded runs |
| J1 is very sensitive to semi-major axis, because it sets the orbital phase at yearly samples [I] | Moves defined in phase rate, node rate and altitude |
| Early stagnation of the first pool run [C] | Resonant sampling, larger archive (6 → 10 per bin), later many short islands [F] |
| Many paths need three links, which screening does not compute | Stand-in cost changed 36 → 34.4 → learned per epoch, mothership and rover; slack added; hits re-evaluated [F for the final form] |
| Evaluation cost of three-link paths | Fixed-quadruple evaluation and skipping of irrelevant relays [F] |
| Final selection took 242 s after a 4-min search [F: `smoke/` timestamps] | Restricted to near-front designs; a polish step was added |
| Too many evaluations for a full CSV | Only accepted designs and batch counts were logged (section 6) |

## 4. Approaches abandoned or replaced

| Approach | Replaced by | Recorded evidence |
|---|---|---|
| Numba evaluator | C kernel | Timings in `tf.txt` [F]. The C timings were not saved [C] |
| Approach A, annealing from random complete designs | Pool search | No saved output. Annealing itself was kept as the refine operator |
| Uniform random halves | Resonant sampling | 5839.81 (`pool_0.pkl`) versus 5863.07 and 5865.65 [F]. **Confounded:** run length, process count, archive size, screening speed and stand-in cost changed at the same time |
| Few long islands | Many short islands with a master archive | Seed 102 gained 2.5 between 259 s and 431 s [F: `i102.log`]. In production the master rose from 5864.7 to 5908.9 over 38 islands [F] |
| 64 candidate rovers | A revised list of 32 | One run each, different seeds. The 64-rover run scored **higher** (5868.12 versus 5856.60) but screened 1.09 million halves against 2.00 million in similar time [F: `devlogs/`]. The evidence does not show that 32 is better |
| First final-selection routine | Current `final_selection` | Timing above [F]. The earlier source version was overwritten |
| Equal use of new and mutated halves (50:50) | 15:85 | Based on `an4.py`; its output was not saved [C] |

**Operator evidence that survives:** in the two logged test islands, after the first block batch, refine gained 24.8 and 36.8 archive points in 158 s and 146 s. Block search gained 6.2 and 6.3 in 254 s and 245 s [F: `devlogs/batches_w1.csv`, `batches_w2.csv`]. The operators ran alternately, so their effects are not independent [I].

**Kept without demonstrated benefit:** the learned stand-in cost. No saved file shows an improvement from it, and the conversation record suggests little effect on screening error [C].

**Not used in the final result:** the development archives. Merging them afterwards would have changed the hypervolume from 6533.4629 to 6533.4650 [C]. They were not merged.

**No ablation study was performed.** The relative contribution of each component is therefore unknown.

## 5. Generated files

### 5.1 Delivered package (`spoc2_qcc_package.zip`)

| File | Purpose | Verify the final score | Re-run the search |
|---|---|---|---|
| `solutions.csv` | Final 100 designs, objectives, constraints | **Yes** (or the JSON) | No |
| `solutions.json` | The same designs in submission format | Alternative | No |
| `optimize.py` | Main program, phases, final selection | No | **Yes** |
| `optimizer.py` | Operators, archive, logging | No | **Yes** |
| `qcc_eval.py`, `kernel.c` | Fast evaluator | Only for `validate.py` | **Yes** |
| `setup_official.py` | Downloads ESA's code and data; creates `pos_m.npy` | **Yes** | **Yes** |
| `environment.yml` | Software environment | **Yes** | **Yes** |
| `official_eval.py` | Official scoring with a CSV log; reads `.npy` files | No | For scoring |
| `validate.py` | Kernel versus official check; scores `solutions.csv` | **Yes** | No |
| `merge_logs.py` | Builds `evaluation_log.csv` | No | Optional |
| `APPROACH.md` | Earlier description (see corrections in 6.4) | No | No |
| `logs/` (4 files) | Accepted designs, official evaluations, batch counts, console log | No | No |

ESA's `constellations_udp.py` and `rovers.txt` are required but are not in the package. `setup_official.py` downloads them and reports whether their checksums match.

`APPROACH.md` and `evaluation_log.csv` were also delivered as separate files.

### 5.2 Workspace files that were not delivered

- **`run/`**: raw production output, including `solutions.npy`, `solutions_F.npy`, per-worker logs and the final archives (`master_w*.pkl`, `low_w*.pkl`).
- **`smoke/`, `devlogs/`, `pool_*.pkl`, `isl_*.pkl`, `low_1.pkl`, `dev_master.pkl`, `r11.log`, `r12.log`, `i101.log`, `i102.log`**: development results.
- **`explore1.py`, `search.py`, `pool.py`, `run1.py`, `low.py`, `island_test.py`, `assemble.py`, `merge_*.py`**: superseded search and merging code.
- **`an*.py`, `calib*.py`, `bound.py`, `test_*.py`, `t_*.py`, `prof.py`, `vt*.py`, `robust.py`, `gen_ref.py`**: analysis and test scripts.
- **`ref.npz`, `tf.txt`**: 60 official reference evaluations and the numba validation output.
- **`t_*.txt`, `finish.py`, `fin.txt`**: timing stamps and packaging.
- **`_kernel_*.so`**: ten compiled kernel versions. `_kernel_4797cdf08f0c.so` matches the final `kernel.c`.

None of these is needed to verify the final score. They are the only evidence for much of sections 1 and 4.

### 5.3 Executed versus packaged code

`optimize.py`, `qcc_eval.py` and `kernel.c` in the package are byte-identical to the executed files. `optimizer.py` differs in one line: the logger now writes 17 instead of 10 significant digits [F].

## 6. Completeness of the evaluation logs

**The logs do not contain all objective function evaluations of the experiment, nor all evaluations of the final algorithm.** They contain a selected subset of the production run.

### 6.1 What is logged

| File | Content |
|---|---|
| `evaluation_log.csv` | 147,688 rows: 147,588 designs accepted into a worker's archive during the production search, plus 100 final official evaluations |
| `official_evaluation_log.csv` | The 100 final official evaluations, including constraints |
| `evaluation_batches.csv` | 454 batch rows with counts for the seed, block, refine and low-budget stages |

### 6.2 What is missing from the production run

- **Rejected designs.** The worker counters reach 66,403,748 kernel evaluations, so about 0.2 % have an individual row. Another 2.96 billion approximate pair screenings appear only as counts [F].
- **Part of the counts.** The polish phase has no batch rows; its roughly 5.9 million evaluations are visible only through the counter in `evaluation_log.csv`. Evaluations for the learned stand-in cost were not counted.
- **The whole final selection stage.** Its budget-grid and polish evaluations were neither logged nor counted: `accepted_wfinal.csv` contains only a header. The 66.4 million is therefore a lower bound.

**Consequence for the final designs.** None of the 100 final designs matches a search-log row in all 16 search parameters. They appear only as final official evaluations. Each has a logged design with the same structure and with semi-major axes and inclinations within 10⁻³ (planet radii, radians), but their exact derivation cannot be traced [F].

### 6.3 What is missing from the rest of the experiment

None of the delivered logs covers development. Partial workspace records exist:

| Source | Recorded content |
|---|---|
| Seeds 11 and 12 | Counts only: about 3.25 million kernel evaluations (initial samples excluded), 762 million screenings |
| Seeds 101 and 102 | About 4.05 million evaluations; 11,253 accepted rows |
| Pipeline test | About 3.05 million evaluations (lower bound); 13,713 accepted rows; 100 official evaluations |
| First snapshot | 76 official evaluations |
| Approaches A and B (seed 0), low-budget stage, operator comparison, calibration, timing tests | No evaluation counts saved |

Official evaluations for validation, robustness and clean-folder tests are also outside the delivered logs. A total for the whole experiment is unavailable.

### 6.4 Corrections to earlier statements

These points in `APPROACH.md` or the earlier chat summary need correction before publication:

1. **"Largest single gain."** The claim that resonant sampling (in the chat summary, together with the faster evaluator) gave the largest gain is not supported by an ablation. The available comparison is confounded (section 4).
2. **η saturation.** `APPROACH.md` says good designs above J2 ≈ 0.16–0.2 use η = 1000 for both constellations. In the final set, 8 of the 35 designs with J2 ≥ 0.16 have one η below 1000, up to J2 = 0.272.
3. **Batch log.** It was described as covering everything evaluated by the two workers. It omits the polish phase and the stand-in cost evaluations.
4. **Blank rover columns.** 17,843 search rows (12 %) have none, because recomputation after the run did not reproduce the logged J1. Parameter rounding and non-optimal rover choices were given as the causes. This is plausible but was not tested directly [I].
5. **"Exact evaluations"** are kernel evaluations, not official ones, and most used a fixed rover quadruple.
6. **Exploratory time (42:00).** This is a sum of seven durations typed into `finish.py`. Three can be checked against files. It omits some computing, such as the operator comparison, which was counted as implementation.

`set_score_so_far` in `evaluation_log.csv` was computed after the run and ignores the 100-design limit. `elapsed_s` counts from the start of the production run, not of the whole task.

## 7. Limitations affecting reproducibility

**The final score is reproducible; the search path is not.**

1. **Time-based control.** Phase lengths and annealing schedules depend on wall-clock time, so the number of iterations depends on machine speed and load.
2. **Asynchronous workers.** Archive exchange depends on timing. The same seed will not give identical results.
3. **One production run.** There are no repeated runs at the same budget, so no variance or confidence interval is available. The shorter runs (−6474.501, −6484.674, −6497.524) used different time limits and seeds, and the last used an earlier selection routine.
4. **Tuning on the same problem.** The production run used no development designs, but its sampler, parameters and rover list came from development runs on the same instance. The 70 minutes do not include that effort.
5. **No version control.** Files were edited in place. Earlier versions of several scripts are lost or recoverable only from the conversation.
6. **Unsaved output.** Several development results exist only as statements in the conversation.
7. **Software differences.** Production ran under the system Python, not the packaged environment. The versions installed now are Python 3.13.18, NumPy 2.5.3 and gcc 13.3.0; they were not recorded at run time. Official scoring used Python 3.9.23, NumPy 2.0.2, pykep 2.6.4, sgp4 2.25 and pygmo 2.19.7. `environment.yml` pins only Python and pykep.
8. **Hardware.** The kernel is compiled with `-march=native`. The machine reports 2 CPU cores, but the CPU model was not saved at run time.
9. **Numerical sensitivity.** Decision vectors must be used at full precision. Random position errors of 1 m changed the official score by about 4·10⁻⁶; errors of 100 m changed it by 4.9 points [C].
10. **External dependencies.** `setup_official.py` downloads from the `main` branch of ESA's repository. The version used was commit `fac5a6a` (22 April 2023).
11. **Evaluator version.** The challenge's problem page and About page link differently named evaluator files. Only the problem-page file was used; the other was not compared.
12. **No platform confirmation.** ESA's server has not scored the result.

**Unavailable information:** the total number of evaluations in the experiment; the exact lineage of each final design; the contribution of individual components; complete timings of the exploratory runs; and the source of intermediate kernel versions, apart from edits visible in the conversation.

# Luna Tomato Logistics — retrospective of the 18 December 2026 experiment

**Scope and evidence.** This report covers Matching I, Matching II and Trajectory Matching. I inspected the supplied `12 Luna Tomato Logistics.zip` read-only, compared stored representations, counted log entries and checked recorded hashes. I ran no experimental code, optimization or objective evaluation and changed no experimental artifact. Paths below are relative to the project folder inside the ZIP.

**How to read the evidence.** Scores, times and counts below come from the archived records unless attributed to the original conversation. Code describes what the saved implementation does. A replay is a shorter procedure for recovering a result discovered during exploration. Where the evidence only supports an interpretation, I label it accordingly.

## 1. Results and chronology

ESA minimizes negative delivered weight. The following are the best **recorded local** results. Evaluation numbers are specific to each problem and ordered by completion. Elapsed time starts at that problem’s first timed run.

| Problem | Best recorded score | First occurrence | Elapsed seconds | Transfers |
|---|---:|---|---:|---:|
| Matching I | −33567.56399999998 | 5,895 · `div2#109` | 1,186.611738 | 4,483 |
| Matching II | −73815.84700000014 | 522 · `final#59` | 383.290504 | 9,184 |
| Trajectory Matching | −526064.3204493131 | 6 · `006_optimized.json` | 1,030.860741 | 400 |

The public snapshot in `standings.json` was retrieved at 22:05:40 UTC on 18 December. Matching I equalled the leader at stored precision. Matching II exceeded the leader’s delivered weight by 10.257 and Trajectory Matching by 3,242.785716 kg. `comparison.json` estimates first overall with 36.777778 points if the exact tie is placed second. Tie ordering was unverified. No submission was made. These are historical comparisons, with no official placement or proof of global optimality.

### Sequence of work

The searches overlapped. The timeline uses `timing.json`, the two `matching/*-timings.json` files, the evaluation journals and the original execution record. Times are UTC.

| Time | Recorded activity |
|---|---|
| 21:41:35–21:44:09 | Retrieved the official materials, examined scoring and prepared the first matching implementation. All evaluator and input files were available by 21:42:43.649. |
| 21:44:09–21:46 | Matching I started at 21:44:09.585 and II at 21:44:11.742. Calibration, parameter sweeps and longer message-passing runs led to crossover, local exchange and guided searches. Timed direct-flight experiments started at 21:45:04.702. |
| 21:46–21:51 | Matching searches varied the allowed transfers and reinforcement schedules. Matching I reached −33,565.989 at 21:48:36, row 623. The direct trajectory plan returned at 21:49:44. Matching II reached its final best at 21:50:35. Backward propagation and orbit fitting supplied alternatives to direct flights. |
| 21:51–21:56:30 | Matching II’s replay and separate check recovered its winner. Matching I explored restricted integer programs, populations and exchanges. The mixed trajectory plan scored, followed by a revised Earth–Moon pairing based on delivery capacity. |
| 21:56:30–22:03 | Matching I reproduced the earlier incumbent and tested smoother prices, changing biases and sequential updates. Trajectory work included local descent, recovery of interrupted scores and an 11-iteration warm replay. Its final score returned at 22:02:15. |
| 22:03–22:06:56 | Six diversification runs, exchanges and further recombination extended Matching I. Its winner first appeared at 22:03:56 and was replayed at 22:04:37. The last logged call finished at 22:04:57. The standings snapshot, packaging and delivery checks followed. |

`timing.json` records 68.477 s for initial research, 85.936 s for setup and initial implementation, and 1,247.653 s from the first optimization start through the last official score. That totals 1,402.066 s. The original delivery record adds 119.495 s through file verification, giving **1,521.561 s (25 min 21.561 s)** overall. The ZIP’s timing file ends at the last score. Later research and coding overlapped optimization, so these intervals do not measure separate labor or CPU costs.

## 2. Final discrete matching algorithms

### Shared representation and operators

`official/matching_i.py` and `official/matching_ii.py` interpret one bit per candidate Earth–Moon–destination triple, with 25,000 and 92,103 bits respectively. Reusing an identifier within any of the three classes returns zero. Feasible sets receive the negative sum of selected weights. The search uses zero-based indices and integer thousandths of the weights. ESA scores the original weights.

- **Reinforced max-sum message passing.** Start prices and reinforcement at zero. Add seeded Gaussian perturbations and optional population biases to transfer weights. A transfer bids at each endpoint after subtracting prices at its other two endpoints. The highest and second-highest bids give each transfer the best competing bid. Update prices by a fraction of the discrepancy, then reinforce promising residual margins. Sort by final margin and greedily accept transfers whose three endpoints remain free.
- **Two-parent crossover.** `crossover.cpp` retains common transfers. Conflicts between the remaining parents form a bipartite graph. A minimum cut gives a minimum-weight vertex cover. Its complement maximizes retained weight within those two parents’ union.
- **Local exchange.** `local.cpp` fills available positive-weight transfers, removes a selected transfer and searches replacements that may displace other transfers. Randomized depth-first search uses endpoint prices and cumulative loss to prune branches. Depth limits are 14 initially and 60 subsequently. Mode 0 requires positive gain. One budget unit represents 1,000 search nodes. Only the resulting vector goes to ESA’s local evaluator.

### Matching I

`diversify.py` and `recipe.first` use rows 1–5,448. Among scores below −33,510, keep the first vector per score rounded to three decimals. Process them best first, retaining up to 160 representatives differing from every previously retained vector in more than 400 bits. Restrict the search to their union.

Six workers each ran 85 message-passing trials. They varied the update rule, noise, reinforcement and population bias. A penalty tracked recent deviations from average selection frequency and reset every 15 trials. Scores below −33,558.5 triggered three crossovers and a mode-0 exchange with budget 4,500. A score below −33,563.5 after exchange triggered another crossover. The early-stop target below −33,567.5641 was never reached.

The decisive trial was `div2#106`, outer seed 32535, zero-based iteration 30. The reset made the accumulated penalty zero despite logged decay 0.97 and penalty 32. For an allowed transfer the bias was `−15(f − 0.5) + 12a`, where `f` is its frequency among the top 20 and `a` indicates membership in representative two, row 5,274.

`probe.cpp` used seed 535435, noise 7, update fraction 0.75, strength 0.16, scale 400 and mode 33. It updated the three classes sequentially, smoothed margins at rate 0.25 and reinforced positive averages with a quadratic ramp. It could stop after 14 consecutive rounds without sign changes after index 80. The log shows the full 8,500 rounds.

| Matching I row | Operation | Recorded score, rounded |
|---:|---|---:|
| 5,892 | Sequential message passing | −33,565.884 |
| 5,893 | Cross with row 5,274 | −33,567.280 |
| 5,894 | Cross with row 698 | −33,567.494 |
| 5,895 | Cross with row 4,030 | −33,567.564 |

The subsequent exchange and crossover with row 623 preserved the winner. The separate `exchange` run peaked at −33,567.091 and `fuse` tied the winner. The four `finalrecipe` rows 6,810–6,813 match the four vectors above exactly. This replay depends on the earlier population and stops after the third crossover.

### Matching II

The historical `active` run produced the decisive parents at rows 457 and 463. Both log `k=150`, an upper limit on the number of ranked parents used to form the allowed union. The rows do not identify every parent available at that instant. The `final` run performed 58 crossovers. The 15th, row 478, combined the current descendant of `active#25` with `active#19` and improved −73,813.808 to −73,813.968. The remaining crossovers preserved that score. One mode-0 exchange, seed 26987 and budget 5,000, reached −73,815.847 at row 522.

`recipe.second` reproduces the result from the input data in 110 calls. It builds a union from 30 calibration schedules of 220 rounds, 36 schedules of 600, 1,400 or 3,000 rounds and 40 schedules cycling through 2,200, 4,000, 8,000 and 1,600 rounds. `run.calibrate` and `recipe.second` specify the seeds, modes and coefficients. These are the `cal`, `tune` and `long` families. Other workers’ results were interleaved in the historical journal.

| Restricted search | Seed | Noise | Update fraction | Strength | Scale | Mode | Logged step index |
|---|---:|---:|---:|---:|---:|---:|---:|
| Parent 1 | 7418698 | 2 | 0.44 | 0.33 | 800 | 12 | 7,265 |
| Parent 2 | 8817408 | 5 | 0.44 | 0.20 | 800 | 2 | 8,361 |

Both used `kernel.cpp` with a 12,000-round cap and early stopping after 11 consecutive sign-stable rounds after index 20. Mode 12 rewards clipped positive margins with an extra ramp factor. Mode 2 rewards a positive sign. Replay rows 629–632 match historical rows 457, 463, 478 and 522 respectively. The replay thus required one crossover and the same exchange. Row 633 was a separate check.

## 3. Trajectory Matching

### Recorded designs

`results/trajectory/evaluations.csv` gives the following completion order. Filenames reflect design order. The fifth result was a retry of an earlier design.

| Call | JSON file | Elapsed seconds | Recorded score | Flights over 15 days |
|---:|---|---:|---:|---:|
| 1 | `001_direct.json` | 280.122506 | −309990.1671645838 | 0 |
| 2 | `003_mixed.json` | 488.286304 | −519778.31619780144 | 288 |
| 3 | `004_capacity.json` | 683.045407 | −523491.95033312065 | 324 |
| 4 | `005_polished.json` | 718.153804 | −525968.8295732276 | 325 |
| 5 | `002_capture.json` | 819.952245 | −265721.198085182 | 397 |
| 6 | `006_optimized.json` | 1,030.860741 | −526064.3204493131 | 325 |

Each saved vector contains 400 records of 21 numbers. Each record specifies three IDs, an epoch, the initial six-component state, three impulse vectors and two coast durations. Each identifier occurs once within its class. The designs use departure and arrival impulses with zero middle impulse.

`official/trajectory_matching.py` propagates the flights, checks impacts and orbit matching, checks uniqueness and returns zero on validation failure. The orbit tolerance is `1e−6` for semimajor-axis error divided by the distance unit, eccentricity error and inclination error in radians. Delivered mass is the smaller of `5000 exp(−Δv/(311 g₀)) − 500` and `(200 − t) × rate`, where `t` is the sum of the two coast durations in days. The score is the negative total.

### Construction and search

1. **Pair orbits and build direct alternatives.** `trajectory/pairs.py` uses linear assignment with a parabolic periapsis impulse estimate and an inclination penalty. `direct/solve.py` initializes nine variables from an Earth transfer ellipse and lunar hyperbolic approach. SLSQP minimizes total impulse subject to six position and velocity continuity equations at a point 0.24 nondimensional time units before arrival. Settings are 45 iterations, `ftol=5e−12` and `eps=1e−7`. Residuals below `1e−3` qualify for up to ten least-squares Newton corrections. Acceptance requires residual below `1e−10` and an endpoint check.
2. **Generate low-energy alternatives.** `trajectory/seeds.py` samples lunar periapsis orientation, radius, energy and solar phase, then integrates backward under the evaluator’s bicircular dynamics. The three completed batches used seeds 2, 23 and 4 with 220,000, 100,000 and 220,000 samples respectively. The broad seed-23 batch propagated up to 40 nondimensional units, the others 35, with tolerance `2e−13`. `bridge.read` filters durations to 12–35 nondimensional units, Earth energy to (−0.82, −0.145) and lunar energy below −0.035.
3. **Fit trajectories to target pairs.** Rank seeds by scaled differences in inclination and log radius plus estimated impulse cost. Fix both inclinations and periapsis radii. Adjust two angles and energy at each end and both epochs. Variational equations provide derivatives for six midpoint continuity equations. `bridge.correct` normally allows 13 scaled least-squares Newton iterations with residual below `2e−11` at the target. `screen.py` propagates forward and tests orbital errors and altitude crossings at 99 km above Earth and 30 km above the Moon.
4. **Account for delivery limits.** `partition.py` groups destinations by maximum daily rate. The 39 below 4 kg/day and 34 from 4 to below 8 receive priority when allocating suitable lunar orbits. A revised assignment uses approximate payload, inclination and speed adjustments. It allocates 73 pairs to direct design and 327 to capture searches. For the lowest-rate group, `direct/fast.py` also minimizes time with a 696 kg payload floor, a 1 g design margin and a join 0.11 units before arrival. Destination choices remain adjustable. Only 13 Earth–Moon pairs are common to the initial and revised lists.
5. **Recover difficult pairs.** The archived cold driver uses the first 150,000 samples from each large batch and the full smaller batch for `c1`. It refines the initial pairing in `p0–p3` and the revised pairing in `q0–q3`. For `c1/p/q/fill` the respective per-pair candidate limits are 12/16/12/200, policy divisors 19/4/3/12 and retained improvement limits 1/2/2/2. The duration limit is 165 days. Error cutoffs are `1e−7` for `c1` and `5e−8` thereafter. Six missing pairs received direct fallbacks. `fill` recovered three. `follow.py` tried up to 32 sources with 1, 5 or 14 continuation stages. `add` supplied Earth 283 to Moon 254. Two fallback flights remained in the final plan.
6. **Reduce impulse locally.** `polish.py` starts from the lowest-impulse candidate per Earth ID in `q` and `fill`. It projects the cost gradient onto the two-dimensional null space of the scaled continuity Jacobian using singular value decomposition. Each trial is corrected again with up to eight iterations. The initial step is 0.15. An accepted step grows by 1.35 up to 0.23. Rejections shrink it by 0.45, or 0.4 for a trial exceeding 161 days before correction. Advance requires gain above `1e−5` m/s, error below `2e−8` and corrected duration below 162 days. Stop at projected norm below 0.005, step at most 0.0015 or the iteration cap. The seven- and eleven-iteration versions start from the checkpoint separately. The `add` arcs enter after polishing.
7. **Choose flights and destinations.** `combine.solve` retains the best available flight for each fixed pair and destination, then maximizes the 400 × 400 delivered-mass matrix by linear assignment. `score.assign` assigns destinations again for those flights, minimizing lost payload with a `1e−10` preference for clipped spare capacity. ESA then scores the full vector. Exact assignment applies only to the specified matrix. The pairing and flight library were chosen heuristically.

## 4. Difficulties, changes and superseded approaches

| Recorded difficulty or earlier approach | Response and evidence |
|---|---|
| Matching I repeatedly returned the same incumbent | Three full-graph searches and two crossovers in `initial_first` reproduced −33,565.989. The 2,367 `islands` calls and the `probeA` and `probeB` runs did no better. The best `bias` score was −33,565.971. Later diversification and three crossovers improved the incumbent by 1.575. |
| Restricted mixed-integer optimization | `experiments/neighborhood.py` fixed common transfers and solved the residual problem with a four-second limit and node caps. Of 29 returned Matching I candidates, 15 with status 0 repeated the incumbent and 14 with status 1 were worse. The final replay omits this step. |
| Matching II’s early searches | Best scores for `cal`, `tune`, `long` and `deep` were −73,544.992, −73,792.084, −73,801.841 and −73,801.850. Restricted searches, crossover and exchange improved them. The replay retains the first three families to define the allowed transfers. |
| Direct-flight convergence and checking cost | `direct/partial.csv` contains ten checks from an interrupted run. The later generator reused an integrator and screened endpoints before full scoring. All 400 entries in `direct/direct.csv` passed the endpoint screen after correction, including five with unsuccessful SLSQP status. |
| Incorrect rate ordering | `trajectory/README.md` records that designs 001 and 002 assumed file order encoded lunar and destination IDs. The original diagnostic reported 159,600 mismatches among 160,000 rows. From 003 onward, `score.py` indexes the evaluator’s dictionary by explicit ID pairs. The early official scores remain valid for the vectors actually built. |
| Incomplete scoring processes | `interrupted.csv` lists two attempts on 002 and one on 004 without returned scores. Both inputs later scored successfully. `rescore.prepare` sets one thread, limits the compiler memory cache to 40 MiB and disables disk caching where supported. The cause of termination is unconfirmed. |
| Dependency and specification differences | Early single-flight diagnostics used a PyKEP 3 argument adapter. The experiment record identifies PyKEP 2.6.4 for complete scoring. `trajectory/README.md` reports a solar mass parameter near 332946.05 in the prose versus 328900.56 derived in the evaluator. Propagation followed the evaluator. |

**Interpretation.** The records support a benefit from combining complementary matching parents and accommodating rate limits. They do not isolate the effect of every change. In particular, 001 and 002 confound flight type with the rate-order error. Changes between 004 and 005 include an additional capture and local descent. The eleven-iteration plan delivered about 95.491 kg more than the seven-iteration plan in this experiment. No replicated comparison establishes an expected gain.

## 5. Evaluation-log coverage

**Finding.** The three main journals contain **7,794 documented, completed calls to ESA’s full-solution fitness functions** across exploration, replay and checks. They extend beyond the final algorithms. They are incomplete as a record of every numerical objective calculation made during optimization.

| Journal | Completed calls | Distinct stored vectors | Occurrences of final vector | Last elapsed seconds |
|---|---:|---:|---:|---:|
| `matching/matching-i.csv.gz` | 7,155 | 1,835 | 92 | 1,247.653 |
| `matching/matching-ii.csv.gz` | 633 | 301 | 3 | 702.643 |
| `results/trajectory/evaluations.csv` | 6 | 6 | 1 | 1,030.861 |

The matching journals have continuous global and within-run numbering across 42 and 13 runs. Matching I contains 2,847 message-passing results, 3,899 crossovers, 379 exchanges, 29 integer-program candidates and one verification. Matching II contains 419, 204, 9, 0 and 1 respectively. Matching I’s `verify` row 5,434 checked the **earlier** incumbent.

`Run.evaluate` calls ESA before writing and flushing each row. Original per-run logs recorded bit changes from the preceding vector. The consolidated journals store full Base64-encoded, most-significant-bit-first vectors, run labels, parameters, local and global elapsed seconds and UTC completion times. Matching II has one padding bit. Matching I has **two concatenated gzip members** with 5,448 and 1,707 data rows. A reader stopping after the first misses the winner. Both saved matching JSON vectors agree with their first winning rows.

The trajectory journal identifies each vector by filename and SHA-256. All six hashes matched. Its clock starts with the first timed direct-transfer experiment. `score.py` and `rescore.py` write different raw formats. The archived table consolidates successful calls, including retries, in completion order.

- `interrupted.csv` contains three additional attempted calls with no score. `arithmetic_checks.csv` contains six calculations on the same six designs without orbital or impact validation.
- `direct/` contains 480 individual trial records. `results/trajectory/designs/` contains 6,675 intermediate records. These counts cannot be added to the official call count. For example, `search.solve` skips failed corrections before logging, and `polish.descend` only yields corrected trials. The original `c1` output reported 894 correction attempts, 503 logged screens and coverage of 391 pairs.
- Message updates, internal exchange gains, integer solver nodes, propagation trials, finite differences, SLSQP cost calls, Newton iterations and assignment costs have no exhaustive common journal.

`REPORT.md` describes all completed official calls as logged. The counts, stored vectors and timing summaries agree with that claim. The archive lacks an independent call trace capable of ruling out an unlogged call or a process ending between return and write. The total number of internal objective evaluations is unknown.

## 6. File inventory and reproduction requirements

The supplied ZIP contains 129 project files. Its SHA-256 is `51776575c5605be3c08081e0ec35da006d95be93205dca71edbbc6ee4f19b488`. Directory entries, `__MACOSX` sidecars and `.DS_Store` files have no experimental role. Grouped names below expand to the listed alternatives or inclusive numeric ranges.

| Location | Files and purpose |
|---|---|
| Root | `README.md` gives setup and usage. `REPORT.md` records results. `timing.json` records phase and problem timings. `standings.json` stores the public snapshot, `ranking.py` computes comparisons and `comparison.json` stores them. `requirements.txt` pins Python dependencies. `pk2.py` and `pk2.env` install and expose PyKEP and Boost locally. |
| `official/` | `matching_i.py` uses `random_harder_5000.txt`. `matching_ii.py` uses `random_hard_10000.txt`. `trajectory_matching.py` uses `Earth_orbits.txt`, `Moon_orbits.txt` and `LTL.txt`. `urls.json` records sources and `sha256.txt` lists nine hashes, all matched. `submission_helper.py` formats JSON and is unnecessary for scoring. `__init__.py` marks the package. |
| `matching/` | `README.md` and `requirements.txt` document use and dependencies. For each of `matching-i` and `matching-ii`, `.json` is the winner, `.csv.gz` the journal and `-timings.json` the run summary. `solve.py` provides the command interface and archive decoder. `run.py` handles compilation, scoring and logging. `pool.py` loads parents and calls crossover and exchange. `recipe.py` specifies the replays. |
| `matching/` search code | `base.cpp` and `kernel.cpp` implement message-passing variants, `thermal.cpp` smooths competing bids, `probe.cpp` updates classes sequentially, `crossover.cpp` solves the cut and `local.cpp` searches exchanges. `diversify.py`, `exchange.py` and `fuse.py` explore alternatives, improve distinct starts and recombine runs. |
| `matching/experiments/` | `README.md` describes the drivers. Python files `tune, long, slow` vary schedules. `active, targeted, guided, relax, deep` vary support and priors. `thermal, refine, bias, diffuse, posterior` vary smoothing and biases. `evolve, small, refit` vary populations or fix agreements. `probe` changes update order. `islands, polish, localtest` explore crossover and exchange. `neighborhood, pairs` solve residual integer programs. Each name has suffix `.py`. |
| `direct/` | `README.md` and `__init__.py` provide documentation and package structure. `solve.py` and `fast.py` generate ordinary and minimum-time flights. `direct.txt` contains 400 flights with placeholder destinations. `trials.csv`, `partial.csv`, `direct.csv` and `fast_probes.csv` record 20 initial probes, 10 interrupted-run checks, 400 full-run screens and 50 speed probes respectively. |
| `trajectory/` | `README.md` and `__init__.py` document and define the package. `load.py` supplies ESA’s data paths. `run.py` orchestrates checks and searches. `pairs.py` produces `pairs.txt`. `partition.py` revises the pairing. `seeds.py`, `bridge.py`, `search.py`, `screen.py` and `follow.py` generate, fit, select, screen and extend flights. `polish.py` refines them. `combine.py` selects flights. `score.py` assigns destinations and scores. `rescore.py` checks saved plans. `audit.py` performs arithmetic checks. |
| `trajectory/warm/` | `short.txt`, `rush.txt` and `mshort.txt` store ordinary, fast and fallback flights. `q0.npz` through `q3.npz`, `fill.npz` and `add.npz` store flights and corresponding shooting states. `pairs.txt`, `missing.txt` and `rare.txt` document the revised pairing and unresolved subsets at successive stages. |
| `results/trajectory/` | The six JSON files in section 3 are the complete plans. `start.txt` records the time origin. `evaluations.csv`, `interrupted.csv` and `arithmetic_checks.csv` distinguish official results, incomplete attempts and arithmetic checks. |
| `results/trajectory/designs/` | All have suffix `.csv.gz`. `c1` records initial fits, `p0–p3` and `q0–q3` record the two pairing passes, `fill` and `add` cover difficult pairs, `short`, `rush` and `mshort` cover direct designs, and `top` and `top11` record the two descent budgets. |

### Which files are necessary?

- **Recover the exact decisions.** The decisions are in `matching/matching-i.json`, `matching/matching-ii.json` and `results/trajectory/006_optimized.json`. To check their scores, retain the corresponding official evaluator, its inputs, compatible dependencies and the expected relative data paths. The packaged `--check` and `trajectory.run check` interfaces also need their imported Python modules. The matching checks require no C++ compilation.
- **Regenerate the matching winners.** Both `--recipe` paths use `solve.py`, `run.py`, `pool.py`, `recipe.py`, `kernel.cpp` and `crossover.cpp` plus the official problem files. Matching I also needs `probe.cpp` and the earlier population in `matching-i.csv.gz`. Matching II also needs `base.cpp` and `local.cpp`. Neither recipe reads the winning JSON as a starting point. The generic randomized search in `solve.py` is a separate option.
- **Regenerate the final trajectory plan.** Retain the Python packages `trajectory/` and `direct/`, official trajectory files and environment. The documented warm path uses `--iterations 11` and the nine flight or state files in `trajectory/warm/`. The other three text files document pair selection and are unused by the warm path. The cold path rebuilds the libraries using `trajectory/pairs.txt`, which `pairs.py` can regenerate. Historical diagnostic CSVs and `direct/direct.txt` are unnecessary for these final paths.

## 7. Reproducibility limits

The recorded platform was x86-64 Linux, Python 3.12.16 and GCC 14.2.0 with NumPy 2.3.5, SciPy 1.17.0, heyoka 7.15.0 and PyKEP 2.6.4. The root setup recommends single-threaded OpenBLAS and OpenMP. PyKEP setup depends on external, checksum-pinned binary packages unless a compatible installation is available.

- The matching libraries compile locally with C++17, `-O3 -march=native -ffast-math`. Differences in processor, compiler or floating-point arithmetic can change close bids. Concurrent workers read evolving parent populations. Final pools cannot establish every earlier snapshot.
- The original execution record supports both compact matching replays and the final warm trajectory run. The latter took 214.191 s including 131.186 s in official scoring. The stages of cold construction were run during development. A complete run of the subsequently assembled serial cold driver is unverified.
- The original delivery also listed a separate `Luna-Tomato-Results.md` summary outside the project ZIP. It is absent from the supplied archive. The archive omits raw reverse-propagation pools, various intermediate arrays, original per-run change logs, temporary consolidation scripts and a complete process transcript. Seed indices depend on pool order. The exact early erroneous rate-construction code is absent from the corrected driver. Numerical differences can change which trajectories converge or pass screening.
- Individual drivers have budgets and stopping tests. No single archived controller specifies every exploratory choice or a campaign-wide stopping rule. Exact saved decisions, successful reduced replays and independent reproduction of the entire discovery process therefore have different levels of support.

**Publication conclusion.** The strongest reproducible evidence consists of the three saved decisions, the corresponding official scoring code and data, and the historical full-solution journals. The experiment demonstrates the recorded local results under the documented conditions. It does not establish a global optimum, an official competition rank or a complete count of all internal numerical evaluations.

# Mine the Belt — retrospective of the optimization experiment

The experiment on 18 December 2026 achieved a best local ESA score of **−11.046300325581022** at evaluation 9,523. It would have ranked **first** against the 34 public entries recorded that day. No submission was made.

## 1. Evidence and scope

This report uses the original conversation, source listings, commands, execution outputs, archive inventory and CSV audit printed during the experiment. The original files were absent from the workspace available for this retrospective. I could review the recorded contents and outputs but could not reopen the ZIP or independently inspect every CSV row. No optimizer, evaluator or experimental script was run for this report. No original artifact was modified.

**Recorded** means supported by a displayed source, command or output. **Inferred** marks a deduction from those records. **Interpretation** identifies a possible explanation for an observation. File paths below are relative to the `mine_the_belt/` directory inside `mine_the_belt.zip` unless otherwise stated.

The [ESA leaderboard](https://optimize.esa.int/challenge/spoc-mining/p/mine-the-belt) snapshot in `records/leaderboard.json` was taken at 17:56:43 UTC. The leading score was −10.82479917043413. The local result improved the minimum material yield by 0.2215011551 units, about 2.046%. The comparison concerns this individual problem on that date. It establishes neither an official placing nor global optimality.

## 2. Chronology and alternatives

The table follows recorded evaluation numbers. Some processes ran concurrently, so one method could start before another finished. Scores are in ESA’s minimization convention. Values in the table are rounded.

| Evaluation | Recorded approach or event | ESA score |
|---:|---|---:|
| 1 → 8 | First graph search, followed by continuous timing refinement of candidate routes | −9.439820 → −9.933129 |
| 348 | Parameter sweep on the first compressed graph | −10.215870 |
| 782 | Wider transfer limits with tighter pruning of alternative flight durations | −10.432318 |
| 1,233 | Best reported result of the reverse-only sweep | −10.317918 |
| 1,563 | Best reported result of the denser forward sweep, seed 308 | −10.614741 |
| 1,606 | Seed 316, the starting route for the eventual best branch | −10.534712 |
| 2,562 | First logged score better than the public leader, after replacing a route section | −10.842633 |
| 2,778 | Further single-section improvements on the same branch | −10.867051 |
| 3,660 | Best result of the separate forward/backward meeting experiment | −10.523956 |
| 6,080 | Paired replacements on the branch from 2,778 | −10.882191 |
| 6,261 | Competing branch descended from 1,563 | −10.922886 |
| 7,598 | Single-section replacements on the expanded graph, descended from 6,080 | −10.938678 |
| 9,431 → 9,523 | Two successive paired replacements on that branch | −11.018021 → −11.046300 |
| 11,270 and 12,169 | Selected search replay and final official verification, respectively | −11.046300 |

**Initial screening.** The original `edges.cpp` run considered 3,364 bodies and generated 196,522,026 directed transfers using even flight durations. `shrink.py` retained 16,333,835. The next experiment retained 19,400,618 from the same raw list. The cost limits for ordinary, type-1 and other fuel-related transfers changed from 16/21/18 to 18/25/21 equivalent days. The allowed excess over the cheapest comparable arc fell from 1.0 to 0.1 day. The records do not separate the effects of those two changes.

**Alternatives left out of the selected driver.** The reverse-only sweep propagated fuel requirements backward. The meeting experiment grew a prefix and suffix independently and tried to join them at a shared asteroid around a sampled date. One of 32 settings produced no terminal candidate. Neither experiment supplied the best branch. Reverse search remained useful for local replacements. The initial even-duration graph was superseded by two graphs using integer-day flight durations. Evidence appears in `records/experiments.md`, the sweep and join logs, and the CSV stage labels.

**Recorded lineage.** The improving evaluation IDs on the best branch were 1,606 → 2,558 → 2,562 → 2,651 → 2,778 → 5,878 → 6,080 → 7,445 → 7,529 → 7,598 → 9,431 → 9,523. The final two exploratory checks tried another 320 single-section and 440 paired candidates from 9,523 without improvement, according to `records/end_rr.log` and `records/end_pair.log`.

## 3. Selected algorithm

### Objective and constraints

`official.py` initializes a full tank equivalent to 10,000 m/s. The starting asteroid gives no credit. At each subsequent asteroid the harvest is the smaller of its mass and the stay in days divided by 30. Type 3 refills the tank up to capacity. The objective is the negative of the smallest accumulated yield among types 0, 1 and 2.

Each leg uses a prograde, zero-revolution PyKEP Lambert transfer with departure and arrival velocity matching. A flight shorter than 0.1 day, an exceeded mission window or insufficient fuel stops the evaluator’s traversal. This can leave a score for a prefix. `evaluate.py` checks chromosome bounds and uses ESA’s unique-ID conversion to create 30,000 decision entries. It records the objective, equality residual and maximum inequality residual. `verify.py` separately checks the entire saved itinerary, including the legs beyond any possible early termination.

### Graph construction and initialization

`solve.py` calls `dense.py` and `reverse.py` when graph caches are absent. `dense.cpp` screens nearby bodies by orbital position and prices candidate durations using the independent orbital routines in `physics.h`. The two graph configurations are recorded in the source and build logs.

| Setting | Dense graph | Expanded graph |
|---|---:|---:|
| Eligible bodies | 6,733 | 8,088 |
| Directed transfers | 24,637,002 | 50,075,862 |
| Minimum mass for types 0 and 2 | 0.42 | 0.29 |
| Minimum mass for type 1 | 0.21 | 0.21 |
| Minimum mass for fuel | 0.26 | 0.16 |
| Base cost limits in days, ordinary / type 1 / other fuel | 18 / 25.5 / 21 | 20 / 27.5 / 22 |
| Delta-v coefficient for choosing duration, days per m/s | 0.00345 | 0.00415 |

Both graphs used a 0.175-radian inclination cutoff for types 0 and 2. Screening priced fuel at 0.003 day per m/s and reduced the cost allowance for small endpoints. Duration selection used the coefficients above and an early exit. The retained transfer is therefore a heuristic choice. The reverse graph reverses the arcs and dates for backward search.

`dp.cpp` starts from eligible initial asteroids with a full tank. It keeps one preferred partial path per asteroid and arrival day in a rolling 64-day table, with continuous resource amounts, fuel and a predecessor history. A bit mask accelerates the check for repeated IDs. The search adds 0.0001 equivalent day to each transfer’s fuel cost as a margin. The ranking rewards weighted material totals and remaining fuel, discounts material above a target and penalizes imbalance between types 0 and 1 and low fuel. The terminal search considers material arrivals in the last 45 days and credits the final asteroid up to capacity.

The selected driver uses NumPy `default_rng(316)` and terminal choice 0. The original dense sweep requested six terminals per seed. The selected driver requests one. In `solve.py`, `generate` samples the following settings in order. The table gives uniform sampling bounds. The displayed logs did not print the realized draws.

| Parameter | Setting |
|---|---|
| Fuel value | 0.56–0.90 |
| Type 1 and type 2 weights | 1.17–1.76 and 0.82–1.14, with type 0 fixed at 1 |
| Material target in equivalent days | 312–335 |
| Imbalance penalty and offset | 0.10–0.51 and −10–80 |
| Fuel value at a refuelling destination | Initial fuel value times a draw from 0.64–1.04 |
| Low-fuel penalty | 0.12–0.89 |
| Extra stay allowance and initial departure window | Integer parts of draws from 2–7 and 4–10 days |

The grid route and its timing-refined version are both scored. The refined route initializes the local search. The driver preserves settings selected after exploration.

### Local search and stopping rules

`reroute.py` and `reroute.cpp` search forward and backward for replacement sections, including alternative starts and finishes. A bounded beam ranks fragments by weighted harvest, time, fuel and penalties with randomized perturbations. It groups alternatives by destination and nine-day arrival bin. Provisional paths can be short of fuel by up to six equivalent days. The continuous solver must restore feasibility before a local proposal is scored.

`paired.py` combines two disjoint replacements. It allows each fragment to lose up to one unit of material provisionally, checks combined capacity and unique IDs, and prioritizes complementary changes. Both operators suppress repeated ID sequences within a search call. Each round keeps an improvement exceeding 10⁻⁸ in positive yield and continues from the best accepted route.

| Selected stage | Effective seed | Rounds | Beam width | Maximum depth | Attempts / round | ESA calls / round, maximum |
|---|---:|---:|---:|---:|---:|---:|
| Dense graph, single | 1,737 | 5 | 150 | 12 | 150 | 64 |
| Dense graph, paired | 3,697 | 3 | 90 | 8 | 175 | 100 |
| Expanded graph, single | 15,791 | 3 | 180 | 12 | 180 | 95 |
| Expanded graph, paired | 9,974 | 2 | 180 | 12 | 220 | 140 |

A round can exhaust its proposals or reach either budget. The driver stops after these stages. The `--quick` option stops after the first single-section stage. Including two initial scores, the selected schedule permits 1,187 official calls. The broader experiment continued after first beating the leader. The records give no predetermined stopping budget for the entire experiment.

**Continuous local search.** For fixed IDs, `polish.py` optimizes departure and arrival times, useful harvest, outgoing tank levels and a common lower bound on all three yields. It groups burns between refuelling stops and uses a primal-dual interior-point method with predictor-corrector steps, damped BFGS curvature updates and Cholesky solves. `physics.cpp` uses central differences with a 0.00002-day step for transfer derivatives.

The initial refinement allows 80 iterations and local replacements allow 55. The nominal fuel reserve is 0.02 m/s. The solver enforces a 0.100001-day flight minimum, productive stays of 1–60 days, a 0–60-day start allowance and a final arrival by day 1,827. It can stop on convergence or numerical failure. The displayed implementation uses thresholds of 10⁻⁷ for complementarity, 10⁻⁶ for primal residual and 10⁻⁴ for dual residual. It retains the best sufficiently feasible iterate. If none is available, the initial wrapper returns the input schedule and the local-search routines skip that proposal.

## 4. Difficulties and observed responses

| Recorded difficulty | Recorded response and evidence |
|---|---|
| ESA’s overview linked older code with different bounds and objective sign. The catalogue description and PyKEP also differed on the final orbital angle. | The experiment used the problem-page evaluator ending in `1679404403080.py`, its mean-anomaly interpretation and PyKEP 2.6.4. Earlier source comparisons and the first asteroid’s printed elements document the discrepancy. |
| The first graph build failed to compile and the next produced zero arcs. A compiled library also shadowed `edges.py`. | The missing integer header was added, a unit factor was corrected and the shared library was renamed. The subsequent run generated over 196 million arcs. |
| Only 306 of 10,000 bodies carried type 1. In evaluation 1, the three harvests expressed in days were about 327.27, 283.19 and 328.14. | The search varied material weights and allowed more expensive transfers involving type 1. It also tried wider graphs, reverse search and route replacements. |
| The best initial score did not identify the most successful starting route. | Seed 308 initially outscored seed 316. Both were refined. The best recorded route descended from 316. |

**Interpretation.** Paired replacements plausibly helped because a loss in one region could be offset in another. The recorded gains at 9,431 and 9,523 support their usefulness on this branch. The experiment changed several factors and selected promising runs adaptively. It cannot isolate the causal effect of any operator or estimate its typical advantage.

## 5. File inventory and reproduction requirements

The original packaging output reported 64 ZIP entries. The standalone `approach(2).md`, `evaluations(2).csv` and `route.csv` were also delivered. Their archive counterparts are `approach.md`, `evaluations.csv` and `route.csv`.

| Files | Purpose and necessity |
|---|---|
| `README.md`, `approach.md`, `SHA256SUMS` | Instructions, short experiment summary and integrity manifest. Useful for audit. |
| `official.py`, `data/spoc/mining/candidates.txt` | Unchanged ESA evaluator and catalogue. Required for official scoring and the search. |
| `best.json`, `chromosome.json` | Compact ID, arrival and stay arrays, and the complete padded decision vector. Either represents the solution. The supplied verifier reads the compact file. |
| `verify.py`, `evaluate.py` | Verification, conversion, official scoring and logging. Both are needed for the supplied verification command. The optimizer uses `evaluate.py`. |
| `route.csv`, `verification.json` | Leg-by-leg audit and aggregate verification results. Outputs only. |
| `environment.yml`, `requirements.txt`, `bootstrap_pykep.py` | Conda environment or alternative pip prerequisites and pinned PyKEP installer. The pip file alone omits PyKEP. |
| `solve.py`, `dense.py`, `dense.cpp`, `reverse.py`, `edges.py` | Selected driver, graph generation, graph reversal and shared compilation/catalogue helpers. Required for a fresh selected search. |
| `dp.py`, `dp.cpp`, `physics.py`, `physics.cpp`, `physics.h`, `polish.py` | Initial dynamic programming, orbital calculations, derivatives and timing refinement. Required for the selected search. |
| `reroute.py`, `reroute.cpp`, `paired.py` | Single and paired route replacements. Required for the full selected search. |
| `edges.cpp`, `shrink.py`, `reduce_arcs.py`, `fastshrink.cpp` | Earlier graph construction and compression alternatives. Exploratory only. |
| `initial.py`, `sweep.py`, `join.py`, `join.cpp` | Initial trial, parameter sweeps and meeting experiment. Exploratory only. |
| `evaluations.csv`, `check_log.py` | Historical evaluations and structural audit. Historical IDs are needed for the branch commands in `records/experiments.md`. The selected driver starts independently. |

All files in the next table are under `records/`. They document the experiment and are unnecessary for a fresh selected search.

| Files | Content |
|---|---|
| `experiments.md`, `start.json`, `phases.json`, `log_check.json` | Commands and lineage, search clock, phase timestamps and CSV audit |
| `leaderboard.json`, `leaderboard_utc.txt`, `query.graphql` | Historical standings, retrieval time and public query |
| `dense.log`, `large.log` | Graph construction counts and timing |
| `sweep.log`, `wide.log`, `rev.log`, `dense_sweep.log`, `join.log` | Parameter sweeps and meeting results |
| `rr1.txt`, `rr2.txt`, `rr3.txt`, `rr4.txt`, `largerr.log` | Single-section trials on different starting routes and graphs |
| `pairs1.txt`, `pairs2.txt`, `pairlarge.log` | Paired-section trials |
| `reproduce.log`, `full_replay.log`, `end_rr.log`, `end_pair.log` | Short and full replays and final unsuccessful improvement checks |

**Intermediate files outside the ZIP.** The transcript also shows graph caches `edges.bin`, `net.bin`, `wide.bin`, `rev.bin`, `dense.bin`, `dense_rev.bin`, `large.bin` and `large_rev.bin`. Compiled shared libraries and Python caches were excluded. Other working files included `stats.py`, `inspect_route.py`, `timing.py`, `dp0.py`, `dp0.bak`, `_change.py` and `_test*.py` for diagnostics, earlier code and development tests. The working directories also held downloaded ESA pages, older evaluators, the submission helper, dependency and formatting tools, timing markers, and the packaging script. The transcript does not establish an exhaustive inventory of transient files or the exact contents of every development version.

## 6. What the evaluation log covers

**Assessment.** The CSV is an experiment-wide record of calls routed through `Log.score`. It includes exploratory algorithms, repeated candidates, selected-branch replays and verification. It is broader than a log of the final algorithm alone. It does not enumerate every internal calculation of an optimization objective.

| CSV stage | Rows |
|---|---:|
| `initial` | 16 |
| `sweep` | 1,912 |
| `join` | 620 |
| `reroute` | 5,618 |
| `paired` | 3,998 |
| `select` | 4 |
| `verification` | 1 |
| **Total** | **12,169** |

`evaluate.py` serializes official calls under a file lock and records the evaluation number, elapsed monotonic seconds, signed score, stage, equality residual, maximum inequality residual, stop count and full compact route. The original `check_log.py` output reported consecutive IDs, increasing times and the same best representation at 9,523, 11,270 and 12,169. The last row was at 537.878770802 search seconds. The first best appeared at 456.116790893 seconds.

The CSV excludes individual Lambert calls, partial-path rankings, rejected fragments, derivative calculations, internal continuous objective and constraint values, and proposals skipped before ESA scoring. The displayed code and run outputs support coverage of the documented successful official calls. There was no independent process-wide counter for direct or interrupted calls. Absolute completeness across all development activity and the total number of distinct routes remain unverified. The structural audit did not rescore all rows.

## 7. Verification and reproducibility limits

The recorded verification found 60 distinct stops, comprising an uncredited start, 15 type-0 stops, 15 type-1 stops, 14 type-2 stops and 15 refuelling stops. The respective material totals were 11.046300329205401, 11.046300326003403 and 11.046300325581022. All 59 transfers completed. The smallest arrival reserve was 0.0194095383 m/s, slightly below the solver’s nominal target and still positive.

The first stay was approximately 10⁻⁷ day. The last arrival was on day 1826.9999994764. ESA’s evaluator credits the full 25.794972-day final stay because it tests arrival against the deadline. The result depends on that convention and the archived evaluator’s allowance for a near-zero initial test stay. Preserve the stored precision.

The archived instructions specify `python verify.py` for the saved result and `python solve.py --jobs 6` for the selected search, run from the archive root. The recorded environment was Linux x86-64, CPython 3.12.16, NumPy 2.3.5, SciPy 1.17.0, matplotlib 3.10.8, PyKEP 2.6.4 and g++ 14.2.0 with OpenMP. The search uses native compilation. Compiler, CPU, numerical libraries and tie ordering may change the search path.

The full replay reused cached graphs and reproduced the best route exactly. After source formatting, the original session checked imports, compiled the kernels and matched the first 16 graph days byte for byte. A complete clean rebuild and search from the final ZIP was not documented. Concurrent branches can change CSV numbering. The selected driver fixes effective random seeds to preserve the successful branch independently of those numbers.

**Recorded wall clock.** The original task timer ran from 17:41:45.966 to 18:00:43.552 UTC, totaling 18 min 57.586 s. Research took 112.926 s, initial implementation and graph preparation 255.719 s, optimization through the transfer audit 538.071 s, and documentation, packaging and delivery 230.870 s. These consecutive wall-clock intervals include overlapping activities. They do not measure CPU time or isolated algorithm performance. The original delivery and timing outputs supply the final endpoint beyond `records/phases.json`.

# Keplerian Tomato Traveling Salesperson — retrospective report

[explanations.md](sandbox:/workspace/scratch/6c45286e6de8/explanations.md)

**ESA SpOC 4 · Experiment of 18 December 2026**

The saved results projected to **first place on Medium, Large and the combined KTTSP board**, and sixth through tenth on Small, against the standings captured that day. No solution was submitted.

## Evidence and scope

I inspected `10 Keplerian Tomato Traveling Salesperson.zip` read-only and compared it with the original conversation and execution outputs. I ran no experimental code, evaluated no objective or transfer and changed no original artifact. Paths below are relative to the project folder inside the ZIP.

**Archive evidence** includes saved values, comparisons of stored records and descriptions of the archived code. **Recorded output** refers to the original execution history, including diagnostics absent from the ZIP. Interpretations and uncertainties are identified separately.

| Instance | Targets | Best stored score in days | First row with winning order | Selected row | Elapsed seconds at selection | Public leader in days | Projected rank |
|---|---:|---:|---:|---:|---:|---:|---:|
| Small | 49 | 111.75601477258442 | 64 | 99 | 452.472974427 | 101.209 | 6–10 |
| Medium | 181 | 146.06411871561562 | 69 | 78 | 720.385678914 | 146.402 | 1 |
| Large | 1,051 | 240.95926798181318 | 57 | 78 | 721.613929624 | 272.712 | 1 |

I identified the earliest matching visit orders by comparing the target IDs in each logged vector. For each instance, the selected CSV row matches the minimum stored valid score and the full vector in both the JSON and SOL files. The corresponding transfer table agrees with its IDs, departures and flight durations.

Four public Small scores display 111.756. Their hidden precision prevents a unique placement. `rank.py` awards the top ten places 10 down to 1 points, weighted by 1, 4/3 and 16/9. Inserting the local entries projects 32.111–36.111 points and moves the previous leader from 32.556 to 29.444. See `leaderboards.csv` and `results/ranking.txt`.

## 1. Chronology of the experiment

Research, implementation and searches overlapped. The table orders milestones by the shared optimization clock, rounded to seconds. Row numbers are local to each instance. Times refer to evaluation completions.

| Elapsed seconds | Recorded milestone |
|---:|---|
| Before zero | The experiment compared ESA’s rules, evaluators, data and boards, set up PyKEP and began implementing faster transfer calculations. |
| 38 | Small subset dynamic programming produced 122.960239 days at row 1 and 111.756014929 at row 64. |
| 148–150 | Small’s finer level-2 search reached 111.756014927 at row 82. Initial beam searches with group/connector widths 24/50 recorded 179.222362 on Medium and 313.710086 on Large, both at row 1. |
| 175–196 | Widths 100/160 reached 172.587370 on Medium at row 6 and 283.941152 on Large at row 5. A wider Small graph with coarser timing reached 116.083979 at row 86. |
| 253–350 | Large’s first successful phase-based hybrid reached 261.032424 at row 24. Medium partition changes reached 160.210287 at row 35. A faster Large hybrid with revised settings reached 241.159725 at row 44. |
| 353–452 | Small tested a 49-vertex graph and longer waits. Medium merged partial routes across different partitions, reaching 153.183373 at row 40. Refining Small row 82’s last two transfers produced the selected row 99. |
| 468–601 | Medium tried finer connector timing, then reassigned subsets of boundary targets, reaching 152.875160 at row 66. Small’s level-3 run ended at row 103 without improving row 99. |
| 656–657 | Medium’s backward searches and forward reconstruction produced 146.065128146 at row 69 and 146.064840823 after refinement at row 70. |
| 705–722 | Large reached 240.959602429 at row 57 and 240.959267990 at row 60. Fine retiming selected row 78 on Medium and Large. Small’s rows 104–105 tied its incumbent. |
| 805–881 | The first verification pass, tests of the packaged launcher and a second verification pass added 39 rows. Packaging and delivery continued afterward. |

### Measured wall time

The execution history records **1,289.633 seconds (21 min 29.633 s)** from the first tool timestamp at 20:23:40.768 UTC to delivery preparation at 20:45:10.401 UTC. `results/timing.json` and `Results.md` stop at the local package checkpoint of 1,264.287 seconds.

| Wall-clock phase | Seconds |
|---|---:|
| Initial research | 96.269 |
| Initial implementation and setup | 149.661 |
| Optimization and continuing development | 722.130 |
| Verification, reruns, packaging and delivery preparation | 321.573 |

The last phase includes 296.227 seconds through the local checkpoint. Parallel work is counted once. These intervals cannot establish exclusive research, coding or CPU time per method. The CSV clock starts at 20:27:46.698 UTC and continues through verification, which explains elapsed values above 722 seconds.

## 2. Final algorithm and settings

Python constructed routes. C++17 accelerated transfer calculations and beam expansion. The winners came from an adaptive series of runs. The later `solve.py` packages selected settings, including a different starting search for Small.

### Representation, initialization and constraints

For N targets, `timing.record` stores N−1 absolute departures, N−1 flight durations and a permutation of N zero-based IDs. Times are in days. The first target is free at day zero. Waiting is allowed. The objective is the last departure plus its flight duration, with no return leg. Mission limits are 200, 500 and 3,000 days respectively.

ESA’s `compute_transfer` checks both directions of the PyKEP Lambert problem up to 20 revolutions and minimizes the combined departure and arrival velocity change. The ordinary limit is 100 m/s. Up to five transfers may exceed it, each capped at 600 m/s. The ESA evaluator allows a tolerance of 10⁻⁶ on the upper velocity limit and chronology in their respective units. `timing.record` also checks bounds, total time, minimum duration and overlap to 10⁻¹² days. It accepts zero permutation, velocity and chronology residuals and nonpositive excess exceptions. Only strictly better valid scores replace the saved incumbent.

In `results/*.json` each selected fitness array contains the score followed by four zeros. Each route uses four altitude changes and one additional exceptional transfer within an altitude band. Those additional transfers are legs 19, 118 and 731 respectively, using the one-based numbering in `results/*-transfers.csv`. `results/audit.json` reports zero minimum wait for each route and maximum transfer costs below 600 m/s.

### Transfer search and local improvement

The search separates three low-altitude groups near inclinations 0, π/2 and π from a higher altitude band. Each low group contains 3, 20 or 150 targets according to instance size. The high band contains 40, 121 or 601.

- **Within a band**, `fast.hpp` and `timing.hpp` propagate orbits, screen transfer planes, test selected Lambert branches and scan arrival and waiting times. Levels 0–3 use nominal angular steps of 0.255, 0.118, 0.048 and 0.023 radians. Local moves reduce arrival time while varying departure, halving the step over 7, 21, 28 or 28 rounds. Internal limits are 99.99996 and 599.99992 m/s.
- **Between bands**, `cross.hpp` searches recurring launch windows near nominal Hohmann transfers. It varies duration and relative phase, refines promising points with a penalized simplex search and adjusts the active velocity boundary. Levels 0, 1 and 2 or higher allow up to 11, 17 and 35 windows per revolution count, with maximum counts of 0, 2 and 6. The internal limit is 599.99995 m/s.
- **For a fixed order**, `search.refine` and `stages.polish` work forward, preserving the old leg unless a trial arrives earlier. They use ESA transfer costs to identify an exceptional same-band leg. `retime.py` reloads the current best JSON for each pass. The launcher finishes with levels 2 and 3, each trying levels zero through the requested level.

### Small

`sm_dp.py` starts with an empty route and all targets unvisited. It represents the 40 high targets separately and each low triplet as one vertex, enumerating internal orders without interleaving other groups. It considers high and low starts, accounts for altitude changes through endpoint conditions and tracks whether an extra exceptional transfer remains.

The search caches feasible continuations, tests connectivity and degree deficits, and retains the earliest arrival for each remaining set, actual endpoint and spare-exception state. An earlier arrival can wait for any departure available to a later one. This dominance rule is exact given a complete transfer search. The implementation samples the opportunities.

Row 99 was refined from **row 82**, obtained at level 2 with a 113-day prefix cutoff. The packaged search uses level 1, a 115-day prefix cutoff and inclination filters of 0.178, 1.14 and 0.51 radians for ordinary high-band edges, exceptional high-band edges and altitude changes. Complete routes reach the logger before the prefix cutoff is applied.

`sm_polish.py` requires two ordinary final legs and at least 0.0001 day of preceding slack. SciPy’s bounded scalar minimizer varies the penultimate departure by ±0.00005 day to minimize that leg’s arrival. Brent root finding adjusts each duration within ±0.00005 day to target 99.9999998 m/s. The last departure follows immediately. The scalar and root tolerances are 10⁻¹¹ and 2 × 10⁻¹⁴ days. Comparing rows 82 and 99 confirms that only those four timing entries changed.

### Medium

`search.py` and `beam.hpp` extend partial routes one target at a time. They shortlist by phase and inclination, merge equivalent states by earliest arrival and rank survivors using arrival time, estimated onward difficulty, skipped targets and optional seeded noise. Width limits apply separately with and without the spare exception. Transfer caching rounds query times upward.

The packaged Medium search uses the following sequence in `solve.py`, `stages.py`, `condition.py`, `limits.py` and `mid.py`. High-band indices below are zero-based, inclination-sorted and exclude the upper endpoint.

1. Search the first low group from an empty route with width 150, branch limit 5, seeds 0/1/2 and noise 0/0.16/0.33. Retain up to 12 per spare state per run before merging.
2. Search high targets [0, 23) backward from ID 107 at target days 18.9, 19.35 and 20.38, with width 520. Rebuild up to ten orders per search forward. Continue through [23, 47) with width 120 and the polar low group with width 300.
3. Search [47, 74) backward from ID 100 at target days 89.4 and 88.0 with width 415. Rebuild up to eight orders per search, then cover [74, 96) with width 130.
4. Complete [96, 98) and [98, 121) with widths 115 and 385, then the last low group with width 375. Try up to five terminal choices and refine valid results.

Time reversal proposes visit orders. Forward reconstruction determines actual times. The selected transfer table places IDs 107 and 100 at days 19.554062 and 88.112601. The prescribed epochs were search guides.

### Large

`hybrid.py` starts empty, sweeps from high to low inclination and alternates dense groups with sparse connecting bands. `dense.cpp` ranks entry targets and directions, unwraps phase at entry and updates it with each target’s drift relative to the group mean motion. It penalizes skipping nearby targets. Level −2 first tries a short, immediate departure calculation and falls back to the general level-0 search.

The selected configuration uses `rev=1`, `flip=0`, a 0.12-radian high-group cutoff, dense width 4, up to three neighbors per expansion, 16 base starts and up to three retained prefixes per spare state. Selected blocks also try 32 and 48 starts. Connector beams use width 280, branch limit 10, a 19-position window, level 0, weight 1.6, noise 0.12 and base seed 23. The final stage uses one prefix and reserves two alternative endpoints based on projected phase gaps seven days ahead. ID 597 ended the winning route. Level-1 refinement preceded final retiming.

**Stopping.** Small exhausts the retained subset layers. Beam searches end at their prescribed depth or when no states survive. Transfer scans, refinement iterations, starts and parameter lists are finite. The campaign ended after selected sweeps, retiming and checks. The records specify no common evaluation budget, wall-time cutoff or statistical convergence rule.

## 3. Difficulties and responses

- **Conflicting official materials.** The platform and repository orbital rows agree. The Medium minimum flight times were 0.001 and 0.01 day, and the Large values were 0.001 and 0.0006944444444444445 day. The code used the stricter value for each, giving 0.001/0.01/0.001 day across the three instances. The original verification replayed each winner on both datasets. `Sources.md` also records a six-field plotting helper facing eight-field headers, inconsistent orbital-element terminology and a general event link returning HTTP 404. The implementation followed the ESA evaluator’s parsing and propagation.
- **Cost and precision of transfer calculations.** The search used compiled screening, caching and local refinement. Original `fast_test.py` output reported 11,869 individual comparisons. Among 3,346 with computed kernel cost below 600 m/s, the largest reported absolute discrepancy was approximately 2.09 × 10⁻⁷ m/s. This checks sampled costs. It cannot establish that the search found every feasible window.
- **Medium exits.** Fast partial routes could leave a group poorly positioned for the next transfer. The search varied boundaries, merged compatible prefixes and worked backward from chosen exits before rebuilding forward. Original `first` and `early` diagnostics show the best time with the spare available after the first low group and 47 high targets falling from 71.32723 to 66.44549 days. These are partial times.
- **Large dead ends.** Three early hybrid runs reported `No valid path across dense cluster`. The archived intermediate-block loop catches that failure and continues with other prefixes. Later runs produced complete routes. A failed search establishes only that its retained paths failed.

## 4. Approaches superseded or left outside the launcher

| Approach | Recorded evidence |
|---|---|
| Small graph and waiting-time alternatives | Rows 83–86 used wider inclination filters and level 0. The best was 116.083979 days. The separate 49-vertex graph at rows 87–92 and extended waits at rows 93–98 both reached 111.756014930 to nine decimals. Both recovered the winning order. |
| Small reverse deadline and finer search | `small_experiments/README.md` reports that reversing from day 101.21 reached 43 targets and no complete vector. Level 3 at rows 100–103 reached 111.756014927. Neither established a lower bound or explained the public leader’s advantage. |
| Medium forward-only variants | Variable boundaries reached 153.183373 at row 40. The best of `accurate.py` rows 47–56 was 153.183373068, slightly worse than row 40 at full precision. Boundary subsets improved to 152.875160 before the backward-guided stage. |
| Large general beam and early hybrid | Rows 5, 24 and 44 recorded 283.941152, 261.032424 and 241.159725 days. The dense solver, boundaries, widths and other settings changed across runs. |

**Interpretation.** The largest recorded gains on Medium and Large coincided with changes in route construction. The final fixed-order passes made much smaller improvements. Multiple settings changed together, and later stages reused earlier results. These comparisons cannot isolate the effect of any single operator. The record does not establish a reason for discontinuing every variant.

## 5. File inventory and reproduction requirements

The ZIP contains **64 project files**, excluding directories and macOS metadata (`.DS_Store` and `__MACOSX`). In the table, `S` means each of `small`, `medium` and `large`. All ten hashes in `source-hashes.sha256` matched the supplied evaluators, installer and six inputs.

| Archive members | Purpose |
|---|---|
| `README.md`, `Results.md`, `Sources.md`, `source-hashes.sha256` | Run instructions, original results and timing, source provenance and checksums. |
| `environment.yml`, `Makefile`, `esa_sources/setup_pk.py`, `esa_sources/LICENSE` | Dependency specification, native builds, optional minimal PyKEP installation and ESA repository license. |
| `esa_sources/S.py` | Three local ESA evaluator modules. |
| `esa_sources/data/spoc4/kttsp/problems/` and `esa_sources/github/`, each with `easy.kttsp`, `medium.kttsp`, `hard.kttsp` | Platform and repository inputs for Small, Medium and Large respectively. |
| `solve.py`, `timing.py`, `retime.py` | Tuned launcher, kernel bindings, evaluation and logging, incumbent retiming. |
| `kernel.cpp`, `fast.hpp`, `timing.hpp`, `cross.hpp`, `beam.hpp`, `search.py` | Native interface, orbital and Lambert calculations, transfer searches, beam expansion and Python route handling. |
| `sm_dp.py`, `sm_polish.py` | Small subset search and final two-leg refinement. |
| `small_experiments/` containing `README.md`, `direct.py`, `smdirect.cpp`, `long_wait.py`, `smlong.cpp`, `reverse.py` | Historical row mapping, separate graph, extended waits and backward deadline test. |
| `stages.py`, `limits.py`, `condition.py`, `mid.py` | Medium partitioning, prefix storage, time reversal, exit-guided search and forward reconstruction. |
| `accurate.py`, `experiments.py` | Additional Medium precision and boundary-subset sweeps. |
| `hybrid.py`, `dense.py`, `dense.cpp` | Large block orchestration, bindings and moving-phase search. |
| `fast_test.py`, `fast_test.cpp` | Optional individual-transfer comparisons. |
| `verify.py`, `results/audit.json` | Structural checks, selected-route replay and saved audit summary. |
| `results/S.csv`, `results/S.json`, `results/S.sol`, `results/S-transfers.csv` | Complete evaluation logs, selected vectors with fitness and provenance, plain-text vectors, and one row per selected transfer. |
| `results/clock`, `results/timing.json` | Shared optimization epoch in Unix nanoseconds and phase timestamps through local packaging. |
| `leaderboards.csv`, `rank.py`, `results/ranking.txt` | Frozen public standings, hypothetical insertion calculation and recorded projections. |

- **Recover a saved vector** from its SOL file, JSON `x` field or selected CSV `x` field. Any one suffices.
- **Replay the supplied audit** with `verify.py`, `timing.py`, all three sets of CSV/JSON/SOL files, the evaluators, both input sets and compatible Python dependencies. This requires no search kernels.
- **Regenerate routes** with the launcher, its search modules, evaluators, inputs and dependencies. The standard build produces `kernel.so` and `dense_kernel.so`. The latter serves Large. The optional experiments and recorded results are unnecessary for a fresh tuned search.
- **Reproduce the projection** with `rank.py`, the snapshot and all three result JSON files.

**Temporary artifacts known from the original history** include `runs/*.count` counters, the working clock and incumbents, `*.prefix` pools for merging partial routes, diagnostic scripts such as `smgraph.py`, `bench.py`, `early.py` and `show.py`, and console captures such as `tmp/sm3.log`. Other working files supported source retrieval, dependency installation, compilation, caching and packaging. The ZIP lacks an exhaustive inventory of these temporary files and revisions.

## 6. What the evaluation logs cover

**The CSVs document 300 complete mission evaluations across several algorithms, reruns and verification passes.** They contain 268 distinct full vectors and 150 distinct visit orders. Counts below use exact equality of parsed numeric vectors and of their ID sequences. Row ranges are inclusive.

| Phase or count | Small | Medium | Large | Total |
|---|---:|---:|---:|---:|
| Original search and retiming | 1–105 | 1–78 | 1–78 | 261 |
| First verification | 106–107 | 79–80 | 79–80 | 6 |
| Packaged search tests | 108–116 | 81–92 | 81–86 | 27 |
| Final verification | 117–118 | 93–94 | 87–88 | 6 |
| Logged rows | 118 | 94 | 88 | 300 |
| Distinct vectors | 112 | 78 | 78 | 268 |
| Distinct orders | 74 | 38 | 38 | 150 |

All 261 original vectors were distinct. The packaged tests added seven new Small vectors. The other 32 rows repeat earlier vectors. Every row is marked valid, with contiguous evaluation numbers and nondecreasing elapsed times per instance. The vector lengths are 145, 541 and 3,151. Each CSV includes method, elapsed seconds, score, residuals, a bounds and chronology flag and the full vector.

`verify.audit` reads the existing rows before appending two replays per instance through `timing.record`. Consequently `results/audit.json` reports 116, 92 and 86 rows checked. The original structural checks covered representations, chronology, stored residuals and score arithmetic. Only the selected vectors received the two-source fitness replays.

**Completeness assessment.** The only explicit call to `udp.fitness(x)` found in the archived Python code is in `timing.record`. It calls fitness before appending the CSV row. The evidence supports coverage of completed calls through this logging path. There is no independent global call counter or complete history of earlier revisions. A call outside the wrapper or interrupted before writing cannot be ruled out. No specific missing completed ESA fitness call was identified.

The logs exclude partial-route comparisons, individual Lambert and `compute_transfer` calls, scalar minimization and root trials, failed branches and internal timing alternatives. Some last-leg trials imply a mission finish time without invoking ESA’s full fitness function. For publication, **300 is the count of recorded complete evaluations**. The total number of internal objective and feasibility calculations is unavailable.

## 7. Reproducibility limits

- **Reuse of saved results.** The packaged tests used the existing output history. Small rows 108–113 reached 111.75601492970642. Row 114 recorded 111.75601477258445 after the polish routine read the existing incumbent. Medium rows 83–84 match 69–70, and Large rows 81–82 match 57 and 60. Retiming also reads the incumbent. A printed final best therefore cannot prove an independent run from an empty directory.
- **Earlier versions.** `small_experiments/README.md` records earlier transfer kernels and a stricter connected-component check in the first two runs. Rows 87–98 share a method label despite two different experiments. The README supplies the mapping. The complete sequence of source revisions, intermediate states and parallel scheduling is unavailable.
- **Numerical variation.** The reference environment was Linux x86-64, CPython 3.12.16, NumPy 2.3.5, SciPy 1.17.0, Matplotlib 3.10.8, PyKEP 2.6.4 and g++ 14.2.0. The run used a minimal PyKEP installation. The environment specification leaves some dependency builds unspecified. Native compilation uses `-march=native`, and near-threshold comparisons can affect pruning.
- **Limits on inference.** Finite beams, inclination filters, sampled transfer windows, time rounding and instance-specific settings can exclude better routes. There is no optimality certificate or series of independent trials measuring run-to-run variation. Exact competitor times, an official server placement and a definitive explanation of the Small gap remain unavailable.

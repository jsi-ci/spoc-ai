# ESA Trappist Tour — experimental retrospective

18 December 2026 · [explanations.md](sandbox:/workspace/scratch/fdd0ffc9e173/explanations.md)

**Recorded result.** ESA’s local evaluator returned **−5,906,932.47783245** for 100 saved tours covering 27 planet orders. The [public leaderboard](https://optimize.esa.int/challenge/spoc-trappist-tour/p/trappist-tour) displayed −5,870,436.818 in first place that day. Lower scores are better. The local result was 36,495.660 points ahead, equivalent to 0.622% more dominated area. **Estimated rank was first.** Nothing was submitted. This comparison concerns the continuing leaderboard, separate from the [2022 competition](https://act.esa.int/projects/gecco-2022-competition/).

**Evidence and scope.** This report uses the original conversation’s source listings, commands, execution outputs, printed file contents and save receipts. The original files were absent from the workspace available for this retrospective. I could inspect the recorded evidence but could not independently reopen the complete archive or raw log. I ran no optimization, trajectory evaluation or score calculation and modified no experimental artifact. Unless marked as interpretation or uncertainty, the statements below describe the recorded experiment.

## 1. Chronology and performance

Preliminary two-body calculations compared entry times, possible gravity-assist energy changes and return periods. They motivated starting at planets b and c. The first implemented search already combined inverse entry construction, numerical encounter matching and beam search.

The table transcribes the completed `milestones.csv` output, rounded to three decimals. Counts are calls to ESA’s trajectory evaluator. Scores through replay are cumulative across retained candidates. The last row is the score of the saved JSON read back from disk.

| Phase | Recorded action | Calls | Set score |
|---|---|---:|---:|
| pilot | Test the initial generator and inspect individual maneuvers | 484 | −5,870,418.050 |
| wide | Increase beam width and run seven independent seed streams | 72,756 | −5,892,076.913 |
| focused | Narrow the sampling distributions, allow delayed braking and screen partial routes by time | 19,301 | −5,901,345.568 |
| elite | Tighten the time screen and try fewer encounter cycles | 1,459 | −5,903,304.712 |
| polish | Refine the 100 selected tours using constrained local search | 1,760 | −5,905,569.493 |
| dense | Resample with narrower angles and revised fuel allocation | 50,005 | −5,905,918.168 |
| refine | Refine 1,800 shortlisted routes across fuel budgets | 31,085 | −5,906,886.911 |
| anchor | Jointly adjust first braking and tilt near maximum flyby braking | 3,820 | −5,906,932.462 |
| finalpolish | Refine 600 shortlisted routes | 11,464 | −5,906,932.478 |
| replay | Repeat the pilot with the packaged generator | 484 | −5,906,932.478 |
| verify | Reload and check all 100 saved vectors | 100 | −5,906,932.478 |

The pilot selected 85 tours and fell 18.768 points short of the displayed leader. The combined archive first exceeded that benchmark by the end of `wide`. Some interim reports were produced while workers were writing. The completed milestones supersede those snapshots.

## 2. Final algorithm

### Representation and initialization

The two objectives returned by [ESA’s evaluator](https://api.optimize.esa.int/media/problems/spoc-trappist-tour-trappist-tour-1679042673855.py) are total velocity change Δv in m/s and mission duration in days. Both are minimized. Each vector has 34 entries. Three encode entry direction and duration, six blocks of four encode flyby angle, normalized flyby radius, maneuver time fraction and leg duration, and seven encode the planet permutation. The set score is negative hypervolume relative to (2,500 m/s, 4,000 days).

The search fixed b → c and branched over the five remaining planets. It sampled an entry speed increment, a first braking magnitude, a flight-path angle, a tilt offset and a crossing sign at c. In `orbits.cpp`, `entry` reconstructed a hyperbolic approach backward to the 10 AU sphere. The entry speed was 10 km/s plus the sampled increment. ESA charged the absolute difference from 10 km/s and the magnitudes of subsequent maneuver impulses, using zero-revolution Lambert transfers. `centertilt` estimated a tilt that would bring the outgoing orbit near c’s orbital plane.

The following settings come from `optimize.py` and the recorded stage commands. Each stream used NumPy `default_rng` with the base seed plus its zero-based index. The phase parameter controls how many planetary cycles the generator tries.

| Batch | Streams | Trials per stream | Base seed | Beam width | Phase parameter | Mode |
|---|---:|---:|---:|---:|---:|---:|
| pilot | 1 | 1,000 | 25 | 6 | 2 | 0 |
| wide | 7 | 15,000 | 410 | 12 | 2 | 0 |
| focused | 7 | 65,000 | 750 | 7 | 2 | 20 |
| elite | 7 | 400,000 | 5,000 | 6 | 1 | 11 |
| dense | 8 | 720,000 | 92,030 | 6 | 1 | −13 |
| anchor | 8 | 240,000 | 160,300 | 6 | 1 | 100 |

In `search.py`, the nominal budget q was uniform from 0 to 2.495 km/s, or 0.025 to 2.485 for `anchor`. The entry increment was q minus braking. The table gives normal distribution parameters as mean and standard deviation. The angle was negated after sampling. Tilt offsets were centered at zero. Angles are in radians.

| Policy | Angle | Tilt SD | Braking mean | Braking SD | Floor before capping at q |
|---|---|---:|---|---:|---:|
| pilot, wide | 0.336, 0.045 | 0.004 | 0.455 + 0.175q | 0.13 | 0.21 |
| focused, elite | 0.335, 0.027 | 0.00175 | 0.450 + 0.175q | 0.13 | 0.10 |
| dense | 0.330, 0.023 | 0.00115 | 0.460 + 0.162q | 0.11 | 0.04 |
| anchor | 0.330, 0.021 | 0.00060 | 0.460 + 0.160q | 0.13 | 0.04 |

Below q = 0.52, the last three policies replaced braking with q minus an exponential draw, floored at zero. The respective scales were 0.022, 0.012 and 0.013 km/s. The first three policies forced zero budget with probabilities 12%, 0.8% and 1.4%. The basic and dense zero-budget branches also randomized approach and crossing signs. The anchor correction could change the initial budget split. Exact draw order matters because later policies overwrite earlier draws.

### Encounter matching and search

- `Fly` conserved planet-relative speed and parameterized the outgoing velocity by orbital energy and an out-of-plane component. Braking targeted the first stellar periapsis. Later transfers targeted ballistic motion, with the maneuver fraction set to 0.5. ESA’s evaluator determined the actual residual Δv.
- `cross_orbit` and `solve` matched the spacecraft’s crossing time and latitude to the target orbit. The solver used Newton steps with secant updates, at most 12 iterations, and absolute residual thresholds of 10⁻¹⁰ days and 2 × 10⁻¹³ for the dimensionless plane residual.
- `generate` tested inward and outward crossings where allowed. For phase parameter p, the six nominal cycle limits were p + 1, p, p, 2, 2 and 3. `ranknode` estimated completion time from orbital periods and prospective energy losses. The beam retained the best-ranked prefixes. Each trial returned its first successful complete match or no vector.
- Later batches screened prefixes against a duration target. With q in km/s, the base in days was `1647 − 104(q−1) + 6(q−1)²`. The code added `K max(0, 0.48−q)² + C`. The pairs (K, C) were (100, 20), (100, 11), (149, 13) and (92, 11) for focused, elite, dense and anchor. Dense used 1,799 days at zero budget. These were heuristic screens with additional allowances in `generate`.
- `anchor` targeted a first flyby radius ratio near 1.10005 and used up to six iterations to adjust tilt and braking for a nearby encounter cycle at c.

### Local refinement, constraints and termination

In `polish.py`, SciPy SLSQP varied entry increment, first braking, angle and tilt offset. `decode` and `correct` held the route, crossing signs and encounter cycles fixed. The minimized expression was linear in the two paid speed changes. ESA’s full Δv and duration determined archive membership. The local solver used scales (0.001, 0.03, 0.025, 0.002), half-widths (0.0032, 0.12, 0.08, 0.008), nonnegative speed increments and a flyby constraint of `1 − 1.1000002 / radius_ratio ≥ 0`. For zero-braking seeds with a positive crossing sign or positive approach angle, braking remained zero. Settings were `maxiter=32`, `ftol=1e−9` and `eps=1e−5`. Admissible intermediate vectors were retained regardless of the optimizer’s final status. Individual convergence statuses were not preserved.

The first refinement used the selected archive. For the later two, `analyze.py::contenders` screened by duration, grouped routes within 25 m/s bands by permutation and rounded cumulative encounter dates, and ranked them by `days + 0.105 × Δv`. It retained up to 18 and then six families per band.

ESA’s bounds were [0, 1] and [0.25, 0.75] for entry coordinates, 5–2,000 days per leg, [0, 2π] for flyby angle, [1.1, 100] for radius ratio and [0.001, 0.999] for maneuver fraction. The generator screened post-flyby periapsis above 835,000 km. ESA’s required minimum was 834,840 km. `Record.score` checked bounds, integer planet identifiers, finite outputs, zero equality residual and nonpositive distance residual. The final JSON check also required a permutation of 0–6.

`archive.py::select` removed dominated and noncontributing points, then used dynamic programming to maximize two-dimensional hypervolume with at most 100 members. This selection is exact for the available candidate pool. The trajectory search was heuristic. The packaged run ends after its scheduled batches and local iteration limits. No global convergence test or predetermined leaderboard stopping rule is documented.

## 3. Difficulties and responses

| Recorded difficulty | Observable response |
|---|---|
| The challenge page required JavaScript. The general submission page required login. | The original session read the rendered public challenge pages and downloaded the evaluator directly. No submission was attempted. |
| Python initially could not import several packages. A separate micromamba environment check later failed on temporary-directory and certificate issues. | The working setup used local Python packages and extracted conda-forge PyKEP and Boost binaries. The packaged installer checked their hashes. |
| Some nominal first periapsis burns fell before the permitted maneuver fraction. | The later generator delayed those burns slightly beyond the minimum and recomputed the orbit. |
| Many partial trajectories failed to reach all planets. | The search varied beam width, encounter cycles, sampling and duration screens. The pilot returned 484 complete tours from 1,000 trials. |
| Scores improved less in the later phases. | Refinement broadened to distinct encounter families. The final pass added approximately 0.016 points of dominated area according to the recorded milestones. |

**Interpretation.** The changes are consistent with concentrating computation near efficient captures while preserving different fuel budgets. Several settings changed together, and earlier candidates remained eligible. The milestones cannot establish the isolated effect of any one change.

## 4. Approaches superseded or left untested

The initial analytical estimates and simplified coplanar comparisons guided route choice. They did not produce scores from ESA’s full evaluator. The basic periapsis-only policy and broad sampling gave way to delayed braking and tighter sampling in later stages. The package retains the early policies for the pilot and wide stages.

The first 100-tour refinement was followed by the larger family-based shortlists. The anchor strategy supplemented the previous searches. Its cumulative improvement was about 45.55 points. No controlled comparison establishes that it was superior in isolation. The record contains no measured baseline for unrestricted planet orders, a generic evolutionary optimizer or direct optimization of all 34 variables.

## 5. File inventory and reproduction requirements

The original delivery contained four files. The archive manifest recorded 23 entries under `TrappistTour/`. The standalone filenames acquired suffixes when saved.

| Delivered file | Purpose |
|---|---|
| `TrappistTour-optimizer.zip` | Source, setup, evaluator, saved results and documentation |
| `best(1).json` | Standalone copy of the archive’s `best.json`, with 100 decision vectors |
| `evaluations(1).csv` | Separate 192,718-row evaluation log, originally written as `evaluations.csv` |
| `approach(1).md` | Standalone copy of the original method summary, `approach.md` |

| Archive entries | Purpose |
|---|---|
| `README.md`, `approach.md` | Installation, execution, interpretation and method |
| `NOTICE.txt`, `MPL-2.0.txt` | Evaluator attribution and license |
| `requirements.txt`, `install_pykep.py`, `run.sh` | Python pins, local binary installation and runtime environment |
| `esa.py` | Original ESA trajectory evaluator and set scoring function |
| `optimize.py`, `search.py` | Schedule, parallel workers, sampling and official evaluation logging |
| `bridge.py`, `orbits.cpp` | Python interface, compilation and numerical trajectory construction |
| `polish.py`, `analyze.py` | Local refinement, archive scanning and shortlisting |
| `archive.py`, `finish.py`, `verify.py` | Subset selection, export and log merging, saved-set verification |
| `progress.py` | Reconstruction of phase milestones from logged objectives |
| `best.json`, `front.csv` | Saved vectors and member-level objectives, routes, source evaluation numbers and exclusive areas |
| `summary.json`, `milestones.csv`, `timing.json` | Result and counts, cumulative progress and measured phase boundaries |

**Reproduction levels.** Either JSON copy specifies the solution. Rechecking it with the supplied verifier requires `verify.py`, `archive.py`, `esa.py` and their runtime dependencies. The README documents `sh run.sh verify.py best.json`. The original final check ran through `finish.py` with logging enabled. Regenerating candidates requires the search modules, C++ source and compiler. The full schedule is exposed through `optimize.py`. Its `--quick` option stops after the pilot and wide stages. The external CSV is needed to audit historical calls and reconstruct milestones. It is unnecessary for scoring the saved set.

The recorded SHA-256 of `esa.py` was `8a94c049e709c5b59d98062feeeb08f4ceab25ce026561161b508fb28a2c0f7e`. The verifier checks this digest, including the original line endings.

**Intermediate files.** Recorded working files included `run/start_ns` and per-worker `run/<phase>_<index>.csv` logs, stage `.out` files, `front.tmp` and `new*.tmp` progress snapshots, `stage1.py`, `stage1.cpp` and `stage2.cpp` source snapshots, and compiled `orbits.so`. Setup and packaging also produced `env`, `setup.py.tmp`, `pk.json`, `pk.conda`, `micro.tar.bz2`, `bin/micromamba`, `environment.yml`, `solve.out`, `solve2.out`, dependency and tooling directories, staging copies, `bundle.py` and a temporary `evaluations.zip`. These were outside the delivered archive. No complete index of temporary package contents or caches was retained.

## 6. What the evaluation log covers

**Best-supported conclusion.** The CSV covers all documented calls to ESA’s `udp.fitness` across the experimental stages, including repeat checks. It is broader than a log of the final algorithm alone. It does not record every internal objective, constraint or aggregate score calculation.

| Call category | Rows |
|---|---:|
| Six trajectory generation batches | 147,825 |
| Three SLSQP refinement batches | 44,309 |
| Search and refinement subtotal | 192,134 |
| Packaged pilot replay | 484 |
| Final JSON verification | 100 |
| **Total** | **192,718** |

The six generation batches scheduled 11,041,000 initial trials before replay. Many ended without a complete trajectory. The trial count therefore differs from the official evaluation count. The `summary.json` value of 192,618 before verification includes replay.

`search.py::Record.score` wrote elapsed wall time, phase, both objectives, both constraint residuals, single-tour score, status, seed parameters and the full vector. `finish.py` sorted worker records by completion time and added evaluation numbers and final-set membership. The original audit reported consecutive numbers, nondecreasing times and `ok` status throughout. Repeats were retained. Single-tour scores cannot be summed to obtain the set score because dominated regions overlap.

The log excludes incomplete routes, unsuccessful equation solves, cached local-search requests and separate hypervolume calculations. Admissible finite-difference probes reaching the scoring wrapper were logged. SLSQP could evaluate its linear cost without producing an admissible vector. No independent global call counter was recorded. Standalone verification can bypass the logger. These facts limit any stronger claim of exhaustive coverage.

## 7. Reproducibility and uncertainty

- **Saved result.** The final output reported 100 valid, nondominated tours. ESA’s score and a separate rectangle-area calculation both gave −5,906,932.47783245. They used the same trajectory objectives, so this checked aggregation independently. The least-cost tour used about 0.000002 m/s over 1,803.665 days. The fastest used 2,478.124 m/s over 1,512.002 days.
- **Historical replay.** The experiment evolved through separate commands. The packaged schedule was assembled afterward and omits the additional pilot replay. A complete rerun of that package from scratch was not documented. The two pilot executions each scored 484 tours but printed −5,870,418.049932053 and −5,870,418.04993415. The last search score was −5,906,932.477832508 before JSON verification. The causes of the small numerical differences were not established.
- **Environment.** The recorded platform used Linux x86-64, Python 3.12.16, GCC 14.2, PyKEP 2.6.4, Boost 1.88, PyGMO 2.20.0, NumPy 2.3.5, SciPy 1.17.0 and Matplotlib 3.10.8. The build used `-O3 -march=native` and multiprocessing used `fork`. Hardware, numerical libraries, random draw order and parallel completion order can affect repeatability. Installation depends on continued availability of the pinned packages.
- **Timing.** The original response reported 1,016.666 seconds from the first timed action through delivery. Research, setup and design took 249.709 seconds, initial implementation 165.672, optimization and iterative development 442.168, and verification through delivery 159.117. These are elapsed intervals including work between batches. `timing.json` ends at initial CSV assembly, 46.717 seconds into the last interval. The CSV clock starts at optimization initialization. Its last verification entry was at 485.581 seconds.
- **Limits of inference.** The fixed opening pair, restricted maneuver policy, finite beam, heuristic screens and limited cycle search exclude possible trajectories. No global optimum, independent replication, statistical uncertainty estimate or server-confirmed rank was established.

# ESA SpOC 2 Quantum Communications Constellations — experimental retrospective

**Experiment date: 18 December 2026**

The recorded local score was **−6,484.75753784174** for 100 feasible, mutually nondominated designs. ESA’s public leaderboard displayed **−6,466.645** in first place that day. The local score was 18.113 points better at the displayed precision, implying **estimated first place**. No submission was made. This was a local result, with no server confirmation or proof of global optimality.

**Evidence and scope.** This report uses the earlier conversation’s source listings, commands, execution outputs, archive inventory and recorded file checks. The original files were absent from the workspace available for this retrospective. References to their contents therefore describe the experiment’s recorded observations. I could not independently reopen the saved copies. No optimizer, evaluator or scoring routine was run for this report, and no experimental artifact was changed. Sections marked *Interpretation* distinguish retrospective judgments from documented observations.

## 1. Chronology

The search was developed and executed in stages. The later `run.py` driver records the sequence and numerical arguments. Counts below come from the printed `counts.json` output. They count completed calls, including repeated designs. A stage argument can control iterations per job or a refinement schedule, so it need not equal the row count.

| Stage in execution order | Recorded activity | Logged calls |
|---|---|---:|
| Preparation | Compared ESA’s problem page, description, dependencies, source files and rover data. Examined mothership geometry, planetary rotation and rover compatibility. | No full-design rows identified |
| `survey.py 3500` | Eight jobs sampled pairs of Walker constellations at maximum quality. | 28,000 |
| `check.py` | Compared six survey designs across the cost range with ESA’s evaluator. | 6 |
| `evolve.py 6500` | Ran 16 budget-specific evolutionary searches using survey seeds. | 99,113 |
| `resonate.py 5000` | Tested 14 combinations of budget and equatorial, low-inclination or polar geometry. | 70,000 |
| `frontier.py`, `fill` | Varied quality on promising geometries to fill cost gaps. | 2,168 |
| `rings.py 12500` | Searched near-equatorial inner rings and alternative outer constellations in 16 jobs. | 201,120 |
| `frontier.py`, `fill2` | Repeated the budget sweep with the ring results available. | 1,932 |
| `polish.py 1100` | Refined 24 budget groups using multiple starts, outer-orbit seeds and simulated annealing. | 144,049 |
| `frontier.py`, `fill3` | Repeated the sweep after local refinement. | 1,881 |
| `densify.py 1300` | Recombined and enlarged constellations, then refined them in 16 jobs. | 147,886 |
| `frontier.py`, `fill4` | Repeated the sweep with the denser designs. | 1,893 |
| `targeted.py 8200` | Concentrated on outer-plane choices against promising inner rings in 24 jobs. | 218,798 |
| `local.py 1600` | Recombined and refined designs at 18 selected budgets. | 89,430 |
| `quality.py` | Estimated the sensitivity of routing cost to each quality factor and adjusted spending. | 6,807 |
| `validate.py`, `verify` | Selected the population and evaluated all 100 vectors with ESA’s original code. | 100 |
| Packaged `run.py verify`, recorded as `replay` | Read the saved JSON and repeated the official evaluations independently of the search. | 100 |
| **Total** | **All recorded full-design calls** | **1,013,283** |

Geometry-only seed generation also took place during development. Its output was available by the polishing stage. The records do not establish an exact ordering for every exploratory calculation relative to the parallel workers.

## 2. Final algorithm

### Representation, objectives and constraints

Each vector contained two sets of five continuous variables, each comprising normalized semi-major axis, eccentricity, inclination, argument of perigee and quality. Six integers specified satellites per plane, plane count and phasing for each constellation. Four zero-based rover indices completed the vector.

The bounds in `udp.py` were 1.06–1.8 and 2–3.5 for the two semi-major axes, 0–0.02 and 0–0.1 for eccentricities, 0–π for inclination, 0–2π for argument of perigee and 1–1,000 for quality. Each constellation allowed 4–10 satellites per plane, 2–10 planes and phasing 0–9. Rover indices ranged from 0 to 99.

ESA’s `fitness` used epochs 1–10 of an 11-point grid. It averaged 280 shortest-path costs across seven motherships, four rovers and ten annual snapshots, then divided by 34 to obtain J1. An unreachable pair incurred 10,000 before normalization. J2 was the sum of each constellation’s satellite count multiplied by its quality, divided by 100,000. Both objectives were minimized.

The signed inequalities were 3,000 km minus the minimum rover separation and 50 km minus the minimum distance tracked by the graph builder. Both had to be nonpositive. The latter minimum is calculated over pairs passing the evaluator’s initial visibility test. It is not a continuous-time collision certificate.

### Initialization and search operators

- **Sampling.** `survey.py` sampled integer sizes uniformly within the selected ranges and initially drew phasing from zero through the plane count minus one. The initial inner radius range was 1.12–1.8, narrower than the allowed range. Both qualities started at 1,000. Two jobs restricted inner plane counts to 2–4, two restricted outer plane counts to 2–4, two favored large constellations and two used the general sampler. The seed was 3109 plus the job index.
- **Budgeted evolution.** `evolve.py` used budgets of 10, 16, 19, 23, 27, 31, 36, 42, 49, 58, 65, 77, 88, 102, 118 and 134 in thousands of unnormalized infrastructure-cost units. It ranked survey designs with a logarithmic cost adjustment, retained 180 potential donors and repriced the first 85 for initialization. Parent sampling favored higher-ranked designs. The working selection range declined from 48 to eight. A 20% branch exchanged a constellation’s orbital and integer parameters with a donor. Other proposals mutated one constellation and sometimes the other. Mutations included count and phasing changes, fresh orbital draws and perturbations over multiple scales.
- **Orbital phase.** `evolve.py` and `resonate.py` used SGP4 rates of change of mean anomaly, argument of perigee and ascending node. Three iterative semi-major-axis corrections targeted a chosen annual phase advance. Repeating patterns were seeded relative to the planet’s annual rotation, including shifts by whole satellite or plane spacings. `rings.py` also tested nearly equatorial rings. Resonance was an initialization and mutation strategy. It was not imposed as a final equality constraint.
- **Rover selection.** `engine.py` cached up to 256 propagated constellation geometries. The C++ kernel in `paths.cpp` propagated seven shortest-path distances together, computed each site’s aggregate terminal cost, sorted sites and used branch and bound to choose four compatible sites. Early stages and the intermediate `frontier.py` sweeps used all 100 sites. Several later searches, including `quality.py`, used the 29-site array `mid` in `rings.py`.
- **Feasibility.** `Log.write` returned J1 for feasible candidates. For infeasible candidates it added 1 plus the larger signed violation divided by 1,000. Some stages also used budget adjustments. The archive loader discarded positive violations. Final validation separately checked bounds, integrality, finiteness, both inequalities and nondominance.

### Refinement, quality allocation and stopping

`polish.py` introduced phase-aware perturbations and simulated annealing. For remaining iteration fraction r, the temperature was the starting temperature multiplied by r². A worsening move of size Δ was accepted with probability exp(−Δ/T). The search returned to the best-so-far design halfway through and again at 82% of a refinement. The polishing stage began with up to 12 families, retained five, then two, then one, and used starting temperatures 0.00072, 0.00045 and 0.00028. Its successive iteration limits were the integer parts of 1100/8, 1100/3 and 1100.

`densify.py` changed outer counts and interleaved additional inner planes. `targeted.py` sampled and mutated outer configurations, then applied a 900-iteration refinement per job. `local.py` exchanged outer constellations and refined up to seven initial families, retaining three, two and one. Its starting temperatures were 0.00045, 0.00022 and 0.00008.

The four intermediate sweeps tried alternative quality ratios on a budget grid. In `quality.py`, a log-quality decrement of 0.0008 estimated how often each quality factor entered the current routes. Spending was reallocated in proportion to estimated link counts, subject to quality limits. The algorithm recomputed routing and attempted up to two improving updates per budget and geometry. The recorded run used 65 seed geometries and 2,169 geometry–budget combinations in this stage.

After filtering and Pareto pruning, `subset.py` selected up to 100 points by dynamic programming. In increasing J2 order, appending point i after point j adds area (J1 of j − J1 of i) × (1.4 − J2 of i), using 1.2 as the initial J1 boundary. This maximizes hypervolume on the finite screened archive. ESA’s `combine_scores` returned −10,000 times hypervolume relative to (1.2, 1.4).

The driver used fixed loop limits, finite grids and successive reductions in the number of retained candidates. There was no coded stopping test based on leaderboard position. The transcript shows further refinement after the first provisional lead.

## 3. Difficulties and documented responses

| Difficulty observed in the record | Response |
|---|---|
| Two ESA evaluator links differed in score scale. | The source diff showed that the older `DhZfx09.py` link omitted the 10,000 multiplier. The problem-page version ending in `BpXhIVq.py` matched the official repository copy and supplied the final scoring function. |
| A preliminary PyKEP 3.1 installation without dependencies failed to import because `spiceypy` was missing. | An exploratory compatibility helper supplied constants and dates for geometry inspection. The recorded scoring environment used real PyKEP 2.6.4 and the unmodified evaluator. The failed import alone does not establish that all PyKEP 3 installations fail. |
| The description’s constraint indices and the evaluator’s coordinate conventions could be misread. | The code used the two signed outputs at zero-based indices 2 and 3. It reproduced the rover-separation mapping separately from the mapping used for rotating rover positions. |
| Repeated graph construction and site selection made the search computationally demanding. | A compiled screening kernel, cached propagation and parallel jobs were used. The six calibration comparisons showed absolute J1 differences below 3 × 10⁻⁹. No controlled speed comparison was recorded. |
| Orbital phase was sensitive to small parameter changes, and good designs were unevenly distributed across costs. | The search introduced annual phase corrections, ring seeds, budget-specific searches and quality sweeps. |
| The first `densify.py` launch raised `KeyError: 40` before its worker loop. | The seed-pool lookup was changed from 40 to the available budget 46. The subsequent run completed. |

## 4. Alternatives, replacements and performance evidence

The general random sampler became a source of seeds. Detailed searches increasingly concentrated on low-inclination rings and a rover shortlist. Polar patterns were tested. The delivered population contained 71 designs with sites {33, 60, 63, 99} and 29 with {19, 33, 63, 99}, according to the original CSV audit. Earlier candidates remained eligible through the archive. There is no recorded controlled comparison proving that polar patterns or omitted sites were inferior in general.

| Recorded checkpoint | Score |
|---|---:|
| Survey progress read while jobs were active | −5,684.524005 |
| First quality sweep, `fill` | −6,402.600369 |
| After ring search, `fill2` | −6,432.939135 |
| After polishing, `fill3` | −6,452.836141 |
| After densification, `fill4` | −6,470.702563 |
| Final screened selection, `quality.py` | −6,484.757543 |
| ESA validation and saved-JSON replay | −6,484.757538 |

The first six rows are screening estimates. The named fills used different combinations of earlier stages and the current fill. Separate `progress.py` reads could include previous fills and unfinished workers. Job-level ranking values could include penalties.

**Interpretation.** The sequence is consistent with benefits from refining geometry and filling gaps across budgets. The evidence cannot separate those effects from additional search effort, changes in candidate pools or interactions between operators. No ablation study, independent replicate series or quantitative comparison of rejected software setups was recorded.

## 5. File inventory and reproduction requirements

The recorded ZIP inventory contained 33 entries under `spoc2/`. The following groups cover those entries and the separately delivered files.

| File or group | Purpose and requirement |
|---|---|
| `SpOC2-optimizer.zip` | Distributed project containing the source, dependencies, official inputs and recorded results. The simplest starting point for replay or a new search. |
| `README.md`, `approach.md` | Installation, commands, file definitions, provenance and method. `SpOC2-approach.md` was a separate copy of the method. |
| `best.json`, `frontier.csv` | The 100 vectors and their official objectives, constraints and leave-one-out score losses. The separate copies were `SpOC2-100-designs.json` and `SpOC2-frontier.csv`. Replay requires the vectors. The frontier table is a comparison record. |
| `udp.py`, `data/spoc2/constellations/rovers.txt` | ESA evaluator and 100-site database. Required for replay and search. `validate.py` checks their recorded SHA-256 digests. |
| `requirements.txt`, `install_pykep_linux.py`, `environment.yml` | Pinned pip environment, installer for PyKEP and Boost, and an alternative conda specification. The recorded installation used the first two. |
| `run.py`, `validate.py`, `engine.py`, `subset.py`, `merge.py` | Driver, official scoring and checks, shared evaluation and logging, area calculation and subset selection, and chronological CSV export. Keep these for the packaged replay. |
| `survey.py`, `check.py`, `evolve.py`, `resonate.py`, `rings.py` | Initial sampling, six calibration checks, evolutionary search, repeating-orbit initialization and ring search. Used by the search driver. |
| `frontier.py`, `polish.py`, `densify.py`, `targeted.py`, `local.py`, `quality.py`, `paths.cpp` | Candidate loading and budget sweeps, successive refinements, quality allocation and compiled screening. Required for the full search. |
| `geometry/high.log`, `geometry/preselect.py`, `geometry/geom_high.cpp` | The first supplies 21 outer-orbit seeds used by the search. The other two regenerate geometry-only seeds separately. The three diagnostic lines in the log are skipped by the seed readers. |
| `score.json`, `counts.json`, `audit.json`, `timing.json` | Recorded validation results, evaluation totals, CSV audit and timing milestones. These are evidence files. |
| `evaluations(3).csv` | Separately delivered chronological log, originally exported as `evaluations.csv`. It is not required as search or replay input. |

**Temporary material.** The transcript also identifies `work/run/` worker CSVs, stage `.npy` caches, `start_ns`, stage console captures, a separate `replay/` output directory, compiled `paths.so` and `geom_high.so`, and preparation and audit files. The latter included `setup_study.py`, `stats.py`, `analyze.py`, `progress.py`, `audit.py` and `pack.sh`. The `esa/` area held source copies and setup material. The `insight/` area held geometry experiments, including `geom.py`, `bound.py`, `rovs.py`, `fit.py`, `rings.py`, `eq.py`, `eqincl.py` and `high.py`. Build environments, staging copies and an intermediate `evaluations.zip` were also recorded. These were outside the delivered ZIP. No complete manifest of every transient file or dependency installation is available.

## 6. What the evaluation log covers

**Assessment.** The log spans the staged experiment and a separate replay. It is broader than a log of the final refinement alone. It is a record of instrumented full-design calls, with no independent proof that every numerical objective or auxiliary calculation in the investigation was captured.

- The original audit reported **1,013,283 rows**, comprising **1,013,077 accelerated calls** and **206 official calls**. The official calls were six calibration cases, 100 final validations and 100 repeat validations. Counts include duplicates. The number of distinct designs was not reported.
- `engine.py` wrote worker records after each completed call. `merge.py` ordered them by finish time and assigned global evaluation numbers. The export includes elapsed seconds from optimization start, stage and worker identifiers, evaluator type, J1, J2, signed constraints, singleton score and all 20 variables. The audit reported 2,717 infeasible rows and zero out-of-bounds vectors.
- `single_score` is the signed hypervolume for one feasible point, with zero used for infeasible or noncontributing points. Adding these values would double-count overlapping areas. `completed_set_score` appears at the end of each full validation. The merger used the original saved score for both markers. The independent replay output separately confirmed the same result.
- The CSV does not enumerate every internal rover combination, partial geometry score, shortest-path calculation, cache hit, archive comparison or dynamic-programming transition. The geometry-only searches used auxiliary criteria without forming complete challenge vectors. There is no separate trace of calls outside the logging wrappers or attempts interrupted before a result was written.

## 7. Reproducibility and limitations

**Recorded verification.** The packaged replay reproduced the official score and a byte-identical `frontier.csv`. The maximum absolute J1 difference between the screen and ESA across the selected designs was 5.6914 × 10⁻⁹. Minimum reported separations were 3,244.114 km for rovers and 261.438 km for the satellite constraint. These checks cover the sampled epochs and the selected population.

**Replay versus search.** The documented commands after installation were `python run.py verify --out replay` and `python run.py search --out experiment`, each with a fresh output directory. The former scores the supplied JSON. The latter builds the kernel and runs the staged search using saved geometry seeds. The transcript documents individual stage executions and a successful packaged verification. It does not document a second complete search from the assembled driver.

**Environment and uncertainty.** The run used Debian 13 x86-64, CPython 3.12.16, GCC 14.2, PyKEP 2.6.4, SGP4 2.25, NetworkX 3.7 and PyGMO 2.20.0. ESA listed Python 3.9 for its tests. A full server dependency lock was unavailable. The search used eight forked processes, job-specific pseudorandom seeds, native compiler optimizations, single-precision distance labels and terminal-only rovers in screening. ESA’s full graph was used for official checks. Compiler and floating-point differences can alter the search trajectory. The small final discrepancies do not establish the screening error elsewhere in the archive.

**Timing.** The original report measured 17 min 58.557 s from the first recorded task timestamp through delivery. It assigned 141.716 s to research, 108.857 s to initial implementation, 506.165 s to iterative optimization, 32.679 s to selection and initial validation, and 289.140 s to replay, auditing and delivery. These were wall-clock intervals. Optimization included development between stages. The CSV’s last elapsed time of 604.901545082 s runs from optimization start through the last replay call. The archived timing milestones ended at replay, with the remaining delivery interval reported in the original conversation.

**Publication scope.** The evidence supports a locally verified population and a historical leaderboard comparison. It does not establish an official competition placing, continuous operational performance, statistical superiority over other methods or a globally optimal constellation set.

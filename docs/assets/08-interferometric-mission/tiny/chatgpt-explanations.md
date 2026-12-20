# ESA Interferometric Mission — experimental retrospective

18 December 2026 · Tiny DRO, Large DRO and Large HALO

**Evidence.** This report uses the original conversation’s source listings, launch commands, execution outputs and packaging records. The original ZIP and Markdown report were unavailable for reopening in the retrospective workspace. File references below are relative to the recorded archive root, `Interferometric-Mission/`, unless identified as scratch files. “Recorded” means supported by that history. Derived counts and interpretations are identified separately. No new optimization, objective evaluation or change to the original artifacts was made.

## 1. Chronology and results

The experiment used ESA’s three downloadable Python evaluators. Lower scores are better. The public comparison uses the 18 December snapshot, last checked at 19:45:31 UTC. No submission was made.

| Problem | Best local ESA score | Public best then | Estimated standing | Original search scores |
|---|---:|---:|---|---:|
| Tiny DRO | −0.14285714285714285 | −0.14285714285714285 | Joint first by score | 7 |
| Large DRO | −1.9851279000594886 | −1.9232599643069601 | First | 228,092 |
| Large HALO | −1.7209994051160025 | −1.5960737656157051 | First | 221,257 |

Seven existing Tiny entries shared the optimum. Assuming a new tie followed all seven, `boards/estimate.py` placed the hypothetical entrant first overall with 34.1111 points against 33.4444 for the next entrant after recalculation. The actual tie placement is unknown.

The chronology below uses the weakest epoch’s count of distinct nonzero baselines, summed over planes and counting opposite directions once. Higher counts are better. The evidence comes from the launch commands, worker summaries, `runs.json` construction and `Timing.md`. Run numbers are local to each large problem.

| Stage | Recorded approach and outcome |
|---|---|
| Preparation | Compared the challenge description, tutorial and evaluator files. Built a linear model of the three observations. Explored single-satellite DRO enumeration and a general geometric feasibility test. |
| Tiny DRO | Random feasible sampling reached the theoretical maximum of 30 on evaluation 7. |
| DRO 1–3 and HALO 1–8 | Annealed replacements kept every satellite visible. DRO 1 reached 1,657. HALO 1 reached 1,304 and reweighted HALO 7 reached 1,314. |
| HALO 9–16 | Fresh starts allowed two to five satellites to leave the last grid. The batch peaked at 1,319 in run 10. |
| HALO 17–24 | Started from shuffled copies of run 7 and deliberately changed selected satellites. Run 23 reached 1,388. |
| DRO 4–9 | Mixed fresh starts with continuations of run 1 and varied cooling and restarts. Run 5 reached 1,665. |
| HALO 25–32 | Added a compatibility test for the last two observations, retained the full initial-position list and widened later shortlists. Run 31 reached 1,438. |
| DRO 10–13 and HALO 33–36 | Further annealing and periodic resets. DRO retained 1,665. HALO 34 reached 1,440. |
| DRO 14–16 and HALO 37–39 | Perturbed archived formations and applied local repair. DRO tied 1,665. HALO 37 reached 1,445. |
| DRO 17–19 and HALO 40–42 | DRO 19 reached 1,667 through annealing. Further HALO repair runs tied 1,445. |

The saved DRO formation had epoch counts **1,668, 1,670, 1,667**. It first appeared at `dro_19` evaluation 2,997, problem-wide evaluation 192,232. HALO had **1,475, 1,445, 1,445** at `halo_37` evaluation 4,171, problem-wide evaluation 172,780. The final verification printed `halo_41#1` because that run started from the same grid. The collation output identifies the earlier discovery.

## 2. Final optimization algorithm

### Objective and representation

ESA’s written description used a maximum over epochs. The downloaded `fitness_impl` functions returned `-min(fill_factor)`. The experiment followed the code. Each chromosome contains initial relative positions and velocities in six component-major blocks, with position bounds ±1 and velocity bounds ±10. ESA applies a scale of 10⁻⁴ during propagation, divides positions by 1.23 at each later epoch, excludes points on or outside the cube boundary and converts the remaining positions to cells by truncation.

On a nonempty projected plane with $d$ distinct nonzero displacements up to sign, the occupied autocorrelation count is $2d+1$. The fill factor divides this by $(2g-1)^2$ for grid width $g$. Tiny used an 11 × 11 grid and the large problems used 21 × 21 grids. The search summed the XY, XZ and YZ fill factors at each epoch. The large-problem kernel counted displacements directly. ESA’s evaluator computed autocorrelations.

Each satellite’s search representation contains nine cell indices in epoch order, with x, y and z within each epoch. In the CSVs, the letters A through U encode integers 0 through 20. Tiny ends at K. VVV marks a cropped final observation.

### Initialization and feasibility

`problem.py` selects six independent rows of the normalized linear observation and velocity map by maximum absolute determinant. Inverting that submatrix gives a basis for sampling and reconstructing initial states.

- **Tiny.** `tiny.py` used NumPy seed 715, batches of 32 uniform samples in $[-0.98,0.98]^6$, and the first five satisfying the normalized absolute-value threshold of 0.999. It scored each formation directly with ESA. The stopping rule was agreement within $10^{-14}$ of −63/441, with a 100,000-trial cap. Five satellites provide at most ten unordered pairs per plane. All three planes attained that bound at every epoch.
- **Large fresh starts.** `Moves.sample` drew batches of 150 six-dimensional samples in $[-0.99,0.99]^6$, retained trajectories inside 0.999 and away from cell boundaries, and took the first 40 from a sufficiently large batch. Continuations used an earlier best grid.
- **Visible trajectories.** Each cell defines an interval, including unequal edge widths. `facets.py` eliminates the six independent coordinates and tests the three remaining linear relations using facet inequalities. The kernel shrinks cell intervals by $10^{-5}$. The recorded tests found agreement with 500 independent single-satellite linear programs per orbit. These were feasibility checks. The basis also bounded velocities within the allowed range.
- **HALO cropping.** `run.py` reconstructed run 20 from the fourth permutation of run 7 under NumPy seed 1284. It selected three satellites, moved their second-epoch z cells to the opposite extreme according to x, and marked their last observations cropped. For these trajectories the first six cell centers determine the state. The search checked that the final projected position exceeded the normalized boundary by more than 0.001. The winning visibility counts were 40, 40 and 37.
- **Final vectors.** `problem.witness` used linear programming to maximize the minimum normalized margin for each continuously visible satellite. Cropped satellites used the center construction. The code checked the resulting grid, bounds and ESA fitness. Many real vectors can represent one grid.

### Replacement, annealing and repair

`search.py` selects one satellite uniformly. `kernel.cpp` holds the other 39 fixed and computes the extra missing displacements available at each projected cell, correcting for opposite displacements at midpoints. It combines plane gains into three-dimensional position lists, applies epoch weights, a smoothing penalty and random perturbations, then joins compatible positions. A random mask can require changes at selected epochs. Later HALO code first screens pairs of later positions for compatibility with the initial cube. The early kernels used shorter lists at all epochs.

For epoch counts $v_t$, fixed weights $w_t$ and balance coefficient $b$, annealing maximized

$$
M(v)=\sum_t w_t v_t-b\left(\sum_t v_t-3\min_t v_t\right).
$$

Proposal weights also responded to epoch imbalance. Improvements were accepted, and a deterioration $\Delta M<0$ was accepted with probability $\exp(\Delta M/T)$. The temperature followed a geometric schedule. Periodic resets restored the best merit state. `History.record` logged the candidate before acceptance and retained strict improvements in the minimum epoch count. Consequently the reported best and the annealing state could differ.

The following settings are transcribed or derived from the launch commands and printed metadata. The `halo_20` weights follow the launcher’s three-crop setting. The low temperature is a schedule target. The last iteration need not attain it. The limit applies to truncated position lists. Noise amplitude in annealing was the listed multiplier times temperature plus 0.13.

| Run | Seed | Attempts | High → low | Epoch weights | Balance / smoothing | Limit | Noise multiplier / reset interval |
|---|---:|---:|---|---|---|---:|---|
| dro_1 | 183 | 10,000 | 3.8 → 0.10 | 0.76, 0.75, 1.49 | 0.14 / 0.009 | 72 | 1.6 / none |
| dro_5 | 3891 | 14,500 | 2.1 → 0.35 | 0.69, 0.75, 1.56 | 0.12 / 0.003 | 96 | 1.6 / 14,500 |
| dro_19 | 13685 | 14,000 | 3.6 → 0.30 | 0.49, 0.62, 1.89 | 0.08 / 0.002 | 128 | 2.8 / 3,500 |
| halo_7 | 227 | 12,500 | 4.0 → 0.10 | 0.25, 2.20, 0.55 | 0.10 / 0.002 | 72 | 1.6 / none |
| halo_20 | 240 | 8,000 | 5.0 → 0.10 | 0.18, 1.35, 1.47 | 0.12 / 0.001 | 72 | 1.6 / none |
| halo_29 | 5915 | 8,000 | 3.8 → 0.22 | 0.08, 1.19, 1.73 | 0.11 / 0.0004 | 256 | 1.6 / none |
| halo_34 | 9420 | 10,000 | 3.8 → 0.50 | 0.10, 1.57, 1.33 | 0.14 / 0.0004 | 256 | 2.0 / 3,300 |

The DRO chain was **1 → 5 → 19**. Run 5’s reset interval equaled its budget, so no reset occurred. The HALO chain was **7 → 20 → 29 → 34 → 37**. The driver follows these lineages even when another run led an intermediate batch.

**HALO repair.** `refine.py` used seed 11703, 72 cycles, weights (0.115, 1.46, 1.425), amplitude 13, depth 2, limit 256 and smoothing 0.0003. Each cycle selected a formation with a bias toward higher-ranked archive entries, attempted one or two forced perturbations, then made three shuffled sweeps of 40 satellites. Noise decreased across the sweeps. Repair merit was the minimum epoch count plus 0.21 times the weighted excess above that minimum, capped at 22 per epoch before weighting. After perturbation, moves were retained if their merit exceeded the current value minus 0.01. The archive held up to six entries with different epoch-count triples. Run 37 logged 8,682 complete candidates.

The large runs stopped at fixed attempt or cycle budgets. Some attempts produced no candidate. The history gives no prespecified global stopping rule or convergence certificate.

## 3. Difficulties and responses

| Recorded difficulty | Observable response |
|---|---|
| The challenge page required JavaScript. The formula conflicted with the code. | Read the official public data service, downloaded all three evaluators and compared their hashes with ESA’s repository copies. Used the executable objective. |
| The available PyPI versions excluded heyoka 3.2.0. Version 7.15.0 caused a `NoneType` error at `sol[4]`. | A temporary compatibility loader read the last returned field for model exploration. The experiment then installed 3.2.0 from conda-forge, regenerated the matrices and used the untouched ESA files for scoring. |
| Continuous states map to discrete cells and some trajectories leave the grid. | Used interval feasibility, explicit handling of truncated edge cells, and reconstruction with positive margins. |
| HALO’s middle observation lagged. Run 7 recorded 1,440, 1,314 and 1,459. | Changed weights, allowed controlled final cropping, seeded from earlier grids, enlarged the later position lists and added repair. |
| Attempts could fail to generate a compatible replacement. | Added projected compatibility screening and retained all eligible epoch-zero positions in the later HALO kernel. Run 3 logged 468 scores in 10,000 attempts. Run 31 logged 7,980 in 8,000 attempts. Each count includes initialization. |

**Interpretation.** The record is consistent with exchanging surplus coverage at one observation for better worst-epoch coverage. Seeds, initialization, weights and search operators changed together. The experiment does not isolate the causal contribution of each change.

## 4. Approaches left behind

- **Explicit DRO trajectory library.** Scratch `mission/dro_lib.py` generated `dro_lib.npz` with 628,584 planar histories and 981 vertical histories plus state witnesses. The recorded check concerned individual satellites. No formation score or comparative runtime advantage was established for that library. The delivered search used the general facet test.
- **Early HALO variants.** All-visible runs 1–8 peaked at 1,314 and fresh cropped runs 9–16 at 1,319. Seeded cropping reached 1,388 in the next batch. All-visible run 7 remained an ancestor of the final result. Fresh starts were tried again with the revised kernel, including run 31.
- **Earlier shortlist implementations.** The later HALO search reached 1,438 before further refinement. The archive retained both earlier engines to reproduce preceding stages.
- **DRO repair and further HALO repair.** DRO 14–16 tied the incumbent. Later annealing gained two counts. HALO 40–42 tied run 37. These observations concern the tested budgets only.

## 5. File inventory and reproduction requirements

The packaging output reported **65 ZIP entries**. This inventory groups repeated files by pattern and follows the recorded assembly commands. The separate `Interferometric-Mission.md` added final timing to the shorter copy inside `Interferometric-Mission.zip`.

| Files | Purpose and necessity |
|---|---|
| `README.md`, `Interferometric-Mission.md`, `Timing.md`, `SHA256SUMS.txt` | Instructions, method, measured intervals and integrity manifest. Reference material. |
| `repro/install.sh`, `repro/requirements.txt`, `repro/conda-sha256.txt`, `repro/README.md` | Environment installer, Python pins, native package hashes and system prerequisites. Use these or an equivalent environment. |
| `official/tiny-observatory-in-dro.py`, `official/large-observatory-in-dro.py`, `official/large-observatory-in-halo.py`, `official/SHA256SUMS` | Original ESA evaluators and their digests. The applicable evaluator is necessary for official scoring. |
| `results/tiny.json`, `results/dro.json`, `results/halo.json` | Final vectors, grids, scores and provenance. Sufficient as inputs to the corresponding ESA evaluators. |
| `run.py`, `problem.py`, `tiny.py`, `verify.py`, `runs.json` | Driver, model and encoding utilities, Tiny sampler, large-vector reconstruction and verification, and settings for 61 large runs. Retain all for the supplied driver, which imports modules and loads the manifest at startup. |
| `dro.npz`, `halo.npz` | Cached model arrays for large searches. The driver copies both. They can be regenerated from the evaluators. |
| `search.py`, `kernel.cpp`, `facets.py`, `refine.py` | Annealing, native counting and proposal routines, geometric tests and local repair. Required for the complete winning searches. |
| `archives/v1/` and `archives/v2/`, each containing `search.py` and `kernel.cpp` | Earlier engines. Necessary for reproducing the selected chains from seed. |
| `audit.py` | Reconstructs bounded states for logged grids and optionally replays official scores. Required for that independent audit only. |
| `logs/tiny.csv`, `logs/dro.csv`, `logs/halo.csv` | Primary search histories. Needed for trace analysis and replay. |
| `logs/audit1.log` through `audit3.log`, `logs/validation.csv`, `logs/verification/checks.csv` | Replay summaries, five extra direct checks and three delivered-vector checks. |
| `logs/reproduction/` | Clean rerun. Eight large stages each have a CSV and a `.meta` file. Each problem also has a CSV and JSON for the Tiny search or final large-vector check. |
| `boards/scores.json`, `boards/estimate.py`, `boards/retrieve.py`, `boards/SOURCES.md` | Anonymized snapshot, ranking calculator, optional refresh and provenance. Needed only for leaderboard analysis. |

**Other generated material.** The history identifies these scratch groups outside the delivered archive.

- `research/` held the site HTML and JavaScript, metadata JSON, ESA repository copies, tutorial, example images, submission helper and installation logs. `boards/` held the initial and refreshed leaderboard records and ranking utilities.
- `deps/`, `env/`, `install_test/` and `tmp/` held downloaded packages, virtual environments, matrix exports and temporary build files. `mission/` held working sources, `previous/` and `stage2/` snapshots, compiled `kernel.so`, experimental trajectory data and outputs.
- `mission/runs/` held worker CSVs, `.meta` settings and timestamps, `.best` incumbent records and console logs. `mission/audit/` held matching replay CSVs. `mission/results/` held direct checks and interim and final vectors. `rerun/` held the clean reproduction.
- `add_escape.py` and `upgrade.py` applied historical code changes. The stage launchers ran batches. `collate.py`, `validate.py`, `times.py` and `prepare.py` assembled logs, compared reproductions, calculated intervals and packaged `bundle/`. The delivery omits the original parallel orchestration and many temporary files. An exhaustive scratch manifest is unavailable.

**Recorded reproduction paths.** `run.py check all` checked the delivered vectors. `run.py solve all` rebuilt the selected chains from seeds. `run.py repeat` used one run’s stored initialization. Repeating a warm-started run alone does not demonstrate reproduction from seed. No experimental command was rerun for this report.

## 6. What the evaluation logs cover

**Finding.** The primary CSVs span the exploratory and selected search variants. They are a record of scored complete formations, including repetitions and rejected candidates. Official replays and extra checks appear in separate columns or files.

| Recorded activity | Full scores | Where recorded |
|---|---:|---|
| Original Tiny search, direct ESA | 7 | `logs/tiny.csv` |
| Original large searches, accelerated | 449,349 | `logs/dro.csv` and `logs/halo.csv` |
| Official replay of those large searches | 449,349 | `esa_score` and replay timing columns on the same rows, plus three audit summaries |
| Additional interim and final large-vector checks | 5 | `logs/validation.csv` |
| Clean reproduction of the selected searches | 75,994 | `logs/reproduction/`, comprising 7 direct Tiny scores and 75,987 accelerated large scores |
| Direct large-vector checks after reproduction | 2 | `logs/reproduction/dro.csv` and `halo.csv` |
| Independent saved-vector checks | 3 | `logs/verification/checks.csv` |

The original search total was **449,356**. The official replay batches contained 238,782, 83,776 and 126,791 rows. Each reported zero errors and zero maximum difference. The collation code checked matching indices, equal score strings and equal row counts. Tiny called ESA directly. The clean rerun comparison reported identical grids and scores throughout and identical final vectors.

**Derived accounting.** Counting each documented computation separately gives **449,373 direct ESA calls** and **525,336 accelerated scores**, or **974,709 full scoring operations**. This includes repeated work on the same formations. It is neither a count of unique solutions nor an independently instrumented lifetime total.

The large CSVs merge workers by completion time and retain run IDs, local evaluation numbers and elapsed times. Component gains, feasibility checks and attempts returning no complete proposal have no row in the search CSVs. Acceptance decisions, all failed attempts and random-generator states are not individually logged. No independent process-wide counter establishes that every possible invocation was captured.

## 7. Reproducibility limits

- The recorded clean installation used Linux x86-64, CPython 3.12.16, heyoka 3.2.0, pygmo 2.20.0, NumPy 1.26.4, SciPy 1.13.1 and g++ 14.2.0. The native kernel used `-O3 -march=native -std=c++17`. Package availability, floating-point behavior and ordering of tied candidates may differ elsewhere.
- The 75,994-score reproduction covered the selected chains. All original large grids underwent official replay, but that replay did not independently repeat all 61 stochastic searches. The primary large logs preserve cell histories. A unique continuous vector per trial cannot be recovered.
- Only Tiny has a demonstrated global optimum. The two large results are best observed values. The historical leaderboard estimates depend on the snapshot and tie assumption.
- The original timing record gives 148.389 seconds for research, 407.798 for implementation and intervening analysis, 106.159 for overlapping search intervals counted once, and 234.673 for remaining verification and packaging. The ZIP passed its check after **897.019 seconds**. The final recorded total including transfer and metadata checks was **920.479 seconds**. These wall times are specific to the recorded environment.
- This retrospective relies on the preserved history. It cannot independently certify the present archive bytes, every temporary file, or the absence of unlogged calls.

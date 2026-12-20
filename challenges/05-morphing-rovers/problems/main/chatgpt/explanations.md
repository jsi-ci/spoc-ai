# ESA Morphing Rovers experiment — retrospective report

**Recorded result.** On 18 December 2026, one 19,133-parameter rover recovered all 30 samples and scored **1.364320993423462** in ESA’s local evaluator. Lower scores are better. The lowest of 19 entries in the recorded [public leaderboard](https://optimize.esa.int/challenge/spoc-2-morphing-rovers/p/morphing-rovers) was 1.8563424348831177. The local score was 26.50% lower, corresponding to **estimated first place** in that snapshot. No submission was made. The 2023 event had ended, and the comparison confers no official placing.

**Evidence and scope.** This report uses the code, commands, file listings, CSV excerpts and execution outputs preserved in the conversation. The original archive was absent from the workspace available for this retrospective. File descriptions and verification results therefore refer to the original session. I could not independently reopen the archive or recheck every row. I performed no new optimization, simulation or objective evaluation and made no changes to the experimental artifacts. Interpretations and uncertainties are identified below.

## 1. Chronology and measured results

The experiment began with ESA’s specification, evaluator, six terrain maps and coordinates. Preliminary work examined local terrain patches along straight lines and the distribution of initial target bearings (`research/terrain.py`). The 30 initial bearings were distinct. The optimizer subsequently used that distinction to encode a separate steering schedule for each mission in one shared network.

The table reports full local calls to `morphing_rover_UDP.fitness`. Scores are rounded to six decimals. Record numbers come from the consolidated CSV and elapsed times start at the optimization clock, after initial setup.

| Record | Elapsed seconds | Stage and change | ESA mean | Samples |
|---:|---:|---|---:|---:|
| 1 | 20.711 | `base` — constant masks and direct steering | 2.272640 | 27 |
| 119306 | 118.142 | `routecheck` — evolved masks and ten-band steering | 1.613468 | 28 |
| 214830 | 201.366 | `beamcheck` — ten-band beam search | 1.488724 | 29 |
| 585611 | 398.234 | `deepcheck` — 30-band recurrent controller | 1.433217 | 30 |
| 688198 | 464.066 | `refinecheck` — further mask and steering-gain selection | 1.427343 | 30 |
| 936811 | 544.237 | `polishcheck` — wider searches and route combination | 1.382524 | 30 |
| 999999 | 634.946 | `transfercheck` — individually checked replacements | 1.364321 | 30 |
| 1000000–1000002 | 660.894–751.993 | AVX2, ordinary repeat and command-line verification | 1.364321 | 30 each |

Between `beamcheck` and `deepcheck`, `screen.py` compared 50 mask sets using short searches. The first 30-band test still used the earlier `form.npy` masks. Later refinement drew on the screening results. The chronology follows the stage commands and `full_evaluations.csv`. Recovery counts come from the printed evaluator outputs and `.details` records.

## 2. Algorithm and parameter settings

### Objective and constraints

In `official.py`, each mission starts facing east in mode 0. The score is the mean over 30 missions of `(1 + d/d₀) × T/(d₀/11)`, where `d₀` is initial distance. A final distance of at most 6 counts as recovery and sets the distance penalty to zero. Success uses the zero-based time-step index. Timeout or leaving the allowed region uses 500 and the residual distance. The longest successful final mission took 464 moves, corresponding to index 463.

The vector contains 484 mask entries, 146 biases, 18,496 weights and seven integer architecture choices. Continuous bounds are −100 to 100, with mask centers bounded below by `1e−16`. The integer upper bounds are `[1,1,6,6,6,6,4]` and lower bounds are zero. `verify.py` checked length, finiteness, bounds and integrality before full scoring. The evaluator limits turns to π/4 radians per step and enforces the map boundary and morphing cooldown.

### Initialization and evolutionary search

- **Masks.** `model.py` generated each 11 × 11 mask as `a + b·y + c·x + d·(x²+y²)/20`, with centered coordinates from −5 to 5. `baseline.py` used levels 1.05, 1.7, 3.6 and 7, zero slopes and curvature, steering gain 4 and zero corrections.
- **Mask evolution.** `forms.py` used seed 216, 24 generations of 96 proposals and 20 retained elites. Initialization mixed Gaussian perturbations with fixed alternatives. Later generations mutated sampled elites at different scales and drew one quarter of proposals from a regularized Gaussian fitted to the elite population. Levels were clipped to [0.02, 13] and coefficients rounded to five decimals. The best recorded direct-steering approximation was 2.0238879.
- **Early route evolution.** `routes.py` used seed 690, 65 generations of 60 proposals per mission and 14 retained alternatives. Initialization included zero, constant and Gaussian steering schedules. Operators included one-cut crossover with probability 0.32 and Gaussian mutation at a compulsory index and optional additional indices. Selection favored distinct fitness values. Corrections were clipped to ±0.5 and quantized in units of 1/16,384.

### Beam search and refinement

Python controlled the experiments. `engine.py` passed preblurred maps, coordinates, masks and controls to the C++17/OpenMP kernel in `sim.cpp`. It approximated the rotated terrain patch, velocities, mode changes and motion without running the complete neural network at every step.

Starting from each landing state, the search extended partial trajectories from the farthest remaining-distance band toward the target. It sampled stratified steering corrections within ±0.5, narrowed to ±0.31 in the nearest band. The first expansion used up to `min(width × branches, 8193)` proposals. Intermediate ranking favored fewer steps, greater progress and higher recent speed, with random perturbation and a penalty for crowding the same lateral position. Later searches pruned branches using an optimistic remaining-travel bound after finding an arrival. Terminal routes received simulated mission scores.

| Source | Recorded search budget, width × nominal branches |
|---|---|
| `beam.py` | Ten bands, 48 × 64, seed 192 |
| `screen.py` | 50 mask sets at 12 × 16, followed by retention of ranked designs |
| `deep.py` | Thirty bands, 48 × 48, seed 192 |
| `refine.py` | 60 designs at 14 × 16, then the best nine at 48 × 48 |
| `polish.py` | Four designs at 144 × 72, then the strongest at 300 × 96 and 352 × 88 |
| `launch.py` | Eight departure adjustments for 16 isolated bearings at 140 × 48, then a zero-adjustment pass for the other 14 at 190 × 60 |

The screening and refinement generators used seeds 42 and 945, respectively. `refine.py` initially paired four screened masks with gains 4, 3 and 2.5. It then perturbed designs sampled from up to six leaders, sometimes resampling gain from 2.5 to 5 in increments of 0.5. `polish.py` retained each improving route under the same shared masks and gain. Its output selected zero-based rank 2 from `refine.npz`. The final gain was **2.5**. The corresponding `polish.config` coefficients were as follows.

| Mode | Level a | Forward b | Lateral c | Curvature d |
|---:|---:|---:|---:|---:|
| 0 | 1.30415 | 0.00657 | 0.02534 | 0.00427 |
| 1 | 1.11546 | −0.45513 | −1.01519 | −0.23435 |
| 2 | 3.77964 | 0.34956 | −0.91999 | −0.36229 |
| 3 | 2.76932 | −0.09814 | 1.46595 | 0.02312 |

### Final controller, local correction and stopping

`multiplex.py` encoded the initial bearing sector as a five-bit word. The 40-unit recurrent layer alternated between a one-hot route representation and a distance-gated steering command. It held each correction between updates. The 30 × 30 correction table was embedded in recurrent weights. Steering combined normalized angular error, the selected correction and an optional first-turn adjustment. The network used average pooling and hard tanh throughout, with architecture choices `[1,1,3,3,3,3,3]` and zero convolution weights. It received no external mission identifier.

The mode command stayed positive. When switching was allowed, ESA’s simulator selected the best mask for the current terrain. The current move still used the prior mode and heading. A mode change blocked switching for the next eight steps.

`transfer.py` pooled matching-mask, matching-gain alternatives from refinement, polishing and departure searches. Its grouping key used departure bias, the last serialized offset, configuration key and stage, despite a comment referring to a route prefix. For each mission it considered up to eight predicted improvements exceeding `0.00001`, skipped unchanged proposals and accepted only strict improvements under ESA’s `run_single_scenario`. Nine alternatives were tested in total. Eight were accepted at zero-based indices 0, 7, 9, 11, 16, 19, 26 and 27. Index 5 was rejected. The combined vector then underwent full ESA scoring.

The search used finite generation, beam, band, pass and replacement budgets. No global convergence test or optimality certificate was recorded. Work continued after the first score below the public leader.

## 3. Difficulties and observed responses

| Recorded difficulty | Observed response and evidence |
|---|---|
| A large decision vector and costly repeated simulation | The search used 16 mask coefficients, explicit steering schedules, analytically assigned network weights and parallel approximate rollouts. No controlled speedup measurement was recorded. |
| Missed targets | Direct steering missed three samples. After ten-band beam search, map 2 mission 1 still ended 115.8 units away. The first 30-band run recovered all 30. |
| Approximate and official trajectories differed | Refinement predicted 1.403696 and obtained 1.427343. Polishing predicted 1.3684025 and obtained 1.3825243. The displayed move counts differed on four polished routes. Individual ESA checks preceded final recombination. |
| Numerical sensitivity and input compatibility | The implementation used binary-fraction corrections, bearing quantization and NumPy 1.26.4. The evaluator’s filenames resolved initial download failures for `Map1.jpg` and `Map6.jpg`. A potential NumPy 2 angle-type issue was flagged, without a documented failed full run under NumPy 2. |

**Interpretation.** Small numerical differences could alter rounded terrain cells and subsequent mode decisions. The record establishes discrepancies but does not isolate their causes. The final replacement at index 5 illustrates the risk. Its predicted score was 1.462899, ESA returned 1.817771, and the incumbent scored 1.466066.

## 4. Approaches superseded or retained

The constant-mask baseline, direct steering alone and the ten-band evolutionary controller were superseded as final policies. Evolutionary mask search remained an initializer. Beam search replaced evolutionary route generation as the principal route planner. The ten-band beam result improved the recorded mean from 1.613468 to 1.488724. Reusing the recurrent units for 30 bands produced 1.433217 and complete recovery. Approximate scores remained useful for screening, with official scoring deciding the final result.

**Evidence limit.** These are successive runs with changing search budgets, representations and sometimes masks. They were not controlled ablations. The record does not establish the independent contribution of each change. There is no documented objective result for gradient training, a learned convolutional policy or a direct search over all 19,133 variables.

## 5. Files and reproduction requirements

The original ZIP check reported 79 files under `morphing_rovers/`. The following inventory groups related files using the recorded packaging commands, listings and source. Paths are relative to that directory.

| Files | Purpose |
|---|---|
| `README.md`, `approach.md`, `requirements.txt`, `SHA256SUMS.txt` | Instructions and provenance, short method summary, direct package pins and file-integrity manifest |
| `official.py` and, under `data/spoc2/morphing/`, `coordinates.txt` and `Maps/{Map1.jpg,Map2.JPG,Map3.JPG,Map4.JPG,Map5.JPG,Map6.jpg}` | ESA evaluator, scenario coordinates and six height maps |
| `best.json`, `scenarios.csv`, `leaderboard.csv` | Final decision vector, mission-level results and historical leaderboard snapshot |
| `evaluations.csv`, `full_evaluations.csv` | Consolidated scored records and the all-mission subset preserving original record numbers |
| `run.py`, `verify.py`, `record.py`, `collate.py` | Command-line driver, bounds and ESA checks, stage logging and chronological merge |
| `baseline.py`, `model.py`, `forms.py`, `routes.py` | Initial design, mask and ten-band encoders, mask evolution and route evolution |
| `engine.py`, `sim.cpp`, `beam.py`, `screen.py` | Python/native interface, accelerated simulation and tree expansion, ten-band planning and mask screening |
| `deep.py`, `multiplex.py`, `refine.py`, `polish.py`, `launch.py`, `transfer.py` | Thirty-band search and encoding, mask/gain refinement, wider beams, departure tuning and ESA-checked replacements |
| `decode.py`, `audit.py` | Reconstruct historical representations and check log structure, references and final-vector consistency |
| `archive/start` | Shared optimization start time in Unix nanoseconds |
| `archive/{base,routecheck,beamcheck,deepcheck,refinecheck,polishcheck,transfercheck,cpu_avx2,repeat,verification}.{json,details}` | Ten complete vectors and corresponding per-mission records |
| `archive/{route,beam,screen,deep,refine,polish,launch}.config` | Shared parameters and stage-specific settings referenced by log rows |
| `archive/{form.npy,route.npz,beam.npy,screen.npz,deep.npy,refine.npz}` | Mask elites, route pools, selected beams and ranked design checkpoints |
| `archive/polish-0.npy` through `archive/polish-5.npy`, `archive/polish.npz`, `archive/transfer.npz` | Six retained route sets, selected polished policy and compact final policy |

**Minimum files depend on the reproduction goal.**

- **Score the saved vector.** Use `best.json`, `official.py`, the seven data files and compatible dependencies. The supplied verification command also uses `run.py`, `verify.py` and `record.py`. Neither the compiler nor the search history is required.
- **Regenerate the vector.** The supplied rebuild path uses `run.py`, `model.py`, `multiplex.py`, `archive/transfer.npz`, the coordinates and NumPy. It compares with `best.json`. The original output reported exact agreement on all 19,133 entries.
- **Repeat the search.** Retain the Python search, logging and verification modules, `sim.cpp`, evaluator, data and dependencies. A C++17 compiler with OpenMP is required. The archived CSVs and checkpoints support historical analysis.

**Other recorded files.** The delivered container was `morphing_rovers.zip`. Separate downloads named `approach(3).md`, `best(2).json` and `full_evaluations.csv` corresponded to packaged outputs. Working files included `runs/` stage CSVs and checkpoints, `sim.so`, blurred-map caches, sampled patches, synthetic controller tests, source snapshots, installation and execution logs, ESA downloads and leaderboard responses under `research/` and `board/`. `localdeps/` and `formatters/` held software, and `check/` held an extracted verification copy. A complete inventory of temporary files is unavailable. The driver and decoder describe future outputs such as `new_best.json` and `evaluation-<index>.json`. Their creation in the original experiment is unconfirmed.

## 6. Evaluation-log coverage

**The log spans multiple development stages and verification runs. It records scored trials and aggregates. Its coverage is narrower than a complete function-call trace.** The historical `collate.py` output reported the following counts.

| CSV method | Rows | Scope |
|---|---:|---|
| `ESA.udp.fitness` | 10 | Complete official evaluations, including repeats |
| `fast-mean` | 2,304 | Approximate all-mission mask trials |
| `beam-mean` | 125 | Means of selected simulated routes |
| `combined-mean` | 6 | Means after combining retained routes |
| `fast-route` | 117,000 | Individual evolutionary route trials |
| `beam-route` | 880,548 | Terminal simulated routes |
| `ESA.run_single_scenario` | 9 | Individual official replacement tests |
| **Total** | **1,000,002** | **Mixed scopes and scoring methods** |

`full_evaluations.csv` contains 2,445 all-mission rows, including 2,435 approximate means. The other 997,557 rows concern single missions. Some means reuse previously scored routes. The total cannot be interpreted as a count of independent complete rover evaluations or unique designs.

All ten documented full ESA calls are accounted for. The 30 constituent mission results of each call were stored in detail files, without separate consolidated rows for those internal calls. The initial mask trials likewise logged means. Unfinished beam states, pruning decisions and some console summaries lack individual rows. For example, `transfer.py` printed a recombined estimate of 1.364320794741165 before the official result of 1.364320993423462. The original audit checked counts and 3,750 route references. It could not establish whether any calls occurred outside the logging wrappers.

`record.py` measured wall time from `runs/start`. Parallel results share a batch-return timestamp. `collate.py` assigned numbers after merging stage logs. Within-batch ordering does not establish individual completion times.

## 7. Reproducibility and interpretation limits

- **Repeatability.** The four final JSON copies had matching recorded hashes and identical official scores, including an AVX2 check. The original session also recorded identical hashes for the evaluator from the challenge site and ESA repository. Server-side scoring was never tested.
- **Scope.** The initial bearings distinguish the published missions. Generalization to unfamiliar locations, changed terrain or ambiguous bearings was not measured. No independent holdout or distribution of results across complete search seeds was reported.
- **Environment.** The recorded system used Linux x86-64, Python 3.12.16, CPU PyTorch 2.6.0, torchvision 0.21.0, NumPy 1.26.4, imageio 2.38.2, Matplotlib 3.10.8, Pillow 13.0.0, g++ 14.2.0 and seven OpenMP workers. The dependency dry run proposed SymPy 1.13.1 while the installed inventory showed 1.14.0. The dependency file does not freeze the entire environment.
- **Search replay.** Development and execution were interleaved. The final `run.py search` driver was assembled afterward. The transcript documents staged execution, compilation, imports, reconstruction, verification and an archive audit. A complete rerun through that final driver is unconfirmed. Floating-point arithmetic, compiler settings and library versions can affect trajectory selection.
- **Timing.** The original recorded interval was 18:27:14.682–18:46:14.355 UTC, totaling **1,139.673 seconds**. The reported split was 144.719 seconds for research and setup, 42.092 for initial implementation, 634.946 for optimization through the first final-vector score, and 317.916 for further verification, packaging and delivery. Later implementation occurred during the optimization interval. The intervals measure elapsed wall time and include overlapping work.

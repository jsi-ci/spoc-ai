# Quantum Communications Constellations

[Official challenge](https://optimize.esa.int/challenge/spoc-2-quantum-communications-constellations/About) · [Problem and standings](https://optimize.esa.int/challenge/spoc-2-quantum-communications-constellations/p/quantum-communications-constellations) · [Website](../../../../docs/challenges/04-quantum-communications-constellations/index.html).

## Problem

Design two Walker satellite constellations to relay optical communication between seven motherships and four surface rovers on a fictional planet. Choose four rover sites out of 100, the two constellations' semi-major axes, eccentricities, inclinations, arguments of perigee and quality factors, and their integer numbers of satellites per plane, planes and phasing. Each design has 20 variables. For each of ten sampled annual epochs, the official evaluator propagates the orbits using SGP4, constructs a visibility graph and scores the average shortest path over all 28 mothership–rover pairs. Link cost grows logarithmically with squared distance relative to quality. Unreachable pairs incur a large penalty. Communication cost J1 is normalized by 34; infrastructure cost J2 is total satellite count weighted by quality, divided by 100,000. Lower is better for both.

The four chosen rovers must have official minimum separation of 3,000 km. The satellite constraint uses a minimum 50 km distance over pairs considered by the official graph construction at the sampled epochs. This is not a continuous-time safety certificate. Submit up to 100 designs; the official score is −10,000 times hypervolume relative to (1.2, 1.4).

## Original results

| Measure | ChatGPT | Claude |
|---|---:|---:|
| Verified official fitness | -6484.75753784174 | -6533.462978377465 |
| Estimated leaderboard rank | 1 | 1 |
| Feasible, nondominated designs | 100 | 100 |
| Improvement over leaderboard | 0.280% | 1.033% |
| J1 range | 0.715775–1.142026 | 0.714055–1.143936 |
| J2 range | 0.000399795–1.24 | 0.000249630–1.17 |
| Satellites in individual designs | 20–124 | 16–117 |
| Distinct sets of four rover sites | 2 | 7 |
| Minimum official rover separation (km) | 3,244.114 | 3,134.968 |
| Minimum official satellite distance (km) | 261.438 | 183.697 |
| Total reported task time | 17 min 58.557 s | 2 h 43 min 35 s |

The archived public best was -6466.645 (leaderboard checked on December 18). Both final sets are feasible and nondominated, and their scores were independently evaluated using the identical official source and roster. All original vector digits and the submission wrappers are preserved. The evaluator's objective values and constraints match ChatGPT's original table exactly and Claude's to floating-point rounding (max objective difference 2.22e-16). Independent area integration agrees exactly with official PyGMO aggregation.

The [public leaderboard screenshot](leaderboard/snapshot.png) independently confirms the public best at the website’s displayed precision; [transcribed scores](leaderboard/displayed-scores.csv) retain the ten visible rows.

[Verified Pareto fronts](../../../../results/04-quantum-communications-constellations-pareto.png). The main visual difference appears at low infrastructure cost, where Claude's Pareto front often has lower communication cost. The two sets are much closer at larger costs.

### Timings

| Phase | ChatGPT (s) | Claude (s) |
|---|---:|---:|
| Research | 141.716 | 166 |
| Implementation / analysis | 108.857 | 1,877 |
| Exploratory optimization | included in iterative optimization | 2,520 |
| Iterative/production optimization | 506.165 | 4,439 (includes official scoring) |
| Selection/initial validation | 32.679 | included above |
| Replay, verification, packaging | 289.140 | 812 |
| Total reported | 1,078.557 | 9,815 |

ChatGPT's timing milestones end at replay; the retrospective supplies the final delivery interval. Claude's exploratory time is a sum of reported individual durations, partly corroborated; the implementation interval is the remainder and includes other tests. The reported phases sum to 9,814 s and the retrospective's timestamps imply 9,819 s, so precision beyond a few seconds is unwarranted.

## Optimization approaches

Both models independently identified an important property of the evaluator: communication performance is sampled once a year at ten epochs. A small change in orbital radius can alter where the satellites will be at those snapshots, while a suitable choice of orbital phase and nodal drift can make favorable configurations recur relative to the rotating planet. Both searches target these near-resonant orbits rather than sampling radii indiscriminately.

Claude identified an additional computational shortcut: because most communication paths use a single relay, it could screen pairs of constellations using separately computed cost tables before jointly evaluating promising combinations. This made a very large search practical. The annual-snapshot strategy is specific to the benchmark and does not establish equivalent communication performance at times between snapshots.

The compiled kernel scores are screening estimates; only final official calls establish official fitness.

**ChatGPT.** It starts with random surveys, then budget-specific evolutionary searches over paired Walker constellations. Phase-aware moves use SGP4 rates to preserve or adjust annual angular advance. The C++ graph kernel simultaneously computes shortest paths from the seven motherships; a branch-and-bound procedure selects the four compatible rover sites. Initially all 100 sites are tested; a 29-site shortlist is used in selected later searches. The search introduces resonant equatorial, inclined and polar geometries, near-equatorial rings, simulated annealing and targeted changes to the outer constellation. The original geometry-only seed generator evaluates approximate upper-shell coverage for a fixed set of rover sites. It produces 21 outer-orbit seeds used in polishing. Quality sweeps change spending at different budgets, then estimate how often each quality factor contributes to the current routes and reallocate cost accordingly. The method finally selects up to 100 designs by exact two-dimensional hypervolume dynamic programming on the finite screened archive. [Retrospective](chatgpt/explanations.md) · [Original README](chatgpt/original-readme.md).

**Claude.** A C kernel builds SGP4 positions, calculates approximate shortest paths and chooses rover sites by branch and bound. It uses a fast pair-screening approximation: most routes use one relay, so separately computed constellation-half tables can screen millions of possible pairings before joint evaluation. A more complete kernel evaluates promising candidates (up to three links normally and four in final selection, rover terminals only); it still differs from the official graph. The production search begins from random resonant halves and builds multiple islands, retaining a small archive per total satellite count. It exchanges archives between two workers, recombines constellation halves, uses phase-rate-aware mutation and joint budget-preserving simulated annealing. The later low-budget stage frees both quality factors at 60 levels. Final refinement uses all 100 rover sites, refines the quality split on a fine budget grid, then optimizes the 100-design subset by exact dynamic programming. [Retrospective](claude/explanations.md) · [Original approach](claude/original-readme.md).

The original retrospectives explain how both approaches evolved. Their final settings were informed by earlier exploration, including the rover shortlists; there is no controlled ablation to isolate the benefit of individual operators.

## Evaluation histories

- ChatGPT: 1,013,283 instrumented complete-design calls (1,013,077 screened and 206 official, including six calibration and two rounds of 100 final checks). There are 969,633 distinct complete vectors and 2,717 reported constraint failures. Every final vector appears in the search log. The 100 vectors first appear during densification (7), targeted (3), local (11) and final quality allocation (79).
- Claude: 147,688 rows, 147,588 archive-accepted rows plus 100 final official evaluations. The worker counter lower bound is 66,403,748 joint kernel evaluations; the 454 batch summaries additionally report 2,962,128,000 approximate pair screenings. Neither figure covers all exploratory or final selection work. Only 129,845 rows have all 20 recorded parameters, including 129,151 distinct complete vectors. 17,843 rows omit rover choices; six recorded inclination values round just above π (3.141592654) while all delivered final vectors pass exact bounds. No exact final search vector or matching first 16 parameters appears before official scoring; the final selection work is absent from the log.

[Convergence plot](../../../../results/04-quantum-communications-constellations-convergence.png). We reconstruct cumulative best **capped** hypervolume over up to 100 nondominated points using the logged objectives; the intermediate curves are not independently evaluated official scores. ChatGPT's curve uses recorded feasible screened and official points; Claude's uses accepted internal records (the search's feasibility checks, not separately logged constraints) and final official points. Where rover data are absent the objective records still contribute, but the curve cannot certify those designs. The first logged capped estimate better than the public best occurs at 367.631 s (evaluation 582,180) for ChatGPT and 2,960.890 s (record 132,459) for Claude. Their final capped logged estimates agree very closely with the independently verified sets. The logged times start at different points (ChatGPT initial optimization; Claude production run only), and record counts do not measure equivalent computational cost.

## Reproduction

Run from the repository root. The reference platform is Linux x86-64; Windows users can run the Linux commands in WSL 2, with Conda installed inside Ubuntu. Native macOS independent verification can be attempted if the legacy PyKEP package is available for that architecture. Use Linux x86-64 for both compiled original optimizers (C++17 forked search or GCC C/OpenMP).

### 1. Independently evaluate both original approximation sets

```sh
conda env create -f challenges/04-quantum-communications-constellations/environment-verify.yml
conda activate spoc-ai-qcc-verify
python tools/verify.py 04-quantum-communications-constellations
```

### 2. Complete ChatGPT execution, regenerating outer geometry seeds

```sh
conda env create -f challenges/04-quantum-communications-constellations/environment-chatgpt.yml
conda activate spoc-ai-qcc-chatgpt
python tools/optimize.py 04-quantum-communications-constellations chatgpt
```

The wrapper uses the original geometry seed generation commands before the original `run.py search` (eight forked search workers). It passes no saved best solution or optimized pool. The legacy driver itself originally used the archived optimized geometry file; reproduce that configuration conditionally with `--archived-seeds` if desired. The 21 saved geometry parameter tuples are regenerated exactly by the original seeded generator on the validation machine; the coverage scores may differ at floating-point level. Our full fresh-input execution completed in 286.579 s, reproduced all 100 decision vectors and official fitness exactly, and generated byte-identical best.json and frontier.csv. The new stage counts match all 1,013,183 original pre-replay evaluation records. The three historical geometry examples in the source are diagnostics only and are skipped by the seed reader. The delivered code preserves problem-tuned settings, as intended. No original quick option exists for ChatGPT; `--prepare-only` checks source staging without search.

### 3. Complete Claude execution

```sh
conda env create -f challenges/04-quantum-communications-constellations/environment-claude.yml
conda activate spoc-ai-qcc-claude
python tools/optimize.py 04-quantum-communications-constellations claude --quick
python tools/optimize.py 04-quantum-communications-constellations claude
```

The optional quick run uses the originally documented two-minute test configuration, seed 5; the full run uses 70 minutes, seed 2026 and two workers. Time budgets are not hard deadlines (individual search stages may overrun). Official setup generates mothership positions from the staged, hash-checked ESA inputs; no previously optimized results are needed. The wrapper runs the original official scoring and log merge after optimization. The original two-minute configuration independently completed here in 169.209 seconds including setup, scoring, log merge and independent verification, producing 100 feasible designs with fitness -6474.640238159466. The full 70-minute configuration awaits testing; the exact historical search path is not guaranteed because of wall-clock control and asynchronous exchange.

### 4. Verify the generated execution report

Copy and paste the final verification command printed by the optimizer. To retrieve commands for earlier runs:

```sh
python tools/list_runs.py
```

The compact reports are distinct from the original experiment. Use the model or verification Conda environment. Actual local validation used compatible Linux dependencies, not an independent solve of all Conda environment specifications. No algorithm search logic or original stage parameters were changed. See the [validation record](../../../../results/04-quantum-communications-constellations-validation.md).

## Large evaluation logs

```sh
python tools/plot_quantum.py --chatgpt-zip "path/to/chatgpt 04 Quantum Communications Constellations.zip" --claude-zip "path/to/claude 04 Quantum Communications Constellations.zip"
```

Alternatively use `tools/prepare_quantum_data.py` with the same ZIP options, then run `python tools/plot_quantum.py`. The two Claude copies of its original large log are byte-identical; only one copy is needed in the data archive. Full log hashes are in the data manifest.

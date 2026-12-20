# Trappist Tour

[Official challenge](https://optimize.esa.int/challenge/spoc-trappist-tour/About) · [Website report](../../../../docs/challenges/02-trappist-tour/index.html)

## Problem

Plan a spacecraft tour of all seven planets of the TRAPPIST-1 system. It starts 10 AU from the star with a nominal velocity magnitude of 10 km/s. The spacecraft must visit each planet exactly once and maintain a safe distance from the star. The 34 decision variables encode the entry direction and travel time, six flybys and their subsequent deep-space maneuvers, and the order of the seven planets. The objectives are total velocity change (Δv, m/s) and total flight time (days), both minimized. There is no single best trajectory: the challenge rewards a set of up to 100 solutions by its **negative dominated hypervolume** relative to (2500 m/s, 4000 days). Smaller fitness is better.

## Original results

| Measure | ChatGPT | Claude |
|---|---:|---:|
| Verified official fitness | -5,906,932.477832450 | -5,907,097.769045892 |
| Estimated leaderboard rank | 1 | 1 |
| Feasible, nondominated tours | 100 | 100 |
| Distinct planet orders | 27 | 25 |
| Minimum Δv (m/s) | 0.000001902 | 0.000000044 |
| Shortest tour (days) | 1512.002 | 1516.020 |
| Total measured task time | 16 min 57 s | 4 h 10 min 45 s |
| Logged trajectory evaluations | 192,718 | 151,920 |

The public best checked on December 18 was -5,870,436.818. Both original solution sets are estimated to lead it (0.622% and 0.625% more dominated area, respectively). Claude's set score is lower by about 165.29; this is a difference of about 0.0028% of ChatGPT's score magnitude. The experiment is not a controlled compute-budget comparison.

We independently evaluated all 200 tours using the byte-identical official Python/PyKEP evaluator (PyKEP 2.6.4, PyGMO 2.20.0). Both sets are feasible and nondominated, and the official scores agree with separate geometric area calculations. Each tour's rescored objectives match the original front to the precision recorded in the archive. The full verification records, original JSON submissions and normalized per-tour objective tables are in the model directories.

## Algorithms

ChatGPT’s trajectory generator takes advantage of gravitational flybys: it concentrates the main velocity changes in the incoming trajectory and first braking maneuver, then seeks almost ballistic transfers between the remaining planets. Instead of freely varying all 34 variables, it solves for encounter times and orbital-plane crossings and constructs promising tours. Claude also uses orbital mechanics to guide its search, but repeatedly re-optimizes the entire partial tour before extending it.

**ChatGPT.** A physics-informed generator (C++ with Python bindings) constructs the inbound trajectory backward from its encounter conditions. It fixes the opening pair b → c, samples initial velocity increment, braking, approach angle and tilt, and searches the remaining planet orders using a beam search. Each extension solves for a matching arrival time and orbital-plane crossing. Successful complete tours are evaluated by ESA's evaluator. Later stages concentrate the sampling around promising angles, fuel budgets and near-ballistic paths, with duration screens to avoid unpromising branches. Constrained SLSQP refinement varies four entry/braking parameters while holding encounter topology fixed. Exact two-objective dynamic programming chooses the best 100 tours from the archive. [Original retrospective](chatgpt/explanations.md) and [original approach](chatgpt/evidence/approach.md).

**Claude.** A fast Numba model of the trajectory physics guides beam search over three-day windows for the first planetary arrival. A grid scan generates candidate first encounters and the weighted cost `J = T + λΔv` ranks promising tours, where λ reflects the time–velocity-change trade-off. The later beam re-optimizes the entire partial tour before extending it to the next planet. Each window retains the most promising complete tours for official evaluation. The initial sweeps consider unrestricted opening pairs; later sweeps focus on b → c, allow a larger velocity mismatch on the first transfer, and use a finer date grid. Levenberg–Marquardt and constrained SLSQP are designed to handle the kink in burn magnitude at zero. Basin hopping locally perturbs and improves burns, timings and orders; crossover recombines compatible tour segments. Trade-off arcs vary λ, while a hypervolume refinement step weights each tour by its individual contribution. Exact dynamic programming chooses the best 100. [Original retrospective](claude/explanations.md) and [original approach and run instructions](claude/original-readme.md).

**How the search evolved.** Both models reach the same opening pair b → c, but by different routes. ChatGPT's analytical estimates motivated fixing it from the outset. Claude's retrospective describes an initial beam sweep interrupted after 37 of 115 planned windows, followed by a redesigned beam that refines the entire partial tour, a focused sweep with larger first burns and narrower opening choices, a larger shifted-window sweep, and interleaved local refinement, basin hopping and crossover. According to the retrospective, 98% of logged tours from the first two sweeps already opened with b → c, and all 100 final tours do so. Several settings changed together, so no individual modification can be credited with its entire score gain.

## Evaluation histories

- ChatGPT: 192,134 search/refinement records, 484 later pilot replay records and 100 final verification records.
- Claude: 151,920 logged official evaluations, including 7,400 from the superseded first beam according to the retrospective. The log contains 120,104 distinct decision vectors (31,816 repeats) and 9,560 feasible rows whose Δv is at least 2,500 m/s and hence contribute no hypervolume. Kernel validation, export, independent checks and smoke tests bypassed the historical log; internal partial-tour evaluations and unlogged tuning are also excluded.
- All rows are consecutively numbered, time-ordered, contain in-bounds vectors and report feasible constraints; all 100 saved vectors for each model occur in its log. Claude’s final vectors first appear in hypervolume refinement (95), basin hopping (3) and trade-off arcs (2); this describes the stage that produced the exact final vector, not its entire ancestry. Internal evaluations and rejected or incomplete trials are not comprehensively logged in either case.

The [convergence figure](../../../../results/02-trappist-tour-convergence.png) reconstructs the best negative hypervolume attainable with at most 100 logged feasible points at sampled times, using the original ChatGPT exact subset selector on each model's nondominated cumulative archive. This is post-processing of the logged objective values, not a new physics evaluation. The uncapped archive hypervolume is different; it is not the challenge score. The final capped log scores match the independently verified solutions within 0.001. The first chronological log prefix whose best at-most-100 set outperforms the leaderboard occurs at evaluation 489 (8.706 s) for ChatGPT and at evaluation 10,601 (984.533 s) for Claude. Claude’s uncapped and capped archives cross at the same row, although the capped score (-5,870,900.166) differs from the uncapped score (-5,870,901.698). These are elapsed times on the original optimization clocks, not total task times or a controlled speed comparison.

## Execute and verify

Start in the repository root. This problem has its own Conda environment (PyKEP 2.6.4 uses the older API). The original ChatGPT experiment ran on Linux x86-64; that platform is recommended for faithful execution. On Windows, use a Conda installation inside WSL 2, not native Windows for the ChatGPT optimization. On macOS, try the same commands in Terminal with Command Line Tools installed; availability of the legacy PyKEP build on the native architecture and Mac execution have not been verified. In case the environment cannot be solved, use a Linux x86-64 environment (e.g. VM or remote Linux system).

```sh
conda env create -f challenges/02-trappist-tour/environment.yml
conda activate spoc-ai-trappist
python tools/verify.py 02-trappist-tour
```

The environment file follows Claude's original Conda recipe. The ChatGPT archive also includes its exact Linux binary installer and pip pins under `chatgpt/algorithm/`; see its original README for the original environment. The verification here used the pinned PyKEP build and PyGMO 2.20.0. The proposed Conda recipe is not a fully locked historical environment.

**Functional checks (reduced budget):**

```sh
python tools/optimize.py 02-trappist-tour chatgpt --quick
python tools/optimize.py 02-trappist-tour claude --quick
```

**Complete delivered-program execution:**

```sh
python tools/optimize.py 02-trappist-tour chatgpt
python tools/optimize.py 02-trappist-tour claude
```

The wrappers stage only original source and official evaluator in fresh work directories and launch the original `optimize.py` (8 workers) and `run.py` (2 workers), respectively. No historical solutions or optimized intermediate files enter the search. Use `--procs N` to change worker limits deliberately; the original quick settings are preserved. Claude's original quick flag is `--smoke`. On Linux, ensure g++ is installed for ChatGPT; on macOS, the compiler adapter changes only platform flags. The run log, raw program artifacts and evaluation CSV remain inside the new run directory. To validate a run after completion:

Copy and paste the final verification command printed by the optimizer. To retrieve commands for earlier runs:

```sh
python tools/list_runs.py
```

The report comparison uses an absolute fitness tolerance of 0.001 to accommodate small floating-point differences.

### Historical execution versus delivered program

Both models delivered runnable consolidated fresh-data pipelines, so no previously optimized starting pool is required. ChatGPT's historical run used evolving generator snapshots and separate commands; earlier source snapshots are not provided and its final packaged schedule omits the extra pilot replay. The packaged schedule was not documented as having been executed in full before delivery. Claude's retrospective establishes concrete differences between the historical execution and the delivered `run.py`:

- The first beam sweep is omitted, and the second and third sweeps used additional arrival windows.
- The fourth sweep used a different initial date and alternating λ multipliers, instead of the packaged constant multiplier.
- Three historical wide basin-hopping and three crossover runs, interleaved with other stages, are consolidated into one of each in the packaged default order. Original crossover parent counts also differed.
- The early source revisions, original job lists, stored intermediate tours and historical evolutionary seeds were not supplied. The delivered program has its own fixed default seed.

The retrospective reports that the original smoke tests exactly reproduced all 200 tours for each of two historical sweep-3 windows, but the window archives needed to check that claim are not among the supplied files. This is evidence for deterministic beam stages, not for replication of the full historical run.

Accordingly, full new runs test the LLM-delivered algorithms, not guaranteed exact replays of the original experiments. Historical winning-run reconstruction is not established for either. Both original quick modes were independently executed successfully on Linux; the ChatGPT quick run repeated the historical wide milestone within 0.001. The Claude smoke run deliberately covers two arrival windows. Full delivered-program executions remain pending. See the [validation report](../../../../results/02-trappist-tour-validation.md).

## Large data

Use the original ZIPs directly to regenerate the plots:

```sh
python tools/plot_trappist.py --chatgpt-zip "path/to/chatgpt 02 Trappist Tour.zip" --claude-zip "path/to/claude 02 Trappist Tour.zip"
```

Alternatively place the original logs at the paths specified in `data-manifest.json` using `tools/prepare_trappist_data.py` with the same two ZIP arguments, then run `python tools/plot_trappist.py`. The inputs are SHA-256 checked. The original source archives and full logs remain outside Git.

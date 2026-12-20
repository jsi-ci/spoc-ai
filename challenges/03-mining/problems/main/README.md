# Mine the Belt

[Official problem](https://optimize.esa.int/challenge/spoc-mining/p/mine-the-belt) · [Challenge description](https://optimize.esa.int/challenge/spoc-mining/About) · [Website report](../../../../docs/challenges/03-mining/index.html)

## Problem

Plan a spacecraft's route through a hypothetical asteroid belt around TRAPPIST-1. From 10,000 candidate asteroids, choose a starting asteroid, the subsequent visiting order, the arrival dates and the duration of mining. Three types supply valuable materials and a fourth supplies propellant. The ship begins with a full tank equivalent to 10,000 m/s of Δv, consumes fuel on Lambert rendezvous transfers, and can refill at fuel asteroids. Harvest at a stop is the smaller of the asteroid's mass and stay duration divided by 30 days.

The goal is to maximize the minimum of the three resource totals. The official fitness is its negative; lower is better. The padded chromosome contains three 10,000-entry blocks (arrivals, stays and asteroid permutation); only the feasible visited prefix earns material. The evaluator checks the last arrival against day 1827 rather than imposing a final mining completion deadline.

## Original results

| Measure | ChatGPT | Claude |
|---|---:|---:|
| Verified official fitness | -11.046300325581022 | -11.396779161129944 |
| Estimated leaderboard rank | 1 | 1 |
| Counted material visits (types 0/1/2) | 15 / 15 / 14 | 14 / 14 / 14 |
| Refuelling visits | 15 | 11 |
| Total transfers | 59 | 53 |
| Total Δv (m/s) | 120,764.46 | 91,865.21 |
| Total measured task time | 18 min 57.586 s | 4 h 13 min 22 s |
| Logged rows | 12,169 | 1,520,238 |

The public best checked on December 18 was -10.82479917043413. Both delivered routes improve it under the official evaluator, by 2.046% and 5.284% in collected minimum material, respectively. Neither result was submitted. Both full padded vectors and both active itineraries were independently checked: unique asteroid permutation, bounds, counted stays of at least one day and flight times of at least 0.1 day, and fuel reserve nonnegative on every transfer. The unmodified official evaluator and an independent leg-by-leg calculation agree exactly on both scores.

### Arrival deadline and final mining

Both schedules reach the final asteroid almost exactly on day 1827 and use the full final stay, which the official evaluator credits even though mining extends beyond day 1827. This is important to interpreting the results.

| Measure | ChatGPT | Claude |
|---|---:|---:|
| Final arrival day | 1826.999999476 | 1826.999998999 |
| Final stay (days) | 25.795 | 26.080 |
| Final credited departure day | 1852.795 | 1853.080 |
| Diagnostic score if only harvest by day 1827 counts | -10.186467940 | -10.527434746 |

These diagnostic scores keep the routes fixed and truncate the harvest at day 1827. They are **not** official competition fitness values and cannot be compared fairly against the published leaderboard unless its entries are re-evaluated under the same interpretation. Both routes meet the official evaluator's implemented conditions. We do not change the official evaluator, delivered solution, or optimizer to impose an alternative deadline. The original source also has some weak explicit constraints (e.g. it may score a feasible prefix and omit the last ID from its uniqueness residual); the independent route audit checks the whole active route and full permutation.

## Optimization approaches

Both algorithms separate the choice of asteroid order from the continuous timing problem. Because the objective rewards balanced material collection rather than total harvest, both use material-specific values and fuel costs to guide route construction.

**ChatGPT.** Its time-dependent graph generator screens orbital proximity, fuel cost and flight time in C++ and retains 24.6 million and 50.1 million directed arcs on increasingly large candidate sets. A rolling dynamic program stores the best partial path per asteroid and day, ranking it with prices for the three materials and fuel. Seed 316 and a selected terminal choice initialize the successful branch. A forward/backward beam search replaces a section of the route; paired replacements permit two disjoint sections to compensate for losses from each other. A primal-dual interior-point solver re-optimizes continuous timing, fuel and material totals whenever the discrete route changes. Fixed seed and proposal budgets govern the selected branch. The early graph sweeps, reverse-only and meeting searches informed the final procedure but are not part of the selected driver. [Original retrospective](chatgpt/explanations.md) · [Original approach](chatgpt/evidence/approach.md).

**Claude.** A Numba implementation of the trajectory physics constructs a transfer table of 48 promising next asteroids per candidate and departure date, over 7,809 bodies with sufficient mass. A backward dynamic program estimates future material value using tuned prices; a forward beam search builds feasible routes under fuel and uniqueness constraints. Fixed-order timing is optimized by a fast primal-dual interior-point method, with local material, fuel and time prices derived from its multipliers. Large-neighborhood search destroys and rebuilds short route sections, guides the rebuilding with a backward value function, re-times candidates and accepts changes using simulated annealing. Population search exchanges compatible sections, rebuilds entire heads/middles/tails and mutates promising routes. The historical best originated in the second population, then improved through a start-asteroid scan and final timing/window refinement. [Original retrospective](claude/explanations.md) · [Original README](claude/original-readme.md).

Both algorithms exploit the same decomposition: discrete route construction plus continuous timing/harvest optimization. ChatGPT's fixed-budget selected branch uses single and coordinated paired replacements; Claude's open-ended time-limited population strategy emphasizes exploration, crossover and neighborhood rebuilding.

## Evaluation histories

- ChatGPT: 12,169 official scoring-wrapper calls, 10,576 distinct complete schedules and 8,656 distinct visiting orders. The winning full schedule occurs at evaluations 9,523, 11,270 and 12,169, the latter two being selected-branch replay and final verification. The best logged score is exactly the independently evaluated result.
- Claude: 1,520,238 logged complete-route evaluations, 995,246 distinct visiting orders, 524,992 repeated order records and 56,654 zero-score rows. Most are internal fast-simulator scores after a timing optimization; seven records are marked official checks. The log shows order only, not the continuous arrival/stay schedule. The winning order first appears at evaluation 1,475,879 with rounded score -11.396779. Its full-precision final value was independently verified from the submitted vector. The retrospective documents at least 2,567 overwritten final start-scan rows and other unlogged calls; separate reduced software-test data are not part of the historical search log.

The [convergence figure](../../../../results/03-mining-convergence.png) shows negative best-so-far fitness on the original optimization clocks. At the respective logged observation levels, the first benchmark crossings were evaluation 2,562 at 284.130 s and evaluation 14,534 at 465.324 s. Because the scores are recorded at different evaluation levels, row counts are not a controlled comparison of computational effort. Internal branch construction, transfer pricing and continuous optimizer iterations are not comprehensively logged.

The [route and material accumulation figure](../../../../results/03-mining-route.png) makes the distribution of materials, refuelling and final mining period visible.

## Execution

Run from the repository root. The reference platform is Linux x86-64. On Windows, use Ubuntu in WSL 2 and install Conda within WSL; the Linux commands then apply. Native macOS independent verification can be attempted if Conda can solve the legacy PyKEP build for the architecture. ChatGPT's optimizer requires GCC with OpenMP and POSIX file locking; its environment is Linux-specific, so Linux x86-64 is recommended for complete execution of both models. Native Mac execution was not tested.

### 1. Independently evaluate both original solutions

```sh
conda env create -f challenges/03-mining/environment-verify.yml
conda activate spoc-ai-mining-verify
python tools/verify.py 03-mining
```

### 2. Execute ChatGPT's original program

```sh
conda env create -f challenges/03-mining/environment-chatgpt.yml
conda activate spoc-ai-mining-chatgpt
python tools/optimize.py 03-mining chatgpt --quick
python tools/optimize.py 03-mining chatgpt
```

The wrapper uses the original `solve.py --jobs 6`. Quick mode still creates the first full graph and runs the initial search/single-section replacement; full mode also builds the expanded graph and runs paired replacements. Expect several GB of RAM and at least 3 GB of free work space. Both graphs and reverse caches are generated fresh inside the run folder.

### 3. Execute Claude's original program

```sh
conda env create -f challenges/03-mining/environment-claude.yml
conda activate spoc-ai-mining-claude
python tools/optimize.py 03-mining claude --quick
python tools/optimize.py 03-mining claude
```

The wrapper uses the original `solve.py --nproc 2` and confines cache and output paths to the run folder. Its quick setting uses a minimum asteroid mass of 0.75 and shorter stages. Full mode builds the full transfer table and runs the delivered time-limited initialization, annealing, population search and final refinement. This can take hours; the original recommended 16 GB RAM. Both environment files follow the original recipes; the exact conda solver environments themselves have not been independently created here.

### 4. Check a completed report

Copy and paste the final verification command printed by the optimizer. To retrieve commands for earlier runs:

```sh
python tools/list_runs.py
```

The original program creates its own raw outputs and logs. A separate compact report includes the normalized solution, source hashes and independent verification. Run the verification command from a Conda environment with PyKEP.

## Reproducibility assessment

ChatGPT's original delivery documents a successful full selected-branch replay with previously generated graph caches; the archived log confirms byte-equivalent numeric active schedule and exact score at evaluation 11,270. Its delivered driver can regenerate all graph inputs from official data, using the original selected seed, terminal choice, search settings and effective random seeds. It does not reproduce the entire discovery process (the preceding exploratory parameter sweeps); that is distinct from reproducing the selected complete optimization algorithm. In our independent full execution on Linux x86-64, the original driver rebuilt both graphs and reproduced the winning active route, arrival and stay times, and official fitness **exactly** in 138.652 s. No archived graph or optimized input was supplied. The compact [run report](../../../../results/reproductions/03-mining/main/chatgpt/full-run-report.zip) and [verification](../../../../results/reproductions/03-mining/main/chatgpt/full-verification.json) record the result and all 26 source hashes. This is a successful reproduction of the complete selected optimization algorithm, not a reconstruction of every historical exploratory experiment.

Claude's historical run used two evolving populations and a merge, with multiple development versions. Its delivered fresh-data driver uses one population and a different time-limited stage sequence, so execution measures performance of that delivered algorithm rather than reproducing the complete historical run. The original starting pools, intermediate populations and earlier revisions are absent; several historical commands are described in the retrospective, but asynchronous shared populations and wall-clock stopping prevent a guarantee of exact replay. The delivered program regenerates its own starting pools and table, with no historical optimized files used as search inputs. In our independent quick run, the original reduced-budget pipeline completed in 537.409 s on Linux and produced a feasible route scored -10.86286346586409, slightly better than the archived leaderboard best. The [quick run report](../../../../results/reproductions/03-mining/main/claude/quick-run-report.zip) and [verification](../../../../results/reproductions/03-mining/main/claude/quick-verification.json) are included. Full delivered execution remains to be tested.

No search logic was altered by the refactoring. See the [independent validation record](../../../../results/03-mining-validation.md) for precise timings, dependency versions and the reproduction evidence.

## Large data

Use the original ZIPs directly to regenerate the plots, or extract the two logs to the paths in `data-manifest.json`:

```sh
python tools/plot_mining.py --chatgpt-zip "path/to/chatgpt 03 Mining.zip" --claude-zip "path/to/claude 03 Mining.zip"
```

Alternatively use `python tools/prepare_mining_data.py` with the same two ZIP arguments, then `python tools/plot_mining.py`. The inputs are SHA-256 checked. The public repository only includes the small derived statistics and figures; the original logs remain outside Git.

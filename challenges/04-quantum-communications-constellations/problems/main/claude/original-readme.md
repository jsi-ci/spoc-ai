# SpOC 2 Quantum Communications Constellations: approach and results

## Result

**Official score: −6533.463**, computed by ESA's unmodified `combine_scores`. The set has 100 designs and all satisfy both constraints (tightest values −135 km for rovers, −134 km for satellites; negative means satisfied).

| Rank | Entry | Score |
|---|---|---|
| **1 (estimated)** | **This work, not submitted** | **−6533.463** |
| 2 | anonymous3651 (current leader) | −6466.645 |
| 3 | anonymous4672 | −6451.437 |
| 4 | anonymous8662 | −6444.772 |
| 5 | anonymous2905 | −6382.697 |
| 6 | anonymous2725 | −6315.333 |

The leaderboard was read on 19 Dec 2026 at the start and again after the run, with no change. The margin over the current leader is 66.8 points (1.0 %). The rank is an estimate, because nothing was submitted.

## Why the problem can be searched efficiently

1. **J1 separates.** A path cost is a sum of logs, so shortest paths become products of d²/η. J1 is an average over the four rovers, so the best compatible four can be found exactly for any pair of constellations.
2. **The two constellations nearly decouple.** Most paths use one relay, so J1 ≈ Σ min(table₁, table₂). One candidate constellation can be scored against about 140 stored partners for roughly twice the cost of scoring it against one.
3. **η saturates.** For J2 above about 0.16–0.2, the good designs found use η = 1000 for both constellations. The task is then to find the best geometry for each total number of satellites.
4. **Good designs are resonant.** The network is sampled only once a year. Good constellations drift relative to their planes by almost the angle the planet turns between samples (51.75° per year), so the rovers see nearly the same sky every time. Sampling new designs near this condition was the largest single gain.

## Algorithm

- **Evaluator** (`kernel.c`, called from Python): the same SGP4 model, visibility rules and shortest paths as the official code. It agrees with the official J1 to 2·10⁻⁸ on the final set. Visibility limits carry a small safety margin, so it can slightly overestimate J1 but not underestimate it (beyond rounding, about 2·10⁻⁸). An exact evaluation takes about 30–250 µs on one core; the official code took about 0.4 s on its small built-in example.
- **Moves** act on orbital phase rate, node drift, altitude and phase, not on raw elements. For example, one move changes altitude while keeping the yearly pattern.
- **Phase 1, islands:** 38 short independent searches, each merged into a shared archive with one bin per satellite count.
- **Phase 2, master archive:** crossover of constellations between designs, then joint simulated annealing with the exact objective.
- **Phase 3, low budget (J2 < 0.18):** annealing at 60 budget levels with η₁ and η₂ free.
- **Phase 4, selection:** re-score with all 100 rovers, refine the η split on a fine budget grid, then choose the best 100 designs by exact dynamic programming on the hypervolume.

## How to run

```
conda env create -f environment.yml && conda activate spoc2-qcc
python setup_official.py                                   # fetches ESA's code and data from GitHub, checks checksums
python validate.py                                         # kernel vs official code, and the official score of solutions.csv
python optimize.py --out run --minutes 70 --seed 2026      # 2 worker processes
python official_eval.py run/solutions.npy run/official_log.csv $(cat run/t0.txt) final
python merge_logs.py run                                   # builds run/evaluation_log.csv
```

The workers stop on wall-clock time and exchange archives, so a repeat run will not be bit-identical. A 2-minute run in a clean folder scored −6474.50 officially.

`solutions.csv` and `solutions.json` (challenge submission format) hold the final designs. **Keep every digit:** ten years of propagation amplify rounding in the semi-major axis.

## Logs

- `logs/evaluation_log.csv`: 147,688 rows. Every design accepted into a search archive, plus the 100 final official evaluations, with elapsed time, full parameters, J1, J2 and running set score. The running score ignores the 100-design limit, so it ends slightly better than the final score.
- `logs/official_evaluation_log.csv`: the 100 final evaluations with the official code, including constraints.
- `logs/evaluation_batches.csv`: counts per batch for everything evaluated by the two search workers.

**The log does not list every evaluated solution.** The production run made about 66 million exact evaluations and 3 billion approximate pair screenings, which would be many gigabytes of CSV. Rejected candidates appear only as batch counts. Evaluations in the final selection step and in the exploratory runs are not counted.

A smaller limit: for about 12 % of the search rows the rover columns are blank. The search stored parameters with 10 significant digits and sometimes kept a non-optimal rover choice, so recomputing those rows does not reproduce the logged J1. The packaged code now logs full precision. The final 100 designs are unaffected.

## Wall-clock time

Measured from timestamps, 2026-12-19 17:38:56 to 20:22:31 UTC, on 2 CPU cores.

| Phase | h:mm:ss |
|---|---|
| Research (official materials, leaderboard) | 0:02:46 |
| Implementation and analysis | 0:31:17 |
| Optimization, exploratory runs | 0:42:00 |
| Optimization, production run including official scoring | 1:13:59 |
| Verification, logs and packaging | 0:13:32 |
| **Total** | **2:43:35** |

The exploratory figure is the sum of the timers printed by those runs, and implementation is the remainder of that period. The production run started from scratch and used no exploratory designs, but its settings were tuned on them.

## Access and sources

- The sandbox shell could not reach `api.optimize.esa.int`. The evaluation code was read through a web-reading tool and is byte-identical to the copy in ESA's GitHub repository, which was used for all runs.
- The evaluator ran under Python 3.9 with the real pykep 2.6.4, sgp4 2.25 and pygmo 2.19.7.
- No existing solutions, competitor code or published solution descriptions for this challenge were consulted, and nothing was submitted.
- Moving every satellite by random errors of about 1 m changes the score by 4·10⁻⁶; errors of about 100 m change it by 5 points, because good designs sit close to visibility limits.

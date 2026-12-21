# Keplerian Tomato Traveling Salesperson (ESA SpOC 4): solutions and code

Leaderboards read on 21 December 2026, about 08:00 UTC. Nothing was submitted, and no existing solutions, competitor code or solution write-ups were consulted.

| Problem | This work (days) | Current leader (days) | Difference | Estimated rank |
|---|---|---|---|---|
| Small | **111.756015** | 101.209 | +10.547 | 6 of 17, tied with four entries at 111.756 |
| Medium | **144.705559** | 146.402 | -1.696 | **1 of 16** |
| Large | **238.095718** | 272.712 | -34.616 | **1 of 12** |
| Combined (points) | **32.1 to 36.1** | 32.556, would fall to 29.444 | | **1** |

The combined range depends on how the Small tie is broken. The points are my inference: 10 to 1 points for ranks 1 to 10, weighted 1, 4/3 and 16/9. This reproduces all ten published combined scores exactly, but ESA does not publish the formula on the pages I read.

## Important: the evaluator accepts some impossible transfers

The official evaluator takes the lowest ΔV among everything pykep's Lambert solver returns. In narrow spots that solver returns a multi-revolution solution that never converged, and the evaluator accepts it. `evidence/false_transfer_demo.py` shows one: official ΔV 68 m/s, but flying it misses the tomato by about 29,600 km; the best real transfer at those times needs 337 m/s.

**These solutions use none of these.** `verify.py` integrates every leg numerically and checks that it reaches its target (worst miss: 2 mm or less).

On Small my search was exhaustive at the table resolution, and 111.756 days is the best it found with real transfers. Four leaderboard entries show that same score. Five are lower (101.2 to 110.9). They may use false transfers, but I have not seen them and cannot confirm it.

## Contents

- `small/`, `medium/`, `large/`: each has `approach.md`, `solution.json` (decision vector and checks), `submission.json` (official submission format, not submitted) and `evaluations.csv`
- `src/`: all optimisation code (Python, compiled with numba)
- `run_small.sh`, `run_medium.sh`, `run_large.sh`: the full pipelines
- `verify.py`: official score plus the independent flight check
- `official/`: ESA's evaluators and instances, unmodified (instances from github.com/ESA/spoc4, GPL-3.0)

## Running it

```
conda env create -f environment.yml && conda activate kttsp
python verify.py          # seconds
sh run_small.sh           # about 12 minutes on 2 cores
sh run_medium.sh          # about 1.5 hours
sh run_large.sh           # about 4 hours, 8 GB RAM
```

pykep must be 2.x; it is on conda-forge, not PyPI. Small is deterministic. Medium and Large are randomised and time-limited, so a rerun gives a similar tour, not the identical one. The Large solution was found by running these programs in this order with some restarts and fixes in between, so `run_large.sh` is a cleaned-up version of that session. I tested its programs from a clean copy with ready-made tables and shortened time limits (Large reached 249.07, Medium 146.50), but did not run the full script from start to finish. `run_small.sh` was run from start to finish in a clean copy and reproduced 111.756015.

## What the CSV logs contain

One row per complete tour that was scheduled exactly and scored with the official evaluator: evaluation number, seconds since that problem's optimization began, method, score, feasibility, order, exception legs, and all departure times and flight times.

What they do not contain:

- **Partial and approximate evaluations.** The searches compare billions of candidate moves on lookup tables. These are not full solutions and are only counted (`surrogate_evaluations_in_run`, approximate for the beam searches).
- **Early test runs.** Small prototypes on preliminary tables (including those that led to the flight-time correction), and the first eight Medium annealing runs (table scores 168-220 days, none could be scheduled exactly). I deleted that Medium log before restarting, so those rows are lost.

Rows marked `not_schedulable` are tours for which the exact scheduler found no valid timing.

## Measured time (wall clock)

| Phase | Measured |
|---|---|
| Total, from start until all deliverables were ready | **8h 20m 35s** |
| Research (problem pages, leaderboards, evaluator, environment setup) | 0h 05m 40s |
| Optimization (optimizers or lookup-table builds running) | 6h 39m 31s |
| Implementation, analysis, testing and writing while no optimizer was running | 1h 35m 24s |

The total comes from recorded start and end times. The split comes from log and file timestamps, so it is slightly less exact. Much of the code was written while optimizers were running, and that time counts as optimization. Further investigation of the evaluator falls in the last two rows; I did not time it separately. Machine: 2 CPU cores, 15 GB RAM, no GPU.

| Milestone | After start |
|---|---|
| Medium ahead of the leader (144.706) | 2h 16m |
| Large ahead of the leader (263.206) | 4h 02m |
| Small corrected to 111.756 | 7h 21m |
| Last optimizer stopped | 7h 50m |

## What was not accessible

- ESA's data host was blocked from the workspace shell. The instances came from ESA's official GitHub repository instead, and I did not compare them with the copies on the data host. The evaluators and submission helper were read from the official pages.
- The evaluator also refers to example solutions on the server. I left them alone because you asked me not to consult existing solutions.
- The utility file in ESA's GitHub repository rejects the current instance files (it expects a 6-field header; the files have 8), so I used the evaluators linked on the problem pages.

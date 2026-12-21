# Luna Tomato Advertising (ESA SpOC 4, "tie-breaker"): optimizer and results

## Result

| | |
|---|---|
| **Official score** | **28 spacecraft** (feasible) |
| Mean-squared error | 0.0498155 (limit 0.05), i.e. 135 of 2,710 samples wrong, the most allowed |
| Top score on the public leaderboard | 28 (one entry, 6 Oct 2026) |
| **Estimated rank** | **Tied for 1st on score; probably listed 2nd**, because equal scores appear to be ordered by submission date |
| Submitted? | No |

Public leaderboard, read on 21 Dec 2026 at the start and again near the end (top 10, unchanged):

| Listed | Score | Submitted |
|---|---|---|
| 1 | 28 | 6 Oct 2026 |
| 2, 3, 4 | 29 | 5 Jun, 7 Jun, 23 Oct 2026 |
| 5 | 32 | 8 Oct 2026 |
| 6 | 34 | 20 Apr 2026 |
| 7 | 35 | 27 Jun 2026 |
| 8 | 36 | 30 Jun 2026 |
| 9 | 37 | 14 Sep 2026 |
| 10 | 42 | 10 Jun 2026 |

The goal of sole first place was **not** reached: that needs 27. See "Why not 27?".

## How it works

1. **Turn it into a coverage problem.** On the evaluator's time grid each spacecraft is a set of 10-sample boxes, and
   its signal only changes when a box edge crosses a sample. So all distinct (orbit, phase) choices can be listed:
   about 12.3 million "columns". A fleet is feasible if at most 135 samples are wrong.
2. **Linear relaxation.** For a fixed fleet size, column generation (HiGHS) gives a bound and a price for every
   sample. Columns priced far from useful are dropped, leaving about 12,000 at 28 spacecraft.
3. **Parallel tempering.** Eight replicas at different temperatures. Each move takes one spacecraft out and redraws it
   from the whole pool with Boltzmann weights (slice sampling); the gain of every column is updated incrementally.
   Cold replicas are regularly quenched, and each run is then polished with a wider pool.
4. **Shrink the fleet.** Start at 32 spacecraft and remove one whenever a feasible fleet is found.
   The delivered run took 41 s to reach 32, 74 s to reach 29 and 1,321 s to reach 28 (2 CPU cores, shared with other jobs).

## Why not 27?

- **Exact search.** A branch-and-cut-and-price search over all columns (`lower_bound/`) finished with no 27-spacecraft fleet
  within the official threshold. It was checked against the HiGHS integer solver on small instances.
- **What that proof does not cover.** It charges each spacecraft for its own false "on" samples, so it does not rule
  out fleets in which several spacecraft share the same false samples. It also ignores phases placed on
  the evaluator's 1e-6-wide box edges.
- **Heuristic search.** The search does count sharing correctly. Its best 27-spacecraft fleet has 163 wrong samples, far from 135.

So 28 is very likely optimal, but this is not a complete proof.

## Running it

```
pip install -r requirements.txt
python luna_opt.py --official official --out results --time 2700 --workers 2 --seed 1 --k-min 28
python verify.py                         # rescore best_solution.json with ESA's evaluator
sh lower_bound/run.sh official 27 135.5  # optional exact search (needs gcc/g++, about 10 min)
```

The search is random and time-limited, so timings vary and 28 may need a longer run or another seed.

## Files

| File | Content |
|---|---|
| `luna_opt.py` | The optimizer (Python + Numba) |
| `best_solution.json`, `best_x.npy` | Best solution: orbit/phase list and the 4,674-value decision vector |
| `evaluations.csv` | Every logged evaluation from all runs, in time order (delivered separately, outside the zip) |
| `final_run.log`, `final_run_evaluations.csv` | Console log and evaluations of the final from-scratch run |
| `verify.py` | Independent check |
| `lower_bound/` | Exact search for 27 and its log |
| `prototype_cpp/` | Research prototypes behind the exploration rows; kept for reference, need AVX-512 |
| `official/` | ESA's evaluator and data, unmodified (GPL-3.0, github.com/esa/SpOC4) |

## About the evaluation log

- `evaluations.csv` has 54,705 rows. Each is one complete fleet, scored with ESA's `fitness`.
- `elapsed_s` counts from the start of the first optimization run, 4.1 min after the task began.
- Exploration rows were scored during the search by an equivalent fast evaluator (`internal_mismatches`) and rescored with
  the official code afterwards. They differ on 1121 rows, where a phase sits on a box edge; there `official_mse` and `official_score` are the ones to use.
- Not logged: the single-spacecraft trial moves inside the search (about 100,000 per second), a few short benchmark and
  package tests, and the last few unwritten rows of prototype runs that were stopped early.

## Time

Measured wall-clock, from start of task to finished deliverables: **156.5 min**.

| Activity | Minutes |
|---|---|
| Research | 2.3 |
| Implementation | 32.4 |
| Optimization | 92.2 |
| Verification and packaging | 29.6 |

Periods in order:

| Activity | What | Minutes |
|---|---|---|
| Research | Official page, evaluator, data, leaderboard | 2.3 |
| Implementation | Setup and first search program | 1.8 |
| Optimization | Prototype search and tuning, up to the first 28 | 34.9 |
| Optimization | Search for 27, bounds, first exact search | 35.2 |
| Implementation | Python version, tests of the exact search | 19.4 |
| Implementation | First Python run, fix and speed-up | 11.1 |
| Optimization | Final from-scratch Python run | 22.0 |
| Verification and packaging | Exact search at the official threshold, rescoring, documentation | 29.6 |

Coding, tuning and search overlapped, so the split follows recorded timestamps, with each period assigned to its main activity.

## Method notes

- The evaluator and data came from ESA's GitHub repository and match the files on the challenge site (SHA-256).
- No existing solutions or write-ups for this challenge were consulted, and nothing was submitted.

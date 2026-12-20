# Trappist Tour (ESA SpOC) – optimisation approach and result

**Score −5,907,097.769** (100 solutions, official evaluator and `combine_scores`, run locally).
The public leaderboard's best is −5,870,436.818 (read 19 Dec 2026), so this would rank **1st of 21**, ahead by 36,661 points (0.62 %).
Nothing was submitted, so the rank is an estimate.

| Leaderboard | Score | This result is better by |
|---|---|---|
| **This result** | **−5,907,097.769** | |
| 1 anonymous7790 | −5,870,436.818 | 36,661 |
| 2 anonymous3651 | −5,731,151.887 | 175,946 |
| 3 anonymous2905 | −5,601,395.897 | 305,702 |

All 20 entries are in `leaderboard.csv`.

## Approach

1. **Physics first.** The 10 AU cruise takes about 1,498 days with no launch ΔV, and each extra m/s saves 0.09–0.12 days.
   That fixes the exchange rate between ΔV and time, so the task reduces to finding the shortest, cheapest seven-planet tour for every arrival date.
2. **Fast kernel** (`kernel.py`). A numba copy of the evaluator: 4.5 µs per tour against 117 µs. It was checked on 20,001 vectors with no feasibility mismatches and a median ΔV error of 2·10⁻⁷ m/s.
3. **Beam search** (`search.py`, `beam.py`). For 3-day arrival windows it extends tours planet by planet. Candidate legs are multi-revolution Lambert arcs whose departure velocity the fly-by can nearly deliver; each is then refined with one deep-space burn. Every partial tour kept is re-optimised as a whole, and ranking includes a value for low orbital energy.
4. **Optimiser for complete tours** (`lm.py`, `polish.py`). Levenberg–Marquardt with exact burn norms and a curvature estimate, followed by SQP in which near-zero burns become equality constraints. Standard quasi-Newton stalls at burns that are exactly zero.
5. **Evolution** (`mbh.py`, `cross.py`). Basin hopping (move burns, shift an encounter by a planet period, swap planets) and crossover (first part of one tour, remainder of another).
6. **Hypervolume step** (`refine.py`, `common.py`). Each front point is optimised for its own hypervolume contribution; the best 100 points are chosen exactly by dynamic programming.

**What made the difference.** All 100 tours open b → c, and most combine that with a burn near the star right after the first fly-by (median 588 m/s; above 300 m/s in 81 tours).
Allowing large burns there was the biggest single gain: it raised the score from 5.884 M to 5.900 M.

## Progress (archive score against time since the optimisation run began)

| Elapsed | Archive score | Milestone |
|---|---|---|
| 5 min 53 s | 5.73 M | passes 2nd place |
| 16 min 25 s | 5.87 M | passes 1st place (evaluation 10,601) |
| 1 h | 5,884,238 | unrestricted beam sweep refined |
| 2 h | 5,902,485 | b → c sweep with large burns |
| 3 h 45 min | 5,907,283 | all archived points; best 100 give 5,907,098 |

The last hour added 1313 points, so this search had nearly levelled off. That is not proof of optimality.

## Measured wall-clock time

| Phase | Time |
|---|---|
| Research (page, rules, evaluator, environment) | 0 h 06 min 38 s |
| Implementation before the first production run | 0 h 10 min 54 s |
| Optimisation run | 3 h 45 min 52 s |
| Final checks and packaging | 0 h 07 min 19 s |
| **Total** | **4 h 10 min 45 s** |

Hardware: 2 CPU cores, no GPU. The phases are consecutive timestamps (`phases.csv`). The optimisation phase also contains the development of the improved beam, polisher and evolution stages, done while sweeps ran; 20 minutes of it (elapsed 2,976–4,184 s) were tuning tests with no logged evaluations.

## Evaluation log

`evaluation_log.csv` has 151,920 rows: evaluation number, elapsed seconds, stage, both objectives, constraints, single-solution score, running archive score and the full 34-number decision vector. 492 randomly chosen rows were re-run and all matched exactly.

**What is not in it:** the log covers every solution passed to the *official evaluator*. The fast kernel also made a very large number of internal evaluations (partial tours, optimiser steps, rejected trial moves, tuning tests). Those were neither logged nor counted.

## Running it

```
micromamba create -f environment.yml && micromamba activate trappist
python verify.py          # re-scores results/submission.json with the official code only
python run.py --smoke     # functional test, about 3 minutes
python run.py             # full pipeline, estimated 2-3 h on 2 cores
```

pykep must be 2.6 from conda-forge; version 3 on PyPI has a different interface.
`run.py` is a cleaned-up version of the stages used here. It passed the smoke test, but the full pipeline has not been re-run from scratch, so expect a similar score rather than an identical one.

`results/submission.json` is in the site's submission format. `results/front.csv` lists the 100 tours.

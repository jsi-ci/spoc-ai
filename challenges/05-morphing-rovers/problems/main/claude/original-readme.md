# Morphing Rovers (ESA SpOC 2): solution report

**Official score: 1.255735** (lower is better), from ESA's unmodified evaluator. All 30 samples are reached and all 19,133 parameters are in bounds.
The current public leader has 1.856, so this would rank **1st of 20**, with a score 32% lower. Nothing was submitted to the website.

## Comparison with the public leaderboard (read 20 December 2026)

| Rank | Entry | Score |
|---|---|---|
| **1 (estimated)** | **This solution** | **1.2557** |
| 1 now | anonymous2905 | 1.856 |
| 2 now | anonymous2725 | 1.939 |
| 3 now | anonymous3651 | 1.943 |
| 4 now | anonymous8662 | 2.021 |
| 5 now | anonymous4389 | 2.035 |

The board has 19 entries. ESA's example chromosome scored 7.984 in my setup, the same value as two leaderboard entries, which suggests the local setup matches the server.
The score was identical with PyTorch 2.0.1 / NumPy 1.24.4 and PyTorch 2.5.1 / NumPy 1.26.4.

## Approach

1. **Fast simulator.** A C++ copy of the evaluator, checked against ESA's code. It runs a full 30-mission evaluation in about 20-40 ms instead of 6-14 s.
2. **Masks and routes designed together.** A shortest-path planner over terrain, active mask and morph cooldown alternates with gradient descent on the masks. The cooldown is decisive: ignoring it predicts 1.12, but following those routes in the real dynamics gave 1.91.
3. **An accurate expert.** Dynamic programming in the exact discrete-time dynamics, on a 2 px grid in a tube around each route, gives the remaining time from any position, mask and cooldown. Looking one step ahead on it gives a controller that scores about 1.25-1.26.
4. **Teaching the network.** The network drives, the expert labels every state it visits (DAgger), and the loss is the expert's time lost per decision. A SOAP-style optimiser, replay of stored sequences and weight averaging did most of the work.
5. **Polish.** A mutation search on the true score, with annealing. ESA's evaluator then picked the winner among 40 finalists.

The convolution filters are hand-designed and fixed (slopes and curvatures). The masks and all other weights are optimised.

### How the score fell (official evaluator unless marked)

| Stage | Score |
|---|---|
| Single mask, imitation only (fast simulator) | 1.830 |
| Four masks, look-ahead expert (fast simulator) | 1.624 |
| SOAP optimiser and replay | 1.316 |
| Tube dynamic programming expert | 1.267 |
| Second training cycle with weight averaging | 1.260 |
| Polish and official selection | **1.2557** |

### What did not work

- Gradients through the full rollout: correct over short horizons, but the closed loop is chaotic and they explode.
- Deeper beam search as the teacher: a better expert, but training on it diverged.
- Edits aimed at one mission: they helped that mission and cost more elsewhere.

**Room left:** beam search with these masks finds routes worth about 1.236, so most of the remaining gap is in the controller. That figure is the best found, not a proven limit.

## Time (measured)

| Phase | Wall-clock time |
|---|---|
| Research (challenge page, evaluator, data, environment) | 0 h 05 min 09 s |
| Optimisation (logged runs active) | 4 h 26 min 25 s |
| Implementation, testing and diagnostics between runs | 1 h 29 min 08 s |
| Packaging, final verification and pipeline test | 0 h 20 min 40 s |
| **Total, start to deliverables ready** | **6 h 21 min 23 s** |

Optimisation is the time during which at least one logged run was active, including runs that diverged. Some code was written while runs were active. Hardware: 2 CPU cores, no GPU.

## Evaluation log

`evaluation_log.csv` has 387,303 rows: evaluation number, seconds since the optimisation started, run, type, score, samples reached, parameter hash, representation and checkpoint.

- **Representation** is a hash plus how the vector was made (iteration or mutation). Writing 19,133 numbers per row was not practical. Full vectors exist only for the stage winners in `checkpoints/`.
- **Scores are comparable only within an evaluation type.** `OFFICIAL` is ESA's code, and `clean` is the fast simulator on all 30 missions. `surrogate` rows are planner estimates, `single-scenario` rows score one mission, `train-rollout` and `expert-mix` rows include noise, a subset of missions or expert help, and `aborted early` rows are partial.
- **Not in the log:** a few hundred diagnostic runs (gradient checks, expert and beam tests, short label tests), an initial mask search of about 35 restarts that I discarded and restarted with logging, and up to a few minutes of rows from training runs I stopped early.

## Running it

```
pip install -r requirements.txt            # Python 3.11
./get_data.sh                              # ESA's evaluator and maps, from ESA's GitHub
python src/verify.py best_chromosome.npy   # official score, about 10 s
QUICK=1 ./reproduce.sh                     # whole pipeline, shortened: took 19 min and scored 1.542
./reproduce.sh                             # full pipeline, about 3.5 h on 2 cores
```

Training stages are time-limited and multi-threaded, so a full rerun should land near this score, not exactly on it. I tested the quick run from an empty folder, not a second full run.
`experiments/` holds diagnostic scripts as used; they expect my working folder and are not part of the pipeline.

## Access notes

- The shell could not reach `optimize.esa.int`, so the page, evaluator and coordinates were read through a web-rendering tool.
- The maps came from ESA's official repository (github.com/esa/SpOC2). Its evaluator is identical to the website's, its coordinates match, and the map sizes agree with the website's listing. I could not compare the map files byte for byte.
- The evaluator fails with NumPy 2, hence the pinned versions.
- No competitor solutions, implementations or write-ups were consulted.

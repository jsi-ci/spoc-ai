# Retrospective report on ESA’s Wormhole Transportation Network experiment

Experiment of 18 December 2026 · [explanations.md](sandbox:/workspace/scratch/3aacfb706e35/explanations.md)

**Recorded result.** ESA’s local Python evaluator returned **273.2498964815022** for a feasible fleet. The [public problem leaderboard](https://optimize.esa.int/challenge/spoc-2-wormhole-transportation-network/p/wormhole-transportation-network) displayed 273.335 as its lowest score on the experiment date. The difference of 0.085104 implies an **estimated first place** against that snapshot. No entry was submitted. The experiment established neither an official placing nor global optimality.

**Evidence and scope.** This report uses the original conversation, source listings, directory listings, execution outputs and packaging checks. The original files were unavailable in the retrospective workspace, so file references identify evidence recorded during the experiment. No optimization, fitness evaluation or algorithm modification was performed for this report. Statements below describe the recorded evidence unless marked as interpretation or uncertainty.

## 1. Chronology of the experiment

Several searches ran concurrently. The sequence below follows the main methodological changes. A *pair cost* concerns only ships 0 and 11. A *fleet score* requires all 12 ships and a call to ESA’s evaluator.

| Stage | Recorded approach and outcome |
|---|---|
| Problem inspection | The experiment began with a review of ESA’s specification, evaluator, database and encoding. The network had 10,000 nodes and 1,998,600 directed edges. The initial delays of ships 0 and 11 differed by about 1.899371 against an allowed spread of 1. The original account reports that the example chromosome was left unread and no competitor solutions were consulted. |
| Exploratory search | Edge statistics, scalarized time–variance costs, non-backtracking path estimates and sparse assignment models were investigated. Early flow relaxations admitted fractional routes and disconnected cycles. The output `dual/lg` included a relaxed objective of 263.103093 and one unit of modeled repeat use. |
| Stronger flow models | Short-cycle cuts and pricing of omitted edges produced 267.867385 in `dual/b.log`. Adding connectivity cuts requiring flow to reach the destination produced 272.608580 in `dual/s.log` and the later reduction runs. These are model objectives, not feasible fleet scores. |
| Integer route search | LP rounding, mixed-integer models, CP-SAT circuit constraints and custom depth-first branching were tried on reduced graphs. In `br60.log`, the joint search improved its pair cost from 273.383332 to 273.311362 and then 273.249896. |
| First complete fleets | The first recorded fleet scored 273.311362. A separate refinement held ship 11 fixed and changed ship 0. The resulting `alternative/lock1.json` supplied the pair for fleet evaluation 2, which scored 273.2498964815022. The joint search subsequently found that same pair independently. |
| Further trials and verification | Wider edge sets, partial fixing and additional candidate fleets yielded no lower documented feasible score. The original ten fleet checks were replayed. A clean installation verified the saved vector, and a fresh default search reproduced it. |

## 2. Final algorithm

### Initialization and objective

`optimize.py` starts from the ESA database. It can reuse previously computed edge prices. The default search does not read the saved best vector. There is no initial population, crossover or mutation.

`network.py` and `reduce.py` cast edge data and delays to float32 to match ESA’s inputs, then promote them for optimization. They multiply means and delays by 1,000 and variances by 10,000. The pair model minimizes the larger accumulated variance cost of ships 0 and 11. With scaled edge means, the sum for ship 0 minus the sum for ship 11 must reach 899.3711471557617. The branching model adds 0.0006 scaled units of margin.

ESA increases the cost of later departures from a visited node according to visit time. The search imposes a stricter rule of at most one departure per physical node across the fleet. All ships can end at node 105. This removes revisit penalties while excluding some routes ESA permits.

### Network reduction and integer search

1. **Generate candidate edges.** `reduce.py` uses seven-step forward and backward estimates with scaled variance minus 0.61 times signed mean. Its initial combined-cost threshold is 0.22, with separate allowances near origins and the destination.
2. **Solve and strengthen the flow models.** HiGHS solves continuous flow relaxations. The first stage cuts directed cycles of length up to 14. The second starts from walks priced below 0.45 and uses minimum cuts to require an exit from any visited set that excludes the destination. Both stages price omitted edges and add improving columns. Each stage allows 100 iterations and raises an error if pricing fails to converge.
3. **Restrict and connect the pair.** `search.py` retains edges whose minimum reduced-cost walk price is below 0.06. `pathlp.py` closes each route with a virtual edge from node 105 to an allowed origin. The 501-edge limit includes that virtual edge, leaving 500 actual jumps. The root relaxation allows up to 50 rounds of cut generation, including component checks and Gomory–Hu tree cuts. The recorded root objective was 272.608763.
4. **Branch and prune.** For a fractional edge value `x`, let `d` be `min(x, 1−x)` rounded to six decimals and `c` the number of fractional edges with that same `d`. The priority is `c^0.4 × d^0.65 × U`, with `U` uniform from 0.85 to 1.15 and NumPy seed 109. The search fixes the highest-priority edge to the nearer integer first, choosing zero at a tie, then tries the opposite choice. It reuses the LP basis and cuts off disconnected components. It prunes at a relaxed objective greater than or equal to the current threshold minus `1e−7`. The initial threshold of 273.8 is a search setting. Each connected improving pair lowers it.
5. **Stop.** Search ends when the remaining branches are exhausted or the solve budget is reached. The original 0.06-price run allowed 25,000 branch LP solves. The released default allows 18,000. Both stopped at counter 15,064, including re-solves after cuts. The reproduced run reported eight unresolved HiGHS branches, which it skipped. Improving pairs appeared at counters 1,567, 3,566 and 12,857.

### Completing and scoring the fleet

`fill.py` reserves the pair’s departure nodes and routes the remaining ships in order `10, 1, 2, 9, 3, 4, 5, 6, 7, 8`. If the pair arrives at scaled times `t0` and `t11`, the target interval for the others is `[t11 − 1000 + 3, t0 + 1000 − 3]`.

For ships sufficiently far inside the interval, the code tries a minimum-variance path using multi-source Dijkstra and checks a worst-case time allowance. Otherwise, a dynamic program retains one label per node and jump count, with a bit set of visited nodes. It favors scaled variance minus 0.68 times signed mean and normally retains edges below 2.65, with endpoint exceptions. It stops at 500 jumps, exhaustion of labels, a feasible cost below 266, or more than 25 steps beyond the stored incumbent path length.

The packaged search completes its improving pairs after branching returns. It has no separate local-search pass or documented backtracking over earlier ship assignments. `evaluate.py` pads each route to 500 integers and calls `udp.fitness`. It saves the lowest score satisfying both equalities and the arrival inequality.

The recorded best output was `[273.2498964815022, 0, 0, −0.000019073486328125]`. The arrival spread was 0.9999809265136719. Ship 0 determined the score with 346 jumps. The recorded fleet made 1,286 jumps from 1,286 distinct departure nodes.

## 3. Difficulties and observable responses

| Difficulty | Recorded response |
|---|---|
| Cheap cycles could improve a relaxation without transporting a ship to node 105. | The work progressed from non-backtracking estimates and cycle cuts to rooted connectivity cuts and explicit traversal of each integer route. |
| Independent routes could share costly departure nodes. | The pair model imposed joint node capacities. Fleet completion blocked nodes used by earlier ships. |
| Aggressive edge filtering could remove useful routes. | The search varied thresholds, priced omitted columns and used shortest walks under LP prices to select the final search graph. |
| Numerical status and a narrow arrival margin complicated validation. | An intermediate reproduction stopped with `RuntimeError: Unknown` in `repeat.log`. The released code counts and skips unknown statuses. It also uses a small time margin and checks complete vectors with ESA’s code. |

**Interpretation.** The extreme delays justified concentrating computation on two ships. In the recorded best fleet, ship 11 cost about 273.0871 and the most expensive remaining ship cost about 213.9316. This supports the decomposition for this result. It does not establish that the same decomposition is optimal for every feasible fleet.

## 4. Approaches omitted from the final search

| Approach | Recorded evidence |
|---|---|
| Projection-only edge filtering | `p45.log` and `p115.log` reported relaxed objectives of 274.755205 and 272.625749 at thresholds 0.45 and 1.15. The final procedure uses iterative pricing before its last heuristic cutoff. |
| Assignment and LP diving | Assignment scripts explored cycle covers. No isolated final fleet score can be attributed to assignment alone. `div2.log` recorded a rounded pair costing 275.711568, subsequently confirmed as fleet evaluation 3. |
| Alternative mixed-integer and circuit searches | The pair from `alternative/sol06.json` yielded 275.238614 at fleet evaluation 9. `cp80.log` recorded CP-SAT pair costs of 273.428803 and 273.383332. These solvers are absent from the released default path. |
| Fixed-route and partially fixed searches | Fixing ship 11 contributed the first best fleet. `alternative/refine.py` was reported to reproduce the improvement in 333 search nodes. Later partial-fixing runs and wider searches, including `br85.log` and `br105.log`, recorded no further improvement within their budgets. |

**Uncertainty.** Trials differed in edge sets, pruning thresholds, seeds and budgets. These observations cannot establish a controlled performance ranking. Some candidate filenames were reused. An intermediate report of 273.99104 for `s59.json` differs from the later full-fleet score of 273.507015 under tag `s59`. The retained evidence does not establish that the underlying routes were identical.

## 5. File inventory and reproduction requirements

The original `package.py` output records 13 members under `wormhole/` in `wormhole_optimizer.zip`. The table groups related files. The archive is the distribution container.

| Archive members | Purpose and necessity |
|---|---|
| `README.md`, `approach.md` | Instructions and original method summary. Documentation only. |
| `requirements.txt` | Pinned dependencies for reconstructing the tested software environment. |
| `prepare.py`, `optimize.py`, `evaluate.py` | Input retrieval and integrity checks, command-line orchestration, scoring and recording. Used by the packaged verification, replay and search modes. |
| `network.py`, `reduce.py`, `pathlp.py`, `search.py`, `fill.py` | Data preparation, edge pricing, restricted flow model, branching and fleet completion. Required for a fresh default search. Cached price tables can replace the reduction step. |
| `best.json` | The 6,000-integer vector required to verify the saved result directly. |
| `evaluations.csv` | Merged record required to replay the historical checks. Neither saved output is needed to generate a new solution. |

The separate saved copies were named `best(3).json`, `approach(4).md` and `evaluations(4).csv`. The package retrieves ESA’s `official.py` and `data/spoc2/wormholes/database.npz` separately and checks their SHA-256 digests. Both inputs are required. The recorded SHA-256 of the best JSON was `836f8b8bc0a985e60126bee0de3f72d8e6f0a1a6ff8e593b5556d116c628fc70`.

**Other recorded working files.** These groups describe the recoverable intermediate artifacts. A complete inventory of transient files, overwritten versions and installed package contents is unavailable.

| Files or groups | Purpose |
|---|---|
| `esa.html`, `main.js`, `event.html`, `helper.py`, `stats_net.py` | Website, rules, file-format and network inspection. |
| `dual/` and its `live_*`, `cuts_*`, `filter_*`, `strong_*` and `strongfilter_*` NumPy archives | Prototype relaxations, cuts, prices, flow values and reduction checks. The two `strongfilter_*.npz` files support optional cache reuse. |
| `alternative/`, `dive.py`, `narrow.py`, `branches.py`, `circuit.py`, `improve.py`, `check.py` and trial logs | Experimental solvers, graph restrictions, refinements and diagnostics. `lp0.45.npz`, `lp1.15.npz`, `n0.35.npz` and `n1.0.npz` stored restricted graph and LP results. |
| Working copies of `network.py`, `pathlp.py`, `fill.py` and `evaluate.py`, plus `pairs/`, `used/`, `pending.json`, `send.py`, `run/queue/` and numbered or tagged JSON files | Development code, candidate pairs, intermediate fleets and transfer to the original local scoring process. |
| `run/`, `replay/`, `clean-verify/`, `packaged-verify/`, `reproduced/` | Source logs and best vectors. The packaged workflow also writes `run.json` for settings and start time, and `pairs.json` for improving search pairs. |
| `task_start`, `implementation`, `opt_start`, `marks.json`, `env.sh`, `vendor/`, `testenv/`, `recheck/`, `make_release.py`, `package.py` and build logs | Timing, environment setup, repeatability checks, release preparation and CSV merging. These are outside the distributed search code. |

## 6. What the evaluation log covers

**The CSV merges 25 documented local calls to ESA’s full-fleet fitness function on 10 distinct vectors.** It spans experimental search, repeat checks and the fresh default run. It is broader than a final-algorithm log and narrower than a trace of every numerical objective calculation.

| Merged rows | Source | Calls | Meaning |
|---|---|---:|---|
| 1–10 | `run` | 10 | Original complete fleets, including alternatives checked after the best was found |
| 11–20 | `replay` | 10 | Replay of those ten fleets |
| 21 | `clean-verify` | 1 | Saved vector checked in a fresh environment |
| 22 | `packaged-verify` | 1 | Saved vector checked after release edits |
| 23–25 | `reproduced` | 3 | Fresh search, corresponding to original rows 6, 1 and 2 in that order |

`Recorder.evaluate` writes a row after the fitness call returns. Each row includes the score, constraint values, feasibility, tag and twelve unpadded routes in ship order. Right-padding each route with zeros to length 500 and concatenating them recovers the decision vector. ESA appends the destination. `package.py` sorted the five sources by completion time, renumbered rows and retained run identifiers. It reconstructed vectors from `paths_json`, checked feasibility and repeated-score agreement, asserted the 25/10 counts and compared the five best JSON files byte for byte. The ten-row replay preceded the merge. No replay of the entire merged CSV was documented.

The CSV excludes LP objectives, branch bounds, partial routes, two-ship scores and path-level diagnostics. There was no independent global counter capable of detecting calls outside the recorder. The evidence supports completeness for the documented full-fleet calls. It cannot certify that no other calls occurred.

## 7. Reproducibility and timing limitations

- **Timing.** The first recorded task time was 18:46:58.110 UTC. The main optimization clock used the creation timestamp of `pathlp.py`, 18:51:03.599539 UTC, as its launch marker. Some exploratory work had already occurred. `elapsed_seconds` uses that common origin. `run_elapsed_seconds` uses each source run’s origin. Evaluation 2 first recorded the best score at 199.308276 seconds on the common clock.
- **Wall time.** The original breakdown was 115.252 seconds for research, 130.237 for initial implementation, 582.383 for optimization and verification, and 24.198 for packaging and delivery. The total was **852.070 seconds (14 min 12.070 s)**. These are elapsed intervals with overlapping work counted once. The fresh default run separately reported 175.878 seconds with inputs already present.
- **Environment.** The recorded platform was Linux x86-64 with CPython 3.12.16. Direct pins were NumPy 2.3.5, SciPy 1.17.0, NetworkX 3.7, Matplotlib 3.10.8, Loguru 0.8.0, HiGHS Python bindings 1.16.1, igraph 1.0.0 and texttable 1.7.5. Future access to matching inputs and compatible packages is required. Floating-point ties and LP bases can change the search trajectory.
- **Strength of replication.** The fresh run reproduced the saved vector. It began before the last source cleanup. Later checks confirmed matching edge-price arrays and verified the saved vector. The record does not show a further end-to-end search launched from the exact final ZIP. The archive also omits the full exploratory workflow.
- **Limits of the result.** The restricted route family, edge filtering, single-label completion and skipped LP branches prevent a global optimality claim. The leaderboard comparison is historical and was not refreshed for this report.

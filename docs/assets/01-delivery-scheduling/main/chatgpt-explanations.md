# ESA SpOC Delivery Scheduling — experiment retrospective

**Experiment date** 18 December 2026  
**Best recorded local score** −9.593937873840332  
**Estimated rank** First by full-precision comparison with the public scores retrieved at 17:07 UTC. No submission was made.

## Evidence and scope

This report uses the conversation’s recorded source code, commands, solver output, CSV excerpts, archive inventory and validation results. The original files were unavailable for fresh inspection in the retrospective workspace. “Verified” below means supported by those contemporaneous records. Statements attributed to a script’s documentation or a worker report have narrower support. Interpretations are labeled. No new optimization or objective evaluation was performed, and no experimental artifact was modified.

The experiment used ESA’s [challenge description](https://optimize.esa.int/challenge/spoc-delivery-scheduling/About), [problem page and leaderboard](https://optimize.esa.int/challenge/spoc-delivery-scheduling/p/delivery-scheduling), [candidate database](https://api.optimize.esa.int/data/spoc/scheduling/candidates.txt) and [Python evaluator](https://api.optimize.esa.int/media/problems/spoc-delivery-scheduling-delivery-scheduling-1679475416464.py). The recorded leaderboard requests retrieved scores and metadata. No consultation of competitor implementations or solution descriptions appears in the record.

## 1. Chronology and measured results

The stages overlapped because several workers ran concurrently. The sequence below follows the recorded development and results.

1. **Problem inspection.** The database contained 13,920 opportunities for 340 asteroids and 12 stations. The task was to maximize the least of 36 station-material totals within 80 days. ESA’s `udp.fitness` returns the negative of that minimum, followed by four constraint residuals. Lower feasible scores are better.
2. **Initial window search.** The first annealing runs shuffled station orders, moved closing times and used a fast estimate emphasizing material C. A separate worker tried a greedy capacity-based beam search. Full three-material linear programming (LP) then screened window proposals.
3. **First integer schedules.** HiGHS selected actual transfers within promising windows. The fourth entry in `raw/a.log` reached −9.500486373901367. Fixed and movable handovers were tested. The pricing model evolved to account for material A and then all three materials.
4. **Restricted assignment search.** The search initially retained transfers close to each asteroid’s best LP-weighted alternative, widened that set and reused incumbent assignments. Worker `n1` reached −9.59218692779541. A packaged rerun reproduced its saved vector byte for byte.
5. **Broader search.** Further runs tried target feasibility, CP-SAT, branching on handover choices, crossover of promising cuts and repeated annealing. One sweep screened all 40,320 permutations of the first eight stations with the ending 1, 8, 12, 5 fixed. A worker separately reported screening all 11,880 ordered four-station endings. Both sweeps used limited heuristic searches over the remaining decisions.
6. **Best allocation and row ordering.** A three-material search produced the selected windows. Worker `p30` matched the public leader. A subsequent dynamic program changed the order of the assignment rows, improving ESA’s floating-point score. Further searches did not establish a better physical allocation. The experiment ended with verification and replay.

| Global evaluation | Seconds from optimization start | Recorded score | Evidence |
| ---: | ---: | ---: | --- |
| 106 | 222.134399 | −9.59218692779541 | `n1`, local evaluation 13 |
| 144 | 843.593046 | −9.593932151794434 | `p30`, asteroid ID order |
| 145 | 895.238957 | −9.593937873840332 | `dp`, reordered triples |

**Verified result.** The public snapshot contained 20 entries. First and second were −9.593932151794434 and −9.571030616760254. The local margin over first was 0.0000057220458984375. Both leading scores round to −9.594 at three decimals. The server’s treatment of this exact vector was never tested.

**The entire margin came from summation order.** The two local vectors had identical station windows and the same multiset of assignment triples. Both delivered 314 asteroids. The recorded integer-micro-unit check gave 9,593,933 for material C at station 7, or exactly 9.593933 in database units. The public leader’s underlying allocation is unknown.

## 2. Final optimization algorithm

### Window initialization and search

The final archive check matched the 23 window integers in `champion_windows.txt` to row 320 of `experiments/three_windows.txt`, originally `beam/fifth2`. According to `dual/three.py`, the starting pool comprised ten earlier LP-ranked proposals with distinct five-station prefixes. The generator recalculated their prices before searching. The exact upstream selection history of every seed was not preserved.

| Setting | Recorded value |
| --- | --- |
| Generator | `dual/three.py` and `dual/three.cpp` |
| Random seed | 712397 |
| Run length | 320 rounds of 23,000 move attempts |
| Number of leading positions free to change | 7, 6, 8, 9 in rotation |
| Restart rule | Two rounds in five shuffled a seed prefix at temperature 0.10. Other rounds sampled a current top-six proposal at 0.029 times a factor from 0.8 to 1.3. |
| Cooling | Geometric toward 0.001 within each round |
| Pricing iterations | 12–15 per ordinary trial, with early rejection and periodic 48-iteration refinement |

The state contained a chronological station permutation and 11 closing times in millidays. Moves swapped stations, reversed or rotated segments, combined swaps, or shifted one or several boundaries. Shift scales were 200, 600, 1,100 or 2,400 millidays, doubled for early positions. Some moves aligned cuts with actual arrivals. A temperature-dependent acceptance test allowed occasional worsening moves.

The pricing calculation assigned weights to station-material totals. Each asteroid contributed its highest weighted available bid. Projected subgradient updates adjusted the weights as the relative scarcity of materials changed. The estimate screened moves without constructing a complete decision vector. The selected row’s recorded proxy was 9.6330309. Its subsequent fractional LP value was 9.632511947787489. Neither value was a feasible ESA score.

**Selected station order**  
`2 3 9 4 10 11 7 6 1 8 12 5`

**Selected closing times in millidays**  
`23469 30731 38227 43812 48621 53208 57326 61358 65402 69581 72652`

### Integer allocation and constraints

For these fixed windows, `finish.py` retained eligible opportunities and gave each a binary variable. Each asteroid could contribute at most once. In the fixed-window model, asteroids with an eligible choice were required to take one, since adding a conflict-free delivery cannot decrease any material total. Each station had to receive a delivery. A continuous variable bounded above by each of the 36 material totals was maximized.

The decisive `push.py` run used HiGHS 1.16.1, one solver thread, seed 10030, a 140-second time limit and a minimum mass floor of 9.593928. It used fixed cuts, no price-based exclusion and no initial integer assignment. The relative MIP gap was zero. Absolute gap and MIP feasibility tolerances were both 1e−8. The final `raw/p30.log` bound was 9.603732166214726, above the attained minimum. This run did not certify optimality.

The next station opened 1,000 millidays after each cut. The encoder tightened each window to its first and last selected arrival and represented unused asteroids by station 0 and opportunity 1. The vector contained 24 window endpoints and 340 triples. The evaluator’s box bounds were checked separately. Both equality residuals and the arrival violation count were zero. The gap residual was −0.01100003719329834, with a shortest gap of 1.011 days.

### Final ordering step

ESA permits the triples to appear in any order. Its evaluator accumulates masses sequentially in float32. For each subset of the 24 station-7 transfers, `ordering.py` stored the largest attainable float32 total of material C. It tried each member as the final addition to the best sum for the remaining subset. Monotonicity of addition permits retaining one best sum per subset. Backtracking supplied the row order, and the complete vector was evaluated again. This finite search optimizes that sum for the fixed allocation. It gives no global guarantee over schedules.

## 3. Principal difficulties and recorded responses

| Difficulty | Observed response |
| --- | --- |
| The public pages required JavaScript. | The experiment used ESA’s public GraphQL data and downloaded the official evaluator and database. |
| The description allowed opportunity 8, while `get_bounds()` capped the ID at 7. | The search excluded the sole eighth option, asteroid 138 to station 2. That option carried zero C. Its exclusion’s effect on the global optimum is unknown. |
| One description used a strict gap greater than one day. The evaluator accepts equality. | The model allowed a one-day gap. The best vector satisfied both readings. |
| Material C alone overstated early-window quality. | LP diagnostics exposed binding A and B totals. The search introduced position-dependent weights and adaptive three-material pricing. |
| Fractional proposals could split asteroids. | Binary assignment, targeted feasibility searches and official checks separated attainable scores from relaxed bounds. |
| The first complete allocation matching the leader left no full-precision margin. | The final step optimized the permitted summation order. The exact delivered quantities stayed fixed. |

**Retrospective interpretation.** Separating window search from assignment made broad screening practical. The record supports that explanation qualitatively. It contains no controlled ablation that isolates how much each change contributed.

## 4. Approaches superseded or retained as alternatives

- **Greedy beam search.** The worker reported an initial fractional value around 8.7 and switched to dual-guided searches. The underlying run table is unavailable.
- **C-heavy pricing.** One recorded proposal scored 9.720319 by proxy and only 9.43817858178503 under the full LP. This discrepancy motivated stronger screening. Early kernels remain available for generating proposals.
- **Reduced-cost filtering and movable cuts.** These produced useful incumbents. For example, `n1` improved from −9.58116626739502 at radius 0.045 to −9.59218692779541 at 0.08. The decisive run removed the filter. Movable-cut models used monotone threshold flags to prevent conflicting arrivals.
- **CP-SAT and alternative feasibility objectives.** The four recorded CP-SAT runs returned `UNKNOWN` after limits of 80 or 120 seconds. Three later loss-minimization runs reported time limits. Neither outcome proves infeasibility.
- **Additional permutations, branching and crossover.** The surviving reports show no better verified allocation from these experiments. Some searches deduplicated equal LP values, potentially discarding windows with different integer optima. These experiments do not establish that the alternatives were inferior under equal computational budgets.

## 5. File inventory and reproduction requirements

The original delivery comprised `delivery_scheduling.zip` and six standalone copies of files also inside it. The recorded ZIP integrity check listed 48 members and compared their contents with the working files. Paths below are relative to the extracted `delivery_scheduling/` directory. The inventory covers every archived member.

| Files | Purpose |
| --- | --- |
| `README.md`, `approach.md` | Setup, commands, timing notes and concise method report |
| `requirements.txt` | Pinned direct dependencies |
| `esa.py`, `data/spoc/scheduling/candidates.txt` | Unmodified ESA evaluator and opportunity database |
| `best.json`, `canonical.json` | Optimized row order and ascending asteroid ID order for the same allocation |
| `evaluations.csv`, `stations.csv` | Evaluation history and per-station breakdown |
| `leaderboard.json`, `leaderboard.py` | Historical score snapshot and optional online refresh |
| `solve.py`, `scoring.py` | Main command-line interface, vector encoding, validation and logging |
| `ordering.py` | Subset dynamic program for row ordering |
| `finish.py`, `screen.py`, `refine.py`, `narrow.py` | Assignment models, LP screening, proposal selection and widening of price restrictions |
| `champion_windows.txt`, `preferred.txt`, `windows.txt` | Decisive windows, earlier successful neighborhood and saved proposal pool |
| `windows.py`, `search.cpp` | Python-controlled initial and adaptive window searches |
| `dual/three.py`, `dual/three.cpp`, `dual/start_three.txt` | Selected three-material generator and starting pool |
| `dual/warm.py`, `dual/warm.cpp`, `dual/start1.txt`, `dual/start2.txt`, `dual/start3.txt`, `dual/start4.txt` | Earlier two-material searches and seed pools. `dual/warm.py` also provides serialization for the three-material generator. |
| `dual/suffix.py`, `dual/suffix.cpp`, `dual/r_suffix.cpp`, `dual/start_suffix.txt` | Alternative ending sweep, refinement and starting pool |
| `permutation.py`, `branches.py`, `neighborhood.py` | Prefix permutations, fractional branching on handovers and cut crossover |
| `push.py`, `target.py`, `scan.py` | Individual targeted solves, threshold schedules and scans across window proposals |
| `cpsolve.py`, `feasibility.py` | Integer-micro-unit CP-SAT tests and dual-loss feasibility searches |
| `experiments/three_windows.txt`, `experiments/initial_pool.txt`, `experiments/crossovers.txt`, `experiments/branches.txt` | Archived window streams and intermediate proposal sets |

The six standalone files were `approach.md`, `best.json`, `canonical.json`, `evaluations.csv`, `leaderboard.json` and `stations.csv`. Temporary worker logs, timing markers, intermediate builds, dependency directories and the merge script `assemble.py` appeared in the execution history. They were omitted from the ZIP. A complete inventory of every transient file cannot be verified.

### Which files are needed?

- **Verify the saved result directly.** The essential inputs are `best.json`, `esa.py` and the database at its recorded relative path, with NumPy and matplotlib available. The packaged `python solve.py verify` also imports the Python solver modules and HiGHS. Keeping the extracted project intact avoids missing imports.
- **Repeat the ordering step.** `python solve.py polish` starts from `canonical.json` and uses `ordering.py`. It requires no new station search.
- **Rebuild the assignment.** `python solve.py optimize --seconds 140` uses `champion_windows.txt`, the Python solver modules and HiGHS, then applies the ordering step. It does not read a saved assignment. The packaged default is 300 seconds.
- **Regenerate the selected windows.** `python dual/three.py --output windows_three.txt` additionally requires the three-material source, seed pool, serializer and a C++17 compiler. The original stream is archived for comparison. `solve.py fresh` launches a broader search from the database and has no guarantee of finding the same windows.

These commands document the package. None was executed for this retrospective.

## 6. What the evaluation log covers

**Assessment.** The CSV is a cross-experiment log of recorded calls to ESA’s complete-vector fitness function, including repeated checks. It is broader than the final algorithm and narrower than all numerical work performed during optimization.

- The original archive check counted **296 rows and 113 distinct decision vectors**. Rows 1–148 include exploratory runs, packaged reruns and verification. Rows 146–148 verified, regenerated and decoded the winner.
- Rows 149–296 replayed the first 148. The archive check compared scores, all four residuals, encoded assignments, row orders and delivery counts across both halves. All matched.
- `scoring.Log` recorded global or worker-local evaluation information, elapsed time, stage, score, residuals, bounds, feasibility and delivery count. The merge script chronologically renumbered worker records. `assignment_base64` encodes 340 station/opportunity bytes. `asteroid_order` preserves a nonstandard permutation. Tight windows can be recovered from the database.
- `finish.solve` sent improving HiGHS incumbents and a distinct final incumbent to the logger. Internal solver trials, pricing estimates, fractional LP values, partial schedules, subset sums, synthetic tests and independent arithmetic checks were outside this count.

The original checks support the completeness and consistency of the merged records available to them. They cannot establish independently that every possible evaluator invocation passed through the logger. Reporting 296 independent candidate schedules or 296 total search operations would be misleading.

## 7. Reproducibility limits and timing

The recorded environment was Linux x86-64, CPython 3.12.16 and g++ 14.2.0. Direct dependencies were NumPy 2.3.5, matplotlib 3.10.8, HiGHS via `highspy` 1.16.1 and OR-Tools 9.15.6755. OR-Tools supported the alternative CP-SAT experiments. No complete environment image or transitive dependency lock was delivered.

The original packaging check verified the digest of the archived 320-row stream and the selected last row. A worker reported independently regenerating the first five rows byte for byte. A complete independent regeneration of all 320 rows was not documented. Compiler behavior, CPU-specific optimizations, randomized moves, solver versions, concurrent workloads and wall-time limits can change a rerun. The saved-vector replay provides stronger evidence than the record of end-to-end search reproducibility.

| Measured phase | Wall-clock seconds |
| --- | ---: |
| Initial research | 106.86 |
| Initial implementation | 102.96 |
| Optimization and concurrent refinements | 993.28 |
| Final verification, packaging and delivery | 132.78 |
| **Total** | **1,335.88** |

The original timing output spans 16:47:09.639 to 17:09:25.523 UTC on 18 December 2026, or **22 minutes 15.88 seconds**. The optimization clock began at 16:50:39.463 and the final search ended at 17:07:12.742. Verification logging continued afterward. These are elapsed phase intervals, with concurrent development counted inside the optimization interval. The full delivery time is supported by the final execution output and conversation. The archived README stops at the search endpoint.

**Publication conclusion.** The experiment produced a feasible schedule that matched the historical leader in asteroid ID order. A permissible row permutation produced a slightly better local floating-point score for exactly the same deliveries. The evidence supports an estimated first-place comparison under that evaluator. The experiment established neither an official rank nor global optimality.

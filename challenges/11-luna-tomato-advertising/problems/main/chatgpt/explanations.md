# Luna Tomato Advertising — retrospective of the 18 December 2026 experiment

**Recorded result.** ESA’s local evaluator returned **28 spacecraft and a mean squared error (MSE) of 0.0492619926333055**. The saved fleet used 22 orbits, with one spacecraft in a distant retrograde orbit (DRO), 27 in Lyapunov orbits and none in axial orbits. No orbit carried more than three spacecraft. The score matched the lowest score on the [public problem leaderboard](https://optimize.esa.int/challenge/spoc-4-luna-tomato-advertising/p/tie-breaker) in the 21:33:34 UTC snapshot that day (`reference/board.json` and `reference/clock.json`). This supports an estimated tie for first by score. No submission was made, and the experiment established neither an official placing nor global optimality.

**Evidence and scope.** I inspected the uploaded `11 Luna Tomato Advertising.zip` in place, read its code and logs, and compared them with the original conversation and execution outputs. All four ESA inputs matched `ESA_SHA256SUMS`. The best vector’s SHA-256 digest matched the original run output. Values below come from stored records or summaries of them. I did not run the archived code, recompute fitness, optimize or change any experimental artifact.

## 1. Chronology

The search workers overlapped. The sequence below follows the introduction of methods and the order in which the evaluator recorded results. Row references use the CSV’s evaluation IDs. A worker could discover a candidate before its fitness call.

| Stage | Recorded work and outcome |
|---|---|
| Inputs and baseline | The experiment retrieved ESA’s description, evaluator and three orbit tables. The four input files matched the corresponding Git blobs in ESA’s [official repository](https://github.com/esa/SpOC4/tree/e4276399b51852e6f1c08c2d0c133bd13f8f967a/Challenge%203%20Luna%20Tomato%20Advertising). The public scores began 28, 29, 29, 29. The search targeted 27 for an outright improvement. |
| Pattern generation and relaxation | The search converted individual orbit and phase choices into sampled pulses. Initial experiments screened patterns by individual gain and investigated shared errors. The main library retained 293,888 patterns. Linear programs (LPs) estimated which combinations deserved further search. |
| Initial fleet search | Separate graph searches targeted 27, 28 and 29 spacecraft. Row 33 was feasible with 29. Row 52 reached MSE 0.04575645756883884 with 29. The best initial 28-spacecraft attempt, row 104, missed the limit with MSE 0.0506767470. |
| Partial LP starts | Graph searches started from 21 choices fixed in successive LP solves. Row 247 had 142 squared-error units. Phase adjustment reduced this to 135.4999999894. Row 248, `w28_13-7_ramp`, first scored 28 at 128.567991 seconds on the fleet-search clock. Its MSE was 0.049999999996099116. Row 625, `w28_14-20_ramp`, improved that to 0.049569735932984485. |
| Recombination and phase refinement | Workers recombined promising sets, varied the available patterns and modeled fractional pulse edges. Row 839, `s28_2-9_ramp`, reached 0.04926199293023173. Other workers repriced residual problems and tried mixed-integer changes to phases and orbits. |
| Final selection and checks | Further continuous adjustment of the incumbent produced row 2426, `extra-sweeps`, the saved result. The experiment also checked phase rounding, repeated two search branches and read the saved JSON back for a final official check at row 2660. |

**Recorded time.** The first clock reading was 21:14:12.228 UTC. Research and input checks took 153.67 seconds, initial implementation and LP preprocessing 219.56 seconds, fleet search and verification 901.65 seconds, and packaging and delivery 26.05 seconds. Total wall time was **1,300.93 seconds (21 minutes 40.93 seconds)**. The first three intervals appear in `timing.csv`. The last interval and total come from the final delivery output. Later development and documentation overlapped the search, so the intervals do not measure separate labor or CPU costs.

## 2. Final algorithm and settings

### Objective and constraints

The [ESA evaluator](https://api.optimize.esa.int/media/problems/spoc-4-luna-tomato-advertising-tie-breaker-1774861966944.py) generated 2,710 target samples, including 1,260 on-samples, from “Tomatoes for sale” with one leading and one trailing space. It summed the spacecraft signals, clipped the result to [0, 1] and computed MSE. For MSE at most 0.05 the score was the spacecraft count. Otherwise it was `3895 + 1000 × (√MSE − √0.05)`. The resulting feasibility limit was 135.5 summed squared-error units. Lower scores were better. The local ledger used lower MSE to select among equal scores.

The 4,674-element vector contained 779 counts followed by five phase slots per orbit. The orbit order was 188 DRO, 291 Lyapunov and 300 axial. The search enforced integer counts from zero through five and active phases from zero inclusive to 2π exclusive. It zeroed unused slots and checked bounds before evaluation. Each completed graph proposal had the specified fleet size. The CSV stores the active zero-based orbit indices and phases in radians, in slot order. The final sum of squared errors was 133.50000003625792, about two units below the limit.

### Initialization and discrete search

- **Pattern generation.** `patterns.py` located sample crossings of the evaluator’s phase laws and chose interior points of the intervening constant-signal intervals. It retained patterns covering at least 28 more target-on than target-off samples. This threshold was a single-pattern screening rule, independent of the fleet size.
- **LP guidance.** `pricing.py` used SciPy’s HiGHS dual simplex solver. It penalized duplicate positive coverage and charged off-target samples additively. It used the LP dual values to rank columns by reduced cost, retaining supported columns and adding up to 4,200 low-cost choices per iteration. The packaged loop stops when the minimum reduced cost exceeds −0.000001 or after 22 iterations. LP diving progressively fixed choices using fractional support and similarity to neighboring patterns. `partial/fast.py` used a 1,300-column starting pool, excluded orbit 179 and fixed 21 choices.
- **Starting fleets.** `search.py` retained a restricted pool and greedily filled missing positions with randomized choices. Initial searches used 8,200 columns, 24 runs of 60,000 steps per fleet size and seeds 27, 28 and 29 respectively. The 28-craft seeded searches used pools of 2,600–14,500 columns and 55,000–85,000 steps per run. Seed 14 used 10,300 columns and 60,000 steps. The driver retained six elite sets. Once available, a shuffled subset of an elite set supplied the start with probability 0.78.
- **Search moves.** `pack.cpp` scored vertices by individual gain adjusted for LP cost and used signed pairwise intersections to estimate overlap. Nominal proposal probabilities were 58% for inserting an anchor and removing conflicts, 18% for a replacement chosen by sampling alternatives and 24% for random removal. Some proposals were skipped. A pruned recursive search repaired up to four vacant positions. The kernel retained the best graph state and sometimes accepted losses by simulated annealing. Temperature followed `T₀ exp(−2.6 × step / steps)`.

### Branch that produced the saved vector

The `s28_2` run took its initial pool from zero-based proposal 7 of `w28_13.txt`, 20 of `w28_14.txt` and 3 of `w28_16.txt`. These were starting candidates. The record does not isolate the contribution of any one parent.

`soft.py` and `softpack.cpp` considered the original phase and two adjacent half-amplitude transitions. The search kept up to 15 elite sets, treating sets sharing more than 85% of their base columns as similar. It rebuilt the candidate pool every six rounds and started from shuffled subsets of a parent or the intersection of two parents. It sampled a base pool of 850–2,799 patterns before adding elite choices and phase variants. The recorded branch used seed 2, 36 rounds and 40,000 steps per round. It sampled the penalty coefficient from 0.04–0.31 and initial temperature from 0.35–2.1. Proposal 9 used kernel seed 676415559, coefficient 0.128483 and temperature 1.448078 (`records/s28_2.txt`, rounded here).

`evaluate.py` then varied one phase at a time in randomized order. It split the local interval at pulse transitions and clipping points and minimized a quadratic residual on each piece. The usual radius was three sample units, with up to three sweeps for binary proposals and six for the half-amplitude branch. The final phase adjustment used seed 12, radius five and at most 25 sweeps. The code rejected local improvements of at most 10⁻⁸ squared-error units. A sweep with no changes triggered early stopping. The experiment used finite search budgets and local stopping rules. It had no certificate that a smaller feasible fleet was impossible.

## 3. Difficulties and observed responses

| Difficulty | Recorded response |
|---|---|
| The challenge page depended on JavaScript, and the README’s optional signal image returned HTTP 404. | The experiment read the site’s public GraphQL responses and obtained the target samples from the evaluator. The missing illustration did not prevent scoring. |
| The environment initially reported about 67 MB of free disk space. Heyoka’s event integrator initially failed with unresolved MPFR symbols. | The setup loaded large wheel components into memory and exposed native symbols globally. The subsequent evaluator import succeeded. The original runs still printed a library-path warning. The temporary loader is absent from the archive. |
| The two pulse trains did not follow a simple half-period shift. | The implementation followed ESA’s center expressions, `(2π − phase)/(2π × f₁)` and `(phase + π)/f₂`. It checked the equality of the two supplied frequencies for each dual-train orbit. |
| Individual gains could overstate the benefit of combining spacecraft. | The search added LP guidance, pairwise overlap costs, restricted mixed-integer models and final checks of ESA’s clipped sum. |
| The first score of 28 was extremely close to the feasibility boundary. | The search continued to lower MSE. All six rounding checks at 15, 12, 10, 9, 8 and 7 decimal places remained feasible for the final fleet. Row 2432 recorded 0.0493475946 at seven places. |
| The first half-amplitude launch failed with `NameError: c_double`. | The missing ctypes import was added and the jobs restarted. The trace shows failure before the first proposal from that launch. |

## 4. Approaches superseded or retained as alternatives

**Recorded evidence.** Early restricted LP calculations gave approximately 125.54 and 100.77 squared-error units for 27 and 28 spacecraft. They allowed fractional choices and simplified off-target overlaps. Exploratory tests of two promising fixed DRO pairs gave residual LP estimates around 143.2 and 150.3 for 27 spacecraft. The later search included less restrictive combinations. Those values came from the original execution discussion and are neither official fleet scores nor global bounds.

The following minima come from grouping stored MSE values by proposal label, including the corresponding `_ramp` rows. A dash means no run of that size in the indicated family.

| Search family | Best MSE at 27 | Best MSE at 28 |
|---|---:|---:|
| Initial binary graph, `wave` | 0.061255 | 0.050677 |
| LP-seeded graph, `w28` | — | 0.049570 |
| Elite recombination, `i` | 0.059533 | 0.050185 |
| Residual repricing, `d` | 0.058487 | — |
| Half-amplitude graph, `s` | 0.059471 | 0.049262 |
| Narrow and wide mixed-integer neighborhoods, `n` and `z` | 0.058487 | 0.049570 |
| Mixed-integer orbit and half-amplitude changes, `m` | 0.058487 | 0.049262 |

In `neighborhoods.py` the two models released 7–14 or 14–21 spacecraft, with solver limits of 1.8 or 1.5 seconds respectively. The half-amplitude substitution model allowed three seconds per solve. Separate fixed-orbit joint phase trials used radii 5, 4 and 9. Row 379 matched the first feasible 28-craft result. The best of the later joint checks, row 2294, recorded 0.0493234932.

**Interpretation.** Binary patterns remained useful for initialization. Phase adjustment made the difference between infeasibility and feasibility in rows 247–248 and 624–625. The final branch already scored 28 before adjustment at row 838. Subsequent refinement increased its margin. The best 27-craft attempt first appeared at row 1015 with 158.5 squared-error units, 23 above the limit. The records show no formal abandonment decision for most alternatives. These comparisons used different budgets and inherited candidates, so they cannot establish which operator caused the overall improvement.

## 5. File inventory and reproduction requirements

The uploaded ZIP contains **76 experiment files** under `11 Luna Tomato Advertising/`, excluding directory entries and macOS metadata. Names below are relative to that directory. The original delivery also provided the explanation, vector and ledger separately as `Approach(7).md`, `best_x.json` and `evaluations(5).csv`.

| Files | Purpose |
|---|---|
| `README.md`, `Approach.md`, `source_notes.md`, `LICENSE` | Run instructions, original method summary, input provenance and licensing. |
| `requirements.txt`, `ESA_SHA256SUMS` | Pinned Python dependencies and evaluator/data integrity checks. |
| `esa_udp.py`, `data/spoc4/cmc/db_dro.txt`, `db_lyap.txt`, `db_axial.txt` | ESA evaluator and the three orbit tables in the same data directory. |
| `best_x.json`, `evaluations.csv`, `timing.csv` | Full decision vector, consolidated fitness ledger and measured stage intervals. |
| `signal.csv`, `signal.png`, `diagnostics.py` | Sample-level target, reconstruction and squared error, the comparison plot and its generator. |
| `solve.py`, `experiment.py`, `evaluate.py`, `audit.py` | Command-line driver, serial portfolio, vector construction and fitness logging with phase refinement, and consistency checks. |
| `patterns.py`, `pricing.py`, `models/lp27.npz`, `lp28.npz`, `lp29.npz` | Pattern construction, LP pricing and saved arrays of reduced costs, fractional weights and dual values. |
| `partial/__init__.py`, `partial/dive.py`, `partial/fast.py`, `partial/seed28-{3,10,13,14,16}.txt` | Package marker, two LP diving implementations and five saved partial starts. Braces enumerate filename alternatives. |
| `search.py`, `pack.cpp`, `soft.py`, `softpack.cpp` | Python graph drivers and native kernels for binary and half-amplitude patterns. |
| `islands.py`, `diversify.py`, `neighborhoods.py`, `joint.py`, `patch_mip.py` | Elite recombination, residual repricing, two neighborhood sizes, joint phase optimization and mixed-integer orbit/phase changes. |
| `records/`, 27 text files | Proposal indices, seeds, method-specific settings, internal objective values and column IDs. The filename stems are `wave{27,28,29}`, `w28_{3,10,13,14,16}`, `i27_3`, `i28_{1,2}`, `d27_{4,5,6,7,8}`, `s27_3`, `s28_{1,2}`, `n27_12`, `n28_11`, `z27_{22,23}`, `z28_24`, `m27_{32,33}` and `m28_34`. |
| `reference/about.json`, `board.json`, `deps.json` | Archived challenge description, ranking snapshot and dependency information. |
| `reference/clock.json`, `repeat_clock.txt`, `independent_search.csv`, `independent_refine.csv` | Clock origins, first rerun row-arrival times and the two separate rerun ledgers. |

**Reproduction levels.** Recovering the vector requires only `best_x.json`. Direct scoring also requires the evaluator, three tables and dependencies. The packaged `verify` mode additionally uses `solve.py`, `evaluate.py` and the checksum manifest. It needs no graph compiler. Reproducing the final search branch with `refine` additionally uses `patterns.py`, `pricing.py`, `search.py`, `soft.py`, `neighborhoods.py`, both native sources, a C++17 compiler, the 28-craft LP cache or repricing, and the three parent records identified in Section 2. The full portfolio uses additional saved starts, models and records.

**Temporary files.** The original transcript also shows web downloads, exploratory scripts and LP outputs under `bounds/`, environment setup under `deps/`, generated `constants.npz` and `cols.npz`, compiled `pack.so` and `softpack.so`, worker traces, rerun directories and timing and packaging helpers. The separate `wide.py` used during the run became the wide option in `neighborhoods.py`. The transcript shows `track.py` recording rerun timestamps and `bundle.py` assembling and checking the original delivery. The upload provides no exhaustive manifest of discarded scratch files.

## 6. What the evaluation log covers

**Assessment.** `evaluations.csv` covers the documented calls to ESA’s fitness function across the experiment, including earlier methods, unsuccessful candidates, repeated checks and reruns. It is broader than the final algorithm’s output. It does not contain every numerical trial performed by the search.

| Ledger component | Calls |
|---|---:|
| 1,283 archived proposals, each scored before and after phase refinement | 2,566 |
| Joint phase checks, five initial and twelve follow-up tests | 17 |
| Separate search and refinement reruns, 48 plus 21 | 69 |
| Extra phase sweeps, six rounding checks and final JSON verification | 8 |
| **Total** | **2,660** |

The uploaded ledger has consecutive evaluation IDs, unique labels and nondecreasing elapsed times. Every saved proposal has both expected labels. The parameters and results in both independent CSVs match the corresponding consolidated rows. Adding those files again would double-count 69 calls.

| Spacecraft | Logged calls | Feasible calls | Lowest recorded MSE |
|---:|---:|---:|---:|
| 27 | 1,497 | 0 | 0.05848708487077062 |
| 28 | 1,115 | 231 | 0.0492619926333055 |
| 29 | 48 | 41 | 0.04575645756883884 |

**Counting distinct configurations.** The original audit counted 2,499 distinct ordered JSON parameter lists. Sorting the stored orbit–phase pairs within each row, preserving exact phase strings and multiplicities, gives **2,027 distinct unordered collections**. This additional retrospective count ignores slot order within an orbit. Neither count establishes how many distinct waveforms occurred.

`Ledger.assess` in `evaluate.py` calls `udp.fitness` and writes the result. The CSV excludes individual pattern calculations, LP and mixed-integer solver states, internal graph scores, rejected graph moves and intermediate phase costs. The original audit checked consistency and proposal coverage. It could not detect an unrecorded external call. The evidence supports completeness for documented official calls, without independently proving that no other calls occurred.

## 7. Reproducibility limits

- **Repeatability demonstrated.** The 48-call search rerun reproduced the seed-14 proposal file and its feasible score. The 21-call refinement rerun used saved parents and ten rounds, followed by extra phase sweeps. It reproduced the saved vector byte for byte. Rows 2426, 2641 and 2660 contain the same ordered parameters and result.
- **Scope of verification.** The record does not show a complete independent replay of all 2,660 calls or a fresh reconstruction of the entire parallel search from ESA inputs alone. The packaged `portfolio` runs serially and uses completed parent pools. Some original workers started while those pools were still growing.
- **Environment.** The documented setup used Python 3.12.16 on x86-64 Linux, GNU g++ 14.2, NumPy 2.3.5, SciPy 1.17.0, Matplotlib 3.10.8, Heyoka 7.15.0 and cloudpickle 3.1.3. Compiler behavior, LP ties, a private SciPy interface in `partial/fast.py`, column ordering and solver time limits can affect a fresh search.
- **Timing.** The CSV clock starts at fleet-search launch, after preprocessing. The first independent rerun used observed CSV row-arrival times. The second used its recorded clock offset. These timestamps cannot establish the exact generation time or isolated runtime of each proposal.
- **Scientific claim.** The evidence supports a locally verified 28-spacecraft solution matching the historical public lead. The best recorded 27-spacecraft error exceeded the threshold. Restricted pattern screening and finite heuristic searches leave the existence of a better solution unresolved.

[explanations.md](sandbox:/workspace/scratch/dafbe16b3db4/explanations.md)

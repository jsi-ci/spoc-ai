# Retrospective report: Morphing Rovers optimisation experiment, 20 December 2026

This report was prepared after the experiment, from the conversation, the source code, the logs and the generated files. No experiment code was run for it. The only new work was reading, counting rows and comparing hashes and timestamps.

**Evidence labels**

- **[File]**: checked in a saved file or in the source code.
- **[Chat]**: seen in execution output that survives only in the conversation.
- **[Interpretation]**: a retrospective explanation that was not tested.

Paths without a prefix are relative to the experiment workspace `/home/claude/rovers`. "Official" means ESA's unmodified evaluator. "Fast" means the C++ copy of it in `src/rover.cpp`. Lower scores are better.

**Result:** the final solution scores **1.255735** officially [File: `logs/final_verify.txt`, `logs/evals_official.csv`]. The public leader had 1.856 when the leaderboard was read on 20 December 2026 [Chat]. Nothing was submitted, so ESA's server has not confirmed the score.

## Corrections to earlier statements

Preparing this report exposed five errors in the delivered `README.md`, the log or the chat. The original files were left unchanged, so this section supersedes them.

1. **The beam-search teacher was not tested as described.** In `src/dagger2.py`, line 21 overwrites the beam-width setting `nb` with the replay-buffer size. From the second training iteration on, the intended width of 1 was replaced by the number of stored sequences (up to thousands), while the C++ array holding the beam (`EN bm[16]` in `expert2`, `src/rover.cpp`) has 16 entries and no bounds check [File]. The README's statement that training on a deeper beam search diverged, and the chat's explanation that its targets were too intricate to learn, are therefore unsupported. See section 4.
2. **36,744 log rows carry the wrong parameter hash.** In `train2`, the weights are updated before the row is written (`src/dagger2.py`, line 20). The score belongs to the weights before the update and the hash to the weights after it [File]. This affects all `train-rollout` rows except those of run `d1`.
3. **The README understates what the log omits.** It mentions "a few hundred" diagnostic runs. The count reconstructed from the scripts is roughly 700, plus 1,126 aborted checks in run `ed1`. See section 6.
4. **`scenarios_reached` is not always measured.** It is a fixed value of 30 in the 472 surrogate, exact-dynamics and official rows [File]. For the final solution, all 30 samples being reached is confirmed separately: every mission score in `final_verify.txt` corresponds to fewer than 500 steps (maximum about 403).
5. **The one-step teacher was less consistent than stated.** The README gives its score as about 1.25-1.26. Two of its seven noise-free tests during `masks5` gave 1.291 [Chat].

## 1. Chronological summary

Times are local. Scores are fast-simulator scores unless marked. "Surrogate" means a route-planner estimate, not a simulated mission.

| Time | Run | Approach | Best recorded result |
|---|---|---|---|
| 11:41-11:46 | none | Read the challenge, obtained data, built an environment | ESA example: 7.984 official [Chat] |
| to 11:56 | discarded | First mask and route search, restarted to add logging | 1.1151 surrogate [File: `logs/discarded/`] |
| 11:57-12:03 | `masks1` | Four masks and routes optimised together, cooldown ignored | 1.1151 surrogate |
| 12:04-12:11 | `t1` | Imitate those routes, then backpropagation through time (BPTT) | 1.9758 |
| 12:11-12:15 | `k_study` | One, two or three masks | 1.256 surrogate for one mask [Chat] |
| 12:15-12:23 | `k1a` | Single mask, imitation, then BPTT | 1.8296 |
| 12:30-12:35 | `masks2_A` | Planner that includes the morph cooldown | 1.2861 surrogate |
| 12:37-12:45 | `d1` | DAgger with a look-ahead expert, Adam | 1.6235 |
| 12:50-12:55 | `optcmp` | Adam against a SOAP-style optimiser, with replay | 1.3935 (SOAP) |
| 12:57-13:04 | `s2_0.006` | Longer SOAP run | 1.3158 (official 1.315911 [Chat]) |
| 13:13-13:38 | `masks3` | Seven mask starting points, three continued | 1.2777 surrogate |
| 13:39-13:45 | `masks4` | Masks refined on beam-search routes | 1.2460, beam-search control |
| 13:46-14:08 | `s3`, `s3b`, `s3c` | Beam-search teacher | Diverged |
| 14:11-14:23 | `ablation`, `ablation2` | Short tests of the divergence | No gain |
| 14:31-14:37 | `ablation3` | Teacher based on tube dynamic programming | Stable |
| 14:40-15:25 | `s4` | Long training with that teacher | 1.266737 (official the same) |
| 15:27-15:34 | `pol1` | First mutation search | 1.260590 (official the same) |
| 15:40-15:47 | `masks5` | Masks refined on noisy rollouts | Not adopted |
| 15:50-15:56 | `s5` | Beam search on tube values as teacher | Diverged |
| 16:05-16:12 | `ed1` | Edits aimed at single missions | 1.260413, not used further |
| 16:15-17:00 | `s6` | Second long training, with weight averaging | 1.258982 (official 1.260352) |
| 17:01-17:06 | `fin1` | Greedy polish | 1.256953 (official 1.257597) |
| 17:06-17:31 | `fin2` | Annealed polish | 1.255663 (official 1.256621) |
| 17:32-17:40 | `fin3` | Annealed polish that also collected candidates | No gain, 34 candidates |
| 17:40-17:42 | `official` | Official ranking of 40 entries | **1.255735 official** |

**Lineage of the final solution.** Hashes and mask comparisons confirm this chain [File]: `masks1` → `masks2_A` → `d1` → `s2_0.006` → masks replaced by those from `masks3` and `masks4` → `s4` → `pol1` → `s6` → `fin1` → `fin2` → `fin3`. The delivered vector is candidate 9 of `data/cand_fin3.npz`, hash `2e4f9bbeaed4c5f5`, evaluation 358,634 in the log. It came from a mutation of 24 mask values. Its fast score was 1.256048, worse than the best fast score, but its official score was the lowest.

## 2. Final algorithm

This section describes the stages in the lineage above. Everything in it was checked in the source code unless labelled otherwise.

### Representation

The vector has 19,133 values: 484 mask values, 18,642 network parameters and 7 integers.

- The integers were fixed at `[1,1,2,2,2,2,2]` (average pooling, tanh activations) and never searched.
- Both convolution layers (3,040 parameters) were designed by hand as slope and curvature filters (`design_conv` in `src/common.py`). They are identical in `best_d1.npz` and the final solution.
- The remaining 16,086 values were optimised: 484 in the masks and 15,602 in the network.

### Initialisation

- **Masks:** 40 restarts with seed 1, cycling through three kinds of start: flat plus random slopes, random terrain patches, and flat plus three spread-out slopes. Each restart alternated five times between shortest-path planning on a 12 px grid with 32 directions and Adam descent on the masks.
- **Network:** random Gaussian weights with a scaled orthogonal recurrent matrix, seed 0 (`init_net`).

### Mask and route optimisation

- **`masks2_A`:** 8 px grid, with the active mask and the remaining cooldown in the planner state. Each iteration planned all routes, then took 120 descent steps at rate 0.02 with routes and mask choices held fixed. Eight iterations completed.
- **`masks3`:** five iterations from that result, with 150 steps at rate 0.03.
- **`masks4`:** five iterations on beam-search routes in the exact dynamics (beam width 200), with 100 steps at rate 0.02.

### Teacher

- **`d1` and `s2_0.006`:** each candidate turn was simulated for two steps, then the planner's estimated time to go was added.
- **`s4` and `s6`:** dynamic programming gave the time to go from every position, mask and cooldown value. It used a 2 px grid within 36 px of the routes, 48 headings, and at most 12 sweeps or a largest change below 0.02 steps. The teacher compared 17 turns, with and without morphing, one step ahead.

Because of the `nb` error, `s4` and `s6` ran this teacher through the beam code at depth 1. At that depth the beam array is never expanded. The ranking of options matches the plain one-step teacher, apart from a constant offset of 0.5 for options that do not reach the target.

### Network training

The student drives, the teacher labels every visited state, and the network is updated on the labels (DAgger). The loss combines the teacher's estimated time lost by the chosen turn, squared error to the best turn, and a logistic loss on the morph decision.

| Setting | `s4` | `s6` |
|---|---|---|
| Time limit | 2,700 s | 2,700 s |
| Iterations completed | 13,680 | 13,975 |
| Initial learning rate | 0.005 | 0.0035 |
| Schedule | Cosine to 2%, 30-iteration warm-up | Same |
| New rollouts per iteration | 10 missions | 10 missions |
| Replay updates per iteration | 8, each with 10 sequences | Same |
| Replay buffer | 4,000 sequences, pre-filled with 30 rollouts of all missions | Same |
| Heading noise (rad) | 0, 0, 0.02, 0.04, 0.08 | 0, 0, 0.015, 0.03, 0.06 |
| Mission weight | 130/Tmin, capped at 3 | 130/Tmin, capped at 6 |
| Loss weights (time lost, squared error, morph) | 1, 0.5, 1 | Same |
| Weight averaging | None | 0.995 decay |
| Reset to best if the recent median is worse by | 0.6 | 0.5 |

The optimiser (`src/soap.py`) is Adam in the eigenbasis of the gradient covariance, per layer. Its decay rates are 0.9, 0.99 and 0.98, the basis is refreshed every 10 updates, and update size is capped. Run `d1` used plain Adam. Run `s2_0.006` used the SOAP-style optimiser at rate 0.006 for 420 s.

### Search operators and local search

- **`pol1`** (420 s, seed 1): a (1+1) evolution strategy. It mutates one of seven parameter blocks with Gaussian noise whose size adapts (×1.15 after acceptance, ×0.97 otherwise).
- **`fin1`, `fin2`, `fin3`** (seeds 7, 11, 23) choose among these operators, 80% by past success and 20% at random:
  - Gaussian mutation of one of seven blocks, at seven relative sizes from 10^-4.5 to 10^-1.5. In 60% of cases only 1%, 5% or 20% of the block changes.
  - A localised edit: a rank-one weight change aimed at one decision in one mission.
  - In about 15% of steps after an accepted move, a scaled repeat of that move.
- **Acceptance:** `fin1` was greedy. `fin2` and `fin3` accepted small losses, with starting temperatures of 0.00025 and 0.0002 that fell to zero by a quadratic schedule cut off at 85% of the time limit. They then returned to the best solution and continued greedily.
- **Early abort:** a candidate was dropped once its accumulated loss over the missions exceeded 0.12 (0.004 in the mean score).

### Final selection

ESA's evaluator scored 40 entries: six stage winners and 34 candidates from `fin3`. One vector appears twice, so 39 are distinct. The lowest official score was chosen.

### Constraint handling

- All mask and network values are clipped to [-100, 100]. Mask centres are kept at or above 0.001 (the official lower bound is 1e-16).
- Missed samples and leaving the map are penalised by the official score itself. The final polisher also rejects any candidate that misses a sample.
- The planners and the teacher exclude positions outside the allowed map area.
- `logs/final_verify.txt` confirms the length, bounds and integer fields of the delivered vector.

### Stopping criteria

Every training and polishing run had a wall-clock limit, and every mask search an iteration count. There was no target score and no convergence test for the experiment as a whole. It ended by judgement, after `fin3` found no improvement. Two runs in the lineage were stopped by hand: `masks2_A` after 8 of 14 iterations, and `fin1` after about 324 s of 1,500 s.

## 3. Principal difficulties and responses

| Difficulty observed | Change made |
|---|---|
| The evaluator failed under NumPy 2 [Chat] | Used Python 3.11, NumPy 1.24.4 and PyTorch 2.0.1 |
| One official evaluation took about 14 s at first [Chat] | Wrote the C++ simulator |
| The fast score differed on ESA's example (8.034 against 7.984) [Chat] | Moved the terrain rotation to `view.cpp`, compiled without fast-math. The score became 7.978 |
| Routes predicted at about 1.12 scored 1.91 in the exact dynamics, with 27 of 30 samples reached [Chat] | Added cooldown and denser terrain sampling to the planner. Its prediction (1.292) then matched the expert's exact score (1.296) |
| BPTT gradients grew from about 0.0001 over one step to 34 over 40 steps, and about 10^14 over full missions [Chat] | Dropped BPTT in favour of imitation |
| Steering, not morphing, limited the network: 1.37 with expert steering, 1.61 with expert morphing [Chat] | Added replay, score-based mission weights and the SOAP-style optimiser |
| Training with the beam-search teacher diverged [File: `logs/diverged/`] | Tried lower learning rates, a reset rule, buffer pre-filling and ablations, then replaced the teacher. The coding error behind correction 1 was not noticed at the time |
| The first polish stalled at 1.2606 | Ran a second training cycle with weight averaging |
| Fast and official scores differed by 0.0014 on `s6` | Let the official evaluator make the final choice. Over the 40 entries the mean absolute difference was 0.00045 |
| The session was interrupted before 14:57 [Chat] | None needed. The log of `s4` has no gap longer than 0.4 s |

**[Interpretation]** The exploding gradients were attributed to chaotic closed-loop dynamics. Agreement with finite differences over one to three steps supports a correct gradient, but chaos was not measured independently.

## 4. Abandoned or replaced approaches

| Approach | Recorded evidence | Outcome |
|---|---|---|
| Planning without the cooldown | 1.12 predicted, 1.91 in exact dynamics | Replaced by `masks2_A` |
| Single mask, no morphing | 1.256 surrogate; 1.8296 as a network | Superseded by four masks |
| BPTT fine-tuning | Best values came within the first 15 iterations (1.9758 and 1.8296). Later medians were mostly 2.1 to 3.2 | Abandoned |
| Adam for the replay training | 1.5122, against 1.4678 and 1.3935 for SOAP at two rates, 110 s each | Replaced by SOAP |
| Two-step look-ahead teacher | Network reached 1.3158 | Replaced by the tube teacher |
| Other mask families (D to I) | 1.2782 to 1.3256 surrogate after the first round, against 1.2777 | Family D was also refined in `masks4` (1.2500 against 1.2460) and dropped |
| Beam-search teacher | All nine affected training runs or arms diverged | Abandoned, but the test was invalid |
| Mask refinement on noisy rollouts (`masks5`) | Beam-search result stayed between 1.2329 and 1.2342 | Not adopted |
| Localised edits alone (`ed1`) | 112,225 single-mission screens, 2 accepted edits, 1.260590 to 1.260413 | Kept only as one operator in the final polish |
| Greedy polish (`fin1`) | 1.258982 to 1.256953, slowing | Replaced by annealed polish |

### The beam-search teacher

**Verified in the code [File].** The `nb` error affects every `train2` run from `s3` on: `s3`, `s3b`, `s3c`, the three ablations, `s4`, `s5` and `s6`. With the corrupted width, searches with two or more branching levels can store far more than 16 nodes in the 16-entry array.

**Verified in the logs [File].** The outcome follows that condition. The last-five-score medians were:

- **Two or more branching levels:** 2.77 to 5.18 in the five ablation arms. The runs `s3`, `s3b`, `s3c` and `s5` also diverged.
- **At most one branching level:** 1.38 to 1.45 in the six other arms. The runs `s4` and `s6` were also stable.

**[Interpretation]** Memory corruption of the teacher's labels is the most likely cause of the divergence. It was not tested: no corrected run exists and no crash was recorded. Tests that bypassed the error give mixed evidence [Chat]. Deeper beams still left the network less stable over 350 replay updates (clean scores up to 1.43, against at most 1.29 for the one-step teacher), but without the runaway divergence seen above. Whether a correctly implemented beam teacher would help is unknown.

**Effect on the final solution.** None of the affected runs with two or more branching levels is in the lineage. The runs `d1` and `s2_0.006` predate the `nb` setting, and `s4` and `s6` used depth 1. The final score comes from ESA's evaluator and does not depend on this code.

## 5. Generated files

### Delivered files

| File | Purpose |
|---|---|
| `best_chromosome.npy` | The final 19,133-value solution |
| `README.md` | Original report, superseded where section "Corrections" applies |
| `evaluation_log.zip` | `evaluation_log.csv`, the merged log with 387,303 rows |
| `morphing_rovers_solution.zip` | Code, checkpoints and scripts, described below |

Contents of `morphing_rovers_solution.zip`:

| Item | Purpose |
|---|---|
| `get_data.sh`, `prep_maps.py`, `requirements.txt` | Fetch ESA's data, prepare the maps, pin the Python packages |
| `reproduce.sh` | Reconstructed chain of stages |
| `src/rover.cpp`, `view.cpp`, `tube.cpp`, `plan2.cpp`, `planner.cpp`, `shared.h`, `build.sh` | Simulator, teacher and planners |
| `src/masks*.py`, `plan2.py`, `tube.py` | Mask and route optimisation |
| `src/train.py`, `dagger.py`, `dagger2.py`, `soap.py`, `run_s2.py`, `run_s4.py`, `run_s5.py` | Network training. `run_s5.py` produced both `s5` and `s6` |
| `src/polish.py`, `polish2.py`, `edit.py`, `official_rank.py` | Polishing and official ranking |
| `src/verify.py`, `check.py`, `finalize.py`, `evlog.py`, `rv.py`, `common.py` | Verification, log handling, shared code |
| `checkpoints/*.npz` | Four mask sets, seven stage winners and `FINAL.npz`. All are byte-identical to the workspace originals |
| `experiments/` | Diagnostic and abandoned scripts, not part of the pipeline |

### What is needed

- **To verify the final score:** `best_chromosome.npy`, ESA's evaluator, the six maps, `coordinates.txt` and the pinned packages. `src/verify.py` is a convenience.
- **To repeat the method:** the code archive without `experiments/` and `checkpoints/`. This gives a new solution, not the delivered one.
- **To recover the exact solution:** only the saved vector will do (`best_chromosome.npy` or `checkpoints/FINAL.npz`).

### Files never delivered

These exist only in the temporary workspace and could be lost:

- Console logs in `logs/*.txt`, `logs/diverged/` and `logs/discarded/`.
- The per-run logs `logs/evals_*.csv`. Their rows are in the merged CSV, without the per-run row number.
- Intermediate results in `data/`, including `cand_fin3.npz` and the winners of unused runs.
- The pipeline test in `/home/claude/smoke` and its output in `/home/claude/smoke.log`.

Console output of many steps was never saved to a file and survives only in the conversation. This includes the simulator validation, gradient checks, expert tests, `d1`, `s2_0.006`, the ablations and the printed summary of the official ranking.

## 6. Completeness of the evaluation log

**Assessment:** the log is a large subset. It covers 26 runs from across the experiment, including abandoned and diverged ones, so it is not limited to the final algorithm. It does not contain every objective function evaluation.

### What the rows are

| Type | Rows | Comparable to the final score? |
|---|---|---|
| Official evaluator | 40 | Yes |
| Fast simulator, all 30 missions, no noise | 134,291 | Nearly (see section 3) |
| Candidates aborted early | 97,834 | No, partial scores |
| Single-mission screens | 112,225 | No, one mission |
| Training rollouts | 38,681 | No. Most cover 10 missions, many with noise |
| Imitation rollouts with expert help | 3,500 | No |
| Buffer pre-fill rollouts | 300 | No |
| Planner surrogates | 415 | No |
| Exact dynamics with search control instead of a network | 17 | No |
| **Total** | **387,303** | |

### What is missing

- **Official evaluations:** 13 of 53 completed ones, by a count from the conversation. These are example and simulator checks, checkpoint verifications, and the pipeline and package tests.
- **Fast-simulator diagnostics:** roughly 700 rollouts, reconstructed from the scripts. This includes 187 gradient-check rollouts with a shortened horizon. The exact number was not recorded.
- **Aborted checks in `ed1`:** 1,126. The console reported 13,449 full checks and the log holds 12,323.
- **The discarded first mask search:** 36 restarts are summarised in `logs/discarded/masks_seed1.txt`. A three-restart trial before it survives only in the conversation.
- **The last part of four stopped runs** (`s3`, `s3b`, `s3c`, `s5`): file timestamps suggest at most about two minutes each.
- **The pipeline test:** 4,352 rows, kept separately in the workspace.
- **Never counted:** simulations inside the teacher, about 25 beam searches, and planner estimates printed at the start of runs.

### Other cautions

- Full parameters were saved only for stage winners and the `fin3` candidates. Other rows have a hash and a short description, which is not enough to rebuild the vector.
- Replay updates create intermediate weights that were never evaluated, so they have no rows.
- The log's clock starts at 11:56:59, about 15 minutes after the task began.

## 7. Limitations affecting reproducibility

1. **The score can be checked, but the search cannot be replayed exactly.** The delivered vector gave 1.255735 under PyTorch 2.0.1 with NumPy 1.24.4 and under PyTorch 2.5.1 with NumPy 1.26.4, on the same machine [Chat]. The search used wall-clock limits, multi-threading and machine-specific compilation, so a rerun will differ.
2. **No version control.** Source files were edited in place, and the delivered code is their last state. Known differences from the code that produced the lineage:
   - `d1` compared 25 candidate turns. The delivered code compares 17.
   - `s2_0.006` predates the `nb` setting. Rerunning it now sends it through the affected beam code at depth 2, with one branching level.
   - The reset rule and the cap on update size were added after `s2_0.006`.
   - `reproduce.sh` gives `fin1` 600 s. The original ran for about 324 s.
3. **The full pipeline was never rerun.** Only a shortened version was tested, in 19 minutes, with an official score of 1.542124 [File: `/home/claude/smoke.log`]. The README's figure of about 3.5 hours for a full run is an estimate.
4. **No repeated trials.** Each configuration ran once, mostly with one seed. There are no variance estimates, and the ablations lasted only 60 to 120 s per arm. Differences between methods are indicative only.
5. **Selection on the benchmark itself.** The solution was tuned on the same 30 missions that define the score, and it is the lowest of 40 official results. This is legitimate for the competition but says nothing about performance on other terrain.
6. **Sensitivity to rounding.** Small numerical differences can change a mission by some steps. Another platform could give a slightly different score.
7. **Data provenance.** The maps came from ESA's GitHub repository, commit `fac5a6a8b9c1fe8b3105a7c959a76814bbd5e0f1`. The evaluator text matched the website's (ignoring line endings) and so did the coordinates. The maps were compared only by file size. `get_data.sh` does not pin the commit.
8. **Incomplete convergence of the dynamic programming.** Tests of the 2 px grid showed remaining changes of up to about 0.67 steps when the sweeps ended [Chat]. The value for `s4` and `s6` was not recorded.
9. **Adaptive process.** An AI model (Claude Opus 5.5) chose each next step from earlier results. These decisions were not automated or planned in advance, and their reasoning is only partly recorded.
10. **Timing.** The README's optimisation time (4 h 26 min) covers the intervals with logged rows. It excludes the setup of each run and the unlogged ends of stopped runs. The stated total (6 h 21 min) ends before the last package check and delivery.

**Hardware and compiler:** 2 cores of an Intel Xeon at 2.30 GHz, no GPU, g++ 13.3.0, Python 3.11.18.

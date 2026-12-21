# Retrospective report: ESA SpOC-4 "Luna Tomato Logistics" optimization experiment

Experiment date: 21 December 2026. All times are CET (Europe/Ljubljana). Workspace: `/home/claude/luna` (cloud VM). This report was written after the experiment ended. Producing it involved no optimization, no objective-function evaluation and no change to any experimental artifact; only read-only commands were used (`ls`, `wc`, `grep`, `stat`, `unzip -l`, `cmp`, version queries).

## 0. Scope, sources and conventions

**Sources used**
- The conversation transcript, including every tool command and its printed output.
- Files in the workspace: `src/` (development code), `runs/` (run outputs and logs), `deliverables/` (packaged code and results), and the zip `spoc4_luna_tomato_logistics.zip`.
- File-system timestamps (`stat`, birth and modification times).

**Labels used in this report**
- **[Verified]**: read directly from code, a log file or a printed tool output.
- **[Interpretation]**: my retrospective reading or explanation; plausible but not proven by a recorded artifact.
- **[Uncertain/unavailable]**: the information was not recorded, or cannot be established from the artifacts.

Numbers in the tables are [Verified] unless marked otherwise. Times written "≈" are reconstructed from the order of commands and from file timestamps, not logged directly.

**Score convention.** For Matching I/II the objective is the summed weight of the selected node-disjoint triples. For Trajectory Matching it is the delivered tomato mass in kg. The official evaluators return the negated value, and the leaderboard shows that negated value.

**Computing environment [Verified]**
- 2 vCPU Intel Xeon @ 2.30 GHz with AVX-512, 15 GB RAM, no GPU, Ubuntu 24.04, gcc 13.3.0.
- System Python 3.13.18 with numpy 2.5.3, scipy 1.18.1, highspy 1.16.1, ortools 9.15.6755. These were used for the matching scripts and the analysis.
- Conda environment `tools/mamba/envs/pk2`: Python 3.14.11, pykep 2.6, heyoka.py 7.15.0, numpy 2.3.5, scipy 1.18.1. Used for the official trajectory evaluator and for finalization.
- Eigen 3.5.0 (conda-forge, `tools/mamba/envs/eig`), used by the C++ trajectory optimizer.
- The versions were read after the experiment; no packages were installed or updated after the initial setup.

**Official material [Verified]**
- Challenge pages (About, Problems, three problem pages with leaderboards) were read with a web-scraping tool at about 15:34–15:36. The leaderboards were not re-read later.
- The repository `esa/SpOC4` was cloned (commit `e4276399b51852e6f1c08c2d0c133bd13f8f967a`, 2 Apr 2026) and contains the instance files.
- The shell could not reach `api.optimize.esa.int` (the proxy returned HTTP 403). The three evaluation scripts were therefore retrieved as page text with the scraping tool and saved unchanged in `official_eval/` (later copied to `deliverables/official_evaluators/`). SHA-256 prefixes: `trajectory_matching_udp.py` 6cdbec006a2bed47, `matching_i_udp.py` ebef2d69e5099e8d, `matching_ii_udp.py` 57070ac45958a410.
- The ESA-hosted Matching I and II instance files were compared with the GitHub copies by parsed tokens (whitespace-split lines) and found identical. **The trajectory data files (`Earth_orbits.txt`, `Moon_orbits.txt`, `LTL.txt`) were taken from GitHub and were never compared with the ESA-hosted copies [Uncertain].**

**Leaderboards as read at about 15:35 [Verified]**

| Problem | #1 | #2 | #3 | #4 |
|---|---|---|---|---|
| Matching I | −33,567.564 (anonymous1561) | −33,564.062 | −33,563.803 | −33,550.145 |
| Matching II | −73,805.590 (anonymous1561) | −73,800.306 | −73,798.601 | −73,725.963 |
| Trajectory Matching | −522,821.535 (anonymous2248) | −506,077.456 | −505,357.814 | −500,236.503 |
| Combined | 36 (anonymous1561) | 31.778 | 27.444 | 23.889 |

**Final results.** Scored with the unmodified official evaluators by `deliverables/verify_submissions.py` [Verified]:
- Matching I: **−33,567.564**. Identical to #1; the tie-break rule is not published.
- Matching II: **−73,865.754**. Better than #1 by 60.164.
- Trajectory Matching: **−509,964.133**. 400 transfers, shortest leg 0.0232 nondimensional time units (≈0.10 d), longest total transfer 175.07 d, bounds respected. This would rank 2nd.

---

## 1. Chronological summary of the approaches tried

M1 = Matching I, M2 = Matching II, T = Trajectory Matching.

| Time | Problem | Approach or change | Recorded outcome | Source |
|---|---|---|---|---|
| 15:33:58 | all | Start (`.t_start` = Unix 1797863638.19) | – | `.t_start` |
| 15:34–15:37 | all | Read the challenge pages and evaluators, cloned the repository, verified the matching instances (ESA host blocked from the shell) | – | transcript |
| ≈15:36–15:38 | all | Built the conda env `pk2` (pykep 2.6 + heyoka.py): pip only offered pykep 3, whose API differs from what the evaluator uses | Created in 73.8 s | transcript |
| 15:37–15:47 | M1, M2 | LP relaxation with the HiGHS simplex (`src/lp0.py`) | M1: LP 34,120.53 in 519.8 s. M2: not finished within 600 s, stopped | transcript |
| ≈15:40–15:48 | T | Data analysis: orbit families, rate-matrix classes, depot-capacity analysis (`/tmp/dassign.py`), an energy-budget model of plausible scores (`/tmp/budget.py`), and later a first network model | 148 of 400 Moon orbits stay rate-limited even with 100-day transfers. Budget model: 485k–557k depending on the assumed C3 values | transcript |
| 15:49 | M1 | Simulated annealing (SA), single-triple insertion moves (`src/sa_match.cpp`); temperature tuning, then a long run of 2,000,000 sweeps with T 1.2→0.25 | 33,387.721 (589 s) | `runs/m1/sa.out`, `runs/m1/log.csv` |
| 15:57 | T | Random backward search Moon→Earth in the bicircular model (BCP), AVX-512 DOP853 (`src/search.cpp`), 30 s per lunar-orbit class | 38,444–42,299 trajectories/s | transcript |
| 16:00 | T | Single-shooting trust-region SQP (`src/nlp.hpp`, `src/tnlp.cpp`) | 0 of 12 seeds converged within 60 iterations | transcript |
| 16:03–≈16:20 | T | Multiple-shooting NLP with an exact-Hessian trust-region SQP (`src/ms.hpp`), then a feasible-path step | First version: 0 of 15 converged in 80 iterations. Feasible-path version: 2 of 15 converged (21 and 37 iterations); the rest improved but hit the limit | transcript |
| ≈16:20 | M1 | Large-neighbourhood search (LNS) sub-problem test: HiGHS MIP vs CP-SAT (`src/lns_test.py`) | Same optima. With 12,004 free triples: HiGHS 5.16 s, CP-SAT 54.12 s | transcript |
| 16:39–≈17:05 | M1 | Adaptive LNS with exact HiGHS sub-problems (`src/match_lns.py`); then diversified neighbourhoods | 33,387.721 → 33,467.170 (40 iterations, ≈860 s). Diversified: 33,474.463 (519 s) | `runs/m1/lns1.*`, `lns2.*` |
| ≈16:45 | T | MAP-Elites backward search (`src/search2.cpp`) plus multiple-shooting refinement of the elites (`src/refine.cpp`) | Low-lunar-orbit class: 5,776,207 trajectories in 240 s. Refined: 749 LEO-departure and 228 GEO-departure low-lunar-orbit solutions, 301 elliptical, 303 circular | transcript, `runs/tr/r_*.sols` |
| ≈16:50 | M1, M2 | LP solved with PDLP; dual bound and reduced costs (`src/lp1.py`); reduced-cost filter files `alive*.txt` | M1 bound 34,120.56 (3.2 s). M2 bound 75,360.05 (15.3 s) | transcript, `runs/m*/rc.npy` |
| ≈16:55 | M1 | Full MIP (HiGHS) on the 12,878 triples with reduced cost > −0.3 (`src/full_mip.py`) | No improvement over 33,468.388 in 420 s; dual bound 34,119.98 (gap 1.95%) | `runs/m1/fm1.sol.log` |
| ≈17:00–17:20 | M1 | Filtered SA; exact union-MIP merging of solution pools (`src/merge.py`); partition-crossover annealing, PX-SA (`src/pxsa.cpp`); compound-move SA, SA2 (`src/sa2.cpp`); compound moves plus partition crossover, PX-SA2 (`src/pxsa2.cpp`); long SA2 run | Union merge: small gains (e.g. 33,381.569→33,395.454); unions of 4+ solutions not solved in 60 s. PX-SA 33,463.102 (120 s). SA2 33,447.848 (22 s) and 33,503.614 (200 s). PX-SA2 **33,521.081** (120 s). SA2 over 1,200 s: 33,501.837 | transcript, `runs/m1/*.csv` |
| 17:14–17:34 | T | E–L–D assignment model (`src/model.py`, `src/mkpairs.py`); continuation-based pair solver (`src/retarget.hpp`, `src/pairs.cpp`), pass 1 | Model total 507,713. Pass 1: 240 pairs solved in the first 590 s plus the rest in a second run | `runs/tr/p1.out`, `p1b.out` |
| ≈17:35–17:50 | T | Third-impulse insertion at the primer-vector maximum (`src/third.cpp`); MAP-Elites for the 7.5 kg/day class; long-duration searches | Third impulse: +2,190.7 kg over 21 pairs. Searches of 700 / 400 / 400 s: 16,534,856, 10,063,950 and 10,268,882 trajectories | transcript, `runs/tr/s2_*.txt` |
| ≈17:40 | M1 | Odd-set cutting planes (`src/oddcut.cpp`, `src/cutlp.py`); backbone memetic search (`src/memetic.py`); pairwise backbone crossovers (`/tmp/tx.py`) | Bound 34,120.63 → 34,110.10. Memetic: no improvement over 33,521.081 in 360 s. Crossovers: one gain, 33,503.614→33,507.318 | transcript, `runs/m1/mem.csv` |
| ≈17:55 | M1 | Parallel tempering with crossover, 24 replicas (`src/pt.cpp`) | 33,465.768 (240 s) | `runs/m1/pt.csv` |
| 17:59–≈18:10 | M1 | Tree-block Gibbs annealing (`src/tree.cpp`); schedule tuning | 33,497.109 from scratch in 40 s. Best mean over 3 runs: 33,493.6 (T 1.2→0.3) | `runs/m1/tree.csv` |
| 18:06–18:09 | T | Refinement of the long-duration elites | 322 / 320 / 319 / 159 solutions; low-lunar-orbit X ≈ −0.063 km/s (old unit convention) | `runs/tr/r2.out` |
| 18:10–≈18:30 | M1, M2 | 500 s tree-sampler runs; PX-SA2 polish; LNS | M1 33,526.081 → **33,536.688** after polish (LNS: no further gain). M2 73,551.231 | `runs/m1/T.out`, `runs/m2/T.out` |
| 18:12–18:47 | T | Inclination-dependent front model (`src/mkpairs2.py`, assignment "a2"); pass 2 with `src/pairs2.cpp` (2/3-impulse finishing) | 367 pairs, total 472,179.8 (`src/summ.py`) | `runs/tr/p2.out` |
| ≈18:15 | M1 | Faster tree sampler (`src/tree3.cpp`) plus crossover (`src/px3.cpp`) | No improvement over 33,536.688 in 200 s | `runs/m1/px3.csv` |
| ≈18:35–18:40 | T | First finalization with heyoka and official validation (`src/finalize.py`) | 5 of 10 test transfers rejected; cause diagnosed (see §3, D7). Code switched to the evaluator's unit convention; archive converted (`src/convert.cpp`). Re-test: 10 of 10 accepted | transcript |
| 18:42–19:00 | M1 | Backbone evolutionary annealing: tree sampler plus crossover (`src/bbea.py`) | **33,541.224** (generation 18) | `runs/m1/ea1.out`, `runs/m1/ea/` |
| 18:49 | – | Worker restart #1; running processes survived | – | transcript |
| ≈18:52–19:00 | T | Secant predictor in the continuation; duration-stratified seed selection; updated fronts (assignment "a3") | 3 previously failed pairs solved; model total 511,030 | transcript |
| ≈19:00–19:21 | T | Pass 3 | 399 pairs, total 508,800.8 | `runs/tr/p3.out` |
| ≈19:05–19:35 | M1 | Optimized sampler (`src/tree4.hpp`); island run with short generations (`runs/m1/is2`) | 33,536.761 after 1,500 s (no new best) | `runs/m1/is2.out` |
| ≈19:10–19:36 | T | Official assemblies: final0, final1; improved finalization plus redundant-impulse removal (`src/reduce.cpp`); final2 | final0 −489,868.552 (386 accepted, 14 rejected, partial archive). final1 −502,288.615 (393, 7 rejected). Reduction collapsed 21 of 169 three-impulse solutions. final2 **−508,695.685** (399 accepted) | transcript |
| ≈19:21–19:43 | M2 | Backbone evolutionary annealing on M2 | Stopped during initialization (best initial member 73,534.257) | `runs/m2/ea1.out` |
| 19:39 | M1, M2 | Reinforced belief propagation (BP), scalar code (`src/bp.cpp`) | M1: 33,525.624 in 1.25 s; up to 33,555.693 in 41 s. M2: first batch 73,641.913 (3.4 s), 73,745.176 (17.3 s), 73,772.926 (34.3 s) | transcript (not logged to file) |
| 19:53 | M1, M2 | AVX-512 BP (`src/bp2.cpp`); rate and temperature tuning | M1 (300k iterations, T 0.45, rate 1e-5, filtered rc > −2.5): mean 33,553.2, max 33,559.226, 12.9 s per run. M2 (T 0.85, rate 1e-5): mean 73,816.3, max **73,826.694**, 16.7 s per run | transcript, `runs/m2/bp.csv` |
| ≈20:04–20:13 | M1, M2 | Pools of independent BP solutions | M1 best 33,558.964; M2 best 73,825.084 | `runs/m1/pool2.out`, `runs/m2/pool2.out` |
| ≈20:13–≈20:30 | M1, M2 | Evolutionary BP with fixed parent backbone, BP on the rest, crossover polish, union MIP (`src/bpea.py`), filtered triples | M1 33,559.083; M2 **73,827.470** | `runs/m*/bpea*` |
| ≈20:18 | T | Approximate ceiling analysis (`src/bound.py`) | 518.8k–526.4k depending on assumptions (see §8) | transcript |
| 20:20 | M2 | First packaged matching solver; test run | 73,807.394 in 107 s (filtered setting) | transcript |
| ≈20:25–20:33 | M1 | Effect of the reduced-cost filter on BP; identical BP settings: T 0.45, rate 1e-5, damping 0.3, noise 0.02, 5 runs each | Cut 1.0: mean 33,525.8. Cut 4.0: mean 33,552.0. No filter: mean 33,556.4, max 33,561.548 | transcript, `runs/m1/bp.csv` |
| 20:35–21:12 | M1 | Evolutionary BP on all triples ("bpeb"); additional BP pools with a temperature ramp (`src/bp3.cpp`, T 0.3→0.8) | 33,561.982; then single BP runs 33,564.315 (seed 9209) and **33,566.657** (seed 9312), absorbed into the pool | `runs/m1/bpeb.out`, `runs/m1/bp.csv` |
| 21:12–21:31 | M1 | Two cooperating evolutionary-BP processes ("bpec") | No improvement over 33,566.657 | `runs/m1/bpec1*.out` |
| 21:22 | T | Packaged trajectory solver written | – | `deliverables/trajectory/` |
| ≈21:32–21:38 | M1 | Incumbent-biased BP: weight bonus ε on the triples of 33,566.657 (`bp3` with environment variables EPS and BIAS) | ε = 0.02–0.2: all 30 runs returned 33,566.657 exactly. ε = 0.002–0.01: 42 runs, max **33,567.322** (seed 31404, ε 0.01, noise 0.1) | transcript, `runs/m1/bp.csv` |
| 21:38:50–21:56 | M1 | Iterated biased BP plus union-MIP recombination (`src/bpbias.py`), 2 processes sharing a pool directory | 33,567.358 (10 s), 33,567.446 (46 s), **33,567.564** (103 s; `runs/m1/bias/best_1.sol` written 21:40:33). No further gain before the processes were stopped | `runs/m1/bias*.out` |
| ≈21:46–21:56 | M2 | BP on all triples with temperature ramps (13 runs) | Best **73,850.040** (seed 103, T 0.6→1.0) | `runs/m2/pool3.out`, `runs/m2/bp.csv` |
| 21:56–≈22:20 | M2 | `bpbias.py` on M2 (2 processes) | 73,865.591 (158 s), **73,865.754** (195 s; `best_1.sol` written 21:59:22); no gain up to the last report at 1,368 s | `runs/m2/bias*.out` |
| 22:05 | – | Worker restart #2; processes survived. A previously paused search (`e3_llo`) was resumed; `e3_B` ran afterwards | e3_llo: 3,866,224 trajectories. e3_B: 12,162,902 | `runs/tr/s3_*.txt` |
| ≈22:06–22:24 | T | New refinement (261 solutions); re-assignment from achieved values plus a regression model (`src/reassign.py`, 117 pairs); pass 5 (`src/pairs3.cpp`, 22:08–22:19); final assembly | Predicted 510,741. Final3 **−509,964.133**, 400 transfers accepted, 0 rejected | `runs/tr/p5.out`, `runs/tr/final3.json` |
| 22:24–22:38:39 | all | Official re-verification, log consolidation, documentation, tests of the packaged code, zip | M1 packaged test: 33,561.272 (226 s). Trajectory smoke test: −476,665.194 (381 transfers, 19 rejected). Zip written 22:38:39 | transcript |

---

## 2. The final optimization algorithms

The final submissions were not produced by one program run start to finish. They came from a sequence of development scripts, run and steered by hand, whose stages fed one another through solution files. §2.1 and §2.3 describe what actually produced the submitted solutions. §2.2 and §2.4 describe the packaged programs and how they differ.

### 2.1 Matching I and II: the procedure that produced the submitted solutions

**Representation.**
- A solution is a set of node-disjoint triples. Nodes are the three dimensions with offset ids.
- C++ annealers and the MIP code use integer weights in thousandths, so arithmetic is exact. BP uses float32 weights in the original units (0–10).

**Lineage of the submitted solutions [Verified from logs and pool-directory contents].**
- Every member of the final pools (`runs/m1/pool2/`, `runs/m2/pool3/`, `runs/m2/pool2/`) came from BP runs, BP-based evolution, or biased BP. No annealing or LNS solution was in these pools.
- M1 chain:
  - BP run seed 9312 (`bp3`, T 0.3→0.8, all triples): 33,566.657.
  - Weakly biased BP run seed 31404 (ε 0.01): 33,567.322.
  - `bpbias.py` merges: 33,567.358 → 33,567.446 → 33,567.564. The last came from a BP run biased toward the 33,567.446 solution (ε 0.015, noise 0.2, T 0.3→0.6; BP result 33,567.099), followed by union-MIP recombination.
- M2 chain:
  - `bpea` on filtered triples: 73,827.470.
  - BP on all triples, seed 103: 73,850.040.
  - `bpbias`: 73,865.591, then 73,865.754 (BP with ε 0.01, noise 0.2, T 0.6→1.0, then merge).

**(a) Core search operator: reinforced belief propagation (`src/bp3.cpp`, binary `bin_bp3`) [Verified from code]**

Factor graph: one binary variable x_t per triple, and an "at most one selected" factor per node.

*Initialization*
- Node-to-triple messages g are uniform random in [0.5, 1.5].
- H = 0.
- F_t = W_t + noise·(U − 0.5) + ε·[t ∈ bias solution]. The ε term is used only when the environment variables EPS and BIAS are set.

*Per iteration k*
1. For each triple: H_t = F_t − Σ_{v∈t} g_{v→t}.
2. Reinforcement: F_t = W_t + ρ_k·H_t, with ρ_k = 1 − (1 − r)^k.
3. For each node v and each incident triple t, form h_{t'} = H_{t'} + g_{v→t'} for all incident triples t', then:
   - New message: q = T·log(1 + Σ_{t'≠t} exp(h_{t'}/T)), computed exactly by prefix and suffix sums. The exponent is clipped at 80. With T ≤ 0 this becomes the max-sum rule.
   - Damping: g ← 0.3·g_old + 0.7·q.
4. Temperature schedule (bp3 only): T_k = T0·(T1/T0)^{min(1, ρ_k/0.5)}, updated every 50 iterations. `bp2` used a constant T.

*Decoding*
- Every 200 iterations once ρ > 0.3, and at the last iteration: take triples with H_t > −2, sort by H descending, add greedily if disjoint, and keep the best weight.

*Stopping*
- Iteration cap (400,000 in `bpbias.py`, 1,000,000 in the pool runs), or 12 consecutive identical decoded weights after ρ > 0.5.
- With r = 1e-5, every logged run stopped at iteration 69,399. This is the first decode at which the stability rule can fire after ρ exceeds 0.5.

*Implementation*
- Nodes are grouped by degree into blocks of 16 (AVX-512 lanes); triple fields are read with gathers; libmvec SIMD exp/log; locality-preserving relabelling of node ids (`src/tree4.hpp`).

**(b) Pool construction [Verified]**
- Independent BP runs with several settings (filtered and unfiltered triple sets; T 0.2–1.0, ramps to 0.6–1.5; rate 5e-6 to 3e-5; noise 0.02–0.3).
- Evolutionary BP (`src/bpea.py` in its successive versions "bpea", "bpeb" and "bpec"):
  - Choose k parents, k ∈ {2,2,3,3,4,5,6} in the last version. The first parent is rank-biased (index ⌊n·u^1.5⌋).
  - Fix the triples that all parents share.
  - Run BP on the triples that touch no fixed node.
  - Polish briefly (1–2.5 s) with partition-crossover annealing (`src/pxsa2.cpp`; see (d)). In these runs the polish used the rc > −2.5 filtered triple file (`alive2.5.txt`) even after BP itself had switched to all triples.
  - Recombine exactly with the first parent (union MIP, 5 s).
  - Insert into the pool if the solution is better than the worst member, subject to a diversity threshold: 24 triples in bpea/bpeb, 60 in bpec.

**(c) Final stage: incumbent-biased BP with exact recombination (`src/bpbias.py`) [Verified from code]**

*Initialization*
- All `*.sol` files in the pool directory (M1: `runs/m1/pool2`, 337 files; M2: `runs/m2/pool3`, 14 files), plus files that sibling processes write to the shared working directory.
- The pool is sorted by weight and truncated to 40.

*Each iteration*
1. Pick a bias target b = pool[min(n−1, ⌊Exp(0.7)⌋)], i.e. mostly one of the top few solutions.
2. Draw the parameters:
   - ε ∈ {0.004, 0.006, 0.008, 0.01, 0.012, 0.015}
   - noise ∈ {0.02, 0.05, 0.1, 0.1, 0.15, 0.2}
   - (T0, T1): M1 ∈ {(0.3,0.8), (0.3,0.8), (0.4,1.0), (0.3,0.6)}; M2 ∈ {(0.6,1.0), (0.85,0.85), (0.5,1.2)}
3. Run BP on all triples: rate 1e-5, damping 0.3, iteration cap 400,000.
4. Recombine the BP result s with b and with 3 randomly drawn pool members, one after another. Each step solves a HiGHS MIP over the union of the two triple sets (binary variables, ≤1 per node, maximize integer weight, warm start from the better solution, mip_rel_gap 0, mip_abs_gap 0.9 thousandths, time limit 4 s, 1 thread). The result is kept only if strictly better.
5. Add s and the merged result to the pool if they are new and better than the worst member, and write them as pool files that the other process can read.

*Stopping*
- Wall-clock limit: 1,800 s (M1) or 1,500 s (M2).
- In practice: M1 process 2 was killed at about 21:46 and M1 process 1 at about 21:56 (SIGTERM traceback in `runs/m1/bias1.out`). M2 process 2 was killed at 22:05; M2 process 1 ran to its time limit.

**(d) Partition-crossover annealing (`src/pxsa2.cpp`, packaged as `matching/src/partition_crossover.cpp`) [Verified from code]**
- *Compound move:* force a random triple in, evict its ≤3 conflicting triples, greedily refill the freed nodes with the heaviest compatible triples (≤6 additions), and accept by Metropolis on the total change.
- *Crossover:* a copy of the incumbent is re-annealed. The connected components of the symmetric difference, joined through shared nodes, are independent, so each component's better side is kept (components with gain ≥ 0 are accepted).
- *Parameter control:* a bandit chooses (reheating temperature from 6 geometric levels between T_lo and T_hi; sweeps ∈ {10, 30, 100, 300, 1000}) using reward per second with decay 0.97 and 15% random choices.

**Constraint handling [Verified].**
- Feasibility is maintained by construction: occupancy arrays in the annealers, disjoint greedy decoding in BP, ≤1-per-node constraints in the MIPs.
- Validity checks exist in the C++ (`valid()`), in Python (`assert`), and finally in the official evaluator.

### 2.2 Matching: packaged solver `deliverables/matching/solve_matching.py` and how it differs

**Stages [Verified from code]**
1. PDLP LP (bound and reduced costs; by default all triples are kept, `--rc-cut` default 1e9).
2. Pool of independent BP runs for 40% of the time budget.
3. Evolutionary BP for 35% of the remaining time.
4. Incumbent-biased BP with union MIP for the rest.
5. Official evaluation and JSON export.
- Kernels: `matching/src/reinforced_bp.cpp` (derived from `src/bp3.cpp`, adds a log row per decode) and `partition_crossover.cpp`.

**Differences from the experiment [Verified]**
- One process instead of several cooperating ones.
- The pool is built from scratch.
- Pool diversity threshold 24 instead of 60 in the final evolutionary version.
- BP iteration cap 1,000,000 instead of 400,000 (no practical effect given the stopping rule).
- The evolution draws temperatures from the problem's (T0, T1) list instead of the experiment's separate T and T1 lists.
- Partition-crossover polish uses the same triple set as BP; the experiment used the filtered file.

**Tests of the packaged program [Verified]**
- M1 with the final version: 33,561.272 in 226 s.
- M2: tested only with an earlier version (filtered triples, no biased-BP stage): 73,807.394 in 107 s. **The final version was not tested on M2 [Verified absence].**

### 2.3 Trajectory Matching: the procedure that produced the submitted solution (final3)

**Evaluator interface [Verified from evaluator code]**
- 400 rows of 21 numbers: e_id, l_id, d_id, t0, state, ΔV0, ΔV1, ΔV2, T1, T2.
- Per row:
  - The initial state must have the Earth orbit's (a, e, i). The Moon-orbit state after ΔV2 must have the Moon orbit's (a, e, i). Tolerance 1e-6, with a in units of L.
  - No impact with the Earth (radius + 99 km) or the Moon (radius + 30 km), detected by heyoka events.
  - Mass m = 5000·exp(−ΔV/(311·g0)) − 500; delivered amount min(m, (200 − ΔT)·c_ld).
- Each e, l and d may be used at most once.
- The evaluator does not check the sign of T1 and T2 (their lower bounds are −maxsize/2).
- The orbit-element conversion uses SI gravitational parameters with the L, V units, which is 0.256% inconsistent with the dynamics' (1−μ, μ) (see §3, D7).

**Unit and metric used internally**
- X = ΔV_total − dvref, in km/s.
- dvref = a tangential periapsis burn from the Earth orbit to C3 = −2 km²/s² plus a tangential periapsis capture from C3 = 0 into the Moon orbit (`src/solio.hpp`).

**(a) Initialization: MAP-Elites backward search (`src/search2.cpp`) [Verified from code]**

*Sampling*
- A random Moon orbit from the class file; C3 at the Moon uniform in [C3_lo, C3_hi]; Ω and ω uniform; arrival epoch uniform over the Sun's synodic period 2π/|ω_s|.
- Start at periselene with a tangential speed matching C3, then integrate backwards in the BCP.
- Integrator: DOP853 (SciPy coefficients), 8 trajectories per AVX-512 vector, rtol 1e-9, atol 1e-10, |h| ≤ 0.3.

*Mutation of elites*
- Used with probability 0.7 once more than 5 bins are filled.
- An elite is chosen rank-biased within a random bin. Gaussian perturbation of C3 (×0.3), Ω, ω and t_f with σ = 10^(−4+3.5u). The elite's Moon orbit is kept with probability 0.7.

*Per-trajectory termination*
- Duration > dt_max; distance from Earth > 5 L; more than 800 accepted or 1,500 total steps; Moon or Earth impact (osculating periapsis test).
- When a backward-approaching perigee lies in the LEO band (< 8.4×10⁶ m) or the GEO band (41.8–43.2×10⁶ m), the time to perigee (Kepler), C3_E, r_p and inclination are computed, and the record is kept if Δt ≤ dt_max and i < 90°.

*Archive*
- Bins: Δt in 4-day steps (46) × inclination in 10° steps (9) × {LEO, GEO}. Up to PB records per bin, ranked by J ≈ X.
- Budgets and C3 ranges used:
  - First runs: 240 s (low lunar orbit), 150 s (elliptical, circular), C3 ∈ [−0.25, 0.9], PB 60.
  - 7.5 kg/day class: 240 s, dt_max 64 d, PB 100.
  - Second runs: 700 / 400 / 400 s, C3 ∈ [−0.3, 0], dt_max 186 d, PB 80.
  - Third runs: 900 s (paused for most of it, see §3) and 500 s, PB 120 / 160.

**(b) Local optimization: multiple-shooting NLP (`src/ms.hpp`, `src/nlp.hpp`) [Verified from code]**

*Unknowns*
- Departure angles (Ω, ω, ν), ΔV0, arrival angles (Ω, ω, ν), ΔV2, t0, T1, and for 3 impulses T2 and ΔV1, plus 6-dimensional interior node states.
- Because the end states are generated from (a, e, i) with free angles, the evaluator's (a, e, i) conditions hold by construction.

*Constraints*
- Continuity defects at every node (ΔV1 is added at the junction node), plus optionally a fixed total duration or the capacity equality ΔV = ΔV_cap(T), where m(ΔV) = (200 − T)·c.

*Objective*
- |ΔV0| + |ΔV2| + √(|ΔV1|² + ε²) − ε, with ε = 1e-5 for 2 impulses and 1e-3 then 3e-5 for 3 impulses.
- In capacity mode the objective is 0.05·T instead.

*Propagation and node placement*
- DOP853 with variational equations (state-transition matrix plus time sensitivity), rtol 1e-11.
- A new node is placed when the scaled STM norm exceeds 40 or the segment exceeds 5 time units (≈21.7 d).

*Solver*
- Composite-step trust-region SQP: a minimum-norm normal step (≤0.8Δ) plus an exact reduced trust-region subproblem solved by eigendecomposition.
- Exact Hessian: analytic for the objective; for the constraints, by finite differences of the STM-based gradients, 8 local variables per segment.
- Variable scaling.
- When ‖c‖ < 1e-6, a feasible-path step (SQP step followed by up to 7 minimum-norm Newton restorations).
- Second-order correction; acceptance ratio 0.05; Δ ×2.5 / ×0.4 / ×0.45 on rejection.
- Impact guard: a trial is rejected if the minimum osculating periapsis < 1.0003 × the impact radius.
- Termination: ‖c‖ < tolc (1e-9 to 1e-10) and KKT < tolg (1e-6 to 1e-7), or Δ < 1e-8, stall, or the iteration limit.

**(c) Seeds to solutions (`src/refine.cpp`) [Verified]**
- The top K elites per 5-day bin are propagated back to near perigee (Newton on r·v = 0).
- A circular Earth orbit is built at that radius and inclination (so refined solutions carry e_id = −1).
- The nodes are meshed and the NLP is solved: 30–40 iterations, kept if ‖c‖ < 1e-7.

**(d) Transfer to assigned orbit pairs (`src/retarget.hpp`, `src/finish.hpp`, `src/pairs3.cpp`) [Verified from code]**

*Seed selection per pair (e, l, rate c, D_max, mode)*
- Archive solutions in the same departure group (GEO or not) with Δt ≤ D_max + 6, ranked by estimated delivered value plus penalties:
  - 0.015 km/s per radian of inclination mismatch at each end
  - 0.004 km/s per 10⁶ m of Earth r_p mismatch
  - 0.008 km/s if the Moon e differs by more than 0.2
  - 0.008 km/s if the Moon r_p differs by more than 0.5×10⁶ m
- Plus U[0, 6] kg of noise.
- Mode-1 pairs (the 7.5 kg/day class) interleave seeds from three duration strata (< 36, 36–50, > 50 d).
- Near-duplicates are skipped (Δt within 0.8 d and Sun phase within 0.12 rad). K = 8 seeds were used in pass 5.

*Continuation*
- Homotopy in (r_p, e, i) of both orbits.
- Predictor: the secant on the full unknown vector, or, before two successes, swapping the orbits while keeping the post-burn velocities.
- Corrector: up to 9 Newton steps (tolerance 1e-8) plus 3 SQP iterations.
- Step size ×2 on success, ×0.35 on failure; remesh after 3 failures; abort if Δs < 0.003 or after more than 40 steps.

*finish()*
1. Minimize ΔV with T ≤ D_max + 20.
2. If T > D_max, continue to D_max in fixed-duration steps of 3 d.
3. If the mass exceeds the depot capacity, reduce the duration step by step (1 d, ×1.5 on success, halve on failure, minimum 0.03 d, at most 30 steps) until the mass falls below the capacity, then solve the capacity-equality problem.

*Third impulse*
- If the minimum-ΔV solution has 2 impulses and c > 4, the multiplier-based primer magnitude is computed at the interior nodes.
- If it exceeds 1.01, the trajectory is split at that node with ΔV1 along the primer direction, of 0.003 or 0.03 nondimensional velocity units (≈3.1 or 30.7 m/s), and re-finished.
- Three-impulse solutions with |ΔV1| < 12 m/s are collapsed back to 2 impulses if they lose less than 0.03 kg (`reduce3`, also `src/reduce.cpp`).

*Logging*
- Every converged candidate is written to `*.sols.csv`. This was only implemented in `pairs3`, i.e. pass 5.

**(e) Combinatorial layer [Verified]**

*Pass 5 assignment (`src/reassign.py`)*
- Achieved delivered value for already-solved (e, l) pairs, with nominal class rates of 3.5 / 7.5 / 17 / 60 kg/day.
- For unsolved pairs, a ridge-regression model of the effective ΔV, fitted per (Moon-orbit type, rate class, departure group) on features of the departure and arrival inclinations and the Earth periapsis radius, with outlier trimming, minus a 1.5 kg margin.
- Hungarian assignment of E to L. The 117 pairs whose model value exceeded the achieved value were written to `runs/tr/a5_pairs.txt`, with D_max set by rule: 200 − m/c for rate classes ≥ 17 kg/day, 75 d for 7.5 kg/day, 8 d for 3.5 kg/day.

*Final assembly (`src/assemble.py`)*
- Candidates: all solutions in `arch4.sols` and `p5r.sols` (958 distinct (e, l) pairs had at least one candidate).
- 20 alternating iterations of Hungarian E–L assignment and Hungarian L–D assignment; the best model total (509,967.118) is kept.
- For each Moon orbit, the top 4 candidates by value are tried in finalization; the first that passes `udp._validate_transfer` is used.

**(f) Finalization (`src/finalize.py`) [Verified from code]**
- Uses the evaluator's own heyoka set-up: `taylor_adaptive`, tol 1e-16, same impact events.
- *2-impulse inputs:* the initial velocity is adjusted by Newton iteration to hit an interior node position (the node nearest 60% of the flight, among up to 5 between 10% and 95%). A mid-course velocity is then solved to hit the arrival position on the target orbit (tolerance 3e-10 L ≈ 0.12 m, ≤ 10 iterations).
- *3-impulse inputs:* the same, using the junction node.
- *Arrival burn:* recomputed analytically so that the post-burn state has exactly the target (a, e, i). The radial sign and orbital plane are chosen nearest to the NLP solution.
- *Acceptance of a 2-impulse split:* miss < 0.2 m and mid-course impulse < 1 mm/s.
- *Consequence:* every final row has a non-zero ΔV1 slot. For converted 2-impulse transfers it is tiny: 1e-8 to 9e-6 m/s on the transfers inspected. This was not checked for all 400 [Uncertain].

**Constraint handling summary [Verified]**
- (a, e, i): by construction, plus the analytic final burn.
- Continuity: multiple-shooting defects, then the shooting correction in finalization.
- Impacts: guards in the NLP and the official event check.
- Uniqueness of e, l, d: assignment.
- Durations: T1, T2 > 0 enforced in the NLP. final3's shortest leg is 0.0232 (positive). The development `assemble.py` had no explicit non-negativity check; the packaged copy adds one.
- Capacity: through the objective's min() and the capacity mode.

**Stopping criteria [Verified]**
- Every component has fixed time or iteration budgets (above).
- The number of passes (1, 2, 3, 5; "pass 4" was only a 17-pair test) and the moment to stop were decided by hand. There was no convergence criterion at the level of the whole experiment.

**How final3 was built [Verified]**
- Pass 1 (pair file from `mkpairs.py`) and pass 2 (assignment a2) were run with an older code version in the old unit convention. Their solutions and the refinement archives were converted (`arch2.sols`).
- Pass 3 used assignment a3 and the secant predictor. Its results were reduced (`p3r.sols`) and merged (`arch4.sols`).
- Pass 5 used `reassign.py`, with seeds from `arch5.sols` = arch4 plus `r3_llo.sols`.
- The final assembly used arch4 plus p5r.

### 2.4 Trajectory: packaged solver `deliverables/trajectory/solve_trajectory.py` and how it differs

**Stages:** search (4 classes in parallel) → refine → pair passes (each pass's output becomes the next pass's "current" file) → reduce → assemble and official evaluation.

**Differences from the experiment [Verified]**
- Pairs are chosen with the parametric front model only (`model.write_pairs`, which corresponds to assignment a3). **`src/reassign.py` and `src/summ.py`, used for the final pass, are not in the package.**
- All passes use the final code version; the experiment mixed versions.
- The search budgets are parameters.

**Smoke test [Verified]:** 30 s per class, 3 elites per bin, 1 pass, 2 seeds per pair: −476,665.194 with 381 accepted transfers in 668 s.

---

## 3. Principal difficulties and the changes made in response

| # | Difficulty (evidence) | Observable response |
|---|---|---|
| D1 | Shell access to `api.optimize.esa.int` refused (HTTP 403 in the proxy diagnostics) | Evaluators retrieved via the scraping tool; instance files taken from GitHub; Matching I/II compared with the ESA-hosted copies (identical); trajectory data files not compared |
| D2 | The evaluator uses the pykep 2 API (`pk.ic2par`, `pk.EARTH_RADIUS`, `pk.SEC2DAY`); pip only offered pykep 3.x | micromamba conda environment with pykep 2.6 and heyoka.py 7.15.0 (Python 3.14.11) |
| D3 | HiGHS simplex too slow for the LP (M1 520 s; M2 > 600 s) | Switched to PDLP (3.2 s / 15.3 s) |
| D4 | Exact MIP intractable: integrality gap ≈550 (M1); MIP on 12,878 triples made no progress in 420 s; odd-set cuts closed only ≈10 of the bound | Exact solving limited to sub-problems (LNS, union of 2–4 solutions) |
| D5 | Local-search plateaus. Symmetric differences between good M1 solutions: 1,452–2,354 triples (PX-SA pool); 643–1,211 triples per side (BP pool). The exact optimum over the union of two parents usually equalled the better parent: 5 of 6 tests in `/tmp/tx.py`, 10 of 14 in `/tmp/tx2.py` (the 4 gains in the latter were ≤ 0.6) | Succession of methods (§1); step change with reinforced BP |
| D6 | Trajectory NLP convergence: single shooting did not converge; the penalty trust region rejected most steps | Multiple shooting with adaptive nodes; feasible-path SQP with Newton restoration; second-order correction |
| D7 | Official validation rejected 5 of 10 finalized transfers: misses up to 3×10¹⁰ m, or corrections of hundreds of m/s. Cause: the evaluator converts elements with SI GMs and the L, V units, a 0.25570% mismatch with the dynamics' (1−μ, μ) (ratio computed 1.0025570) | `nlp.hpp` switched to the evaluator's GMs (`gEo`, `gMo`); archive converted (`convert.cpp`); re-test: 10 of 10 accepted with corrections of about 1e-6 m/s. About 10 m/s per LEO departure was gained (computed, 0.128% speed difference) |
| D8 | Continuation to circular lunar orbits (7.5 kg/day class) failed or needed tiny steps (debug run `src/dbg.cpp`: Δs ≈ 0.02 per accepted step) | Secant predictor on the full unknown vector; three failed pairs solved |
| D9 | The pair solver chose 58-day families for some 7.5 kg/day pairs, although 31/41-day families were competitive | Seed selection stratified by duration |
| D10 | Finalization rejected 3-impulse transfers (final1: 7 rejected) | Newton on ΔV0 to hit an interior node, then a mid-course correction; `reduce3`. final2: 399 accepted, 1 rejected (pair (309, 143)); final3: 400 accepted |
| D11 | The LP reduced-cost filter, used to speed up the matching heuristics, degraded BP (§1, 20:25) | BP and biased BP run on all triples |
| D12 | BP pools saturated; the incumbent is a strong fixed point (ε ≥ 0.02 always returned it) | Weak bias (ε 0.004–0.015) plus noise plus exact recombination |
| D13 | Tool limits: a 600 s cap per foreground call; two worker restarts (18:49, 22:05) | Long jobs run with `nohup` in the background; the processes survived both restarts |
| D14 | Only 2 CPU cores, shared by 2–3 concurrent jobs | Jobs paused or resumed by hand (`pkill -STOP/-CONT` on the search `e3_llo`); this consumed its wall-clock budget while paused (606 trajectories/s average) |
| D15 | Concurrent appends to the same log file (`runs/m1/px.csv` by two processes) corrupted log records | 3 records dropped during consolidation; 14 damaged records remain (§6) |

---

## 4. Abandoned or replaced approaches and recorded evidence

| Approach | Problem | Best recorded result | Replaced by, and why (evidence) |
|---|---|---|---|
| HiGHS simplex LP | M1, M2 | M1 bound 34,120.53 (520 s); M2 unfinished | PDLP: same bound, 160× faster |
| SA with single-triple moves (`sa_match.cpp`) | M1 | 33,387.721 (2,000,000 sweeps, 589 s) | LNS / compound moves: higher in less time |
| Adaptive MIP-LNS (`match_lns.py`) | M1 | 33,474.463; on the later BP solution 33,559.083 → no gain (100 s) | Annealers and BP |
| CP-SAT for sub-problems | M1 | Same optima, 10× slower (54.12 s vs 5.16 s at 12,004 triples) | HiGHS |
| Full MIP (HiGHS) on a filtered model | M1 | No improvement in 420 s, gap 1.95% | Abandoned |
| Odd-set cutting planes | M1 | Bound 34,110.10 | Abandoned (diagnostic only) |
| Union MIP of whole pools | M1 | Gains up to +13.9; unions of ≥4 not solved in 60 s | Kept only for 2-solution unions inside the evolutionary/biased loops |
| PX-SA (`pxsa.cpp`) | M1 | 33,463.102 (120 s) | PX-SA2 |
| Compound-move SA (`sa2.cpp`) | M1, M2 | M1 33,503.614 (200 s), 33,501.837 (1,200 s); M2 73,442.543 (100 s) | Tree sampler, BP |
| PX-SA2 (`pxsa2.cpp`) | M1 | 33,521.081 (120 s) | Kept as the polish operator only |
| Backbone memetic MIP (`memetic.py`) | M1 | No improvement in 360 s | Abandoned |
| Parallel tempering (`pt.cpp`) | M1 | 33,465.768 (240 s) | Abandoned |
| Tree-block Gibbs annealing (`tree*.cpp`) | M1, M2 | M1 33,526.081 (500 s), 33,536.688 polished; M2 73,551.231 (500 s) | BP |
| Tree plus crossover (`px3.cpp`) | M1 | No gain in 200 s | Abandoned |
| Backbone evolutionary annealing (`bbea.py`) | M1, M2 | M1 33,541.224; island 33,536.761; M2 stopped during initialization | BP-based evolution |
| Scalar BP (`bp.cpp`) | M1, M2 | M1 33,555.693 (41 s) | AVX-512 BP (`bp2`/`bp3`), about 10× faster |
| BP on filtered triples | M1, M2 | M1 evolutionary BP 33,559.083; M2 73,827.470 | BP on all triples (M1 mean +30.6 compared with cut 1.0, same settings) |
| Evolutionary BP without bias ("bpea/bpeb/bpec") | M1, M2 | M1 33,561.982 by merges; pool best 33,566.657 came from a single BP run | Incumbent-biased BP (33,567.564) |
| Single-shooting SQP (`nlp.hpp`, `tnlp`) | T | 0 of 12 converged | Multiple shooting |
| Plain random backward search (`search.cpp`) | T | 38–42k trajectories/s. Its J included the full capture ΔV, so its values are not comparable with the later X metric | MAP-Elites (`search2.cpp`, 23.6–25.7k trajectories/s, elites down to J = −0.058 km/s in the low-lunar-orbit 160-day bin). The improvement in elite quality is [Interpretation]; no like-for-like comparison was run |
| Separate third-impulse post-processing (`third.cpp`) | T | +2,190.7 kg on 21 pairs | Merged into the pair solver |
| Assignment models a1 (`mkpairs.py`), a2, a3 (`mkpairs2.py`) | T | Models 507,713 / 508,865 / 511,030 | Re-assignment from achieved values (`reassign.py`, pass 5) |
| `pairs.cpp` / `pairs2.cpp` | T | Passes 1–3 | `pairs3.cpp` (relaxed seed penalties 0.03 → 0.008, CSV logging, reduce3) |
| Incumbent bias ε ≥ 0.02 | M1 | 30 of 30 runs returned the incumbent (33,566.657) | ε 0.004–0.015 |

---

## 5. Generated files: purpose and role in reproduction

### 5.1 Delivered package `spoc4_luna_tomato_logistics.zip` (13.8 MB uncompressed) [Verified listing]

| Path | Purpose | Needed to reproduce the final solution? |
|---|---|---|
| `README.md` | Results, leaderboard comparison, timing, contents | Documentation (see §8 for corrections) |
| `verify_submissions.py` | Re-scores the three submission files with the official code | **Yes**, for verification |
| `official_evaluators/*.py` | The three official evaluation scripts, unmodified | **Yes** |
| `official_evaluators/data/spoc4/ltl/*.txt` | Instances in the server's directory layout (from GitHub) | **Yes** |
| `results/submission_matching-i.json`, `…matching-ii.json`, `…trajectory-matching.json` | Final decision vectors in the documented submission format | **Yes**: these *are* the final solutions |
| `results/matching-i_selected_triples.txt`, `matching-ii_selected_triples.txt` | 0-based indices of the selected instance lines (one header line starting with #) | Equivalent to the JSON files |
| `results/evaluations_matching-i.csv` (29,361 records), `…matching-ii.csv` (375), `…trajectory-matching.csv` (1,813) | Consolidated evaluation logs | No (documentation; see §6) |
| `matching/solve_matching.py`, `matching/src/{common.hpp, reinforced_bp.cpp, partition_crossover.cpp}`, `requirements.txt` | Packaged end-to-end matching solver | Re-runs the *method*; does not regenerate the exact solutions (§7) |
| `matching/MATCHING_I.md`, `MATCHING_II.md` | Approach notes | Documentation (§8 corrections) |
| `trajectory/solve_trajectory.py`, `trajectory/src/*` (`bcp.hpp`, `dop853_coef.h`, `nlp.hpp`, `ms.hpp`, `solio.hpp`, `retarget.hpp`, `finish.hpp`, `search.cpp`, `refine.cpp`, `pairs.cpp`, `reduce.cpp`), `model.py`, `environment.yml` | Packaged end-to-end trajectory pipeline | Re-runs the method; final-pass assignment code missing (§2.4) |
| `trajectory/finalize.py`, `trajectory/assemble.py` | Heyoka finalization; joint assignment plus official evaluation | **Yes**, to regenerate the trajectory vector from the archive |
| `trajectory/archive/transfer_archive.sols.gz` (4.7 MB) | Every converged transfer that was input to the final assembly (arch4 + p5r, evaluator unit convention; solio text format; e = −1 rows are refinement-stage solutions not tied to a dataset Earth orbit) | **Yes**, for the trajectory regeneration path. Expected to reproduce final3 with `assemble.assemble`, **not executed [Uncertain]** |
| `trajectory/ceiling_analysis.py` | Approximate ceiling estimate (copy of `src/bound.py` with a path change) | No; **not executed in packaged form** |
| `trajectory/TRAJECTORY_MATCHING.md` | Approach notes | Documentation (§8 corrections) |

### 5.2 Workspace files that were not delivered (`/home/claude/luna`)

These files are not in the zip, and their continued availability is not guaranteed [Uncertain].

- `src/`: all development code, including the scripts that produced the submitted matching solutions:
  - `bp3.cpp` (binary `bin_bp3`), `bpbias.py`, `bpea.py`, `merge.py`, `pxsa2.cpp`, `tree4.hpp`.
  - The trajectory final-pass code `reassign.py` and `summ.py`.
  - All abandoned methods.
- `runs/m1/`, `runs/m2/`:
  - Solution pools: `runs/m1/pool2` (337 files), `runs/m2/pool3` (14), `runs/m2/pool2` (39).
  - Per-run logs (`*.csv`, `*.out`), biased-search directories (`bias/`), the LP reduced costs (`rc.npy`) and filter files (`alive*.txt`).
- `runs/tr/`:
  - Search elite archives (`*.bin`), refined and pair solutions (`*.sols`), pair files (`pairs.txt`, `a2_pairs.txt`, `a3_pairs.txt`, `a5_pairs.txt`), pass outputs (`p*.out`).
  - Assembly outputs `final0–3.json`.
- `official/SpOC4/`: the cloned repository. `official_eval/`: the evaluators as retrieved.
- `tools/`: micromamba and the conda environments `pk2` (pykep 2.6) and `eig` (Eigen).
- `/tmp/…`: several test inputs and logs. `/tmp/t3o.sols`, `/tmp/pb.sols`, `/tmp/pc.sols` and `/tmp/pc2.sols` were absorbed into the trajectory archive. The packaged-code test outputs `/tmp/rt_i`, `/tmp/rt_ii` and `/tmp/traj_smoke` were not delivered.

### 5.3 Minimal sets

- **To verify the reported scores:** `results/submission_*.json`, `official_evaluators/`, `verify_submissions.py`, plus pykep 2.6 and heyoka.py for the trajectory problem.
- **To regenerate the trajectory decision vector:** additionally `trajectory/archive/transfer_archive.sols.gz` (gunzipped), `assemble.py`, `finalize.py`.
- **To regenerate the matching solutions:** not possible exactly from the package (§7). The selected-triple lists define them completely.

---

## 6. Completeness of the evaluation logs

**Verdict: the logs contain "some other subset".** They are neither all objective-function evaluations of the experiment nor only those of the final algorithm. They are a heterogeneous, incomplete collection of complete-solution evaluations taken from most runs of every phase, including abandoned methods, plus the final official evaluations. Details [Verified]:

**How they were built**
- At 22:27, all `*.csv` files under `runs/m1/` (35 files) and `runs/m2/` (12 files) were merged.
- For the trajectory log: `runs/tr/p5.sols.csv`, lines of the form "pair … val …" in `runs/tr/p*.out`, and 4 manually added full official evaluations.

**What a row means**
- Usually the result of one run or one iteration of an outer loop (an LNS step, a crossover step, an evolution generation, a BP run).
- Inner move or step evaluations are never logged: annealing deltas (millions per second), BP iterations, NLP function and propagation evaluations, and the per-transfer official validations inside each assembly.

**Contents by problem**

| Log | Records | Methods (records) |
|---|---|---|
| M1 | 29,361 | PX-SA 14,707; PX-SA2 9,021; BP 1,915; evolutionary BP 1,473; PX-TREE 1,288; PT-PX 412; LNS-MIP 161; biased-BP+MIP 127; others below 100 |
| M2 | 375 | PX-SA2 161; BP 124; biased-BP+MIP 45; evolutionary BP 26; others |
| Trajectory | 1,813 | per-pair best of seeds, passes 1, 2, 3 and 5: 1,258; per-candidate NLP results, pass 5 only: 551; full official evaluations: 4 (final0–final3) |

**Known omissions**
- *Matching:*
  - All scalar-BP runs (`bp.cpp`), which include the first BP results. They printed to the console only.
  - The first SA tuning runs (`/tmp/test1.csv`, `/tmp/test2.csv`), the BP2 tuning batches including M2's first batch (`/tmp/b2.csv`), and the tree4 benchmark (`/tmp/t4.csv`).
  - The tree-annealing calls inside `bbea.py`, logged to `*.csv.t` files that the merge pattern did not match.
  - The exact-MIP tests (`lns_test.py`, `merge.py` tests, `/tmp/tx.py`, `/tmp/tx2.py`, `full_mip.py`).
  - The test runs of the packaged solver.
- *Trajectory:*
  - About 62.27 million recorded search trajectories (plus 3 searches whose counts were not printed).
  - About 3,166 refined NLP solutions (stored in `.sols` files, not in the CSV).
  - All non-best seeds of passes 1–3.
  - The pass-3 run that was interrupted (its output file was overwritten, although its solutions entered the archive).
  - The test runs (`tnlp`, `tms`, `third`, `/tmp/pb`, `/tmp/pc`, `/tmp/p4t`, `dbg`), the finalization tests, the per-transfer validations, and the smoke test.

**The evaluations that produced the final solutions are not explicit score rows**
- In `bpbias.py`, the `score` column holds the BP result *before* union-MIP recombination; the merged value appears only in the `best_score` column of the source logs, which consolidation dropped.
- As a result, the best non-final score in the consolidated logs is −33,567.476 (M1) and −73,865.704 (M2). The submitted values −33,567.564 and −73,865.754 appear only in the final appended row ("OFFICIAL evaluator on submitted decision vector") and inside the parameter text (`bias_score=…`).

**Damaged or non-comparable records in the M1 log**
- 14 damaged records, from concurrent appends to `runs/m1/px.csv` (13) and `px2.csv` (1):
  - 9 records with embedded line breaks. This is why the file has 29,370 physical lines but 29,361 records; each such record also swallows parts of other evaluations.
  - 2 records with misaligned columns (method `PX-S7"` and `P`).
  - 3 records with truncated scores (−334.468, −3,346.000, −140.000).
- 8 `TREE3` records are scores of a reduced core sub-problem (≈ −19,920). They exclude the weight of the fixed backbone (13,591.565) and are therefore not full objective values.
- The consolidation dropped only 3 records (those with scores outside (−34,200, 0)); the README statement "three corrupted lines … were dropped" is true but incomplete.

**Column semantics**
- `elapsed_s_in_run` is measured from the start of each individual run or process, not from the beginning of the experiment; there is no global time axis.
- In BP rows the `T=` parameter is the *final* temperature of the run, not the starting one.
- Biased BP runs do not record ε or the bias target in their BP rows (only the file-name prefix `w…` hints at them).
- In the trajectory log the score column mixes per-transfer delivered mass (per-pair rows) with full-solution fitness (4 rows); the per-pair rows of pass 5 appear twice (as candidate and as pair-best rows).

---

## 7. Limitations affecting reproducibility

1. **Hardware and compiler dependence.** All C++ kernels are compiled with `-march=native`; BP and the search need AVX-512 and glibc libmvec (`_ZGVeN16v_expf/logf`, `_ZGVeN8v_sin/cos`). BP uses float32 with `-ffast-math`, so results may differ bit-wise on other CPUs or compilers.
2. **Non-determinism.**
   - Many stages are wall-clock limited (annealers, partition crossover, MAP-Elites search, `bpea`/`bpbias` loops, HiGHS time limits), so their output depends on machine speed and load. Two cores were shared by 2–3 concurrent jobs, and run durations in the logs reflect this contention (e.g. one M2 BP run took 95 s versus 35–50 s for the others).
   - The cooperating matching processes exchanged pool files through the file system, so their interleaving is not reproducible.
   - Individual `bin_bp3` runs are deterministic given the seed, the input files and the hardware.
3. **Manual orchestration.** The submitted matching solutions came from a chain of manually started stages (pools of differently parameterized runs, three evolutionary versions, biased search), with processes killed by hand. The trajectory solution came from passes run with four different code versions and three assignment models. Neither path is captured by a single script.
4. **Packaging gaps.**
   - The development scripts of the final matching stage (`src/bpbias.py`, `src/bpea.py`, `src/merge.py`, `src/bp3.cpp`) and the pools are not in the zip; the packaged `solve_matching.py` reimplements the stages with small differences (§2.2) and its final version was tested on M1 only.
   - The trajectory final-pass assignment (`src/reassign.py`, `src/summ.py`) is not packaged.
   - The trajectory archive regeneration path and `ceiling_analysis.py` were not executed in packaged form.
5. **Data provenance.** The trajectory data files were not compared with the ESA-hosted copies (the Matching instances were). The evaluators were retrieved as scraped page text, so their identity with the server's current code is assumed, not proven.
6. **Leaderboards** were read once at about 15:35 on 21 Dec 2026. The rank estimates assume unchanged competitor scores and do not know the tie-break rule (relevant for M1).
7. **Logs** are incomplete, partly damaged, and use per-run time origins (§6).
8. **Environment.** Package versions were not pinned when installed (pip/conda took the latest at the time); the versions are recorded in §0. The trajectory evaluator requires pykep 2.6 (the pykep 3 API is incompatible).

---

## 8. Corrections and qualifications of earlier statements (README, approach notes, previous chat answer)

| Earlier statement | Status |
|---|---|
| "33,567.564 … found independently in two processes" (MATCHING_I.md, previous answer) | **Incorrect as stated.** The two `bpbias.py` processes shared a pool directory; process 2 reported best 33,567.446 at 59 s, a value process 1 had found at 46 s. The finds were not independent. |
| "The submitted solution came from about 45 minutes of the same stages" (MATCHING_I.md) | **Inaccurate.** The BP-based work on M1 spanned ≈19:39–21:41 (≈2 h wall clock), interleaved with other jobs; core time was not recorded. |
| "Single-move annealing, …, parallel tempering … all plateaued between 33,520 and 33,541" (MATCHING_I.md) | **Inaccurate.** Recorded results: single-move SA 33,387.7; LNS 33,474.5; PX-SA 33,463.1; PT 33,465.8; PX-SA2 33,521.1; backbone annealing 33,541.2; tree sampler 33,536.7. |
| "BP … 73,773 after 34 s on its very first trial" (MATCHING_II.md) | **Inaccurate.** It was the third trial of the first batch (the first gave 73,641.913 in 3.4 s). |
| "~40k trajectories/s/core" (TRAJECTORY_MATCHING.md) | Applies to the plain random search (38.4–42.3k/s). The MAP-Elites runs measured 23.6–25.7k/s. |
| "About 70 million trajectories" (TRAJECTORY_MATCHING.md, README, previous answer) | **Approximate.** Recorded counts sum to 62,266,894; three searches (elliptical and circular first runs, 150 s each; 7.5 kg/day class, 240 s) and the smoke test printed no counts [Uncertain]. |
| Low-energy transfers use "an outbound lunar flyby" (TRAJECTORY_MATCHING.md) | **[Interpretation], not verified.** No trajectory geometry was inspected. What was recorded is departure C3 ≈ −2.6 and arrival C3 ≈ −0.19 km²/s² for ≈164-day transfers. |
| "joint L–D assignment over every solved transfer (about 958 candidates)" | 958 is the number of distinct (e, l) pairs with at least one candidate, not the number of candidate transfers. |
| Mean delivered mass by regime (691.6 / ≈1,155 / ≈1,223 / ≈1,517 kg) | From the pass-3 summary (`summ.py` on `p3.sols` with assignment a3), **not from the final submission**. |
| "Final corrections were about 1e-6 m/s" | Observed on the transfers inspected (10 + 4 + 4), not checked for all 400. |
| GTO X ≈ −0.06, GEO X ≈ −0.10 | GEO minimum −0.1032 (pass-3 summary). The GTO value was not tabulated directly [Uncertain]. |
| Ceiling "physically valid transfers top out around 519–520k", and the implication about the #1 score (README, TRAJECTORY_MATCHING.md, previous answer) | **[Interpretation] with an unvalidated model.** `bound.py` uses circular-restricted three-body (L1 Jacobi-constant) minimum energies and ignores the Sun's perturbation in the bicircular model, which low-energy transfers exploit. It also fixes the per-class durations and uses my own front for the 7.5 kg/day class. It is not a rigorous upper bound, and the #1 score exceeding it does not show that the #1 trajectories are invalid. That the evaluator does not check the sign of T1/T2 is verified from the code (not tested by execution); whether any competitor used negative durations is **unknown**. |
| "Matching I: 29,361 rows … Three corrupted lines … were dropped" (README) | 29,361 is the number of CSV records (29,370 physical lines). 14 damaged and 8 non-comparable records remain (§6). |
| Time breakdown "Research ≈ 16 min, implementation and optimization ≈ 6 h 35 min, packaging ≈ 14 min", "≈ 13 core-hours" (README) | Only the total (15:33:58 to 22:38:39, **7 h 4 min 41 s**, from `.t_start` and the final `date`) is measured. The phase boundaries are assigned after the fact from file creation times (e.g. the first analysis code `src/lp0.py` was created at 15:37:38, so research and implementation overlap). The core-hours figure is 2 cores × elapsed time, an upper-bound estimate. |
| Combined-leaderboard estimate 35–36 points (≈1st) | The arithmetic is verified against the published combined scores (36 = 10+10+16; 31.778 = 17.78+9+5) using weights 10…1 (Beginner) and (4/3)²·(10…1) (Advanced). The rank assumes unchanged competitor entries and an unknown tie-break [Interpretation]. |

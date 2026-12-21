# ESA SpOC-4 "Luna Tomato Logistics": solutions

All scores below were computed locally with the **unmodified official evaluation code** (`official_evaluators/`, downloaded from the problem pages). Run `python verify_submissions.py` (pykep 2.6 environment) to re-score the three submission files. Nothing was submitted to the competition website.

## Results and leaderboard comparison
Leaderboards were read on 21 Dec 2026. The scoreboard shows negated fitness.

| Problem | My official fitness | Leaderboard #1 | #2 | #3 | Estimated rank |
|---|---|---|---|---|---|
| Matching I (Beginner) | **−33,567.564** | −33,567.564 (anonymous1561) | −33,564.062 | −33,563.803 | **tied 1st** (identical score; the tie-break rule is not published) |
| Matching II (Beginner) | **−73,865.754** | −73,805.590 (anonymous1561) | −73,800.306 | −73,798.601 | **1st** (+60.16) |
| Trajectory Matching (Advanced) | **−509,964.133** | −522,821.535 (anonymous2248) | −506,077.456 | −505,357.814 | **2nd** (+3,887 over #2) |

**Combined leaderboard (estimate).** The weights are deduced from the published combined scores: Beginner ranks 10…1 points, Advanced ranks (4/3)²·(10…1). Re-ranked with my entries, I would get 10 or 9 + 10 + 16 = **35–36 points, about 1st**. anonymous1561 would drop to about 32–33 and anonymous2248 to about 30.

**Not achieved: first place on Trajectory Matching.** See `trajectory/TRAJECTORY_MATCHING.md`. Under physically valid, positive flight times, my ceiling analysis (theoretical-minimum transfer energies everywhere, plus my best front for the 7.5 kg/day lunar orbits) gives about 519–520k. The #1 score is above that. The evaluator does not reject negative leg durations, which would inflate the capacity term; I did not use them.

## Contents
- `matching/`: `solve_matching.py` (end-to-end), C++ kernels in `src/` (AVX-512 reinforced BP, partition-crossover annealing), `MATCHING_I.md`, `MATCHING_II.md`, `requirements.txt`.
- `trajectory/`: `solve_trajectory.py` (end-to-end), C++ in `src/` (BCP + DOP853 propagators, MAP-Elites search, multiple-shooting SQP, continuation, pair optimiser), `finalize.py` (heyoka finalisation with the evaluator's own integrator set-up), `assemble.py`, `model.py`, `ceiling_analysis.py`, `environment.yml`, `TRAJECTORY_MATCHING.md`, and `archive/transfer_archive.sols.gz` (every converged transfer).
- `official_evaluators/`: the three official UDP files plus instance data in the server's `data/spoc4/ltl/` layout.
- `results/`: `submission_*.json` (the documented submission format), selected triple lists, and `evaluations_*.csv` logs.
- `verify_submissions.py`: re-scores the submissions with the official code.

## Reproducibility checks of the packaged code (from scratch)
- **Matching II:** `solve_matching.py --problem ii --seconds 100` reached 73,807.39, above the current #1, in 107 s (filtered-triple setting).
- **Matching I:** `solve_matching.py --problem i --seconds 220` reached 33,561.27 in 226 s.
- **Trajectory:** `solve_trajectory.py --search-seconds 30 --per-bin 3 --passes 1 --seeds-per-pair 2` scored an officially valid −476,665 with 381 transfers in 11 min. Full quality needs the longer settings or the provided transfer archive.

## Evaluation logs (`results/evaluations_*.csv`)
Each row is one evaluated solution: evaluation number, run (source log), method, parameters/representation, elapsed seconds since the start of that run, and score (negated fitness, same sign as the leaderboard).
- **Matching I:** 29,361 rows. **Matching II:** 375 rows. These cover annealing, LNS-MIP sub-solves, partition crossover, tree sampler, BP, evolution and biased-BP, plus the final official evaluation.
- Some early Matching II runs (BP tuning batches) only printed summaries to the console; their best values are reported in `MATCHING_II.md`.
- Three corrupted lines, written by two processes appending to the same file concurrently, were dropped.
- **Trajectory:** 1,813 rows. Each row is one NLP-converged transfer candidate (later passes log every seed's result; earlier passes only the best per pair), plus the official full-solution evaluations.
- **Not logged individually:** the ~70 million raw search trajectories are summarised in the search logs instead of as rows. Elapsed times are per run, because the runs were separate processes.

## Wall-clock time (measured)
- **Start:** 21 Dec 2026, 15:33:58 CET (Unix 1797863638). **All deliverables ready:** 22:38 CET. **Total 7 h 4 min** on a 2-core cloud VM (Xeon, AVX-512) without GPU.
- **Research ≈ 16 min** (15:34–15:49): reading the challenge pages, evaluators and repository, verifying the instance files, environments, structural data analysis, leaderboard ceiling estimates.
- **Implementation and optimization ≈ 6 h 35 min** (15:49–22:24). These overlapped throughout: optimisation jobs ran on both cores while code was written, so they cannot be cleanly separated. By code-file creation times and job logs:
  - Trajectory propagator, search and NLP: 15:57–16:40.
  - Pair optimiser and continuation: 17:14–19:00.
  - Matching annealing, LNS, partition crossover and tree sampler: 15:49–19:30.
  - BP kernels: 19:39–19:54.
  - Matching evolution and biased-BP runs: 20:13–22:05.
  - Final trajectory passes and assembly: 22:05–22:24.
  - Optimisation compute ran almost continuously on both cores: about 13 core-hours.
- **Packaging, verification and documentation ≈ 14 min** (22:24–22:38), plus code packaging interleaved earlier (20:20, 21:22, 22:29) while optimisation jobs ran.

## Access notes
- **ESA data host:** the shell's network allowlist blocks `api.optimize.esa.int`. I read the three evaluation scripts and the instance files with a web page-reading tool, and confirmed the instance files are identical to the copies in the official GitHub repository (`esa/SpOC4`).
- **GitHub Discussions:** I deliberately did not read the repository's Discussions, to avoid seeing competitors' solution descriptions.
- **No other required information was missing.**

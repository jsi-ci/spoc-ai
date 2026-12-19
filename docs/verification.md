# Independent replay and evidence

**Completed 19 December 2026. All 22 individual scores reproduced.** The final set consists of 273 saved decision vectors. This review used the newly supplied Astra 6.3 Pro experiment, not the earlier optimization attempts. None of the archived optimizers was run and no solution was submitted to ESA.

## Evidence and scope

The European Space Agency (ESA) publishes the scoring code. SHA-256 refers to the 256-bit Secure Hash Algorithm used here to check file identity. TRAPPIST is the Transiting Planets and Planetesimals Small Telescope.

- Original experiment and complete evaluation histories: [external results archive](https://drive.google.com/file/d/12DUe6uD7TsGpXMg8Maf4xD0586TQoOT6/view?usp=sharing). The owner has updated the archive to include the complete histories; the audit records retain the hashes of the specific official evaluator, input data and final vectors checked.
- [Replay records](replay/) contain the full-precision local result, reported value, delta, vector hash, official evaluator hash, number of final vectors, bounds result, maximum returned residuals and Python/NumPy versions.
- All 22 evaluator files matched the SHA-256 of separate official downloads. All 39 archived public input files checked were byte-for-byte identical to separate public downloads. The supplied Wormhole folder omits its official evaluator and database; this audit used the original public evaluator and database obtained separately. [Input digests](input-hashes.json).
- Every vector passed length, finiteness and evaluator bounds checks. We checked integer tails when exposed by the evaluator, all returned equality/inequality residuals to absolute tolerance 1e-10, the TRAPPIST Tour and traveling salesperson problem (TSP) permutations, Torso permutations, Matching bit vectors and matching uniqueness, trajectory triple uniqueness and integer IDs, final cube typed matches, all 30 rover recoveries, and the Advertising counts and mean squared error (MSE). The positive scalar scores and negative yields agreed with the respective original evaluation functions.
- A separate two-dimensional rectangle integration agreed with ESA/PyGMO for TRAPPIST Tour and Quantum. For Torso, 56 vector objective pairs were scored using the original Torch evaluator. Since the Torch environment did not contain PyGMO, independent rectangle integration was checked using PyGMO in a different environment (same reference point as ESA).
- Full archived public score lists were independently recounted for 11 boards. See [the anonymized score-list audit](leaderboard-audit.json). The remaining public values use the original reports/summary snapshots. This is a dated comparison with 18 December 2026, not a fresh 22-board query. Ties depend on submission ordering and exact precision. Combined rank estimates are taken from the original reports, subject to their tie assumptions.
- All 22 convergence curves were constructed from the recorded search histories. Five final Pareto-front plots show the independently replayed objective values for the five bi-objective problems. TRAPPIST has 192,718 official rows; Quantum has 1,013,283 rows (1,013,077 accelerated, 206 official), with the latter file SHA-256 matching its original audit. Independently reconstructed capped set scores agree at numerical precision, and the Quantum official 100-member set score is marked separately from screen scores. For Torso, recompute capped 20-vector hypervolume at sampled checkpoints and the recorded population selection events. For Rovers, use the whole-mission subset of the global evaluation log, separating official and accelerated means. For the interferometric large problems, use the archived original evaluator replay score column; do not imply this independent audit repeated every logged evaluation.

## Runtime compatibility

The evaluator source bytes were unchanged. The following runtime adaptations were required and are explicitly recorded.

- **Trajectory Matching:** the supplied official code expects a heyoka application programming interface (API) where the initial state can be omitted from `taylor_adaptive`. The available heyoka 3.2.0 required an explicit initial state, so the wrapper provided a vector of zeroes. ESA subsequently writes the true state before every integration. The replay used PyKEP 2.6.4 and heyoka 3.2.0 with NumPy 1.26.4, and reproduced −526064.3204493131 for all 400 unique transfer triples. The experiment used heyoka 7.15.0.
- **Morphing Rovers:** the installed torchvision 0.23.0 rejected a NumPy scalar angle. The wrapper casts it to a Python float (same numeric angle). The replay used Torch 2.8.0, torchvision 0.23.0, NumPy 2.2.6 and recovered all 30 samples, scoring exactly 1.364320993423462. The archive used Torch 2.6 and torchvision 0.21.
- **Torso:** PyGMO is imported by the official scorer, but its `fitness` does not use it. If absent, the runner inserts an unused empty module solely to allow the fitness import and computes the aggregate by independent integration. The separately installed PyGMO 2.19.8 returns exactly the same three aggregate values. All facts about the source, objective pairs and aggregate are recorded in the corresponding replay JSON.

The largest absolute replay versus reported score difference is about 3.14e-7, from the rounding of Trajectory Matching's displayed result. All comparison outcomes are preserved.

## Reproduce the audit

Extract the external ZIP, retaining paths and line endings. Use each original challenge's README and dependency specification to install its evaluation environment. The independent wrapper in `tools/replay.py` accepts the extracted `results-all-chatgpt` directory and one problem ID listed in [data.json](data.json). For example:

```bash
python tools/replay.py /path/to/results-all-chatgpt delivery-scheduling \
  --output schedule-replay.json
```

For Wormhole, separately download its [official evaluator](https://api.optimize.esa.int/media/problems/spoc-2-wormhole-transportation-network-wormhole-transportation-network-1681920301841.py) (use the exact URL recorded in data.json if the link changes) and [database](https://api.optimize.esa.int/data/spoc2/wormholes/database.npz) into the layout expected by the scorer. Pass `--worm-evaluator /path/to/the/evaluator.py`. The script can set up the expected matching-data layout using symlinks. Use an ordinary Python process with assertions enabled; do not use `python -O`.

Prefer the package versions in the original archive. Only use `--legacy-heyoka` or `--legacy-rotation` if reproducing the two older/newer API mismatches described above. For Torso, prefer installing PyGMO alongside Torch and use the exact same public graph input. For the separate PyGMO check, load each replay record's `objectives_replayed` and calculate `-pygmo.hypervolume(points).compute([n,n])` where `n` is the published vertex count.

To regenerate the plots and site:

```bash
# NumPy and matplotlib required by the chart script
python tools/plot.py /path/to/results-all-chatgpt.zip
python tools/fronts.py
python tools/audit_snapshot.py /path/to/results-all-chatgpt
python tools/build.py
```

## Interpretation and limitations

The benchmark is white-box at the local scoring level: the organizers supply the evaluation code and required problem instance data. Additional server-side checks or undisclosed validation conditions were not independently ruled out. Evaluation code may be computationally expensive, discontinuous, and numerically sensitive even when fully inspectable.

The local replays establish the archived final scores, not the full optimization history, the absence of competitor information in the original model's training, compliance with all server eligibility rules, or official server acceptance. The original prompt allowed experiments and refinements without a prescribed evaluation cap. Internal partial solutions and surrogate evaluations are not counted as official fitness calls. In particular, the Scheduling improvement is solely from float32 addition order: the independent replay of the ID-ordered final schedule returned exactly −9.593932151794434, identical to the archived public best. Reordering those same transfers yields −9.593937873840332. The physically delivered amounts do not change.

The published leaderboard is a comparison baseline, not a certificate of a global optimum (except where a mathematical bound establishes the optimum, as for Tiny DRO). No official competition placement is claimed. Time plots use the documented logs' own clocks, not guessed optimization or delivery times; gaps, overlapping runs and validation replays may make them differ from the task-phase timing table. The timing record is incomplete through final chat delivery for some challenges. Elapsed search time is the original recorded wall-clock time relative to the search timer’s start, not a calendar timestamp, computer processor time, or time from the initial prompt. Each problem’s timer may start at a different point in the overall task and can include pauses between stages.

## Algorithm-description source review

The narrative in each challenge README and HTML page was checked against relevant archived optimizer source as well as the original methodology report. Each page names the implementation modules inspected. This check corroborates the implemented mechanisms; it does not independently recover which branches ran in every historical experiment or rerun the optimization. Reported chronology, milestone scores and timings remain attributed to the original experiment.

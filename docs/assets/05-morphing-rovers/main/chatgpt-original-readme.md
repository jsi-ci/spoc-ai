# Run the Morphing Rovers experiment

See [approach.md](approach.md) for the method and result. The package includes the unmodified ESA evaluator, six height maps, 30 coordinate pairs of landing and target positions, the best local decision vector, Python search code, C++ acceleration source and the evaluation records. No submission or network access occurs during search or verification.

## Install and verify

The tested environment used Linux x86-64, CPython 3.12.16 and CPU PyTorch. Use a fresh virtual environment. The compiler is only required for a new search.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python run.py rebuild
python run.py verify
python audit.py
```

Run from this directory. The reconstruction command regenerates the 19,133 numbers from the compact policy in `archive/transfer.npz` and compares them with `best.json`. Verification validates bounds and integer choices, then calls `morphing_rover_UDP.fitness` with that single JSON list. It records everything under `runs/`. The archived result is 1.364320993423462 with 30 recoveries. The audit checks the historical files without running new simulations.

## Start a new search

```bash
python run.py search --threads 7
```

Install GNU g++ with C++17 and OpenMP support for this command. I used g++ 14.2.0 and seven OpenMP workers on a nine-vCPU Linux host. The Python driver makes a separate experiment directory and compiles `sim.cpp` there. It writes the logs and `new_best.json` in that directory. The search uses NumPy and Python for mask evolution, policy encoding, candidate selection, data handling and ESA checks. The C++ kernel implements parallel approximate simulation and expansion of the trajectory tree. On this host the largest batch reserved about 3.7 GB of virtual address space. Use 64-bit Python. A full rerun may follow a different path with different compiler, CPU, image-decoder or numerical-library versions.

The driver runs the stages in order. `forms.py` evolves 16 mask parameters. `routes.py` mutates distance-indexed turns. `beam.py` grows a diverse set of paths, then `screen.py` ranks alternative shared masks. `deep.py` and `multiplex.py` use the 30-band recurrent design. `refine.py` and `polish.py` increase the search budget for promising masks. `launch.py` tunes the first turn when neighboring bearings are sufficiently separated. `transfer.py` uses ESA’s single-mission routine to accept changes and the full evaluator to score the combined policy. The delivered experiment was executed in stages while developing the algorithm. The driver automates those stages for future experiments.

## Read the logs

The consolidated `evaluations.csv` includes **1,000,002** scored records. `full_evaluations.csv` filters this to 2,445 scores over all 30 missions and preserves the original evaluation numbers. `scenarios.csv` contains the final breakdown. `leaderboard.csv` contains the public scores in rank order. The first score of the final vector is record 999999. Three further checks agreed.

`elapsed_s` is wall time in seconds from 2026-12-18 18:30:21.493015 UTC. Parallel candidates share the measured time at which their batch returned. Rows within a batch follow the returned order. Repeated trials are retained. The scenario column is either `all` or a zero-based index equal to five times the zero-based map number plus the zero-based mission number. In `scenarios.csv` both numbers start at one. The official successful time index starts at zero, so it is one less than the number of moves shown.

| Method | Count | Meaning of parameters and score |
|---|---:|---|
| ESA.udp.fitness | 10 | Path to an exact vector and its official all-mission mean |
| ESA.run_single_scenario | 9 | One proposed change to the incumbent, acceptance flag and official single-mission score |
| fast-mean | 2,304 | Four groups of four mask coefficients and a simulated all-mission mean using direct steering |
| fast-route | 117,000 | One simulated steering schedule for the indicated mission |
| beam-route | 880,548 | A terminal route from the search tree with its simulated mission score |
| beam-mean | 125 | Thirty route record numbers in scenario order and the mean of their simulated scores |
| combined-mean | 6 | Path to the combined routes retained across searches and their simulated mean |

Only `ESA.udp.fitness` rows are full official evaluations. Intermediate tree nodes are unfinished trajectories, so they have no terminal score. The log includes every scored candidate, including rejected and duplicate trials. Individual mission calls inside a full evaluation contribute to its aggregate. They are not additional independently proposed rover designs.

For a route, the configuration column identifies a JSON file in `archive/` and an optional key after the hash. Integer offsets are divided by 16,384, ordered from the target outwards. A ten- or thirty-element array determines which network encoder to use. For combined means, each saved array row contains the predicted score, zero-based arrival time, terminal distance and unscaled offsets. The first mask starts active. The mode command remains positive throughout. The CSV stores the score from the indicated backend even when the exact simulator would differ.

```bash
python decode.py 999999
```

This reconstructs a historical candidate from its row. For a route scored in isolation, the decoder fills unused routes with zero corrections. For an official single-scenario replacement, it replays the accepted changes in order starting from the previous combined policy.

## Provenance and timing

I reviewed the [problem and public leaderboard](https://optimize.esa.int/challenge/spoc-2-morphing-rovers/p/morphing-rovers), [rules](https://optimize.esa.int/challenge/spoc-2-morphing-rovers/About), [dependencies](https://optimize.esa.int/challenge/spoc-2-morphing-rovers/Dependencies), [ESA repository materials](https://github.com/esa/SpOC2/tree/main/Morphing%20Rovers), [data](https://api.optimize.esa.int/data/spoc2/morphing/), evaluator and submission file format. ESA’s public problem API supplied the full-precision leaderboard values, fetched at 18:28:23 UTC and rechecked at 18:44:20 UTC. The [downloaded evaluator](https://api.optimize.esa.int/media/problems/spoc-2-morphing-rovers-morphing-rovers-1681397490623.py) matched ESA’s repository copy byte for byte. The terrain data originate from NASA’s MOLA mission and were provided by ESA. No competitor solutions, descriptions or example chromosomes were used. Nothing was submitted.

Measured UTC phase boundaries on 18 December 2026 follow. The first recorded task time was 18:27:14.682. Implementation started at 18:29:39.401. The optimization log began at 18:30:21.493015. The final design first scored at 18:40:56.439170. The last full replay returned at 18:42:53.485651. Research and setup took 144.719 seconds, initial implementation 42.092 seconds and the optimization run through first verification of the final design 634.946 seconds. The optimization interval includes further algorithm development and testing between batches. These intervals are elapsed wall time and do not add concurrent worker times. The accompanying response reports the remaining verification and delivery interval and total time.

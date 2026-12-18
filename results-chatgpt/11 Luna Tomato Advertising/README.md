# Luna Tomato Advertising

The best saved decision vector uses **28 spacecraft**. See [Approach.md](Approach.md) for the score, comparison and method. All evaluator inputs and optimizer sources are included. Nothing in this package submits a solution.

## Run locally

Tested with Python 3.12.16 on x86-64 Linux. The graph searches build the two included C++17 kernels with GNU g++ 14.2. The verification, replay and SciPy optimization modes work without a compiler. Use a fresh virtual environment after extracting the archive.

```bash
cd LunaTomato
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python solve.py verify
python audit.py
```

The verify command checks input file hashes and chromosome bounds before it calls ESA's unmodified `udp.fitness(x, postprocess=True)`. The audit checks the saved CSV structure, parameter bounds, scalar score arithmetic, proposal coverage and winning vector. To recompute every logged fitness with the official code, run `python solve.py replay`.

## Optimize

Each command creates a new run directory. The directory includes the new evaluation ledger and the best vector. All commands work offline after dependency installation.

| Command | Purpose |
| --- | --- |
| `python solve.py search` | Rebuild the pulse library and run 24 graph searches from a partial 21-craft LP seed. |
| `python solve.py refine` | Reproduce the best search branch from three of this run's archived candidate sets, including the final phase adjustment. |
| `python solve.py search --reprice --cold --fleet 27 --seed 91` | Rebuild the LP and search for a smaller fleet without saved starts. |
| `python solve.py search --reprice --dive` | Recreate both LP prices and a partial start with SciPy's bundled HiGHS interface. |
| `python solve.py milp` | Optimize orbit choices in restricted neighborhoods with SciPy alone. |
| `python solve.py polish --radius 5` | Jointly adjust phases of the saved fleet using a mixed-integer model and continuous refinement. |
| `python solve.py portfolio` | Run the experiment families serially, using saved parent pools for later stages. This can take substantial time. |

Use `--rounds` and `--steps` to change graph-search effort. Use `--out` for a new destination. Keep the saved JSON at full precision. The actual optimizer run used parallel workers. LP ties, compiler differences, time-limited mixed-integer solves, and the ordering of available parent solutions can change subsequent searches. Direct verification uses the supplied vector and depends on none of those searches.

## Records and timing

Each row of `evaluations.csv` represents one local call to the official evaluator, including failed candidates, repeated checks and improvements. Elapsed seconds share one origin at the launch of fleet search. Times were measured after each call, or when each CSV row appeared during an independent search rerun. The label identifies the family and zero-based proposal index. A suffix of `_ramp` indicates phase refinement. Evaluation IDs start at one.

The last field is JSON containing ordered pairs of zero-based orbit number and phase in radians. To expand the vector, initialize 4,674 zeros. For each pair `[j, phase]`, write the phase at `779 + 5*j + int(x[j])`, then increment `x[j]`. The orbit order is 188 DROs, 291 Lyapunov and 300 axial. Each orbit may carry at most five spacecraft. The full standalone vector is in `best_x.json`.

`records/` stores the proposals sent for decoding. Each line contains its index, seed, two search settings, an internal objective and column IDs. Graph energies, LP bounds, individual pulses, branch-and-bound nodes and trial moves guide proposal generation. They are never used as ESA scores. `models/` holds LP price arrays generated from the official data. `partial/` holds starting subsets and the LP-diving code. Recomputing the prices uses `pricing.py`. The unmodified evaluator, data origins, and licensing are documented in [source_notes.md](source_notes.md).

The chart below is calculated from the supplied vector using the official pulse matrix. The two panels split the same signal at sample 1,350. Run `python diagnostics.py` to regenerate the chart and its sample-level CSV.

![Target, reconstructed waveform and squared error](signal.png)

## Measured intervals

The `timing.csv` milestones use UTC. The starting timestamp is the first task clock read. Research covers the official materials and data checks. Implementation covers the first working solver, including pattern construction and the initial LP computations. Optimization runs from the launch of the first fleet search through the last verification. That interval includes further algorithm development, secondary runs and documentation done concurrently with the live searches. Each wall-clock interval is counted once. Final packaging and delivery are timed separately in the accompanying response.

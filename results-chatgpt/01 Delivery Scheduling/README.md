# Delivery Scheduling · offline reproduction

The two JSON files are complete decision vectors. The station table and score refer to the optimized row order in `best.json`. The ID-ordered version in `canonical.json` makes the numeric effect easy to check. See [the method and results](approach.md).

## Quick start

From the extracted folder, use Python 3.12. The tested environment used CPython 3.12.16 on Linux x86-64. The main optimizer and verification steps use Python and the libraries in the requirements file. Generating new station windows also uses g++ with C++17 support. The tested compiler was g++ 14.2.0.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python solve.py verify
python solve.py verify --vector canonical.json
python solve.py polish
python solve.py decode --evaluation 145
python solve.py replay
```

Each command creates a new folder under `runs/` with the start time, its own CSV and best vector. All paths are relative to the project root. Verification checks the SHA-256 digests of the original ESA files and evaluates the reconstructed vector only after checking that it matches the JSON exactly. The polish command starts from the ID-ordered vector and repeats the subset dynamic program. Replay checks every saved score. No account is needed.

## Rebuild or extend the search

```bash
python solve.py optimize --seconds 300
python solve.py continue --seconds 60 --flex 250
python solve.py explore --orders 5 --seconds 8
python solve.py fresh --rounds 30 --orders 5 --seconds 8
```

- **Optimize** reconstructs the assignments from `champion_windows.txt`, with no saved assignment as input. The original winning MILP used a 140-second limit and seed 10030. The default allows more time on slower machines. This mode targets the recorded mass floor, then runs the rounding step when the station has at most 25 deliveries. If no qualifying solution appears before timeout, the command reports that failure.
- **Continue** warm-starts from the best JSON and allows handovers to move by the stated number of millidays. **Explore** starts from a saved pool of station orders and cuts. It gradually admits transfers further from the best fractional prices. **Fresh** builds a pool from the database, using the C++ numerical kernel called by Python. The `--seconds` limit is per MILP. These are heuristic searches. Different run times, libraries and processors can change the results.
- The optional CP-SAT experiments use OR-Tools. The other modes use NumPy, matplotlib for the ESA import, and HiGHS. Running the optimizer does not contact the competition site.

### Recreate the selected windows

```bash
python dual/three.py --output windows_three.txt
python solve.py optimize --windows windows_three.txt --seconds 300
```

The Python driver compiles the three-material pricing kernel and starts it from ten saved window proposals. It uses seed 712397, 320 rounds and 23,000 moves per round. It checks the stream against the recorded digest. The final row of the original stream matches the winning windows. The stream is also archived in `experiments/three_windows.txt`. A row contains 12 one-based station IDs in chronological order, 11 closing times in millidays and a trailing proxy. The next station starts 1,000 millidays after a cut. After assignment, each window is tightened to its actual first and last arrival. The two outer limits are 0 and 80 days.

The auxiliary scripts offer additional experiments. For example, these commands screen proposals by fractional LP value, cross over handover times, and explore alternative prefixes and suffixes.

```bash
python screen.py screened.txt experiments/three_windows.txt
python neighborhood.py crossover.txt windows.txt
python branches.py branch_pool.txt 1550 9.620 12 0 6 windows.txt
python permutation.py 0 1 prefixes.txt experiments/initial_pool.txt
python dual/suffix.py
```

The suffix driver provides a new sweep of all ordered four-station endings. Its starts and seed can be changed independently. No exhaustive claim is made for combined orders and cuts. In particular, two different windows can have the same fractional score and different integer optima.

## Evaluation log

The first 148 rows include the search and reruns. The next 148 rows are a full verification replay, marked `replay`. There were 113 distinct decision vectors. All scores and all four constraints were preserved. The first occurrence of the best vector was evaluation 145, after 895.238957 seconds of the optimization run. The CSV retains duplicates, with global chronological numbers, worker-local numbers, stage, elapsed wall time, official score, feasibility, bounds, delivery count and all four constraint values.

The log counts every invocation of ESA's fitness function. Provisional station windows, fractional LP solutions, internal branch-and-bound nodes and subset sums do not have a complete ESA score. Only complete schedules passed to the evaluator have CSV rows. An evaluation can therefore be separated from the next by a long solver run.

To reconstruct a vector, Base64-decode `assignment_base64` to 340 bytes in ascending asteroid ID order. Each nonzero byte stores a station in its high four bits and an opportunity in its low four bits. Zero means unassigned with station 0 and opportunity 1. A blank `asteroid_order` means IDs 1 through 340. Otherwise use the listed permutation when emitting triples. Compute the 12 windows in station ID order from the extreme assigned arrival times. The supplied decode command performs these steps.

## Data and provenance

- [Official description](https://optimize.esa.int/challenge/spoc-delivery-scheduling/About) and [problem page](https://optimize.esa.int/challenge/spoc-delivery-scheduling/p/delivery-scheduling)
- [ESA Python evaluator](https://api.optimize.esa.int/media/problems/spoc-delivery-scheduling-delivery-scheduling-1679475416464.py) and [candidate database](https://api.optimize.esa.int/data/spoc/scheduling/candidates.txt), included unchanged in the required relative layout. The text describes opportunity IDs up to 8. The local evaluator's upper bound is 7. The only eighth option, asteroid 138 to station 2, is excluded. It has zero material C.
- The leaderboard snapshot includes the read-only request URL, retrieval time and public scores. The optional `python leaderboard.py` refreshes the snapshot and requires network access. No submission code is called.

## Measured times

Times are UTC on 18 December 2026. Research began at 16:47:09.639. Initial implementation began at 16:48:56.498. The optimization clock started at 16:50:39.463 and the final search stopped at 17:07:12.742. Wall-clock durations were 106.859 seconds for initial research, 102.965 seconds for initial implementation and 993.280 seconds for optimization, including concurrent refinements. The final replay and packaging followed. The accompanying response gives the total through delivery.

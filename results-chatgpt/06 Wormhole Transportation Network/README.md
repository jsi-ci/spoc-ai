# ESA SpOC 2 · Wormhole Transportation Network

This package searches locally, verifies a saved decision vector, or replays an evaluation log. It has no submission functionality. See [approach.md](approach.md) for the method and result.

## Quick start

Use CPython 3.12 in the extracted directory. The tested platform was Linux x86-64 with Python 3.12.16. Use a fresh virtual environment.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python optimize.py --verify best.json
python optimize.py --output new-run
python optimize.py --replay evaluations.csv
```

On Windows use `.venv\Scripts\activate` in Command Prompt. Use a new output directory for each run or omit `--output` to get an automatically named directory.

The first invocation fetches ESA's [original evaluator](https://api.optimize.esa.int/media/problems/spoc-2-wormhole-transportation-network-wormhole-transportation-network-1681920301841.py) and [database](https://api.optimize.esa.int/data/spoc2/wormholes/database.npz). The downloader checks both SHA-256 digests before loading either file. To stage the files for offline use, run `python prepare.py` while connected. You can also put the original files at `official.py` and `data/spoc2/wormholes/database.npz` beside the program. Those files remain unchanged. No account, API token, commercial solver, GPU or remote optimization service is needed.

## Running another search

The default search reads only the original network and evaluator. It does not initialize from the included result. It writes the successive improving route pairs to `pairs.json`, evaluates their completed fleets, and saves the best feasible vector and the CSV in the specified output directory. Running `--verify` and `--replay` also creates new logs. The original log is never overwritten.

- `--cache new-run/dual` reuses arc prices computed by a previous search.
- `--price 0.06` sets the default cutoff on the reduced cost of a walk through each arc. Larger values admit more arcs and can substantially increase search time.
- `--nodes 18000` limits the branch search. `--seed 109` controls tie breaking.
- `--cutoff 273.8` prunes branches whose relaxed objective already exceeds this target. It is not a scored route. Increase it to allow higher-cost candidates.

The order of floating-point ties and LP bases can vary across platforms. The supplied decision vector allows verification independently of the search trajectory.

## Log and scope

Each CSV row represents one complete local call to the original `udp.fitness`, including repeat checks. `paths_json` stores twelve ordered arrays of departure nodes in ship order 0 to 11. Append zeros on the right of each array to length 500, then concatenate them. ESA adds the destination, node 105. The resulting 6,000 integers are the entire decision vector. A row is feasible when both equality violations are zero and the window constraint is nonpositive.

The supplied log merges calls chronologically. `elapsed_seconds` measures wall time since the main optimization started. `run_elapsed_seconds` measures time from the corresponding run's start. The log includes the original search, independent checks and a fresh run of the packaged algorithm. A standalone rerun creates its own log starting at zero. The primary search also tried LP rounding, circuit search, wider arc sets and partially fixed routes. Partial paths, fractional LP solutions and branch bounds have no ESA fleet score. They are excluded from the count. The package implements the search that reproduced the best result.

## Source files

| Module | Purpose |
| --- | --- |
| optimize.py | Command line, verification, replay and run orchestration |
| prepare.py | Retrieve and verify the two public ESA inputs |
| network.py | Read the network and match ESA's input precision |
| reduce.py | Build the flow relaxations, separate cuts and price arcs |
| pathlp.py | Restricted two-route model and connectivity cuts |
| search.py | Branch on fractional flows and extract simple paths |
| fill.py | Complete the other ten routes |
| evaluate.py | Score, log and save complete vectors |

ESA's [challenge description](https://optimize.esa.int/challenge/spoc-2-wormhole-transportation-network/About), Dependencies and Problems tabs, [problem page](https://optimize.esa.int/challenge/spoc-2-wormhole-transportation-network/p/wormhole-transportation-network), [SpOC rules](https://act.esa.int/projects/spoc-2023/) and official file-format helper supplied the problem definition and reporting context. The example chromosome was intentionally left unread to respect the exclusion of existing solutions. No competitor solutions, implementations or solution descriptions were consulted.

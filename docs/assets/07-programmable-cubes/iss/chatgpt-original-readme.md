# ESA Programmable Cubes · local optimization

Read [Approach.md](Approach.md) for scores, leaderboard comparisons and the method. The authoritative outputs are in [results](results/). The search is stochastic and the best vectors are supplied, so their verification does not require repeating the optimization.

## Run locally

Tested with Python 3.12.16 on Linux. For optimization, install GNU g++ with C++20 and the GNU standard library headers. I used g++ 14.2. The Python optimizer chooses neighborhoods, retains alternative incumbents, calls the compiled search kernels, and scores the proposals using ESA’s Python evaluator. The compiler is unnecessary for replay. The scripts need write access to this directory for caches and compiled kernels. All problem data are included.

Run these commands from this directory. Choose fresh output filenames.

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python replay.py --out verified.csv
python check_moves.py
python replay.py --problem ISS --evaluation 7522 --out one_record.csv
```

The first invocation can take longer while Numba compiles ESA’s functions. The replay script checks the integer bounds and terminators, calls each original UDP’s fitness function, and counts the typed matches independently. The second script checks that every command was accepted. No competition account, web request, or submission is needed.

## Optimize

Each of the following runs starts from ESA’s original arrays. The program writes a CSV and the best compact JSON under the supplied output stem. The number of rounds is adjustable. The initial solution generator stops after a successful join and retries failed joins up to the requested trial count.

```bash
python optimize.py ISS runs/iss --seed 1 --rounds 20
python optimize.py JWST runs/jwst --seed 1 --rounds 20
python optimize.py Enterprise runs/enterprise --seed 1 --rounds 20
```

These three commands rerun the final improvement stages from the exact intermediate solutions produced during this work. For a continuation, replace a seed file with the desired vector in `results/`. Equal-cost tie breaking may depend on the compiler and Python version.

```bash
python optimize.py ISS runs/iss_final --warm seeds/ISS.json --seed 92084 --rounds 240
python optimize.py JWST runs/jwst_final --warm seeds/JWST.json --seed 92084 --rounds 50
python optimize.py Enterprise runs/enterprise_final --warm seeds/Enterprise.json --seed 92084 --rounds 28
```

The earlier experiments have their own code and logs. The ISS beam and refinement are in `iss_search/`. The paired surface planner is in `reverse/`. The first dynamic programs are in `polish/`. The exploratory planners in `meet/` use `sh build.sh` or `sh dual.sh`, followed by e.g. `python run.py ISS 1 1 trial 5000` or `ENGINE=./dual python run.py ISS 1 4 other 5800`. These intermediate directories report their own bests. Only `results/` contains the final consolidated bests. The `campaign/` directory holds outputs of the integrated optimizer. The `checks/` and `audit/` directories record independent replays.

## Vectors and CSVs

The full JSON arrays in `results/` are 12,001, 60,001 and 200,001 integers respectively. Pairs are zero-based cube ID and command. A cube ID of −1 stops evaluation. Padding uses alternating −1 and 0 followed by the required final −1. Compact arrays stop at the first −1.

Each problem’s consolidated CSV orders all evaluation events by completion time. The clocks include unsuccessful candidates and repeated evaluations. The clock for each problem starts at its first search run. Independent runs overlapped. To avoid a spreadsheet’s text-cell limit on long Enterprise rows, use Python’s CSV module or the replay script.

| Field | Meaning |
|---|---|
| evaluation | One-based, chronological event number within this problem |
| elapsed_s | Seconds since the first optimization run for this problem |
| score, matched, commands | Evaluated fitness, typed overlap, and commands before termination |
| stage | `search` for the fast simulation, `udp-replay` for its later ESA check, `official` for direct optimization with ESA, or `verification` for milestone checks |
| utc, run_elapsed_s | Event time and seconds from this particular run or replay batch |
| run, source_file, source_row | Run file or audit batch, original trace file, and original evaluation number |
| move_codes | Full space-separated sequence of integers. Apply `divmod(code, 6)` to each integer, concatenate the pairs and append −1. The decoder is in `replay.py`. |

For a count of search candidates, select `search` and `official`. For ESA evaluator calls, select `udp-replay`, `official`, and `verification`. A fast evaluation and its replay share `source_file` and `source_row`. Internal graph nodes, partial paths and assignment bounds do not receive a full fitness and are excluded. Raw solver logs use their own codecs. `gather.py` decodes them. Running `python consolidate.py` in a working copy regenerates the packaged results and checks every representation against its original log.

## Sources and timing

The [source manifest](official/SOURCES.md) identifies ESA’s original files, hashes, model credits and license. [boards.json](boards.json) records the dated public standings with anonymized participant IDs. `fetchboards.py` is an optional read-only refresh using curl. Run it in a different directory to preserve the snapshot. It requests scores, dates and identifiers only.

[The score summary](results/scores.json) records full precision, first winning times, and measured UTC boundaries. Research covers the first recorded task action through collection and inspection of the official materials. Initial implementation ends at the first optimization run. Optimization covers the first run through the last search evaluation, including further development, trials and concurrent verification. Final verification and packaging follow. These phases partition wall time without adding overlapping worker times.

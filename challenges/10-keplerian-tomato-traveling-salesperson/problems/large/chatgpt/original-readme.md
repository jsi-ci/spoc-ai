# Keplerian Tomato Traveling Salesperson

The archive contains the independently developed Python optimizer, its C++17 numerical kernels, the unmodified ESA evaluators and both sets of instance files. Read [Results.md](Results.md) for scores, methods and limitations. All computations are local. No submission code runs.

## Reproduce the scores

Use Linux x86-64. The shared libraries use the Linux ABI and the CSV writer uses POSIX file locks. The reference run used CPython 3.12.16, NumPy 2.3.5, SciPy 1.17.0, Matplotlib 3.10.8, PyKEP 2.6.4 and g++ 14.2.0. ESA's Python UDP directly imports NumPy and PyKEP 2.x. Calling it directly does not require pygmo.

From the extracted KTTSP directory, use the supplied conda environment or an existing environment with the dependencies.

```bash
conda env create -f environment.yml
conda activate kttsp
python verify.py
python rank.py
```

The verifier needs no compiled search kernels. It parses the archived solutions through ESA's reader, checks the logged representations, then runs the official fitness function on each selected solution using both data sources. It recomputes every transfer and writes details in the new output directory. The ranking script uses the frozen public scores, inserts the local results and recalculates the point totals. No network connection is needed after installation.

The run here used a smaller installation of the same PyKEP build. If PyKEP is missing from an existing Linux x86-64 CPython 3.12 setup with NumPy, SciPy, Matplotlib, curl and the C++ runtime, the following alternative downloads and checksums the three pinned conda-forge archives. It installs a subset locally. The Python entry points automatically add it to the import path.

```bash
python -m pip install zstandard==0.25.0
python esa_sources/setup_pk.py
```

## Run the search

Install GNU Make and a C++17 compiler if using the smaller installation. Each invocation below generates tours from the input orbits. To optimize just one size, replace `all` with `small`, `medium` or `large`.

```bash
make -j2
export KTTSP_OUT="$PWD/new-search"
python solve.py all
```

Use a new output directory for an independent clock and empty incumbent set. The default is `runs/`. The solver keeps the best feasible route in each problem's JSON file and appends complete evaluations to its CSV. The archived results stay in `results/`. The tuned launcher uses the most promising settings identified during the experiments. Its selection of departure targets and epochs on Medium is specific to the ESA instance. Its results can depend slightly on compiler, floating-point implementation and pruning decisions. Replay the archived vectors for the exact results of the recorded campaign.

## Code map

- `timing.py` binds to the search library, calls ESA and logs complete evaluations. `fast.hpp`, `timing.hpp` and `cross.hpp` handle propagation, Lambert branches, flight durations and launch opportunities.
- `sm_dp.py` implements Small subset DP. `sm_polish.py` uses SciPy with ESA's delta-v function. [Additional Small experiments](small_experiments/README.md) include a second graph model and wider searches.
- `search.py` and `beam.hpp` provide the common beam search. `stages.py`, `condition.py`, `limits.py` and `mid.py` generate and merge Medium prefixes and reversed segments. `accurate.py` and `experiments.py` implement additional sweeps.
- `hybrid.py`, `dense.py` and `dense.cpp` handle the Large rings and connectors. `retime.py` tightens the schedule for any current incumbent using progressively finer searches.
- To run the broader Medium experiment sequence in a fresh output directory, run `python stages.py start middle end`, `python accurate.py`, `python experiments.py`, `python condition.py`, `python mid.py` and `python retime.py medium` in order. Some experiments use up to six worker processes. `python search.py medium --help` and `python hybrid.py --help` list the beam settings. `make tests` builds the optional Small checks and a transfer test runnable with `python fast_test.py`.

## Reading the files

The archived CSVs each use a local evaluation sequence starting at 1 and a shared elapsed clock in seconds. The `x` field is a complete JSON array. For N targets, its first N−1 values are departure days, the next N−1 are flight days, and the final N are zero-based integer target IDs. Use a CSV reader with JSON parsing. A Large vector can exceed the cell display limit of spreadsheet software.

```python
import csv, json
with open("results/large.csv", newline="") as file:
    rows = list(csv.DictReader(file))
best = min((r for r in rows if r["valid"] == "1"), key=lambda r: float(r["score_days"]))
x = json.loads(best["x"])
print(best["evaluation"], best["score_days"], len(x))
```

The three equality residuals must be zero and excess exceptions must be at most zero. The separate bounds and chronology flag covers the chromosome domain and the stricter time limits. All complete evaluations are included, including repeated scores, solver tests and labeled replays. Individual flight feasibility probes, continuous constraint roots and unfinished prefixes do not define scores for whole missions. The run log is a record of experiments as they occurred, with some early searches using earlier kernel revisions. The last two records per instance are the replays performed after the row counts in `results/audit.json` were read.

Each archived JSON contains the winning vector and ESA fitness. Each SOL contains the same vector as whitespace-separated numbers. Files ending in `-transfers.csv` give the selected trajectory one leg per row. The `clock` file is the optimization start in Unix nanoseconds. The public snapshot and source links are in `leaderboards.csv` and [Sources.md](Sources.md).

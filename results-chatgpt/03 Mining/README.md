# Mine the Belt

The best local score is **−11.046300325581022**. Running the selected search again found the same 60-stop route. The public leaderboard comparison, algorithm and evaluation conventions are in [approach.md](approach.md).

## Run on Linux x86-64

Run all commands from this directory. The ESA module reads its catalogue relative to the working directory. Use an ordinary Python process with assertions enabled.

```bash
conda env create -f environment.yml
conda activate mine-belt
python verify.py
python check_log.py evaluations.csv
python solve.py --jobs 6
python verify.py new_run/best.json --folder new_run
```

The first command after activation scores the saved result, reconstructs the full 30,000-entry vector and checks every transfer. It writes to `verification/`. This path needs only Python, NumPy and PyKEP. The second audits CSV structure, numbering, timestamps and chronology. The solver creates its own graphs, builds the C++17 kernels on demand, and records the result in `new_run/`. Use a fresh `--folder` for each separate run. A second call with the same folder continues its evaluation counter and elapsed clock on the same system boot.

The optimizer uses Python for search orchestration, the constrained time optimizer and all scoring. C++17, OpenMP and ctypes accelerate orbital calculations and discrete search. The default compiler is g++ or the executable selected by CXX. The original run used CPython 3.12.16, NumPy 2.3.5, SciPy 1.17.0, matplotlib 3.10.8, PyKEP 2.6.4 and g++ 14.2.0. Use a 64-bit machine with several GB of RAM and at least 3 GB of free work space. Two forward graphs and their reversals take about 1.8 GB. The solver reuses these binary caches if present. Move them aside before changing the catalogue or graph parameters. Use `python solve.py --quick` to stop after the first graph and beam pass.

### Alternative setup used for this run

With CPython 3.12, g++, GNU tar, curl and zstd installed, the optional installer extracts pinned conda-forge PyKEP and Boost runtime packages to a private directory. It verifies downloads against SHA-256 digests. The bundled catalogue and evaluation module require no downloads.

```bash
python -m pip install -r requirements.txt
python bootstrap_pykep.py
./kep-env/py verify.py
./kep-env/py solve.py --jobs 6
```

PyKEP 2.x is required for the ESA API. The pip file alone does not install it. No compiler is needed to verify the saved result in the conda environment.

## Files and reproducibility

- `best.json` holds three arrays in order, asteroid IDs, arrival days and stay days. `chromosome.json` contains the exact padded ESA vector. `route.csv` gives per-leg delta-v, tank fractions, harvest and cumulative totals. The uncredited test asteroid is stop 0.
- `official.py` and `data/spoc/mining/candidates.txt` are unchanged ESA inputs. The verifier checks their hashes. `verification.json` reports the audit. `records/` contains the leaderboard response and query, original run clock, CSV audit, and search diagnostics. The numeric values printed by the optimization kernels use positive yield. The log and verifier use the negative ESA score.
- `solve.py` reruns the successful branch from the catalogue. It neither reads the archived route nor needs the historical log. The fixed seeds came from the exploratory sweeps. Other machines may choose different nearly tied routes due to floating-point or compiler differences. Use the saved JSON for exact replay.
- `evaluate.py` logs each call to the original evaluator. The final CSV field is the same JSON representation as the best route. To evaluate an arbitrary row, pass its final field to `evaluate.parse` and then call `evaluate.Log("recheck").score(route, "recheck")`. This function returns positive yield and a new evaluation number.
- `records/experiments.md` lists the exploratory commands. Those experiments include rejected and repeated candidates. They are unnecessary for reproducing the selected result.

No code contacts the competition service or submits a vector. Only the optional package installer needs a network connection after extraction.

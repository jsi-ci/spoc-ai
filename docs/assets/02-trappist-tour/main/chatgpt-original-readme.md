# TRAPPIST Tour optimizer

See [approach.md](approach.md) for the result, method, constraints, and score interpretation. No account or competition access is needed for local scoring.

## Install on Linux x86-64

Use CPython 3.12 and a system with a modern C++ runtime, g++ and glibc. I used GCC 14.2 and Python 3.12.16. The verification command needs no compiler. From the extracted directory run

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python install_pykep.py
sh run.sh verify.py best.json
```

The installer downloads three pinned conda-forge binaries into a local deps directory and checks SHA-256 digests. These are PyKEP 2.6.4 and its two Boost 1.88 runtimes. The Python packages are version-pinned in requirements.txt. After setup the program works offline. The included esa.py is unchanged. Preserve its line endings for hash verification. See NOTICE.txt for attribution.

## Run

```sh
sh run.sh optimize.py --quick --out quick_run
sh run.sh optimize.py --threads 8 --out full_run
```

Either command creates a new run directory. The quick option runs the pilot and wider search. The full command follows the optimization schedule, using fixed seeds and up to eight processes. Lower the process count with --threads. Use a fresh output directory for each run. The first search builds orbits.so locally from orbits.cpp. Set CXX to a C++17 compiler path if needed. No network request or website submission occurs during search or verification.

The main outputs are best.json, front.csv, evaluations.csv, and summary.json. Worker records are preserved in workers. To compute archive scores after each phase run

```sh
sh run.sh progress.py full_run/evaluations.csv full_run/milestones.csv
```

## Audit the supplied result

The archive includes the best vectors and their objective values. The large evaluation log is supplied separately. The supplied run was developed in stages. Its replay phase also checked the packaged generator on the pilot seeds. A fresh search omits this extra quality check. Tiny differences in floating-point calculations can change branch choices, particularly in local refinement. Use the supplied JSON to reproduce the reported score directly. The leaderboard number in the summary is a fixed observation on 18 December 2026.

- `evaluation` numbers completed calls in time order across workers. `elapsed_s` is wall time, including the intervals between batches. `final_member` is the index in the saved set, blank otherwise. Repeated evaluations are retained.
- `vector` is a JSON array containing all ESA variables in official order. `seed_parameters` holds boost and braking magnitudes in km/s, flight-path angle and tilt offset in radians, and the crossing sign at c. Verification needs only the complete vector.
- `delta_v_m_s` and `days` are the two objectives. `eq` must be zero and `ineq_m` nonpositive. `score_single` is the official negative hypervolume for the single feasible vector. Set scores cannot be summed from individual scores because their rectangles overlap.
- `front.csv` lists the first evaluation of each selected vector and the area lost by removing it. `milestones.csv` shows the cumulative best set available at each stage.
- `timing.json` records the measured phase boundaries through local validation. The accompanying response gives end-to-end wall time through delivery.

The log covers every call to the official trajectory evaluator. Iterations on incomplete legs and residuals used to determine whether a valid flyby exists are internal equations. No ESA score exists for a partial trajectory.

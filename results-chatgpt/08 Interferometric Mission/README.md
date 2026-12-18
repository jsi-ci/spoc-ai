# Running the Interferometric Mission optimizer

Read [Interferometric-Mission.md](Interferometric-Mission.md) for the method and results. The three JSON files in `results/` each contain the full component-major `decisionVector` accepted by the corresponding ESA evaluator. No program submits anything.

## Quick start

Use a Linux x86-64 machine with CPython 3.12, a C++17 compiler such as g++, and the system packages in [repro/README.md](repro/README.md). Python manages the optimizer, annealing, restarts, feasibility, vector reconstruction and logging. A small C++ shared library accelerates marginal baseline counts and geometric joins via ctypes. The command-line driver builds it in a temporary directory. The official evaluators and cached state transition models are included.

Run from the extracted directory. Each output directory must be new.

```bash
bash repro/install.sh
.venv/bin/python run.py check all --out checks
.venv/bin/python run.py solve all --out new-search
```

The installer pins ESA's required heyoka 3.2.0 using verified conda-forge archives and installs the pinned Python dependencies. The solver needs no network. The optional commands below run just one problem, replay a particular search, regenerate the cached propagation matrices, or rescore entire CSV files.

```bash
.venv/bin/python run.py solve halo --out new-halo
.venv/bin/python run.py repeat dro_19 --out new-repeat
.venv/bin/python run.py matrices all
OPENBLAS_NUM_THREADS=1 MPLBACKEND=Agg .venv/bin/python audit.py --jobs 6 --out replay logs/dro.csv logs/halo.csv
.venv/bin/python boards/estimate.py -0.14285714285714285 -1.7209994051160025 -1.9851279000594886
```

- `solve` reconstructs the most successful chain for each problem from its random seed. DRO follows runs 1, 5 and 19. HALO follows 7, 20, 29, 34 and 37. The archived kernels reproduce the earlier search variants. The solver uses the previous stage's best grid and does not initialize from the delivered winners.
- `repeat` accepts any named run in `runs.json`, with exactly its recorded initial grid, seed, settings and engine. This includes the exploratory runs. The order of ties can vary across compilers, CPUs or numerical libraries. A saved vector can be checked independently of search reproducibility.
- `check` verifies bounds, grid and ESA fitness of the three float vectors. `matrices` overwrites the two model caches using the unmodified ESA files. The full audit reconstructs real states from every large grid and calls the unmodified evaluator again. Parallel jobs are split by file. The original audit used one file per run before collation.
- `boards/estimate.py` reproduces the combined placement from the saved anonymized data. `boards/retrieve.py` is an optional read-only network refresh. See [boards/SOURCES.md](boards/SOURCES.md).

## Reading the logs

The three search CSVs are in `logs/`. The initial population, rejected trials, repeated grids and all other scored proposals are retained. The kernel also considers individual cells, geometric compatibility and partial plane gains. These intermediates are not complete scored constellations.

| Column | Meaning |
|---|---|
| evaluation | One-based evaluation index in problem completion order |
| elapsed_s | Seconds since the first search started for that problem, including gaps between parallel batches |
| run_id, run_evaluation, run_elapsed_s | Exact worker run, one-based local index and elapsed time within that run |
| score | Objective minimized by ESA |
| grid | Full scored formation in the encoding below |
| pairs_0, pairs_1, pairs_2 | Distinct nonzero displacements up to sign, summed over planes at each epoch |
| esa_score | Score on an independent replay through ESA's original Python code |
| replay_start_unix_ns, replay_elapsed_ns | UTC Unix start stamp and elapsed time for the matching replay, both in nanoseconds |
| decision_vector | Space-separated input values where the float vector was evaluated directly |

Split `grid` into blocks of nine ASCII characters per satellite. A block stores x, y, z at epoch zero, then epoch one, then epoch two. A is 0, B is 1 and U is 20. VVV denotes a cropped satellite. For Tiny DRO, valid letters end at K. `problem.decode` converts this representation to integers and `problem.witness` recovers a float vector. Many float states can represent the same grid. Tiny uses one run and calls ESA directly, so it only needs the problem index, elapsed time, score, grid and float vector.

`runs.json` records Unix nanosecond start and end stamps and search parameters. `logs/validation.csv` records five additional direct checks of interim and final large vectors. The start of each of these single-candidate tests is in its row. `logs/verification/checks.csv` records the independent check of the delivered JSON files. The `logs/reproduction/` directory holds the clean-install rerun logs, separate from the original experiment. Direct verification and repeated executions do not add new search discoveries.

## Official material

The three files under `official/` came from the problem metadata in [ESA's challenge](https://optimize.esa.int/challenge/spoc-3-interferometric-mission/About). Their download URLs are in `boards/scores.json` and their SHA-256 digests in `official/SHA256SUMS`. These files are unmodified and retain ESA's Mozilla Public License 2.0 notices. They matched the three programs in [ESA's challenge repository](https://github.com/esa/SpOC3/tree/main/Challenge%202%20Interferometric%20Mission) byte for byte.

The review also covered the About page, Dependencies, the three problem descriptions, public rankings, the official tutorial and its reconstruction data, and the [submission file helper](https://api.optimize.esa.int/data/tools/submission_helper.py). The tutorial images are for an optional visual demonstration and are not needed for evaluation. The search did not use any participant vectors, source code or solution descriptions.

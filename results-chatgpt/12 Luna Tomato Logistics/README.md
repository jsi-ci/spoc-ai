# Luna Tomato Logistics

Run from the extracted project root. See `REPORT.md` for the scores, timing and leaderboard comparison. The package contains all five inputs, ESA's Python evaluators, the best decision vectors, the search programs, and logs with full representations. No optimization or verification command uploads anything.

## Environment

The tested system was x86-64 Linux, Python 3.12.16 and GCC 14.2.0. Matching uses a Python controller with C++17 inner loops built on demand by `g++`. Its saved-vector checks require only NumPy. The trajectory solver uses SciPy, heyoka and ESA PyKEP 2.6.4. Use the following in a fresh Python 3.12 virtual environment.

```bash
python -m pip install -r requirements.txt
python pk2.py
source pk2.env
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python matching/solve.py i --check
python matching/solve.py ii --check
python -m trajectory.run check
```

The setup helper downloads checksum-pinned conda-forge binary packages for PyKEP 2.6.4 and its Boost libraries. It extracts their library directories to the project-local `.pk2` directory. Source `pk2.env` from the extracted root in each shell. Alternatively, supply a compatible PyKEP 2.6.4 environment and skip both PyKEP setup commands. PyKEP 3 changed the orbital-element conversion signature. The original ESA evaluator expects version 2. The setup downloads dependencies. The searches and checks run offline.

## Reproduce the searches

```bash
python matching/solve.py i --recipe
python matching/solve.py ii --recipe
python -m trajectory.run warm --iterations 11
```

To rebuild the trajectory library as well, use `python -m trajectory.run cold --iterations 11`. The continuous optimization is sensitive to numerical differences. The archived results are the exact inputs used for verification. Read `matching/README.md`, `direct/README.md` and `trajectory/README.md` for details and options.

## Locate the evidence

| Item | Location |
| --- | --- |
| Matching decision vectors | `matching/matching-i.json`, `matching/matching-ii.json` |
| Matching evaluation logs | `matching/matching-i.csv.gz`, `matching/matching-ii.csv.gz` |
| Trajectory evaluations and vectors | `results/trajectory/evaluations.csv` and adjacent JSON files |
| Input and evaluator provenance | `official/urls.json`, `official/sha256.txt` |
| Public scores and hypothetical ranks | `standings.json`, `comparison.json`, `ranking.py` |

The compressed CSVs open with Python's gzip module or a standard decompressor. Each matching row carries the full packed vector. The trajectory CSV refers to the adjacent full JSON vectors. The individual solver notes explain the encodings and time origins. The results are private local estimates of placement. No participant vectors, source code or solution write-ups were used.

The ranking program reads the saved standings by default. Its optional `--refresh` flag performs a public, read-only ESA metadata request and replaces the local snapshot. All problem scores are minimized. The combined challenge points are maximized.

# SpOC 2 offline optimizer

The Python driver runs the search, writes the evaluation history and verifies the population locally. It contains no competition submission step. See [approach.md](approach.md) for the method and result.

## Install

Tested on Debian 13 x86-64 with CPython 3.12.16 and GCC 14.2. The full search uses eight forked processes and a C++17 graph kernel compiled by g++. Verification uses the published Python evaluator and requires no compiler. From the extracted project directory, create a fresh virtual environment.

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python install_pykep_linux.py
.venv/bin/python -m pip check
```

The installer fetches and verifies three pinned conda-forge archives for PyKEP 2.6.4 and Boost 1.86.0. It extracts the required files into the virtual environment only. The evaluator calls the PyKEP 2.x epoch API. The pip packages are pinned to the tested versions. Install dependencies with network access before offline use. The included environment.yml is an alternative conda specification. The commands above were the setup used for scoring.

## Reproduce the result

```bash
.venv/bin/python run.py verify --out replay
```

This loads best.json, checks hashes for the official code and rover data, checks bounds and integrality, calls udp.fitness for each design, verifies both constraints and computes combine_scores. A separate area sum checks the PyGMO result. Expected score is **−6484.75753784174**. Preserve all digits in the JSON because small orbital changes can alter visibility. Use the normal Python interpreter with assertions enabled.

## Run the optimization

```bash
.venv/bin/python run.py search --out experiment
```

Use a new output directory for each command. The driver orchestrates the stages that produced this result, including the initial calibration checks. It builds paths.so locally. The random seeds and experiment sizes are in the Python sources. The search starts from generated candidates and the supplied outer-orbit seeds. It never uses best.json as search input. Floating-point differences across builds or processors can change the evolutionary trajectory. The exact saved result can always be tested separately with the verification command. The optional --workers flag sets the official evaluation process count only.

The supplied geometry/high.log contains outer-constellation seed parameters from a geometry-only search. Those preliminary calculations omit the inner constellation and both quality factors. Their coverage statistic is not a solution score. To regenerate the seeds separately, use the following commands in the project directory. The supplied seed file preserves the values used in the run.

```bash
g++ -Ofast -march=native -fPIC -shared geometry/geom_high.cpp -o geom_high.so
.venv/bin/python -m geometry.preselect > regenerated-seeds.log
```

## Outputs and audit trail

- **best.json** holds 100 complete 20-variable vectors in ESA order. **frontier.csv** gives each vector’s exact objectives, signed constraints and the score loss if that design is removed.
- **score.json** contains the original local score, minima, independent check and maximum screening differences. **counts.json** and **audit.json** record counts, log digest and the first and last completion time for each stage in seconds from optimization start.
- **The separate CSV log** contains 1,013,283 completed evaluations, including duplicates. Results are ordered by wall-clock completion. The columns evaluation and elapsed_s give a global sequence number and elapsed seconds from the first optimization stage. Worker numbers and local evaluation numbers identify the source stream. The last 20 fields reproduce the decision vector. Angles are in radians and rover indices are zero-based. Use a parser that preserves round-trip precision.
- **screen** marks 1,013,077 accelerated evaluations. Each call returns one full design after solving the inner rover choice. **ESA** marks 206 unmodified fitness calls, comprising six calibration checks, the 100 selected designs and a separate 100-design replay. A new search writes the initial checks and validation. Run verify separately for the replay.
- **J1** and **J2** are the normalized communication and infrastructure costs. Both are minimized. Both signed constraints must be at most zero. The audit found 2,717 infeasible rows and zero out-of-bounds vectors. **single_score** is the signed hypervolume for the feasible design alone, zero for infeasible or noncontributing points. These scores cannot be summed because rectangles overlap. **verified_design_id** maps verified rows to frontier.csv. **completed_set_score** appears on the final row of each complete 100-design validation.
- To merge a fresh search and matching replay as in this delivery, first use separate empty output locations for the two commands. Then run the merge utility with the search and replay folders. Its output path must be new. For example, after the search above, run the following.

```bash
.venv/bin/python run.py verify --file experiment/best.json --out replay-of-search
mv experiment/evaluations.csv experiment/search_only.csv
.venv/bin/python merge.py experiment replay-of-search
```

## Provenance

I used ESA’s [challenge description](https://optimize.esa.int/challenge/spoc-2-quantum-communications-constellations/About), [dependencies](https://optimize.esa.int/challenge/spoc-2-quantum-communications-constellations/Dependencies), [problem page and standings](https://optimize.esa.int/challenge/spoc-2-quantum-communications-constellations/p/quantum-communications-constellations), [evaluator](https://api.optimize.esa.int/media/problems/spoc-2-quantum-communications-constellations-quantum-communications-constellatio_BpXhIVq.py), [rover database](https://api.optimize.esa.int/data/spoc2/constellations/rovers.txt), [format helper](https://api.optimize.esa.int/data/tools/submission_helper.py) and [official project files](https://github.com/esa/SpOC2/tree/main/Quantum%20Communications%20Constellations). The supplied udp.py and rover data match the project files byte for byte. ESA’s About page also links to an older scorer that omits the factor of 10,000. The evaluator linked on the problem page implements the displayed scale. ESA lists Python 3.9 for its original tests without a full server package lock. The score is a local comparison using the recorded versions.

The evaluator returns two objectives followed by two signed inequalities at Python indices 2 and 3. It uses different coordinate mappings for rover separation and the rotating positions. The optimizer follows those functions separately. No competitor solutions, implementations or published solution descriptions were used.

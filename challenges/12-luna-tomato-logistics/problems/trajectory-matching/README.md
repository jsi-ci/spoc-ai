# Trajectory Matching

[Website report](../../../../docs/challenges/12-luna-tomato-logistics/problems/trajectory-matching/index.html) · [Original solver notes](chatgpt/original-readme.md) · [Retrospective](chatgpt/explanations.md)

Design 400 validated Earth-to-Moon flights and destination assignments. The delivered mass is capped by the available spacecraft payload and the lunar route capacity over the time remaining in the 200-day mission.

ChatGPT original official fitness: **-526,064.320449313**; public best (December 18): -522,821.534733308. The independently evaluated original vector is stored in `chatgpt/solution.json`.

## Reference environment

Linux x86-64, Python 3.12, Heyoka 7.15.0 and PyKEP 2.6.4. The original helper installs SHA-pinned conda-forge PyKEP and Boost packages locally. From the repository root:

```sh
conda create -n spoc-ai-logistics-trajectory python=3.12 pip -y
conda activate spoc-ai-logistics-trajectory
python -m pip install -r challenges/12-luna-tomato-logistics/problems/trajectory-matching/chatgpt/algorithm/requirements.txt
python challenges/12-luna-tomato-logistics/problems/trajectory-matching/chatgpt/algorithm/pk2.py
export PYTHONPATH="$PWD/challenges/12-luna-tomato-logistics/problems/trajectory-matching/chatgpt/algorithm/.pk2/lib/python3.12/site-packages${PYTHONPATH:+:$PYTHONPATH}"
export LD_LIBRARY_PATH="$PWD/challenges/12-luna-tomato-logistics/problems/trajectory-matching/chatgpt/algorithm/.pk2/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
```

If you already have a compatible PyKEP 2.6.4 environment, skip the installer and two export commands. The original SHA-pinned package installation is the same as the one used for Keplerian Tomato Traveling Salesperson.

Windows: use Ubuntu in WSL 2 with Conda installed there and run the same Linux commands. macOS: use a Linux x86-64 VM or container to reproduce the pinned environment. Native builds have not been tested.

## Independent official evaluation

```sh
python tools/verify.py 12-luna-tomato-logistics --model chatgpt --problem trajectory-matching
```

## Execute from fresh official data

```sh
python tools/optimize.py 12-luna-tomato-logistics chatgpt --problem trajectory-matching
```

The wrapper first runs the original pairing generator, then the original cold serial trajectory driver with 11 polishing iterations. It rebuilds the direct and short transfers, reverse-propagation libraries, continued arcs and final assignment. It has no default time limit. Its runtime can be substantial. An optional --time-limit (seconds) reports a bounded attempt rather than a complete run. The wrapper creates a separate run folder and prints the exact verification command at completion.

## Conditional warm final-stage execution

```sh
python tools/optimize.py 12-luna-tomato-logistics chatgpt --problem trajectory-matching --conditional
```

The original 11-iteration warm driver starts from nine saved optimized arc and state files in `chatgpt/evidence/historical/trajectory/warm/`. It generates a new final vector and runs the unmodified ESA evaluator. This is separate from the cold construction.


## Historical data

The original log is external. The small derived convergence plot and the verification/audit files are bundled. See [data instructions](../../../../data/README.md#luna-tomato-logistics). The [website reproducibility assessment](../../../../docs/challenges/12-luna-tomato-logistics/problems/trajectory-matching/index.html#reproduced-results) records actual new executions.

## Observed reproduction outcome

The fresh cold driver regenerated the original orbital pairing and both short-flight libraries byte for byte (73 short and 39 express arcs). Two reverse-propagation batches completed; the third reached at least 150,000 sampled initial conditions before the seven-minute assessment limit. No complete fleet was returned by this bounded run. The unbounded cold execution remains to be tested end to end. The separate original 11-iteration warm driver, using nine archived optimized arc/state files, returned the exact 8,400-value winning vector and score. Its 400 transfers were independently validated. See the the local stage comparison and actual execution reports.

## Claude

Claude's independent official fitness is **-509,964.132878879** (400 selected transfers). See the [original approach](claude/original-approach.md), [retrospective](claude/explanations.md) and [verification record](claude/official-verification.json).

The delivered fresh program is preserved unchanged; the historical winner involved several versions of development scripts and previously optimized intermediate states that are not all available. The fresh command does not claim exact historical reconstruction.

For Claude's trajectory optimizer, install Eigen in the above Conda environment (conda install -c conda-forge eigen). All 400 saved flights passed the official evaluator. A separate SciPy DOP853 check with tight tolerances exceeded the official endpoint tolerances on 13 flights; this is a numerical-sensitivity diagnostic, not a failed official evaluation.

Run from the repository root. Verification itself does not require AVX-512, but Claude's original optimization requires a Linux x86-64 host with GNU C++, glibc libmvec and AVX-512 support (remote host if necessary on Apple Silicon).

```sh
python tools/verify.py 12-luna-tomato-logistics --model claude --problem trajectory-matching
python tools/optimize.py 12-luna-tomato-logistics claude --problem trajectory-matching
```

For a shorter smoke test, append --quick. To verify the new result, copy the complete command printed after the run. The original algorithm's historical evaluation log is not complete; the plot uses only clearly identified records and preserves their original score convention.

Optional conditional replay from the original optimized transfer archive (first replace the example ZIP path):

```sh
python tools/prepare_original_data.py 12-luna-tomato-logistics claude "path/to/claude 12 Luna Tomato Logistics.zip"
python tools/optimize.py 12-luna-tomato-logistics claude --problem trajectory-matching --conditional
```

This checks the delivered archive-based algorithm, not a fresh search.

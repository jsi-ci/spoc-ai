# Matching I

[Website report](../../../../docs/challenges/12-luna-tomato-logistics/problems/matching-i/index.html) · [Original solver notes](chatgpt/original-readme.md) · [Retrospective](chatgpt/explanations.md)

Select a conflict-free subset of the given weighted triples. The official fitness is the negative sum of selected weights.

ChatGPT original official fitness: **-33,567.564000000**; public best (December 18): -33,567.564000000. The independently evaluated original vector is stored in `chatgpt/solution.json`.

## Reference environment

Linux x86-64, Python 3.12 and GNU C++17. On Ubuntu:

```sh
sudo apt update
sudo apt install build-essential
```

From the repository root:

```sh
conda create -n spoc-ai-logistics-matching python=3.12 pip -y
conda activate spoc-ai-logistics-matching
python -m pip install -r challenges/12-luna-tomato-logistics/problems/matching-i/chatgpt/algorithm/matching/requirements.txt
```

Windows: use Ubuntu in WSL 2 with Conda installed there and run the same Linux commands. macOS: use a Linux x86-64 VM or container to reproduce the pinned environment. Native builds have not been tested.

## Independent official evaluation

```sh
python tools/verify.py 12-luna-tomato-logistics --model chatgpt --problem matching-i
```

## Execute from fresh official data

```sh
python tools/optimize.py 12-luna-tomato-logistics chatgpt --problem matching-i
```

The default command launches the original documented fresh-data search (50 trials, seed 41); it is not the historical adaptive campaign. The final winning recipe relies on a population generated during that campaign. The wrapper creates a separate run folder and prints the exact verification command at completion.

## Conditional decisive-stage replay

Extract the original archive into the ignored data directory, then run the original four-call recipe:

```sh
python tools/prepare_original_data.py 12-luna-tomato-logistics chatgpt "path/to/chatgpt 12 Luna Tomato Logistics.zip"
python tools/optimize.py 12-luna-tomato-logistics chatgpt --problem matching-i --conditional
```

The wrapper validates the full log hash and copies only the original pre-diversification prefix (evaluations 1–5,448). The first winning call was evaluation 5,895; the winning vector does not enter the solver. The exact prefix digest is recorded in the [prefix manifest](chatgpt/evidence/prefix-manifest.json).


## Historical data

The original log is external. The small derived convergence plot and the verification/audit files are bundled. See [data instructions](../../../../data/README.md#luna-tomato-logistics). The [website reproducibility assessment](../../../../docs/challenges/12-luna-tomato-logistics/problems/matching-i/index.html#reproduced-results) records actual new executions.

## Observed reproduction outcome

The original documented fresh search completed 97 official calls and reproduced the exact earlier historical incumbent at evaluation 623 (−33,565.989), 1.575 weight units behind the archived winner. The full historical adaptive population-building campaign is not reconstructed. The four-call decisive recipe used only historical evaluations 1–5,448 and recovered the exact winning vector and score. See the the local stage comparison and actual execution reports.

## Claude

Claude's independent official fitness is **-33,567.564000000** (4,483 selected transfers). See the [original approach](claude/original-approach.md), [retrospective](claude/explanations.md) and [verification record](claude/official-verification.json).

The delivered fresh program is preserved unchanged; the historical winner involved several versions of development scripts and previously optimized intermediate states that are not all available. The fresh command does not claim exact historical reconstruction.

Install the additional original dependencies for Claude in the matching Conda environment:

```sh
python -m pip install -r challenges/12-luna-tomato-logistics/problems/matching-i/claude/algorithm/matching/requirements.txt
```

Run from the repository root. Verification itself does not require AVX-512, but Claude's original optimization requires a Linux x86-64 host with GNU C++, glibc libmvec and AVX-512 support (remote host if necessary on Apple Silicon).

```sh
python tools/verify.py 12-luna-tomato-logistics --model claude --problem matching-i
python tools/optimize.py 12-luna-tomato-logistics claude --problem matching-i
```

For a shorter smoke test, append --quick. To verify the new result, copy the complete command printed after the run. The original algorithm's historical evaluation log is not complete; the plot uses only clearly identified records and preserves their original score convention.

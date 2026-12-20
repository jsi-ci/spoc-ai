# Matching II

[Website report](../../../../docs/challenges/12-luna-tomato-logistics/problems/matching-ii/index.html) · [Original solver notes](chatgpt/original-readme.md) · [Retrospective](chatgpt/explanations.md)

Select a conflict-free subset of the given weighted triples. The official fitness is the negative sum of selected weights.

Original official fitness: **-73,815.847000000**; public best (December 18): -73,805.590000000. The independently evaluated original vector is stored in `chatgpt/solution.json`.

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
python -m pip install -r challenges/12-luna-tomato-logistics/problems/matching-ii/chatgpt/algorithm/matching/requirements.txt
```

Windows: use Ubuntu in WSL 2 with Conda installed there and run the same Linux commands. macOS: use a Linux x86-64 VM or container to reproduce the pinned environment. Native builds have not been tested.

## Independent official evaluation

```sh
python tools/verify.py 12-luna-tomato-logistics --model chatgpt --problem matching-ii
```

## Execute from fresh official data

```sh
python tools/optimize.py 12-luna-tomato-logistics chatgpt --problem matching-ii
```

The default command executes the unchanged original recipe: 106 preliminary runs, two supported message-passing searches, exact min-cut crossover and an alternating exchange. No archived optimized starts enter the solver. The wrapper creates a separate run folder and prints the exact verification command at completion.



## Historical data

The original log is external. The small derived convergence plot and the verification/audit files are bundled. See [data instructions](../../../../data/README.md#luna-tomato-logistics). The [website reproducibility assessment](../../../../docs/challenges/12-luna-tomato-logistics/problems/matching-ii/index.html#reproduced-results) records actual new executions.

## Observed reproduction outcome

The original fresh 110-call recipe recovered the entire archived decision vector and exact official fitness. All 110 vectors and scores also matched the original recorded recipe by evaluation order, including all 106 preliminary runs. No optimized historical input was supplied. The broader exploratory campaign is not reconstructed. See the [stage comparison](chatgpt/stage-content-audit.json) and [actual execution reports](../../../../results/reproductions/12-luna-tomato-logistics/matching-ii/chatgpt/).

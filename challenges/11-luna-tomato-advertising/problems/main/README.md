# Luna Tomato Advertising

[Problem report](../../../../docs/challenges/11-luna-tomato-advertising/index.html) · [Original approach](chatgpt/original-approach.md) · [Retrospective](chatgpt/explanations.md)

ChatGPT's solution achieves official fitness 28, matching the public leader. It uses 28 spacecraft on 22 of 779 allowed lunar orbits; the independent official MSE is 0.0492619926333055. No solution with 27 spacecraft met the threshold in the original campaign.

The original model's Python/C++ routines and official inputs are preserved byte for byte. The repository wrapper rebuilds the selected branch from the recorded parameters: pattern enumeration and LP pricing, LP diving for the three parent searches, original graph search and phase decoding, followed by fractional-pattern search and final phase polishing. This branch is not the entirety of the exploratory fleet search.

## Reference environment

Linux x86-64, Python 3.12, pinned Heyoka and SciPy, GNU C++17. On Ubuntu:

```sh
sudo apt update
sudo apt install build-essential
```

From the repository root:

```sh
conda create -n spoc-ai-advertising python=3.12 pip -y
conda activate spoc-ai-advertising
python -m pip install -r challenges/11-luna-tomato-advertising/problems/main/chatgpt/algorithm/requirements.txt
```

On Windows use Ubuntu in WSL 2 with Conda installed there and the same Linux commands. On macOS use a Linux x86-64 VM or container for the pinned reference environment. Native Windows and macOS installations have not been tested.

## Independent official evaluation

```sh
python tools/verify.py 11-luna-tomato-advertising --model chatgpt
```

## Execute from fresh official data

```sh
python tools/optimize.py 11-luna-tomato-advertising chatgpt
```

The wrapper uses the original search routines and recorded parameters and separates preparation, LP diving, parent searches and final refinement into separate processes. The original single-process repricing/diving path encountered an empty initial solver solution with the pinned SciPy interfaces; separation allows the original diving routine to run. No archived optimized starts are copied into a fresh execution. An output directory and report are created separately for each run; copy the verification command printed at the end.

For a shorter diagnostic of the original documented fresh search (one parent only):

```sh
python tools/optimize.py 11-luna-tomato-advertising chatgpt --search-only
```

## Conditional final-stage check

```sh
python tools/optimize.py 11-luna-tomato-advertising chatgpt --conditional
```

This repeats the original delivered refinement launcher using the archived 28-craft LP arrays and three optimized parent proposal files. It recovered the exact original vector and MSE, and all ten requested soft proposals matched the original proposal rows. The optimized inputs are deliberately separated from fresh execution.

## Historical and derived data

The original 2,660-call ledger was independently replayed and is retained externally. See [data instructions](../../../../data/README.md#luna-tomato-advertising). The compact verified waveform, convergence curves, and audits are included. The [website reproducibility assessment](../../../../docs/challenges/11-luna-tomato-advertising/index.html#reproduced-results) records actual new executions separately from the historical fitness.

### Observed reproduction outcome

The fresh selected-branch execution did not find a feasible 28-spacecraft fleet: its best MSE was 0.0512915129148 (official penalty fitness 3897.86949883). The original winning vector was not recovered. All 293,888 patterns and LP arrays were regenerated, but the three LP-diving starts differed from the archived subsets, and none of the 72 parent proposal rows matched. The precise reason for this divergence is not established. The original final-stage launcher independently reproduced the exact archived vector, official score and MSE using the saved LP and optimized parent proposals. The [fresh-stage comparison](chatgpt/fresh-stage-audit.json) records the first divergence; the [new execution receipts](../../../../results/reproductions/11-luna-tomato-advertising/main/chatgpt/) preserve the actual run outcomes.

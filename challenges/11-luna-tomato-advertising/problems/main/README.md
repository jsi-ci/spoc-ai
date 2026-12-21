# Luna Tomato Advertising

[Problem report](../../../../docs/challenges/11-luna-tomato-advertising/index.html) · [Original approach](chatgpt/original-approach.md) · [Retrospective](chatgpt/explanations.md)

Both models achieve official fitness 28, matching the December 18 public best. Each uses 28 spacecraft on 22 of 779 allowed lunar orbits. Independent official MSE: ChatGPT 0.0492619926333055, Claude 0.04981549815498155. Neither found a feasible 27-spacecraft fleet. See [Claude’s original documentation](claude/original-readme.md) and [retrospective](claude/explanations.md).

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

### Claude's original Python environment

Claude reported Python 3.13.18 and the dependency versions pinned in the repository-level `requirements-advertising-claude.txt`. Its native code in `lower_bound/` and `prototype_cpp/` is historical research code; the final optimizer itself is Python and Numba. Install the original reference dependencies from the repository root:

```sh
conda create -n spoc-ai-advertising-claude python=3.13 pip -y
conda activate spoc-ai-advertising-claude
python -m pip install -r requirements-advertising-claude.txt
```

The independent quick test used Python 3.12.16 with the actual versions recorded in the report. The pin file describes the original reported environment, not a separately tested Conda installation. Use Linux x86-64 (Windows: WSL 2; macOS: Linux VM/container for pinned dependencies).

## Independent official evaluation

```sh
conda activate spoc-ai-advertising
python tools/verify.py 11-luna-tomato-advertising --model both
```

## Execute from fresh official data

```sh
conda activate spoc-ai-advertising
python tools/optimize.py 11-luna-tomato-advertising chatgpt
```

The wrapper uses the original search routines and recorded parameters and separates preparation, LP diving, parent searches and final refinement into separate processes. The original single-process repricing/diving path encountered an empty initial solver solution with the pinned SciPy interfaces; separation allows the original diving routine to run. No archived optimized starts are copied into a fresh execution. An output directory and report are created separately for each run; copy the verification command printed at the end.

For a shorter diagnostic of the original documented fresh search (one parent only):

```sh
python tools/optimize.py 11-luna-tomato-advertising chatgpt --search-only
```

### Claude's complete delivered execution

```sh
conda activate spoc-ai-advertising-claude
python tools/optimize.py 11-luna-tomato-advertising claude
```

The wrapper invokes unmodified `luna_opt.py --official official --out ... --time 2700 --workers 2 --seed 1 --k-min 28`, with original defaults, in a new directory. It stages original source and official data only. It also limits BLAS/OpenMP thread counts to one per process to avoid oversubscription. All pools are regenerated; each worker starts with freshly constructed fleets, then polishes newly found states. The original task's first prototype 28 used an optimized previous fleet, but the delivered successful Python run did not. The original full delivered run returned 28 after 1,321.195 seconds and finished in 1,322.4 seconds. Time-limited search and worker scheduling can change the outcome.

Optional shortened pipeline test (only the time budget changes):

```sh
python tools/optimize.py 11-luna-tomato-advertising claude --quick
```

The independent 120-second quick test regenerated all 3,158,509 screened columns and matched the original LP pool sizes for K=32,31,30,29,28. It returned feasible fitness 29 and MSE 0.04981549815498155 after 53.145 seconds on its run clock, with 393 logged worker evaluations. Independently verified all receipt checks; 28 was not reached. The full command remains to be independently executed. The source also contains an optional restricted-model branch-and-cut-and-price investigation, but its no-27 result is not a proof for the official objective: it charges overlapping false samples per spacecraft and leaves out fractional edge phases. It was not independently rerun.

## Verify the generated run report

Copy and paste the complete final command printed by the optimizer. For previous runs:

```sh
conda activate spoc-ai-advertising
python tools/list_runs.py
```

See the website's reproduction guide for interpreting receipt output and the distinction between score verification and historical reproduction.

## Conditional final-stage check

```sh
python tools/optimize.py 11-luna-tomato-advertising chatgpt --conditional
```

This repeats the original delivered refinement launcher using the archived 28-craft LP arrays and three optimized parent proposal files. It recovered the exact original vector and MSE, and all ten requested soft proposals matched the original proposal rows. The optimized inputs are deliberately separated from fresh execution.

## Historical and derived data

The original ChatGPT 2,660-call ledger was independently replayed and is retained externally. Claude’s merged 54,705-row log and separate 2,916-row final-run log are retained externally; the latter matches the corresponding merged rows (constant reconstructed time offset of 6,044.248 seconds). All final-run scores and MSE values matched the official evaluator within CSV precision, and a stratified sample of 170 merged rows matched. Prototype internal mismatch counts differ from the official values in 1,121 records. Logs omit internal moves and some repeat/unrecorded calls; see the original explanations and audits. See [data instructions](../../../../data/README.md#luna-tomato-advertising). The compact verified waveform, convergence curves, and audits are included. The [website reproducibility assessment](../../../../docs/challenges/11-luna-tomato-advertising/index.html#reproduced-results) records actual new executions separately from the historical fitness.

### Observed reproduction outcome

The fresh selected-branch execution did not find a feasible 28-spacecraft fleet: its best MSE was 0.0512915129148 (official penalty fitness 3897.86949883). The original winning vector was not recovered. All 293,888 patterns and LP arrays were regenerated, but the three LP-diving starts differed from the archived subsets, and none of the 72 parent proposal rows matched. The precise reason for this divergence is not established. The original final-stage launcher independently reproduced the exact archived vector, official score and MSE using the saved LP and optimized parent proposals. The [fresh-stage comparison](chatgpt/fresh-stage-audit.json) records the first divergence; the [new execution receipts](../../../../results/reproductions/11-luna-tomato-advertising/main/chatgpt/) preserve the actual run outcomes.

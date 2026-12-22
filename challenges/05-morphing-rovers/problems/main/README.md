# Morphing Rovers

[Official challenge](https://optimize.esa.int/challenge/spoc-2-morphing-rovers/About) · [Website report](../../../../docs/challenges/05-morphing-rovers/index.html)

Design four terrain-dependent forms (11 × 11 masks each) and a prescribed neural-network controller shared across 30 missions on six heightmaps. Form changes have a cooldown and each mission is limited to 500 time steps. The objective is the official mean of (1 + normalized remaining distance) × normalized travel time, minimized. The decision vector has 19,133 variables, including seven integer activation settings.

## Original results (independently verified)

| Measure | ChatGPT 6.3 Astra Pro | Claude Opus 5.5 Extra |
|---|---:|---:|
| Official fitness | 1.364320993423462 | 1.2557348012924194 |
| Improvement over public best (1.8563424348831177, December 18) | 26.50% | 32.35% |
| Estimated leaderboard rank | 1 | 1 |
| Samples recovered | 30/30 | 30/30 |
| Longest mission (moves) | 464 | 404 |
| Reported total task time | 18 min 59.673 s | 6 h 21 min 23 s |
| Complete delivered search | Exact reproduction | Preflight passed; full pending |

Both vectors satisfy official bounds and integer requirements. The original code and data are preserved. The shared official evaluator, coordinates and six maps are from the ChatGPT archive, with all 78 supplied integrity digests confirmed. Claude reported equivalent evaluator and coordinates and matching map sizes; its original map bytes are not available for comparison. Both original scores match the official evaluator run in the shared CPU PyTorch environment.

## Optimization approaches

ChatGPT made a particularly consequential observation: the initial target bearing is distinct for each of the 30 published missions. The prescribed recurrent network can therefore infer which mission it is performing from its initial observations and remember that identity. ChatGPT optimized routes separately and analytically constructed network weights encoding 30 distance-dependent steering corrections per mission, rather than training the weights by conventional neural-network optimization.

Claude took a contrasting approach, developing a planning expert and training its controller to imitate the expert’s decisions. Both independently wrote accelerated C++ simulators to make their searches practical. ChatGPT’s route simulator avoids running the complete network at every step; Claude’s simulator executes the network and reportedly evaluates all 30 missions in 20–40 ms rather than 6–14 s with ESA’s evaluator. This reported speed comparison was not independently benchmarked.

- **ChatGPT:** reduces 484 mask parameters to 16 level/slope/curvature coefficients and evolves them; plans steering corrections across distance bands with evolutionary and beam search using accelerated C++ rollouts; encodes a published mission's identity and distance-band steering in the prescribed recurrent network using the distinct initial target bearings; refines masks, departures and policies, then tests replacements in ESA's simulator. The original final controller is explicitly specialized to the known missions.
- **Claude:** alternates gradient-based mask optimization with shortest route planning, including morph cooldown. The expert estimates remaining travel time by dynamic programming near each route; DAgger trains the prescribed network on the states it visits using expert decisions, with fixed convolutional filters for slopes and curvatures, a SOAP-style optimizer, replay and weight averaging. Greedy and annealed mutation searches polish the network and masks before official ranking of 40 candidates. Both methods are evaluated on the same benchmark used to optimize them; no holdout was measured.

## Execution

Run commands in the repository root. The original programs use Linux x86-64, GNU C++ with OpenMP (Claude additionally uses libmvec), and CPU PyTorch. Ubuntu/Debian and WSL 2 users can install the compiler with `sudo apt install build-essential`. The three Conda environment files specify the original dependency versions with CPU PyTorch wheels. The verification environment was tested using the specified Python/pip package versions, not a fresh Conda solve. The original Claude requirement file uses the unqualified PyTorch wheel; the CPU wheel pin in the new environment avoids unnecessary GPU dependencies.

### Independently score the archived vectors (Linux / WSL / native Windows)

```sh
conda env create -f challenges/05-morphing-rovers/environment-verify.yml
conda activate spoc-ai-rovers-verify
python tools/verify.py 05-morphing-rovers
```

Native Windows verification has not been tested; use WSL if a wheel is unavailable. Native macOS verification uses the platform's CPU wheels instead; see the cross-platform check below:

```sh
conda create -n spoc-ai-rovers-verify python=3.12 pip -y
conda activate spoc-ai-rovers-verify
python -m pip install torch==2.6.0 torchvision==0.21.0 numpy==1.26.4 imageio==2.38.2 matplotlib==3.10.8 pillow==13.0.0
python tools/verify.py 05-morphing-rovers
```

### Repeat the complete algorithms (Linux x86-64 / Windows WSL 2)

Native macOS and native Windows optimizer builds are not supported by these original compiler scripts. Use a Linux x86-64 machine with AVX2, or WSL 2 on x86-64 Windows.

```sh
conda env create -f challenges/05-morphing-rovers/environment-chatgpt.yml
conda activate spoc-ai-rovers-chatgpt
python tools/optimize.py 05-morphing-rovers chatgpt --threads 7
```

No documented ChatGPT quick option. `--prepare-only` checks source and input staging. As a separate archived-policy check (not optimization), run `python tools/rebuild_morphing.py`.

```sh
conda env create -f challenges/05-morphing-rovers/environment-claude.yml
conda activate spoc-ai-rovers-claude
python tools/optimize.py 05-morphing-rovers claude --quick
python tools/optimize.py 05-morphing-rovers claude
```

The shortened original pipeline was reported to take 19 min and yield 1.542124; the complete version is estimated by Claude at 3.5 h on two cores. `--preflight` separately runs only the original compiler and map preparation. Quick and full runs are saved separately. The wrapper stages official data and original code only; no optimized checkpoints are used as search inputs.

### Check the run report

After the chosen optimization finishes, activate the verification environment and copy the complete verification command printed by the optimizer. To find commands for earlier runs, use:

```sh
conda activate spoc-ai-rovers-verify
python tools/list_runs.py
```

A completed run report includes the generated decision vector and new score; preflight or preparation alone does not produce a solution.

## Reproduction assessment

ChatGPT: full original source-only `run.py search --threads 7` executed successfully, with the original official data and no cached policies. The new JSON was byte-identical to the delivered vector, and the official score matched exactly. The driver's clock from optimization start to solution file was 277.522 s, excluding staging and independent verification. Its archived compact policy also rebuilt all parameters exactly. This establishes reproduction of the final delivered search, not every earlier exploratory action.

Claude: the delivered C++ build and terrain preparation passed in 42.047 s in the shared Python 3.12/PyTorch 2.6 verification environment. No training was run as part of this test. Original full execution remains pending. The model's reported quick execution is not an independent replication. The delivered final checkpoint and original NPY vector match exactly. Historical exact replay is not established: earlier source versions differ in the turn grid, beam settings, update rules and a polishing stage duration. The delivered driver uses timed, parallel stages.

## Evaluation histories and plots

ChatGPT logged 1,000,002 mixed records: 10 full official calls, 2,435 accelerated all-mission estimates, and 997,557 single-mission calls. The original all-mission subset matches the filtered complete log exactly. Claude logged 387,303 mixed records: 40 official calls, 134,291 clean full simulator evaluations, 252,972 other records (single-mission, early abort, noisy and assisted training, or planner estimates). The final checkpoint hash matches the official winning row; the retrospective identifies 36,744 training rows whose parameter hashes correspond to updated rather than evaluated weights. Most evaluated Claude vectors cannot be reconstructed. Neither log is a complete function-call trace; Claude reports 13 unlogged official evaluations and other omitted diagnostics. The original log clocks differ in origin and the reported phase times include overlapping work.

```sh
python tools/prepare_morphing_data.py --chatgpt-zip "path/to/chatgpt 05 Morphing Rovers .zip" --claude-zip "path/to/claude 05 Morphing Rovers .zip"
python tools/plot_morphing.py
python tools/plot_morphing_paths.py
```

The two large raw CSVs are required for convergence only; the trajectory plot uses the bundled macOS validation export `results/05-morphing-rovers-paths.json.gz`. Use `python tools/plot_morphing_paths.py --evaluate` to reevaluate the saved vectors in the rover validation environment. Small archived checkpoints/configs are in each model's `evidence/`. The original decoder may be used in a separate audit directory with its original expected relative paths (`archive/`, `data/`, `evaluations.csv`); original archives remain the source of truth. Both large CSVs are excluded from Git.

### Cross-platform saved-solution check

Native macOS verification matched Claude’s reference fitness. ChatGPT’s controller remained feasible (30/30 samples), but the native evaluator returned 1.3660098314285278 instead of the Linux reference 1.364320993423462, with 480 rather than 464 moves on the longest mission. A repeat check in Linux x86-64 Docker matched both reference fitness values exactly. The cause of the platform difference is not established.

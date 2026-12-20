# Running and verifying spoc-ai

## Environment setup

Use Conda with Python 3.12. Install the packages for the tasks you intend to run. The same commands work in macOS/Linux terminals, Windows Anaconda Prompt, and an initialized Windows PowerShell session:

```sh
conda create -n spoc-ai python=3.12 pip -y
conda activate spoc-ai
python -m pip install -r requirements.txt
```

Install the solver dependencies of the relevant model before complete execution:

```sh
python -m pip install -r requirements-chatgpt.txt
python -m pip install -r requirements-claude.txt
```

If a solver pin is unavailable for your platform, install an available version and retain the actual version in the run report. New runs record the package versions in use.

### macOS / Linux

Open a terminal in the repository root. Complete Delivery Scheduling execution requires a C++17 compiler and zlib development headers.

**macOS** (if Command Line Tools are not already installed):

```sh
xcode-select --install
```

**Ubuntu / Debian**:

```sh
sudo apt update
sudo apt install build-essential zlib1g-dev
```

### Windows

Independent Python evaluation, report verification, data assembly and plotting can run from a native Conda environment. In Anaconda Prompt, navigate to the repository, for example:

```bat
cd /d C:\path\to\spoc-ai
conda activate spoc-ai
python tools/verify.py 01-delivery-scheduling
```

The complete Delivery Scheduling algorithms use compiled C++ kernels and the Unix-oriented toolchain. On Windows, use **WSL 2 (Ubuntu)** for these runs. If WSL is not already set up, run this in an administrator PowerShell and follow the installation instructions:

```powershell
wsl --install -d Ubuntu
```

After launching Ubuntu, install Conda **inside that Linux environment**, then use the Linux compiler, Conda environment and dependency commands above. From Ubuntu, a repository on the Windows C: drive is accessible at a path such as:

```sh
cd /mnt/c/path/to/spoc-ai
conda activate spoc-ai
```

The execution commands below are then identical to macOS/Linux. A Linux-filesystem checkout may provide better performance for large optimization logs. Native Windows compilation and WSL execution have not yet been validated.

## Reproduction protocol

**1. Independently evaluate delivered solutions.** The stored solutions are evaluated using the bundled official evaluator, and problem-specific feasibility and objective checks are performed.

```sh
python tools/verify.py 01-delivery-scheduling
```

**2. Execute the delivered program.** Run the original LLM-authored fresh-data entry point. Its relationship to the winning historical run is documented per problem. Use the quick mode to test the pipeline, and run the original default configuration if desired.

```sh
python tools/optimize.py 01-delivery-scheduling chatgpt --quick
python tools/optimize.py 01-delivery-scheduling claude --quick

python tools/optimize.py 01-delivery-scheduling chatgpt
python tools/optimize.py 01-delivery-scheduling claude
```

The wrapper stages the original code and official instance, launches the original entry point and packages the resulting files. It does not choose new optimization stages or parameters for the full execution. A smaller-budget smoke test is explicitly identified. Platform-specific compiler adjustments are recorded. For Delivery Scheduling, the ChatGPT entry point is `solve.py fresh` and the Claude entry point is `run.py --procs 2`. These delivered programs do not reproduce the precise historical winning sequence; see the problem report for why.

Each run creates a unique directory under `runs/<challenge>/<problem>/<model>-quick/<run-id>/` (quick) or `runs/<challenge>/<problem>/<model>-full/<run-id>/` (full), with settings, elapsed times, generated intermediates, logs and a compact `run-report.zip`.

**3. Verify the generated execution report.** The optimizer prints the full verification command as its final line. Copy and paste that command in the appropriate Conda environment. To find the commands for earlier runs, use:

```sh
python tools/list_runs.py
```

This lists the model, budget, status, actual report path and the complete verification command for each run. The commands below illustrate the platform-specific syntax; use the actual command printed for your run.

macOS/Linux/WSL:

```sh
python tools/verify_run.py "/path/to/generated/run-report.zip"
```

Windows Anaconda Prompt:

```bat
python tools\verify_run.py "C:\path\to\generated\run-report.zip"
```

The report comparison includes independently calculated feasibility, official fitness and relevant physical objective values. Keep newly generated results separate from the original experiment.

**4. Optional decisive-stage replay.** For additional diagnostic checks, a saved intermediate state can be used to repeat the final solver stage. See the [Delivery Scheduling problem report](challenges/01-delivery-scheduling/problems/main/README.md) for the specific inputs and commands.

Independent rediscovery by a fresh LLM session is beyond the scope of the study.

## Local original results

The repository ZIP includes empty `results_all/chatgpt/` and `results_all/claude/` directories. They are ignored by Git. For a fresh Git clone, recreate them if needed.

macOS/Linux:

```sh
mkdir -p results_all/chatgpt results_all/claude
```

Windows Anaconda Prompt:

```bat
mkdir results_all\chatgpt
mkdir results_all\claude
```

Windows PowerShell:

```powershell
New-Item -ItemType Directory -Force results_all/chatgpt, results_all/claude
```

Extract the complete original model outputs into the corresponding folders. The data-processing instructions in [data/README.md](data/README.md) support building external historical datasets from the preserved archives.

## Validation status

The original Delivery Scheduling solutions are independently verified. ChatGPT's original window generator reproduced all 320 output rows byte for byte conditional on its saved seed pool. The original fresh-data entry points have been staged but not independently executed end-to-end using the revised wrapper; a faithful historical winning-run reconstruction is not established for either model. See [the validation record](results/01-delivery-scheduling-full-execution-validation.md).


## Trappist Tour (02)

This challenge has a separate Conda environment because the official evaluator uses PyKEP 2.6.4. See the [challenge report](challenges/02-trappist-tour/problems/main/README.md) for all commands, including WSL and macOS notes. The original Linux x86-64 PyKEP binary was used in our independent verification. Both original delivered-program quick modes completed successfully. Full executions remain to be tested locally; they begin from official data, not saved solution sets or historical pools.


## Mine the Belt (03)

Use the separate [challenge-specific Conda environments and commands](challenges/03-mining/problems/main/README.md). Linux x86-64 is the reference platform; Windows users can run the Linux commands in WSL 2. Both preserved original vectors have been independently evaluated with PyKEP 2.6.4 and every leg checked. ChatGPT's original full driver regenerated both transfer graphs from official instance data and reproduced the exact historical active schedule and fitness. Claude's original quick run independently completed with a feasible score of -10.86286346586409. The delivered driver generates its own inputs and can be executed in full, but it does not reconstruct the two historical populations and their merge; the earlier source revisions and intermediate pools are missing. See the [validation record](results/03-mining-validation.md).


## Quantum Communications Constellations (04)

Follow the [challenge-specific Conda and execution instructions](challenges/04-quantum-communications-constellations/problems/main/README.md). Linux x86-64 is the reference platform; Windows use WSL 2 for compiled solvers. Both original approximation sets independently verified. ChatGPT's original separate outer-geometry seed generator and full delivered search ran with fresh official inputs, reproducing all 21 seed parameter tuples, all 100 final vectors, the byte-identical result table and exact original official fitness. Its optional archived-seed configuration is a conditional execution, not a fresh run. The two-minute original Claude configuration also completed with a feasible 100-design set exceeding the public benchmark. Claude's complete delivered 70-minute execution remains pending and uses time-based budgets and asynchronous archive exchange. [Validation](results/04-quantum-communications-constellations-validation.md).


## Morphing Rovers (05)

See the [challenge execution instructions](challenges/05-morphing-rovers/problems/main/README.md) for Conda setup, independent verification, complete original search and log/trajectory plots. Linux x86-64 (or Windows WSL 2) is required for the native code. Both original vectors reproduce their official scores. ChatGPT's complete original fresh-data search reproduced the original vector byte for byte. Claude's original build and terrain preparation passed; the full timed pipeline remains pending. The archived compact policy rebuild is a separate check, not a search.

## Wormhole Transportation Network (06)

See the [challenge commands and verified full execution](docs/challenges/06-wormhole-transportation-network/index.html#execution). Use the dedicated Conda environment. The database is fetched by SHA-256 pin; the original default entry point starts without optimized data.

## Programmable Cubes (07)

See the [challenge overview](challenges/07-programmable-cubes/README.md) and [individual web reports](docs/challenges/07-programmable-cubes/index.html#problems) for the Conda environment, official verification and execution commands. GNU C++ with C++20 is required for optimization; Linux x86-64 is the reference platform (Windows: WSL 2). All three original vectors independently reproduce their scores and pass every command legality check. The documented from-data entry point completed on each problem, but did not recover the archived winners. The original final refinement recovered all three command sequences exactly conditional on the original optimized intermediate paths. The original winning development sequence is not established as one complete fresh-data procedure.

## Interferometric Mission (08)

See the [challenge overview](challenges/08-interferometric-mission/README.md) and [individual web reports](docs/challenges/08-interferometric-mission/index.html#problems) for the Conda-bootstrapped original SHA-pinned Linux x86-64 environment (Windows: WSL 2). All three original state vectors were independently verified. Tiny DRO attains a mathematical pair-count bound. The original selected-chain driver regenerated the exact final vector and fitness for all three problems, using regenerated official propagation arrays rather than the archived caches. All 75,994 selected search records matched the original search records, excluding elapsed wall times. The independent repetition does not recreate the full exploratory campaign.

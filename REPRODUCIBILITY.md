# Running and verifying spoc-ai

## Interpreting verification

The saved-solution verifier `tools/verify.py` independently evaluates the archived solution(s) and checks feasibility and consistency. It displays:

- `reported_fitness` and `reported_fitness_text`: the original model-reported score (the text preserves the numeric precision), backed by the source recorded in `reported_fitness_source`.
- `independently_verified_fitness`: the historical independent evaluation in the repository.
- `recomputed_fitness`: the score from the current invocation of the official evaluator.
- `matches_reported_fitness` and `reported_fitness_agreement`: agreement with the original claim, distinguishing exact equality, agreement within half a unit of the last reported decimal place, and problem-specific absolute numerical tolerance.
- `matches_independently_verified_fitness`: separate agreement with the previously verified reference.

Successful archived-solution verification requires the original-score comparison, any available independent reference comparison, and the existing problem-specific checks to succeed. When the prior official check is pending, the reference and its match flag are null. A replacement supplied via `--vector` is checked for feasibility and evaluator consistency, not for agreement with an unrelated historical solution; comparison flags are null.

The new-run verifier `tools/verify_run.py` distinguishes the new run's reported and recomputed fitness from `historical_reported_fitness` and `independently_verified_historical_fitness`. Its historical agreement flags assess the result relative to the historical winner; they do not make a valid new run fail merely because it achieved a different score. The original source- and solution-integrity checks still apply.

## Batch verification and reproduction

### Reproduction campaign results

The four full-run batches produced feasible new solutions or sets for 38 of the
44 model–problem combinations, with 15 matching the validated fitness (13
exactly and two to numerical precision), nine improving it and 14 obtaining
worse fitness. Thirty matched or improved on the public best. Three executions
did not produce feasible solutions; three Claude Luna Tomato Logistics programs
could not run on the tested hardware because they require AVX-512 and GNU
libmvec on Linux x86-64. The results are presented on the study homepage,
individual problem pages and the [Reproduce page](docs/reproduce/index.html).

The compact `results/reproduction-summary.json` is derived from the four
batch-report ZIPs using `tools/audit_reproduction_batches.py`. It selects the
most recent batch for each case rather than the best score; it excludes
quick tests, conditional replays, and earlier development tests. The full
reports and newly generated solutions are retained locally under `runs/`.
The historical search sequences are not established by this campaign.


Use the batch controller if you want to test many problems without manually
creating and activating every Conda environment. From the repository root, in
a Conda-enabled terminal (Python 3.10 or later for the controller):

```sh
python tools/batch_reproduce.py --plan --mode full
python tools/batch_reproduce.py --mode verify
```

The first command lists jobs and environments without installing anything. The
second creates/reuses isolated dependency environments, prepares needed official
data and verifies all available archived solutions. To execute the original
delivered fresh-data entry points and verify their new run reports:

```sh
python tools/batch_reproduce.py --mode full
```

**Full execution can take days and substantial disk space.** The controller
runs jobs sequentially and uses the original documented settings, which may
themselves launch several workers. You can select a challenge, model or problem,
or use the shorter documented smoke-test configurations:

```sh
python tools/batch_reproduce.py --mode full --challenge 01 02 --model chatgpt claude
python tools/batch_reproduce.py --mode verify --challenge 10 --model claude
python tools/batch_reproduce.py --mode quick --challenge 07 08
python tools/batch_reproduce.py --mode full --challenge 12 --problem matching-ii
```

Quick mode skips jobs without a documented quick option. An optional
`--timeout-hours 2` imposes an external limit per optimization; timed-out runs
are not complete reproductions. Conditional historical-state replays are not
included in the batch; their individual commands are still available.

The reference platform is Linux x86-64 (including WSL 2). Install Conda.
For compiled optimization execution, install the system compiler and utilities
on Ubuntu/Debian:

```sh
sudo apt install build-essential zlib1g-dev curl unzip zstd
```

On macOS, install the Xcode Command Line Tools if necessary. The controller
can attempt compatible Conda recipes natively, but skips recipes requiring
Linux x86-64 binaries; other native dependency/build failures are recorded.

### Native Apple Silicon verification

Attempt the saved-solution checks first:

```sh
python tools/batch_reproduce.py --mode verify
```

All native-supported problems are attempted, and the Linux-only evaluator
recipes are explicitly skipped. Both models of a problem share one evaluator
environment; no model-specific optimization packages or compiler are needed.
Conda must be able to install the pinned numerical libraries. The evaluator
recipes are separate from optimization wherever their dependencies differ:

| Challenge | Saved-solution evaluation |
| --- | --- |
| 01 Delivery Scheduling | NumPy and Matplotlib |
| 02 Trappist Tour | PyKEP 2.6.4, PyGMO 2.19.7 and numerical/plotting dependencies |
| 03 Mine the Belt | PyKEP 2.6.4 and numerical/plotting dependencies |
| 04 Quantum Communications Constellations | PyKEP, SGP4, PyGMO and numerical/graph/plotting dependencies |
| 05 Morphing Rovers | CPU PyTorch, TorchVision and terrain/plotting dependencies |
| 06 Wormhole Transportation Network | NumPy, NetworkX, Matplotlib, Loguru; no HiGHS or optimizer-specific dependencies |
| 07 Programmable Cubes | NumPy, Numba, llvmlite, Matplotlib; no C++ planner |
| 08 Interferometric Mission | Pinned Heyoka 3.2.0 and PyGMO environment (Linux x86-64) |
| 09 Torso Decompositions | CPU PyTorch, PyGMO, numerical/plotting and logging dependencies; no Numba or graph search packages |
| 10 Keplerian Tomato Traveling Salesperson | PyKEP 2.6.4, NumPy, SciPy and Matplotlib; no Make or C++ compiler |
| 11 Luna Tomato Advertising | Heyoka 7.15.0 and numerical/plotting dependencies |
| 12 Luna Tomato Logistics | Matching I/II: NumPy only; Trajectory Matching: pinned Heyoka and PyKEP (Linux x86-64) |

QCC and Torso use conda-forge's PyGMO 2.19.7 instead of the Linux PyPI
2.20.0 build. The Torso verifier uses native PyTorch 2.6.0. Advertising tries
the exact Heyoka Python binding via conda-forge (`heyoka.py=7.15.0`).
These compatibility recipes are not replacement optimization environments.
The December 22 native Apple Silicon batch successfully repeated 35 of the
36 evaluable model–problem checks; ChatGPT's feasible rover solution differed
slightly from the Linux reference. All eight Linux-only checks were skipped
natively. No version downgrade is made.
The native recipe and imported versions are recorded in the batch manifest.
If a setup fails or the result differs, use the reference recipe below.

### Linux x86-64 in Docker (macOS, including Apple Silicon)

Install and launch [Docker Desktop](https://docs.docker.com/desktop/setup/install/mac-install/)
for your Mac, then run from the repository root:

```sh
bash tools/run_linux_batch.sh
```

This builds a small Linux amd64 Conda driver image and runs archived
verification for Interferometric Mission (all three problems) and Logistics
Trajectory Matching only. The lightweight matching checks run natively.
It installs the original pinned Linux environments, reuses successful
setups on later invocations, and exports the usual `batch-report.zip`
under the local repository's `runs/batches/` directory.
Only the repository directory is mounted from the host, read/write so
that the report and downloaded data can be retained. No Docker socket
or additional host directories are mounted. The image ID and host
architecture are recorded in new batch reports.

To repeat other native failures in the reference environment, choose a subset,
or run one solver:

```sh
bash tools/run_linux_batch.sh --mode verify --challenge 04 05 09 11
bash tools/run_linux_batch.sh --mode verify --challenge 12 --problem trajectory-matching
bash tools/run_linux_batch.sh --mode full --challenge 08 --model chatgpt --problem tiny
```

All 44 saved model–problem results were successfully validated again on
December 22, using native macOS and Linux x86-64 in Docker. Of these, 40
matched the reference fitness exactly and four within the documented
evaluator tolerances. The Linux batches confirmed both Logistics trajectory
results, both Morphing Rovers results and all six Interferometric Mission
results. The Interferometric Mission environment supplies oneTBB alongside
the original SHA-pinned libraries; the setup and all six checks were
confirmed in Docker. To validate just that challenge:

```sh
bash tools/run_linux_batch.sh --mode verify --challenge 08
```

This creates a new batch and does not overwrite previous reports. See the
[repeat-validation summary](results/repeat-validation.csv) and
[batch evidence](results/repeat-validation-evidence.json) for the recorded
outcomes.

The same launcher also accepts the batch controller's `--plan`, `--resume`,
and other arguments, with paths relative to the repository root.
A report produced in the container uses Linux paths internally; the archive
is still accessible in the corresponding host directory.
On Apple Silicon, the amd64 container uses CPU emulation/translation,
which can be much slower and may expose instruction-set or dependency
limitations. Prefer a real Linux x86-64 machine for long complete
optimization runs and performance measurements. The Docker route is a
reference-platform compatibility route, not a guarantee of matching
historical wall-clock times. Docker must be installed separately, and
the first run needs network access and enough disk space for the Conda
environments.

The controller creates separate environments under `runs/batch-environments/`
and reuses successful setups with the same dependency specification. It
does not install into the currently active environment or replace existing
manually created environments. Package installation and Wormhole data retrieval
require network access; unavailable pins or data are recorded as setup failures
rather than silently replacing dependencies. The Linux KTTSP verification recipe
uses the delivered SHA-pinned minimal PyKEP installer; the Interferometric and
Logistics installers are likewise reused. No historical optimized input is
supplied to the new search.

Every batch produces `runs/batches/<batch-id>/batch-report.zip`. This and all other new reproduction outputs stay local in the Git-ignored runs/ folder. Use zenodo/ for local preparation of publication archives. The public repository records only concise reproduction assessments. The batch includes:

- `summary.csv`: compact comparison of the public best, AI-reported fitness, validated reference fitness, new fitness, feasibility, agreement and status.
- `batch.json`: selected jobs, requested mode, repository tool hashes, environment
  specifications and actual package versions, execution/verification exit codes,
  measured command times, and failures/skips.
- Individual archived-solution verification dictionaries and new-run verification
  dictionaries with their original reported-fitness comparisons.
- Unmodified compact `run-report.zip` files from the original-program wrappers,
  including the returned solutions and available convergence records, plus bounded
  diagnostic log tails. Full logs and environments stay local under `runs/`.

Upload **only the final batch-report ZIP** for review, or send individual run
reports if preferred. The batch manifest records whether verification passed;
a valid new result can legitimately differ from the historical winner. Review
log tails before sharing if they contain private local path names.

The compact public repeat-validation assessment is generated from saved-solution
batch reports using `tools/audit_validation_batches.py`. Supply all relevant
report ZIPs together to keep the history of platform-specific attempts. Raw
reports, commands, local paths and installation logs are not published.

Press Ctrl+C once to interrupt the current batch and generate a partial report.
Resume unfinished jobs without repeating completed steps by using the exact
batch directory printed previously:

```sh
python tools/batch_reproduce.py --resume runs/batches/<batch-id>
```

Replace the placeholder with the actual directory name. Resume requires the
same repository tool versions and retains failed outcomes; start a new filtered
batch to retry failures. Interruption may leave partial optimization work on
disk; an interrupted optimization restarts in a new directory on resume.

## Environment setup

Use the problem-specific installation instructions in the [website reproduction guide](docs/reproduce/index.html). Most environments use Conda with Python 3.12, but some require separate versions or pinned native libraries. The following base commands are for Delivery Scheduling and work where the pinned dependencies are available:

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

Delivery Scheduling evaluation and report verification can run from a native Conda environment. Other challenges may require legacy libraries and Linux even for verification; use the problem-specific platform notes. In Anaconda Prompt, navigate to the repository, for example:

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

The report comparison includes independently calculated feasibility, official fitness and relevant physical objective values. A successful run-report verification (exit code 0) means the returned solution passes its independent score, feasibility and report consistency checks. It does **not** require the newly achieved fitness to equal the historical winner. Read `comparison` for archived-score agreement and differences. Where available, `reported_execution_kind` and `reported_historical_search_inputs_used` identify conditional executions. A missing solution, infeasible result, or failed consistency check yields exit code 2. A receipt does not establish that all historical intermediate stages were performed. Keep newly generated results separate from the original experiment.

**4. Optional decisive-stage replay.** For additional diagnostic checks, a saved optimized intermediate state (such as a pool, cache, route or cut pool) can be used to repeat the final solver stage. Exact conditional replay is not evidence that the earlier search was reproduced. Conversely, a fresh driver that regenerates the same intermediate state from official data is a fresh execution. The [status overview](docs/reproduce/index.html#status) identifies the conditions and independent reproduction results for every problem. See the [Delivery Scheduling problem report](challenges/01-delivery-scheduling/problems/main/README.md) for the specific inputs and commands.

Independent rediscovery by a fresh LLM session is beyond the scope of the study.

## Local original results

The repository ZIP does not include `results_all/`. If needed, create these Git-ignored local directories:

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

Extract the complete original model outputs into the corresponding folders. The data-processing instructions in [DATA.md](DATA.md) support building external historical datasets from the preserved archives.

## Validation status

The original Delivery Scheduling solutions are independently verified. ChatGPT's original window generator reproduced all 320 output rows byte for byte conditional on its saved seed pool. The original fresh-data entry points have been staged but not independently executed end-to-end using the revised wrapper; a faithful historical winning-run reconstruction is not established for either model. See [the reproduction assessment](docs/reproduce/index.html#status).


## Trappist Tour (02)

This challenge has a separate Conda environment because the official evaluator uses PyKEP 2.6.4. See the [challenge report](challenges/02-trappist-tour/problems/main/README.md) for all commands, including WSL and macOS notes. The original Linux x86-64 PyKEP binary was used in our independent verification. Both original delivered-program quick modes completed successfully. Full executions remain to be tested locally; they begin from official data, not saved solution sets or historical pools.


## Mine the Belt (03)

Use the separate [challenge-specific Conda environments and commands](challenges/03-mining/problems/main/README.md). Linux x86-64 is the reference platform; Windows users can run the Linux commands in WSL 2. Both preserved original vectors have been independently evaluated with PyKEP 2.6.4 and every leg checked. ChatGPT's original full driver regenerated both transfer graphs from official instance data and reproduced the exact historical active schedule and fitness. Claude's original quick run independently completed with a feasible score of -10.86286346586409. The delivered driver generates its own inputs and can be executed in full, but it does not reconstruct the two historical populations and their merge; the earlier source revisions and intermediate pools are missing. See the [validation record](results/03-mining-validation.md).


## Quantum Communications Constellations (04)

Follow the [challenge-specific Conda and execution instructions](challenges/04-quantum-communications-constellations/problems/main/README.md). Linux x86-64 is the reference platform; Windows use WSL 2 for compiled solvers. Both original approximation sets independently verified. ChatGPT's original separate outer-geometry seed generator and full delivered search ran with fresh official inputs, reproducing all 21 seed parameter tuples, all 100 final vectors, the byte-identical result table and exact original official fitness. Its optional archived-seed configuration is a conditional execution, not a fresh run. The two-minute original Claude configuration also completed with a feasible 100-design set exceeding the public benchmark. Claude's complete delivered 70-minute execution remains pending and uses time-based budgets and asynchronous archive exchange. [Validation](results/04-quantum-communications-constellations-validation.md).


## Morphing Rovers (05)

See the [challenge execution instructions](challenges/05-morphing-rovers/problems/main/README.md) for Conda setup, independent verification, complete original search and log/trajectory plots. Linux x86-64 (or Windows WSL 2) is required for the native code. Both original vectors reproduce their official scores in the Linux reference environment. Native macOS verification returned a slightly different feasible ChatGPT score, whereas Claude matched. The cause of the platform discrepancy is not established. ChatGPT's complete original fresh-data search reproduced the original vector byte for byte. Claude's original build and terrain preparation passed; the full timed pipeline remains pending. The archived compact policy rebuild is a separate check, not a search.

## Wormhole Transportation Network (06)

See the [challenge commands and reproducibility assessment](docs/reproduce/index.html#06-wormhole-transportation-network-main). Separate Conda environments preserve each model’s package requirements. Both saved fleets independently reproduce their official scores. ChatGPT’s unchanged default program starts from SHA-pinned official data and recovers the identical winning vector. Claude’s original one-hour driver has a fresh-data mode and a separately labeled conditional mode using the 1,210 development-generated subtour cuts. The historical cut-generation sequence cannot be reconstructed exactly; neither Claude full execution has been completed independently.

## Programmable Cubes (07)

See the [challenge overview](challenges/07-programmable-cubes/README.md) and [individual web reports](docs/challenges/07-programmable-cubes/index.html#problems) for the Conda environment, official verification and execution commands. GNU C++ with C++20 is required for optimization; Linux x86-64 is the reference platform (Windows: WSL 2). All three original vectors independently reproduce their scores and pass every command legality check. The documented from-data entry point completed on each problem, but did not recover the archived winners. The original final refinement recovered all three command sequences exactly conditional on the original optimized intermediate paths. The original winning development sequence is not established as one complete fresh-data procedure. Claude’s active command sequences independently match all three archived scores; normalization corrects only ignored out-of-bounds padding. All builds passed; the ISS five-second smoke test passed. The original opt3 planner and historical postopt stages are exposed per problem. The original ISS/Enterprise revisions and optimized intermediates are absent, and full timed executions remain pending.

## Interferometric Mission (08)

Claude’s three final solutions independently match ESA. The documented later 10-second SA engine reached the optimal Tiny fitness from scratch, although the original winner used the earlier engine and the state differs. Both two-second-per-stage large-instance smoke tests passed. The full 1,200 + 2,100 second budget per large instance remains to be run. Original final source is preserved, with only absolute paths relocated in a staged copy. The run is wall-clock limited rather than evaluation-count limited.

See the [challenge overview](challenges/08-interferometric-mission/README.md) and [individual web reports](docs/challenges/08-interferometric-mission/index.html#problems) for the Conda-bootstrapped original SHA-pinned Linux x86-64 environment (Windows: WSL 2). All three original state vectors were independently verified. Tiny DRO attains a mathematical pair-count bound. The original selected-chain driver regenerated the exact final vector and fitness for all three problems, using regenerated official propagation arrays rather than the archived caches. All 75,994 selected search records matched the original search records, excluding elapsed wall times. The independent repetition does not recreate the full exploratory campaign.


## Torso Decompositions (09)

Claude’s 56 delivered vectors and all three set scores independently verify. All 292 logged order profiles, lineage archive hypervolumes, and final archives were independently reconstructed. Small’s original documented 60-second clean command returned all 16 winning vectors exactly. Medium and Large reproduced all four original clean-copy trial orders and scores, but not the winning campaign. Full 3,600-second delivered-driver runs remain pending; earlier source revisions, precise parameters and concurrent starting states are missing. Actual 60-second trial execution times may exceed the requested budget. Source-only staging copies the original files unchanged.

See the [challenge overview](challenges/09-torso-decompositions/README.md) and [individual web reports](docs/challenges/09-torso-decompositions/index.html#problems) for the Conda environment and commands. The reference platform is Linux x86-64 (Windows: WSL 2). All 56 original vectors independently reproduce their official objective pairs and set fitness. A fresh Small execution exactly reproduced its population. The original Medium rebuild scripts regenerated all 102 regional cache files byte for byte, and the subsequently assembled population matched all 20 original vectors and official fitness. The Large fresh execution matched all 20 objective pairs and the exact population score (19 vectors identical). An explicit cached Medium run is a conditional assembly diagnostic. The full adaptive development campaign is not reconstructed.


## Keplerian Tomato Traveling Salesperson (10)

See the [challenge overview](challenges/10-keplerian-tomato-traveling-salesperson/README.md) and [individual web reports](docs/challenges/10-keplerian-tomato-traveling-salesperson/index.html#problems) for the Conda environment and commands. The reference platform is Linux x86-64 (Windows: WSL 2), using PyKEP 2.6.4. Every ChatGPT original vector passed both unmodified ESA datasets, including the stricter flight-time limits and independently evaluated transfers. The complete fresh tuned launcher reproduced the exact Medium and Large vectors and scores. Small reproduced the same visit order and a numerically identical score, with small differences in individual transfer times. The broader adaptive campaign is not reconstructed.

Claude's original full pipelines are staged unchanged. The six tours pass a separate independent bracketed Lambert and numerical propagation check, and official verification on both data copies. Claude's three exact official scores were confirmed on macOS. The Small pipeline is reported deterministic; the delivered Medium table cap differs from the historical winner and the Large winning chain splice and later states are missing. Only preparation was exercised in this revision.

## Luna Tomato Advertising (11)

See the [challenge execution instructions](challenges/11-luna-tomato-advertising/problems/main/README.md) and [website assessment](docs/reproduce/index.html#11-luna-tomato-advertising-main). Linux x86-64 is the reference platform (Windows: WSL 2). The archived vector and all 2,660 original ESA calls independently verify exactly. The fresh selected-branch execution did not find a feasible 28-spacecraft fleet: its best MSE was 0.0512915129148 (official penalty fitness 3897.86949883). The original winning vector was not recovered. All 293,888 patterns and LP arrays were regenerated, but the three LP-diving starts differed from the archived subsets, and none of the 72 parent proposal rows matched. The precise reason for this divergence is not established. The original final-stage launcher independently reproduced the exact archived vector, official score and MSE using the saved LP and optimized parent proposals. The selected branch runs the unchanged original algorithms with recorded settings; LP pricing and diving are separated into subprocesses to avoid the initial single-process failure. The original parallel exploratory campaign is not reconstructed.


## Luna Tomato Logistics (12)

### Verify existing solutions

The matching evaluators need only NumPy through the independent adapter. Run these four checks directly on a Mac using the batch installer:

```sh
python tools/batch_reproduce.py --mode verify --challenge 12 --problem matching-i matching-ii
```

For the two trajectory checks, use a Linux x86-64 environment (a remote machine, or Docker on macOS if installed and working). The reference dependency installer pins Heyoka 7.15.0 and PyKEP 2.6.4.

```sh
bash tools/run_linux_batch.sh --mode verify --challenge 12 --problem trajectory-matching
```

On a Linux x86-64 host, one command verifies all six:

```sh
python tools/batch_reproduce.py --mode verify --challenge 12
```

No Zenodo files, compiler or AVX-512 instructions are required to evaluate the saved solutions. The trajectory check propagates each of the 400 flights per model. The two batch reports contain the six result dictionaries and environment details.


See the [challenge overview](challenges/12-luna-tomato-logistics/README.md) and [individual web reports](docs/challenges/12-luna-tomato-logistics/index.html#problems) for the Conda environments, commands and Linux x86-64 reference platform (Windows: WSL 2). All three original vectors and all 7,788 matching evaluations independently verified exactly; trajectory verification includes all 400 flights of the archived winner.

- **Matching I:** The original documented fresh search completed 97 official calls and reproduced the exact earlier historical incumbent at evaluation 623 (−33,565.989), 1.575 weight units behind the archived winner. The full historical adaptive population-building campaign is not reconstructed. The four-call decisive recipe used only historical evaluations 1–5,448 and recovered the exact winning vector and score.
- **Matching Ii:** The original fresh 110-call recipe recovered the entire archived decision vector and exact official fitness. All 110 vectors and scores also matched the original recorded recipe by evaluation order, including all 106 preliminary runs. No optimized historical input was supplied. The broader exploratory campaign is not reconstructed.
- **Trajectory Matching:** The fresh cold driver regenerated the original orbital pairing and both short-flight libraries byte for byte (73 short and 39 express arcs). Two reverse-propagation batches completed; the third reached at least 150,000 sampled initial conditions before the seven-minute assessment limit. No complete fleet was returned by this bounded run. The unbounded cold execution remains to be tested end to end. The separate original 11-iteration warm driver, using nine archived optimized arc/state files, returned the exact 8,400-value winning vector and score. Its 400 transfers were independently validated.


**Claude:** Both delivered matching vectors and the original 400-flight trajectory vector independently verify with the unchanged ESA evaluators. The documented consolidated fresh commands use a 1,800-second matching budget and a trajectory search with 900 seconds per search class, three passes and two workers. Original development scripts, intermediate matching pools and historical source revisions are missing; full winning-campaign reconstruction is not established. The optional trajectory replay requires the optimized transfer archive from the original ZIP and is conditional. The original C++ kernels require AVX-512 and glibc libmvec on Linux x86-64. Verification uses only the official evaluator dependencies, without this instruction-set requirement. On Apple Silicon, use a remote AVX-512 Linux host for Claude's search rather than assuming an emulated container provides AVX-512.

The independently verified Claude Matching II reduced-budget run (100 s requested, seed 1, all triples) returned fitness −73,846.00300000008 after 115.047 s. The result improves the public best but is 19.751 worse than the archived winner. The full 1,800-second procedure remains untested.

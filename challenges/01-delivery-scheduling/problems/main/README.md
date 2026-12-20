# SpOC: Delivery Scheduling

[ESA challenge description](https://optimize.esa.int/challenge/spoc-delivery-scheduling/About) · [Initial prompt](../../../../prompts/01-delivery-scheduling.md)

## Problem

Assign 340 asteroids to one of 12 processing stations or leave them unassigned; choose one feasible transfer opportunity per assigned asteroid and activation windows for stations. The supplied database contains 13,920 opportunities. Within 80 days, active station windows have at least a one-day separation; transfers must arrive during their assigned station window. The objective maximizes the minimum amount of any of three materials across all 12 stations (36 totals). The official fitness is its negative, to be minimized. A 1,044-component vector consists of 24 station window endpoints and 340 asteroid/station/opportunity triples. The evaluator bounds limit opportunity IDs to 7 despite an eighth opportunity being present in the database; both delivered solutions satisfy the actual box bounds.

## Verified results

| Metric | ChatGPT 6.3 Astra Pro | Claude Opus 5.5 Extra |
| --- | ---: | ---: |
| Official local fitness | -9.593937873840332 | -9.593932151794434 |
| Exact decimal physical minimum | 9.593933 | 9.593933 |
| Feasible, box bounds satisfied | Yes | Yes |
| Asteroids delivered | 314 | 300 |
| Minimum station gap (days) | 1.011 | 1.011 |
| Total elapsed task seconds | 1335.88 (reported) | 22928.800883824 (timestamp difference) |
| Best recorded time (seconds from optimization start) | 895.238957 (evaluation) | 14047.118 (run end) |

The leaderboard checked on December 18 showed a best official score of -9.593932151794434. Claude matched that score; ChatGPT improved on it by 0.0000057220458984375. Its canonical asteroid-ID-order vector returns exactly -9.593932151794434. This margin is entirely due to sequential float32 summation order, not an improvement to the mathematical allocation objective. The physical score of the public leader cannot be reconstructed without its assignment, and no global optimality certificate was provided.

The two models independently discovered the same station order (2, 3, 9, 4, 10, 11, 7, 6, 1, 8, 12, 5), identical tightened window endpoints, and the same bottleneck (station 7, material C). They agree on 324 of the 340 asteroid triples when sorted by ID. The 16 differences consist of 14 asteroids assigned by ChatGPT but not Claude and two assigned to differing stations; the station-7 assignments are the same. This agreement is suggestive, not proof of optimality.

## Methods

Both algorithms separate station-window selection from asteroid assignment. A fractional allocation provides an upper bound on the minimum material delivered, allowing promising windows to be screened before solving the discrete allocation problem.

### ChatGPT

1. Explore station order and handover times with simulated annealing and adaptive material pricing; use LP bounds to screen window proposals.
2. Solve the binary assignment problem on selected windows using HiGHS MILP, maximizing a floor over the 36 material totals. Use the fixed final window proposal, seed 10030, target 9.593928, original limit 140 seconds.
3. Optimize the order of the station-7 material-C additions using subset dynamic programming. It changes no delivered material amounts; it improves the evaluator's finite-precision sum.

The original code and delivered intermediate windows are in `chatgpt/algorithm/`. `chatgpt/explanations.md` contains the complete retrospective, with the original short approach and leaderboard snapshot in `chatgpt/provenance/`.

### Claude

1. Parallel tempering over station orders and cut times, assessed by a custom LP relaxation (initial simulated annealing was superseded).
2. Enumerate promising fixed-window patterns. Use integer tempering with ejection chains to find complete schedules and harvest single-station loads.
3. On the winning window pattern, perform branch-and-price with exact pricing at target 9.5935: select one load per station, with disjoint asteroid sets and valid windows.

The recovered pool files contain 983,363 raw load rows and 959,032 distinct normalized sorted opportunity-index keys (counted by 128-bit hash, matching the original report). `modesA.txt` contains 305 patterns; the winning configuration is row 2 (zero-based index 1). The solver source in `claude/algorithm/src/` is the final delivered version; the original report says the decisive file changed afterward. The exact historical command and earlier revision have not been recovered. `claude/explanations.md` and `claude/provenance/` contain the original reporting. No changes were made to either model's algorithm sources.

## Evaluation histories and timing

- ChatGPT: 296 complete-vector log records, 148 of which replayed the first 148, 113 distinct vectors. All 296 were reconstructed and match full-precision official scores and constraints. The log does not count LP/MILP internal operations or annealing moves.
- Claude: 659 distinct logged complete schedules (retained best of completed runs) with evaluator scores recorded to six decimals. All were reconstructed and independently verified; scores agree at their recorded precision. Also 677 pattern decisions, and 9,352,580 records (7,321,809 LP values and 2,030,771 quick-rejection upper bounds) in six recovered gzip files. All indices were independently scanned, with no gaps or duplicate indices. These are not individual feasible objective evaluations. Recovered log parts 3 and 4 cover IDs 3,200,001–6,400,000, closing the upload gap. Complete file recovery does not demonstrate completeness of every optimization evaluation: the explanation explicitly reports lost buffering and unlogged operations. Claude's logged best run-end time and separate first-tie milestone differ by about 445 seconds; they are kept separate. Total task elapsed time includes interruptions, debugging and subsequent search. No fixed common computational budget was imposed.

## Reproducibility assessment

| Level | ChatGPT | Claude |
| --- | --- | --- |
| Independently evaluate delivered solution | Verified | Verified |
| Execute original LLM-delivered fresh-data program | Available: `solve.py fresh`; execution testing pending | Available: `run.py`; original retrospective reports quick test only, independent testing pending |
| Reconstruct original winning run from official data | Not established; incomplete upstream pool generation/selection history | Not established; historical source changed and pool generation/command history is incomplete |
| Conditional replay of original window-search stage | Verified, all 320 rows byte-identical using original seed and saved ten-proposal pool | Not established |
| Conditional replay of decisive solver stage | Prepared from archived winning windows, original solver seed/target; full solver execution pending | Prepared with recovered pools and winning pattern, using later delivered source; exact historical source unavailable |

The ChatGPT retrospective describes several exploratory search streams that contributed to its final seed pool. All ten seed rows are present in the archived 411-row initial pool, but the complete upstream generation and selection procedure is not documented. The original `dual/three.py` with that saved starting pool and seed 712397 reproduced all 320 window proposals byte for byte, including the selected final row. See the [conditional replay audit](../../../../results/reproductions/01-delivery-scheduling/main/chatgpt/window-replay/README.md).

Claude's delivered `run.py` is a consolidated end-to-end optimizer created after the original result. Its retrospective reports a successful quick test, but no full-length run of that consolidated program. Its winning branch-and-price source revision was overwritten. The recovered load pools and pattern enable a conditional check with the delivered revision rather than verification of the exact winning execution.

## Execution and verification

Follow the [shared Conda and platform setup guide](../../../../REPRODUCIBILITY.md) first. These commands stage original source and official instance files and launch the original LLM-authored entry points; the adapter handles only environment, paths, compilation portability and report packaging.

```sh
python tools/verify.py 01-delivery-scheduling
python tools/optimize.py 01-delivery-scheduling chatgpt --quick
python tools/optimize.py 01-delivery-scheduling claude --quick

python tools/optimize.py 01-delivery-scheduling chatgpt
python tools/optimize.py 01-delivery-scheduling claude
```

ChatGPT's full invocation is the delivered `solve.py fresh` with its original defaults (12 rounds, 3 orders, seed 1100, 8-second MILP limits and 250 milliday flexible boundaries). Its reduced-budget smoke test uses the same program and explicit smaller original command options. Claude's full invocation is the original `run.py --procs 2` (two workers as in the original environment); quick mode delegates to the delivered `--quick` flag. These programs are genuine delivered fresh-data algorithms, but their use cannot establish reconstruction of the original winning runs.

After an execution finishes, copy and paste the complete verification command printed on the final line. Use `python tools/list_runs.py` to locate the corresponding commands for earlier runs. The current independently checked results and limitations are summarized in the [validation record](../../../../results/01-delivery-scheduling-full-execution-validation.md).

### Conditional stage replay

```sh
python tools/replay_windows.py 01-delivery-scheduling
python tools/reproduce.py 01-delivery-scheduling chatgpt --seconds 140
python tools/reproduce.py 01-delivery-scheduling claude --pool-archive "/path/to/load-pools.zip" --seconds 300
```

The first command uses ChatGPT's original ten saved seed proposals and original generator defaults. The second runs the existing delivered fixed-window optimizer at the original seed and target. The Claude check uses recovered historical load pools and the winning pattern, with the final delivered source and an explicitly chosen replay limit. These are conditional optimization checks. On Windows via WSL, use a Linux-style pool path such as `/mnt/c/path/to/load-pools.zip`.

See the [external data instructions](../../../../data/README.md) for historical logs and convergence, and the [challenge web page](../../../../docs/challenges/01-delivery-scheduling/index.html) for the accessible research summary.

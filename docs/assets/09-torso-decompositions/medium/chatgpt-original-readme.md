# ESA SpOC 3 · Torso Decompositions

Read [Approach.md](Approach.md) for scores, methods and scope. The three folders under `results/` each contain `solution.json`, `verification.json` and `evaluations.csv`. The JSON solutions use ESA’s format. No part of the optimizer submits files.

## Reproduce the results

Use a fresh extraction. I ran CPython 3.12.16 on x86-64 Linux, with CPU PyTorch and up to six parallel annealing workers. A C++17 compiler is needed only to rebuild the Medium subproblem caches. The supplied caches allow the Python solver and official checks to run without compiling.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
TORSO_RESULTS=check python check_solution.py all
python audit.py
python audit.py --folder recheck
python standings/compare.py 1829923 1755492 5503437
```

For a new optimization, run the following command. Replace `all` with `small`, `medium` or `large` for one problem.

```bash
python optimize.py all --verify
```

The default output goes to `run/`. Use an empty directory for a fresh clock, for example `TORSO_RESULTS=trial2 python optimize.py large --verify`. Existing run logs are extended automatically. The option `--existing` reselects from the logged candidates and skips generation. The original logs include experimental runs leading to the final solver. The default generation pass skips redundant trials. To check that the final solver can regenerate the selected orders directly, run `python audit.py all --regenerate`.

### Rebuild Medium from the graph

Run these commands in order in a separate extraction to replace the bundled subproblem caches. The Python drivers compile their three native kernels with g++ and use fixed seeds. Floating-point or library differences can change annealing paths. The original orders and exact population are also available independently in the evaluation records.

```bash
python medium_core.py
python refine.py
python relax.py
python cutsearch.py
TORSO_RESULTS=rebuilt python optimize.py medium --verify
```

The dense cache is `dense_plans.txt`. The `partial/` files hold vertex subsets and regional orders, including intermediate annealing checkpoints. The complete permutations are assembled by `medium_solver.py`. The other two problems run entirely through the Python solvers and their dependencies.

## Read the logs

Each problem has a sequential evaluation number, elapsed wall time in seconds, stage, generating method, threshold, width, score and lossless representation. The clock starts at the Unix timestamp in the parent folder’s `started.txt`. All three main logs share one clock. The independent replay in `recheck/` has a new clock. Run `python logs.py` to combine both runs into one CSV per problem, with a continuous evaluation number and elapsed time from the main run start. The combined files also preserve the original run name, number and elapsed seconds.

| Stage | Score and representation |
|---|---|
| search | One complete decision vector. Its score is the negative area (n − t)(n − w), with the minus sign applied to the product. |
| population | Hypervolume score of the selected set. Space-separated evaluation numbers identify the vectors. |
| official | ESA’s width and threshold for a selected vector. The score column gives the corresponding one-vector score. |
| verified | ESA’s combined leaderboard score. The references identify the official vector evaluations. |

A value beginning with `@` reuses an earlier row’s permutation with the current row’s threshold. Follow references recursively. Other individual rows store a Base64-encoded zlib stream of little-endian unsigned 16-bit vertex IDs. Append the threshold to reconstruct the decision vector. The two objectives are minimized. Compare whole populations using the verified rows.

```bash
python audit.py large --row 111265
python audit.py medium --row 97620
python audit.py small --folder recheck --row 1
```

The audit reads the original per-run IDs. For a merged CSV, use the row’s `run` and `run_evaluation` values. It checks sequential IDs, timestamps, permutation validity, references, score arithmetic and agreement with the saved population. Use `check_solution.py` for a fresh official evaluation. Keep Python assertions enabled.

## Sources and verification

The three untouched evaluator modules in `official/` came from the corresponding ESA problem pages. The [small](https://api.optimize.esa.int/media/problems/spoc-3-torso-decompositions-small-graph-1711380312223.py), [medium](https://api.optimize.esa.int/media/problems/spoc-3-torso-decompositions-medium-graph-1711380328535.py) and [large](https://api.optimize.esa.int/media/problems/spoc-3-torso-decompositions-large-graph-1711380341869.py) modules load the graph files under `official/data/spoc3/torso/`. The dependency text on the About page omits several evaluator imports, including PyTorch, Loguru and PyGMO. The requirements file includes them.

The [statement](https://optimize.esa.int/challenge/spoc-3-torso-decompositions/About) links to the [repository](https://github.com/esa/SpOC3), [hypervolume explanation](https://esa.github.io/pygmo2/tutorials/hypervolume.html) and [file helper](https://api.optimize.esa.int/data/tools/submission_helper.py). The repository license is included in `official/LICENSE`. The [legacy news link](https://www.esa.int/gsp/ACT/news/spoc-2024/) and [legacy project link](https://www.esa.int/gsp/ACT/projects/spoc-2024) returned HTTP 404.

See [standings/leaderboard.md](standings/leaderboard.md) for the public snapshot and calculation. Optional `python standings/refresh.py` requests only public ranking metadata and writes `standings/refreshed.json`. All scoring and optimization run offline after installation. No competitor decision vectors or implementation materials are used.

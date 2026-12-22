# Interferometric Mission

[Web report](../../docs/challenges/08-interferometric-mission/index.html) · [ESA challenge](https://optimize.esa.int/challenge/spoc-3-interferometric-mission/About)

| Problem | ChatGPT fitness | Claude fitness | Archived public best |
|---|---:|---:|---:|
| [Tiny DRO](problems/tiny/README.md) | −0.14285714285714285 | −0.14285714285714285 | −0.14285714285714285 |
| [Large DRO](problems/dro/README.md) | −1.9851279000594886 | −1.972040452111838 | −1.9232599643069601 |
| [Large HALO](problems/halo/README.md) | −1.7209994051160025 | −1.6686496133254014 | −1.5960737656157051 |

All six archived solutions passed independent evaluation and matched the reference fitness exactly in a repeat validation using Linux x86-64 Docker on a second computer. Tiny DRO matches the mathematical optimum and the seven existing optimal scores. Both larger results from each model would rank first against the December 18 public standings.

The challenge-level elapsed times are [ChatGPT: 920.479 s](timing-chatgpt.json) and [Claude: 7,081 s](timing-claude.json), shared across the three problems.

## Reproduction

**Claude:** The delivered 10-second SA command reached the same optimal Tiny score (different vector). Both large-instance two-stage smoke tests passed. The full documented 20-minute + 35-minute parallel-tempering sequence regenerates its initial state and awaits full execution. The original source is unchanged in the repository; the runner redirects only its absolute logging/import paths in the staged copy. The engine is time-based, so hardware can affect the outcome. The historical Tiny winner used an earlier SA engine.

**ChatGPT:**

The unchanged selected-chain driver regenerated the exact final decisions for all three problems from their original random seeds. All 75,994 selected search evaluation records matched their original search counterparts (scores, grids, evaluation order and, where logged, baseline counts; wall times excluded). For the large problems it regenerated every propagation array used by the search from the unmodified official evaluators, matching the corresponding original cached arrays exactly. None of the archived optimized formations or matrix caches were used as search inputs. The selected winning chain reproduces the delivered solutions, not all original exploratory variants.

### Linux / WSL 2

The reference environment is Linux x86-64, CPython 3.12 and GNU g++ with C++17 support. Install system prerequisites on Ubuntu or Debian:

```sh
sudo apt install build-essential curl unzip zstd bzip2 libstdc++6 libgcc-s1 libquadmath0 libtbb12 libmpfr6 libgmp10 libmpc3 zlib1g libzstd1
```

From the repository root, use Conda to provide Python and the original SHA-pinned installer for ESA's exact native heyoka 3.2.0 environment:

```sh
conda create -n spoc-ai-interferometric python=3.12 pip -y
conda activate spoc-ai-interferometric
PYTHON="$CONDA_PREFIX/bin/python" bash challenges/08-interferometric-mission/problems/tiny/chatgpt/algorithm/repro/install.sh .venv-interferometric
source .venv-interferometric/bin/activate
```

The installer must be run only once in a new destination. On future sessions, activate the original private environment with the last command. The first setup needs internet access to PyPI and conda-forge, but all subsequent searches and evaluations are offline. The original pinned installation was tested here on Linux x86-64.

On Windows, run the same Linux commands in WSL 2, using Conda inside Ubuntu. On macOS, use a Linux x86-64 VM or container for the native binaries; direct macOS and native Windows installations were not tested.

### Independently evaluate and execute

All three official evaluators are bundled.

```sh
python tools/verify.py 08-interferometric-mission --model both
python tools/optimize.py 08-interferometric-mission chatgpt --problem tiny
python tools/optimize.py 08-interferometric-mission chatgpt --problem dro
python tools/optimize.py 08-interferometric-mission chatgpt --problem halo
python tools/optimize.py 08-interferometric-mission claude --problem tiny
python tools/optimize.py 08-interferometric-mission claude --problem dro
python tools/optimize.py 08-interferometric-mission claude --problem halo
```

The optimizer prints the exact report verification command to copy and paste after execution. Each run has its own output directory with source staging, generated matrices, original solver logs and compact run report. Run `python tools/list_runs.py` to locate existing reports.

See [data/README.md](../../data/README.md) for regeneration of convergence and baseline coverage plots from original data.

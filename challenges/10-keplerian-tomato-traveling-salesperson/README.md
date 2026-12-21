# Keplerian Tomato Traveling Salesperson

[Website challenge overview](../../docs/challenges/10-keplerian-tomato-traveling-salesperson/index.html) · [ESA challenge](https://optimize.esa.int/challenge/spoc-4-keplerian-tomato-traveling-salesperson/About)

Plan the fastest feasible visit to every moving target on lunar Keplerian orbits, with a limited number of high-Δv transfers. Lower mission duration is better.

| Problem | ChatGPT verified official fitness (days) | Claude verified official fitness (days) | Public best (December 18) | Estimated ranks |
|---|---:|---:|---:|---|
| [Small](problems/small/README.md) | 111.756014773 | 111.756014773 | 101.209 | 6–10 each |
| [Medium](problems/medium/README.md) | 146.064118716 | 144.705558939 | 146.402 | 1 each |
| [Large](problems/large/README.md) | 240.959267982 | 238.095718090 | 272.712 | 1 each |

The independently calculated final arrival days agree exactly with all six original scores. An independent bracketed Lambert solver and numerical propagation also validate the physical transfers. The December 21 macOS batch confirmed Claude's three exact reported scores and feasibility on both official data copies, complementing ChatGPT's earlier official checks. See the batch assessment.

Four public Small scores round to 111.756 days. The inferred combined ranking projects first place for either model considered separately, across every compatible Small placement ([ChatGPT](evidence/chatgpt/ranking-recalculated.json), [Claude](evidence/claude/ranking-recalculated.json)). The reported shared session times are [1,289.633 s for ChatGPT](timing-chatgpt.json) and [30,035 s for Claude](timing-claude.json).

Claude developed a strict Lambert solver after observing a suspected PyKEP convergence issue. A separate numerical audit confirms that the example's best converged transfer requires about 337 m/s; the reported erroneous official Δv still needs independent PyKEP confirmation. None of the six delivered tours requires an unconverged Lambert root. No conclusion about competitors' solutions is warranted.

## Reference environment

Linux x86-64, Python 3.12, PyKEP 2.6.4 and C++17. From the repository root:

```sh
conda env create -f challenges/10-keplerian-tomato-traveling-salesperson/problems/small/chatgpt/algorithm/environment.yml
conda activate kttsp
```

On Windows use WSL 2 with Ubuntu and Conda installed inside WSL. Run the same Linux commands. On macOS use a Linux x86-64 VM or container for the pinned reference environment. Native macOS saved-solution verification passed on Apple Silicon using the batch controller; native full optimization and native Windows installation remain untested.

The original SHA-pinned minimal PyKEP installation (the setup used for independent verification and execution) is an alternative if the full environment is unavailable. Use Linux x86-64, GNU Make, g++, curl and the following commands:

```sh
conda create -n spoc-ai-kttsp python=3.12 numpy=2.3.5 scipy=1.17.0 matplotlib=3.10.8 pip -c conda-forge -y
conda activate spoc-ai-kttsp
python -m pip install zstandard==0.25.0
python challenges/10-keplerian-tomato-traveling-salesperson/problems/small/official/setup_pk.py
export PYTHONPATH="$PWD/challenges/10-keplerian-tomato-traveling-salesperson/problems/small/official/pk/lib/python3.12/site-packages"
```

### Claude environment

The original environment file is preserved in each model source directory. Use a separate Conda environment with the reported dependencies and the pinned official PyKEP version (environment creation not independently tested here):

```sh
conda env create -f challenges/10-keplerian-tomato-traveling-salesperson/environment-claude.yml
conda activate kttsp-claude
```

If using the alternative minimal PyKEP installer for ChatGPT, clear its PYTHONPATH override before activating the Claude environment.

## Verify and execute

From the repository root in the active environment:

```sh
python tools/verify.py 10-keplerian-tomato-traveling-salesperson --model chatgpt
python tools/optimize.py 10-keplerian-tomato-traveling-salesperson chatgpt --problem small
python tools/optimize.py 10-keplerian-tomato-traveling-salesperson chatgpt --problem medium
python tools/optimize.py 10-keplerian-tomato-traveling-salesperson chatgpt --problem large
```

The ChatGPT wrapper uses the original Makefile and tuned launcher, starting in a new directory without archived routes or prefixes. Both official data copies are preserved (the orbital rows match, but two minimum flight-time headers differ). Both are used in independent verification. Every execution prints its exact report verification command.

For Claude, activate its environment and run:

```sh
conda activate kttsp-claude
python tools/verify.py 10-keplerian-tomato-traveling-salesperson --model claude
python tools/optimize.py 10-keplerian-tomato-traveling-salesperson claude --problem small
python tools/optimize.py 10-keplerian-tomato-traveling-salesperson claude --problem medium
python tools/optimize.py 10-keplerian-tomato-traveling-salesperson claude --problem large
```

The wrappers invoke the original run scripts, start in a new directory and regenerate all search inputs. Source staging and syntax checks passed; the full programs were not independently executed. The Small pipeline is deterministic according to Claude, but Medium and Large used different historical table settings, and the historical Large splice, intermediate states and source revisions are missing. Therefore historical winning-run reconstruction is not established. To independently redo the physical check without PyKEP (NumPy and SciPy required):

```sh
python tools/kttsp_physical.py
```

To recompute the hypothetical combined ranking from the archived public snapshot:

```sh
python tools/kttsp_ranking.py
```

## Historical logs

Use the [original archive manifest](original-archive-manifest-chatgpt.json) and the [Claude archive manifest](original-archive-manifest-claude.json), plus [data instructions](../../data/README.md#keplerian-tomato-traveling-salesperson) to regenerate the convergence and route-structure figures. The source and orbital data needed for fresh solver execution are included; full original CSVs remain outside Git.

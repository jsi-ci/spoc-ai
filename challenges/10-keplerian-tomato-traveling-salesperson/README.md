# Keplerian Tomato Traveling Salesperson

[Website challenge overview](../../docs/challenges/10-keplerian-tomato-traveling-salesperson/index.html) · [ESA challenge](https://optimize.esa.int/challenge/spoc-4-keplerian-tomato-traveling-salesperson/About)

Plan the fastest feasible visit to every moving target on lunar Keplerian orbits, with a limited number of high-Δv transfers. Lower mission duration is better.

| Problem | ChatGPT official fitness (days) | Public best (December 18) | Estimated rank | Fresh reproduction |
|---|---:|---:|---:|---|
| [Small](problems/small/README.md) | 111.756014773 | 101.209 | 6–10 | Identical order; numerically identical score |
| [Medium](problems/medium/README.md) | 146.064118716 | 146.402 | 1 | Identical vector and score |
| [Large](problems/large/README.md) | 240.959267982 | 272.712 | 1 | Identical vector and score |

Claude is pending. Four displayed Small scores round to 111.756 days. The combined points calculation projects first place for every compatible Small placement. See the [recalculated ranking](evidence/chatgpt/ranking-recalculated.json). The [timing record](timing-chatgpt.json) reports 1,289.633 s for the shared three-problem original session.

## Reference environment

Linux x86-64, Python 3.12, PyKEP 2.6.4 and C++17. From the repository root:

```sh
conda env create -f challenges/10-keplerian-tomato-traveling-salesperson/problems/small/chatgpt/algorithm/environment.yml
conda activate kttsp
```

On Windows use WSL 2 with Ubuntu and Conda installed inside WSL. Run the same Linux commands. On macOS use a Linux x86-64 VM or container for the pinned reference environment; native macOS and native Windows installations have not been tested.

The original SHA-pinned minimal PyKEP installation (the setup used for independent verification and execution) is an alternative if the full environment is unavailable. Use Linux x86-64, GNU Make, g++, curl and the following commands:

```sh
conda create -n spoc-ai-kttsp python=3.12 numpy=2.3.5 scipy=1.17.0 matplotlib=3.10.8 pip -c conda-forge -y
conda activate spoc-ai-kttsp
python -m pip install zstandard==0.25.0
python challenges/10-keplerian-tomato-traveling-salesperson/problems/small/official/setup_pk.py
export PYTHONPATH="$PWD/challenges/10-keplerian-tomato-traveling-salesperson/problems/small/official/pk/lib/python3.12/site-packages"
```

## Verify and execute

From the repository root in the active environment:

```sh
python tools/verify.py 10-keplerian-tomato-traveling-salesperson --model chatgpt
python tools/optimize.py 10-keplerian-tomato-traveling-salesperson chatgpt --problem small
python tools/optimize.py 10-keplerian-tomato-traveling-salesperson chatgpt --problem medium
python tools/optimize.py 10-keplerian-tomato-traveling-salesperson chatgpt --problem large
```

The wrapper uses the original Makefile and tuned launcher, starting in a new directory without archived routes or prefixes. Both official data copies are preserved (the orbital rows match, but two minimum flight-time headers differ). Both are used in independent verification. Every execution prints its exact report verification command.

To recompute the hypothetical combined ranking from the archived public snapshot:

```sh
python tools/kttsp_ranking.py
```

## Historical logs

Use the [original archive manifest](original-archive-manifest-chatgpt.json) and [data instructions](../../data/README.md#keplerian-tomato-traveling-salesperson) to regenerate the convergence and route-structure figures. The source and orbital data needed for fresh solver execution are included; full original CSVs remain outside Git.

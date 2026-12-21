# Torso Decompositions

[Website challenge overview](../../docs/challenges/09-torso-decompositions/index.html) · [ESA challenge](https://optimize.esa.int/challenge/spoc-3-torso-decompositions/About)

Three bi-objective graph problems. Find a low-width torso while retaining as many vertices as possible. Each submission is a set of up to 20 permutation-and-threshold vectors. Official fitness is negative hypervolume; lower is better.

| Problem | ChatGPT official fitness | Claude official fitness | Public best (December 18) |
|---|---:|---:|---:|
| [Small](problems/small/README.md) | -1,829,923 | -1,829,923 | -1,829,919 |
| [Medium](problems/medium/README.md) | -1,755,492 | -1,753,548 | -1,745,122 |
| [Large](problems/large/README.md) | -5,503,437 | -5,501,442 | -5,493,062 |

All 112 delivered vectors passed independent official evaluation; both models would individually rank first on all three problems. The Small objective pairs coincide exactly, although the actual vectors differ. Shared challenge timings: [ChatGPT 1,089.300 s](timing-chatgpt.json) and [Claude 10,804 s](timing-claude.json).

**Reproduction:** ChatGPT Small and Medium exact sets; Large exact fitness and objective pairs (19/20 vectors). Claude Small exact winning set and all four logged clean-copy orders; Medium and Large each exactly reproduce the original four-order clean-copy trial, but not the historical winner. The documented full cold driver uses a 3,600-second requested budget. The historical campaign used earlier source versions, multiple lineages and time-limited concurrent archive updates, so exact historical reconstruction is not established.

## Reference environment

Linux x86-64, Python 3.12, CPU PyTorch, GNU C++17 and Numba. From the repository root on Ubuntu/Debian:

```sh
sudo apt install build-essential
conda create -n spoc-ai-torso python=3.12 pip -y
conda activate spoc-ai-torso
python -m pip install -r requirements-torso.txt
```

On Windows use WSL 2 with Ubuntu and Conda installed inside WSL. Run the same Linux commands. On macOS use a Linux x86-64 VM or container for the pinned reference environment; native macOS and native Windows installations have not been tested.

## Verify and execute

From the repository root in the active environment:

```sh
python tools/verify.py 09-torso-decompositions --model both
python tools/optimize.py 09-torso-decompositions chatgpt --problem small
python tools/optimize.py 09-torso-decompositions chatgpt --problem medium
python tools/optimize.py 09-torso-decompositions chatgpt --problem large
python tools/optimize.py 09-torso-decompositions claude --problem small
python tools/optimize.py 09-torso-decompositions claude --problem medium
python tools/optimize.py 09-torso-decompositions claude --problem large
```

The Medium default executes the original `medium_core.py`, `refine.py`, `relax.py` and `cutsearch.py` before `optimize.py medium --verify`. The two other ChatGPT problems run their original generators directly. Claude starts with an empty archive, invoking the original 60-second Small command and 3,600-second Medium/Large commands; add `--quick` for the documented 60-second clean-copy trial on Medium/Large. Drivers can exceed the requested budget while finishing a fixed-iteration batch. The original source is unchanged. Each run prints the copy-and-paste command for verifying its own receipt.

Optional conditional Medium assembly (uses the original optimized caches):

```sh
python tools/optimize.py 09-torso-decompositions chatgpt --problem medium --cached
```

## Historical logs

Use the [ChatGPT original archive manifest](original-archive-manifest-chatgpt.json) and the [data instructions](../../data/README.md#torso-decompositions) to regenerate the convergence figures. The source and graph data needed for fresh solver execution are included. The [Claude original archive manifest](original-archive-manifest-claude.json) provides 292 complete recorded orders, two lineages and the merged archive, independently audited. Rotation counters are not candidate-level logs. The original caches are kept separately in Medium's evidence directory, and the complete CSVs remain outside Git.

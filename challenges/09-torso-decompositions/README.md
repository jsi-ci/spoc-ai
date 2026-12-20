# Torso Decompositions

[Website challenge overview](../../docs/challenges/09-torso-decompositions/index.html) · [ESA challenge](https://optimize.esa.int/challenge/spoc-3-torso-decompositions/About)

Three bi-objective graph problems. Find a low-width torso while retaining as many vertices as possible. Each submission is a set of up to 20 permutation-and-threshold vectors. Official fitness is negative hypervolume; lower is better.

| Problem | ChatGPT official fitness | Public best (December 18) | Estimated rank | Fresh reproduction |
|---|---:|---:|---:|---|
| [Small](problems/small/README.md) | -1,829,923 | -1,829,919 | 1 | Identical set |
| [Medium](problems/medium/README.md) | -1,755,492 | -1,745,122 | 1 | Identical set and all 102 generated cache files |
| [Large](problems/large/README.md) | -5,503,437 | -5,493,062 | 1 | Identical score and objective pairs; 19/20 vectors |

Claude is pending. The [shared timing record](timing-chatgpt.json) reports 1,089.300 s for the original three-problem experiment.

## Reference environment

Linux x86-64, Python 3.12, CPU PyTorch and GNU C++17. From the repository root on Ubuntu/Debian:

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
python tools/verify.py 09-torso-decompositions --model chatgpt
python tools/optimize.py 09-torso-decompositions chatgpt --problem small
python tools/optimize.py 09-torso-decompositions chatgpt --problem medium
python tools/optimize.py 09-torso-decompositions chatgpt --problem large
```

The Medium default executes the original `medium_core.py`, `refine.py`, `relax.py` and `cutsearch.py` before `optimize.py medium --verify`. The two other problems run their original generators directly. Each run prints the copy-and-paste command for verifying its own receipt.

Optional conditional Medium assembly (uses the original optimized caches):

```sh
python tools/optimize.py 09-torso-decompositions chatgpt --problem medium --cached
```

## Historical logs

Use the [original archive manifest](original-archive-manifest-chatgpt.json) and the [data instructions](../../data/README.md#torso-decompositions) to regenerate the convergence figures. The source and graph data needed for fresh solver execution are included. The original caches are kept separately in Medium's evidence directory, and the complete CSVs remain outside Git.

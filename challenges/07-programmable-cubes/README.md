# Programmable Cubes

[Web report](../../docs/challenges/07-programmable-cubes/index.html) · [ESA challenge](https://optimize.esa.int/challenge/spoc-3-programmable-cubes/About)

| Problem | Verified ChatGPT fitness | Archived public best | Legal commands | Target matched |
|---|---:|---:|---:|---:|
| [ISS](problems/iss/README.md) | −0.9924520870076426 | −0.9911904761904762 | 347 | 148/148 |
| [JWST](problems/jwst/README.md) | −0.9909027407407408 | −0.9815530444444445 | 1,910 | 643/643 |
| [Enterprise](problems/enterprise/README.md) | −0.994376338028169 | −0.986096338028169 | 3,906 | 1,472/1,472 |

All three original results would rank first against the December 18 public standings. Claude is pending.

The [shared timing record](timing-chatgpt.json) gives 824.602 seconds measured wall-clock time for the whole three-problem session. It is not three independent task times. The independent verification checked official fitness, complete typed match and all command legality. All 214 original archive checksums match.

## Reproduction

The unchanged documented fresh-data driver uses seed 1 and 20 refinement rounds. It produced 400, 2,082 and 4,144 legal commands respectively: better than each public best, but not the archived winners. The independent final-stage diagnostic started from each original optimized intermediate path and recovered all three archived winning sequences exactly. Earlier construction and refinement stages are not combined into a faithfully established complete historical execution.

Install Conda and GNU C++ with C++20 support (tested Linux x86-64, GNU g++ 14.2; Windows users can use the same commands inside WSL 2). From the repository root:

```sh
conda create -n spoc-ai-cubes python=3.12 pip -y
conda activate spoc-ai-cubes
python -m pip install -r challenges/07-programmable-cubes/problems/iss/chatgpt/algorithm/requirements.txt
python tools/verify.py 07-programmable-cubes --model chatgpt
python tools/optimize.py 07-programmable-cubes chatgpt --problem iss
python tools/optimize.py 07-programmable-cubes chatgpt --problem jwst
python tools/optimize.py 07-programmable-cubes chatgpt --problem enterprise
```

The same verification commands apply on native Windows and macOS where the pinned dependencies are available. For macOS native optimization, GNU g++ (not the Apple Clang alias) is required and untested; using Linux is recommended. The optimizer prints the exact report verification command to copy and paste after execution. Each problem's optional `--decisive` mode uses an original optimized starting path and only repeats final refinement.

See [data/README.md](../../data/README.md) for regeneration of the convergence and layout plots. The original source, including exploratory branches, is preserved; use the repository-level commands for execution in the refactored layout.

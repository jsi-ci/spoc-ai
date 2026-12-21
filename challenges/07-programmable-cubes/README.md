# Programmable Cubes

[Web report](../../docs/challenges/07-programmable-cubes/index.html) · [ESA challenge](https://optimize.esa.int/challenge/spoc-3-programmable-cubes/About)

| Problem | Public best (December 18) | ChatGPT verified | Claude verified | Estimated rank (ChatGPT / Claude) |
|---|---:|---:|---:|---:|
| [ISS](problems/iss/README.md) | -0.991190476190 | -0.992452087008 (148/148, 347 moves) | -0.989776601999 (148/148, 470 moves) | 1 / 3 |
| [JWST](problems/jwst/README.md) | -0.981553044444 | -0.990902740741 (643/643, 1910 moves) | -0.930800940741 (617/643, 3611 moves) | 1 / 5 |
| [Enterprise](problems/enterprise/README.md) | -0.986096338028 | -0.994376338028 (1472/1472, 3906 moves) | -0.988114272300 (1471/1472, 7644 moves) | 1 / 1 |

ChatGPT improved all three public best scores. Claude improved Enterprise only. All active commands of both models were legal; Claude’s original unused padding exceeded command bounds and was normalized without changing the active path or official score. The shared session times are 824.602 seconds (ChatGPT) and 12,718 seconds (Claude).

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

### Claude

Claude uses the same scoring environment and GCC. The wrapper invokes the original delivered opt3 configuration with its original post-processing stages (including the second Enterprise postopt). The historical ISS/Enterprise planner revision was lost; the original launcher was incomplete. No archived path is loaded. On Windows use WSL 2; on macOS use GNU GCC if available.

```sh
python tools/verify.py 07-programmable-cubes --model claude
python tools/optimize.py 07-programmable-cubes claude --problem iss
python tools/optimize.py 07-programmable-cubes claude --problem jwst
python tools/optimize.py 07-programmable-cubes claude --problem enterprise
```

All C components built for all three problems. A bounded ISS smoke run returned 596 legal commands (143/148 matches); complete timed runs remain pending. The nominal campaign budgets are 2400, 3000 and 900 seconds, respectively, and original postprocessing can add time. See [validation](../../results/07-programmable-cubes-validation.md).

# Small graph — Torso Decompositions

[Web report](../../../../docs/challenges/09-torso-decompositions/problems/small/index.html) · [Challenge overview](../../README.md)

ChatGPT's independently verified official fitness is **-1,829,923** (public best: -1,829,919; December 18; estimated first place). The result is a population of 16 permutation-and-threshold vectors for a graph of 1,357 vertices. Claude is pending.

[Original approach](chatgpt/original-approach.md) · [Retrospective](chatgpt/explanations.md) · [Official verification](chatgpt/official-verification.json) · [Log audit](chatgpt/log-audit.json)

After activating the dedicated Conda environment from the [challenge overview](../../README.md), run from the repository root:

```sh
python tools/verify.py 09-torso-decompositions --model chatgpt --problem small
python tools/optimize.py 09-torso-decompositions chatgpt --problem small
```

The unchanged delivered generator reproduced every one of the 16 original decision vectors and the exact population score using only the official graph. Its full run recorded 16 vector–threshold evaluations.

The complete original exploratory campaign is not reconstructed. The overall [timing](../../timing-chatgpt.json) covers the original three-problem session.

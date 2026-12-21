# Small graph — Torso Decompositions

[Web report](../../../../docs/challenges/09-torso-decompositions/problems/small/index.html) · [Challenge overview](../../README.md)

ChatGPT's independently verified official fitness is **-1,829,923** (public best: -1,829,919; December 18; estimated first place). The result is a population of 16 permutation-and-threshold vectors for a graph of 1,357 vertices. Claude independently achieved **-1,829,923**, also an estimated first place.

[Original approach](chatgpt/original-approach.md) · [Retrospective](chatgpt/explanations.md) · [Official verification](chatgpt/official-verification.json) · [Log audit](chatgpt/log-audit.json)

After activating the dedicated Conda environment from the [challenge overview](../../README.md), run from the repository root:

```sh
python tools/verify.py 09-torso-decompositions --model chatgpt --problem small
python tools/optimize.py 09-torso-decompositions chatgpt --problem small
```

The unchanged delivered generator reproduced every one of the 16 original decision vectors and the exact population score using only the official graph. Its full run recorded 16 vector–threshold evaluations.

The complete original exploratory campaign is not reconstructed. The overall [timing](../../timing-chatgpt.json) covers the original three-problem session.

## Claude

The documented fresh 60-second command reproduced all four original clean-copy orders, their individual and archive scores, and the trial score -1,829,923. Actual search wall time was 75.016 s (the driver checks its limit between fixed-iteration batches). All 16 winning decision vectors and the official set fitness match exactly.

Independent log audit: 87 orders, 12 distinct; all order profiles, per-lineage archive scores and final archive contents match.

[Original report](claude/original-readme.md) · [Retrospective](claude/explanations.md) · [Official verification](claude/official-verification.json) · [Log audit](claude/log-audit.json) · [Clean-repeat comparison](claude/clean-repeat-audit.json).

```sh
python tools/verify.py 09-torso-decompositions --model claude --problem small
python tools/optimize.py 09-torso-decompositions claude --problem small
```

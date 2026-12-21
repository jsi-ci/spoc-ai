# Medium graph — Torso Decompositions

[Web report](../../../../docs/challenges/09-torso-decompositions/problems/medium/index.html) · [Challenge overview](../../README.md)

ChatGPT's independently verified official fitness is **-1,755,492** (public best: -1,745,122; December 18; estimated first place). The result is a population of 20 permutation-and-threshold vectors for a graph of 1,399 vertices. Claude independently achieved **-1,753,548**, also an estimated first place.

[Original approach](chatgpt/original-approach.md) · [Retrospective](chatgpt/explanations.md) · [Official verification](chatgpt/official-verification.json) · [Log audit](chatgpt/log-audit.json)

After activating the dedicated Conda environment from the [challenge overview](../../README.md), run from the repository root:

```sh
python tools/verify.py 09-torso-decompositions --model chatgpt --problem medium
python tools/optimize.py 09-torso-decompositions chatgpt --problem medium
```

In a clean staging directory, the original four regional-search programs rebuilt all 102 cached files byte for byte. The original population generator using those newly generated inputs recovered every one of the 20 archived decision vectors, and independent ESA evaluation confirmed the exact original score. The separate conditional assembly from the archived caches also recovered the entire set.

The complete original exploratory campaign is not reconstructed. The overall [timing](../../timing-chatgpt.json) covers the original three-problem session.

## Claude

The documented fresh 60-second command reproduced all four original clean-copy orders, their individual and archive scores, and the trial score -1,740,365. Actual search wall time was 119.043 s (the driver checks its limit between fixed-iteration batches). This reproduces the original clean trial, not the historical winning campaign. The final driver’s documented 3,600-second fresh run remains untested. Earlier source revisions, starting trees, unrounded settings and concurrent archive updates are unavailable.

Independent log audit: 125 orders, 105 distinct; all order profiles, per-lineage archive scores and final archive contents match.

[Original report](claude/original-readme.md) · [Retrospective](claude/explanations.md) · [Official verification](claude/official-verification.json) · [Log audit](claude/log-audit.json) · [Clean-repeat comparison](claude/clean-repeat-audit.json).

```sh
python tools/verify.py 09-torso-decompositions --model claude --problem medium
python tools/optimize.py 09-torso-decompositions claude --problem medium
python tools/optimize.py 09-torso-decompositions claude --problem medium --quick
```
